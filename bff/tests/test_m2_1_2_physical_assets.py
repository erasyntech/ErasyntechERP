"""M2-1.2 Physical Fixed Asset Register Tests (Tryton 8.0.15 + BFF)."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
import logging
import os
from pathlib import Path
import sqlite3
from uuid import UUID, uuid4

from fastapi.testclient import TestClient
import pytest

os.environ.setdefault("TZ", "UTC")

from erasyntech_bff.app import create_bff_app  # noqa: E402
from erasyntech_bff.tryton_adapter import BffAuthError, BffValidationError, TrytonAdapter  # noqa: E402
from erasyntech_control.errors import TenantAccessDenied  # noqa: E402
from erasyntech_control.resolution import AuthenticatedPrincipal  # noqa: E402


class _StubControlPlane:
    """Multi-tenant & multi-company ControlPlaneBackend stub for M2-1.2 tests."""

    def __init__(self, *, tryton: TrytonAdapter, db_name: str, company_a_id: int, company_b_id: int, manager_user_id: int) -> None:
        self.tryton = tryton
        self.db_name = db_name
        self.company_a_id = company_a_id
        self.company_b_id = company_b_id
        self.tenant_inqilab = UUID("11111111-1111-1111-1111-111111111111")
        self.tenant_other = UUID("22222222-2222-2222-2222-222222222222")
        self.entitled: dict[UUID, set[str]] = {
            self.tenant_inqilab: {"MOD-04", "MOD-21"},
            self.tenant_other: set(),
        }
        self.users = {
            "asset_manager@inqilab.test": (
                "asset_manager@inqilab.test",
                "Inqilab Asset Manager",
                "inqilab_manager",
                frozenset({self.tenant_inqilab}),
                self.tenant_inqilab,
                manager_user_id,
                frozenset({company_a_id, company_b_id}),
            ),
            "platform@erasyntech.test": (
                "platform@erasyntech.test",
                "Platform Operator",
                "platform_operator",
                frozenset({self.tenant_inqilab}),
                self.tenant_inqilab,
                1,
                frozenset({company_a_id}),
            ),
            "operator@inqilab.test": (
                "operator@inqilab.test",
                "ERP Operator",
                "erp_operator",
                frozenset({self.tenant_inqilab}),
                self.tenant_inqilab,
                1,
                frozenset({company_a_id}),
            ),
            "viewer@inqilab.test": (
                "viewer@inqilab.test",
                "Read Only Viewer",
                "inqilab_read_only",
                frozenset({self.tenant_inqilab}),
                self.tenant_inqilab,
                1,
                frozenset({company_a_id}),
            ),
            "other@other.test": (
                "other@other.test",
                "Other Tenant",
                "tenant_admin",
                frozenset({self.tenant_other}),
                self.tenant_other,
                1,
                frozenset({company_a_id}),
            ),
        }

    def authenticate_account(self, email: str, password: str):
        if password != "TestPass!123" or email not in self.users:
            raise BffAuthError("Invalid credentials")
        return self.users[email]

    def resolve_tenant_db(self, principal: AuthenticatedPrincipal, tenant_id: UUID) -> str:
        if tenant_id not in principal.tenant_ids:
            raise TenantAccessDenied("Tenant not authorized for principal")
        return self.db_name

    def check_entitlement(self, tenant_id: UUID, module_code: str) -> bool:
        return module_code in self.entitled.get(tenant_id, set())

    def is_healthy(self) -> bool:
        return True


def _init_sqlite_tryton(tmp_path: Path):
    import uuid
    unique_id = uuid.uuid4().hex[:8]
    db_name = f"m2_1_2_test_{unique_id}"
    os.environ["TZ"] = "UTC"
    os.environ["DB_NAME"] = db_name
    sqlite3.connect(tmp_path / f"{db_name}.sqlite").close()

    conf_path = tmp_path / "trytond.conf"
    conf_path.write_text(f"[database]\nuri = sqlite:///\npath = {tmp_path}\n", encoding="utf-8")

    from trytond import config

    config.update_etc(str(conf_path))
    from trytond.tests.test_tryton import activate_module

    activate_module(["inqilab_asset"])

    adapter = TrytonAdapter(conf_path)
    adapter._initialized = True
    from trytond.pool import Pool

    adapter._pools[db_name] = Pool(db_name)

    with adapter._tx(db_name, 1, readonly=False, check_access=False) as (_, pool):
        Currency = pool.get("currency.currency")
        Party = pool.get("party.party")
        Company = pool.get("company.company")
        User = pool.get("res.user")
        Location = pool.get("stock.location")
        Uom = pool.get("product.uom")
        Template = pool.get("product.template")
        Group = pool.get("res.group")

        (bdt,) = Currency.create([{"name": "Bangladeshi Taka", "code": "BDT", "symbol": "BDT"}])
        (p_a,) = Party.create([{"name": "Inqilab Cultural Centre"}])
        (p_b,) = Party.create([{"name": "Second Test Company"}])
        (comp_a,) = Company.create([{"party": p_a.id, "currency": bdt.id}])
        (comp_b,) = Company.create([{"party": p_b.id, "currency": bdt.id}])

        admin = User(1)
        admin.companies = [comp_a, comp_b]
        admin.company = comp_a
        admin.save()

        # Create a test user with Inqilab Asset Manager group
        (manager_group,) = Group.search([("name", "=", "Inqilab Asset Manager")], limit=1)
        (manager_user,) = User.create([{
            "name": "Test Asset Manager",
            "login": "asset_manager",
            "password": "TestPass!123",
            "company": comp_a.id,
            "companies": [("add", [comp_a.id, comp_b.id])],
            "groups": [("add", [manager_group.id])],
        }])

        (uom,) = Uom.search([], limit=1)
        (wh,) = Location.search([("type", "=", "warehouse")], limit=1)
        (storage,) = Location.search([("type", "=", "storage")], limit=1)
        (view_loc,) = Location.create([{"name": "Test View Location", "type": "view"}])
        (supp_loc,) = Location.search([("type", "=", "supplier")], limit=1)

        (t_asset,) = Template.create(
            [{"name": "Grand Piano", "type": "assets", "default_uom": uom.id, "products": [("create", [{}])]}]
        )
        (t_goods,) = Template.create(
            [{"name": "Printer Ink", "type": "goods", "default_uom": uom.id, "products": [("create", [{}])]}]
        )
        (t_service,) = Template.create(
            [{"name": "Tuning Service", "type": "service", "default_uom": uom.id, "products": [("create", [{}])]}]
        )

        ids = {
            "company_a_id": comp_a.id,
            "company_b_id": comp_b.id,
            "warehouse_id": wh.id,
            "storage_id": storage.id,
            "view_loc_id": view_loc.id,
            "supplier_loc_id": supp_loc.id,
            "asset_product_id": t_asset.products[0].id,
            "goods_product_id": t_goods.products[0].id,
            "service_product_id": t_service.products[0].id,
            "manager_user_id": manager_user.id,
        }
    return conf_path, db_name, ids, adapter


@pytest.fixture(scope="module")
def env_ctx(tmp_path_factory):
    tmp_path = tmp_path_factory.mktemp("m2_1_2")
    conf_path, db_name, ids, tryton = _init_sqlite_tryton(tmp_path)
    cp = _StubControlPlane(
        tryton=tryton,
        db_name=db_name,
        company_a_id=ids["company_a_id"],
        company_b_id=ids["company_b_id"],
        manager_user_id=ids["manager_user_id"],
    )
    app = create_bff_app(control_plane=cp, tryton=tryton)
    return {"app": app, "cp": cp, "tryton": tryton, "db_name": db_name, "ids": ids}


def _login(client: TestClient, email: str) -> str:
    r = client.post("/api/v1/auth/login", json={"email": email, "password": "TestPass!123"})
    assert r.status_code == 200, r.text
    return client.cookies.get("erasyntech_csrf") or ""


def test_packaging_and_module_discovery():
    from trytond.modules import get_modules

    assert "inqilab_asset" in get_modules()


def test_data_integrity_uniqueness_product_and_location(env_ctx, caplog):
    caplog.set_level(logging.INFO, logger="erasyntech.bff.audit")
    client = TestClient(env_ctx["app"])
    csrf = _login(client, "asset_manager@inqilab.test")
    ids = env_ctx["ids"]

    # Create category (normalized code) & verify duplicate code rejected
    r_cat = client.post(
        "/api/v1/assets/categories",
        headers={"X-CSRF-Token": csrf},
        json={"name": "Musical Instruments", "code": "  mus-01 "},
    )
    assert r_cat.status_code == 201, r_cat.text
    cat_id = r_cat.json()["id"]
    assert r_cat.json()["code"] == "MUS-01"
    ids["cat_a_id"] = cat_id

    r_cat_dup = client.post(
        "/api/v1/assets/categories",
        headers={"X-CSRF-Token": csrf},
        json={"name": "Duplicate", "code": "MUS-01"},
    )
    assert r_cat_dup.status_code == 422

    # Multiple NULL serial numbers allowed
    for idx in (1, 2):
        r_null = client.post(
            "/api/v1/assets",
            headers={"X-CSRF-Token": csrf},
            json={
                "name": f"Music Stand {idx}",
                "category_id": cat_id,
                "location_id": ids["storage_id"],
                "serial_number": "   " if idx == 2 else None,
            },
        )
        assert r_null.status_code == 201, r_null.text
        assert r_null.json()["serial_number"] is None
        assert r_null.json()["asset_code"].startswith("AST-")
        assert r_null.json()["status"] == "registered"

    # Non-NULL serial number normalized & duplicate rejected
    r_sn1 = client.post(
        "/api/v1/assets",
        headers={"X-CSRF-Token": csrf},
        json={
            "name": "Yamaha Grand Piano",
            "category_id": cat_id,
            "location_id": ids["warehouse_id"],
            "product_id": ids["asset_product_id"],
            "serial_number": " sn-piano-001 ",
            "brand": "Yamaha",
            "model_name": "C3X",
            "purchase_reference": "PO-2026-01",
            "purchase_date": "2026-12-01",
        },
    )
    assert r_sn1.status_code == 201, r_sn1.text
    assert r_sn1.json()["serial_number"] == "SN-PIANO-001"
    ids["asset_id"] = r_sn1.json()["id"]

    r_sn_dup = client.post(
        "/api/v1/assets",
        headers={"X-CSRF-Token": csrf},
        json={
            "name": "Duplicate SN",
            "category_id": cat_id,
            "location_id": ids["storage_id"],
            "serial_number": "SN-PIANO-001",
        },
    )
    assert r_sn_dup.status_code == 422

    # Reject goods & service products
    for bad_prod in (ids["goods_product_id"], ids["service_product_id"]):
        r_bad_p = client.post(
            "/api/v1/assets",
            headers={"X-CSRF-Token": csrf},
            json={"name": "Bad Prod", "category_id": cat_id, "location_id": ids["storage_id"], "product_id": bad_prod},
        )
        assert r_bad_p.status_code == 422

    # Reject view and supplier locations
    for bad_loc in (ids["view_loc_id"], ids["supplier_loc_id"]):
        r_bad_l = client.post(
            "/api/v1/assets",
            headers={"X-CSRF-Token": csrf},
            json={"name": "Bad Loc", "category_id": cat_id, "location_id": bad_loc},
        )
        assert r_bad_l.status_code == 422

    audit_text = " ".join(rec.message for rec in caplog.records)
    assert "asset_category_create" in audit_text
    assert "asset_create" in audit_text


def test_workflow_transitions_and_disposed_immutability(env_ctx, caplog):
    caplog.set_level(logging.INFO, logger="erasyntech.bff.audit")
    client = TestClient(env_ctx["app"])
    csrf = _login(client, "asset_manager@inqilab.test")
    ids = env_ctx["ids"]
    tryton: TrytonAdapter = env_ctx["tryton"]
    db_name = env_ctx["db_name"]

    # Create asset -> registered -> active -> retired -> disposed
    r_a = client.post(
        "/api/v1/assets",
        headers={"X-CSRF-Token": csrf},
        json={"name": "Stage Mic", "category_id": ids["cat_a_id"], "location_id": ids["storage_id"]},
    )
    assert r_a.status_code == 201
    aid = r_a.json()["id"]

    for action, exp in [("activate", "active"), ("retire", "retired"), ("dispose", "disposed")]:
        r_t = client.post(f"/api/v1/assets/{aid}/transitions/{action}", headers={"X-CSRF-Token": csrf})
        assert r_t.status_code == 200, r_t.text
        assert r_t.json()["status"] == exp

    # Further transitions on disposed -> 422 (never silent 200)
    assert client.post(f"/api/v1/assets/{aid}/transitions/activate", headers={"X-CSRF-Token": csrf}).status_code == 422

    # Direct write, delete, copy on disposed asset -> UserError (422)
    with pytest.raises(Exception, match="immutable"):
        with tryton._tx(db_name, 1, company_id=ids["company_a_id"], readonly=False, check_access=False) as (_, pool):
            Asset = pool.get("inqilab.asset")
            Asset.write([Asset(aid)], {"name": "Tampered"})

    with pytest.raises(Exception, match="immutable"):
        with tryton._tx(db_name, 1, company_id=ids["company_a_id"], readonly=False, check_access=False) as (_, pool):
            Asset = pool.get("inqilab.asset")
            Asset.delete([Asset(aid)])

    with pytest.raises(Exception, match="immutable"):
        with tryton._tx(db_name, 1, company_id=ids["company_a_id"], readonly=False, check_access=False) as (_, pool):
            Asset = pool.get("inqilab.asset")
            Asset.copy([Asset(aid)])

    # Direct status write on non-disposed asset -> rejected
    r_b = client.post(
        "/api/v1/assets",
        headers={"X-CSRF-Token": csrf},
        json={"name": "Direct Write Probe", "category_id": ids["cat_a_id"], "location_id": ids["storage_id"]},
    )
    assert r_b.status_code == 201
    bid = r_b.json()["id"]
    with pytest.raises(Exception, match="workflow transitions"):
        with tryton._tx(db_name, 1, company_id=ids["company_a_id"], readonly=False, check_access=False) as (_, pool):
            Asset = pool.get("inqilab.asset")
            Asset.write([Asset(bid)], {"status": "active"})

    # Test registered -> retired and registered -> disposed
    assert client.post(f"/api/v1/assets/{bid}/transitions/retire", headers={"X-CSRF-Token": csrf}).json()["status"] == "retired"
    assert client.post(f"/api/v1/assets/{bid}/transitions/activate", headers={"X-CSRF-Token": csrf}).status_code == 422

    r_c = client.post(
        "/api/v1/assets",
        headers={"X-CSRF-Token": csrf},
        json={"name": "Damaged On Arrival", "category_id": ids["cat_a_id"], "location_id": ids["storage_id"]},
    )
    cid = r_c.json()["id"]
    assert client.post(f"/api/v1/assets/{cid}/transitions/dispose", headers={"X-CSRF-Token": csrf}).json()["status"] == "disposed"
    assert any("asset_transition" in rec.message for rec in caplog.records)


def test_concurrency_and_rollback(env_ctx):
    client = TestClient(env_ctx["app"])
    csrf = _login(client, "asset_manager@inqilab.test")
    ids = env_ctx["ids"]
    tryton: TrytonAdapter = env_ctx["tryton"]
    db_name = env_ctx["db_name"]

    # Concurrent asset creation -> unique asset_codes
    session_cookies = dict(client.cookies)

    def create_one(i: int):
        c = TestClient(env_ctx["app"], cookies=session_cookies)
        return c.post(
            "/api/v1/assets",
            headers={"X-CSRF-Token": csrf},
            json={"name": f"Concurrent Asset {i}", "category_id": ids["cat_a_id"], "location_id": ids["storage_id"]},
        )

    with ThreadPoolExecutor(max_workers=4) as ex:
        responses = list(ex.map(create_one, range(6)))
    codes = []
    for r in responses:
        assert r.status_code in (201, 422), r.text
        if r.status_code == 201:
            codes.append(r.json()["asset_code"])
    assert len(codes) >= 1
    assert len(set(codes)) == len(codes)

    # Conflicting transitions on same asset -> activate succeeds (200), incompatible dispose rejected (422)
    r_target = client.post(
        "/api/v1/assets",
        headers={"X-CSRF-Token": csrf},
        json={"name": "Race Target", "category_id": ids["cat_a_id"], "location_id": ids["storage_id"]},
    )
    tid = r_target.json()["id"]
    assert client.post(f"/api/v1/assets/{tid}/transitions/activate", headers={"X-CSRF-Token": csrf}).status_code == 200
    assert client.post(f"/api/v1/assets/{tid}/transitions/dispose", headers={"X-CSRF-Token": csrf}).status_code == 422

    # Rollback test
    marker = f"Rollback-Asset-{uuid4().hex[:6]}"
    with pytest.raises(RuntimeError, match="forced_rollback"):
        with tryton._tx(db_name, ids["manager_user_id"], company_id=ids["company_a_id"], readonly=False, check_access=True) as (_, pool):
            Asset = pool.get("inqilab.asset")
            Asset.create([{"company": ids["company_a_id"], "name": marker, "category": ids["cat_a_id"], "location": ids["storage_id"]}])
            raise RuntimeError("forced_rollback")
    listed = client.get("/api/v1/assets", headers={"X-CSRF-Token": csrf}).json()["items"]
    assert all(item["name"] != marker for item in listed)


def test_security_tenant_and_company_isolation(env_ctx):
    app = env_ctx["app"]
    cp = env_ctx["cp"]
    ids = env_ctx["ids"]

    # Unauthenticated -> 401
    assert TestClient(app).get("/api/v1/assets").status_code == 401

    # Invalid CSRF -> 403
    mgr = TestClient(app)
    mgr_csrf = _login(mgr, "asset_manager@inqilab.test")
    assert mgr.post("/api/v1/assets/categories", headers={"X-CSRF-Token": "bad"}, json={"name": "X", "code": "X"}).status_code == 403

    # Read-only viewer & erp_operator cannot write -> 403
    for email in ("viewer@inqilab.test", "operator@inqilab.test"):
        c = TestClient(app)
        c_csrf = _login(c, email)
        assert c.get("/api/v1/assets").status_code == 200
        assert c.post("/api/v1/assets/categories", headers={"X-CSRF-Token": c_csrf}, json={"name": "X", "code": "X"}).status_code == 403

    # Platform operator cannot switch to unauthorized tenant -> 403
    plat = TestClient(app)
    p_csrf = _login(plat, "platform@erasyntech.test")
    assert plat.post("/api/v1/context/tenant", headers={"X-CSRF-Token": p_csrf}, json={"tenant_id": str(cp.tenant_other)}).status_code == 403

    # Unentitled tenant -> 403
    other = TestClient(app)
    o_csrf = _login(other, "other@other.test")
    assert other.get("/api/v1/assets").status_code == 403

    # Cross-company isolation: switch manager to company_b
    assert mgr.post("/api/v1/context/company", headers={"X-CSRF-Token": mgr_csrf}, json={"company_id": ids["company_b_id"]}).status_code == 200
    # Company A asset not visible or accessible in Company B -> 404
    assert mgr.get(f"/api/v1/assets/{ids['asset_id']}").status_code == 404
    assert mgr.post(f"/api/v1/assets/{ids['asset_id']}/transitions/activate", headers={"X-CSRF-Token": mgr_csrf}).status_code == 404
    # Cross-company category reference rejected -> 422
    assert (
        mgr.post(
            "/api/v1/assets",
            headers={"X-CSRF-Token": mgr_csrf},
            json={"name": "Cross Co", "category_id": ids["cat_a_id"], "location_id": ids["storage_id"]},
        ).status_code
        == 422
    )
    # Same serial number allowed in Company B
    r_cat_b = mgr.post("/api/v1/assets/categories", headers={"X-CSRF-Token": mgr_csrf}, json={"name": "Co B Cat", "code": "MUS-01"})
    assert r_cat_b.status_code == 201
    r_sn_b = mgr.post(
        "/api/v1/assets",
        headers={"X-CSRF-Token": mgr_csrf},
        json={
            "name": "Co B Piano",
            "category_id": r_cat_b.json()["id"],
            "location_id": ids["storage_id"],
            "serial_number": "SN-PIANO-001",
        },
    )
    assert r_sn_b.status_code == 201


def test_tx_exception_mapping_lock_stale_vs_operational_failures(env_ctx, monkeypatch):
    """Verify _tx maps only confirmed lock/stale-state conflicts to 422, preserving 500 for connectivity/operational errors."""
    import psycopg
    from trytond.backend import DatabaseOperationalError
    from trytond.exceptions import ConcurrencyException
    from trytond.transaction import _TransactionLockRecordsError

    tryton: TrytonAdapter = env_ctx["tryton"]
    db_name = env_ctx["db_name"]
    ids = env_ctx["ids"]

    class _SqlStateOpError(DatabaseOperationalError):
        def __init__(self, message: str, sqlstate: str | None = None) -> None:
            super().__init__(message)
            self.sqlstate = sqlstate

    # 1. Confirmed lock conflicts & stale-state conflicts -> BffValidationError (422)
    for exc_factory in (
        lambda: _TransactionLockRecordsError("inqilab.asset", [1]),
        lambda: ConcurrencyException("Record was modified concurrently"),
        lambda: _SqlStateOpError("could not obtain lock on row", sqlstate="55P03"),
        lambda: _SqlStateOpError("deadlock detected", sqlstate="40P01"),
        lambda: _SqlStateOpError("could not serialize access", sqlstate="40001"),
        lambda: psycopg.errors.LockNotAvailable("could not obtain lock on relation"),
        lambda: sqlite3.OperationalError("database is locked"),
    ):
        with pytest.raises(BffValidationError) as exc_info:
            with tryton._tx(db_name, 1, company_id=ids["company_a_id"], readonly=True, check_access=False):
                raise exc_factory()
        assert exc_info.value.status_code == 422

    # 2. Connectivity & unrelated operational failures -> NOT mapped to 422 (re-raised as 500)
    for op_exc_factory in (
        lambda: psycopg.OperationalError("connection to server at 'localhost', port 5432 failed: Connection refused"),
        lambda: _SqlStateOpError("connection failure during lock check", sqlstate="08006"),
        lambda: _SqlStateOpError("terminating connection due to conflict with recovery", sqlstate="57P01"),
        lambda: sqlite3.OperationalError("unable to open database file"),
        lambda: sqlite3.OperationalError("no such table: inqilab_asset"),
    ):
        with pytest.raises(Exception) as exc_info:
            with tryton._tx(db_name, 1, company_id=ids["company_a_id"], readonly=True, check_access=False):
                raise op_exc_factory()
        assert not isinstance(exc_info.value, BffValidationError)

    # 3. Verify HTTP status codes through FastAPI BFF (422 vs 500)
    app = env_ctx["app"]
    client = TestClient(app, raise_server_exceptions=False)
    csrf = _login(client, "asset_manager@inqilab.test")

    orig_tx = tryton._tx

    from contextlib import contextmanager

    @contextmanager
    def _tx_lock_conflict(*args, **kwargs):
        with orig_tx(*args, **kwargs):
            raise psycopg.errors.LockNotAvailable("could not obtain lock on row")

    monkeypatch.setattr(tryton, "_tx", _tx_lock_conflict)
    r_422 = client.post(f"/api/v1/assets/{ids['asset_id']}/transitions/activate", headers={"X-CSRF-Token": csrf})
    assert r_422.status_code == 422

    @contextmanager
    def _tx_conn_failure(*args, **kwargs):
        with orig_tx(*args, **kwargs):
            raise psycopg.OperationalError("connection to server at 'localhost', port 5432 failed")

    monkeypatch.setattr(tryton, "_tx", _tx_conn_failure)
    r_500 = client.post(f"/api/v1/assets/{ids['asset_id']}/transitions/activate", headers={"X-CSRF-Token": csrf})
    assert r_500.status_code == 500
    assert r_500.json()["error"] == "internal_error"
