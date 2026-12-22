from __future__ import annotations

import logging
import os
from collections.abc import Iterator
from pathlib import Path
from uuid import uuid4

import psycopg
import pytest
from psycopg import sql
from psycopg.conninfo import conninfo_to_dict, make_conninfo
from psycopg.rows import dict_row

from erasyntech_control import (
    AuthenticatedPrincipal,
    CleanupStatus,
    ConnectionStatus,
    ControlDatabaseError,
    FileSecretStore,
    PlatformAccessDenied,
    PlatformOperatorPrincipal,
    PlatformPermission,
    PostgresAdminAdapter,
    ProvisioningAttemptRepository,
    ProvisioningAttemptStatus,
    ProvisioningCleanupError,
    ProvisioningConfig,
    ProvisioningConflictError,
    ProvisioningError,
    SecretStoreError,
    TenantProvisioningService,
    TenantStatus,
    TenantUnavailable,
    ValidationError,
    derive_and_validate_target_names,
)

ADMIN_PG_DSN = os.environ.get(
    "ERASYNTECH_TEST_PG_DSN", "host=localhost dbname=postgres user=postgres"
).strip()


@pytest.fixture()
def prov_env(tmp_path: Path, control_dsn: str):
    """Disposable non-superuser PostgreSQL provisioning role + FileSecretStore."""

    suffix = os.urandom(4).hex()
    admin_role = f"test_prov_admin_{suffix}"
    admin_pass = f"AdminPass_{os.urandom(8).hex()}"
    prefix = f"erp_t_{suffix}_"

    try:
        su = psycopg.connect(ADMIN_PG_DSN, autocommit=True, connect_timeout=5)
    except psycopg.OperationalError as exc:  # pragma: no cover
        pytest.skip(f"PostgreSQL is not available: {exc}")

    secret_store = FileSecretStore(tmp_path / "secrets")
    admin_pass_ref = secret_store.create(admin_pass)

    su.execute(
        sql.SQL(
            "create role {} with login nosuperuser createdb createrole "
            "noreplication nobypassrls password {}"
        ).format(sql.Identifier(admin_role), sql.Literal(admin_pass))
    )

    parsed = conninfo_to_dict(ADMIN_PG_DSN)
    host = parsed.get("host", "localhost")
    port = int(parsed.get("port", 5432))
    ssl_mode = parsed.get("sslmode", "disable")
    admin_dsn = make_conninfo(
        host=host,
        port=port,
        dbname="postgres",
        user=admin_role,
        sslmode=ssl_mode,
    )

    config = ProvisioningConfig(
        admin_dsn=admin_dsn,
        admin_password_ref=admin_pass_ref,
        db_prefix=prefix,
        secret_file_dir=secret_store.base_dir,
        tenant_host=host,
        tenant_port=port,
        tenant_ssl_mode=ssl_mode,
    )

    created_dbs: list[str] = []
    created_roles: list[str] = []

    try:
        yield {
            "config": config,
            "secret_store": secret_store,
            "admin_role": admin_role,
            "admin_pass": admin_pass,
            "control_dsn": control_dsn,
            "su": su,
            "created_dbs": created_dbs,
            "created_roles": created_roles,
        }
    finally:
        for db in created_dbs:
            su.execute(sql.SQL("drop database if exists {} with (force)").format(sql.Identifier(db)))
        for role in created_roles:
            su.execute(sql.SQL("drop role if exists {}").format(sql.Identifier(role)))
        su.execute(sql.SQL("drop role if exists {}").format(sql.Identifier(admin_role)))
        su.close()


def _operator(subject: str = "ops-admin@erasyntech") -> PlatformOperatorPrincipal:
    return PlatformOperatorPrincipal.from_verified(
        subject,
        [PlatformPermission.PROVISION_TENANT, PlatformPermission.CLEANUP_PROVISIONING],
    )


def _service(
    conn: psycopg.Connection, prov_env: dict, *, admin_adapter=None, secret_store=None
) -> TenantProvisioningService:
    return TenantProvisioningService(
        conn,
        prov_env["config"],
        secret_store=secret_store or prov_env["secret_store"],
        admin_adapter=admin_adapter,
        lock_connection_factory=lambda: psycopg.connect(
            prov_env["control_dsn"], autocommit=True, row_factory=dict_row
        ),
    )


