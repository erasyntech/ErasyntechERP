"""Tests for INQILAB-PHASE-3C-2-PROCUREMENT-WORKFLOW-01."""

from __future__ import annotations

from pathlib import Path
from uuid import UUID

from fastapi.testclient import TestClient

from erasyntech_bff.app import create_bff_app
from erasyntech_bff.security import ROLE_PERMISSIONS, Permission
from erasyntech_bff.tryton_adapter import BffNotFoundError, BffValidationError

REPO_ROOT = Path(__file__).resolve().parents[2]
TENANT_A = UUID("00000000-0000-4000-8000-0000000000a1")


def test_phase3c2_model_hygiene_and_rbac_grants() -> None:
    src = (
        REPO_ROOT / "tryton-modules" / "inqilab_asset" / "inqilab_asset" / "procurement.py"
    ).read_text(encoding="utf-8")
    for model_name in (
        "inqilab.purchase.requisition",
        "inqilab.purchase.order",
        "inqilab.goods.received_note",
        "inqilab.purchase.return",
    ):
        assert f'__name__ = "{model_name}"' in src

    adapter_src = (REPO_ROOT / "bff" / "erasyntech_bff" / "tryton_adapter.py").read_text(
        encoding="utf-8"
    )
    for fn in (
        "def list_requisitions(",
        "def create_requisition(",
        "def transition_requisition(",
        "def list_procurement_pos(",
        "def create_procurement_po(",
        "def transition_procurement_po(",
        "def list_grns(",
        "def create_grn(",
        "def post_grn(",
        "def list_purchase_returns(",
        "def create_purchase_return(",
        "def post_purchase_return(",
    ):
        assert adapter_src.count(fn) == 1, f"{fn} must appear once"

    assert Permission.PROCUREMENT_READ in ROLE_PERMISSIONS["inqilab_read_only"]
    assert Permission.PROCUREMENT_WRITE not in ROLE_PERMISSIONS["inqilab_read_only"]
    assert Permission.PROCUREMENT_APPROVE not in ROLE_PERMISSIONS["inqilab_read_only"]
    assert Permission.PROCUREMENT_APPROVE in ROLE_PERMISSIONS["inqilab_manager"]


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
        self.reqs: dict[int, dict] = {}
        self.pos: dict[int, dict] = {}
        self.grns: dict[int, dict] = {}
        self.rets: dict[int, dict] = {}
        self.stock = 0.0

    def list_requisitions(self, db, uid, cid, *, state=None, offset=0, limit=50):
        rows = [r for r in self.reqs.values() if r["company_id"] == cid]
        return {"items": rows, "total": len(rows), "offset": offset, "limit": limit}

    def get_requisition(self, db, uid, cid, req_id):
        r = self.reqs.get(req_id)
        if not r or r["company_id"] != cid:
            raise BffNotFoundError("not found")
        return r

    def create_requisition(self, db, uid, cid, *, actor_subject, req_number, warehouse_id, lines, notes=None):
        rid = len(self.reqs) + 1
        rec = {"id": rid, "company_id": cid, "req_number": req_number, "warehouse": {"id": warehouse_id}, "requested_by": actor_subject, "state": "draft", "lines": lines}
        self.reqs[rid] = rec
        return rec

    def transition_requisition(self, db, uid, cid, *, req_id, action, actor_subject, reason=None):
        rec = self.reqs.get(req_id)
        if not rec or rec["company_id"] != cid:
            raise BffNotFoundError("not found")
        if action == "approve" and rec["requested_by"] == actor_subject:
            raise BffValidationError("Self-approval denied")
        rec["state"] = {"submit": "submitted", "approve": "approved", "reject": "rejected", "cancel": "cancelled"}[action]
        if action == "approve":
            rec["approved_by"] = actor_subject
        return rec

    def list_procurement_pos(self, db, uid, cid, *, state=None, offset=0, limit=50):
        rows = [r for r in self.pos.values() if r["company_id"] == cid]
        return {"items": rows, "total": len(rows), "offset": offset, "limit": limit}

    def get_procurement_po(self, db, uid, cid, po_id):
        r = self.pos.get(po_id)
        if not r or r["company_id"] != cid:
            raise BffNotFoundError("not found")
        return r

    def create_procurement_po(self, db, uid, cid, *, actor_subject, po_number, supplier_id, warehouse_id, requisition_id=None, lines, notes=None):
        pid = len(self.pos) + 1
        po_lines = [{"id": idx + 1, "product_id": ln["product_id"], "ordered_qty": ln["quantity"], "received_qty": 0.0} for idx, ln in enumerate(lines)]
        rec = {"id": pid, "company_id": cid, "po_number": po_number, "supplier": {"id": supplier_id}, "warehouse": {"id": warehouse_id}, "requested_by": actor_subject, "state": "draft", "lines": po_lines}
        self.pos[pid] = rec
        return rec

    def transition_procurement_po(self, db, uid, cid, *, po_id, action, actor_subject, reason=None):
        rec = self.pos.get(po_id)
        if not rec or rec["company_id"] != cid:
            raise BffNotFoundError("not found")
        if action == "approve" and rec["requested_by"] == actor_subject:
            raise BffValidationError("Self-approval denied")
        rec["state"] = {"submit": "submitted", "approve": "approved", "cancel": "cancelled"}[action]
        return rec

    def list_grns(self, db, uid, cid, *, state=None, offset=0, limit=50):
        rows = [r for r in self.grns.values() if r["company_id"] == cid]
        return {"items": rows, "total": len(rows), "offset": offset, "limit": limit}

    def create_grn(self, db, uid, cid, *, actor_subject, grn_number, purchase_order_id, lines, notes=None):
        po = self.pos.get(purchase_order_id)
        if not po or po["company_id"] != cid:
            raise BffNotFoundError("PO not found")
        if po["state"] not in {"approved", "partially_received"}:
            raise BffValidationError("PO not approved")
        grn_lines = []
        for idx, ln in enumerate(lines):
            pol = next(l for l in po["lines"] if l["id"] == ln["po_line_id"])
            if ln["received_qty"] > pol["ordered_qty"] - pol["received_qty"]:
                raise BffValidationError("Exceeds remaining PO qty")
            grn_lines.append({"id": idx + 1, "po_line_id": pol["id"], "received_qty": ln["received_qty"], "returned_qty": 0.0})
        gid = len(self.grns) + 1
        rec = {"id": gid, "company_id": cid, "grn_number": grn_number, "purchase_order_id": po["id"], "state": "draft", "lines": grn_lines}
        self.grns[gid] = rec
        return rec

    def post_grn(self, db, uid, cid, *, grn_id, actor_subject):
        grn = self.grns.get(grn_id)
        if not grn or grn["company_id"] != cid:
            raise BffNotFoundError("GRN not found")
        if grn["state"] != "draft":
            raise BffValidationError("Duplicate GRN post denied")
        po = self.pos[grn["purchase_order_id"]]
        for gl in grn["lines"]:
            pol = next(l for l in po["lines"] if l["id"] == gl["po_line_id"])
            pol["received_qty"] += gl["received_qty"]
            self.stock += gl["received_qty"]
        po["state"] = "received" if all(l["received_qty"] >= l["ordered_qty"] for l in po["lines"]) else "partially_received"
        grn["state"] = "posted"
        return grn

    def list_purchase_returns(self, db, uid, cid, *, state=None, offset=0, limit=50):
        rows = [r for r in self.rets.values() if r["company_id"] == cid]
        return {"items": rows, "total": len(rows), "offset": offset, "limit": limit}

    def create_purchase_return(self, db, uid, cid, *, actor_subject, return_number, grn_id, lines, notes=None):
        grn = self.grns.get(grn_id)
        if not grn or grn["company_id"] != cid:
            raise BffNotFoundError("GRN not found")
        if grn["state"] != "posted":
            raise BffValidationError("GRN not posted")
        ret_lines = []
        for idx, ln in enumerate(lines):
            gl = next(l for l in grn["lines"] if l["id"] == ln["grn_line_id"])
            if ln["return_qty"] > gl["received_qty"] - gl["returned_qty"]:
                raise BffValidationError("Exceeds returnable qty")
            ret_lines.append({"id": idx + 1, "grn_line_id": gl["id"], "return_qty": ln["return_qty"], "reason": ln["reason"]})
        rid = len(self.rets) + 1
        rec = {"id": rid, "company_id": cid, "return_number": return_number, "grn_id": grn["id"], "state": "draft", "lines": ret_lines}
        self.rets[rid] = rec
        return rec

    def post_purchase_return(self, db, uid, cid, *, return_id, actor_subject):
        ret = self.rets.get(return_id)
        if not ret or ret["company_id"] != cid:
            raise BffNotFoundError("Return not found")
        if ret["state"] != "draft":
            raise BffValidationError("Already posted")
        grn = self.grns[ret["grn_id"]]
        for rl in ret["lines"]:
            gl = next(l for l in grn["lines"] if l["id"] == rl["grn_line_id"])
            gl["returned_qty"] += rl["return_qty"]
            self.stock -= rl["return_qty"]
        ret["state"] = "posted"
        return ret


