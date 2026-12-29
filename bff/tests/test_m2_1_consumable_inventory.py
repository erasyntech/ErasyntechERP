"""M2-1.1 Consumable Inventory Vertical Slice Tests (Tryton 8.0.15 + BFF)."""

from __future__ import annotations

import logging
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
from uuid import UUID, uuid4

from fastapi.testclient import TestClient
import pytest

os.environ.setdefault("TZ", "UTC")

from erasyntech_bff.app import create_bff_app  # noqa: E402
from erasyntech_bff.security import ROLE_PERMISSIONS, redact_dict  # noqa: E402
from erasyntech_bff.tryton_adapter import BffValidationError, TrytonAdapter  # noqa: E402
from erasyntech_control.errors import TenantAccessDenied  # noqa: E402
from erasyntech_control.resolution import AuthenticatedPrincipal  # noqa: E402


class _StubControlPlane:
    """Isolated multi-tenant ControlPlaneBackend stub for M2-1.1 tests."""

    def __init__(self, *, tryton: TrytonAdapter, db_name: str, company_id: int) -> None:
        self.tryton = tryton
        self.db_name = db_name
        self.company_id = company_id
        self.tenant_inqilab = UUID("11111111-1111-1111-1111-111111111111")
        self.tenant_other = UUID("22222222-2222-2222-2222-222222222222")
        self.entitled: dict[UUID, set[str]] = {
            self.tenant_inqilab: {"MOD-04", "MOD-05"},
            self.tenant_other: set(),
        }
        self.users: dict[str, tuple[str, str, str, frozenset[UUID], UUID, int, frozenset[int]]] = {
            "manager@inqilab.test": (
                "manager@inqilab.test",
                "Inqilab Manager",
                "tenant_admin",
                frozenset({self.tenant_inqilab}),
                self.tenant_inqilab,
                1,
                frozenset({company_id}),
            ),
            "viewer@inqilab.test": (
                "viewer@inqilab.test",
                "Inqilab Viewer",
                "read_only_viewer",
                frozenset({self.tenant_inqilab}),
                self.tenant_inqilab,
                1,
                frozenset({company_id}),
            ),
            "other@other.test": (
                "other@other.test",
                "Other Tenant User",
                "tenant_admin",
                frozenset({self.tenant_other}),
                self.tenant_other,
                1,
                frozenset({company_id}),
            ),
        }

    def authenticate_account(self, email: str, password: str):
        if password != "TestPass!123" or email not in self.users:
            from erasyntech_bff.tryton_adapter import BffAuthError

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


def _init_sqlite_tryton(tmp_path: Path) -> tuple[Path, str, dict[str, int], TrytonAdapter]:
    import uuid
    unique_id = uuid.uuid4().hex[:8]
    db_name = f"m2_1_1_test_{unique_id}"
    os.environ["TZ"] = "UTC"
    os.environ["DB_NAME"] = db_name
    sqlite3.connect(tmp_path / f"{db_name}.sqlite").close()

    conf_path = tmp_path / "trytond.conf"
    conf_path.write_text(f"[database]\nuri = sqlite:///\npath = {tmp_path}\n", encoding="utf-8")

    from trytond import config
    config.update_etc(str(conf_path))
    from trytond.tests.test_tryton import activate_module

    activate_module(["stock", "product"])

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

        (bdt,) = Currency.create([{"name": "Bangladeshi Taka", "code": "BDT", "symbol": "BDT"}])
        (comp_party,) = Party.create([{"name": "Inqilab Cultural Centre"}])
        (company,) = Company.create([{"party": comp_party.id, "currency": bdt.id}])
        admin = User(1)
        admin.companies = [company]
        admin.company = company
        admin.save()

        (supplier,) = Party.create([{"name": "Dhaka Stationery Ltd"}])
        (customer,) = Party.create([{"name": "Inqilab Event Hall", "addresses": [("create", [{"city": "Dhaka"}])]}])
        (uom,) = Uom.search([], limit=1)
        (warehouse,) = Location.search([("type", "=", "warehouse")], limit=1)
        (storage,) = Location.search([("type", "=", "storage")], limit=1)

        # Create one fixed asset product (type='assets') to verify rejection in consumable workflows
        (asset_tmpl,) = Template.create(
            [
                {
                    "name": "Stage Sound Mixer",
                    "type": "assets",
                    "default_uom": uom.id,
                    "products": [("create", [{"code": "AST-001"}])],
                }
            ]
        )
        ids = {
            "company_id": company.id,
            "uom_id": uom.id,
            "warehouse_id": warehouse.id,
            "storage_id": storage.id,
            "supplier_id": supplier.id,
            "customer_id": customer.id,
            "asset_product_id": asset_tmpl.products[0].id,
        }
    return conf_path, db_name, ids, adapter


