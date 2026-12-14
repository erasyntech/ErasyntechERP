"""Focused regression tests for /api/v1/auth/me and Inqilab least-privilege access."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any
from uuid import UUID, uuid4

from fastapi import HTTPException
from fastapi.testclient import TestClient

from erasyntech_bff.app import (
    ControlPlaneBackend,
    TenantAccessDenied,
    create_bff_app,
)
from erasyntech_bff.security import (
    ROLE_PERMISSIONS,
    ServerSessionStore,
    Permission,
    SessionRecord,
)
from erasyntech_bff.tryton_adapter import TrytonAdapter


class _StubControlPlane(ControlPlaneBackend):
    def __init__(self, tenant_id: UUID) -> None:
        self._tenant_id = tenant_id

    def authenticate_account(
        self, email: str, password: str
    ) -> tuple[str, str, str, frozenset[UUID], UUID, int, frozenset[int]]:
        raise PermissionError("Not used")

    def resolve_tenant_db(
        self, principal: Any, tenant_id: UUID
    ) -> str:
        if tenant_id not in principal.tenant_ids:
            raise TenantAccessDenied("Tenant access denied")
        return "erasyntech_dev"

    def check_entitlement(self, tenant_id: UUID, module_code: str) -> bool:
        return module_code in {"inventory", "MOD-04"}

    def is_healthy(self) -> bool:
        return True


class _StubTryton(TrytonAdapter):
    def __init__(self) -> None:
        super().__init__(Path("/tmp/nonexistent-trytond.conf"))

    def list_products(self, *, database_name: str, company_id: int, offset: int, limit: int):
        return {"items": [], "total": 0, "offset": offset, "limit": limit}

    def list_warehouses(self, *, database_name: str, company_id: int, offset: int, limit: int):
        return {"items": [], "total": 0, "offset": offset, "limit": limit}

    def list_assets(
        self, *, database_name: str, company_id: int, offset: int, limit: int, **kwargs
    ):
        return {"items": [], "total": 0, "offset": offset, "limit": limit}

    def list_asset_assignments(
        self, *, database_name: str, company_id: int, offset: int, limit: int, **kwargs
    ):
        return {"items": [], "total": 0, "offset": offset, "limit": limit}

    def list_asset_maintenance(
        self, *, database_name: str, company_id: int, offset: int, limit: int, **kwargs
    ):
        return {"items": [], "total": 0, "offset": offset, "limit": limit}


def _make_app_and_sessions():
    tenant_id = uuid4()
    sessions = ServerSessionStore()
    app = create_bff_app(
        control_plane=_StubControlPlane(tenant_id),
        tryton=_StubTryton(),
        session_store=sessions,
    )
    return app, sessions, tenant_id


def _create_session(sessions: ServerSessionStore, tenant_id: UUID, role: str) -> SessionRecord:
    return sessions.create(
        subject=f"{role}@erasyntech.local",
        display_name=role,
        role_name=role,
        permissions=ROLE_PERMISSIONS.get(role, frozenset()),
        tenant_id=tenant_id,
        tenant_ids=frozenset({tenant_id}),
        company_id=98,
        allowed_company_ids=frozenset({98}),
        tryton_user_id=1,
    )


def test_auth_me_allows_cms_editor_and_blocks_erp_inqilab() -> None:
    app, sessions, tenant_id = _make_app_and_sessions()
    session = _create_session(sessions, tenant_id, "cms_editor")
    client = TestClient(app)
    client.cookies.set("erasyntech_session", session.session_id)

    me_res = client.get("/api/v1/auth/me")
    assert me_res.status_code == 200
    body = me_res.json()
    assert body["authenticated"] is True
    assert body["user"]["role"] == "cms_editor"
    assert body["user"]["permissions"] == []

    # cms_editor remains blocked from ERP and Inqilab endpoints
    assert client.get("/api/v1/dashboard/summary").status_code == 403
    assert client.get("/api/v1/assets/reports/availability").status_code == 403


def test_auth_me_rejects_unauthenticated_and_expired_sessions() -> None:
    app, sessions, tenant_id = _make_app_and_sessions()
    client = TestClient(app)

    assert client.get("/api/v1/auth/me").status_code == 401

    session = _create_session(sessions, tenant_id, "cms_editor")
    session.expires_at = datetime.now(timezone.utc) - timedelta(seconds=5)
    client.cookies.set("erasyntech_session", session.session_id)
    assert client.get("/api/v1/auth/me").status_code == 401


def test_inqilab_viewer_read_only_and_tenant_isolation() -> None:
    app, sessions, tenant_id = _make_app_and_sessions()
    assert ROLE_PERMISSIONS.get("cms_editor", frozenset()) == frozenset()
    assert ROLE_PERMISSIONS["inqilab_read_only"] == frozenset(
        {Permission.ASSET_READ, Permission.INVENTORY_READ}
    )

    session = _create_session(sessions, tenant_id, "inqilab_read_only")
    client = TestClient(app)
    client.cookies.set("erasyntech_session", session.session_id)
    client.cookies.set("erasyntech_csrf", session.csrf_token)

    me_res = client.get("/api/v1/auth/me")
    assert me_res.status_code == 200
    assert sorted(me_res.json()["user"]["permissions"]) == [
        "asset:read",
        "inventory:read",
    ]

    assert client.get("/api/v1/assets/reports/availability").status_code not in (401, 403)

    # Write, assignment, maintenance, attachment, and accounting operations remain forbidden
    csrf_headers = {"X-CSRF-Token": session.csrf_token}
    assert (
        client.post(
            "/api/v1/assets/1/assignments",
            json={"assignee_id": 1},
            headers=csrf_headers,
        ).status_code
        == 403
    )
    assert (
        client.post(
            "/api/v1/assets/1/maintenance",
            json={"description": "check"},
            headers=csrf_headers,
        ).status_code
        == 403
    )
    assert (
        client.post(
            "/api/v1/assets/1/attachments",
            files={"file": ("test.txt", b"hello", "text/plain")},
            headers=csrf_headers,
        ).status_code
        == 403
    )
    assert client.get("/api/v1/accounting/invoices").status_code == 403

    # Cross-tenant isolation remains enforced
    session.tenant_ids = frozenset()
    iso_res = client.get("/api/v1/assets/reports/availability")
    assert iso_res.status_code == 403
