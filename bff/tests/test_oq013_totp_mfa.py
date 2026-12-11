"""OQ-013 Option A — Admin/Operator TOTP MFA Unit, Integration & Security Tests."""

from __future__ import annotations

import logging
import os
from pathlib import Path
import sys
import tempfile
import time
from uuid import uuid4

from fastapi.testclient import TestClient
import psycopg
from psycopg import sql
from psycopg.conninfo import make_conninfo
from psycopg.rows import dict_row
import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
PLATFORM_ROOT = REPO_ROOT / "platform"

from erasyntech_control import (  # noqa: E402
    ActivationState,
    AwsSecretsManagerStore,
    ConnectionRegistryRepository,
    CustomerRepository,
    EntitlementService,
    FileSecretStore,
    TenantRepository,
    apply_migrations,
)

from erasyntech_bff.app import create_bff_app  # noqa: E402
from erasyntech_bff.control_plane_backend import PostgresControlPlaneBackend  # noqa: E402
from erasyntech_bff.mfa import (  # noqa: E402
    MfaService,
    MfaVerificationError,
    compute_totp,
)
from erasyntech_bff.security import redact_dict  # noqa: E402
from erasyntech_bff.tryton_adapter import TrytonAdapter  # noqa: E402


TRYTON_CONF = REPO_ROOT / "tryton-dev" / "trytond.conf"
ADMIN_PASS_FILE = REPO_ROOT / "tryton-dev" / ".admin_pass"
DEFAULT_ADMIN_DSN = "host=localhost dbname=postgres user=postgres"

os.environ.setdefault("TZ", "UTC")


