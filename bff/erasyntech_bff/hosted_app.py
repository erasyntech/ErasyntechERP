"""Environment-driven hosted BFF entrypoint (Render demo/production).

Replaces the WSL-local runner on hosted platforms: all configuration comes
from validated environment variables, demo accounts come from
``ERASYNTECH_BFF_ACCOUNTS_JSON`` (no hardcoded accounts or tenant IDs, no
passwords — Tryton verifies passwords), tenant database endpoint metadata
comes solely from the Control Plane connection registry (its password via
the configured secret store), and Tryton configuration is either an
operator-provided conf file or generated into a permission-restricted
temporary file. No migrations run at startup. Names of variables only are
ever mentioned in errors; values (DSNs/passwords) are never logged.
"""

from __future__ import annotations

import json
import os
import re
import tempfile
from pathlib import Path
from typing import Any, Mapping
from urllib.parse import quote
from uuid import UUID

import psycopg
from psycopg.rows import dict_row

from erasyntech_control import ConnectionRegistryRepository, NotFoundError
from erasyntech_control.secrets import build_secret_store

from .app import create_bff_app
from .control_plane_backend import PostgresControlPlaneBackend
from .encrypted_secret_store import EncryptedPostgresSecretStore
from .mfa import MfaService
from .postgres_runtime_state import (
    PostgresMfaRecordStore,
    PostgresRateLimiter,
    PostgresSecurityAuditSink,
    PostgresSessionStore,
)
from .security import configure_audit_stdout_logging, set_audit_sink
from .tryton_adapter import TrytonAdapter


class HostedConfigError(RuntimeError):
    """Required hosted configuration is missing or invalid (names only)."""


def _require(environ: Mapping[str, str], name: str) -> str:
    value = (environ.get(name) or "").strip()
    if not value:
        raise HostedConfigError(f"{name} is required for hosted BFF startup")
    return value


def _parse_int(environ: Mapping[str, str], name: str, default: int) -> int:
    raw = (environ.get(name) or "").strip()
    if not raw:
        return default
    try:
        return int(raw)
    except ValueError:
        raise HostedConfigError(f"{name} must be an integer") from None


def parse_account_directory(
    environ: Mapping[str, str] | None = None,
) -> dict[str, tuple[str, frozenset[UUID], UUID, str]]:
    """Build the BFF account directory from ERASYNTECH_BFF_ACCOUNTS_JSON.

    Format: JSON list of objects with ``email``, ``role``, ``tenant_ids``
    (UUID strings), ``default_tenant_id`` (UUID string) and ``tryton_login``.
    Passwords are never part of this structure; Tryton verifies them.
    """
    env = os.environ if environ is None else environ
    raw = _require(env, "ERASYNTECH_BFF_ACCOUNTS_JSON")
    try:
        items = json.loads(raw)
    except (TypeError, ValueError):
        raise HostedConfigError("ERASYNTECH_BFF_ACCOUNTS_JSON must be valid JSON") from None
    if not isinstance(items, list) or not items:
        raise HostedConfigError("ERASYNTECH_BFF_ACCOUNTS_JSON must be a non-empty JSON list")
    directory: dict[str, tuple[str, frozenset[UUID], UUID, str]] = {}
    for item in items:
        if not isinstance(item, dict):
            raise HostedConfigError("ERASYNTECH_BFF_ACCOUNTS_JSON entries must be objects")
        try:
            email = str(item["email"]).strip().lower()
            role = str(item["role"]).strip()
            tenant_ids = frozenset(UUID(str(t)) for t in item["tenant_ids"])
            default_tenant_id = UUID(str(item["default_tenant_id"]))
            tryton_login = str(item["tryton_login"]).strip()
        except (KeyError, TypeError, ValueError, AttributeError):
            raise HostedConfigError(
                "ERASYNTECH_BFF_ACCOUNTS_JSON entries require email, role, "
                "tenant_ids, default_tenant_id, tryton_login (UUID strings)"
            ) from None
        if not email or not role or not tenant_ids or not tryton_login:
            raise HostedConfigError("ERASYNTECH_BFF_ACCOUNTS_JSON entries must be complete")
        if default_tenant_id not in tenant_ids:
            raise HostedConfigError(
                "ERASYNTECH_BFF_ACCOUNTS_JSON default_tenant_id must be in tenant_ids"
            )
        if email in directory:
            raise HostedConfigError("ERASYNTECH_BFF_ACCOUNTS_JSON has duplicate emails")
        directory[email] = (role, tenant_ids, default_tenant_id, tryton_login)
    return directory


