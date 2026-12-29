"""Tests for INQILAB-PREVIEW-MAINTENANCE-AUDIT-INTEGRATION-01."""

from __future__ import annotations

from pathlib import Path
from uuid import UUID

import pytest
from fastapi.testclient import TestClient

from erasyntech_bff.app import create_bff_app
from erasyntech_bff.tryton_adapter import BffNotFoundError

TENANT_A = UUID("00000000-0000-4000-8000-0000000000a1")


class _CP:
    def __init__(self):
        self._accounts = {
            "mgr@test.invalid": ("inqilab_manager", frozenset({TENANT_A}), TENANT_A, "mgr"),
            "vwr@test.invalid": ("inqilab_read_only", frozenset({TENANT_A}), TENANT_A, "vwr"),
            "cms@test.invalid": ("cms_author", frozenset({TENANT_A}), TENANT_A, "cms"),
        }
    def authenticate_account(self, email, password):
        r, tids, dtid, _ = self._accounts[email]
        return (email, email, r, tids, dtid, 1, frozenset({1}))
    def get_account_metadata(self, email):
        r, tids, dtid, _ = self._accounts[email]
        return (email, r, tids, dtid)
    def resolve_tenant_db(self, principal, tenant_id):
        return "test_db"
    def check_entitlement(self, tenant_id, module_code):
        return module_code == "MOD-21" and tenant_id == TENANT_A
    def is_healthy(self):
        return True


class _Tryton:
    def __init__(self):
        self.events = [
            {"id": 1, "company_id": 1, "asset_id": 4, "maintenance_id": 10, "event_type": "maintenance_created", "occurred_at": "2026-12-28T01:00:00+00:00"},
            {"id": 2, "company_id": 1, "asset_id": 4, "maintenance_id": 10, "event_type": "maintenance_approved", "occurred_at": "2026-12-28T01:01:00+00:00"},
            {"id": 3, "company_id": 1, "asset_id": 4, "maintenance_id": 10, "event_type": "maintenance_started", "occurred_at": "2026-12-28T01:02:00+00:00"},
            {"id": 4, "company_id": 1, "asset_id": 4, "maintenance_id": 10, "event_type": "maintenance_completed", "occurred_at": "2026-12-28T01:03:00+00:00"},
        ]
    def get_physical_asset(self, db_name, user_id, company_id, asset_id):
        if company_id != 1 or asset_id != 4:
            raise BffNotFoundError("not found")
        return {"id": 4, "company_id": 1}
    def list_asset_audit_events(self, db_name, user_id, *, company_id=None, asset_id=None, event_type=None, offset=0, limit=50):
        rows = [
            e for e in self.events
            if e["company_id"] == company_id and e["asset_id"] == asset_id
            and (not event_type or e["event_type"] == event_type)
        ]
        rows = sorted(rows, key=lambda x: (x["occurred_at"], x["id"]), reverse=True)
        return {"items": rows[offset : offset + limit], "total": len(rows), "offset": offset, "limit": limit}


def test_maintenance_audit_event_types_declared_and_append_only():
    import inqilab_asset.maintenance as maint_mod
    import inqilab_asset.assignment as asgn_mod
    from trytond.exceptions import UserError

    src = Path(maint_mod.__file__).read_text(encoding="utf-8")
    for ev in (
        "maintenance_created",
        "maintenance_approved",
        "maintenance_rejected",
        "maintenance_started",
        "maintenance_completed",
        "maintenance_cancelled",
    ):
        assert ev in src

    with pytest.raises(UserError, match="append-only"):
        asgn_mod.AssetAuditLog.write([], {})
    with pytest.raises(UserError, match="append-only"):
        asgn_mod.AssetAuditLog.delete([])


def test_maintenance_audit_api_ordering_rbac_and_isolation():
    app = create_bff_app(
        control_plane=_CP(),
        tryton=_Tryton(),
        environment="development",
        cookie_secure=False,
    )
    mgr = TestClient(app)
    assert mgr.post("/api/v1/auth/login", json={"email": "mgr@test.invalid", "password": "pw"}).status_code == 200
    r = mgr.get("/api/v1/assets/4/audit")
    assert r.status_code == 200
    assert [e["event_type"] for e in r.json()["items"]] == [
        "maintenance_completed",
        "maintenance_started",
        "maintenance_approved",
        "maintenance_created",
    ]
    assert mgr.get("/api/v1/assets/999/audit").status_code == 404

    vwr = TestClient(app)
    assert vwr.post("/api/v1/auth/login", json={"email": "vwr@test.invalid", "password": "pw"}).status_code == 200
    assert vwr.get("/api/v1/assets/4/audit").status_code == 200

    cms = TestClient(app)
    assert cms.post("/api/v1/auth/login", json={"email": "cms@test.invalid", "password": "pw"}).status_code == 200
    assert cms.get("/api/v1/assets/4/audit").status_code == 403
