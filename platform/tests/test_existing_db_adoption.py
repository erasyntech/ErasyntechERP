"""INQILAB-EXISTING-SUPABASE-CONNECTION-FIX-01 — Unit tests for ExistingDatabaseAdoptionService.

Uses in-memory fakes and mocks only; never connects to any live or production database.
"""

from __future__ import annotations

from dataclasses import replace
from datetime import datetime, timezone
from uuid import uuid4

import pytest

from erasyntech_control import (
    ConnectionStatus,
    DatabaseConnection,
    EnvironmentSecretStore,
    ExistingDatabaseAdoptionService,
    PlatformAccessDenied,
    PlatformOperatorPrincipal,
    PlatformPermission,
    ProvisioningError,
    SecretStoreError,
    TenantProvisioningService,
    TenantStatus,
    TenantUnavailable,
)


TENANT_ID = uuid4()
CONN_ID = uuid4()
SENTINEL_PW = "super-secret-sentinel-password"


def _make_connection(**overrides) -> DatabaseConnection:
    defaults = dict(
        connection_id=CONN_ID,
        tenant_id=TENANT_ID,
        host="aws-1-ap-southeast-1.pooler.supabase.com",
        port=5432,
        database_name="postgres",
        db_user="postgres.nqtijpxyzbgwnbesdiih",
        encrypted_password_ref="env://INQILAB_SUPABASE_DB_PASSWORD",
        ssl_mode="require",
        pool_size=10,
        pool_timeout=30,
        is_primary=True,
        status=ConnectionStatus.MAINTENANCE,
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc),
        last_verified_at=None,
    )
    defaults.update(overrides)
    return DatabaseConnection(**defaults)


class _FakeConnectionsRepo:
    def __init__(self, conn: DatabaseConnection) -> None:
        self.conn = conn
        self.verified_called = False
        self.status_calls: list[ConnectionStatus] = []

    def get_for_tenant(self, tenant_id):
        assert tenant_id == self.conn.tenant_id
        return self.conn

    def mark_verified(self, tenant_id):
        self.verified_called = True
        self.conn = replace(self.conn, last_verified_at=datetime.now(timezone.utc))
        return self.conn

    def set_status(self, tenant_id, status):
        target = ConnectionStatus(status)
        self.status_calls.append(target)
        self.conn = replace(self.conn, status=target)
        return self.conn


class _FakeTenantsRepo:
    def __init__(self, connections: _FakeConnectionsRepo) -> None:
        self._connections = connections
        self.status = TenantStatus.PROVISIONING

    def activate(self, tenant_id):
        conn = self._connections.get_for_tenant(tenant_id)
        if conn.status is not ConnectionStatus.ACTIVE:
            raise TenantUnavailable(f"tenant database connection is '{conn.status.value}'")
        if conn.last_verified_at is None:
            raise TenantUnavailable("database connection has not been verified")
        self.status = TenantStatus.ACTIVE
        return self


class _FakeTenantDbConn:
    def __init__(self, row) -> None:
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


def _make_service(
    conn_rec: DatabaseConnection | None = None,
    *,
    env: dict[str, str] | None = None,
    connector=None,
):
    repo = _FakeConnectionsRepo(conn_rec or _make_connection())
    tenants = _FakeTenantsRepo(repo)
    secret_store = EnvironmentSecretStore(
        {"INQILAB_SUPABASE_DB_PASSWORD": SENTINEL_PW} if env is None else env
    )
    service = ExistingDatabaseAdoptionService(
        control_connection=None,  # type: ignore[arg-type]
        secret_store=secret_store,
        connections=repo,  # type: ignore[arg-type]
        tenants=tenants,  # type: ignore[arg-type]
        connector=connector,
        connect_timeout=5,
    )
    return service, repo, tenants, secret_store