def _login(client: TestClient, email: str) -> str:
    r = client.post("/api/v1/auth/login", json={"email": email, "password": "pw"})
    assert r.status_code == 200, r.text
    return r.json()["csrf_token"]


def test_phase3c2_end_to_end_procurement_and_rbac() -> None:
    tryton = _StubTryton()
    app = create_bff_app(control_plane=_StubCP(), tryton=tryton)
    client = TestClient(app)

    # Unauth -> 401
    assert client.get("/api/v1/inventory/procurement/requisitions").status_code == 401
    # CMS -> 403
    _login(client, "cms@test.invalid")
    assert client.get("/api/v1/inventory/procurement/requisitions").status_code == 403

    # Manager 1 creates & submits Requisition and PO
    csrf_m1 = _login(client, "m1@test.invalid")
    r_req = client.post(
        "/api/v1/inventory/procurement/requisitions",
        json={"req_number": "REQ-001", "warehouse_id": 1, "lines": [{"product_id": 5, "quantity": 10}]},
        headers={"X-CSRF-Token": csrf_m1},
    )
    assert r_req.status_code == 201
    req_id = r_req.json()["id"]
    assert client.post(f"/api/v1/inventory/procurement/requisitions/{req_id}/submit", headers={"X-CSRF-Token": csrf_m1}).status_code == 200
    # Self-approval denied
    assert client.post(f"/api/v1/inventory/procurement/requisitions/{req_id}/approve", headers={"X-CSRF-Token": csrf_m1}).status_code == 422

    r_po = client.post(
        "/api/v1/inventory/procurement/purchase-orders",
        json={"po_number": "PO-001", "supplier_id": 1, "warehouse_id": 1, "requisition_id": req_id, "lines": [{"product_id": 5, "quantity": 10}]},
        headers={"X-CSRF-Token": csrf_m1},
    )
    assert r_po.status_code == 201
    po_id = r_po.json()["id"]
    po_line_id = r_po.json()["lines"][0]["id"]
    assert client.post(f"/api/v1/inventory/procurement/purchase-orders/{po_id}/submit", headers={"X-CSRF-Token": csrf_m1}).status_code == 200
    assert client.post(f"/api/v1/inventory/procurement/purchase-orders/{po_id}/approve", headers={"X-CSRF-Token": csrf_m1}).status_code == 422

    # Manager 2 approves Req & PO
    csrf_m2 = _login(client, "m2@test.invalid")
    assert client.post(f"/api/v1/inventory/procurement/requisitions/{req_id}/approve", headers={"X-CSRF-Token": csrf_m2}).status_code == 200
    assert client.post(f"/api/v1/inventory/procurement/purchase-orders/{po_id}/approve", headers={"X-CSRF-Token": csrf_m2}).status_code == 200

    # Excess GRN rejected
    assert client.post(
        "/api/v1/inventory/procurement/grns",
        json={"grn_number": "GRN-BAD", "purchase_order_id": po_id, "lines": [{"po_line_id": po_line_id, "received_qty": 15}]},
        headers={"X-CSRF-Token": csrf_m2},
    ).status_code == 422

    # Partial receipt (6 of 10)
    r_g1 = client.post(
        "/api/v1/inventory/procurement/grns",
        json={"grn_number": "GRN-001", "purchase_order_id": po_id, "lines": [{"po_line_id": po_line_id, "received_qty": 6}]},
        headers={"X-CSRF-Token": csrf_m2},
    )
    assert r_g1.status_code == 201
    g1_id = r_g1.json()["id"]
    assert client.post(f"/api/v1/inventory/procurement/grns/{g1_id}/post", headers={"X-CSRF-Token": csrf_m2}).status_code == 200
    # Duplicate post denied
    assert client.post(f"/api/v1/inventory/procurement/grns/{g1_id}/post", headers={"X-CSRF-Token": csrf_m2}).status_code == 422
    assert tryton.pos[po_id]["state"] == "partially_received"
    assert tryton.stock == 6.0

    # Return exceeding received denied
    assert client.post(
        "/api/v1/inventory/procurement/returns",
        json={"return_number": "RET-BAD", "grn_id": g1_id, "lines": [{"grn_line_id": 1, "return_qty": 7, "reason": "Damaged"}]},
        headers={"X-CSRF-Token": csrf_m2},
    ).status_code == 422

    # Valid return of 2
    r_ret = client.post(
        "/api/v1/inventory/procurement/returns",
        json={"return_number": "RET-001", "grn_id": g1_id, "lines": [{"grn_line_id": 1, "return_qty": 2, "reason": "Damaged"}]},
        headers={"X-CSRF-Token": csrf_m2},
    )
    assert r_ret.status_code == 201
    assert client.post(f"/api/v1/inventory/procurement/returns/{r_ret.json()['id']}/post", headers={"X-CSRF-Token": csrf_m2}).status_code == 200
    assert tryton.stock == 4.0

    # Viewer read-only
    csrf_vwr = _login(client, "vwr@test.invalid")
    assert client.get("/api/v1/inventory/procurement/requisitions").status_code == 200
    assert client.get("/api/v1/inventory/procurement/purchase-orders").status_code == 200
    assert client.get("/api/v1/inventory/procurement/grns").status_code == 200
    assert client.get("/api/v1/inventory/procurement/returns").status_code == 200
    assert client.post(
        "/api/v1/inventory/procurement/requisitions",
        json={"req_number": "REQ-NO", "warehouse_id": 1, "lines": [{"product_id": 5, "quantity": 1}]},
        headers={"X-CSRF-Token": csrf_vwr},
    ).status_code == 403
