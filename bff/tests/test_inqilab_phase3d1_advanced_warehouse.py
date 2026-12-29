"""Tests for INQILAB-PHASE-3D-1-ADVANCED-WAREHOUSE-STOCK-01."""

from __future__ import annotations

from datetime import date, timedelta
from pathlib import Path
from uuid import UUID

from fastapi.testclient import TestClient

from erasyntech_bff.app import create_bff_app
from erasyntech_bff.tryton_adapter import BffNotFoundError, BffValidationError, TrytonAdapter

REPO_ROOT = Path(__file__).resolve().parents[2]
TENANT_A = UUID("00000000-0000-4000-8000-0000000000a1")


def test_phase3d1_model_hygiene_and_expiry_status_math() -> None:
    src = (
        REPO_ROOT / "tryton-modules" / "inqilab_asset" / "inqilab_asset" / "advanced_stock.py"
    ).read_text(encoding="utf-8")
    for m in ("inqilab.stock.batch", "inqilab.stock.transfer", "inqilab.stock.transfer.line"):
        assert f'__name__ = "{m}"' in src

    adapter_src = (REPO_ROOT / "bff" / "erasyntech_bff" / "tryton_adapter.py").read_text(encoding="utf-8")
    for fn in (
        "def list_stock_batches(",
        "def create_stock_batch(",
        "def get_batch_expiry_alerts(",
        "def lookup_barcode(",
        "def list_stock_transfers(",
        "def get_stock_transfer(",
        "def create_stock_transfer(",
        "def transition_stock_transfer(",
    ):
        assert adapter_src.count(fn) == 1, f"{fn} must appear once"

    today = date(2026, 12, 28)
    assert TrytonAdapter._compute_expiry_status(None, today=today) == "no_expiry"
    assert TrytonAdapter._compute_expiry_status(today - timedelta(days=1), today=today) == "expired"
    assert TrytonAdapter._compute_expiry_status(today + timedelta(days=10), today=today) == "near_expiry"
    assert TrytonAdapter._compute_expiry_status(today + timedelta(days=90), today=today) == "safe"


class _StubCP:
    def __init__(self) -> None:
        self._accounts = {
            "m1@test.invalid": ("inqilab_manager", frozenset({TENANT_A}), TENANT_A, 1),
            "m2@test.invalid": ("inqilab_manager", frozenset({TENANT_A}), TENANT_A, 1),
            "vwr@test.invalid": ("inqilab_read_only", frozenset({TENANT_A}), TENANT_A, 1),
            "cms@test.invalid": ("cms_author", frozenset({TENANT_A}), TENANT_A, 1),
        }

    def authenticate_account(self, email: str, password: str):
        role, tids, dtid, cid = self._accounts[email]
        return (email, email, role, tids, dtid, cid, frozenset({cid}))

    def get_account_metadata(self, email: str):
        role, tids, dtid, _ = self._accounts[email]
        return (email, role, tids, dtid)

    def resolve_tenant_db(self, principal, tenant_id):
        if tenant_id not in principal.tenant_ids:
            raise PermissionError("denied")
        return "test_db"

    def check_entitlement(self, tenant_id, module_code):
        return tenant_id == TENANT_A and module_code in {"MOD-04", "MOD-05", "MOD-21"}

    def is_healthy(self):
        return True


