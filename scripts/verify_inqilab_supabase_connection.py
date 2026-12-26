"""INQILAB-PRODUCTION-09B: Safe read-only Supabase tenant DB verification script.

Uses the existing Erasyntech Control Plane ``ExistingDatabaseAdoptionService``
and ``SecretStore`` factory to verify connectivity and identity for the
registered Supabase Session Pooler connection.

Safety guarantees:
* Strictly read-only tenant probe (``BEGIN READ ONLY`` -> ``SELECT 1,
  current_database(), current_user`` -> ``ROLLBACK``).
* Always calls ``verify_existing_connection(..., activate_connection=False)``.
* Exposes NO activation option for either the tenant or the connection.
* Never calls ``secret_store.create()`` or ``secret_store.rotate()``.
* Never prints or logs passwords, tokens, DSNs, or secret values.
* Uses a bounded ``connect_timeout`` (1-60 seconds).
* Fails closed if control-plane configuration, tenant match, or secret is missing.
"""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict, dataclass
from datetime import datetime
from pathlib import Path
from typing import Any
from uuid import UUID

_REPO_ROOT = Path(__file__).resolve().parents[1]
_PLATFORM_DIR = _REPO_ROOT / "platform"
if str(_PLATFORM_DIR) not in sys.path:
    sys.path.insert(0, str(_PLATFORM_DIR))

from erasyntech_control import (
    ControlDatabaseConfig,
    ControlDatabaseError,
    ExistingDatabaseAdoptionService,
    ProvisioningError,
    SecretStoreError,
    TenantRepository,
    ValidationError,
)
from erasyntech_control.repositories import ConnectionRegistryRepository
from erasyntech_control.secrets import build_secret_store

EXPECTED_HOST = "aws-1-ap-southeast-1.pooler.supabase.com"
EXPECTED_PORT = 5432
EXPECTED_DATABASE_NAME = "postgres"
EXPECTED_DB_USER = "postgres.nqtijpxyzbgwnbesdiih"
EXPECTED_DB_ROLE = "postgres"
EXPECTED_SSL_MODE = "require"
DEFAULT_CONNECT_TIMEOUT = 10


@dataclass(frozen=True, slots=True)
class VerificationSummary:
    tenant_id: str
    tenant_code: str
    tenant_status_before: str
    tenant_status_after: str
    host: str
    port: int
    database_name: str
    db_user: str
    ssl_mode: str
    connection_status_before: str
    connection_status_after: str
    verified_database: str
    verified_user: str
    last_verified_at_before: str | None
    last_verified_at_after: str | None
    last_verified_at_updated: bool
    connection_activated: bool


def _iso(value: datetime | None) -> str | None:
    return value.isoformat() if value is not None else None


def _validate_timeout(value: int) -> int:
    if not isinstance(value, int) or isinstance(value, bool) or not (1 <= value <= 60):
        raise ValidationError("connect_timeout must be an integer between 1 and 60 seconds")
    return value


def _resolve_target_tenant_id(
    control_conn: Any,
    *,
    tenant_code: str | None = None,
    expected_host: str = EXPECTED_HOST,
    expected_port: int = EXPECTED_PORT,
    expected_database_name: str = EXPECTED_DATABASE_NAME,
    expected_db_user: str = EXPECTED_DB_USER,
) -> tuple[UUID, str]:
    """Locate the actual registered tenant ID from the Control Plane registry."""
    if tenant_code is not None:
        tenant = TenantRepository(control_conn).find_by_code(tenant_code)
        return tenant.tenant_id, tenant.tenant_code

    rows = control_conn.execute(
        """
        select t.tenant_id, t.tenant_code
          from tenant t
          join database_connection dc on dc.tenant_id = t.tenant_id
         where dc.host = %s
           and dc.port = %s
           and dc.database_name = %s
           and dc.db_user = %s
         order by t.created_at asc, t.tenant_code asc
        """,
        (expected_host, expected_port, expected_database_name, expected_db_user),
    ).fetchall()

    if not rows:
        raise ProvisioningError(
            "no registered tenant connection matches the expected Supabase endpoint"
        )
    if len(rows) > 1:
        raise ProvisioningError(
            "multiple registered tenant connections match the expected Supabase endpoint; "
            "pass --tenant-code to disambiguate"
        )
    row = rows[0]
    if isinstance(row, dict):
        return row["tenant_id"], str(row["tenant_code"])
    return row[0], str(row[1])