def test_happy_path_non_superuser_provisioning_and_activation(
    conn, repos, create_tenant, prov_env
) -> None:
    tenant = create_tenant(tenant_code="acme-bd")
    service = _service(conn, prov_env)
    result = service.provision(_operator(), tenant.tenant_id)

    prov_env["created_dbs"].append(result.attempt.target_database_name)
    prov_env["created_roles"].append(result.attempt.target_role_name)

    assert result.already_provisioned is False
    assert result.attempt.state is ProvisioningAttemptStatus.COMPLETED
    assert result.attempt.requested_by == "ops-admin@erasyntech"
    assert result.connection.status is ConnectionStatus.ACTIVE
    assert result.connection.last_verified_at is not None
    assert result.connection.encrypted_password_ref.startswith("file://")
    assert repos.tenants.get(tenant.tenant_id).status is TenantStatus.PROVISIONING

    # Empty DB: no Tryton tables exist (D-08)
    password = prov_env["secret_store"].retrieve(result.connection.encrypted_password_ref)
    ten_dsn = make_conninfo(
        host=result.connection.host,
        port=result.connection.port,
        dbname=result.connection.database_name,
        user=result.connection.db_user,
        sslmode=result.connection.ssl_mode,
    )
    with psycopg.connect(ten_dsn, password=password) as tconn:
        tables = tconn.execute(
            "select table_name from information_schema.tables where table_schema = 'public'"
        ).fetchall()
        assert tables == []

    # Activation gate succeeds after real verification (D-06)
    activated = repos.tenants.activate(tenant.tenant_id)
    assert activated.status is TenantStatus.ACTIVE

    # Idempotent repeat call returns existing verified connection
    repeat = service.provision(_operator(), tenant.tenant_id)
    assert repeat.already_provisioned is True
    assert repeat.connection.connection_id == result.connection.connection_id

    # Zero entitlements or activation mirror rows created (AC-P6-07)
    assert conn.execute(
        "select count(*) as total from module_entitlement where tenant_id = %s",
        (tenant.tenant_id,),
    ).fetchone()["total"] == 0


def test_platform_operator_authorization_and_customer_status(
    conn, repos, create_tenant, prov_env
) -> None:
    tenant = create_tenant(tenant_code="auth-test")
    service = _service(conn, prov_env)

    tenant_user = AuthenticatedPrincipal.from_grants("tenant-user", [tenant.tenant_id])
    with pytest.raises(PlatformAccessDenied):
        service.provision(tenant_user, tenant.tenant_id)

    read_only_op = PlatformOperatorPrincipal.from_verified(
        "cleanup-only", [PlatformPermission.CLEANUP_PROVISIONING]
    )
    with pytest.raises(PlatformAccessDenied):
        service.provision(read_only_op, tenant.tenant_id)

    conn.execute(
        "update customer set status = 'suspended' where customer_id = %s",
        (tenant.customer_id,),
    )
    with pytest.raises(ProvisioningError, match="customer status"):
        service.provision(_operator(), tenant.tenant_id)


