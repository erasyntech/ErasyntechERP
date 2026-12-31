"""Security & authorization tests for Inqilab Manager-Controlled User & Access Management."""

from __future__ import annotations

from uuid import uuid4

from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient

from erasyntech_bff.security import (
    ROLE_PERMISSIONS,
    ServerSessionStore,
    SessionRecord,
)
from erasyntech_bff.user_access_routes import (
    InMemoryUserAccessRepository,
    create_user_access_router,
)


def _make_env(
    *,
    role: str = "inqilab_manager",
    mfa_required: bool = True,
    mfa_verified: bool = True,
    subject: str = "mgr1@inqilab.test",
    tenant_id=None,
    company_id: int = 1,
    repo=None,
    sessions=None,
):
    tid = tenant_id or uuid4()
    store = sessions or ServerSessionStore()
    session = store.create(
        subject=subject,
        display_name=subject,
        role_name=role,
        permissions=ROLE_PERMISSIONS.get(role, frozenset()),
        tenant_id=tid,
        tenant_ids=frozenset({tid}),
        company_id=company_id,
        allowed_company_ids=frozenset({company_id}),
        tryton_user_id=5,
        mfa_required=mfa_required,
        mfa_verified=mfa_verified,
    )
    repository = repo or InMemoryUserAccessRepository()

    def _require_session() -> SessionRecord:
        live = store.get(session.session_id)
        if live is None:
            raise HTTPException(status_code=401, detail="Authentication required")
        return live

    app = FastAPI()
    app.include_router(
        create_user_access_router(
            repository=repository,
            sessions=store,
            require_authenticated_session=_require_session,
        )
    )
    return app, TestClient(app), session, repository, store, tid


def test_manager_can_create_staff_and_manager_with_mfa_and_audit() -> None:
    _, client, sess, repo, _, _ = _make_env(mfa_verified=True)
    headers = {"X-CSRF-Token": sess.csrf_token}

    # Meta returns only approved role templates (never super_admin or cms_*)
    meta = client.get("/api/v1/inqilab/access/meta")
    assert meta.status_code == 200
    role_ids = {r["id"] for r in meta.json()["role_templates"]}
    assert role_ids == {"inqilab_manager", "inqilab_read_only"}

    # Create staff viewer
    r1 = client.post(
        "/api/v1/inqilab/access/users",
        json={
            "email": "viewer1@inqilab.test",
            "display_name": "Viewer One",
            "tryton_login": "inqilab.viewer1",
            "role_template": "inqilab_read_only",
            "granted_permissions": ["asset:read", "inventory:read"],
        },
        headers=headers,
    )
    assert r1.status_code == 201
    body1 = r1.json()
    assert body1["tryton_group"] == "Inqilab Read-Only"
    assert "invite_token_hash" not in body1
    assert "password" not in body1

    # Create additional manager (MFA verified)
    r2 = client.post(
        "/api/v1/inqilab/access/users",
        json={
            "email": "mgr2@inqilab.test",
            "display_name": "Manager Two",
            "tryton_login": "inqilab.mgr2",
            "role_template": "inqilab_manager",
            "granted_permissions": ["asset:read", "asset:write", "inqilab:access:manage"],
        },
        headers=headers,
    )
    assert r2.status_code == 201
    assert r2.json()["tryton_group"] == "Inqilab Asset Manager"

    # Audit log captures both events
    audit = client.get("/api/v1/inqilab/access/audit")
    assert audit.status_code == 200
    events = [e["event_type"] for e in audit.json()["items"]]
    assert "inqilab_manager_created" in events
    assert "inqilab_user_created" in events


def test_security_gates_block_escalation_missing_mfa_csrf_and_unauthorized_roles() -> None:
    _, client, sess, _, _, _ = _make_env(mfa_verified=True)
    headers = {"X-CSRF-Token": sess.csrf_token}

    # Missing CSRF rejected
    assert (
        client.post(
            "/api/v1/inqilab/access/users",
            json={
                "email": "x@inqilab.test",
                "display_name": "X",
                "tryton_login": "x",
                "role_template": "inqilab_read_only",
            },
        ).status_code
        == 403
    )

    # Cannot create super_admin or platform/cms roles
    for forbidden_role in ("super_admin", "tenant_admin", "platform_operator", "cms_author"):
        res = client.post(
            "/api/v1/inqilab/access/users",
            json={
                "email": f"{forbidden_role}@inqilab.test",
                "display_name": forbidden_role,
                "tryton_login": forbidden_role,
                "role_template": forbidden_role,
            },
            headers=headers,
        )
        assert res.status_code == 403

    # Cannot grant permission outside allowlist
    res_perm = client.post(
        "/api/v1/inqilab/access/users",
        json={
            "email": "badperm@inqilab.test",
            "display_name": "Bad Perm",
            "tryton_login": "badperm",
            "role_template": "inqilab_read_only",
            "granted_permissions": ["platform:audit:read"],
        },
        headers=headers,
    )
    assert res_perm.status_code == 403

    # Missing MFA step-up blocks Manager creation
    _, nomfa_client, nomfa_sess, _, _, _ = _make_env(mfa_required=True, mfa_verified=False)
    res_nomfa = nomfa_client.post(
        "/api/v1/inqilab/access/users",
        json={
            "email": "mgr_nomfa@inqilab.test",
            "display_name": "No MFA",
            "tryton_login": "nomfa",
            "role_template": "inqilab_manager",
        },
        headers={"X-CSRF-Token": nomfa_sess.csrf_token},
    )
    assert res_nomfa.status_code == 403

    # Viewer and CMS roles cannot access management endpoints
    for role in ("inqilab_read_only", "cms_author"):
        _, denied_client, _, _, _, _ = _make_env(role=role)
        assert denied_client.get("/api/v1/inqilab/access/users").status_code == 403


