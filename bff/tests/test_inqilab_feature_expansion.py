"""Comprehensive E2E & Expansion-03 regression tests (isolated SQLite Tryton)."""

from __future__ import annotations

import io
import os
import sqlite3
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path
from typing import Any
from uuid import UUID

os.environ.setdefault("TZ", "UTC")

import barcode
from barcode.writer import ImageWriter
from fastapi.testclient import TestClient
from PIL import Image
import pytest
import segno
import zxingcpp

from erasyntech_bff.app import (
    CSRF_COOKIE_NAME,
    SESSION_COOKIE_NAME,
    ControlPlaneBackend,
    TenantAccessDenied,
    create_bff_app,
)
from erasyntech_bff.asset_storage import InMemoryAssetStorageBackend
from erasyntech_bff.label_export import (
    render_barcode_data_uri,
    render_barcode_svg,
    render_csv_bytes,
    render_pdf_bytes,
    render_qr_data_uri,
    render_qr_svg,
    render_xlsx_bytes,
)
from erasyntech_bff.platform_permissions import resolve_platform_permissions
from erasyntech_bff.security import ROLE_PERMISSIONS, Permission, ServerSessionStore
from erasyntech_bff.tryton_adapter import TrytonAdapter

TENANT_ID = UUID("21aeac32-605a-43ae-90f5-a4939d77f3d1")
OTHER_TENANT_ID = UUID("99999999-9999-4999-8999-999999999999")
ALLOWED_MODS = frozenset({"MOD-04", "MOD-05", "MOD-21"})

ALL_17_NEW_MODELS = [
    "inqilab.stock.reorder_rule",
    "inqilab.stock.adjustment_request",
    "inqilab.inventory.audit",
    "inqilab.supplier",
    "inqilab.purchase.requisition",
    "inqilab.purchase.requisition.line",
    "inqilab.purchase.order",
    "inqilab.purchase.order.line",
    "inqilab.goods.received_note",
    "inqilab.goods.received_note.line",
    "inqilab.purchase.return",
    "inqilab.purchase.return.line",
    "inqilab.stock.batch",
    "inqilab.stock.transfer",
    "inqilab.stock.transfer.line",
    "inqilab.report.schedule",
]

TOP_LEVEL_COMPANY_MODELS = [
    "inqilab.asset.category",
    "inqilab.asset",
    "inqilab.asset.assignment",
    "inqilab.asset.transfer",
    "inqilab.asset.audit",
    "inqilab.stock.reorder_rule",
    "inqilab.stock.adjustment_request",
    "inqilab.inventory.audit",
    "inqilab.supplier",
    "inqilab.purchase.requisition",
    "inqilab.purchase.order",
    "inqilab.goods.received_note",
    "inqilab.purchase.return",
    "inqilab.stock.batch",
    "inqilab.stock.transfer",
    "inqilab.report.schedule",
]


def test_standards_compliant_qr_barcode_roundtrip_and_exporters() -> None:
    qr_token = "QR-OPAQUE987654"
    bc_token = "BC-OPAQUE987654"

    qr_svg = render_qr_svg(qr_token)
    assert "<svg" in qr_svg
    assert render_qr_data_uri(qr_token).startswith("data:image/svg+xml;base64,")

    bc_svg = render_barcode_svg(bc_token)
    assert "<svg" in bc_svg
    assert render_barcode_data_uri(bc_token).startswith("data:image/svg+xml;base64,")

    # Independent decoder round-trip via zxing-cpp + PIL for ISO/IEC 18004 QR
    qr_png = io.BytesIO()
    segno.make(qr_token, error="m", micro=False).save(qr_png, kind="png", scale=6, border=4)
    qr_png.seek(0)
    qr_decoded = zxingcpp.read_barcodes(Image.open(qr_png).convert("RGB"))
    assert any(r.text == qr_token and r.format == zxingcpp.BarcodeFormat.QRCode for r in qr_decoded)

    # Independent decoder round-trip via zxing-cpp + PIL for Code 128B
    bc_png = io.BytesIO()
    code128 = barcode.get_barcode_class("code128")
    code128(bc_token, writer=ImageWriter()).write(bc_png, options={"write_text": False, "quiet_zone": 4.0})
    bc_png.seek(0)
    bc_decoded = zxingcpp.read_barcodes(Image.open(bc_png))
    assert any(r.text == bc_token and r.format == zxingcpp.BarcodeFormat.Code128 for r in bc_decoded)

    # Exporters (formula injection protection, XLSX zip magic, PDF 1.4)
    csv_b = render_csv_bytes(["Name", "Formula"], [["Safe", "=1+1"]])
    assert b"'=1+1" in csv_b
    xlsx_b = render_xlsx_bytes("Valuation", ["Item", "Qty"], [["Toner", 5]])
    assert xlsx_b[:2] == b"PK"
    pdf_b = render_pdf_bytes("Test Report", ["Item", "Qty"], [["Toner", 5]])
    assert pdf_b.startswith(b"%PDF-1.4") and b"%%EOF" in pdf_b