@pytest.fixture(scope="module")
def env_ctx(tmp_path_factory):
    tmp_path = tmp_path_factory.mktemp("m2_1_1")
    conf_path, db_name, ids, tryton = _init_sqlite_tryton(tmp_path)
    cp = _StubControlPlane(tryton=tryton, db_name=db_name, company_id=ids["company_id"])
    app = create_bff_app(control_plane=cp, tryton=tryton)
    return {"app": app, "cp": cp, "tryton": tryton, "db_name": db_name, "ids": ids}


def _login(client: TestClient, email: str) -> str:
    r = client.post("/api/v1/auth/login", json={"email": email, "password": "TestPass!123"})
    assert r.status_code == 200, r.text
    return client.cookies.get("erasyntech_csrf") or ""


def test_consumable_product_create_and_invalid_type_rejected(env_ctx, caplog):
    caplog.set_level(logging.INFO, logger="erasyntech.bff.audit")
    client = TestClient(env_ctx["app"])
    csrf = _login(client, "manager@inqilab.test")
    ids = env_ctx["ids"]

    r_ok = client.post(
        "/api/v1/products",
        headers={"X-CSRF-Token": csrf},
        json={
            "name": "A4 Copier Paper Ream",
            "default_uom_id": ids["uom_id"],
            "code": "CON-A4-01",
            "product_type": "goods",
            "list_price": "450.00",
        },
    )
    assert r_ok.status_code == 201, r_ok.text
    body = r_ok.json()
    assert body["type"] == "goods"
    assert body["code"] == "CON-A4-01"
    ids["goods_product_id"] = body["product_id"]
    assert any("product_create" in rec.message for rec in caplog.records)

    r_bad = client.post(
        "/api/v1/products",
        headers={"X-CSRF-Token": csrf},
        json={
            "name": "Invalid Asset As Consumable",
            "default_uom_id": ids["uom_id"],
            "product_type": "assets",
        },
    )
    assert r_bad.status_code == 422


def test_asset_product_rejected_from_consumable_workflows(env_ctx):
    client = TestClient(env_ctx["app"])
    csrf = _login(client, "manager@inqilab.test")
    ids = env_ctx["ids"]

    r_inv = client.post(
        "/api/v1/inventory/counts",
        headers={"X-CSRF-Token": csrf},
        json={
            "location_id": ids["storage_id"],
            "lines": [{"product_id": ids["asset_product_id"], "quantity": 1}],
        },
    )
    assert r_inv.status_code == 422

    r_ship = client.post(
        "/api/v1/inventory/shipments",
        headers={"X-CSRF-Token": csrf},
        json={
            "kind": "in",
            "supplier_id": ids["supplier_id"],
            "warehouse_id": ids["warehouse_id"],
            "lines": [{"product_id": ids["asset_product_id"], "quantity": 1}],
        },
    )
    assert r_ship.status_code == 422


def test_inventory_count_confirm_and_receive_issue_workflows(env_ctx, caplog):
    caplog.set_level(logging.INFO, logger="erasyntech.bff.audit")
    client = TestClient(env_ctx["app"])
    csrf = _login(client, "manager@inqilab.test")
    ids = env_ctx["ids"]

    # Ensure goods product exists
    if "goods_product_id" not in ids:
        r_p = client.post(
            "/api/v1/products",
            headers={"X-CSRF-Token": csrf},
            json={"name": "Marker Pen", "default_uom_id": ids["uom_id"], "code": "CON-MRK-01"},
        )
        assert r_p.status_code == 201
        ids["goods_product_id"] = r_p.json()["product_id"]

    # 1. Opening stock count + confirm
    r_cnt = client.post(
        "/api/v1/inventory/counts",
        headers={"X-CSRF-Token": csrf},
        json={
            "location_id": ids["storage_id"],
            "lines": [{"product_id": ids["goods_product_id"], "quantity": 20}],
        },
    )
    assert r_cnt.status_code == 201, r_cnt.text
    inv_id = r_cnt.json()["id"]
    assert r_cnt.json()["state"] == "draft"

    r_conf = client.post(f"/api/v1/inventory/counts/{inv_id}/confirm", headers={"X-CSRF-Token": csrf})
    assert r_conf.status_code == 200, r_conf.text
    assert r_conf.json()["state"] == "done"

    # 2. Receiving workflow (stock.shipment.in: draft -> received -> done)
    r_in = client.post(
        "/api/v1/inventory/shipments",
        headers={"X-CSRF-Token": csrf},
        json={
            "kind": "in",
            "supplier_id": ids["supplier_id"],
            "warehouse_id": ids["warehouse_id"],
            "lines": [{"product_id": ids["goods_product_id"], "quantity": 10}],
        },
    )
    assert r_in.status_code == 201, r_in.text
    in_id = r_in.json()["id"]

    r_recv = client.post(f"/api/v1/inventory/shipments/in/{in_id}/receive", headers={"X-CSRF-Token": csrf})
    assert r_recv.status_code == 200, r_recv.text
    assert r_recv.json()["state"] == "received"

    r_done_in = client.post(f"/api/v1/inventory/shipments/in/{in_id}/do", headers={"X-CSRF-Token": csrf})
    assert r_done_in.status_code == 200, r_done_in.text
    assert r_done_in.json()["state"] == "done"

    # 3. Issuing workflow (stock.shipment.out: draft -> waiting -> assigned -> picked -> packed -> done)
    r_out = client.post(
        "/api/v1/inventory/shipments",
        headers={"X-CSRF-Token": csrf},
        json={
            "kind": "out",
            "customer_id": ids["customer_id"],
            "warehouse_id": ids["warehouse_id"],
            "lines": [{"product_id": ids["goods_product_id"], "quantity": 5}],
        },
    )
    assert r_out.status_code == 201, r_out.text
    out_id = r_out.json()["id"]

    for action, expected_state in [
        ("wait", "waiting"),
        ("assign_try", "assigned"),
        ("pick", "picked"),
        ("pack", "packed"),
        ("do", "done"),
    ]:
        r_step = client.post(
            f"/api/v1/inventory/shipments/out/{out_id}/{action}",
            headers={"X-CSRF-Token": csrf},
        )
        assert r_step.status_code == 200, f"{action} failed: {r_step.text}"
        assert r_step.json()["state"] == expected_state

    audit_text = " ".join(rec.message for rec in caplog.records)
    for ev in (
        "inventory_count_create",
        "inventory_count_confirm",
        "inventory_shipment_create",
        "inventory_shipment_transition",
    ):
        assert ev in audit_text