def test_suspend_revokes_session_and_protects_final_active_manager() -> None:
    store = ServerSessionStore()
    repo = InMemoryUserAccessRepository()
    tid = uuid4()

    _, client, sess, _, _, _ = _make_env(
        subject="mgr1@inqilab.test", tenant_id=tid, company_id=1, repo=repo, sessions=store
    )
    headers = {"X-CSRF-Token": sess.csrf_token}

    # Seed sole active manager into directory
    repo.create_user(
        tenant_id=tid,
        company_id=1,
        email="mgr1@inqilab.test",
        display_name="Manager One",
        tryton_login="inqilab.manager",
        role_template="inqilab_manager",
        granted_permissions=["inqilab:access:manage"],
        invite_token_hash="hash1",
        invite_expires_at=sess.expires_at,
        created_by="system",
    )
    repo.set_user_status(tenant_id=tid, company_id=1, email="mgr1@inqilab.test", status="active")

    # Cannot suspend self
    assert client.post("/api/v1/inqilab/access/users/mgr1@inqilab.test/suspend", headers=headers).status_code == 403

    # Cannot demote self
    assert (
        client.patch(
            "/api/v1/inqilab/access/users/mgr1@inqilab.test",
            json={"role_template": "inqilab_read_only"},
            headers=headers,
        ).status_code
        == 403
    )

    # Create a staff user with an active session and suspend them -> session revoked
    client.post(
        "/api/v1/inqilab/access/users",
        json={
            "email": "staff@inqilab.test",
            "display_name": "Staff User",
            "tryton_login": "inqilab.staff",
            "role_template": "inqilab_read_only",
            "granted_permissions": ["asset:read"],
        },
        headers=headers,
    )
    staff_sess = store.create(
        subject="staff@inqilab.test",
        display_name="Staff User",
        role_name="inqilab_read_only",
        permissions=ROLE_PERMISSIONS["inqilab_read_only"],
        tenant_id=tid,
        tenant_ids=frozenset({tid}),
        company_id=1,
        allowed_company_ids=frozenset({1}),
        tryton_user_id=9,
        mfa_required=False,
        mfa_verified=True,
    )
    assert store.get(staff_sess.session_id) is not None
    susp = client.post("/api/v1/inqilab/access/users/staff@inqilab.test/suspend", headers=headers)
    assert susp.status_code == 200
    assert susp.json()["status"] == "suspended"
    assert store.get(staff_sess.session_id) is None

    # Reactivate succeeds
    reac = client.post("/api/v1/inqilab/access/users/staff@inqilab.test/reactivate", headers=headers)
    assert reac.status_code == 200
    assert reac.json()["status"] == "active"


def test_invitation_accept_expiry_replay_and_duplicate_user() -> None:
    import hashlib
    from datetime import datetime, timedelta, timezone

    _, client, sess, repo, _, tid = _make_env(mfa_verified=True)
    headers = {"X-CSRF-Token": sess.csrf_token}

    # Create duplicate user rejected with 409
    payload = {
        "email": "dup@inqilab.test",
        "display_name": "Dup User",
        "tryton_login": "inqilab.dup",
        "role_template": "inqilab_read_only",
        "granted_permissions": ["asset:read"],
    }
    assert client.post("/api/v1/inqilab/access/users", json=payload, headers=headers).status_code == 201
    assert client.post("/api/v1/inqilab/access/users", json=payload, headers=headers).status_code == 409

    # Valid invitation token works once, replay fails (404), weak password fails (422)
    raw_token = "valid-invite-token-1234567890"
    repo.create_user(
        tenant_id=tid,
        company_id=1,
        email="invitee@inqilab.test",
        display_name="Invitee",
        tryton_login="inqilab.invitee",
        role_template="inqilab_read_only",
        granted_permissions=["asset:read"],
        invite_token_hash=hashlib.sha256(raw_token.encode("utf-8")).hexdigest(),
        invite_expires_at=datetime.now(timezone.utc) + timedelta(hours=1),
        created_by="mgr1@inqilab.test",
    )
    assert (
        client.post(
            "/api/v1/inqilab/access/invitations/accept",
            json={"token": raw_token, "password": "short"},
        ).status_code
        == 422
    )
    ok = client.post(
        "/api/v1/inqilab/access/invitations/accept",
        json={"token": raw_token, "password": "StrongPassword!123"},
    )
    assert ok.status_code == 200
    assert ok.json()["status"] == "active"
    assert "StrongPassword!123" not in str(ok.json())
    assert "invite_token_hash" not in ok.json()
    assert (
        client.post(
            "/api/v1/inqilab/access/invitations/accept",
            json={"token": raw_token, "password": "StrongPassword!123"},
        ).status_code
        == 404
    )

    # Expired invitation rejected (410)
    expired_token = "expired-invite-token-1234567890"
    repo.create_user(
        tenant_id=tid,
        company_id=1,
        email="expired@inqilab.test",
        display_name="Expired",
        tryton_login="inqilab.expired",
        role_template="inqilab_read_only",
        granted_permissions=["asset:read"],
        invite_token_hash=hashlib.sha256(expired_token.encode("utf-8")).hexdigest(),
        invite_expires_at=datetime.now(timezone.utc) - timedelta(minutes=5),
        created_by="mgr1@inqilab.test",
    )
    assert (
        client.post(
            "/api/v1/inqilab/access/invitations/accept",
            json={"token": expired_token, "password": "StrongPassword!123"},
        ).status_code
        == 410
    )