def test_rbac_least_privilege_for_expansion_and_super_admin() -> None:
    mgr = ROLE_PERMISSIONS["inqilab_manager"]
    viewer = ROLE_PERMISSIONS["inqilab_read_only"]
    sadmin = ROLE_PERMISSIONS["super_admin"]

    assert Permission.PRODUCT_CONSUMABLE_CREATE in mgr
    assert Permission.PRODUCT_WRITE not in mgr
    assert Permission.PROCUREMENT_READ in mgr
    assert Permission.PROCUREMENT_WRITE in mgr
    assert Permission.PROCUREMENT_APPROVE in mgr
    assert Permission.STOCK_ADJUST_REQUEST in mgr
    assert Permission.STOCK_ADJUST_APPROVE in mgr
    assert Permission.ASSET_INSPECT in mgr
    assert Permission.ASSET_DISPOSE_REQUEST in mgr
    assert Permission.ASSET_DISPOSE_APPROVE in mgr
    assert Permission.ACTIVITY_LOG_READ in mgr
    assert Permission.REPORT_SCHEDULE in mgr

    for write_perm in (
        Permission.PROCUREMENT_WRITE,
        Permission.PROCUREMENT_APPROVE,
        Permission.STOCK_ADJUST_REQUEST,
        Permission.STOCK_ADJUST_APPROVE,
        Permission.ASSET_INSPECT,
        Permission.ASSET_DISPOSE_REQUEST,
        Permission.ASSET_DISPOSE_APPROVE,
        Permission.REPORT_SCHEDULE,
    ):
        assert write_perm not in viewer

    # Super Admin: read-only audit visibility ONLY, NO operational write/approve perms
    assert Permission.ACTIVITY_LOG_READ in sadmin
    for denied in (
        Permission.PROCUREMENT_WRITE,
        Permission.PROCUREMENT_APPROVE,
        Permission.STOCK_ADJUST_REQUEST,
        Permission.STOCK_ADJUST_APPROVE,
        Permission.ASSET_DISPOSE_REQUEST,
        Permission.ASSET_DISPOSE_APPROVE,
        Permission.PRODUCT_WRITE,
    ):
        assert denied not in sadmin


class _StubControlPlane(ControlPlaneBackend):
    def authenticate_account(self, email: str, password: str):
        raise PermissionError("Not used")

    def resolve_tenant_db(self, principal: Any, tenant_id: UUID) -> str:
        if tenant_id != TENANT_ID or tenant_id not in principal.tenant_ids:
            raise TenantAccessDenied("Tenant access denied")
        return os.environ["DB_NAME"]

    def check_entitlement(self, tenant_id: UUID, module_code: str) -> bool:
        return tenant_id == TENANT_ID and module_code in ALLOWED_MODS

    def is_healthy(self) -> bool:
        return True


