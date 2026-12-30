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
        assert mfa.requires_mfa("super_admin") is True
        assert mfa.requires_mfa("inqilab_manager") is True
        assert mfa.requires_mfa("cms_author") is True
        assert mfa.requires_mfa("cms_editor") is True
        assert mfa.requires_mfa("cms_reviewer") is True
        assert mfa.requires_mfa("cms_publisher") is True
        # Mixed-case and whitespace normalization must not bypass MFA
        assert mfa.requires_mfa("CMS_Author") is True
        assert mfa.requires_mfa("  CMS_PUBLISHER  ") is True
        assert mfa.requires_mfa("Cms_Editor") is True
        assert mfa.requires_mfa("Cms_Reviewer") is True
        assert mfa.requires_mfa("Tenant_Admin") is True
        assert mfa.requires_mfa("Platform_Operator") is True
        assert mfa.requires_mfa("Super_Admin") is True
        assert mfa.requires_mfa("Inqilab_Manager") is True
        # Ordinary non-privileged roles remain unaffected
        assert mfa.requires_mfa("read_only_viewer") is False
        assert mfa.requires_mfa("erp_operator") is False
        assert mfa.requires_mfa("inqilab_read_only") is False
        assert mfa.requires_mfa("customer_user") is False
        assert mfa.requires_mfa("Read_Only_Viewer") is False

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
                "super@mfa.local": (
                    "super_admin",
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

    # 3. Enroll & confirm TOTP (rotates session ID and CSRF token)
    pre_sid_a = admin_client.cookies.get("erasyntech_session")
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
    rotated_csrf_a = r_conf.json()["csrf_token"]
    post_sid_a = admin_client.cookies.get("erasyntech_session")
    assert post_sid_a != pre_sid_a
    assert rotated_csrf_a != csrf_a
    # Old pre-MFA session ID is revoked (fixation prevented)
    old_client_a = TestClient(app)
    old_client_a.cookies.set("erasyntech_session", pre_sid_a)
    assert old_client_a.get("/api/v1/auth/me").status_code == 401
    # Old CSRF token rejected on state-changing endpoint
    assert (
        admin_client.post(
            "/api/v1/auth/mfa/reset",
            json={"target_subject": "operator@mfa.local"},
            headers={"X-CSRF-Token": csrf_a},
        ).status_code
        == 403
    )
    csrf_a = rotated_csrf_a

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

    # Recovery code unlocks session once, rotates CSRF, then cannot be reused
    r_rec = admin_client2.post(
        "/api/v1/auth/mfa/recover",
        json={"recovery_code": recovery_codes_a[0]},
        headers={"X-CSRF-Token": csrf_a2},
    )
    assert r_rec.status_code == 200
    assert r_rec.json()["remaining_recovery_codes"] == 7
    assert r_rec.json()["csrf_token"] != csrf_a2
    csrf_a2 = r_rec.json()["csrf_token"]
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

    # tenant_admin must NOT reset platform_operator (403); operator session stays active
    r_denied = admin_client.post(
        "/api/v1/auth/mfa/reset",
        json={"target_subject": "operator@mfa.local"},
        headers={"X-CSRF-Token": csrf_a},
    )
    assert r_denied.status_code == 403
    assert op_client.get("/api/v1/dashboard/summary").status_code == 200

    # MFA-verified super_admin resets operator MFA -> operator session immediately revoked (401)
    super_client = TestClient(app)
    r_s = super_client.post(
        "/api/v1/auth/login", json={"email": "super@mfa.local", "password": pw}
    )
    assert r_s.status_code == 200
    csrf_s = r_s.json()["csrf_token"]
    s_secret = super_client.post(
        "/api/v1/auth/mfa/enroll", headers={"X-CSRF-Token": csrf_s}
    ).json()["secret"]
    s_otp = compute_totp(s_secret, counter=int(time.time() // 30))
    s_conf = super_client.post(
        "/api/v1/auth/mfa/enroll/confirm",
        json={"code": s_otp},
        headers={"X-CSRF-Token": csrf_s},
    )
    assert s_conf.status_code == 200
    csrf_s = s_conf.json()["csrf_token"]
    r_rst = super_client.post(
        "/api/v1/auth/mfa/reset",
        json={"target_subject": "operator@mfa.local"},
        headers={"X-CSRF-Token": csrf_s},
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


def test_cms_roles_require_mfa_and_block_unverified_cms_access() -> None:
    """All four CMS roles (and mixed-case variants) require MFA on login and cannot access CMS routes until verified."""
    from erasyntech_control.cms import CmsService

    class _DummyTryton:
        pass

    class _CmsFakeControlPlane:
        def __init__(self) -> None:
            self.tenant_id = uuid4()
            self.role_map = {
                "author@cms-mfa.test": "cms_author",
                "editor@cms-mfa.test": "cms_editor",
                "reviewer@cms-mfa.test": "cms_reviewer",
                "publisher@cms-mfa.test": "cms_publisher",
                "mixed@cms-mfa.test": "  CMS_Publisher  ",
                "viewer@cms-mfa.test": "read_only_viewer",
                "operator@cms-mfa.test": "erp_operator",
                "inqro@cms-mfa.test": "inqilab_read_only",
                "customer@cms-mfa.test": "customer_user",
            }

        def authenticate_account(self, email: str, password: str):
            role = self.role_map[email]
            return (
                email,
                role,
                role,
                frozenset({self.tenant_id}),
                self.tenant_id,
                1,
                frozenset({1}),
            )

        def resolve_tenant_db(self, principal, tenant_id):
            return "erasyntech_test"

        def check_entitlement(self, tenant_id, module_code):
            return True

        def is_healthy(self):
            return True

    with tempfile.TemporaryDirectory() as tmp:
        from erasyntech_bff.security import ServerSessionStore

        mfa_svc = MfaService(secret_store=FileSecretStore(Path(tmp)))
        session_store = ServerSessionStore()
        cp = _CmsFakeControlPlane()
        cms = CmsService()
        app = create_bff_app(
            control_plane=cp,
            tryton=_DummyTryton(),
            mfa_service=mfa_svc,
            session_store=session_store,
            cms_service=cms,
        )

        # 1. All four CMS roles + mixed-case variant fail closed until MFA verified
        for email in (
            "author@cms-mfa.test",
            "editor@cms-mfa.test",
            "reviewer@cms-mfa.test",
            "publisher@cms-mfa.test",
            "mixed@cms-mfa.test",
        ):
            client = TestClient(app)
            login = client.post(
                "/api/v1/auth/login", json={"email": email, "password": "pw"}
            )
            assert login.status_code == 200
            assert login.json()["mfa"] == {
                "required": True,
                "verified": False,
                "enrolled": False,
            }
            csrf = login.json()["csrf_token"]

            r_session = client.get("/api/v1/admin/session?scope=cms")
            assert r_session.status_code == 403
            assert r_session.json()["detail"] == "MFA verification required"

            r_pages = client.get("/api/v1/admin/cms/pages")
            assert r_pages.status_code == 403
            assert r_pages.json()["detail"] == "MFA verification required"

            r_create = client.post(
                "/api/v1/admin/cms/pages",
                headers={"X-CSRF-Token": csrf},
                json={
                    "page_type": "landing",
                    "slug": "mfa-blocked",
                    "title_en": "Blocked",
                    "blocks": [],
                },
            )
            assert r_create.status_code == 403
            assert r_create.json()["detail"] == "MFA verification required"

        # 2. Verify CMS routes succeed once the session is MFA-verified
        pub_client = TestClient(app)
        login_pub = pub_client.post(
            "/api/v1/auth/login",
            json={"email": "publisher@cms-mfa.test", "password": "pw"},
        )
        assert login_pub.status_code == 200
        assert login_pub.json()["mfa"]["required"] is True
        assert login_pub.json()["mfa"]["verified"] is False
        # Mark session verified via the explicit ServerSessionStore (simulates completed MFA verify)
        sid = pub_client.cookies.get("erasyntech_session")
        assert sid is not None
        rec = session_store.get(sid)
        assert rec is not None
        rec.mfa_verified = True
        session_store.save(rec)
        assert pub_client.get("/api/v1/admin/session?scope=cms").status_code == 200
        assert pub_client.get("/api/v1/admin/cms/pages").status_code == 200
        assert pub_client.get("/api/v1/admin/cms/audit").status_code == 200

        # 3. Ordinary non-privileged roles are unaffected (mfa.required=False, mfa.verified=True)
        for email in (
            "viewer@cms-mfa.test",
            "operator@cms-mfa.test",
            "inqro@cms-mfa.test",
            "customer@cms-mfa.test",
        ):
            client = TestClient(app)
            login = client.post(
                "/api/v1/auth/login", json={"email": email, "password": "pw"}
            )
            assert login.status_code == 200
            assert login.json()["mfa"]["required"] is False
            assert login.json()["mfa"]["verified"] is True


def test_cms_roles_self_service_mfa_enroll_verify_recover_and_isolation() -> None:
    """CMS-only roles can complete self-service MFA without DASHBOARD_READ while staying fail-closed and isolated."""
    from erasyntech_control.cms import CmsService

    class _DummyTryton:
        pass

    class _CmsSelfServiceControlPlane:
        def __init__(self) -> None:
            self.tenant_id = uuid4()
            self.role_map = {
                "author@cms-ss.test": "cms_author",
                "editor@cms-ss.test": "cms_editor",
                "reviewer@cms-ss.test": "cms_reviewer",
                "publisher@cms-ss.test": "cms_publisher",
                "viewer@cms-ss.test": "read_only_viewer",
            }

        def authenticate_account(self, email: str, password: str):
            role = self.role_map[email]
            return (
                email,
                role,
                role,
                frozenset({self.tenant_id}),
                self.tenant_id,
                1,
                frozenset({1}),
            )

        def resolve_tenant_db(self, principal, tenant_id):
            return "erasyntech_test"

        def check_entitlement(self, tenant_id, module_code):
            return True

        def is_healthy(self):
            return True

    with tempfile.TemporaryDirectory() as tmp:
        mfa_svc = MfaService(secret_store=FileSecretStore(Path(tmp)))
        cp = _CmsSelfServiceControlPlane()
        cms = CmsService()
        app = create_bff_app(
            control_plane=cp,
            tryton=_DummyTryton(),
            mfa_service=mfa_svc,
            cms_service=cms,
        )

        # 1. Unauthenticated requests denied (401) on all four MFA self-service endpoints
        anon = TestClient(app)
        assert anon.post("/api/v1/auth/mfa/enroll").status_code == 401
        assert (
            anon.post("/api/v1/auth/mfa/enroll/confirm", json={"code": "123456"}).status_code
            == 401
        )
        assert anon.post("/api/v1/auth/mfa/verify", json={"code": "123456"}).status_code == 401
        assert (
            anon.post("/api/v1/auth/mfa/recover", json={"recovery_code": "AAAA-BBBB"}).status_code
            == 401
        )

        enrolled_data: dict[str, tuple[str, list[str], str]] = {}

        # 2. All four CMS roles enroll, confirm, stay denied on ERP, and gain CMS access after verify
        for email in (
            "author@cms-ss.test",
            "editor@cms-ss.test",
            "reviewer@cms-ss.test",
            "publisher@cms-ss.test",
        ):
            client = TestClient(app)
            login = client.post(
                "/api/v1/auth/login", json={"email": email, "password": "pw"}
            )
            assert login.status_code == 200
            assert login.json()["mfa"] == {
                "required": True,
                "verified": False,
                "enrolled": False,
            }
            csrf = login.json()["csrf_token"]

            # Protected CMS routes denied before verification
            assert client.get("/api/v1/admin/session?scope=cms").status_code == 403
            assert client.get("/api/v1/admin/cms/pages").status_code == 403

            # Missing/invalid CSRF rejected (403) on all four self-service endpoints
            assert client.post("/api/v1/auth/mfa/enroll").status_code == 403
            assert (
                client.post(
                    "/api/v1/auth/mfa/enroll",
                    headers={"X-CSRF-Token": "wrong-csrf"},
                ).status_code
                == 403
            )
            assert (
                client.post(
                    "/api/v1/auth/mfa/enroll/confirm",
                    json={"code": "123456"},
                    headers={"X-CSRF-Token": "wrong-csrf"},
                ).status_code
                == 403
            )
            assert (
                client.post(
                    "/api/v1/auth/mfa/verify",
                    json={"code": "123456"},
                ).status_code
                == 403
            )
            assert (
                client.post(
                    "/api/v1/auth/mfa/recover",
                    json={"recovery_code": "AAAA-BBBB"},
                ).status_code
                == 403
            )

            # Enroll succeeds without DASHBOARD_READ
            enr = client.post(
                "/api/v1/auth/mfa/enroll", headers={"X-CSRF-Token": csrf}
            )
            assert enr.status_code == 200
            secret = enr.json()["secret"]
            otp = compute_totp(secret, counter=int(time.time() // 30))

            # Confirm succeeds and returns 8 single-use recovery codes
            conf = client.post(
                "/api/v1/auth/mfa/enroll/confirm",
                json={"code": otp},
                headers={"X-CSRF-Token": csrf},
            )
            assert conf.status_code == 200
            assert conf.json()["mfa_verified"] is True
            recovery_codes = conf.json()["recovery_codes"]
            assert len(recovery_codes) == 8
            enrolled_data[email] = (secret, recovery_codes, otp)

            # CMS routes succeed after verification; tenant ERP dashboard remains denied (403)
            assert client.get("/api/v1/admin/session?scope=cms").status_code == 200
            assert client.get("/api/v1/admin/cms/pages").status_code == 200
            assert client.get("/api/v1/dashboard/summary").status_code == 403

        # 3. Cross-account/session isolation + recovery code flow + OTP replay rejection
        author_secret, author_codes, author_otp = enrolled_data["author@cms-ss.test"]
        editor_secret, editor_codes, _ = enrolled_data["editor@cms-ss.test"]

        author_c = TestClient(app)
        r_a = author_c.post(
            "/api/v1/auth/login", json={"email": "author@cms-ss.test", "password": "pw"}
        )
        csrf_a = r_a.json()["csrf_token"]
        assert r_a.json()["mfa"] == {"required": True, "verified": False, "enrolled": True}

        editor_c = TestClient(app)
        r_e = editor_c.post(
            "/api/v1/auth/login", json={"email": "editor@cms-ss.test", "password": "pw"}
        )
        csrf_e = r_e.json()["csrf_token"]
        assert r_e.json()["mfa"] == {"required": True, "verified": False, "enrolled": True}

        # Replay of enrollment OTP rejected (401)
        assert (
            author_c.post(
                "/api/v1/auth/mfa/verify",
                json={"code": author_otp},
                headers={"X-CSRF-Token": csrf_a},
            ).status_code
            == 401
        )

        # Author cannot use Editor's recovery code (cross-account isolation)
        assert (
            author_c.post(
                "/api/v1/auth/mfa/recover",
                json={"recovery_code": editor_codes[0]},
                headers={"X-CSRF-Token": csrf_a},
            ).status_code
            == 401
        )

        # Author verifies with own recovery code (even with extra spoofed subject field ignored)
        rec_a = author_c.post(
            "/api/v1/auth/mfa/recover",
            json={"recovery_code": author_codes[0], "subject": "editor@cms-ss.test"},
            headers={"X-CSRF-Token": csrf_a},
        )
        assert rec_a.status_code == 200
        assert rec_a.json()["mfa_verified"] is True
        assert rec_a.json()["remaining_recovery_codes"] == 7
        # Recovery code unlocks session once, rotates CSRF, and cannot be reused
        assert rec_a.json()["csrf_token"] != csrf_a
        csrf_a = rec_a.json()["csrf_token"]
        assert author_c.get("/api/v1/admin/cms/pages").status_code == 200

        # Editor's session remains unverified and denied (session isolation)
        assert editor_c.get("/api/v1/admin/cms/pages").status_code == 403

        # Reusing the same recovery code is rejected (401)
        assert (
            author_c.post(
                "/api/v1/auth/mfa/recover",
                json={"recovery_code": author_codes[0]},
                headers={"X-CSRF-Token": csrf_a},
            ).status_code
            == 401
        )

        # TOTP verify on a valid next step unlocks Editor and rotates session + CSRF
        pre_sid_e = editor_c.cookies.get("erasyntech_session")
        next_step = int(time.time() // 30) + 1
        editor_next_otp = compute_totp(editor_secret, counter=next_step)
        r_ve = editor_c.post(
            "/api/v1/auth/mfa/verify",
            json={"code": editor_next_otp},
            headers={"X-CSRF-Token": csrf_e},
        )
        assert r_ve.status_code == 200
        assert editor_c.cookies.get("erasyntech_session") != pre_sid_e
        assert r_ve.json()["csrf_token"] != csrf_e
        assert editor_c.get("/api/v1/admin/cms/pages").status_code == 200

        # 4. Rate limiting triggers 429 on MFA verify abuse for CMS-only role
        pub_c = TestClient(app)
        csrf_p = pub_c.post(
            "/api/v1/auth/login",
            json={"email": "publisher@cms-ss.test", "password": "pw"},
        ).json()["csrf_token"]
        for _ in range(8):
            pub_c.post(
                "/api/v1/auth/mfa/verify",
                json={"code": "000000"},
                headers={"X-CSRF-Token": csrf_p},
            )
        assert (
            pub_c.post(
                "/api/v1/auth/mfa/verify",
                json={"code": "000000"},
                headers={"X-CSRF-Token": csrf_p},
            ).status_code
            == 429
        )

        # 5. Non-privileged role remains unaffected
        viewer = TestClient(app)
        r_v = viewer.post(
            "/api/v1/auth/login", json={"email": "viewer@cms-ss.test", "password": "pw"}
        )
        assert r_v.status_code == 200
        assert r_v.json()["mfa"]["required"] is False
        assert r_v.json()["mfa"]["verified"] is True


def test_mfa_reset_governance_matrix(caplog) -> None:
    """Enforce strict role hierarchy, tenant isolation, self-reset ban, and fail-closed target verification."""
    from erasyntech_bff.mfa import authorize_mfa_reset

    caplog.set_level(logging.INFO, logger="erasyntech.bff.audit")
    t1 = uuid4()
    t2 = uuid4()

    # Unit matrix for authorize_mfa_reset (pure policy checks)
    assert authorize_mfa_reset(
        actor_subject="sa@test",
        actor_role="super_admin",
        actor_tenant_id=t1,
        target_subject="ta2@test",
        target_role="tenant_admin",
        target_tenant_ids=frozenset({t2}),
    ) == (True, "allowed_super_admin")
    assert authorize_mfa_reset(
        actor_subject="sa@test",
        actor_role="super_admin",
        actor_tenant_id=t1,
        target_subject="sa@test",
        target_role="super_admin",
        target_tenant_ids=frozenset({t1}),
    ) == (False, "self_reset_forbidden")
    assert authorize_mfa_reset(
        actor_subject="sa@test",
        actor_role="super_admin",
        actor_tenant_id=t1,
        target_subject="ghost@test",
        target_role="not_a_real_role",
        target_tenant_ids=frozenset({t1}),
    ) == (False, "unknown_target_role")
    assert authorize_mfa_reset(
        actor_subject="sa@test",
        actor_role="super_admin",
        actor_tenant_id=t1,
        target_subject="orphan@test",
        target_role="erp_operator",
        target_tenant_ids=frozenset(),
    ) == (False, "target_tenant_unverified")

    # tenant_admin rules (Owner-approved C2 explicit allowlist, same tenant only)
    for allowed_role in (
        "inqilab_manager",
        "inqilab_read_only",
        "erp_operator",
        "read_only_viewer",
        "customer_user",
    ):
        assert authorize_mfa_reset(
            actor_subject="ta1@test",
            actor_role="tenant_admin",
            actor_tenant_id=t1,
            target_subject="target@test",
            target_role=allowed_role,
            target_tenant_ids=frozenset({t1}),
        ) == (True, "allowed_tenant_admin")
    for forbidden_role in (
        "super_admin",
        "tenant_admin",
        "platform_operator",
        "cms_author",
        "cms_editor",
        "cms_reviewer",
        "cms_publisher",
    ):
        allowed, reason = authorize_mfa_reset(
            actor_subject="ta1@test",
            actor_role="tenant_admin",
            actor_tenant_id=t1,
            target_subject="target@test",
            target_role=forbidden_role,
            target_tenant_ids=frozenset({t1}),
        )
        assert allowed is False
        assert reason == "target_role_forbidden"
    assert authorize_mfa_reset(
        actor_subject="ta1@test",
        actor_role="tenant_admin",
        actor_tenant_id=t1,
        target_subject="viewer2@test",
        target_role="read_only_viewer",
        target_tenant_ids=frozenset({t2}),
    ) == (False, "cross_tenant_forbidden")

    # platform_operator rules
    assert authorize_mfa_reset(
        actor_subject="op1@test",
        actor_role="platform_operator",
        actor_tenant_id=t1,
        target_subject="ta1@test",
        target_role="tenant_admin",
        target_tenant_ids=frozenset({t1}),
    ) == (True, "allowed_platform_operator")
    for forbidden_role in (
        "super_admin",
        "platform_operator",
        "cms_author",
        "cms_editor",
        "cms_reviewer",
        "cms_publisher",
    ):
        allowed, reason = authorize_mfa_reset(
            actor_subject="op1@test",
            actor_role="platform_operator",
            actor_tenant_id=t1,
            target_subject="target@test",
            target_role=forbidden_role,
            target_tenant_ids=frozenset({t1}),
        )
        assert allowed is False
        assert reason == "target_role_forbidden"
    assert authorize_mfa_reset(
        actor_subject="op1@test",
        actor_role="platform_operator",
        actor_tenant_id=t1,
        target_subject="ta2@test",
        target_role="tenant_admin",
        target_tenant_ids=frozenset({t2}),
    ) == (False, "cross_tenant_forbidden")

    # Non-reset roles denied directly
    for actor_role in (
        "inqilab_manager",
        "cms_author",
        "cms_editor",
        "cms_reviewer",
        "cms_publisher",
        "erp_operator",
        "read_only_viewer",
        "unknown_role",
    ):
        allowed, reason = authorize_mfa_reset(
            actor_subject="actor@test",
            actor_role=actor_role,
            actor_tenant_id=t1,
            target_subject="target@test",
            target_role="erp_operator",
            target_tenant_ids=frozenset({t1}),
        )
        assert allowed is False
        assert reason == "actor_role_forbidden"

    # HTTP integration tests against /api/v1/auth/mfa/reset
    class _DummyTryton:
        pass

    class _ResetFakeControlPlane:
        def __init__(self) -> None:
            self.accounts: dict[str, tuple[str, frozenset, object]] = {
                "sa@rst.test": ("super_admin", frozenset({t1}), t1),
                "ta1@rst.test": ("tenant_admin", frozenset({t1}), t1),
                "ta1_peer@rst.test": ("tenant_admin", frozenset({t1}), t1),
                "ta2@rst.test": ("tenant_admin", frozenset({t2}), t2),
                "op1@rst.test": ("platform_operator", frozenset({t1}), t1),
                "op1_peer@rst.test": ("platform_operator", frozenset({t1}), t1),
                "mgr1@rst.test": ("inqilab_manager", frozenset({t1}), t1),
                "mgr2@rst.test": ("inqilab_manager", frozenset({t2}), t2),
                "cms_pub@rst.test": ("cms_publisher", frozenset({t1}), t1),
                "mystery@rst.test": ("mystery_role", frozenset({t1}), t1),
            }

        def get_account_metadata(self, email: str):
            key = email.strip().lower()
            entry = self.accounts.get(key)
            if entry is None:
                return None
            role, tids, default_tid = entry
            return (key, role, tids, default_tid)

        def authenticate_account(self, email: str, password: str):
            key = email.strip().lower()
            role, tids, default_tid = self.accounts[key]
            return (key, role, role, tids, default_tid, 1, frozenset({1}))

        def resolve_tenant_db(self, principal, tenant_id):
            return "erasyntech_test"

        def check_entitlement(self, tenant_id, module_code):
            return True

        def is_healthy(self):
            return True

    def _login_and_verify(client: TestClient, email: str) -> tuple[str, str]:
        r = client.post("/api/v1/auth/login", json={"email": email, "password": "pw"})
        assert r.status_code == 200
        csrf = r.json()["csrf_token"]
        enr = client.post("/api/v1/auth/mfa/enroll", headers={"X-CSRF-Token": csrf})
        assert enr.status_code == 200
        secret = enr.json()["secret"]
        otp = compute_totp(secret, counter=int(time.time() // 30))
        conf = client.post(
            "/api/v1/auth/mfa/enroll/confirm",
            json={"code": otp},
            headers={"X-CSRF-Token": csrf},
        )
        assert conf.status_code == 200
        return conf.json()["csrf_token"], secret

    with tempfile.TemporaryDirectory() as tmp:
        mfa_svc = MfaService(secret_store=FileSecretStore(Path(tmp)))
        cp = _ResetFakeControlPlane()
        app = create_bff_app(
            control_plane=cp, tryton=_DummyTryton(), mfa_service=mfa_svc
        )

        sa_c = TestClient(app)
        csrf_sa, sa_secret = _login_and_verify(sa_c, "sa@rst.test")
        ta1_c = TestClient(app)
        csrf_ta1, _ = _login_and_verify(ta1_c, "ta1@rst.test")
        op1_c = TestClient(app)
        csrf_op1, _ = _login_and_verify(op1_c, "op1@rst.test")
        mgr1_c = TestClient(app)
        csrf_mgr1, _ = _login_and_verify(mgr1_c, "mgr1@rst.test")
        cms_c = TestClient(app)
        csrf_cms, _ = _login_and_verify(cms_c, "cms_pub@rst.test")

        # Unauthorized roles cannot reset
        assert (
            mgr1_c.post(
                "/api/v1/auth/mfa/reset",
                json={"target_subject": "ta1@rst.test"},
                headers={"X-CSRF-Token": csrf_mgr1},
            ).status_code
            == 403
        )
        assert (
            cms_c.post(
                "/api/v1/auth/mfa/reset",
                json={"target_subject": "ta1@rst.test"},
                headers={"X-CSRF-Token": csrf_cms},
            ).status_code
            == 403
        )

        # Missing CSRF rejected (403)
        assert (
            sa_c.post(
                "/api/v1/auth/mfa/reset",
                json={"target_subject": "mgr2@rst.test"},
            ).status_code
            == 403
        )

        # Self-reset denied (403)
        assert (
            sa_c.post(
                "/api/v1/auth/mfa/reset",
                json={"target_subject": "sa@rst.test"},
                headers={"X-CSRF-Token": csrf_sa},
            ).status_code
            == 403
        )

        # Missing target -> 404; unknown target role -> 403
        assert (
            sa_c.post(
                "/api/v1/auth/mfa/reset",
                json={"target_subject": "does-not-exist@rst.test"},
                headers={"X-CSRF-Token": csrf_sa},
            ).status_code
            == 404
        )
        assert (
            sa_c.post(
                "/api/v1/auth/mfa/reset",
                json={"target_subject": "mystery@rst.test"},
                headers={"X-CSRF-Token": csrf_sa},
            ).status_code
            == 403
        )

        # tenant_admin denied on super_admin, peer tenant_admin, platform_operator, CMS, cross-tenant
        for denied_target in (
            "sa@rst.test",
            "ta1_peer@rst.test",
            "op1@rst.test",
            "cms_pub@rst.test",
            "mgr2@rst.test",
        ):
            assert (
                ta1_c.post(
                    "/api/v1/auth/mfa/reset",
                    json={"target_subject": denied_target},
                    headers={"X-CSRF-Token": csrf_ta1},
                ).status_code
                == 403
            )

        # tenant_admin allowed on eligible same-tenant account (mgr1)
        assert (
            ta1_c.post(
                "/api/v1/auth/mfa/reset",
                json={"target_subject": "mgr1@rst.test"},
                headers={"X-CSRF-Token": csrf_ta1},
            ).status_code
            == 200
        )
        assert mfa_svc.is_enrolled("mgr1@rst.test") is False
        assert mgr1_c.get("/api/v1/dashboard/summary").status_code == 401

        # platform_operator denied on super_admin, peer platform_operator, CMS, cross-tenant
        for denied_target in (
            "sa@rst.test",
            "op1_peer@rst.test",
            "cms_pub@rst.test",
            "ta2@rst.test",
        ):
            assert (
                op1_c.post(
                    "/api/v1/auth/mfa/reset",
                    json={"target_subject": denied_target},
                    headers={"X-CSRF-Token": csrf_op1},
                ).status_code
                == 403
            )

        # super_admin allowed across tenants (resets ta2 and cms_pub)
        assert (
            sa_c.post(
                "/api/v1/auth/mfa/reset",
                json={"target_subject": "ta2@rst.test"},
                headers={"X-CSRF-Token": csrf_sa},
            ).status_code
            == 200
        )
        assert (
            sa_c.post(
                "/api/v1/auth/mfa/reset",
                json={"target_subject": "cms_pub@rst.test"},
                headers={"X-CSRF-Token": csrf_sa},
            ).status_code
            == 200
        )

        # Verify fail-closed when control_plane lacks get_account_metadata
        class _NoLookupCP:
            def authenticate_account(self, email: str, password: str):
                return ("sa@rst.test", "SA", "super_admin", frozenset({t1}), t1, 1, frozenset({1}))

            def resolve_tenant_db(self, principal, tenant_id):
                return "erasyntech_test"

            def check_entitlement(self, tenant_id, module_code):
                return True

            def is_healthy(self):
                return True

        app_nolookup = create_bff_app(
            control_plane=_NoLookupCP(),
            tryton=_DummyTryton(),
            mfa_service=MfaService(secret_store=FileSecretStore(Path(tmp))),
        )
        nl_c = TestClient(app_nolookup)
        csrf_nl, _ = _login_and_verify(nl_c, "sa@rst.test")
        assert (
            nl_c.post(
                "/api/v1/auth/mfa/reset",
                json={"target_subject": "mgr1@rst.test"},
                headers={"X-CSRF-Token": csrf_nl},
            ).status_code
            == 403
        )

        # No secrets in audit logs
        joined_logs = "\n".join(r.getMessage() for r in caplog.records)
        assert sa_secret not in joined_logs


def test_session_mfa_defaults_fail_closed_and_strict_deserialization() -> None:
    """SessionRecord, ServerSessionStore, and PostgresSessionStore fail closed on omitted or malformed MFA state."""
    from datetime import datetime, timedelta, timezone
    from erasyntech_bff.postgres_runtime_state import PostgresSessionStore
    from erasyntech_bff.security import Permission, ServerSessionStore, SessionRecord

    tid = uuid4()
    exp = datetime.now(timezone.utc) + timedelta(hours=1)

    # 1. SessionRecord defaults fail closed
    rec = SessionRecord(
        session_id="sid-1",
        subject="admin@test",
        display_name="Admin",
        role_name="super_admin",
        permissions=frozenset({Permission.DASHBOARD_READ}),
        tenant_id=tid,
        tenant_ids=frozenset({tid}),
        company_id=1,
        allowed_company_ids=frozenset({1}),
        tryton_user_id=1,
        csrf_token="csrf-1",
        expires_at=exp,
    )
    assert rec.mfa_required is True
    assert rec.mfa_verified is False

    # 2. SessionRecord rejects malformed non-bool MFA flags
    for bad_req, bad_ver in ((None, False), (True, None), ("false", True), (1, 0)):
        with pytest.raises(ValueError, match="strict booleans"):
            SessionRecord(
                session_id="sid-bad",
                subject="admin@test",
                display_name="Admin",
                role_name="super_admin",
                permissions=frozenset(),
                tenant_id=tid,
                tenant_ids=frozenset({tid}),
                company_id=1,
                allowed_company_ids=frozenset({1}),
                tryton_user_id=1,
                csrf_token="csrf-bad",
                expires_at=exp,
                mfa_required=bad_req,  # type: ignore[arg-type]
                mfa_verified=bad_ver,  # type: ignore[arg-type]
            )

    # 3. ServerSessionStore.create defaults fail closed & rejects non-bool values
    mem_store = ServerSessionStore()
    s_default = mem_store.create(
        subject="ta@test",
        display_name="TA",
        role_name="tenant_admin",
        permissions=frozenset({Permission.DASHBOARD_READ}),
        tenant_id=tid,
        tenant_ids=frozenset({tid}),
        company_id=1,
        allowed_company_ids=frozenset({1}),
        tryton_user_id=1,
    )
    assert s_default.mfa_required is True
    assert s_default.mfa_verified is False

    with pytest.raises(ValueError, match="strict booleans"):
        mem_store.create(
            subject="ta@test",
            display_name="TA",
            role_name="tenant_admin",
            permissions=frozenset(),
            tenant_id=tid,
            tenant_ids=frozenset({tid}),
            company_id=1,
            allowed_company_ids=frozenset({1}),
            tryton_user_id=1,
            mfa_required=False,
            mfa_verified="false",  # type: ignore[arg-type]
        )

    # 4. PostgresSessionStore.create defaults fail closed & get() fails closed on malformed rows
    class _FakeCursor:
        def __init__(self, rows: dict[str, dict]):
            self._rows = rows
            self._last: dict | None = None

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def execute(self, query: str, params=()):
            q = query.strip().lower()
            if q.startswith("insert into bff_session"):
                (
                    token_hash, subject, display_name, role_name,
                    permissions, platform_permissions, tenant_id, tenant_ids,
                    company_id, allowed_company_ids, tryton_user_id, csrf_token,
                    expires_at, revoked, mfa_required, mfa_verified,
                ) = params
                self._rows[token_hash] = {
                    "subject": subject,
                    "display_name": display_name,
                    "role_name": role_name,
                    "permissions": permissions,
                    "platform_permissions": platform_permissions,
                    "tenant_id": tenant_id,
                    "tenant_ids": tenant_ids,
                    "company_id": company_id,
                    "allowed_company_ids": allowed_company_ids,
                    "tryton_user_id": tryton_user_id,
                    "csrf_token": csrf_token,
                    "expires_at": expires_at,
                    "revoked": revoked,
                    "mfa_required": mfa_required,
                    "mfa_verified": mfa_verified,
                }
            elif q.startswith("select"):
                self._last = self._rows.get(params[0])

        def fetchone(self):
            return self._last

    class _FakeConn:
        def __init__(self, rows: dict[str, dict]):
            self._rows = rows

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def cursor(self):
            return _FakeCursor(self._rows)

        def commit(self):
            pass

    class _FakePool:
        def __init__(self):
            self.rows: dict[str, dict] = {}

        def connection(self):
            return _FakeConn(self.rows)

    pool = _FakePool()
    pg_store = PostgresSessionStore(pool=pool)

    # Omitted MFA fields -> persisted as (True, False) and restored identically
    pg_default = pg_store.create(
        subject="op@test",
        display_name="Op",
        role_name="platform_operator",
        permissions=frozenset({Permission.DASHBOARD_READ}),
        tenant_id=tid,
        tenant_ids=frozenset({tid}),
        company_id=1,
        allowed_company_ids=frozenset({1}),
        tryton_user_id=1,
    )
    assert pg_default.mfa_required is True
    assert pg_default.mfa_verified is False
    loaded = pg_store.get(pg_default.session_id)
    assert loaded is not None
    assert loaded.mfa_required is True
    assert loaded.mfa_verified is False

    # Explicitly verified privileged session round-trips accurately
    pg_verified = pg_store.create(
        subject="sa@test",
        display_name="SA",
        role_name="super_admin",
        permissions=frozenset({Permission.DASHBOARD_READ}),
        tenant_id=tid,
        tenant_ids=frozenset({tid}),
        company_id=1,
        allowed_company_ids=frozenset({1}),
        tryton_user_id=1,
        mfa_required=True,
        mfa_verified=True,
    )
    loaded_v = pg_store.get(pg_verified.session_id)
    assert loaded_v is not None
    assert loaded_v.mfa_required is True
    assert loaded_v.mfa_verified is True

    # Explicitly non-privileged session round-trips accurately
    pg_nonpriv = pg_store.create(
        subject="viewer@test",
        display_name="Viewer",
        role_name="read_only_viewer",
        permissions=frozenset({Permission.DASHBOARD_READ}),
        tenant_id=tid,
        tenant_ids=frozenset({tid}),
        company_id=1,
        allowed_company_ids=frozenset({1}),
        tryton_user_id=1,
        mfa_required=False,
        mfa_verified=True,
    )
    loaded_np = pg_store.get(pg_nonpriv.session_id)
    assert loaded_np is not None
    assert loaded_np.mfa_required is False
    assert loaded_np.mfa_verified is True

    # Corrupt DB row MFA flags -> get() returns None (fail-closed)
    token_hash = next(iter(pool.rows))
    for bad_req, bad_ver in ((None, True), (False, None), ("false", True), (0, 1)):
        pool.rows[token_hash]["mfa_required"] = bad_req
        pool.rows[token_hash]["mfa_verified"] = bad_ver
        assert pg_store.get(pg_default.session_id) is None


def test_encrypted_postgres_secret_store_encryption_rotation_and_failures() -> None:
    """Verify AES-256-GCM SecretStore encryption, key validation, rotation, and tamper rejection."""
    import base64
    import json
    from erasyntech_bff.encrypted_secret_store import EncryptedPostgresSecretStore
    from erasyntech_control.errors import SecretStoreError

    class _SecretCursor:
        def __init__(self, rows: dict[str, tuple[str, bytes, bytes]]):
            self._rows = rows
            self._last = None
            self.rowcount = 0

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def execute(self, query: str, params=()):
            q = query.strip().lower()
            if q.startswith("insert into encrypted_secret"):
                sid, kv, nonce, ct = params
                self._rows[sid] = (kv, nonce, ct)
                self.rowcount = 1
            elif q.startswith("select key_version"):
                self._last = self._rows.get(params[0])
            elif q.startswith("update encrypted_secret"):
                kv, nonce, ct, sid = params
                if sid in self._rows:
                    self._rows[sid] = (kv, nonce, ct)
                    self.rowcount = 1
                else:
                    self.rowcount = 0

        def fetchone(self):
            return self._last

    class _SecretConn:
        def __init__(self, rows: dict[str, tuple[str, bytes, bytes]]):
            self._rows = rows

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def cursor(self):
            return _SecretCursor(self._rows)

        def commit(self):
            pass

    class _SecretPool:
        def __init__(self):
            self.rows: dict[str, tuple[str, bytes, bytes]] = {}

        def connection(self):
            return _SecretConn(self.rows)

    key_v1 = base64.b64encode(b"\x11" * 32).decode("ascii")
    key_v2 = base64.b64encode(b"\x22" * 32).decode("ascii")
    pool = _SecretPool()

    # Missing, invalid base64, and wrong-length keys fail closed
    with pytest.raises(SecretStoreError, match="ERASYNTECH_MFA_MASTER_KEY is required"):
        EncryptedPostgresSecretStore.from_env(pool=pool, environ={})
    with pytest.raises(SecretStoreError, match="valid Base64"):
        EncryptedPostgresSecretStore.from_env(
            pool=pool, environ={"ERASYNTECH_MFA_MASTER_KEY": "not!valid!b64"}
        )
    with pytest.raises(SecretStoreError, match="exactly 32 bytes"):
        EncryptedPostgresSecretStore.from_env(
            pool=pool,
            environ={"ERASYNTECH_MFA_MASTER_KEY": base64.b64encode(b"short").decode("ascii")},
        )

    # Encrypt and decrypt with v1
    store_v1 = EncryptedPostgresSecretStore.from_env(
        pool=pool,
        environ={"ERASYNTECH_MFA_MASTER_KEY": key_v1, "ERASYNTECH_MFA_KEY_VERSION": "v1"},
    )
    ref = store_v1.create("JBSWY3DPEHPK3PXP")
    assert ref.startswith("pgenc://")
    assert store_v1.retrieve(ref) == "JBSWY3DPEHPK3PXP"

    # Invalid reference scheme rejected
    with pytest.raises(SecretStoreError, match="pgenc://"):
        store_v1.retrieve("file://legacy-secret")

    # Key rotation: v2 decrypts v1 secrets via ERASYNTECH_MFA_PREVIOUS_KEYS_JSON and rotates to v2
    store_v2 = EncryptedPostgresSecretStore.from_env(
        pool=pool,
        environ={
            "ERASYNTECH_MFA_MASTER_KEY": key_v2,
            "ERASYNTECH_MFA_KEY_VERSION": "v2",
            "ERASYNTECH_MFA_PREVIOUS_KEYS_JSON": json.dumps({"v1": key_v1}),
        },
    )
    assert store_v2.retrieve(ref) == "JBSWY3DPEHPK3PXP"
    store_v2.rotate(ref, "NEWSECRETBASE32AA")
    sid = ref[len("pgenc://"):]
    assert pool.rows[sid][0] == "v2"
    assert store_v2.retrieve(ref) == "NEWSECRETBASE32AA"

    # Missing key version fails closed
    store_v2_only = EncryptedPostgresSecretStore.from_env(
        pool=pool,
        environ={"ERASYNTECH_MFA_MASTER_KEY": key_v1, "ERASYNTECH_MFA_KEY_VERSION": "v1"},
    )
    with pytest.raises(SecretStoreError, match="unavailable for decryption"):
        store_v2_only.retrieve(ref)

    # Tampered ciphertext fails AES-GCM authentication
    kv, nonce, ct = pool.rows[sid]
    pool.rows[sid] = (kv, nonce, ct[:-1] + bytes([ct[-1] ^ 0xFF]))
    with pytest.raises(SecretStoreError, match="authentication or decryption failed"):
        store_v2.retrieve(ref)


def test_encrypted_secret_store_self_test_success_and_no_db_access() -> None:
    import base64
    import secrets
    from erasyntech_bff.encrypted_secret_store import EncryptedPostgresSecretStore

    class _NoTouchPool:
        def connection(self):
            raise AssertionError("self_test() must never touch PostgreSQL")

    key_b64 = base64.b64encode(secrets.token_bytes(32)).decode("ascii")
    store = EncryptedPostgresSecretStore.from_env(
        pool=_NoTouchPool(),
        environ={"ERASYNTECH_MFA_MASTER_KEY": key_b64, "ERASYNTECH_MFA_KEY_VERSION": "v1"},
    )
    assert store.self_test() is None


def test_encrypted_secret_store_self_test_failure_sanitized(monkeypatch) -> None:
    import base64
    import secrets
    from erasyntech_control.errors import SecretStoreError
    from erasyntech_bff.encrypted_secret_store import EncryptedPostgresSecretStore

    key_b64 = base64.b64encode(secrets.token_bytes(32)).decode("ascii")
    store = EncryptedPostgresSecretStore.from_env(
        pool=object(),
        environ={"ERASYNTECH_MFA_MASTER_KEY": key_b64, "ERASYNTECH_MFA_KEY_VERSION": "v1"},
    )

    def _bad_decrypt(secret_id, key_version, nonce, ciphertext):
        raise RuntimeError("sensitive-internal-detail")

    monkeypatch.setattr(store, "_decrypt", _bad_decrypt)
    with pytest.raises(SecretStoreError, match="MFA master key crypto self-test failed") as exc:
        store.self_test()
    assert exc.value.__cause__ is None
    assert "sensitive-internal-detail" not in str(exc.value)

