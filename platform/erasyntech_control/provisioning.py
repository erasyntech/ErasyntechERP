"""Tenant PostgreSQL database provisioning workflow (Phase 6, D-02..D-10, CFG-01..CFG-04)."""

from __future__ import annotations

import os
import secrets
import zlib
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from pathlib import Path
from typing import Any, Callable, Protocol, runtime_checkable
from uuid import UUID, uuid4

import psycopg
from psycopg import errors as pg_errors
from psycopg import sql
from psycopg.conninfo import make_conninfo
from psycopg.rows import dict_row

from . import validation
from .errors import (
    ControlDatabaseError,
    DuplicateEntityError,
    NotFoundError,
    PlatformAccessDenied,
    ProvisioningCleanupError,
    ProvisioningConflictError,
    ProvisioningError,
    SecretStoreError,
    ValidationError,
)
from .lifecycle import TenantStatus
from .models import ConnectionStatus, CustomerStatus, DatabaseConnection, Tenant, coerce_uuid
from .repositories import ConnectionRegistryRepository, CustomerRepository, TenantRepository
from .resolution import PlatformOperatorPrincipal, PlatformPermission
from .secrets import FileSecretStore, SecretStore

_LOCK_NAMESPACE_INT = 0x45525001


class ProvisioningAttemptStatus(str, Enum):
    REQUESTED = "requested"
    SECRET_STORED = "secret_stored"
    ROLE_CREATED = "role_created"
    DATABASE_CREATED = "database_created"
    GRANTS_APPLIED = "grants_applied"
    VERIFIED = "verified"
    CLEANING_UP = "cleaning_up"
    COMPLETED = "completed"
    FAILED = "failed"


class CleanupStatus(str, Enum):
    NOT_NEEDED = "not_needed"
    PENDING = "pending"
    SUCCEEDED = "succeeded"
    FAILED = "failed"


@dataclass(frozen=True, slots=True)
class ProvisioningConfig:
    """Approved provisioning configuration (D-02, D-03, D-04, CFG-01..CFG-04)."""

    admin_dsn: str = field(repr=False)
    admin_password_ref: str = field(repr=False)
    db_prefix: str
    secret_file_dir: Path
    tenant_host: str
    tenant_port: int
    tenant_ssl_mode: str
    connect_timeout: int = 10

    def __post_init__(self) -> None:
        object.__setattr__(
            self,
            "admin_dsn",
            validation.validate_dsn_no_inline_password(
                self.admin_dsn, field="ERASYNTECH_TENANT_ADMIN_DSN"
            ),
        )
        object.__setattr__(
            self,
            "admin_password_ref",
            validation.validate_secret_reference(self.admin_password_ref),
        )
        object.__setattr__(self, "db_prefix", validation.validate_prefix(self.db_prefix))
        object.__setattr__(
            self, "tenant_host", validation.validate_host(self.tenant_host)
        )
        object.__setattr__(
            self, "tenant_port", validation.validate_port(self.tenant_port)
        )
        object.__setattr__(
            self, "tenant_ssl_mode", validation.validate_ssl_mode(self.tenant_ssl_mode)
        )
        secret_dir = Path(self.secret_file_dir)
        if not secret_dir.is_absolute():
            raise ValidationError("ERASYNTECH_SECRET_FILE_DIR must be an absolute path")
        object.__setattr__(self, "secret_file_dir", secret_dir)

    @classmethod
    def from_env(cls, *, connect_timeout: int = 10) -> "ProvisioningConfig":
        def _req(var: str) -> str:
            val = os.environ.get(var, "").strip()
            if not val:
                raise ControlDatabaseError(
                    f"required environment variable {var} is not set"
                )
            return val

        raw_port = _req("ERASYNTECH_TENANT_DB_PORT")
        try:
            port = int(raw_port)
        except ValueError as exc:
            raise ValidationError("ERASYNTECH_TENANT_DB_PORT must be an integer") from exc

        return cls(
            admin_dsn=_req("ERASYNTECH_TENANT_ADMIN_DSN"),
            admin_password_ref=_req("ERASYNTECH_TENANT_ADMIN_PASSWORD_REF"),
            db_prefix=_req("ERASYNTECH_TENANT_DB_PREFIX"),
            secret_file_dir=Path(_req("ERASYNTECH_SECRET_FILE_DIR")),
            tenant_host=_req("ERASYNTECH_TENANT_DB_HOST"),
            tenant_port=port,
            tenant_ssl_mode=_req("ERASYNTECH_TENANT_DB_SSL_MODE"),
            connect_timeout=connect_timeout,
        )

    def __repr__(self) -> str:
        return (
            "ProvisioningConfig(admin_dsn='<redacted>', "
            "admin_password_ref='<redacted>', "
            f"db_prefix={self.db_prefix!r}, "
            f"tenant_host={self.tenant_host!r}, "
            f"tenant_port={self.tenant_port!r}, "
            f"tenant_ssl_mode={self.tenant_ssl_mode!r})"
        )