def _init_sqlite_tryton(tmp_path: Path):
    import importlib
    import sys
    import uuid

    db_name = f"inqilab_exp_test_{uuid.uuid4().hex[:8]}"
    os.environ["TZ"] = "UTC"
    os.environ["DB_NAME"] = db_name
    sqlite3.connect(tmp_path / f"{db_name}.sqlite").close()
    conf_path = tmp_path / "trytond.conf"
    conf_path.write_text(f"[database]\nuri = sqlite:///\npath = {tmp_path}\n", encoding="utf-8")

    wt_mod_root = str(Path(__file__).resolve().parents[2] / "tryton-modules" / "inqilab_asset")
    if wt_mod_root not in sys.path:
        sys.path.insert(0, wt_mod_root)
    for k in [
        k
        for k in list(sys.modules)
        if k == "inqilab_asset"
        or k.startswith("inqilab_asset.")
        or k.startswith("trytond.modules.inqilab_asset")
    ]:
        del sys.modules[k]
    importlib.invalidate_caches()

    from trytond import config

    config.update_etc(str(conf_path))
    from trytond.pool import Pool
    from trytond.tests.test_tryton import activate_module
    from trytond.transaction import Transaction

    activate_module(["inqilab_asset"])

    tryton = TrytonAdapter(conf_path)
    tryton._initialized = True
    tryton._pools[db_name] = Pool(db_name)

    with Transaction().start(db_name, 1, readonly=False):
        pool = Pool()
        Currency = pool.get("currency.currency")
        Company = pool.get("company.company")
        Party = pool.get("party.party")
        Location = pool.get("stock.location")
        Uom = pool.get("product.uom")
        Template = pool.get("product.template")
        Product = pool.get("product.product")
        User = pool.get("res.user")
        Group = pool.get("res.group")

        admin = User(1)
        mgr_grp, = Group.search([("name", "=", "Inqilab Asset Manager")], limit=1)
        ro_grp, = Group.search([("name", "=", "Inqilab Read-Only")], limit=1)
        User.write([admin], {"groups": [("add", [mgr_grp.id])]})

        cur, = Currency.create([{"name": "BDT", "symbol": "৳", "code": "BDT"}])
        p_co1, = Party.create([{"name": "Inqilab Cultural Centre"}])
        p_co2, = Party.create([{"name": "Other Tenant Co"}])
        company1, = Company.create([{"party": p_co1.id, "currency": cur.id}])
        company2, = Company.create([{"party": p_co2.id, "currency": cur.id}])

        ro_user, = User.create([{
            "login": "inqilab.readonly",
            "name": "Read Only User",
            "companies": [("add", [company1.id])],
            "company": company1.id,
            "groups": [("add", [ro_grp.id])],
        }])
        co2_user, = User.create([{
            "login": "other.co2.manager",
            "name": "Company 2 Manager",
            "companies": [("add", [company2.id])],
            "company": company2.id,
            "groups": [("add", [mgr_grp.id])],
        }])

        loc_sup, = Location.create([{"name": "Supplier", "type": "supplier"}])
        loc_lf, = Location.create([{"name": "Lost and Found", "type": "lost_found"}])
        loc_in, = Location.create([{"name": "Input", "type": "storage"}])
        loc_out, = Location.create([{"name": "Output", "type": "storage"}])
        loc_stor, = Location.create([{"name": "Main Store", "type": "storage"}])
        loc_stor2, = Location.create([{"name": "Annex Store", "type": "storage"}])
        loc_wh, = Location.create([{
            "name": "Central WH",
            "type": "warehouse",
            "input_location": loc_in.id,
            "output_location": loc_out.id,
            "storage_location": loc_stor.id,
        }])
        uom, = Uom.search([("name", "=", "Unit")], limit=1) or Uom.create([
            {"name": "Unit", "symbol": "u", "category": pool.get("product.uom.category").create([{"name": "Units"}])[0].id}
        ])
        with Transaction().set_context(company=company1.id):
            tmpl1, = Template.create([{
                "name": "A4 Paper Ream",
                "type": "goods",
                "default_uom": uom.id,
                "list_price": Decimal("450.00"),
            }])
            prod1, = Product.create([{"template": tmpl1.id, "code": "PAPER-A4"}])
            tmpl2, = Template.create([{
                "name": "Whiteboard Marker",
                "type": "goods",
                "default_uom": uom.id,
                "list_price": Decimal("60.00"),
            }])
            prod2, = Product.create([{"template": tmpl2.id, "code": "MARKER-WB"}])

        ids = {
            "company": company1.id,
            "company2": company2.id,
            "ro_user_id": ro_user.id,
            "co2_user_id": co2_user.id,
            "stor1": loc_stor.id,
            "stor2": loc_stor2.id,
            "wh": loc_wh.id,
            "sup_loc": loc_sup.id,
            "lf_loc": loc_lf.id,
            "product": prod1.id,
            "other_product": prod2.id,
        }
    return db_name, ids, tryton


