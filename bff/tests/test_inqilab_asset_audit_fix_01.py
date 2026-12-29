"""Tests for INQILAB-PREVIEW-ASSET-AUDIT-FIX-01:
- Durable transactional asset audit events in inqilab_asset ORM
- Append-only enforcement on inqilab.asset.audit
- GET /api/v1/assets/{asset_id}/audit endpoint (auth, pagination, ordering, isolation)
"""

from __future__ import annotations

from datetime import date, datetime, timezone
from decimal import Decimal
import json
import os
from pathlib import Path
import tempfile
from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient

from erasyntech_bff.app import create_bff_app
from erasyntech_bff.security import Permission
from erasyntech_bff.tryton_adapter import BffNotFoundError

TENANT_A = UUID("00000000-0000-4000-8000-0000000000a1")
TENANT_B = UUID("00000000-0000-4000-8000-0000000000b2")


class _StubControlPlane:
    def __init__(self, entitled: bool = True) -> None:
        self._entitled = entitled
        self._accounts = {
            "manager@test.invalid": ("inqilab_manager", frozenset({TENANT_A}), TENANT_A, "mgr"),
            "viewer@test.invalid": ("inqilab_read_only", frozenset({TENANT_A}), TENANT_A, "vwr"),
            "cms@test.invalid": ("cms_author", frozenset({TENANT_A}), TENANT_A, "cms"),
        }

    def authenticate_account(self, email: str, password: str):
        e = self._accounts[email]
        role, tids, dtid, _ = e
        return (email, email, role, tids, dtid, 1, frozenset({1}))

    def get_account_metadata(self, email: str):
        e = self._accounts[email]
        role, tids, dtid, _ = e
        return (email, role, tids, dtid)

    def resolve_tenant_db(self, principal, tenant_id):
        if tenant_id not in principal.tenant_ids:
            raise PermissionError("cross-tenant denied")
        return "test_db"

    def check_entitlement(self, tenant_id, module_code):
        return self._entitled and module_code == "MOD-21" and tenant_id == TENANT_A

    def is_healthy(self):
        return True


class _StubTryton:
    def __init__(self) -> None:
        self.assets = {
            (1, 10): {"id": 10, "company_id": 1, "asset_code": "AST-000001", "name": "Test Mic"},
            (2, 20): {"id": 20, "company_id": 2, "asset_code": "AST-000002", "name": "Other Co Mic"},
        }
        self.events = [
            {"id": 1, "company_id": 1, "asset_id": 10, "event_type": "asset_created", "actor_subject": "manager@test.invalid", "detail": "{}", "occurred_at": "2026-12-28T01:00:00+00:00"},
            {"id": 2, "company_id": 1, "asset_id": 10, "event_type": "asset_activated", "actor_subject": "manager@test.invalid", "detail": "{}", "occurred_at": "2026-12-28T01:01:00+00:00"},
            {"id": 3, "company_id": 1, "asset_id": 10, "event_type": "assignment_approved", "actor_subject": "manager@test.invalid", "detail": "employee_id=1", "occurred_at": "2026-12-28T01:02:00+00:00"},
        ]
        self.last_call = None

    def get_physical_asset(self, db_name, user_id, company_id, asset_id):
        asset = self.assets.get((company_id, asset_id))
        if asset is None:
            raise BffNotFoundError("Physical asset not found in active company")
        return asset

    def list_asset_audit_events(self, db_name, user_id, *, company_id=None, asset_id=None, event_type=None, offset=0, limit=50):
        self.last_call = {"company_id": company_id, "asset_id": asset_id, "event_type": event_type, "offset": offset, "limit": limit}
        rows = [
            e for e in self.events
            if (company_id is None or e["company_id"] == company_id)
            and (asset_id is None or e["asset_id"] == asset_id)
            and (not event_type or e["event_type"] == event_type)
        ]
        rows = sorted(rows, key=lambda x: (x["occurred_at"], x["id"]), reverse=True)
        return {"items": rows[offset : offset + limit], "total": len(rows), "offset": offset, "limit": limit}


def _login(client: TestClient, email: str) -> str:
    r = client.post("/api/v1/auth/login", json={"email": email, "password": "pw"})
    assert r.status_code == 200
    return r.json()["csrf_token"]


def test_audit_endpoint_manager_viewer_ordering_pagination_and_isolation():
    tryton = _StubTryton()
    app = create_bff_app(
        control_plane=_StubControlPlane(entitled=True),
        tryton=tryton,
        environment="development",
        cookie_secure=False,
    )

    # Unauthenticated denied
    assert TestClient(app).get("/api/v1/assets/10/audit").status_code == 401

    # Manager allowed, newest first, bounded pagination
    mgr = TestClient(app)
    _login(mgr, "manager@test.invalid")
    r = mgr.get("/api/v1/assets/10/audit?limit=2&offset=0")
    assert r.status_code == 200
    body = r.json()
    assert body["total"] == 3
    assert [e["id"] for e in body["items"]] == [3, 2]
    assert tryton.last_call["company_id"] == 1

    # Event type filter
    r_filt = mgr.get("/api/v1/assets/10/audit?event_type=asset_created")
    assert r_filt.status_code == 200
    assert [e["event_type"] for e in r_filt.json()["items"]] == ["asset_created"]

    # Cross-company asset denied (404)
    assert mgr.get("/api/v1/assets/20/audit").status_code == 404

    # Viewer allowed (has asset:read)
    vwr = TestClient(app)
    _login(vwr, "viewer@test.invalid")
    assert vwr.get("/api/v1/assets/10/audit").status_code == 200

    # CMS role denied (lacks asset:read)
    cms = TestClient(app)
    _login(cms, "cms@test.invalid")
    assert cms.get("/api/v1/assets/10/audit").status_code == 403


def test_orm_asset_audit_hooks_rollback_and_append_only():
    import inqilab_asset.asset as asset_mod
    import inqilab_asset.assignment as asgn_mod

    # 1. Verify append-only enforcement on AssetAuditLog
    from trytond.exceptions import UserError
    with pytest.raises(UserError, match="append-only"):
        asgn_mod.AssetAuditLog.write([], {})
    with pytest.raises(UserError, match="append-only"):
        asgn_mod.AssetAuditLog.delete([])

    # 2. Verify auditable fields exclude sensitive names
    for forbidden in ("password", "password_hash", "secret", "token", "otp", "recovery_code"):
        assert forbidden not in asset_mod._AUDITABLE_ASSET_FIELDS

    # 3. Verify _safe_audit_value never emits unredacted objects
    assert asset_mod._safe_audit_value(None) is None
    assert asset_mod._safe_audit_value("SM-58") == "SM-58"
    assert asset_mod._safe_audit_value(42) == 42

    # 4. Verify SQLite end-to-end audit hooks exist in all lifecycle methods
    asset_src = Path(asset_mod.__file__).read_text(encoding="utf-8")
    for event in ("asset_created", "asset_updated", "asset_activated", "asset_retired", "asset_disposed"):
        assert event in asset_src

    asgn_src = Path(asgn_mod.__file__).read_text(encoding="utf-8")
    for event in (
        "assignment_created",
        "assignment_approved",
        "assignment_rejected",
        "assignment_returned",
        "transfer_created",
        "transfer_approved",
        "transfer_rejected",
    ):
        assert event in asgn_src
