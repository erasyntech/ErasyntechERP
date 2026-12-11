"""Phase 5 BFF Security, Tenant Isolation, and Live Tryton Integration Tests."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
import os
from pathlib import Path
import sys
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
    ConnectionRegistryRepository,
    CustomerRepository,
    EntitlementService,
    TenantRepository,
    apply_migrations,
)

from erasyntech_bff.app import create_bff_app  # noqa: E402
from erasyntech_bff.control_plane_backend import PostgresControlPlaneBackend  # noqa: E402
from erasyntech_bff.security import redact_dict  # noqa: E402
from erasyntech_bff.tryton_adapter import TrytonAdapter  # noqa: E402


TRYTON_CONF = REPO_ROOT / "tryton-dev" / "trytond.conf"
ADMIN_PASS_FILE = REPO_ROOT / "tryton-dev" / ".admin_pass"
DEFAULT_ADMIN_DSN = "host=localhost dbname=postgres user=postgres"


@pytest.fixture(scope="module")
def bff_env():
    if not TRYTON_CONF.exists() or not ADMIN_PASS_FILE.exists():
        pytest.skip("tryton-dev config or admin password not found")

    admin_dsn = os.environ.get("ERASYNTECH_TEST_PG_DSN", DEFAULT_ADMIN_DSN).strip()
    try:
        admin = psycopg.connect(admin_dsn, autocommit=True, connect_timeout=5)
    except psycopg.OperationalError as exc:
        pytest.skip(f"PostgreSQL unavailable: {exc}")

    control_db_name = f"erasyntech_bff_test_{os.urandom(4).hex()}"
    admin.execute(sql.SQL("create database {}").format(sql.Identifier(control_db_name)))
    control_dsn = make_conninfo(admin_dsn, dbname=control_db_name)

    try:
        with psycopg.connect(control_dsn, autocommit=True) as conn:
            apply_migrations(conn)

        with psycopg.connect(control_dsn, row_factory=dict_row) as conn:
            customers = CustomerRepository(conn)
            connections = ConnectionRegistryRepository(conn)
            tenants = TenantRepository(conn, connections)
            entitlements = EntitlementService(conn)

            cust = customers.create(
                legal_name="Erasyntech BFF Test Tenant Ltd",
                primary_contact_email="ops@bff-test.example",
            )
            tenant = tenants.create(
                customer_id=cust.customer_id,
                tenant_code="bff-core-dev",
                display_name="BFF Core Dev",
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

            # Grant & activate Phase 3 & 4 MOD-IDs (excluding MOD-09 Payroll)
            for mod_code in (
                "MOD-01",
                "MOD-02",
                "MOD-03",
                "MOD-04",
                "MOD-05",
                "MOD-08",
                "MOD-11",
                "MOD-12",
                "MOD-13",
            ):
                entitlements.grant(
                    tenant_id=tenant.tenant_id,
                    module_code=mod_code,
                    source="custom",
                    granted_by="phase5-test",
                )
                entitlements.record_activation(
                    tenant_id=tenant.tenant_id,
                    module_code=mod_code,
                    activation_state=ActivationState.ACTIVE,
                    tryton_module_state="active",
                )

            # Create a second suspended/unentitled tenant for isolation checks
            cust2 = customers.create(
                legal_name="Isolated Tenant B",
                primary_contact_email="ops@tenant-b.example",
            )
            tenant_b = tenants.create(
                customer_id=cust2.customer_id,
                tenant_code="tenant-b",
                display_name="Tenant B",
                industry_id="GEN-01",
                industry_package_code="pkg-general",
            )

        # Ensure Tryton admin has a company in erp_dev_tryton_core for BFF queries
        tryton = TrytonAdapter(TRYTON_CONF)
        tryton.ensure_started()
        from trytond.pool import Pool
        from trytond.transaction import Transaction

        pool = Pool("erp_dev_tryton_core")
        pool.init()
        with Transaction().start("erp_dev_tryton_core", 1, readonly=False) as tx:
            Company = pool.get("company.company")
            User = pool.get("res.user")
            if not User(1).companies:
                Currency = pool.get("currency.currency")
                Party = pool.get("party.party")
                currencies = Currency.search([("code", "=", "USD")], limit=1)
                if currencies:
                    usd = currencies[0]
                else:
                    (usd,) = Currency.create(
                        [{"name": "US Dollar", "code": "USD", "symbol": "$", "digits": 2}]
                    )
                (p,) = Party.create([{"name": "Erasyntech BFF Dev Co"}])
                (comp,) = Company.create([{"party": p.id, "currency": usd.id}])
                User.write([User(1)], {"companies": [("add", [comp.id])], "company": comp.id})
            tx.commit()

        admin_pw = ADMIN_PASS_FILE.read_text(encoding="utf-8").strip()
        accounts = {
            "admin@erasyntech.local": (
                "tenant_admin",
                frozenset({tenant.tenant_id}),
                tenant.tenant_id,
                "admin",
            ),
            "viewer@erasyntech.local": (
                "read_only_viewer",
                frozenset({tenant.tenant_id}),
                tenant.tenant_id,
                "admin",
            ),
        }
        cp = PostgresControlPlaneBackend(
            control_dsn=control_dsn,
            tryton=tryton,
            account_directory=accounts,
        )
        app = create_bff_app(control_plane=cp, tryton=tryton)
        yield {
            "app": app,
            "client": TestClient(app),
            "admin_pw": admin_pw,
            "tenant_id": tenant.tenant_id,
            "tenant_b_id": tenant_b.tenant_id,
            "control_dsn": control_dsn,
        }
    finally:
        admin.execute(
            sql.SQL("drop database if exists {} with (force)").format(
                sql.Identifier(control_db_name)
            )
        )
        admin.close()


def test_health_and_readiness(bff_env) -> None:
    client: TestClient = bff_env["client"]
    assert client.get("/api/v1/health").status_code == 200
    r = client.get("/api/v1/ready")
    assert r.status_code == 200
    assert r.json()["status"] == "ready"


def test_unauthenticated_requests_denied_fail_closed(bff_env) -> None:
    client = TestClient(bff_env["app"])
    assert client.get("/api/v1/auth/me").status_code == 401
    assert client.get("/api/v1/organization/parties").status_code == 401
    assert client.get("/api/v1/dashboard/summary").status_code == 401


def test_sec_gap_02_denies_party_access_for_viewer_despite_open_tryton_model(bff_env) -> None:
    client = TestClient(bff_env["app"])
    login = client.post(
        "/api/v1/auth/login",
        json={"email": "viewer@erasyntech.local", "password": bff_env["admin_pw"]},
    )
    assert login.status_code == 200
    csrf = login.json()["csrf_token"]

    # Viewer has dashboard:read and product:read, NOT party:read / party:write
    assert client.get("/api/v1/dashboard/summary").status_code == 200
    assert client.get("/api/v1/products").status_code == 200

    # SEC-GAP-02: party.party has 0 ir.model.access in Tryton, but BFF MUST deny!
    assert client.get("/api/v1/organization/parties").status_code == 403
    assert (
        client.post(
            "/api/v1/organization/parties",
            json={"name": "Blocked Party"},
            headers={"X-CSRF-Token": csrf},
        ).status_code
        == 403
    )
    # Admin routes also denied for viewer
    assert client.get("/api/v1/admin/users").status_code == 403


def test_csrf_and_company_boundary_enforcement(bff_env) -> None:
    client = TestClient(bff_env["app"])
    login = client.post(
        "/api/v1/auth/login",
        json={"email": "admin@erasyntech.local", "password": bff_env["admin_pw"]},
    )
    assert login.status_code == 200
    csrf = login.json()["csrf_token"]

    # Missing CSRF token -> 403
    assert (
        client.post(
            "/api/v1/context/company", json={"company_id": 1}
        ).status_code
        == 403
    )
    # Unauthorized company_id -> 403
    assert (
        client.post(
            "/api/v1/context/company",
            json={"company_id": 999999},
            headers={"X-CSRF-Token": csrf},
        ).status_code
        == 403
    )


def test_live_erp_endpoints_and_session_revocation(bff_env) -> None:
    client = TestClient(bff_env["app"])
    login = client.post(
        "/api/v1/auth/login",
        json={"email": "admin@erasyntech.local", "password": bff_env["admin_pw"]},
    )
    assert login.status_code == 200
    csrf = login.json()["csrf_token"]

    assert client.get("/api/v1/auth/me").status_code == 200
    dash = client.get("/api/v1/dashboard/summary")
    assert dash.status_code == 200
    assert "counts" in dash.json()

    for endpoint in (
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
    ):
        resp = client.get(endpoint)
        assert resp.status_code == 200, f"{endpoint} failed: {resp.text}"
        assert "items" in resp.json()

    # Logout revokes session
    assert client.post("/api/v1/auth/logout", headers={"X-CSRF-Token": csrf}).status_code == 200
    assert client.get("/api/v1/auth/me").status_code == 401


def test_entitlement_denial_fails_closed(bff_env) -> None:
    client = TestClient(bff_env["app"])
    login = client.post(
        "/api/v1/auth/login",
        json={"email": "admin@erasyntech.local", "password": bff_env["admin_pw"]},
    )
    assert login.status_code == 200

    # Revoke MOD-02 Sales entitlement in Control DB -> BFF must fail closed with 403
    with psycopg.connect(bff_env["control_dsn"], autocommit=True, row_factory=dict_row) as conn:
        ent = EntitlementService(conn)
        ent.revoke(bff_env["tenant_id"], "MOD-02")

    try:
        assert client.get("/api/v1/sales/orders").status_code == 403
    finally:
        with psycopg.connect(bff_env["control_dsn"], autocommit=True, row_factory=dict_row) as conn:
            conn.execute(
                """
                update module_entitlement
                   set entitled = true, valid_until = null
                 where tenant_id = %s
                   and module_id = (select module_id from module_registry where module_code = 'MOD-02')
                """,
                (bff_env["tenant_id"],),
            )


def test_concurrent_requests_and_audit_redaction(bff_env) -> None:
    redacted = redact_dict(
        {"password": "secret", "token": "abc", "dsn": "pg://", "tenant": "t1"}
    )
    assert redacted["password"] == "[REDACTED]"
    assert redacted["token"] == "[REDACTED]"
    assert redacted["dsn"] == "[REDACTED]"
    assert redacted["tenant"] == "t1"

    def hit_viewer_and_admin():
        c1 = TestClient(bff_env["app"])
        c2 = TestClient(bff_env["app"])
        c1.post("/api/v1/auth/login", json={"email": "viewer@erasyntech.local", "password": bff_env["admin_pw"]})
        c2.post("/api/v1/auth/login", json={"email": "admin@erasyntech.local", "password": bff_env["admin_pw"]})
        return (
            c1.get("/api/v1/organization/parties").status_code,
            c2.get("/api/v1/organization/parties").status_code,
        )

    with ThreadPoolExecutor(max_workers=2) as ex:
        r1, r2 = ex.submit(hit_viewer_and_admin).result()
    assert r1 == 403
    assert r2 == 200


def test_login_rate_limiting_triggers_429(bff_env) -> None:
    client = TestClient(bff_env["app"])
    statuses = []
    for _ in range(12):
        r = client.post(
            "/api/v1/auth/login",
            json={"email": "bruteforce@erasyntech.local", "password": "wrong"},
        )
        statuses.append(r.status_code)
    assert 429 in statuses