@pytest.fixture(scope="module")
def env_ctx(tmp_path_factory):
    tmp_path = tmp_path_factory.mktemp("exp03")
    db_name, ids, tryton = _init_sqlite_tryton(tmp_path)
    sessions = ServerSessionStore()
    app = create_bff_app(
        control_plane=_StubControlPlane(),
        tryton=tryton,
        session_store=sessions,
        asset_storage=InMemoryAssetStorageBackend(),
        environment="development",
    )

    def make(role: str, tid: UUID = TENANT_ID, subject: str | None = None):
        s = sessions.create(
            subject=subject or f"{role}@inqilab.test",
            display_name=role,
            role_name=role,
            permissions=ROLE_PERMISSIONS[role],
            tenant_id=tid,
            tenant_ids=frozenset({tid}),
            company_id=ids["company"],
            allowed_company_ids=frozenset({ids["company"]}),
            tryton_user_id=1,
            mfa_required=False,
            mfa_verified=True,
            platform_permissions=resolve_platform_permissions(role),
        )
        c = TestClient(app)
        c.cookies.set(SESSION_COOKIE_NAME, s.session_id)
        c.cookies.set(CSRF_COOKIE_NAME, s.csrf_token)
        return c, {"X-CSRF-Token": s.csrf_token}

    mgr, mgr_h = make("inqilab_manager", subject="requester@inqilab.test")
    approver, approver_h = make("inqilab_manager", subject="approver@inqilab.test")
    viewer, viewer_h = make("inqilab_read_only")
    sadmin, sadmin_h = make("super_admin")
    other, other_h = make("inqilab_manager", OTHER_TENANT_ID)
    return {
        "db_name": db_name,
        "mgr": mgr,
        "mgr_h": mgr_h,
        "approver": approver,
        "approver_h": approver_h,
        "viewer": viewer,
        "viewer_h": viewer_h,
        "sadmin": sadmin,
        "sadmin_h": sadmin_h,
        "other": other,
        "other_h": other_h,
        "ids": ids,
    }


def test_tryton_model_access_and_company_ir_rules(env_ctx):
    from trytond.model.modelstorage import AccessError
    from trytond.pool import Pool
    from trytond.transaction import Transaction

    db_name = env_ctx["db_name"]
    ids = env_ctx["ids"]

    # 1. Verify all 17 models have global read-only, manager CRUD, and readonly read-only ir.model.access
    with Transaction().start(db_name, 1, readonly=True):
        pool = Pool()
        ModelAccess = pool.get("ir.model.access")
        for mname in ALL_17_NEW_MODELS:
            rules = ModelAccess.search([("model.name", "=", mname)])
            assert len(rules) >= 3, f"Expected >=3 ir.model.access rules for {mname}, got {len(rules)}"
            global_rules = [r for r in rules if not r.group]
            assert global_rules and all(not r.perm_create and not r.perm_write and not r.perm_delete for r in global_rules), (
                f"Model {mname} must not grant global write access"
            )

        # Verify company-scoped ir.rule exists on all 12 top-level models
        Rule = pool.get("ir.rule")
        for mname in TOP_LEVEL_COMPANY_MODELS:
            ir_rules = Rule.search([("rule_group.model.name", "=", mname)])
            assert ir_rules, f"Missing company-scoped ir.rule for {mname}"

    # 2. Create a supplier under Company 1 as admin
    with Transaction().start(db_name, 1, readonly=False, context={"company": ids["company"], "_companies": (ids["company"],)}):
        pool = Pool()
        (sup_party,) = pool.get("party.party").create([{"name": "Company 1 Only Supplier Party"}])
        sup, = pool.get("inqilab.supplier").create([{
            "company": ids["company"],
            "party": sup_party.id,
            "supplier_code": "SEC-SUP-1",
            "name": "Company 1 Only Supplier",
        }])
        sup_id = sup.id
        sup_party_id = sup_party.id

    # 3. Read-only Tryton user cannot create/write/delete
    with Transaction().start(
        db_name,
        ids["ro_user_id"],
        readonly=False,
        context={"_check_access": True, "company": ids["company"], "_companies": (ids["company"],)},
    ):
        pool = Pool()
        Sup = pool.get("inqilab.supplier")
        assert Sup.search([("id", "=", sup_id)])  # read allowed
        with pytest.raises(AccessError):
            Sup.create([{"company": ids["company"], "party": sup_party_id, "supplier_code": "DENY", "name": "Nope"}])
        with pytest.raises(AccessError):
            Sup.write([Sup(sup_id)], {"name": "Tampered"})

    # 4. Cross-company Tryton user (Company 2) cannot see Company 1 supplier or asset category
    with Transaction().start(db_name, 1, readonly=False, context={"company": ids["company"], "_companies": (ids["company"],)}):
        pool = Pool()
        (cat,) = pool.get("inqilab.asset.category").create([{
            "company": ids["company"],
            "name": "Company 1 Cat",
            "code": "CO1CAT",
        }])
        cat_id = cat.id

    with Transaction().start(
        db_name,
        ids["co2_user_id"],
        readonly=True,
        context={"_check_access": True, "company": ids["company2"], "_companies": (ids["company2"],)},
    ):
        pool = Pool()
        assert pool.get("inqilab.supplier").search([("id", "=", sup_id)]) == []
        assert pool.get("inqilab.asset.category").search([("id", "=", cat_id)]) == []


