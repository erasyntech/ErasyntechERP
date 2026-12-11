"""Phase 7 OWASP API Security, Secret Handling, and Failure Recovery Tests."""

from __future__ import annotations

import os
from pathlib import Path
import sys
import tempfile
from uuid import UUID, uuid4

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
    ConnectionRegistryRepository,
    CustomerRepository,
    EntitlementService,
    FileSecretStore,
    SecretStoreError,
    TenantRepository,
    ValidationError,
    apply_migrations,
)

from erasyntech_bff.app import (  # noqa: E402
    CSRF_COOKIE_NAME,
    SESSION_COOKIE_NAME,
    create_bff_app,
)
from erasyntech_bff.control_plane_backend import PostgresControlPlaneBackend  # noqa: E402
from erasyntech_bff.tryton_adapter import TrytonAdapter  # noqa: E402


TRYTON_CONF = REPO_ROOT / "tryton-dev" / "trytond.conf"
ADMIN_PASS_FILE = REPO_ROOT / "tryton-dev" / ".admin_pass"
DEFAULT_ADMIN_DSN = "host=localhost dbname=postgres user=postgres"

os.environ.setdefault("TZ", "UTC")


@pytest.fixture(scope="module")
def p7_sec_env():
    if not TRYTON_CONF.exists() or not ADMIN_PASS_FILE.exists():
        pytest.skip("tryton-dev config or admin password not found")

    admin_dsn = os.environ.get("ERASYNTECH_TEST_PG_DSN", DEFAULT_ADMIN_DSN).strip()
    try:
        admin = psycopg.connect(admin_dsn, autocommit=True, connect_timeout=5)
    except psycopg.OperationalError as exc:
        pytest.skip(f"PostgreSQL unavailable: {exc}")

    control_db = f"erasyntech_p7_sec_{os.urandom(4).hex()}"
    admin.execute(sql.SQL("create database {}").format(sql.Identifier(control_db)))
    control_dsn = make_conninfo(admin_dsn, dbname=control_db)

    try:
        with psycopg.connect(control_dsn, autocommit=True) as conn:
            apply_migrations(conn)

        with psycopg.connect(control_dsn, row_factory=dict_row) as conn:
            customers = CustomerRepository(conn)
            connections = ConnectionRegistryRepository(conn)
            tenants = TenantRepository(conn, connections)
            entitlements = EntitlementService(conn)

            cust = customers.create(
                legal_name="Phase7 Security Tenant Ltd",
                primary_contact_email="sec@p7.example",
            )
            tenant = tenants.create(
                customer_id=cust.customer_id,
                tenant_code="p7-sec-core",
                display_name="Phase 7 Security Core",
                industry_id="GEN-01",
                industry_package_code="pkg-general",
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
            for mod_id in ("MOD-01", "MOD-02", "MOD-03", "MOD-04", "MOD-05", "MOD-11", "MOD-13"):
                entitlements.grant(
                    tenant_id=tenant.tenant_id,
                    module_code=mod_id,
                    source="plan_base",
                    granted_by="phase7-sec",
                )
                entitlements.record_activation(
                    tenant_id=tenant.tenant_id,
                    module_code=mod_id,
                    activation_state=ActivationState.ACTIVE,
                )

        tryton = TrytonAdapter(TRYTON_CONF)
        cp = PostgresControlPlaneBackend(
            control_dsn=control_dsn,
            tryton=tryton,
            account_directory={
                "admin@p7.local": (
                    "tenant_admin",
                    frozenset({tenant.tenant_id}),
                    tenant.tenant_id,
                    "admin",
                ),
            },
        )
        app = create_bff_app(control_plane=cp, tryton=tryton)
        yield {
            "app": app,
            "cp": cp,
            "tryton": tryton,
            "tenant_id": tenant.tenant_id,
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


def test_security_headers_and_cookie_flags(p7_sec_env) -> None:
    client = TestClient(p7_sec_env["app"])
    r_health = client.get("/api/v1/health")
    assert r_health.status_code == 200
    assert r_health.headers["X-Content-Type-Options"] == "nosniff"
    assert r_health.headers["X-Frame-Options"] == "DENY"
    assert r_health.headers["Referrer-Policy"] == "strict-origin-when-cross-origin"
    assert r_health.headers["Cache-Control"] == "no-store"
    assert r_health.headers.get("X-Request-Id")

    r_login = client.post(
        "/api/v1/auth/login",
        json={"email": "admin@p7.local", "password": p7_sec_env["admin_pw"]},
    )
    assert r_login.status_code == 200
    set_cookies = r_login.headers.get_list("set-cookie")
    session_cookie = [c for c in set_cookies if c.startswith(f"{SESSION_COOKIE_NAME}=")][0]
    csrf_cookie = [c for c in set_cookies if c.startswith(f"{CSRF_COOKIE_NAME}=")][0]
    assert "HttpOnly" in session_cookie
    assert "SameSite=lax" in session_cookie or "samesite=lax" in session_cookie.lower()
    assert "HttpOnly" not in csrf_cookie


def test_owasp_all_protected_routes_deny_unauthenticated_and_bad_methods(p7_sec_env) -> None:
    client = TestClient(p7_sec_env["app"])
    protected_gets = [
        "/api/v1/auth/me",
        "/api/v1/dashboard/summary",
        "/api/v1/organization/companies",
        "/api/v1/organization/parties",
        "/api/v1/products",
        "/api/v1/uoms",
        "/api/v1/accounting/accounts",
        "/api/v1/accounting/invoices",
        "/api/v1/inventory/locations",
        "/api/v1/inventory/moves",
        "/api/v1/sales/orders",
        "/api/v1/purchases/orders",
        "/api/v1/manufacturing/orders",
        "/api/v1/projects",
        "/api/v1/timesheets",
        "/api/v1/attendance",
        "/api/v1/admin/users",
    ]
    for path in protected_gets:
        assert client.get(path).status_code == 401, f"{path} did not return 401"

    assert client.delete("/api/v1/organization/parties").status_code == 405
    assert client.put("/api/v1/auth/login", json={}).status_code == 405


def test_client_header_query_spoofing_and_input_validation(p7_sec_env) -> None:
    client = TestClient(p7_sec_env["app"])
    r_login = client.post(
        "/api/v1/auth/login",
        json={"email": "admin@p7.local", "password": p7_sec_env["admin_pw"]},
    )
    assert r_login.status_code == 200
    csrf = r_login.json()["csrf_token"]

    # Client-supplied tenant/DB/DSN headers & query params cannot hijack context
    spoof_tid = str(uuid4())
    r_me = client.get(
        f"/api/v1/auth/me?tenant_id={spoof_tid}&db_name=postgres&dsn=postgresql://evil",
        headers={"X-Tenant-Id": spoof_tid, "X-DB-Name": "postgres"},
    )
    assert r_me.status_code == 200
    assert r_me.json()["context"]["tenant_id"] == str(p7_sec_env["tenant_id"])

    # Invalid inputs rejected with 422
    assert (
        client.post(
            "/api/v1/context/tenant",
            json={"tenant_id": "not-a-uuid"},
            headers={"X-CSRF-Token": csrf},
        ).status_code
        == 422
    )
    assert (
        client.post(
            "/api/v1/context/company",
            json={"company_id": -1},
            headers={"X-CSRF-Token": csrf},
        ).status_code
        == 422
    )
    assert (
        client.post(
            "/api/v1/organization/parties",
            json={"name": ""},
            headers={"X-CSRF-Token": csrf},
        ).status_code
        == 422
    )


def test_secret_store_traversal_and_missing_reference_fail_closed() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        store = FileSecretStore(Path(tmp))
        ref = store.create("super-secret-value-123")
        assert store.retrieve(ref) == "super-secret-value-123"

        with pytest.raises((SecretStoreError, ValidationError)):
            store.retrieve("file:///../../etc/passwd")

        with pytest.raises(SecretStoreError):
            store.retrieve(f"file://{(Path(tmp) / 'does_not_exist.secret').as_posix()}")


def test_failure_recovery_control_plane_outage_fails_closed(p7_sec_env) -> None:
    tryton = p7_sec_env["tryton"]
    tid = p7_sec_env["tenant_id"]

    class _DegradedControlPlane:
        def __init__(self) -> None:
            self.healthy = False

        def authenticate_account(self, email: str, password: str):
            raise RuntimeError("control plane unavailable")

        def resolve_tenant_db(self, principal, tenant_id: UUID) -> str:
            raise RuntimeError("control plane unavailable")

        def check_entitlement(self, tenant_id: UUID, module_code: str) -> bool:
            return False

        def is_healthy(self) -> bool:
            return self.healthy

    degraded_cp = _DegradedControlPlane()
    app = create_bff_app(control_plane=degraded_cp, tryton=tryton)
    client = TestClient(app)

    # Fails closed with 503 when control plane is down; never leaks internals
    r_down = client.get("/api/v1/ready")
    assert r_down.status_code == 503
    assert "password" not in r_down.text.lower()

    # Recovers cleanly once control plane returns
    degraded_cp.healthy = True
    r_up = client.get("/api/v1/ready")
    assert r_up.status_code == 200
    assert r_up.json()["status"] == "ready"
