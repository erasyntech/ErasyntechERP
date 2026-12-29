"""Tests for INQILAB-PHASE-3B-2-REORDER-ADJUSTMENT-AUDIT-01."""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace
from uuid import UUID

from fastapi.testclient import TestClient

from erasyntech_bff.app import create_bff_app
from erasyntech_bff.tryton_adapter import (
    BffNotFoundError,
    BffValidationError,
    TrytonAdapter,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
TENANT_A = UUID("00000000-0000-4000-8000-0000000000a1")


def test_stock_control_model_hygiene_and_append_only_audit() -> None:
    src = (
        REPO_ROOT / "tryton-modules" / "inqilab_asset" / "inqilab_asset" / "stock_control.py"
    ).read_text(encoding="utf-8")
    assert 'class StockReorderRule(' in src
    assert 'class StockAdjustmentRequest(' in src
    assert 'class InventoryAuditLog(' in src
    assert '__name__ = "inqilab.inventory.audit"' in src
    assert 'append-only and cannot be modified' in src
    assert 'append-only and cannot be deleted' in src

    adapter_src = (REPO_ROOT / "bff" / "erasyntech_bff" / "tryton_adapter.py").read_text(
        encoding="utf-8"
    )
    for fn in (
        "def list_reorder_rules(",
        "def create_reorder_rule(",
        "def update_reorder_rule(",
        "def get_low_stock_alerts(",
        "def list_adjustment_requests(",
        "def create_adjustment_request(",
        "def approve_adjustment_request(",
        "def reject_adjustment_request(",
        "def cancel_adjustment_request(",
        "def list_inventory_audit_events(",
    ):
        assert adapter_src.count(fn) == 1, f"{fn} count must be 1"


def test_reorder_rule_calculation_logic() -> None:
    rec = SimpleNamespace(
        id=1,
        company=SimpleNamespace(id=1),
        product=SimpleNamespace(id=5, code="PAP-1", rec_name="A4 Paper"),
        location=SimpleNamespace(id=2, rec_name="Main Store", type="storage"),
        min_qty=5.0,
        reorder_qty=10.0,
        target_qty=25.0,
        active=True,
    )
    # Above reorder threshold
    s_ok = TrytonAdapter._serialize_reorder_rule(rec, 15.0)
    assert s_ok["is_low_stock"] is False
    assert s_ok["reorder_required"] is False
    assert s_ok["suggested_reorder_qty"] == 0.0

    # At reorder threshold, above min
    s_re = TrytonAdapter._serialize_reorder_rule(rec, 10.0)
    assert s_re["is_low_stock"] is False
    assert s_re["reorder_required"] is True
    assert s_re["suggested_reorder_qty"] == 15.0

    # Below min stock
    s_low = TrytonAdapter._serialize_reorder_rule(rec, 3.0)
    assert s_low["is_low_stock"] is True
    assert s_low["reorder_required"] is True
    assert s_low["suggested_reorder_qty"] == 22.0


class _StubCP:
    def __init__(self) -> None:
        self._accounts = {
            "mgr1@test.invalid": ("inqilab_manager", frozenset({TENANT_A}), TENANT_A, 1),
            "mgr2@test.invalid": ("inqilab_manager", frozenset({TENANT_A}), TENANT_A, 1),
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
        self.rules: dict[int, dict] = {}
        self.requests: dict[int, dict] = {}
        self.audits: list[dict] = []
        self.on_hand = 10.0

    def list_reorder_rules(self, db, uid, cid, *, active_only=False, location_id=None, offset=0, limit=50):
        rows = [r for r in self.rules.values() if r["company_id"] == cid and (not active_only or r["active"])]
        return {"items": rows, "total": len(rows), "offset": offset, "limit": limit}

    def create_reorder_rule(self, db, uid, cid, *, actor_subject, product_id, location_id, min_qty, reorder_qty, target_qty):
        if reorder_qty < min_qty or (target_qty > 0 and target_qty < reorder_qty):
            raise BffValidationError("Invalid reorder thresholds")
        rid = len(self.rules) + 1
        rec = {
            "id": rid,
            "company_id": cid,
            "product": {"id": product_id, "name": "Paper"},
            "location": {"id": location_id, "name": "Main Store"},
            "min_qty": min_qty,
            "reorder_qty": reorder_qty,
            "target_qty": target_qty,
            "on_hand": self.on_hand,
            "is_low_stock": self.on_hand <= min_qty,
            "reorder_required": self.on_hand <= reorder_qty,
            "suggested_reorder_qty": max(0.0, target_qty - self.on_hand) if self.on_hand <= reorder_qty else 0.0,
            "active": True,
        }
        self.rules[rid] = rec
        self.audits.append({"id": len(self.audits) + 1, "company_id": cid, "entity_type": "reorder_rule", "entity_id": rid, "event_type": "reorder_rule_created", "actor": actor_subject})
        return rec

    def update_reorder_rule(self, db, uid, cid, rule_id, *, actor_subject, min_qty=None, reorder_qty=None, target_qty=None, active=None):
        rec = self.rules.get(rule_id)
        if not rec or rec["company_id"] != cid:
            raise BffNotFoundError("Reorder rule not found in active company")
        if active is not None:
            rec["active"] = active
        self.audits.append({"id": len(self.audits) + 1, "company_id": cid, "entity_type": "reorder_rule", "entity_id": rule_id, "event_type": "reorder_rule_updated", "actor": actor_subject})
        return rec

    def get_low_stock_alerts(self, db, uid, cid, *, location_id=None):
        alerts = [r for r in self.rules.values() if r["company_id"] == cid and r["active"] and (r["is_low_stock"] or r["reorder_required"])]
        return {"items": alerts, "total": len(alerts), "low_stock_count": sum(1 for a in alerts if a["is_low_stock"]), "reorder_required_count": sum(1 for a in alerts if a["reorder_required"])}

    def list_adjustment_requests(self, db, uid, cid, *, state=None, offset=0, limit=50):
        rows = [r for r in self.requests.values() if r["company_id"] == cid and (not state or r["state"] == state)]
        return {"items": rows, "total": len(rows), "offset": offset, "limit": limit}

    def create_adjustment_request(self, db, uid, cid, *, actor_subject, location_id, product_id, adjustment_qty, reason_code, notes=None):
        if abs(adjustment_qty) < 1e-9:
            raise BffValidationError("Delta must be non-zero")
        if self.on_hand + adjustment_qty < 0:
            raise BffValidationError("Resulting stock would be negative")
        rid = len(self.requests) + 1
        rec = {
            "id": rid,
            "company_id": cid,
            "location": {"id": location_id, "name": "Main Store"},
            "product": {"id": product_id, "name": "Paper"},
            "adjustment_qty": adjustment_qty,
            "expected_on_hand": self.on_hand,
            "resulting_qty": self.on_hand + adjustment_qty,
            "reason_code": reason_code,
            "notes": notes,
            "requested_by": actor_subject,
            "approved_by": None,
            "state": "pending",
        }
        self.requests[rid] = rec
        self.audits.append({"id": len(self.audits) + 1, "company_id": cid, "entity_type": "adjustment_request", "entity_id": rid, "event_type": "adjustment_requested", "actor": actor_subject})
        return rec

    def approve_adjustment_request(self, db, uid, cid, request_id, *, actor_subject, enforce_maker_checker=True):
        rec = self.requests.get(request_id)
        if not rec or rec["company_id"] != cid:
            raise BffNotFoundError("Adjustment request not found in active company")
        if rec["state"] != "pending":
            raise BffValidationError("Not pending")
        if enforce_maker_checker and rec["requested_by"] == actor_subject:
            raise BffValidationError("Requester cannot self-approve")
        rec["state"] = "approved"
        rec["approved_by"] = actor_subject
        self.on_hand += rec["adjustment_qty"]
        self.audits.append({"id": len(self.audits) + 1, "company_id": cid, "entity_type": "adjustment_request", "entity_id": request_id, "event_type": "adjustment_approved", "actor": actor_subject})
        return rec

    def reject_adjustment_request(self, db, uid, cid, request_id, *, actor_subject, reason=None):
        rec = self.requests.get(request_id)
        if not rec or rec["company_id"] != cid:
            raise BffNotFoundError("Adjustment request not found in active company")
        if rec["state"] != "pending":
            raise BffValidationError("Not pending")
        rec["state"] = "rejected"
        rec["approved_by"] = actor_subject
        rec["rejection_reason"] = reason
        return rec

    def cancel_adjustment_request(self, db, uid, cid, request_id, *, actor_subject, reason=None):
        rec = self.requests.get(request_id)
        if not rec or rec["company_id"] != cid:
            raise BffNotFoundError("Adjustment request not found in active company")
        if rec["state"] != "pending":
            raise BffValidationError("Not pending")
        rec["state"] = "cancelled"
        return rec

    def list_inventory_audit_events(self, db, uid, cid, *, entity_type=None, event_type=None, offset=0, limit=50):
        rows = [a for a in self.audits if a["company_id"] == cid]
        return {"items": rows, "total": len(rows), "offset": offset, "limit": limit}


def _login(client: TestClient, email: str) -> str:
    r = client.post("/api/v1/auth/login", json={"email": email, "password": "pw"})
    assert r.status_code == 200, r.text
    return r.json()["csrf_token"]


def test_phase3b2_rbac_maker_checker_alerts_and_audit() -> None:
    tryton = _StubTryton()
    app = create_bff_app(control_plane=_StubCP(), tryton=tryton)
    client = TestClient(app)

    # Unauthenticated denied (401)
    assert client.get("/api/v1/inventory/reorder-rules").status_code == 401
    assert client.get("/api/v1/inventory/alerts/low-stock").status_code == 401
    assert client.get("/api/v1/inventory/adjustments").status_code == 401
    assert client.get("/api/v1/inventory/audit").status_code == 401

    # CMS Author denied (403)
    _login(client, "cms@test.invalid")
    assert client.get("/api/v1/inventory/reorder-rules").status_code == 403
    assert client.get("/api/v1/inventory/audit").status_code == 403

    # Viewer read allowed on rules/alerts/adjustments, denied on writes/approvals/audit
    csrf_vwr = _login(client, "vwr@test.invalid")
    assert client.get("/api/v1/inventory/reorder-rules").status_code == 200
    assert client.get("/api/v1/inventory/alerts/low-stock").status_code == 200
    assert client.get("/api/v1/inventory/adjustments").status_code == 200
    assert client.get("/api/v1/inventory/audit").status_code == 403
    assert (
        client.post(
            "/api/v1/inventory/reorder-rules",
            json={"product_id": 5, "location_id": 2, "min_qty": 5, "reorder_qty": 12, "target_qty": 25},
            headers={"X-CSRF-Token": csrf_vwr},
        ).status_code
        == 403
    )

    # Manager 1 creates rule & adjustment request
    csrf_m1 = _login(client, "mgr1@test.invalid")
    # Invalid threshold rejected
    assert (
        client.post(
            "/api/v1/inventory/reorder-rules",
            json={"product_id": 5, "location_id": 2, "min_qty": 15, "reorder_qty": 10, "target_qty": 25},
            headers={"X-CSRF-Token": csrf_m1},
        ).status_code
        == 422
    )
    r_rule = client.post(
        "/api/v1/inventory/reorder-rules",
        json={"product_id": 5, "location_id": 2, "min_qty": 5, "reorder_qty": 12, "target_qty": 25},
        headers={"X-CSRF-Token": csrf_m1},
    )
    assert r_rule.status_code == 201
    assert r_rule.json()["reorder_required"] is True
    assert r_rule.json()["suggested_reorder_qty"] == 15.0

    r_alerts = client.get("/api/v1/inventory/alerts/low-stock")
    assert r_alerts.status_code == 200
    assert r_alerts.json()["reorder_required_count"] == 1

    # Negative stock adjustment rejected (422)
    assert (
        client.post(
            "/api/v1/inventory/adjustments",
            json={"location_id": 2, "product_id": 5, "adjustment_qty": -20, "reason_code": "loss"},
            headers={"X-CSRF-Token": csrf_m1},
        ).status_code
        == 422
    )
    # Zero delta rejected (422)
    assert (
        client.post(
            "/api/v1/inventory/adjustments",
            json={"location_id": 2, "product_id": 5, "adjustment_qty": 0, "reason_code": "correction"},
            headers={"X-CSRF-Token": csrf_m1},
        ).status_code
        == 422
    )

    r_adj = client.post(
        "/api/v1/inventory/adjustments",
        json={"location_id": 2, "product_id": 5, "adjustment_qty": -3, "reason_code": "damage"},
        headers={"X-CSRF-Token": csrf_m1},
    )
    assert r_adj.status_code == 201
    adj_id = r_adj.json()["id"]

    # Self-approval prevented (422)
    assert (
        client.post(
            f"/api/v1/inventory/adjustments/{adj_id}/approve",
            headers={"X-CSRF-Token": csrf_m1},
        ).status_code
        == 422
    )

    # Manager 2 approves (maker-checker satisfied)
    csrf_m2 = _login(client, "mgr2@test.invalid")
    r_app = client.post(
        f"/api/v1/inventory/adjustments/{adj_id}/approve",
        headers={"X-CSRF-Token": csrf_m2},
    )
    assert r_app.status_code == 200
    assert r_app.json()["state"] == "approved"
    assert tryton.on_hand == 7.0

    # Terminal immutability: cannot re-approve or reject
    assert (
        client.post(
            f"/api/v1/inventory/adjustments/{adj_id}/approve",
            headers={"X-CSRF-Token": csrf_m2},
        ).status_code
        == 422
    )
    assert (
        client.post(
            f"/api/v1/inventory/adjustments/{adj_id}/reject",
            json={"reason": "Too late"},
            headers={"X-CSRF-Token": csrf_m2},
        ).status_code
        == 422
    )

    # Reject and cancel flows
    r_adj2 = client.post(
        "/api/v1/inventory/adjustments",
        json={"location_id": 2, "product_id": 5, "adjustment_qty": 2, "reason_code": "found"},
        headers={"X-CSRF-Token": csrf_m2},
    )
    assert r_adj2.status_code == 201, r_adj2.text
    assert client.post(
        f"/api/v1/inventory/adjustments/{r_adj2.json()['id']}/reject",
        json={"reason": "Recount needed"},
        headers={"X-CSRF-Token": csrf_m2},
    ).status_code == 200

    r_adj3 = client.post(
        "/api/v1/inventory/adjustments",
        json={"location_id": 2, "product_id": 5, "adjustment_qty": 1, "reason_code": "correction"},
        headers={"X-CSRF-Token": csrf_m2},
    )
    assert client.post(
        f"/api/v1/inventory/adjustments/{r_adj3.json()['id']}/cancel",
        json={"reason": "Duplicate"},
        headers={"X-CSRF-Token": csrf_m2},
    ).status_code == 200

    # Deactivate reorder rule
    assert (
        client.patch(
            f"/api/v1/inventory/reorder-rules/{r_rule.json()['id']}",
            json={"active": False},
            headers={"X-CSRF-Token": csrf_m2},
        ).status_code
        == 200
    )
    assert client.get("/api/v1/inventory/alerts/low-stock").json()["total"] == 0

    # Audit log readable by manager
    r_aud = client.get("/api/v1/inventory/audit")
    assert r_aud.status_code == 200
    assert r_aud.json()["total"] >= 4