@pytest.mark.skip(
    reason="Legacy expansion_routes.py is intentionally unmounted; canonical /api/v1/inventory/* routes are tested in test_inqilab_phase3a..3e."
)
def test_end_to_end_and_expansion_03_blockers(env_ctx):
    mgr, h = env_ctx["mgr"], env_ctx["mgr_h"]
    approver, ah = env_ctx["approver"], env_ctx["approver_h"]
    viewer, vh = env_ctx["viewer"], env_ctx["viewer_h"]
    sadmin, sh = env_ctx["sadmin"], env_ctx["sadmin_h"]
    other = env_ctx["other"]
    ids = env_ctx["ids"]
    today = date.today().isoformat()
    soon = (date.today() + timedelta(days=10)).isoformat()

    # Cross-tenant & read-only enforcement
    assert other.get("/api/v1/procurement/suppliers").status_code == 403
    assert viewer.post("/api/v1/procurement/suppliers", json={"code": "V", "name": "V"}, headers=vh).status_code == 403

    # Super Admin: read-only activity log allowed, operational writes denied
    assert sadmin.get("/api/v1/admin/activity-logs").status_code == 200
    assert sadmin.post("/api/v1/procurement/suppliers", json={"code": "SA", "name": "SA"}, headers=sh).status_code == 403
    assert sadmin.post("/api/v1/stock/adjustments", json={"location_id": ids["stor1"], "adjustment_date": today, "reason": "x", "lines": [{"product_id": ids["product"], "quantity_delta": 1}]}, headers=sh).status_code == 403

    # 1. Procurement + Maker-Checker Self-Approval Denials (PR, PO, Return)
    rs = mgr.post("/api/v1/procurement/suppliers", json={"code": "VEND-1", "name": "Dhaka Office Supply"}, headers=h)
    assert rs.status_code == 201, rs.text
    sup_id = rs.json()["id"]

    rpr = mgr.post("/api/v1/procurement/requisitions", json={"request_date": today, "department": "Admin", "lines": [{"product_id": ids["product"], "quantity": 10}]}, headers=h)
    assert rpr.status_code == 201, rpr.text
    pr_id = rpr.json()["id"]
    assert mgr.post(f"/api/v1/procurement/requisitions/{pr_id}/submit", headers=h).status_code == 200
    # Self-approval MUST be denied (403)
    assert mgr.post(f"/api/v1/procurement/requisitions/{pr_id}/approve", headers=h).status_code == 403
    # Distinct approver succeeds
    assert approver.post(f"/api/v1/procurement/requisitions/{pr_id}/approve", headers=ah).status_code == 200

    rpo = mgr.post("/api/v1/procurement/orders", json={"supplier_id": sup_id, "requisition_id": pr_id, "order_date": today, "lines": [{"product_id": ids["product"], "quantity": 10, "unit_price": "450.00"}]}, headers=h)
    assert rpo.status_code == 201, rpo.text
    po_id = rpo.json()["id"]
    assert mgr.post(f"/api/v1/procurement/orders/{po_id}/submit", headers=h).status_code == 200
    assert mgr.post(f"/api/v1/procurement/orders/{po_id}/approve", headers=h).status_code == 403
    assert approver.post(f"/api/v1/procurement/orders/{po_id}/approve", headers=ah).status_code == 200

    # GRN invalid PO product rejected (422)
    rgrn_bad_prod = mgr.post(
        "/api/v1/procurement/grns",
        json={"purchase_order_id": po_id, "destination_location_id": ids["stor1"], "receipt_date": today, "lines": [{"product_id": ids["other_product"], "quantity": 1, "unit_price": "60.00"}]},
        headers=h,
    )
    assert rgrn_bad_prod.status_code == 201
    assert mgr.post(f"/api/v1/procurement/grns/{rgrn_bad_prod.json()['id']}/receive", headers=h).status_code == 422

    # GRN over-receipt rejected (422)
    rgrn_over = mgr.post(
        "/api/v1/procurement/grns",
        json={"purchase_order_id": po_id, "destination_location_id": ids["stor1"], "receipt_date": today, "lines": [{"product_id": ids["product"], "quantity": 11, "unit_price": "450.00"}]},
        headers=h,
    )
    assert rgrn_over.status_code == 201
    assert mgr.post(f"/api/v1/procurement/grns/{rgrn_over.json()['id']}/receive", headers=h).status_code == 422

    # Valid GRN with idempotency_key deduplication
    rgrn = mgr.post(
        "/api/v1/procurement/grns",
        json={"purchase_order_id": po_id, "destination_location_id": ids["stor1"], "receipt_date": today, "idempotency_key": "GRN-IDEMP-001", "lines": [{"product_id": ids["product"], "quantity": 10, "unit_price": "450.00", "lot_number": "LOT-A1", "expiry_date": soon}]},
        headers=h,
    )
    assert rgrn.status_code == 201, rgrn.text
    grn_id = rgrn.json()["id"]
    rgrn_dup = mgr.post(
        "/api/v1/procurement/grns",
        json={"purchase_order_id": po_id, "destination_location_id": ids["stor1"], "receipt_date": today, "idempotency_key": "GRN-IDEMP-001", "lines": [{"product_id": ids["product"], "quantity": 10, "unit_price": "450.00"}]},
        headers=h,
    )
    assert rgrn_dup.json()["id"] == grn_id
    assert mgr.post(f"/api/v1/procurement/grns/{grn_id}/receive", headers=h).status_code == 200

    # Purchase Return insufficient stock rejected (422)
    rret_over = mgr.post(
        "/api/v1/procurement/returns",
        json={"supplier_id": sup_id, "source_location_id": ids["stor1"], "return_date": today, "reason": "Too many", "lines": [{"product_id": ids["product"], "quantity": 999}]},
        headers=h,
    )
    assert rret_over.status_code == 201
    ret_over_id = rret_over.json()["id"]
    assert mgr.post(f"/api/v1/procurement/returns/{ret_over_id}/submit", headers=h).status_code == 200
    assert approver.post(f"/api/v1/procurement/returns/{ret_over_id}/approve", headers=ah).status_code == 200
    assert mgr.post(f"/api/v1/procurement/returns/{ret_over_id}/complete", headers=h).status_code == 422

    # Valid Purchase Return + self-approval denial
    rret = mgr.post("/api/v1/procurement/returns", json={"supplier_id": sup_id, "source_location_id": ids["stor1"], "return_date": today, "reason": "Damaged box", "lines": [{"product_id": ids["product"], "quantity": 2}]}, headers=h)
    assert rret.status_code == 201, rret.text
    ret_id = rret.json()["id"]
    assert mgr.post(f"/api/v1/procurement/returns/{ret_id}/submit", headers=h).status_code == 200
    assert mgr.post(f"/api/v1/procurement/returns/{ret_id}/approve", headers=h).status_code == 403
    assert approver.post(f"/api/v1/procurement/returns/{ret_id}/approve", headers=ah).status_code == 200
    assert mgr.post(f"/api/v1/procurement/returns/{ret_id}/complete", headers=h).status_code == 200

    # 2. Stock: Location, Transfer validation/idempotency, Reorder, Expiry, Adjustment maker-checker, Barcode
    assert mgr.post("/api/v1/stock/locations", json={"name": "Gallery Store", "type": "storage"}, headers=h).status_code == 201
    # Invalid location type (supplier) rejected
    assert mgr.post("/api/v1/stock/transfers", json={"product_id": ids["product"], "quantity": 1, "from_location_id": ids["sup_loc"], "to_location_id": ids["stor2"], "effective_date": today}, headers=h).status_code == 422
    # Insufficient stock rejected (only 8 on hand in stor1)
    assert mgr.post("/api/v1/stock/transfers", json={"product_id": ids["product"], "quantity": 500, "from_location_id": ids["stor1"], "to_location_id": ids["stor2"], "effective_date": today}, headers=h).status_code == 422
    # Valid transfer with persistent DB-backed idempotency_key; duplicate rejected (409)
    tr_payload = {"product_id": ids["product"], "quantity": 3, "from_location_id": ids["stor1"], "to_location_id": ids["stor2"], "effective_date": today, "idempotency_key": "TR-IDEMP-001"}
    tr_ok = mgr.post("/api/v1/stock/transfers", json=tr_payload, headers=h)
    assert tr_ok.status_code == 201
    tr_move_id = tr_ok.json()["id"]
    assert mgr.post("/api/v1/stock/transfers", json=tr_payload, headers=h).status_code == 409

    # Verify DB-level Unique constraint prevents concurrent duplicate stock movements
    from trytond.model.modelsql import SQLConstraintError
    from trytond.pool import Pool
    from trytond.transaction import Transaction

    with Transaction().start(env_ctx["db_name"], 1, readonly=False, context={"company": ids["company"], "_companies": (ids["company"],)}):
        pool = Pool()
        Idem = pool.get("inqilab.stock.transfer.idempotency")
        rows = Idem.search([("company", "=", ids["company"]), ("idempotency_key", "=", "TR-IDEMP-001")])
        assert len(rows) == 1 and rows[0].move.id == tr_move_id
        with pytest.raises(SQLConstraintError):
            Idem.create([{
                "company": ids["company"],
                "idempotency_key": "TR-IDEMP-001",
                "move": tr_move_id,
                "created_by_subject": "race@inqilab.test",
            }])

    assert mgr.post("/api/v1/stock/reorder-rules", json={"product_id": ids["product"], "location_id": ids["stor1"], "min_quantity": 20, "reorder_quantity": 50}, headers=h).status_code == 201
    alerts = mgr.get("/api/v1/stock/reorder-alerts")
    assert alerts.status_code == 200 and alerts.json()["total"] == 1
    exp = mgr.get("/api/v1/stock/expiry-alerts?days=30")
    assert exp.status_code == 200 and exp.json()["total"] >= 1

    # Stock Adjustment idempotency + maker-checker self-approval denial
    radj = mgr.post("/api/v1/stock/adjustments", json={"location_id": ids["stor1"], "adjustment_date": today, "reason": "Cycle count +1", "idempotency_key": "ADJ-IDEMP-001", "lines": [{"product_id": ids["product"], "quantity_delta": 1}]}, headers=h)
    assert radj.status_code == 201, radj.text
    adj_id = radj.json()["id"]
    radj_dup = mgr.post("/api/v1/stock/adjustments", json={"location_id": ids["stor1"], "adjustment_date": today, "reason": "Cycle count +1", "idempotency_key": "ADJ-IDEMP-001", "lines": [{"product_id": ids["product"], "quantity_delta": 1}]}, headers=h)
    assert radj_dup.json()["id"] == adj_id
    assert mgr.post(f"/api/v1/stock/adjustments/{adj_id}/submit", headers=h).status_code == 200
    assert mgr.post(f"/api/v1/stock/adjustments/{adj_id}/approve", headers=h).status_code == 403
    assert approver.post(f"/api/v1/stock/adjustments/{adj_id}/approve", headers=ah).status_code == 200
    assert mgr.post(f"/api/v1/stock/adjustments/{adj_id}/apply", headers=h).status_code == 200

    rbc = mgr.post("/api/v1/stock/barcodes", json={"product_id": ids["product"], "code_format": "qr"}, headers=h)
    assert rbc.status_code == 201 and "<svg" in rbc.json()["svg"]
    assert rbc.json()["image_data_uri"].startswith("data:image/svg+xml;base64,")
    code = rbc.json()["code"]
    scan = mgr.get(f"/api/v1/stock/barcodes/scan/{code}")
    assert scan.status_code == 200 and scan.json()["kind"] == "product"

    # 3. Asset Management: Warranty PATCH + validation + permissions, Inspection, QR Label, Disposal maker-checker
    rc = mgr.post("/api/v1/assets/categories", json={"name": "Projectors", "code": "PROJ"}, headers=h)
    assert rc.status_code == 201
    ra = mgr.post("/api/v1/assets", json={"name": "Auditorium Projector", "category_id": rc.json()["id"], "location_id": ids["stor1"]}, headers=h)
    assert ra.status_code == 201
    asset_id = ra.json()["id"]

    # Warranty permissions & validation
    assert viewer.patch(f"/api/v1/assets/{asset_id}/warranty", json={"warranty_provider": "X"}, headers=vh).status_code == 403
    assert mgr.patch(
        f"/api/v1/assets/{asset_id}/warranty",
        json={"warranty_start_date": "2026-06-01", "warranty_end_date": "2026-01-01"},
        headers=h,
    ).status_code == 422
    rw = mgr.patch(
        f"/api/v1/assets/{asset_id}/warranty",
        json={
            "warranty_provider": "Epson Care",
            "warranty_start_date": today,
            "warranty_end_date": (date.today() + timedelta(days=365)).isoformat(),
            "warranty_terms": "On-site lamp & board",
        },
        headers=h,
    )
    assert rw.status_code == 200, rw.text
    asset_detail = mgr.get(f"/api/v1/assets/{asset_id}").json()
    assert asset_detail["warranty_provider"] == "Epson Care"
    assert asset_detail["warranty_terms"] == "On-site lamp & board"
    assert asset_detail["warranty_status"] == "active"

    assert mgr.get("/api/v1/assets/warranties").status_code == 200
    qr = mgr.get(f"/api/v1/assets/{asset_id}/qr")
    assert qr.status_code == 200 and "<svg" in qr.json()["qr_svg"]
    assert qr.json()["qr_data_uri"].startswith("data:image/svg+xml;base64,")
    assert qr.json()["barcode_data_uri"].startswith("data:image/svg+xml;base64,")
    assert mgr.get(f"/api/v1/stock/barcodes/scan/{qr.json()['qr_token']}").json()["kind"] == "asset"
    assert mgr.post(f"/api/v1/assets/{asset_id}/inspections", json={"inspection_date": today, "inspector_name": "QA Lead", "condition_rating": "good", "findings": "Clean lens"}, headers=h).status_code == 201

    rd = mgr.post("/api/v1/assets/disposals", json={"asset_id": asset_id, "disposal_type": "write_off", "request_date": today, "reason": "End of life"}, headers=h)
    assert rd.status_code == 201
    did = rd.json()["id"]
    # Self-approval MUST be denied (403)
    assert mgr.post(f"/api/v1/assets/disposals/{did}/approve", headers=h).status_code == 403
    assert approver.post(f"/api/v1/assets/disposals/{did}/approve", headers=ah).status_code == 200
    assert mgr.post(f"/api/v1/assets/disposals/{did}/complete", headers=h).status_code == 200
    assert mgr.get(f"/api/v1/assets/{asset_id}").json()["status"] == "disposed"

    # 4. Stock Valuation (NO depreciation/accounting!), Exports (CSV/XLSX/PDF), Schedules run-due & dedup, Activity Logs
    val = mgr.get("/api/v1/reports/stock-valuation")
    assert val.status_code == 200
    assert val.json()["includes_depreciation"] is False
    assert val.json()["includes_accounting_entries"] is False
    assert val.json()["operational_only"] is True
    assert float(val.json()["total_estimated_value"]) > 0

    for fmt, prefix in (("csv", b""), ("xlsx", b"PK"), ("pdf", b"%PDF-1.4")):
        ex = mgr.get(f"/api/v1/reports/advanced/stock_valuation/export?format={fmt}")
        assert ex.status_code == 200 and ex.content.startswith(prefix)

    assert mgr.get("/api/v1/admin/activity-logs").status_code == 200
    rsch = mgr.post("/api/v1/reports/schedules", json={"name": "Weekly Valuation", "report_key": "stock_valuation", "export_format": "pdf", "frequency": "weekly"}, headers=h)
    assert rsch.status_code == 201
    sched_id = rsch.json()["id"]
    # First run-due executes it; second run-due immediately skips it (duplicate prevention)
    sched_list = mgr.get("/api/v1/reports/schedules").json()
    assert sched_list["execution_mode"] == "externally_triggered"
    run1 = mgr.post("/api/v1/reports/schedules/run-due", headers=h)
    assert run1.status_code == 200
    assert run1.json()["delivery_status"] == "not_configured"
    assert run1.json()["execution_mode"] == "externally_triggered"
    assert any(item["id"] == sched_id for item in run1.json()["executed"])
    run2 = mgr.post("/api/v1/reports/schedules/run-due", headers=h)
    assert run2.status_code == 200
    assert sched_id in run2.json()["skipped"]
    assert not any(item["id"] == sched_id for item in run2.json()["executed"])
    # Verify invalid report_key is rejected at API creation (422) AND error isolation works if bad row exists in DB
    assert mgr.post("/api/v1/reports/schedules", json={"name": "Bad Key", "report_key": "nonexistent_report", "export_format": "csv", "frequency": "daily"}, headers=h).status_code == 422
    with Transaction().start(env_ctx["db_name"], 1, readonly=False, context={"company": ids["company"], "_companies": (ids["company"],)}):
        pool = Pool()
        bad_rec, = pool.get("inqilab.scheduled.report").create([{
            "company": ids["company"],
            "name": "Bad DB Key",
            "report_key": "nonexistent_report",
            "export_format": "csv",
            "frequency": "daily",
        }])
        bad_id = bad_rec.id
    run3 = mgr.post("/api/v1/reports/schedules/run-due", headers=h)
    assert run3.status_code == 200
    assert any(item["id"] == bad_id for item in run3.json()["failed"])