# Retired hosted-runtime tenant-DB settings. The Control Plane
# database_connection record is the single source of truth for tenant
# endpoint metadata; setting any of these in the hosted environment would
# silently create a second, divergent source, so startup fails closed.
_RETIRED_TENANT_ENV_VARS = (
    "ERASYNTECH_TRYTON_DATABASE_URI",
    "ERASYNTECH_TENANT_DB_HOST",
    "ERASYNTECH_TENANT_DB_PORT",
    "ERASYNTECH_TENANT_DB_USER",
    "ERASYNTECH_TENANT_DB_PASSWORD",
    "ERASYNTECH_TENANT_DB_SSL_MODE",
)

_DATABASE_NAME_RE = re.compile(r"^[a-z_][a-z0-9_]{0,62}$")
_HOSTED_SSL_MODES = {"require", "verify-ca", "verify-full"}


def _fetch_tenant_connection(control_dsn: str, tenant_id: UUID) -> Any:
    """Read one tenant's registered connection metadata (never secrets)."""
    with psycopg.connect(control_dsn, connect_timeout=5, row_factory=dict_row) as conn:
        return ConnectionRegistryRepository(conn).get_for_tenant(tenant_id)


def _resolve_tenant_database_uri(
    environ: Mapping[str, str],
    control_dsn: str,
    account_directory: Mapping[str, Any],
    *,
    connection_fetcher: Any = None,
    secret_store: Any = None,
) -> str:
    """Compose the Tryton URI from the Control Plane connection record.

    The password is resolved through the secret store from the record's
    ``encrypted_password_ref`` (e.g. ``env://INQILAB_SUPABASE_DB_PASSWORD``)
    and never logged. Request-time tenant authorization is unaffected: this
    startup lookup only builds the single-database Tryton configuration.
    """
    for name in _RETIRED_TENANT_ENV_VARS:
        if (environ.get(name) or "").strip():
            raise HostedConfigError(
                f"{name} is retired for hosted runtime; tenant connection "
                "metadata comes from the Control Plane (unset it)"
            )
    defaults = {entry[2] for entry in account_directory.values()}
    if len(defaults) != 1:
        raise HostedConfigError(
            "hosted runtime requires exactly one default tenant_id in "
            "ERASYNTECH_BFF_ACCOUNTS_JSON"
        )
    (tenant_id,) = defaults
    fetcher = connection_fetcher if connection_fetcher is not None else _fetch_tenant_connection
    try:
        connection = fetcher(control_dsn, tenant_id)
    except NotFoundError:
        raise HostedConfigError(
            "no database connection is registered for the default tenant"
        ) from None
    except HostedConfigError:
        raise
    except Exception:
        raise HostedConfigError("control-plane tenant connection lookup failed") from None

    host = str(connection.host or "").strip()
    port = connection.port
    database_name = str(connection.database_name or "").strip()
    ssl_mode = str(connection.ssl_mode or "").strip()
    if (
        not host
        or "://" in host
        or any(ch.isspace() for ch in host)
        or not isinstance(port, int)
        or isinstance(port, bool)
        or not (1 <= port <= 65535)
        or not _DATABASE_NAME_RE.match(database_name)
        or ssl_mode not in _HOSTED_SSL_MODES
        or not str(connection.db_user or "").strip()
    ):
        raise HostedConfigError("registered tenant database connection is invalid")
    store = (
        secret_store
        if secret_store is not None
        else build_secret_store(environ.get("ERASYNTECH_ENV") or "demo")
    )
    try:
        password = store.retrieve(connection.encrypted_password_ref)
    except Exception:
        raise HostedConfigError(
            "tenant database secret is unavailable (check the environment "
            "variable named by the connection secret reference)"
        ) from None
    if not password:
        raise HostedConfigError("tenant database secret is unavailable")
    return (
        f"postgresql://{quote(str(connection.db_user), safe='')}:"
        f"{quote(str(password), safe='')}@{host}:{port}/"
        f"{quote(database_name, safe='')}?sslmode={ssl_mode}&connect_timeout=5"
    )


