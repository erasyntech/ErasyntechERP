"""Read-only adoption and verification workflow for existing tenant databases.

Unlike :class:`TenantProvisioningService`, this workflow does NOT create or
modify PostgreSQL databases or roles, does NOT generate or rotate passwords,
and never calls ``secret_store.create()`` or ``secret_store.rotate()``. It is
designed for adopting an already-provisioned tenant database (such as an
existing Supabase PostgreSQL project) when using a read-only secret backend
like ``EnvironmentSecretStore``.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Any, Callable
from uuid import UUID

import psycopg
from psycopg.conninfo import make_conninfo

from .errors import (
    PlatformAccessDenied,
    ProvisioningError,
    ValidationError,
)
from .models import ConnectionStatus, DatabaseConnection, Tenant, coerce_uuid
from .repositories import ConnectionRegistryRepository, TenantRepository
from .resolution import PlatformOperatorPrincipal, PlatformPermission
from .secrets import SecretStore

_TLS_REQUIRED_SSL_MODES = frozenset({"require", "verify-ca", "verify-full"})


def _sanitise_error(exc: BaseException, *secrets_to_redact: str | None) -> str:
    text = f"{type(exc).__name__}: {exc}".strip()
    for secret in secrets_to_redact:
        if secret:
            text = text.replace(secret, "<redacted>")
    return text[:1000]


@dataclass(frozen=True, slots=True)
class AdoptionVerificationResult:
    """Result of verifying an already-existing tenant PostgreSQL database."""

    connection: DatabaseConnection
    verified_database: str
    verified_user: str
    verified_at: datetime | None
    connection_activated: bool = False


class ExistingDatabaseAdoptionService:
    """Verify and adopt an already-existing tenant PostgreSQL database.

    Security invariants:
    * Reads existing metadata only from the Control Plane connection registry.
    * Resolves credentials only via ``secret_store.retrieve()`` (never calls
      ``create()`` or ``rotate()``).
    * Enforces TLS/SSL (``require``, ``verify-ca``, or ``verify-full``) and a
      bounded ``connect_timeout``.
    * Performs only read-only connectivity and identity checks (``SELECT 1,
      current_database(), current_user``); never executes DDL or writes to the
      tenant database.
    * Updates ``last_verified_at`` (and optionally ``status='active'``) ONLY
      after live verification succeeds.
    * Never logs or leaks passwords, tokens, or credential-bearing DSNs.
    """

    def __init__(
        self,
        control_connection: psycopg.Connection,
        secret_store: SecretStore,
        *,
        connections: ConnectionRegistryRepository | None = None,
        tenants: TenantRepository | None = None,
        connector: Callable[..., Any] | None = None,
        connect_timeout: int = 10,
    ) -> None:
        if not isinstance(connect_timeout, int) or isinstance(connect_timeout, bool) or not (1 <= connect_timeout <= 60):
            raise ValidationError("connect_timeout must be an integer between 1 and 60 seconds")
        self._control_conn = control_connection
        self._connections = connections or ConnectionRegistryRepository(control_connection)
        self._tenants = tenants or TenantRepository(control_connection, connections=self._connections)
        self._secret_store = secret_store
        self._connector = connector if connector is not None else psycopg.connect
        self._connect_timeout = connect_timeout

    def verify_existing_connection(
        self,
        tenant_id: UUID | str,
        *,
        expected_host: str | None = None,
        expected_port: int | None = None,
        expected_database_name: str | None = None,
        expected_db_user: str | None = None,
        expected_db_role: str | None = None,
        activate_connection: bool = False,
    ) -> AdoptionVerificationResult:
        """Verify an existing tenant DB connection and mark it verified on success.

        Note: matching ``expected_host``, ``expected_port``,
        ``current_database()``, and ``current_user`` validates the registered
        endpoint and role; it does not independently prove cloud-provider
        project identity beyond what the hostname/pooler username encodes.
        """
        tid = coerce_uuid(tenant_id, "tenant_id")
        conn_rec = self._connections.get_for_tenant(tid)

        if conn_rec.ssl_mode not in _TLS_REQUIRED_SSL_MODES:
            raise ProvisioningError(
                f"existing database adoption requires TLS/SSL mode in "
                f"{sorted(_TLS_REQUIRED_SSL_MODES)}, got '{conn_rec.ssl_mode}'"
            )

        if expected_host is not None and conn_rec.host != expected_host:
            raise ProvisioningError("registered connection host does not match expected host")
        if expected_port is not None and conn_rec.port != expected_port:
            raise ProvisioningError("registered connection port does not match expected port")
        if expected_database_name is not None and conn_rec.database_name != expected_database_name:
            raise ProvisioningError(
                "registered database_name does not match expected database_name"
            )
        if expected_db_user is not None and conn_rec.db_user != expected_db_user:
            raise ProvisioningError("registered db_user does not match expected db_user")

        # Resolve secret solely through the configured SecretStore (read-only).
        password = self._secret_store.retrieve(conn_rec.encrypted_password_ref)
        if not password:
            raise ProvisioningError("tenant database secret is empty or unavailable")

        conninfo = make_conninfo(
            host=conn_rec.host,
            port=conn_rec.port,
            dbname=conn_rec.database_name,
            user=conn_rec.db_user,
            sslmode=conn_rec.ssl_mode,
        )

        try:
            with self._connector(
                conninfo,
                password=password,
                autocommit=True,
                application_name="erasyntech-existing-db-verify",
                connect_timeout=self._connect_timeout,
            ) as tenant_conn:
                tenant_conn.execute("BEGIN READ ONLY")
                try:
                    row = tenant_conn.execute(
                        "SELECT 1, current_database(), current_user"
                    ).fetchone()
                finally:
                    try:
                        tenant_conn.execute("ROLLBACK")
                    except Exception:
                        pass
        except ProvisioningError:
            raise
        except Exception as exc:
            raise ProvisioningError(
                f"existing tenant database verification failed: {_sanitise_error(exc, password)}"
            ) from None

        if not row or len(row) < 3 or row[0] != 1:
            raise ProvisioningError("existing tenant database connectivity probe failed")

        actual_db, actual_user = str(row[1]), str(row[2])
        if actual_db != conn_rec.database_name:
            raise ProvisioningError(
                f"connected database identity mismatch (expected '{conn_rec.database_name}', got '{actual_db}')"
            )
        expected_role = expected_db_role if expected_db_role is not None else conn_rec.db_user
        if actual_user != expected_role:
            if expected_db_role is None:
                message = f"connected database user mismatch (expected '{expected_role}', got '{actual_user}')"
            else:
                message = f"connected database role mismatch (expected '{expected_role}', got '{actual_user}')"
            raise ProvisioningError(message)

        if self._control_conn is not None and activate_connection:
            with self._control_conn.transaction():
                updated = self._connections.mark_verified(tid)
                updated = self._connections.set_status(tid, ConnectionStatus.ACTIVE)
            activated = True
        else:
            updated = self._connections.mark_verified(tid)
            activated = False
            if activate_connection:
                updated = self._connections.set_status(tid, ConnectionStatus.ACTIVE)
                activated = True

        return AdoptionVerificationResult(
            connection=updated,
            verified_database=actual_db,
            verified_user=actual_user,
            verified_at=updated.last_verified_at,
            connection_activated=activated,
        )

    def activate_verified_tenant(
        self,
        principal: PlatformOperatorPrincipal,
        tenant_id: UUID | str,
    ) -> Tenant:
        """Activate a tenant through the existing validated lifecycle transition."""
        if PlatformPermission.MANAGE_TENANT_LIFECYCLE not in principal.permissions:
            raise PlatformAccessDenied(
                "principal lacks 'manage_tenant_lifecycle' permission"
            )
        tid = coerce_uuid(tenant_id, "tenant_id")
        return self._tenants.activate(tid)


__all__ = [
    "AdoptionVerificationResult",
    "ExistingDatabaseAdoptionService",
]