def test_authorization_csrf_and_cross_tenant_rejection(env_ctx):
    app = env_ctx["app"]
    cp = env_ctx["cp"]
    ids = env_ctx["ids"]

    # Unauthenticated -> 401
    anon_client = TestClient(app)
    assert anon_client.post("/api/v1/products", json={"name": "X", "default_uom_id": ids["uom_id"]}).status_code == 401

    # Missing/invalid CSRF -> 403
    mgr_client = TestClient(app)
    _login(mgr_client, "manager@inqilab.test")
    assert (
        mgr_client.post(
            "/api/v1/products",
            headers={"X-CSRF-Token": "wrong-csrf"},
            json={"name": "X", "default_uom_id": ids["uom_id"]},
        ).status_code
        == 403
    )

    # Read-only viewer lacks PRODUCT_WRITE / INVENTORY_WRITE -> 403
    view_client = TestClient(app)
    v_csrf = _login(view_client, "viewer@inqilab.test")
    assert (
        view_client.post(
            "/api/v1/products",
            headers={"X-CSRF-Token": v_csrf},
            json={"name": "Blocked", "default_uom_id": ids["uom_id"]},
        ).status_code
        == 403
    )
    assert (
        view_client.post(
            "/api/v1/inventory/counts",
            headers={"X-CSRF-Token": v_csrf},
            json={"location_id": ids["storage_id"], "lines": [{"product_id": ids["asset_product_id"], "quantity": 1}]},
        ).status_code
        == 403
    )

    # Cross-tenant switch rejected -> 403
    mgr_csrf = mgr_client.cookies.get("erasyntech_csrf") or ""
    assert (
        mgr_client.post(
            "/api/v1/context/tenant",
            headers={"X-CSRF-Token": mgr_csrf},
            json={"tenant_id": str(cp.tenant_other)},
        ).status_code
        == 403
    )

    # Tenant without MOD-04/MOD-05 entitlement rejected -> 403
    other_client = TestClient(app)
    o_csrf = _login(other_client, "other@other.test")
    assert (
        other_client.post(
            "/api/v1/products",
            headers={"X-CSRF-Token": o_csrf},
            json={"name": "Unentitled", "default_uom_id": ids["uom_id"]},
        ).status_code
        == 403
    )


def test_transaction_rollback_leaves_no_orphan_records(env_ctx):
    tryton: TrytonAdapter = env_ctx["tryton"]
    db_name = env_ctx["db_name"]
    ids = env_ctx["ids"]
    marker_name = f"Rollback-Probe-{uuid4().hex[:6]}"

    with pytest.raises(RuntimeError, match="forced_rollback"):
        with tryton._tx(db_name, 1, company_id=ids["company_id"], readonly=False, check_access=True) as (_, pool):
            Template = pool.get("product.template")
            Template.create(
                [
                    {
                        "name": marker_name,
                        "type": "goods",
                        "default_uom": ids["uom_id"],
                    }
                ]
            )
            raise RuntimeError("forced_rollback")

    res = tryton.list_records(
        db_name,
        1,
        ids["company_id"],
        "product.template",
        ["id", "name"],
        domain=[("name", "=", marker_name)],
    )
    assert res["total"] == 0