@dataclass(frozen=True, slots=True)
class ProvisioningAttempt:
    attempt_id: UUID
    tenant_id: UUID
    state: ProvisioningAttemptStatus
    current_step: str
    requested_by: str
    target_host: str
    target_port: int
    target_database_name: str
    target_role_name: str
    target_secret_ref: str | None
    failure_reason: str | None
    cleanup_status: CleanupStatus
    cleanup_error: str | None
    requested_at: datetime
    updated_at: datetime
    completed_at: datetime | None

    @classmethod
    def from_row(cls, row: dict[str, Any]) -> "ProvisioningAttempt":
        return cls(
            attempt_id=row["attempt_id"],
            tenant_id=row["tenant_id"],
            state=ProvisioningAttemptStatus(row["state"]),
            current_step=row["current_step"],
            requested_by=row["requested_by"],
            target_host=row["target_host"],
            target_port=row["target_port"],
            target_database_name=row["target_database_name"],
            target_role_name=row["target_role_name"],
            target_secret_ref=row["target_secret_ref"],
            failure_reason=row["failure_reason"],
            cleanup_status=CleanupStatus(row["cleanup_status"]),
            cleanup_error=row["cleanup_error"],
            requested_at=row["requested_at"],
            updated_at=row["updated_at"],
            completed_at=row["completed_at"],
        )

    def __repr__(self) -> str:
        return (
            f"ProvisioningAttempt(attempt_id={self.attempt_id!r}, "
            f"tenant_id={self.tenant_id!r}, state={self.state.value!r}, "
            f"current_step={self.current_step!r}, "
            f"target_database_name={self.target_database_name!r}, "
            f"cleanup_status={self.cleanup_status.value!r})"
        )


@dataclass(frozen=True, slots=True)
class ProvisioningResult:
    attempt: ProvisioningAttempt
    connection: DatabaseConnection
    already_provisioned: bool = False


@dataclass(frozen=True, slots=True)
class CleanupResult:
    attempt: ProvisioningAttempt
    database_dropped: bool
    role_dropped: bool


def derive_and_validate_target_names(
    tenant_code: str,
    prefix: str,
    *,
    control_db_name: str | None = None,
) -> tuple[str, str]:
    """Derive and validate D-03 database and role names (never truncate)."""

    clean_code = validation.validate_tenant_code(tenant_code)
    clean_prefix = validation.validate_prefix(prefix)
    derived = f"{clean_prefix}{clean_code.replace('-', '_')}"
    database_name = validation.validate_database_name(derived)
    role_name = validation.validate_provisioning_role_name(derived)
    validation.validate_reserved_pg_name(database_name, control_db_name=control_db_name)
    validation.validate_reserved_pg_name(role_name, control_db_name=control_db_name)
    return database_name, role_name


def _sanitise_error(exc: BaseException, *secrets_to_redact: str | None) -> str:
    text = f"{type(exc).__name__}: {exc}".strip()
    for secret in secrets_to_redact:
        if secret:
            text = text.replace(secret, "<redacted>")
    return text[:1000]


@runtime_checkable
class DatabaseAdminAdapter(Protocol):
    """Thin privileged-DDL adapter interface (no business flow or ledger writes)."""

    def ensure_role(self, role_name: str, password: str) -> None:
        ...

    def ensure_empty_database(self, database_name: str, role_name: str) -> None:
        ...

    def verify_tenant_connection(
        self,
        *,
        host: str,
        port: int,
        ssl_mode: str,
        database_name: str,
        role_name: str,
        password: str,
    ) -> None:
        ...

    def drop_database_no_force(self, database_name: str, owner_role_name: str) -> None:
        ...

    def drop_role(self, role_name: str) -> None:
        ...