def test_config_validation_rejects_missing_and_inline_passwords(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    for var in (
        "ERASYNTECH_TENANT_ADMIN_DSN",
        "ERASYNTECH_TENANT_ADMIN_PASSWORD_REF",
        "ERASYNTECH_TENANT_DB_PREFIX",
        "ERASYNTECH_SECRET_FILE_DIR",
        "ERASYNTECH_TENANT_DB_HOST",
        "ERASYNTECH_TENANT_DB_PORT",
        "ERASYNTECH_TENANT_DB_SSL_MODE",
    ):
        monkeypatch.delenv(var, raising=False)

    with pytest.raises(ControlDatabaseError):
        ProvisioningConfig.from_env()

    with pytest.raises(ValidationError, match="inline password"):
        ProvisioningConfig(
            admin_dsn="host=localhost dbname=postgres user=admin password=secret",
            admin_password_ref="file:///tmp/admin.secret",
            db_prefix="erp_prod_",
            secret_file_dir=tmp_path / "secrets",
            tenant_host="localhost",
            tenant_port=5432,
            tenant_ssl_mode="disable",
        )

    with pytest.raises(ValidationError, match="inline password"):
        ProvisioningConfig(
            admin_dsn="postgresql://admin:secret@localhost:5432/postgres",
            admin_password_ref="file:///tmp/admin.secret",
            db_prefix="erp_prod_",
            secret_file_dir=tmp_path / "secrets",
            tenant_host="localhost",
            tenant_port=5432,
            tenant_ssl_mode="disable",
        )


def test_naming_boundaries_and_reserved_names() -> None:
    db, role = derive_and_validate_target_names("acme-bd", "erp_prod_", control_db_name="ctrl")
    assert db == "erp_prod_acme_bd"
    assert role == "erp_prod_acme_bd"

    # Overflow > 63 bytes rejected (never truncated)
    with pytest.raises(ValidationError):
        derive_and_validate_target_names("a" * 50, "erp_prod_extra_long_")

    for reserved in ("postgres", "template0", "template1"):
        with pytest.raises(ValidationError, match="reserved"):
            derive_and_validate_target_names(reserved, "erp_prod_"[:0] + "t_" if False else "pg_" )

    with pytest.raises(ValidationError, match="reserved"):
        derive_and_validate_target_names("test", "pg_")

    with pytest.raises(ValidationError, match="control database"):
        derive_and_validate_target_names("control", "erp_prod_", control_db_name="erp_prod_control")


def test_mid_flow_failure_reverse_cleanup_inert_secret_and_append_only_retry(
    conn, repos, create_tenant, prov_env, caplog
) -> None:
    tenant = create_tenant(tenant_code="retry-bd")
    real_admin = PostgresAdminAdapter(
        prov_env["config"].admin_dsn,
        prov_env["config"].admin_password_ref,
        prov_env["secret_store"],
    )

    class FailingVerifyAdmin(PostgresAdminAdapter):
        def verify_tenant_connection(self, **kwargs) -> None:
            raise ProvisioningError("simulated verification failure")

    failing_admin = FailingVerifyAdmin(
        prov_env["config"].admin_dsn,
        prov_env["config"].admin_password_ref,
        prov_env["secret_store"],
    )

    with caplog.at_level(logging.DEBUG):
        with pytest.raises(ProvisioningError, match="simulated verification failure"):
            _service(conn, prov_env, admin_adapter=failing_admin).provision(
                _operator(), tenant.tenant_id
            )

    attempts_repo = ProvisioningAttemptRepository(conn)
    history = attempts_repo.list_for_tenant(tenant.tenant_id)
    assert len(history) == 1
    failed = history[0]
    assert failed.state is ProvisioningAttemptStatus.FAILED
    assert failed.cleanup_status is CleanupStatus.SUCCEEDED
    assert failed.target_secret_ref is not None

    # Choice A1: secret file retained as inert evidence (not deleted)
    assert prov_env["secret_store"].retrieve(failed.target_secret_ref)
    # No database_connection row registered (D-06)
    with pytest.raises(TenantUnavailable):
        repos.tenants.activate(tenant.tenant_id)

    # DB and role were cleaned up
    assert prov_env["su"].execute(
        "select 1 from pg_database where datname = %s", (failed.target_database_name,)
    ).fetchone() is None
    assert prov_env["su"].execute(
        "select 1 from pg_roles where rolname = %s", (failed.target_role_name,)
    ).fetchone() is None

    # Retry succeeds with a NEW attempt row; prior failed row stays intact (D-10)
    ok = _service(conn, prov_env, admin_adapter=real_admin).provision(
        _operator("retry-op@erasyntech"), tenant.tenant_id
    )
    prov_env["created_dbs"].append(ok.attempt.target_database_name)
    prov_env["created_roles"].append(ok.attempt.target_role_name)

    history_after = attempts_repo.list_for_tenant(tenant.tenant_id)
    assert len(history_after) == 2
    assert history_after[0].attempt_id == failed.attempt_id
    assert history_after[0].state is ProvisioningAttemptStatus.FAILED
    assert history_after[1].state is ProvisioningAttemptStatus.COMPLETED
    assert history_after[1].target_secret_ref != failed.target_secret_ref

    # No plaintext password in repr or logs
    pw1 = prov_env["secret_store"].retrieve(failed.target_secret_ref)
    pw2 = prov_env["secret_store"].retrieve(ok.connection.encrypted_password_ref)
    assert pw1 not in repr(failed) and pw2 not in repr(ok.attempt)
    assert pw1 not in caplog.text and pw2 not in caplog.text


def test_database_in_use_cleanup_fails_safely_without_force(
    conn, create_tenant, prov_env
) -> None:
    tenant = create_tenant(tenant_code="inuse-bd")
    db_name, role_name = derive_and_validate_target_names(
        tenant.tenant_code, prov_env["config"].db_prefix
    )
    prov_env["created_dbs"].append(db_name)
    prov_env["created_roles"].append(role_name)

    real_admin = PostgresAdminAdapter(
        prov_env["config"].admin_dsn,
        prov_env["config"].admin_password_ref,
        prov_env["secret_store"],
    )
    active_session: list[psycopg.Connection] = []

    class HoldConnectionVerifyAdmin(PostgresAdminAdapter):
        def verify_tenant_connection(self, **kwargs) -> None:
            dsn = make_conninfo(
                host=kwargs["host"],
                port=kwargs["port"],
                dbname=kwargs["database_name"],
                user=kwargs["role_name"],
                sslmode=kwargs["ssl_mode"],
            )
            c = psycopg.connect(dsn, password=kwargs["password"], autocommit=True)
            active_session.append(c)
            raise ProvisioningError("simulated failure while session open")

    holding_admin = HoldConnectionVerifyAdmin(
        prov_env["config"].admin_dsn,
        prov_env["config"].admin_password_ref,
        prov_env["secret_store"],
    )

    try:
        with pytest.raises(ProvisioningError, match="simulated failure"):
            _service(conn, prov_env, admin_adapter=holding_admin).provision(
                _operator(), tenant.tenant_id
            )

        attempt = ProvisioningAttemptRepository(conn).find_latest_for_tenant(tenant.tenant_id)
        assert attempt is not None
        assert attempt.state is ProvisioningAttemptStatus.FAILED
        assert attempt.cleanup_status is CleanupStatus.FAILED
        assert attempt.cleanup_error is not None

        # Retry is blocked while uncleaned
        with pytest.raises(ProvisioningConflictError, match="incomplete cleanup"):
            _service(conn, prov_env, admin_adapter=real_admin).provision(
                _operator(), tenant.tenant_id
            )
    finally:
        for c in active_session:
            c.close()

    # Now explicit platform-operator cleanup succeeds
    cleaned = _service(conn, prov_env, admin_adapter=real_admin).cleanup(
        _operator(), attempt.attempt_id
    )
    assert cleaned.database_dropped is True
    assert cleaned.role_dropped is True
    assert cleaned.attempt.cleanup_status is CleanupStatus.SUCCEEDED


def test_concurrency_lock_and_crash_recovery(
    conn, create_tenant, prov_env
) -> None:
    tenant = create_tenant(tenant_code="lock-bd")
    service = _service(conn, prov_env)

    # Simulate another worker holding the session advisory lock
    lock_conn = psycopg.connect(prov_env["control_dsn"], autocommit=True)
    try:
        from erasyntech_control.provisioning import _LOCK_NAMESPACE_INT, _tenant_lock_key

        got = lock_conn.execute(
            "select pg_try_advisory_lock(%s, %s)",
            (_LOCK_NAMESPACE_INT, _tenant_lock_key(tenant.tenant_id)),
        ).fetchone()[0]
        assert got is True

        with pytest.raises(ProvisioningConflictError, match="already in progress"):
            service.provision(_operator(), tenant.tenant_id)
    finally:
        lock_conn.close()

    # Simulate crashed non-terminal attempt (session lock released, partial index remains)
    db_name, role_name = derive_and_validate_target_names(
        tenant.tenant_code, prov_env["config"].db_prefix
    )
    attempts = ProvisioningAttemptRepository(conn)
    crashed = attempts.create(
        tenant_id=tenant.tenant_id,
        requested_by="crashed-worker",
        target_host=prov_env["config"].tenant_host,
        target_port=prov_env["config"].tenant_port,
        target_database_name=db_name,
        target_role_name=role_name,
    )
    with pytest.raises(ProvisioningConflictError, match="non-terminal attempt"):
        service.provision(_operator(), tenant.tenant_id)

    cleaned = service.cleanup(_operator(), crashed.attempt_id)
    assert cleaned.attempt.state is ProvisioningAttemptStatus.FAILED
    assert cleaned.attempt.cleanup_status is CleanupStatus.SUCCEEDED
