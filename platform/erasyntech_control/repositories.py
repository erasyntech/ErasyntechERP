"""Repository layer for the central SaaS control database.

All SQL is parameterised. Repositories never return database credentials; the
connection registry exposes only an external secret-store reference.

Tenant isolation note: the control database does not yet use row-level
security because the enforcement location is undecided (ADR-003 is Proposed).
Tenant-scoped reads must therefore go through :class:`TenantResolver`, which
authorises the request against the authenticated principal.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any
from uuid import UUID, uuid4

import psycopg
from psycopg import errors as pg_errors
from psycopg.types.json import Jsonb

from .errors import (
    ControlDatabaseError,
    DuplicateEntityError,
    InvalidTransitionError,
    NotFoundError,
    TenantUnavailable,
    ValidationError,
)
from .lifecycle import TenantStatus, ensure_transition
from .models import (
    ConnectionStatus,
    Customer,
    CustomerStatus,
    DatabaseConnection,
    Tenant,
    coerce_uuid,
)
from . import validation


class CustomerRepository:
    def __init__(self, connection: psycopg.Connection) -> None:
        self._conn = connection

    def create(
        self,
        *,
        legal_name: object,
        primary_contact_email: object,
        trade_name: object | None = None,
        registration_number: object | None = None,
        tax_id: object | None = None,
        primary_contact_phone: object | None = None,
        billing_address: dict[str, Any] | None = None,
    ) -> Customer:
        params = {
            "customer_id": uuid4(),
            "legal_name": validation.validate_legal_name(legal_name),
            "trade_name": validation.validate_trade_name(trade_name),
            "registration_number": validation.validate_optional_text(
                registration_number, "registration_number", max_length=100
            ),
            "tax_id": validation.validate_optional_text(tax_id, "tax_id", max_length=50),
            "primary_contact_email": validation.validate_email(primary_contact_email),
            "primary_contact_phone": validation.validate_optional_text(
                primary_contact_phone, "primary_contact_phone", max_length=50
            ),
            "billing_address": Jsonb(billing_address) if billing_address is not None else None,
        }
        try:
            with self._conn.transaction():
                row = self._conn.execute(
                    """
                    insert into customer (
                        customer_id, legal_name, trade_name, registration_number,
                        tax_id, primary_contact_email, primary_contact_phone,
                        billing_address
                    ) values (
                        %(customer_id)s, %(legal_name)s, %(trade_name)s,
                        %(registration_number)s, %(tax_id)s,
                        %(primary_contact_email)s, %(primary_contact_phone)s,
                        %(billing_address)s
                    )
                    returning *
                    """,
                    params,
                ).fetchone()
        except pg_errors.UniqueViolation as exc:
            if exc.diag.constraint_name == "customer_registration_number_key":
                raise DuplicateEntityError(
                    f"registration_number '{params['registration_number']}' "
                    "is already registered"
                ) from exc
            raise DuplicateEntityError("customer already exists") from exc
        except pg_errors.ForeignKeyViolation as exc:  # pragma: no cover - defensive
            raise NotFoundError("customer could not be created") from exc
        if row is None:  # pragma: no cover - insert always returns a row
            raise ControlDatabaseError("customer insert returned no row")
        return Customer.from_row(row)

    def get(self, customer_id: UUID | str) -> Customer:
        identifier = coerce_uuid(customer_id, "customer_id")
        row = self._conn.execute(
            "select * from customer where customer_id = %s", (identifier,)
        ).fetchone()
        if row is None:
            raise NotFoundError(f"customer {identifier} not found")
        return Customer.from_row(row)


class ConnectionRegistryRepository:
    def __init__(self, connection: psycopg.Connection) -> None:
        self._conn = connection

    def register(
        self,
        *,
        tenant_id: UUID | str,
        host: object,
        database_name: object,
        db_user: object,
        encrypted_password_ref: object,
        port: object = 5432,
        ssl_mode: object = "require",
        pool_size: object = 10,
        pool_timeout: object = 30,
        is_primary: bool = True,
        verified_at: datetime | None = None,
    ) -> DatabaseConnection:
        params = {
            "connection_id": uuid4(),
            "tenant_id": coerce_uuid(tenant_id, "tenant_id"),
            "host": validation.validate_host(host),
            "port": validation.validate_port(port),
            "database_name": validation.validate_database_name(database_name),
            "db_user": validation.validate_db_user(db_user),
            "encrypted_password_ref": validation.validate_secret_reference(
                encrypted_password_ref
            ),
            "ssl_mode": validation.validate_ssl_mode(ssl_mode),
            "pool_size": validation.validate_pool_size(pool_size),
            "pool_timeout": validation.validate_pool_timeout(pool_timeout),
            "is_primary": bool(is_primary),
            "last_verified_at": verified_at,
        }
        try:
            with self._conn.transaction():
                row = self._conn.execute(
                    """
                    insert into database_connection (
                        connection_id, tenant_id, host, port, database_name,
                        db_user, encrypted_password_ref, ssl_mode, pool_size,
                        pool_timeout, is_primary, last_verified_at
                    ) values (
                        %(connection_id)s, %(tenant_id)s, %(host)s, %(port)s,
                        %(database_name)s, %(db_user)s,
                        %(encrypted_password_ref)s, %(ssl_mode)s,
                        %(pool_size)s, %(pool_timeout)s, %(is_primary)s,
                        %(last_verified_at)s
                    )
                    returning *
                    """,
                    params,
                ).fetchone()
        except pg_errors.UniqueViolation as exc:
            raise DuplicateEntityError(
                "a database connection is already registered for this tenant"
            ) from exc
        except pg_errors.ForeignKeyViolation as exc:
            raise NotFoundError(f"tenant {params['tenant_id']} not found") from exc
        if row is None:  # pragma: no cover - insert always returns a row
            raise ControlDatabaseError("connection insert returned no row")
        return DatabaseConnection.from_row(row)

    def get_for_tenant(self, tenant_id: UUID | str) -> DatabaseConnection:
        identifier = coerce_uuid(tenant_id, "tenant_id")
        row = self._conn.execute(
            "select * from database_connection where tenant_id = %s", (identifier,)
        ).fetchone()
        if row is None:
            raise NotFoundError(
                f"no database connection registered for tenant {identifier}"
            )
        return DatabaseConnection.from_row(row)

    def set_status(
        self, tenant_id: UUID | str, status: ConnectionStatus | str
    ) -> DatabaseConnection:
        identifier = coerce_uuid(tenant_id, "tenant_id")
        try:
            target = ConnectionStatus(status)
        except ValueError as exc:
            raise ValidationError(f"unknown connection status: {status!r}") from exc
        row = self._conn.execute(
            """
            update database_connection
               set status = %s
             where tenant_id = %s
            returning *
            """,
            (target.value, identifier),
        ).fetchone()
        if row is None:
            raise NotFoundError(
                f"no database connection registered for tenant {identifier}"
            )
        return DatabaseConnection.from_row(row)

    def mark_verified(self, tenant_id: UUID | str) -> DatabaseConnection:
        identifier = coerce_uuid(tenant_id, "tenant_id")
        row = self._conn.execute(
            """
            update database_connection
               set last_verified_at = now()
             where tenant_id = %s
            returning *
            """,
            (identifier,),
        ).fetchone()
        if row is None:
            raise NotFoundError(
                f"no database connection registered for tenant {identifier}"
            )
        return DatabaseConnection.from_row(row)


class TenantRepository:
    def __init__(
        self,
        connection: psycopg.Connection,
        connections: ConnectionRegistryRepository | None = None,
    ) -> None:
        self._conn = connection
        self._connections = connections or ConnectionRegistryRepository(connection)

    def create(
        self,
        *,
        customer_id: UUID | str,
        tenant_code: object,
        display_name: object,
        industry_id: object,
        timezone: object = "UTC",
        default_currency: object = "BDT",
        default_language: object = "en",
        industry_package_code: object | None = None,
    ) -> Tenant:
        params = {
            "tenant_id": uuid4(),
            "customer_id": coerce_uuid(customer_id, "customer_id"),
            "tenant_code": validation.validate_tenant_code(tenant_code),
            "display_name": validation.validate_display_name(display_name),
            "industry_id": validation.validate_industry_id(industry_id),
            "industry_package_code": validation.validate_package_code(
                industry_package_code
            ),
            "timezone": validation.validate_timezone(timezone),
            "default_currency": validation.validate_currency(default_currency),
            "default_language": validation.validate_language(default_language),
        }
        try:
            with self._conn.transaction():
                row = self._conn.execute(
                    """
                    insert into tenant (
                        tenant_id, customer_id, tenant_code, display_name,
                        industry_id, industry_package_code, timezone,
                        default_currency, default_language
                    ) values (
                        %(tenant_id)s, %(customer_id)s, %(tenant_code)s,
                        %(display_name)s, %(industry_id)s,
                        %(industry_package_code)s, %(timezone)s,
                        %(default_currency)s, %(default_language)s
                    )
                    returning *
                    """,
                    params,
                ).fetchone()
        except pg_errors.UniqueViolation as exc:
            raise DuplicateEntityError(
                f"tenant_code '{params['tenant_code']}' is already in use"
            ) from exc
        except pg_errors.ForeignKeyViolation as exc:
            raise NotFoundError(f"customer {params['customer_id']} not found") from exc
        if row is None:  # pragma: no cover - insert always returns a row
            raise ControlDatabaseError("tenant insert returned no row")
        return Tenant.from_row(row)

    def get(self, tenant_id: UUID | str) -> Tenant:
        identifier = coerce_uuid(tenant_id, "tenant_id")
        row = self._conn.execute(
            "select * from tenant where tenant_id = %s", (identifier,)
        ).fetchone()
        if row is None:
            raise NotFoundError(f"tenant {identifier} not found")
        return Tenant.from_row(row)

    def find_by_code(self, tenant_code: object) -> Tenant:
        code = validation.validate_tenant_code(tenant_code)
        row = self._conn.execute(
            "select * from tenant where tenant_code = %s", (code,)
        ).fetchone()
        if row is None:
            raise NotFoundError(f"tenant '{code}' not found")
        return Tenant.from_row(row)

    def list_for_customer(self, customer_id: UUID | str) -> list[Tenant]:
        identifier = coerce_uuid(customer_id, "customer_id")
        rows = self._conn.execute(
            "select * from tenant where customer_id = %s order by tenant_code",
            (identifier,),
        ).fetchall()
        return [Tenant.from_row(row) for row in rows]

    def transition(self, tenant_id: UUID | str, target: TenantStatus | str) -> Tenant:
        identifier = coerce_uuid(tenant_id, "tenant_id")
        try:
            target_status = TenantStatus(target)
        except ValueError as exc:
            raise ValidationError(f"unknown tenant status: {target!r}") from exc

        current = self.get(identifier)
        ensure_transition(current.status, target_status)

        if target_status is TenantStatus.ACTIVE:
            try:
                connection = self._connections.get_for_tenant(identifier)
            except NotFoundError as exc:
                raise TenantUnavailable(
                    f"tenant {identifier} has no registered database connection"
                ) from exc
            if connection.status is not ConnectionStatus.ACTIVE:
                raise TenantUnavailable(
                    f"tenant database connection is '{connection.status.value}'"
                )
            if connection.last_verified_at is None:
                raise TenantUnavailable(
                    f"tenant {identifier} database connection has not been verified"
                )

        row = self._conn.execute(
            """
            update tenant
               set status = %s,
                   activated_at = case
                       when %s = 'active' then coalesce(activated_at, now())
                       else activated_at
                   end
             where tenant_id = %s and status = %s
            returning *
            """,
            (target_status.value, target_status.value, identifier, current.status.value),
        ).fetchone()
        if row is None:
            latest = self.get(identifier)
            raise InvalidTransitionError(
                f"tenant status changed concurrently from "
                f"'{current.status.value}' to '{latest.status.value}'"
            )
        return Tenant.from_row(row)

    def activate(self, tenant_id: UUID | str) -> Tenant:
        return self.transition(tenant_id, TenantStatus.ACTIVE)

    def suspend(self, tenant_id: UUID | str) -> Tenant:
        return self.transition(tenant_id, TenantStatus.SUSPENDED)


__all__ = [
    "CustomerRepository",
    "ConnectionRegistryRepository",
    "TenantRepository",
    "CustomerStatus",
]