def test_mfa_unit_totp_replay_recovery_and_secret_store() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        store = FileSecretStore(Path(tmp))
        mfa = MfaService(secret_store=store)

        assert mfa.requires_mfa("tenant_admin") is True
        assert mfa.requires_mfa("platform_operator") is True
        assert mfa.requires_mfa("read_only_viewer") is False
        assert mfa.requires_mfa("erp_operator") is False

        challenge = mfa.start_enrollment("admin@unit.test")
        assert challenge.otpauth_uri.startswith("otpauth://totp/")
        rec = mfa._records["admin@unit.test"]
        assert rec.secret_ref.startswith("file://")
        assert store.retrieve(rec.secret_ref) == challenge.secret

        t0 = 1_700_000_000.0
        code0 = compute_totp(challenge.secret, counter=int(t0 // 30))
        recovery_codes = mfa.confirm_enrollment("admin@unit.test", code0, now=t0)
        assert len(recovery_codes) == 8
        assert mfa.is_enrolled("admin@unit.test") is True

        # Replay of the exact same time step must fail
        with pytest.raises(MfaVerificationError, match="replay"):
            mfa.verify_totp("admin@unit.test", code0, now=t0)

        # Next 30s time step succeeds
        t1 = t0 + 30.0
        code1 = compute_totp(challenge.secret, counter=int(t1 // 30))
        mfa.verify_totp("admin@unit.test", code1, now=t1)

        # Recovery code is single-use
        rem = mfa.verify_recovery_code("admin@unit.test", recovery_codes[0])
        assert rem == 7
        with pytest.raises(MfaVerificationError):
            mfa.verify_recovery_code("admin@unit.test", recovery_codes[0])

        # Redaction covers MFA sensitive keys
        redacted = redact_dict(
            {
                "totp_secret": challenge.secret,
                "otp": code1,
                "recovery_code": recovery_codes[1],
                "secret_ref": rec.secret_ref,
                "subject": "admin@unit.test",
            }
        )
        assert redacted["totp_secret"] == "[REDACTED]"
        assert redacted["otp"] == "[REDACTED]"
        assert redacted["recovery_code"] == "[REDACTED]"
        assert redacted["secret_ref"] == "[REDACTED]"
        assert redacted["subject"] == "admin@unit.test"


@pytest.fixture(scope="module")
def mfa_bff_env():
    if not TRYTON_CONF.exists() or not ADMIN_PASS_FILE.exists():
        pytest.skip("tryton-dev config or admin password not found")

    admin_dsn = os.environ.get("ERASYNTECH_TEST_PG_DSN", DEFAULT_ADMIN_DSN).strip()
    try:
        admin = psycopg.connect(admin_dsn, autocommit=True, connect_timeout=5)
    except psycopg.OperationalError as exc:
        pytest.skip(f"PostgreSQL unavailable: {exc}")

    control_db = f"erasyntech_mfa_{os.urandom(4).hex()}"
    admin.execute(sql.SQL("create database {}").format(sql.Identifier(control_db)))
    control_dsn = make_conninfo(admin_dsn, dbname=control_db)
    ext_tmp = tempfile.mkdtemp(prefix="erasyntech_mfa_secrets_")

    try:
        with psycopg.connect(control_dsn, autocommit=True) as conn:
            apply_migrations(conn)

        with psycopg.connect(control_dsn, row_factory=dict_row) as conn:
            customers = CustomerRepository(conn)
            connections = ConnectionRegistryRepository(conn)
            tenants = TenantRepository(conn, connections)
            entitlements = EntitlementService(conn)

            cust = customers.create(
                legal_name="MFA Test Co", primary_contact_email="mfa@test.example"
            )
            tenant = tenants.create(
                customer_id=cust.customer_id,
                tenant_code="mfa-core",
                display_name="MFA Core",
                industry_id="GEN-01",
            )
            connections.register(
                tenant_id=tenant.tenant_id,
                host="localhost",
                database_name="erp_dev_tryton_core",
                db_user="erasyntech_tryton_dev",
                encrypted_password_ref="file://dev-local-only",
            )
            connections.mark_verified(tenant.tenant_id)
            tenant = tenants.activate(tenant.tenant_id)
            entitlements.grant(
                tenant_id=tenant.tenant_id,
                module_code="MOD-02",
                source="plan_base",
                granted_by="oq013-test",
            )
            entitlements.record_activation(
                tenant_id=tenant.tenant_id,
                module_code="MOD-02",
                activation_state=ActivationState.ACTIVE,
            )

        tryton = TrytonAdapter(TRYTON_CONF)
        cp = PostgresControlPlaneBackend(
            control_dsn=control_dsn,
            tryton=tryton,
            account_directory={
                "admin@mfa.local": (
                    "tenant_admin",
                    frozenset({tenant.tenant_id}),
                    tenant.tenant_id,
                    "admin",
                ),
                "operator@mfa.local": (
                    "platform_operator",
                    frozenset({tenant.tenant_id}),
                    tenant.tenant_id,
                    "admin",
                ),
                "viewer@mfa.local": (
                    "read_only_viewer",
                    frozenset({tenant.tenant_id}),
                    tenant.tenant_id,
                    "admin",
                ),
            },
        )
        secret_store = FileSecretStore(Path(ext_tmp))
        mfa_svc = MfaService(secret_store=secret_store)
        app = create_bff_app(control_plane=cp, tryton=tryton, mfa_service=mfa_svc)
        yield {
            "app": app,
            "mfa": mfa_svc,
            "admin_pw": ADMIN_PASS_FILE.read_text(encoding="utf-8").strip(),
        }
        cp.close()
    finally:
        admin.execute(
            sql.SQL("drop database if exists {} with (force)").format(
                sql.Identifier(control_db)
            )
        )
        admin.close()
        import shutil
        shutil.rmtree(ext_tmp, ignore_errors=True)


def test_bff_fail_closed_mfa_enroll_verify_recover_reset_and_viewer_compat(
    mfa_bff_env, caplog
) -> None:
    app = mfa_bff_env["app"]
    pw = mfa_bff_env["admin_pw"]
    caplog.set_level(logging.INFO, logger="erasyntech.bff.audit")

    # 1. Non-privileged read_only_viewer remains password-only compatible
    viewer = TestClient(app)
    r_v = viewer.post(
        "/api/v1/auth/login", json={"email": "viewer@mfa.local", "password": pw}
    )
    assert r_v.status_code == 200
    assert r_v.json()["mfa"]["required"] is False
    assert r_v.json()["mfa"]["verified"] is True
    assert viewer.get("/api/v1/dashboard/summary").status_code == 200
    # Viewer cannot reset anyone's MFA
    assert (
        viewer.post(
            "/api/v1/auth/mfa/reset",
            json={"target_subject": "operator@mfa.local"},
            headers={"X-CSRF-Token": r_v.json()["csrf_token"]},
        ).status_code
        == 403
    )

    # 2. Privileged tenant_admin login fails closed until MFA is enrolled & verified
    admin_client = TestClient(app)
    r_a = admin_client.post(
        "/api/v1/auth/login", json={"email": "admin@mfa.local", "password": pw}
    )
    assert r_a.status_code == 200
    assert r_a.json()["mfa"] == {"required": True, "verified": False, "enrolled": False}
    csrf_a = r_a.json()["csrf_token"]

    assert admin_client.get("/api/v1/dashboard/summary").status_code == 403
    assert admin_client.get("/api/v1/organization/parties").status_code == 403
    assert admin_client.get("/api/v1/admin/users").status_code == 403
    assert (
        admin_client.post(
            "/api/v1/auth/mfa/reset",
            json={"target_subject": "operator@mfa.local"},
            headers={"X-CSRF-Token": csrf_a},
        ).status_code
        == 403
    )

    # 3. Enroll & confirm TOTP
    r_enr = admin_client.post(
        "/api/v1/auth/mfa/enroll", headers={"X-CSRF-Token": csrf_a}
    )
    assert r_enr.status_code == 200
    secret_a = r_enr.json()["secret"]
    step_now = int(time.time() // 30)
    otp_a = compute_totp(secret_a, counter=step_now)

    r_conf = admin_client.post(
        "/api/v1/auth/mfa/enroll/confirm",
        json={"code": otp_a},
        headers={"X-CSRF-Token": csrf_a},
    )
    assert r_conf.status_code == 200
    assert r_conf.json()["mfa_verified"] is True
    recovery_codes_a = r_conf.json()["recovery_codes"]
    assert len(recovery_codes_a) == 8

    # Now ERP & admin routes succeed
    assert admin_client.get("/api/v1/dashboard/summary").status_code == 200
    assert admin_client.get("/api/v1/admin/users").status_code == 200

    # 4. New login requires MFA verify; replay of otp_a is rejected; recovery works once
    admin_client2 = TestClient(app)
    r_a2 = admin_client2.post(
        "/api/v1/auth/login", json={"email": "admin@mfa.local", "password": pw}
    )
    assert r_a2.json()["mfa"] == {"required": True, "verified": False, "enrolled": True}
    csrf_a2 = r_a2.json()["csrf_token"]
    assert admin_client2.get("/api/v1/dashboard/summary").status_code == 403

    # Replay of same OTP blocked
    assert (
        admin_client2.post(
            "/api/v1/auth/mfa/verify",
            json={"code": otp_a},
            headers={"X-CSRF-Token": csrf_a2},
        ).status_code
        == 401
    )

    # Recovery code unlocks session once, then cannot be reused
    r_rec = admin_client2.post(
        "/api/v1/auth/mfa/recover",
        json={"recovery_code": recovery_codes_a[0]},
        headers={"X-CSRF-Token": csrf_a2},
    )
    assert r_rec.status_code == 200
    assert r_rec.json()["remaining_recovery_codes"] == 7
    assert admin_client2.get("/api/v1/dashboard/summary").status_code == 200

    # 5. Platform operator enrolls, then MFA-verified admin resets operator MFA
    op_client = TestClient(app)
    r_op = op_client.post(
        "/api/v1/auth/login", json={"email": "operator@mfa.local", "password": pw}
    )
    csrf_op = r_op.json()["csrf_token"]
    op_secret = op_client.post(
        "/api/v1/auth/mfa/enroll", headers={"X-CSRF-Token": csrf_op}
    ).json()["secret"]
    op_otp = compute_totp(op_secret, counter=int(time.time() // 30))
    assert (
        op_client.post(
            "/api/v1/auth/mfa/enroll/confirm",
            json={"code": op_otp},
            headers={"X-CSRF-Token": csrf_op},
        ).status_code
        == 200
    )
    assert op_client.get("/api/v1/dashboard/summary").status_code == 200

    # Verified admin resets operator MFA -> operator session immediately revoked (401)
    r_rst = admin_client.post(
        "/api/v1/auth/mfa/reset",
        json={"target_subject": "operator@mfa.local"},
        headers={"X-CSRF-Token": csrf_a},
    )
    assert r_rst.status_code == 200
    assert op_client.get("/api/v1/dashboard/summary").status_code == 401

    # 6. Rate limiting triggers 429 on MFA verify abuse
    for _ in range(8):
        admin_client2.post(
            "/api/v1/auth/mfa/verify",
            json={"code": "000000"},
            headers={"X-CSRF-Token": csrf_a2},
        )
    assert (
        admin_client2.post(
            "/api/v1/auth/mfa/verify",
            json={"code": "000000"},
            headers={"X-CSRF-Token": csrf_a2},
        ).status_code
        == 429
    )

    # 7. Audit log never contains secrets, OTPs, or recovery codes
    joined_logs = "\n".join(r.getMessage() for r in caplog.records)
    assert secret_a not in joined_logs
    assert otp_a not in joined_logs
    assert recovery_codes_a[0] not in joined_logs
    assert op_secret not in joined_logs


def test_mfa_integration_with_aws_secrets_manager_store() -> None:
    """Verify MfaService protects TOTP secrets using AwsSecretsManagerStore (secretsmanager://)."""
    import boto3
    from botocore.stub import ANY, Stubber

    client = boto3.client(
        "secretsmanager",
        region_name="ap-southeast-1",
        aws_access_key_id="stub-key",
        aws_secret_access_key="stub-secret",
    )
    stubber = Stubber(client)
    aws_store = AwsSecretsManagerStore(
        region_name="ap-southeast-1",
        secret_prefix="erasyntech/mfa/",
        client=client,
    )
    mfa = MfaService(secret_store=aws_store)

    stubber.add_response(
        "create_secret",
        {"Name": "erasyntech/mfa/admin"},
        {"Name": ANY, "SecretString": ANY},
    )
    with stubber:
        challenge = mfa.start_enrollment("admin@aws-mfa.test")

    rec = mfa._records["admin@aws-mfa.test"]
    assert rec.secret_ref.startswith("secretsmanager://erasyntech/mfa/")

    t0 = 1_700_000_000.0
    otp = compute_totp(challenge.secret, counter=int(t0 // 30))
    stubber.add_response(
        "get_secret_value",
        {"Name": "erasyntech/mfa/admin", "SecretString": challenge.secret},
        {"SecretId": ANY},
    )
    with stubber:
        codes = mfa.confirm_enrollment("admin@aws-mfa.test", otp, now=t0)
    assert len(codes) == 8
    stubber.assert_no_pending_responses()