class _StubTryton:
    def __init__(self) -> None:
        self.batches: dict[int, dict] = {}
        self.transfers: dict[int, dict] = {}

    def list_stock_batches(self, db, uid, cid, *, product_id=None, offset=0, limit=50):
        rows = [b for b in self.batches.values() if b["company_id"] == cid]
        return {"items": rows, "total": len(rows), "offset": offset, "limit": limit}

    def create_stock_batch(self, db, uid, cid, *, actor_subject, product_id, lot_number, barcode=None, manufacture_date=None, expiry_date=None, notes=None):
        if manufacture_date and expiry_date and expiry_date < manufacture_date:
            raise BffValidationError("Expiry before manufacture")
        for b in self.batches.values():
            if b["company_id"] == cid and b["product"]["id"] == product_id and b["lot_number"] == lot_number.upper():
                raise BffValidationError("Duplicate lot")
        bid = len(self.batches) + 1
        rec = {
            "id": bid,
            "company_id": cid,
            "product": {"id": product_id, "name": "Ink"},
            "lot_number": lot_number.upper(),
            "barcode": barcode.upper() if barcode else None,
            "expiry_date": expiry_date.isoformat() if expiry_date else None,
            "expiry_status": TrytonAdapter._compute_expiry_status(expiry_date),
            "active": True,
        }
        self.batches[bid] = rec
        return rec

    def get_batch_expiry_alerts(self, db, uid, cid):
        items = [b for b in self.batches.values() if b["company_id"] == cid and b["expiry_status"] in {"expired", "near_expiry"}]
        return {"items": items, "total": len(items), "expired_count": sum(1 for i in items if i["expiry_status"] == "expired"), "near_expiry_count": sum(1 for i in items if i["expiry_status"] == "near_expiry")}

    def lookup_barcode(self, db, uid, cid, barcode):
        code = barcode.strip().upper()
        for b in self.batches.values():
            if b["company_id"] == cid and b["barcode"] == code:
                return {"kind": "batch", "code": code, "item": b}
        raise BffNotFoundError("Not found")

    def list_stock_transfers(self, db, uid, cid, *, state=None, offset=0, limit=50):
        rows = [t for t in self.transfers.values() if t["company_id"] == cid]
        return {"items": rows, "total": len(rows), "offset": offset, "limit": limit}

    def get_stock_transfer(self, db, uid, cid, transfer_id):
        t = self.transfers.get(transfer_id)
        if not t or t["company_id"] != cid:
            raise BffNotFoundError("Not found")
        return t

    def create_stock_transfer(self, db, uid, cid, *, actor_subject, transfer_number, from_warehouse_id, to_warehouse_id, lines, notes=None):
        if from_warehouse_id == to_warehouse_id:
            raise BffValidationError("Same warehouse")
        for ln in lines:
            if ln.get("batch_id") and self.batches[ln["batch_id"]]["expiry_status"] == "expired":
                raise BffValidationError("Expired batch blocked")
        tid = len(self.transfers) + 1
        rec = {"id": tid, "company_id": cid, "transfer_number": transfer_number, "requested_by": actor_subject, "state": "draft", "lines": lines}
        self.transfers[tid] = rec
        return rec

    def transition_stock_transfer(self, db, uid, cid, *, transfer_id, action, actor_subject, received_qty_map=None):
        rec = self.transfers.get(transfer_id)
        if not rec or rec["company_id"] != cid:
            raise BffNotFoundError("Not found")
        if action == "approve":
            if rec["requested_by"] == actor_subject:
                raise BffValidationError("Self-approval denied")
            rec["state"] = "approved"
        elif action == "dispatch":
            if rec["state"] != "approved":
                raise BffValidationError("Duplicate/invalid dispatch")
            rec["state"] = "dispatched"
        elif action == "receive":
            if rec["state"] != "dispatched":
                raise BffValidationError("Invalid receive")
            rec["state"] = "received"
        else:
            rec["state"] = {"submit": "submitted", "cancel": "cancelled"}[action]
        return rec


def _login(client: TestClient, email: str) -> str:
    r = client.post("/api/v1/auth/login", json={"email": email, "password": "pw"})
    assert r.status_code == 200, r.text
    return r.json()["csrf_token"]


