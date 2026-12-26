"""Focused unit tests for scripts/verify_inqilab_supabase_connection.py."""

from __future__ import annotations

import importlib.util
import sys
from dataclasses import replace
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

import pytest

from erasyntech_control import (
    ConnectionStatus,
    DatabaseConnection,
    EnvironmentSecretStore,
    ProvisioningError,
    Tenant,
    TenantStatus,
)

_SCRIPT_PATH = Path(__file__).resolve().parents[2] / "scripts" / "verify_inqilab_supabase_connection.py"
_SPEC = importlib.util.spec_from_file_location("verify_inqilab_supabase_connection", _SCRIPT_PATH)
assert _SPEC is not None and _SPEC.loader is not None
_MODULE = importlib.util.module_from_spec(_SPEC)
sys.modules[_SPEC.name] = _MODULE
_SPEC.loader.exec_module(_MODULE)

TENANT_ID = uuid4()
CUSTOMER_ID = uuid4()
CONN_ID = uuid4()
SENTINEL_PW = "never-print-this-sentinel"


class _FakeCursor:
    def __init__(self, rows) -> None:
        self._rows = rows

    def fetchall(self):
        return self._rows

    def fetchone(self):
        return self._rows[0] if self._rows else None


class _FakeControlConn:
    def __init__(self, tenant: Tenant, conn: DatabaseConnection, *, extra_rows=None) -> None:
        self.tenant = tenant
        self.conn = conn
        self._extra_rows = extra_rows

    def execute(self, sql: str, params=()):
        lowered = " ".join(sql.lower().split())
        if "join database_connection" in lowered:
            if self._extra_rows is not None:
                return _FakeCursor(self._extra_rows)
            return _FakeCursor(
                [{"tenant_id": self.tenant.tenant_id, "tenant_code": self.tenant.tenant_code}]
            )
        if lowered.startswith("select * from tenant where tenant_id"):
            return _FakeCursor([self._tenant_row()])
        if lowered.startswith("select * from tenant where tenant_code"):
            return _FakeCursor([self._tenant_row()])
        if lowered.startswith("select * from database_connection where tenant_id"):
            return _FakeCursor([self._conn_row()])
        if lowered.startswith("update database_connection set last_verified_at"):
            self.conn = replace(self.conn, last_verified_at=datetime.now(timezone.utc))
            return _FakeCursor([self._conn_row()])
        raise AssertionError(f"unexpected SQL executed on control_conn: {sql}")

    def _tenant_row(self) -> dict:
        return {
            "tenant_id": self.tenant.tenant_id,
            "customer_id": self.tenant.customer_id,
            "tenant_code": self.tenant.tenant_code,
            "display_name": self.tenant.display_name,
            "industry_id": self.tenant.industry_id,
            "industry_package_code": self.tenant.industry_package_code,
            "status": self.tenant.status.value,
            "timezone": self.tenant.timezone,
            "default_currency": self.tenant.default_currency,
            "default_language": self.tenant.default_language,
            "created_at": self.tenant.created_at,
            "updated_at": self.tenant.updated_at,
            "activated_at": self.tenant.activated_at,
        }

    def _conn_row(self) -> dict:
        return {
            "connection_id": self.conn.connection_id,
            "tenant_id": self.conn.tenant_id,
            "host": self.conn.host,
            "port": self.conn.port,
            "database_name": self.conn.database_name,
            "db_user": self.conn.db_user,
            "encrypted_password_ref": self.conn.encrypted_password_ref,
            "ssl_mode": self.conn.ssl_mode,
            "pool_size": self.conn.pool_size,
            "pool_timeout": self.conn.pool_timeout,
            "is_primary": self.conn.is_primary,
            "status": self.conn.status.value,
            "created_at": self.conn.created_at,
            "updated_at": self.conn.updated_at,
            "last_verified_at": self.conn.last_verified_at,
        }


class _FakeProbeConn:
    def __init__(self, row=(1, "postgres", "postgres")) -> None:
        self._row = row
        self.queries: list[str] = []

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False

    def execute(self, sql: str):
        self.queries.append(sql)
        return self

    def fetchone(self):
        return self._row