class PostgresAdminAdapter:
    """PostgreSQL 18.6 non-superuser provisioning adapter (D-02, D-08, D-09)."""

    def __init__(
        self,
        admin_dsn: str,
        admin_password_ref: str,
        secret_store: SecretStore,
        *,
        connect_timeout: int = 10,
    ) -> None:
        self._admin_dsn = validation.validate_dsn_no_inline_password(
            admin_dsn, field="ERASYNTECH_TENANT_ADMIN_DSN"
        )
        self._admin_password_ref = validation.validate_secret_reference(
            admin_password_ref
        )
        self._secret_store = secret_store
        self._connect_timeout = connect_timeout

    def _connect_admin(self) -> psycopg.Connection:
        admin_password = self._secret_store.retrieve(self._admin_password_ref)
        try:
            return psycopg.connect(
                self._admin_dsn,
                password=admin_password,
                autocommit=True,
                application_name="erasyntech-provisioner",
                connect_timeout=self._connect_timeout,
            )
        except Exception as exc:
            raise ProvisioningError(
                f"admin database connection failed: {_sanitise_error(exc, admin_password)}"
            ) from None

    def ensure_role(self, role_name: str, password: str) -> None:
        validation.validate_provisioning_role_name(role_name)
        try:
            with self._connect_admin() as conn:
                admin_user = conn.execute("select current_user").fetchone()[0]
                exists = conn.execute(
                    "select 1 from pg_roles where rolname = %s", (role_name,)
                ).fetchone()
                if exists is None:
                    conn.execute(
                        sql.SQL(
                            "create role {} with login nosuperuser nocreatedb "
                            "nocreaterole noreplication nobypassrls password {}"
                        ).format(sql.Identifier(role_name), sql.Literal(password))
                    )
                else:
                    conn.execute(
                        sql.SQL("alter role {} with login password {}").format(
                            sql.Identifier(role_name), sql.Literal(password)
                        )
                    )
                conn.execute(
                    sql.SQL("grant {} to {} with set true, inherit false").format(
                        sql.Identifier(role_name), sql.Identifier(admin_user)
                    )
                )
        except ProvisioningError:
            raise
        except Exception as exc:
            raise ProvisioningError(
                f"failed to ensure tenant role '{role_name}': {_sanitise_error(exc, password)}"
            ) from None

    def ensure_empty_database(self, database_name: str, role_name: str) -> None:
        validation.validate_database_name(database_name)
        validation.validate_provisioning_role_name(role_name)
        try:
            with self._connect_admin() as conn:
                exists = conn.execute(
                    "select 1 from pg_database where datname = %s", (database_name,)
                ).fetchone()
                if exists is None:
                    conn.execute(
                        sql.SQL(
                            "create database {} owner {} encoding 'UTF8' template template0"
                        ).format(sql.Identifier(database_name), sql.Identifier(role_name))
                    )
                conn.execute(sql.SQL("set role {}").format(sql.Identifier(role_name)))
                try:
                    conn.execute(
                        sql.SQL("revoke all on database {} from public").format(
                            sql.Identifier(database_name)
                        )
                    )
                finally:
                    conn.execute("reset role")
        except ProvisioningError:
            raise
        except Exception as exc:
            raise ProvisioningError(
                f"failed to create empty tenant database '{database_name}': {_sanitise_error(exc)}"
            ) from None

    def verify_tenant_connection(
        self,
        *,
        host: str,
        port: int,
        ssl_mode: str,
        database_name: str,
        role_name: str,
        password: str,
    ) -> None:
        conninfo = make_conninfo(
            host=host,
            port=port,
            dbname=database_name,
            user=role_name,
            sslmode=ssl_mode,
        )
        try:
            with psycopg.connect(
                conninfo,
                password=password,
                autocommit=True,
                application_name="erasyntech-verify",
                connect_timeout=self._connect_timeout,
            ) as conn:
                row = conn.execute(
                    """
                    select current_database(),
                           current_user,
                           (select rolsuper from pg_roles where rolname = current_user),
                           (select rolcreatedb from pg_roles where rolname = current_user),
                           (select rolcreaterole from pg_roles where rolname = current_user)
                    """
                ).fetchone()
                if row is None or row[0] != database_name or row[1] != role_name:
                    raise ProvisioningError("tenant verification identity mismatch")
                if row[2] or row[3] or row[4]:
                    raise ProvisioningError(
                        "tenant role must not hold superuser, createdb, or createrole"
                    )
                conn.execute("create temp table _erasyntech_verify_probe(id int)")
        except ProvisioningError:
            raise
        except Exception as exc:
            raise ProvisioningError(
                f"tenant connection verification failed: {_sanitise_error(exc, password)}"
            ) from None

    def drop_database_no_force(self, database_name: str, owner_role_name: str) -> None:
        validation.validate_database_name(database_name)
        validation.validate_provisioning_role_name(owner_role_name)
        try:
            with self._connect_admin() as conn:
                exists = conn.execute(
                    "select 1 from pg_database where datname = %s", (database_name,)
                ).fetchone()
                if exists is None:
                    return
                role_exists = conn.execute(
                    "select 1 from pg_roles where rolname = %s", (owner_role_name,)
                ).fetchone()
                if role_exists is not None:
                    admin_user = conn.execute("select current_user").fetchone()[0]
                    conn.execute(
                        sql.SQL("grant {} to {} with set true, inherit false").format(
                            sql.Identifier(owner_role_name), sql.Identifier(admin_user)
                        )
                    )
                    conn.execute(
                        sql.SQL("set role {}").format(sql.Identifier(owner_role_name))
                    )
                try:
                    conn.execute(
                        sql.SQL("drop database if exists {}").format(
                            sql.Identifier(database_name)
                        )
                    )
                finally:
                    if role_exists is not None:
                        conn.execute("reset role")
        except pg_errors.ObjectInUse as exc:
            raise ProvisioningCleanupError(
                f"database '{database_name}' is in use and was not force-dropped: "
                f"{_sanitise_error(exc)}"
            ) from None
        except ProvisioningError:
            raise
        except Exception as exc:
            raise ProvisioningCleanupError(
                f"failed to drop database '{database_name}': {_sanitise_error(exc)}"
            ) from None

    def drop_role(self, role_name: str) -> None:
        validation.validate_provisioning_role_name(role_name)
        try:
            with self._connect_admin() as conn:
                exists = conn.execute(
                    "select 1 from pg_roles where rolname = %s", (role_name,)
                ).fetchone()
                if exists is None:
                    return
                admin_user = conn.execute("select current_user").fetchone()[0]
                conn.execute(
                    sql.SQL("revoke {} from {}").format(
                        sql.Identifier(role_name), sql.Identifier(admin_user)
                    )
                )
                conn.execute(
                    sql.SQL("drop role if exists {}").format(sql.Identifier(role_name))
                )
        except Exception as exc:
            raise ProvisioningCleanupError(
                f"failed to drop role '{role_name}': {_sanitise_error(exc)}"
            ) from None

    def __repr__(self) -> str:
        return "PostgresAdminAdapter(admin_dsn='<redacted>')"