def test_phase3d1_batches_expiry_barcode_transfers_and_rbac() -> None:
    app = create_bff_app(control_plane=_StubCP(), tryton=_StubTryton())
    client = TestClient(app)

    # Unauth -> 401
    assert client.get("/api/v1/inventory/batches").status_code == 401
    assert client.get("/api/v1/inventory/transfers").status_code == 401
    assert client.get("/api/v1/inventory/barcode/BC-1").status_code == 401

    # CMS -> 403
    _login(client, "cms@test.invalid")
    assert client.get("/api/v1/inventory/batches").status_code == 403
    assert client.get("/api/v1/inventory/transfers").status_code == 403

    csrf_m1 = _login(client, "m1@test.invalid")
    # Invalid expiry < manufacture rejected
    assert client.post(
        "/api/v1/inventory/batches",
        json={"product_id": 5, "lot_number": "BAD", "manufacture_date": "2026-12-10", "expiry_date": "2026-12-01"},
        headers={"X-CSRF-Token": csrf_m1},
    ).status_code == 422

    # Expired batch & barcode lookup
    r_exp = client.post(
        "/api/v1/inventory/batches",
        json={"product_id": 5, "lot_number": "LOT-EXP", "barcode": "BC-EXP", "expiry_date": "2020-01-01"},
        headers={"X-CSRF-Token": csrf_m1},
    )
    assert r_exp.status_code == 201
    assert client.get("/api/v1/inventory/barcode/bc-exp").status_code == 200
    assert client.get("/api/v1/inventory/barcode/NOPE").status_code == 404
    assert client.get("/api/v1/inventory/batches/expiry-alerts").json()["expired_count"] == 1

    # Transfer with same warehouse rejected; expired batch rejected
    assert client.post(
        "/api/v1/inventory/transfers",
        json={"transfer_number": "TR-1", "from_warehouse_id": 1, "to_warehouse_id": 1, "lines": [{"product_id": 5, "quantity": 1}]},
        headers={"X-CSRF-Token": csrf_m1},
    ).status_code == 422
    assert client.post(
        "/api/v1/inventory/transfers",
        json={"transfer_number": "TR-2", "from_warehouse_id": 1, "to_warehouse_id": 2, "lines": [{"product_id": 5, "quantity": 1, "batch_id": r_exp.json()["id"]}]},
        headers={"X-CSRF-Token": csrf_m1},
    ).status_code == 422

    # Valid transfer lifecycle with maker-checker & duplicate dispatch prevention
    r_tr = client.post(
        "/api/v1/inventory/transfers",
        json={"transfer_number": "TR-OK", "from_warehouse_id": 1, "to_warehouse_id": 2, "lines": [{"product_id": 5, "quantity": 3}]},
        headers={"X-CSRF-Token": csrf_m1},
    )
    assert r_tr.status_code == 201
    tid = r_tr.json()["id"]
    assert client.post(f"/api/v1/inventory/transfers/{tid}/submit", headers={"X-CSRF-Token": csrf_m1}).status_code == 200
    assert client.post(f"/api/v1/inventory/transfers/{tid}/approve", headers={"X-CSRF-Token": csrf_m1}).status_code == 422

    csrf_m2 = _login(client, "m2@test.invalid")
    assert client.post(f"/api/v1/inventory/transfers/{tid}/approve", headers={"X-CSRF-Token": csrf_m2}).status_code == 200
    assert client.post(f"/api/v1/inventory/transfers/{tid}/dispatch", headers={"X-CSRF-Token": csrf_m2}).status_code == 200
    assert client.post(f"/api/v1/inventory/transfers/{tid}/dispatch", headers={"X-CSRF-Token": csrf_m2}).status_code == 422
    assert client.post(f"/api/v1/inventory/transfers/{tid}/receive", headers={"X-CSRF-Token": csrf_m2}).status_code == 200

    # Viewer read-only
    csrf_vwr = _login(client, "vwr@test.invalid")
    assert client.get("/api/v1/inventory/batches").status_code == 200
    assert client.get("/api/v1/inventory/transfers").status_code == 200
    assert client.post(
        "/api/v1/inventory/batches",
        json={"product_id": 5, "lot_number": "NO"},
        headers={"X-CSRF-Token": csrf_vwr},
    ).status_code == 403