def run_verification(
    control_conn: Any,
    secret_store: Any,
    *,
    tenant_code: str | None = None,
    connect_timeout: int = DEFAULT_CONNECT_TIMEOUT,
    connector: Any | None = None,
) -> VerificationSummary:
    """Execute read-only verification without activating connection or tenant."""
    timeout = _validate_timeout(connect_timeout)
    connections = ConnectionRegistryRepository(control_conn)
    tenants = TenantRepository(control_conn, connections=connections)

    tenant_id, resolved_code = _resolve_target_tenant_id(
        control_conn, tenant_code=tenant_code
    )
    tenant_before = tenants.get(tenant_id)
    conn_before = connections.get_for_tenant(tenant_id)

    if conn_before.ssl_mode != EXPECTED_SSL_MODE:
        raise ProvisioningError(
            f"registered connection ssl_mode must be '{EXPECTED_SSL_MODE}', "
            f"got '{conn_before.ssl_mode}'"
        )

    service = ExistingDatabaseAdoptionService(
        control_connection=control_conn,
        secret_store=secret_store,
        connections=connections,
        tenants=tenants,
        connector=connector,
        connect_timeout=timeout,
    )

    result = service.verify_existing_connection(
        tenant_id,
        expected_host=EXPECTED_HOST,
        expected_port=EXPECTED_PORT,
        expected_database_name=EXPECTED_DATABASE_NAME,
        expected_db_user=EXPECTED_DB_USER,
        expected_db_role=EXPECTED_DB_ROLE,
        activate_connection=False,
    )

    if result.connection_activated:
        raise ProvisioningError("unexpected connection activation occurred")

    tenant_after = tenants.get(tenant_id)
    conn_after = connections.get_for_tenant(tenant_id)

    return VerificationSummary(
        tenant_id=str(tenant_id),
        tenant_code=resolved_code,
        tenant_status_before=tenant_before.status.value,
        tenant_status_after=tenant_after.status.value,
        host=conn_after.host,
        port=conn_after.port,
        database_name=conn_after.database_name,
        db_user=conn_after.db_user,
        ssl_mode=conn_after.ssl_mode,
        connection_status_before=conn_before.status.value,
        connection_status_after=conn_after.status.value,
        verified_database=result.verified_database,
        verified_user=result.verified_user,
        last_verified_at_before=_iso(conn_before.last_verified_at),
        last_verified_at_after=_iso(conn_after.last_verified_at),
        last_verified_at_updated=(
            conn_after.last_verified_at is not None
            and conn_after.last_verified_at != conn_before.last_verified_at
        ),
        connection_activated=result.connection_activated,
    )


def _parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Perform a read-only Supabase tenant DB connectivity verification "
            "using ExistingDatabaseAdoptionService (never activates tenant or connection)."
        )
    )
    parser.add_argument(
        "--tenant-code",
        default=None,
        help="Optional tenant_code in the Control Plane registry to disambiguate the target tenant.",
    )
    parser.add_argument(
        "--connect-timeout",
        type=int,
        default=DEFAULT_CONNECT_TIMEOUT,
        help="Bounded connection timeout in seconds (1-60, default: 10).",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(argv)
    try:
        timeout = _validate_timeout(args.connect_timeout)
        config = ControlDatabaseConfig.from_env(connect_timeout=timeout)
        secret_store = build_secret_store()
        with config.connect(autocommit=False) as control_conn:
            with control_conn.transaction():
                summary = run_verification(
                    control_conn,
                    secret_store,
                    tenant_code=args.tenant_code,
                    connect_timeout=timeout,
                )
    except (ControlDatabaseError, ProvisioningError, SecretStoreError, ValidationError) as exc:
        print(
            json.dumps(
                {
                    "ok": False,
                    "error_type": type(exc).__name__,
                    "error": str(exc),
                },
                indent=2,
            ),
            file=sys.stderr,
        )
        return 1
    except Exception as exc:
        print(
            json.dumps(
                {
                    "ok": False,
                    "error_type": type(exc).__name__,
                    "error": "unexpected error during read-only verification",
                },
                indent=2,
            ),
            file=sys.stderr,
        )
        return 1

    payload = {"ok": True, **asdict(summary)}
    print(json.dumps(payload, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