class ProvisioningAttemptRepository:
    """Append-only attempt ledger repository (Migration 004)."""

    def __init__(self, connection: psycopg.Connection) -> None:
        self._conn = connection

    def create(
        self,
        *,
        tenant_id: UUID | str,
        requested_by: str,
        target_host: str,
        target_port: int,
        target_database_name: str,
        target_role_name: str,
    ) -> ProvisioningAttempt:
        params = {
            "attempt_id": uuid4(),
            "tenant_id": coerce_uuid(tenant_id, "tenant_id"),
            "requested_by": requested_by.strip(),
            "target_host": validation.validate_host(target_host),
            "target_port": validation.validate_port(target_port),
            "target_database_name": validation.validate_database_name(target_database_name),
            "target_role_name": validation.validate_provisioning_role_name(target_role_name),
        }
        try:
            with self._conn.transaction():
                row = self._conn.execute(
                    """
                    insert into tenant_provisioning_attempt (
                        attempt_id, tenant_id, state, current_step, requested_by,
                        target_host, target_port, target_database_name, target_role_name
                    ) values (
                        %(attempt_id)s, %(tenant_id)s, 'requested', 'requested',
                        %(requested_by)s, %(target_host)s, %(target_port)s,
                        %(target_database_name)s, %(target_role_name)s
                    )
                    returning *
                    """,
                    params,
                ).fetchone()
        except pg_errors.UniqueViolation as exc:
            raise ProvisioningConflictError(
                f"tenant {params['tenant_id']} already has an active provisioning attempt"
            ) from exc
        except pg_errors.ForeignKeyViolation as exc:
            raise NotFoundError(f"tenant {params['tenant_id']} not found") from exc
        if row is None:  # pragma: no cover
            raise ControlDatabaseError("attempt insert returned no row")
        return ProvisioningAttempt.from_row(row)

    def get(self, attempt_id: UUID | str) -> ProvisioningAttempt:
        identifier = coerce_uuid(attempt_id, "attempt_id")
        row = self._conn.execute(
            "select * from tenant_provisioning_attempt where attempt_id = %s",
            (identifier,),
        ).fetchone()
        if row is None:
            raise NotFoundError(f"provisioning attempt {identifier} not found")
        return ProvisioningAttempt.from_row(row)

    def find_active_for_tenant(
        self, tenant_id: UUID | str
    ) -> ProvisioningAttempt | None:
        identifier = coerce_uuid(tenant_id, "tenant_id")
        row = self._conn.execute(
            """
            select * from tenant_provisioning_attempt
             where tenant_id = %s
               and state not in ('completed', 'failed')
             order by requested_at desc
             limit 1
            """,
            (identifier,),
        ).fetchone()
        return ProvisioningAttempt.from_row(row) if row is not None else None

    def find_latest_for_tenant(
        self, tenant_id: UUID | str
    ) -> ProvisioningAttempt | None:
        identifier = coerce_uuid(tenant_id, "tenant_id")
        row = self._conn.execute(
            """
            select * from tenant_provisioning_attempt
             where tenant_id = %s
             order by requested_at desc
             limit 1
            """,
            (identifier,),
        ).fetchone()
        return ProvisioningAttempt.from_row(row) if row is not None else None

    def list_for_tenant(self, tenant_id: UUID | str) -> list[ProvisioningAttempt]:
        identifier = coerce_uuid(tenant_id, "tenant_id")
        rows = self._conn.execute(
            """
            select * from tenant_provisioning_attempt
             where tenant_id = %s
             order by requested_at asc
            """,
            (identifier,),
        ).fetchall()
        return [ProvisioningAttempt.from_row(row) for row in rows]

    def advance_step(
        self,
        attempt_id: UUID | str,
        state: ProvisioningAttemptStatus,
        current_step: str,
        *,
        target_secret_ref: str | None = None,
    ) -> ProvisioningAttempt:
        identifier = coerce_uuid(attempt_id, "attempt_id")
        secret_ref = (
            validation.validate_secret_reference(target_secret_ref)
            if target_secret_ref is not None
            else None
        )
        with self._conn.transaction():
            row = self._conn.execute(
                """
                update tenant_provisioning_attempt
                   set state = %s,
                       current_step = %s,
                       target_secret_ref = coalesce(%s, target_secret_ref)
                 where attempt_id = %s
                returning *
                """,
                (state.value, current_step, secret_ref, identifier),
            ).fetchone()
        if row is None:
            raise NotFoundError(f"provisioning attempt {identifier} not found")
        return ProvisioningAttempt.from_row(row)

    def mark_cleaning_up(self, attempt_id: UUID | str) -> ProvisioningAttempt:
        identifier = coerce_uuid(attempt_id, "attempt_id")
        with self._conn.transaction():
            row = self._conn.execute(
                """
                update tenant_provisioning_attempt
                   set state = 'cleaning_up',
                       cleanup_status = 'pending'
                 where attempt_id = %s
                   and state <> 'completed'
                returning *
                """,
                (identifier,),
            ).fetchone()
        if row is None:
            raise NotFoundError(f"non-completed attempt {identifier} not found")
        return ProvisioningAttempt.from_row(row)

    def mark_failed(
        self,
        attempt_id: UUID | str,
        *,
        failure_reason: str,
        cleanup_status: CleanupStatus,
        cleanup_error: str | None = None,
    ) -> ProvisioningAttempt:
        identifier = coerce_uuid(attempt_id, "attempt_id")
        with self._conn.transaction():
            row = self._conn.execute(
                """
                update tenant_provisioning_attempt
                   set state = 'failed',
                       failure_reason = coalesce(failure_reason, %s),
                       cleanup_status = %s,
                       cleanup_error = %s
                 where attempt_id = %s
                   and state <> 'completed'
                returning *
                """,
                (
                    failure_reason[:1000],
                    cleanup_status.value,
                    cleanup_error[:1000] if cleanup_error else None,
                    identifier,
                ),
            ).fetchone()
        if row is None:
            raise NotFoundError(f"non-completed attempt {identifier} not found")
        return ProvisioningAttempt.from_row(row)

    def mark_completed(self, attempt_id: UUID | str) -> ProvisioningAttempt:
        identifier = coerce_uuid(attempt_id, "attempt_id")
        with self._conn.transaction():
            row = self._conn.execute(
                """
                update tenant_provisioning_attempt
                   set state = 'completed',
                       current_step = 'completed',
                       completed_at = now()
                 where attempt_id = %s
                returning *
                """,
                (identifier,),
            ).fetchone()
        if row is None:
            raise NotFoundError(f"provisioning attempt {identifier} not found")
        return ProvisioningAttempt.from_row(row)


