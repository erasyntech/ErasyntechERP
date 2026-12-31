"""Real Control-Plane Backend wiring TenantResolver and EntitlementService."""

from __future__ import annotations

from pathlib import Path
import sys
from uuid import UUID

import psycopg
from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool


from erasyntech_control import (  # noqa: E402
    ConnectionRegistryRepository,
    CustomerRepository,
    EntitlementService,
    TenantRepository,
    TenantResolver,
)
from erasyntech_control.resolution import AuthenticatedPrincipal  # noqa: E402

from .tryton_adapter import BffAuthError, TrytonAdapter  # noqa: E402


class PostgresControlPlaneBackend:
    """Connects BFF authorization to real PostgreSQL Control DB & Tryton auth."""

    def __init__(
        self,
        *,
        control_dsn: str,
        tryton: TrytonAdapter,
        account_directory: dict[str, tuple[str, frozenset[UUID], UUID, str]],
        pool_min_size: int = 2,
        pool_max_size: int = 20,
    ) -> None:
        self._control_dsn = control_dsn
        self._tryton = tryton
        # Maps email -> (role_name, tenant_ids, default_tenant_id, tryton_login)
        self._accounts = {k.lower(): v for k, v in account_directory.items()}
        self._pool = ConnectionPool(
            conninfo=control_dsn,
            min_size=pool_min_size,
            max_size=pool_max_size,
            kwargs={"row_factory": dict_row, "connect_timeout": 5},
            open=True,
        )

    def _connect(self):
        return self._pool.connection()

    def close(self) -> None:
        self._pool.close()

    def _lookup_persistent_account(
        self, email: str
    ) -> tuple[str, frozenset[UUID], UUID, str] | None:
        """Fallback lookup in public.inqilab_user_account for active dynamically managed users."""
        try:
            with self._connect() as conn:
                row = conn.execute(
                    """
                    SELECT role_template, tenant_id, tryton_login
                    FROM public.inqilab_user_account
                    WHERE email = %s AND status = 'active'
                    """,
                    (email.strip().lower(),),
                ).fetchone()
            if not row:
                return None
            tid = UUID(str(row["tenant_id"]))
            return (str(row["role_template"]), frozenset({tid}), tid, str(row["tryton_login"]))
        except Exception:
            return None

    def get_account_metadata(
        self, email: str
    ) -> tuple[str, str, frozenset[UUID], UUID] | None:
        """Return non-secret account metadata for authorization checks.

        Returns ``(subject, role_name, tenant_ids, default_tenant_id)`` or
        ``None`` when the account does not exist. Never exposes credentials or
        ``tryton_login``.
        """
        key = email.strip().lower()
        entry = self._accounts.get(key) or self._lookup_persistent_account(key)
        if entry is None:
            return None
        role_name, tenant_ids, default_tenant_id, _tryton_login = entry
        return (key, role_name, tenant_ids, default_tenant_id)

    def authenticate_account(
        self, email: str, password: str
    ) -> tuple[str, str, str, frozenset[UUID], UUID, int, frozenset[int]]:
        key = email.strip().lower()
        entry = self._accounts.get(key) or self._lookup_persistent_account(key)
        if entry is None:
            raise BffAuthError("Invalid credentials")
        role_name, tenant_ids, default_tenant_id, tryton_login = entry

        principal = AuthenticatedPrincipal(
            subject=email.strip().lower(), tenant_ids=tenant_ids
        )
        db_name = self.resolve_tenant_db(principal, default_tenant_id)
        tryton_user_id, display_name, company_ids = self._tryton.authenticate_user(
            db_name, tryton_login, password
        )
        if not company_ids:
            raise BffAuthError("Authentication rejected")
        allowed_companies = frozenset(company_ids)
        return (
            email.strip().lower(),
            display_name,
            role_name,
            tenant_ids,
            default_tenant_id,
            tryton_user_id,
            allowed_companies,
        )

    def resolve_tenant_db(
        self, principal: AuthenticatedPrincipal, tenant_id: UUID
    ) -> str:
        with self._connect() as conn:
            connections = ConnectionRegistryRepository(conn)
            resolver = TenantResolver(
                TenantRepository(conn, connections),
                CustomerRepository(conn),
                connections,
            )
            runtime = resolver.resolve(principal, tenant_id)
            return runtime.connection.database_name

    def check_entitlement(self, tenant_id: UUID, module_code: str) -> bool:
        with self._connect() as conn:
            service = EntitlementService(conn)
            decision = service.evaluate(tenant_id, module_code)
            return bool(decision.allowed)

    def is_healthy(self) -> bool:
        try:
            with self._connect() as conn:
                conn.execute("select 1")
            return True
        except Exception:
            return False