def test_verify_existing_connection_success_and_optional_activation() -> None:
    captured: dict = {}

    def _connector(conninfo, **kwargs):
        captured["conninfo"] = conninfo
        captured["kwargs"] = kwargs
        return _FakeTenantDbConn((1, "postgres", "postgres"))

    service, repo, tenants, _ = _make_service(connector=_connector)
    result = service.verify_existing_connection(
        TENANT_ID,
        expected_host="aws-1-ap-southeast-1.pooler.supabase.com",
        expected_port=5432,
        expected_database_name="postgres",
        expected_db_user="postgres.nqtijpxyzbgwnbesdiih",
        expected_db_role="postgres",
        activate_connection=False,
    )
    assert result.verified_database == "postgres"
    assert result.verified_user == "postgres"
    assert repo.conn.db_user == "postgres.nqtijpxyzbgwnbesdiih"
    assert result.connection_activated is False
    assert repo.verified_called is True
    assert repo.conn.status is ConnectionStatus.MAINTENANCE
    assert captured["kwargs"]["connect_timeout"] == 5
    assert "sslmode=require" in captured["conninfo"]
    assert SENTINEL_PW not in captured["conninfo"]

    # Activation is still blocked while connection remains in maintenance
    operator = PlatformOperatorPrincipal.from_verified(
        "ops@erasyntech.test", [PlatformPermission.MANAGE_TENANT_LIFECYCLE]
    )
    with pytest.raises(TenantUnavailable, match="maintenance"):
        service.activate_verified_tenant(operator, TENANT_ID)

    # Now verify + activate connection, then activate tenant
    result2 = service.verify_existing_connection(
        TENANT_ID, expected_db_role="postgres", activate_connection=True
    )
    assert result2.connection_activated is True
    assert repo.conn.status is ConnectionStatus.ACTIVE
    activated = service.activate_verified_tenant(operator, TENANT_ID)
    assert activated.status is TenantStatus.ACTIVE


def test_verify_existing_connection_preserves_legacy_role_check() -> None:
    service, repo, _, _ = _make_service(
        connector=lambda *a, **kw: _FakeTenantDbConn(
            (1, "postgres", "postgres.nqtijpxyzbgwnbesdiih")
        )
    )

    result = service.verify_existing_connection(TENANT_ID)

    assert result.verified_user == "postgres.nqtijpxyzbgwnbesdiih"
    assert repo.conn.db_user == "postgres.nqtijpxyzbgwnbesdiih"
    assert repo.verified_called is True




def test_invalid_password_redacted_and_not_marked_verified() -> None:
    def _connector(conninfo, **kwargs):
        raise RuntimeError(f"password authentication failed for {SENTINEL_PW}")

    service, repo, _, _ = _make_service(connector=_connector)
    with pytest.raises(ProvisioningError) as exc:
        service.verify_existing_connection(TENANT_ID)
    assert SENTINEL_PW not in str(exc.value)
    assert "<redacted>" in str(exc.value)
    assert repo.verified_called is False


def test_wrong_database_name_and_user_fail_closed() -> None:
    svc_db, repo_db, _, _ = _make_service(
        connector=lambda *a, **kw: _FakeTenantDbConn((1, "other_db", "postgres.nqtijpxyzbgwnbesdiih"))
    )
    with pytest.raises(ProvisioningError, match="database identity mismatch"):
        svc_db.verify_existing_connection(TENANT_ID)
    assert repo_db.verified_called is False

    svc_usr, repo_usr, _, _ = _make_service(
        connector=lambda *a, **kw: _FakeTenantDbConn((1, "postgres", "wrong_user"))
    )
    with pytest.raises(ProvisioningError, match="role mismatch"):
        svc_usr.verify_existing_connection(TENANT_ID, expected_db_role="postgres")
    assert repo_usr.verified_called is False


def test_wrong_expected_host_port_database_or_user_fails_before_connect() -> None:
    called = False

    def _connector(*a, **kw):
        nonlocal called
        called = True
        return _FakeTenantDbConn((1, "postgres", "postgres.nqtijpxyzbgwnbesdiih"))

    service, repo, _, _ = _make_service(connector=_connector)
    with pytest.raises(ProvisioningError, match="host"):
        service.verify_existing_connection(TENANT_ID, expected_host="wrong.supabase.co")
    with pytest.raises(ProvisioningError, match="port"):
        service.verify_existing_connection(TENANT_ID, expected_port=6543)
    with pytest.raises(ProvisioningError, match="database_name"):
        service.verify_existing_connection(TENANT_ID, expected_database_name="other")
    with pytest.raises(ProvisioningError, match="db_user"):
        service.verify_existing_connection(TENANT_ID, expected_db_user="other")
    assert called is False
    assert repo.verified_called is False