def _make_fixtures(*, ssl_mode: str = "require"):
    now = datetime.now(timezone.utc)
    tenant = Tenant(
        tenant_id=TENANT_ID,
        customer_id=CUSTOMER_ID,
        tenant_code="inqilab",
        display_name="Inqilab",
        industry_id="general_business",
        industry_package_code="general_core",
        status=TenantStatus.PROVISIONING,
        timezone="Asia/Dhaka",
        default_currency="BDT",
        default_language="en",
        created_at=now,
        updated_at=now,
        activated_at=None,
    )
    conn = DatabaseConnection(
        connection_id=CONN_ID,
        tenant_id=TENANT_ID,
        host="aws-1-ap-southeast-1.pooler.supabase.com",
        port=5432,
        database_name="postgres",
        db_user="postgres.nqtijpxyzbgwnbesdiih",
        encrypted_password_ref="env://INQILAB_SUPABASE_DB_PASSWORD",
        ssl_mode=ssl_mode,
        pool_size=10,
        pool_timeout=30,
        is_primary=True,
        status=ConnectionStatus.MAINTENANCE,
        created_at=now,
        updated_at=now,
        last_verified_at=None,
    )
    return tenant, conn


def test_script_runs_read_only_and_never_activates() -> None:
    tenant, conn = _make_fixtures()
    control_conn = _FakeControlConn(tenant, conn)
    probe_conn = _FakeProbeConn()
    secret_store = EnvironmentSecretStore({"INQILAB_SUPABASE_DB_PASSWORD": SENTINEL_PW})

    summary = _MODULE.run_verification(
        control_conn,
        secret_store,
        connect_timeout=7,
        connector=lambda *a, **kw: probe_conn,
    )

    assert probe_conn.queries == [
        "BEGIN READ ONLY",
        "SELECT 1, current_database(), current_user",
        "ROLLBACK",
    ]
    assert summary.tenant_id == str(TENANT_ID)
    assert summary.tenant_status_before == "provisioning"
    assert summary.tenant_status_after == "provisioning"
    assert summary.connection_status_before == "maintenance"
    assert summary.connection_status_after == "maintenance"
    assert summary.verified_database == "postgres"
    assert summary.verified_user == "postgres"
    assert summary.db_user == "postgres.nqtijpxyzbgwnbesdiih"
    assert summary.ssl_mode == "require"
    assert summary.last_verified_at_updated is True
    assert summary.connection_activated is False
    assert SENTINEL_PW not in str(summary)


def test_script_exposes_no_activate_option() -> None:
    with pytest.raises(SystemExit):
        _MODULE._parse_args(["--activate"])


def test_script_rejects_non_require_ssl_mode() -> None:
    tenant, conn = _make_fixtures(ssl_mode="verify-full")
    control_conn = _FakeControlConn(tenant, conn)
    secret_store = EnvironmentSecretStore({"INQILAB_SUPABASE_DB_PASSWORD": SENTINEL_PW})
    with pytest.raises(ProvisioningError, match="ssl_mode"):
        _MODULE.run_verification(
            control_conn,
            secret_store,
            connector=lambda *a, **kw: _FakeProbeConn(),
        )


def test_script_fails_closed_when_zero_or_multiple_tenants_match() -> None:
    tenant, conn = _make_fixtures()
    secret_store = EnvironmentSecretStore({"INQILAB_SUPABASE_DB_PASSWORD": SENTINEL_PW})

    zero = _FakeControlConn(tenant, conn, extra_rows=[])
    with pytest.raises(ProvisioningError, match="no registered tenant"):
        _MODULE.run_verification(zero, secret_store, connector=lambda *a, **kw: _FakeProbeConn())

    two = _FakeControlConn(
        tenant,
        conn,
        extra_rows=[
            {"tenant_id": TENANT_ID, "tenant_code": "a"},
            {"tenant_id": uuid4(), "tenant_code": "b"},
        ],
    )
    with pytest.raises(ProvisioningError, match="multiple registered tenant"):
        _MODULE.run_verification(two, secret_store, connector=lambda *a, **kw: _FakeProbeConn())