def _tenant_lock_key(tenant_id: UUID) -> int:
    # Signed 32-bit int4 deterministic across processes (matches PostgreSQL int4 range)
    unsigned = zlib.crc32(tenant_id.bytes)
    return unsigned - 0x100000000 if unsigned >= 0x80000000 else unsigned


class TenantProvisioningService:
    """Library-based tenant provisioning orchestrator (D-05..D-10)."""

    def __init__(
        self,
        control_connection: psycopg.Connection,
        config: ProvisioningConfig,
        *,
        secret_store: SecretStore | None = None,
        admin_adapter: DatabaseAdminAdapter | None = None,
        lock_connection_factory: Callable[[], psycopg.Connection] | None = None,
    ) -> None:
        self._conn = control_connection
        self._config = config
        self._secret_store = secret_store or FileSecretStore(config.secret_file_dir)
        self._admin = admin_adapter or PostgresAdminAdapter(
            config.admin_dsn,
            config.admin_password_ref,
            self._secret_store,
            connect_timeout=config.connect_timeout,
        )
        self._lock_conn_factory = lock_connection_factory
        self._tenants = TenantRepository(control_connection)
        self._customers = CustomerRepository(control_connection)
        self._connections = ConnectionRegistryRepository(control_connection)
        self._attempts = ProvisioningAttemptRepository(control_connection)

    def _require_operator(
        self, principal: object, permission: PlatformPermission
    ) -> PlatformOperatorPrincipal:
        if not isinstance(principal, PlatformOperatorPrincipal):
            raise PlatformAccessDenied("authenticated platform operator is required")
        if permission not in principal.permissions:
            raise PlatformAccessDenied(
                f"platform operator lacks '{permission.value}' permission"
            )
        return principal

    def _control_db_name(self) -> str:
        row = self._conn.execute("select current_database()").fetchone()
        if isinstance(row, dict):
            return str(row["current_database"])
        return str(row[0])

    def _acquire_session_lock(
        self, tenant_id: UUID
    ) -> tuple[psycopg.Connection, bool, int]:
        lock_key = _tenant_lock_key(tenant_id)
        if self._lock_conn_factory is not None:
            lock_conn = self._lock_conn_factory()
            owns_conn = True
        else:
            lock_conn = self._conn
            owns_conn = False
        row = lock_conn.execute(
            "select pg_try_advisory_lock(%s, %s)",
            (_LOCK_NAMESPACE_INT, lock_key),
        ).fetchone()
        acquired = bool(
            row["pg_try_advisory_lock"] if isinstance(row, dict) else row[0]
        )
        if not acquired:
            if owns_conn:
                lock_conn.close()
            raise ProvisioningConflictError(
                f"provisioning or cleanup is already in progress for tenant {tenant_id}"
            )
        return lock_conn, owns_conn, lock_key

    def _release_session_lock(
        self, lock_conn: psycopg.Connection, owns_conn: bool, lock_key: int
    ) -> None:
        try:
            if not lock_conn.closed:
                lock_conn.execute(
                    "select pg_advisory_unlock(%s, %s)",
                    (_LOCK_NAMESPACE_INT, lock_key),
                )
        finally:
            if owns_conn and not lock_conn.closed:
                lock_conn.close()

    def _execute_guarded_cleanup(
        self, attempt: ProvisioningAttempt, *, control_db_name: str
    ) -> tuple[CleanupStatus, str | None, bool, bool]:
        if attempt.state is ProvisioningAttemptStatus.COMPLETED:
            raise ProvisioningCleanupError("cannot clean up a completed attempt")
        tenant = self._tenants.get(attempt.tenant_id)
        if tenant.status is not TenantStatus.PROVISIONING:
            raise ProvisioningCleanupError(
                f"cannot clean up attempt while tenant status is '{tenant.status.value}'"
            )
        try:
            existing_conn = self._connections.get_for_tenant(attempt.tenant_id)
            if existing_conn.status is ConnectionStatus.ACTIVE:
                raise ProvisioningCleanupError(
                    "cannot clean up while an active database_connection exists"
                )
        except NotFoundError:
            pass

        db_name = validation.validate_database_name(attempt.target_database_name)
        role_name = validation.validate_provisioning_role_name(attempt.target_role_name)
        validation.validate_reserved_pg_name(db_name, control_db_name=control_db_name)
        validation.validate_reserved_pg_name(role_name, control_db_name=control_db_name)

        db_dropped = False
        role_dropped = False
        try:
            self._admin.drop_database_no_force(db_name, role_name)
            db_dropped = True
            self._admin.drop_role(role_name)
            role_dropped = True
            return CleanupStatus.SUCCEEDED, None, db_dropped, role_dropped
        except Exception as exc:
            return (
                CleanupStatus.FAILED,
                _sanitise_error(exc),
                db_dropped,
                role_dropped,
            )

    def provision(
        self, principal: object, tenant_id: UUID | str
    ) -> ProvisioningResult:
        operator = self._require_operator(principal, PlatformPermission.PROVISION_TENANT)
        tid = coerce_uuid(tenant_id, "tenant_id")
        tenant = self._tenants.get(tid)
        customer = self._customers.get(tenant.customer_id)
        if customer.status is not CustomerStatus.ACTIVE:
            raise ProvisioningError(
                f"customer status is '{customer.status.value}', must be 'active'"
            )

        control_db_name = self._control_db_name()
        lock_conn, owns_conn, lock_key = self._acquire_session_lock(tid)
        try:
            # Idempotent return if already provisioned & verified
            try:
                existing_conn = self._connections.get_for_tenant(tid)
                latest = self._attempts.find_latest_for_tenant(tid)
                if (
                    existing_conn.status is ConnectionStatus.ACTIVE
                    and existing_conn.last_verified_at is not None
                    and latest is not None
                    and latest.state is ProvisioningAttemptStatus.COMPLETED
                ):
                    return ProvisioningResult(
                        attempt=latest,
                        connection=existing_conn,
                        already_provisioned=True,
                    )
            except NotFoundError:
                pass

            if tenant.status is not TenantStatus.PROVISIONING:
                raise ProvisioningError(
                    f"tenant status is '{tenant.status.value}', expected 'provisioning'"
                )

            active_attempt = self._attempts.find_active_for_tenant(tid)
            if active_attempt is not None:
                raise ProvisioningConflictError(
                    f"tenant {tid} has non-terminal attempt {active_attempt.attempt_id} "
                    f"in state '{active_attempt.state.value}'; run cleanup before retrying"
                )

            latest = self._attempts.find_latest_for_tenant(tid)
            if latest is not None and latest.cleanup_status is CleanupStatus.FAILED:
                raise ProvisioningConflictError(
                    f"prior failed attempt {latest.attempt_id} has incomplete cleanup; "
                    "run explicit cleanup before retrying"
                )

            # Reuse persisted target names on retry, otherwise derive from tenant_code
            if latest is not None and latest.state is ProvisioningAttemptStatus.FAILED:
                db_name = validation.validate_database_name(latest.target_database_name)
                role_name = validation.validate_provisioning_role_name(
                    latest.target_role_name
                )
                validation.validate_reserved_pg_name(
                    db_name, control_db_name=control_db_name
                )
                validation.validate_reserved_pg_name(
                    role_name, control_db_name=control_db_name
                )
            else:
                db_name, role_name = derive_and_validate_target_names(
                    tenant.tenant_code,
                    self._config.db_prefix,
                    control_db_name=control_db_name,
                )

            # Verify admin secret is retrievable before creating any attempt/DDL
            self._secret_store.retrieve(self._config.admin_password_ref)

            attempt = self._attempts.create(
                tenant_id=tid,
                requested_by=operator.subject,
                target_host=self._config.tenant_host,
                target_port=self._config.tenant_port,
                target_database_name=db_name,
                target_role_name=role_name,
            )

            generated_password: str | None = None
            retrieved_password: str | None = None
            try:
                generated_password = secrets.token_urlsafe(32)
                secret_ref = self._secret_store.create(generated_password)
                attempt = self._attempts.advance_step(
                    attempt.attempt_id,
                    ProvisioningAttemptStatus.SECRET_STORED,
                    "secret_stored",
                    target_secret_ref=secret_ref,
                )

                self._admin.ensure_role(role_name, generated_password)
                attempt = self._attempts.advance_step(
                    attempt.attempt_id,
                    ProvisioningAttemptStatus.ROLE_CREATED,
                    "role_created",
                )

                self._admin.ensure_empty_database(db_name, role_name)
                attempt = self._attempts.advance_step(
                    attempt.attempt_id,
                    ProvisioningAttemptStatus.DATABASE_CREATED,
                    "database_created",
                )
                attempt = self._attempts.advance_step(
                    attempt.attempt_id,
                    ProvisioningAttemptStatus.GRANTS_APPLIED,
                    "grants_applied",
                )

                retrieved_password = self._secret_store.retrieve(secret_ref)
                self._admin.verify_tenant_connection(
                    host=self._config.tenant_host,
                    port=self._config.tenant_port,
                    ssl_mode=self._config.tenant_ssl_mode,
                    database_name=db_name,
                    role_name=role_name,
                    password=retrieved_password,
                )
                attempt = self._attempts.advance_step(
                    attempt.attempt_id,
                    ProvisioningAttemptStatus.VERIFIED,
                    "verified",
                )

                verified_at = datetime.now(timezone.utc)
                with self._conn.transaction():
                    connection = self._connections.register(
                        tenant_id=tid,
                        host=self._config.tenant_host,
                        port=self._config.tenant_port,
                        database_name=db_name,
                        db_user=role_name,
                        encrypted_password_ref=secret_ref,
                        ssl_mode=self._config.tenant_ssl_mode,
                        verified_at=verified_at,
                    )
                    attempt = self._attempts.mark_completed(attempt.attempt_id)

                return ProvisioningResult(
                    attempt=attempt,
                    connection=connection,
                    already_provisioned=False,
                )
            except Exception as exc:
                reason = _sanitise_error(exc, generated_password, retrieved_password)
                attempt = self._attempts.mark_cleaning_up(attempt.attempt_id)
                c_status, c_err, _db_dropped, _role_dropped = (
                    self._execute_guarded_cleanup(
                        attempt, control_db_name=control_db_name
                    )
                )
                self._attempts.mark_failed(
                    attempt.attempt_id,
                    failure_reason=reason,
                    cleanup_status=c_status,
                    cleanup_error=c_err,
                )
                if isinstance(exc, ProvisioningError | SecretStoreError):
                    raise
                raise ProvisioningError(reason) from None
        finally:
            self._release_session_lock(lock_conn, owns_conn, lock_key)

    def cleanup(
        self, principal: object, attempt_id: UUID | str
    ) -> CleanupResult:
        self._require_operator(principal, PlatformPermission.CLEANUP_PROVISIONING)
        attempt = self._attempts.get(attempt_id)
        if attempt.state is ProvisioningAttemptStatus.COMPLETED:
            raise ProvisioningCleanupError("cannot clean up a completed attempt")

        control_db_name = self._control_db_name()
        lock_conn, owns_conn, lock_key = self._acquire_session_lock(attempt.tenant_id)
        try:
            attempt = self._attempts.get(attempt.attempt_id)
            attempt = self._attempts.mark_cleaning_up(attempt.attempt_id)
            c_status, c_err, db_dropped, role_dropped = self._execute_guarded_cleanup(
                attempt, control_db_name=control_db_name
            )
            updated = self._attempts.mark_failed(
                attempt.attempt_id,
                failure_reason=attempt.failure_reason or "explicit operator cleanup",
                cleanup_status=c_status,
                cleanup_error=c_err,
            )
            return CleanupResult(
                attempt=updated,
                database_dropped=db_dropped,
                role_dropped=role_dropped,
            )
        finally:
            self._release_session_lock(lock_conn, owns_conn, lock_key)