def test_ssl_disabled_or_tls_error_fails_closed() -> None:
    service, repo, _, _ = _make_service(
        conn_rec=_make_connection(ssl_mode="disable"),
        connector=lambda *a, **kw: _FakeTenantDbConn((1, "postgres", "postgres.nqtijpxyzbgwnbesdiih")),
    )
    with pytest.raises(ProvisioningError, match="TLS/SSL"):
        service.verify_existing_connection(TENANT_ID)
    assert repo.verified_called is False

    svc_tls, repo_tls, _, _ = _make_service(
        connector=lambda *a, **kw: (_ for _ in ()).throw(RuntimeError("SSL handshake failed"))
    )
    with pytest.raises(ProvisioningError, match="SSL handshake failed"):
        svc_tls.verify_existing_connection(TENANT_ID)
    assert repo_tls.verified_called is False


def test_timeout_and_missing_secret_fail_closed() -> None:
    svc_to, repo_to, _, _ = _make_service(
        connector=lambda *a, **kw: (_ for _ in ()).throw(TimeoutError("connection timed out"))
    )
    with pytest.raises(ProvisioningError, match="TimeoutError"):
        svc_to.verify_existing_connection(TENANT_ID)
    assert repo_to.verified_called is False

    svc_sec, repo_sec, _, secret_store = _make_service(env={})
    with pytest.raises(SecretStoreError, match="INQILAB_SUPABASE_DB_PASSWORD"):
        svc_sec.verify_existing_connection(TENANT_ID)
    assert repo_sec.verified_called is False

    # Production EnvironmentSecretStore remains immutable
    with pytest.raises(SecretStoreError, match="operator-injected"):
        secret_store.create(SENTINEL_PW)
    with pytest.raises(SecretStoreError, match="operator-injected"):
        secret_store.rotate("env://INQILAB_SUPABASE_DB_PASSWORD", SENTINEL_PW)


def test_activation_requires_permission_and_normal_provisioning_intact() -> None:
    service, _, _, _ = _make_service(
        connector=lambda *a, **kw: _FakeTenantDbConn((1, "postgres", "postgres.nqtijpxyzbgwnbesdiih"))
    )
    unauthorized = PlatformOperatorPrincipal.from_verified(
        "viewer@erasyntech.test", [PlatformPermission.VIEW_CONTROL_PLANE]
    )
    with pytest.raises(PlatformAccessDenied, match="manage_tenant_lifecycle"):
        service.activate_verified_tenant(unauthorized, TENANT_ID)

    # Normal provisioning service class remains exported and intact
    assert hasattr(TenantProvisioningService, "provision")


def test_probe_uses_explicit_read_only_transaction_and_rollback() -> None:
    probe_conn = _FakeTenantDbConn((1, "postgres", "postgres"))
    service, repo, _, _ = _make_service(connector=lambda *a, **kw: probe_conn)
    service.verify_existing_connection(TENANT_ID, expected_db_role="postgres")
    assert probe_conn.queries[0] == "BEGIN READ ONLY"
    assert probe_conn.queries[1] == "SELECT 1, current_database(), current_user"
    assert probe_conn.queries[-1] == "ROLLBACK"
    assert repo.verified_called is True


def test_empty_secret_fails_closed_without_registry_update() -> None:
    service, repo, _, _ = _make_service(
        env={"INQILAB_SUPABASE_DB_PASSWORD": ""},
        connector=lambda *a, **kw: _FakeTenantDbConn((1, "postgres", "postgres.nqtijpxyzbgwnbesdiih")),
    )
    with pytest.raises(SecretStoreError, match="INQILAB_SUPABASE_DB_PASSWORD"):
        service.verify_existing_connection(TENANT_ID)
    assert repo.verified_called is False