def build_tryton_conf_from_env(
    environ: Mapping[str, str] | None = None,
    *,
    database_uri: str | None = None,
) -> Path:
    """Return a trytond.conf path for hosted runtime.

    If ``ERASYNTECH_TRYTON_CONF`` points at an existing file it is used
    as-is (operator-managed). Otherwise ``database_uri`` — resolved from the
    Control Plane connection registry — is written into a ``0600`` temporary
    file. The generated file is never written into the repository and its
    contents (which include credentials) are never logged. No migrations
    are run at startup.
    """
    env = os.environ if environ is None else environ
    explicit = (env.get("ERASYNTECH_TRYTON_CONF") or "").strip()
    if explicit:
        path = Path(explicit)
        if path.is_file():
            return path
        raise HostedConfigError("ERASYNTECH_TRYTON_CONF does not point to an existing file")

    if not database_uri:
        raise HostedConfigError(
            "tenant database URI must be resolved from the Control Plane "
            "connection registry"
        )
    uri = database_uri
    maxconn = _parse_int(env, "ERASYNTECH_TRYTON_DB_MAXCONN", 8)
    if not (1 <= maxconn <= 20):
        raise HostedConfigError(
            "ERASYNTECH_TRYTON_DB_MAXCONN must be between 1 and 20 (conservative pool cap)"
        )
    data_path = (env.get("ERASYNTECH_TRYTON_DATA_PATH") or "").strip()
    if data_path:
        Path(data_path).mkdir(parents=True, exist_ok=True)
    else:
        data_path = tempfile.mkdtemp(prefix="erasyntech-tryton-data-")
    content = (
        "[database]\n"
        f"uri = {uri}\n"
        f"path = {data_path}\n"
        "minconn = 1\n"
        f"maxconn = {maxconn}\n"
        "\n[session]\nsuper_pwd =\n"
    )
    with tempfile.NamedTemporaryFile(
        mode="w", suffix=".conf", prefix="trytond-", delete=False
    ) as handle:
        handle.write(content)
        tmp_path = Path(handle.name)
    try:  # restrictive permissions where the platform supports them
        os.chmod(tmp_path, 0o600)
    except OSError:
        pass
    return tmp_path


def create_hosted_bff_app():
    """Zero-argument factory for ``uvicorn --factory`` on hosted platforms."""
    configure_audit_stdout_logging()
    env = os.environ
    control_dsn = _require(env, "ERASYNTECH_CONTROL_DSN")
    account_directory = parse_account_directory(env)
    cors_raw = _require(env, "ALLOWED_ORIGINS")
    cors_origins = [o.strip() for o in cors_raw.split(",") if o.strip()]
    if not cors_origins or "*" in cors_origins:
        raise HostedConfigError("ALLOWED_ORIGINS must list explicit origins (no wildcard)")

    explicit_conf = bool((env.get("ERASYNTECH_TRYTON_CONF") or "").strip())
    database_uri = (
        None
        if explicit_conf
        else _resolve_tenant_database_uri(env, control_dsn, account_directory)
    )
    tryton_conf = build_tryton_conf_from_env(env, database_uri=database_uri)
    tryton = TrytonAdapter(tryton_conf)
    tryton.ensure_started()

    control_plane = PostgresControlPlaneBackend(
        control_dsn=control_dsn,
        tryton=tryton,
        account_directory=account_directory,
        pool_min_size=_parse_int(env, "ERASYNTECH_CONTROL_POOL_MIN", 1),
        pool_max_size=_parse_int(env, "ERASYNTECH_CONTROL_POOL_MAX", 10),
    )
    if not control_plane.is_healthy():
        raise HostedConfigError("control-plane database is unavailable at startup")

    environment = (env.get("ERASYNTECH_ENV") or "demo").strip().lower()
    cookie_secure = environment not in {"development", "dev", "local"}
    session_store = None
    rate_limiter = None
    mfa_rate_limiter = None
    mfa_service = None
    if environment in {"production", "prod", "staging", "preview"}:
        pool = control_plane._pool
        session_store = PostgresSessionStore(pool=pool, ttl_seconds=3600)
        rate_limiter = PostgresRateLimiter(
            pool=pool, namespace="login", max_requests=10, window_seconds=60
        )
        mfa_rate_limiter = PostgresRateLimiter(
            pool=pool, namespace="mfa", max_requests=8, window_seconds=60
        )
        secret_store = EncryptedPostgresSecretStore.from_env(pool=pool, environ=env)
        secret_store.self_test()
        mfa_service = MfaService(
            secret_store=secret_store,
            record_store=PostgresMfaRecordStore(pool=pool),
            environment=environment,
        )
        set_audit_sink(PostgresSecurityAuditSink(pool=pool))
    app = create_bff_app(
        control_plane=control_plane,
        tryton=tryton,
        mfa_service=mfa_service,
        session_store=session_store,
        rate_limiter=rate_limiter,
        mfa_rate_limiter=mfa_rate_limiter,
        environment=environment,
        cookie_secure=cookie_secure,
        cors_origins=cors_origins,
        cms_control_dsn=control_dsn,
    )
    if (environment or "").strip().lower() in ("production", "prod"):
        from .control_db_identity_diagnostic import create_control_db_identity_router

        app.include_router(
            create_control_db_identity_router(
                session_store=session_store,
                control_plane=control_plane,
            )
        )
    return app


def main() -> None:
    import uvicorn

    configure_audit_stdout_logging()
    port = _parse_int(os.environ, "PORT", 10000)
    uvicorn.run(create_hosted_bff_app(), host="0.0.0.0", port=port, log_level="info")


if __name__ == "__main__":
    main()
