"""Automated tests for Contact Lead Capture API, RBAC, rate limiting, honeypot & privacy."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from uuid import uuid4

from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient

from erasyntech_bff.contact_routes import (
    InMemoryContactRepository,
    build_contact_router,
)
from erasyntech_bff.security import SessionRecord


class _RecordingAuditSink:
    def __init__(self) -> None:
        self.events: list[dict] = []

    def record(self, **kwargs) -> None:
        self.events.append(kwargs)


class _ToggleRateLimiter:
    def __init__(self, allow_result: bool = True) -> None:
        self.allow_result = allow_result

    def allow(self, key: str) -> bool:
        return self.allow_result


def _make_session(role: str, *, mfa_required: bool = False, mfa_verified: bool = True) -> SessionRecord:
    return SessionRecord(
        session_id="sess-1",
        csrf_token="csrf-1",
        subject=f"{role}@erasyntech.test",
        display_name=role,
        role_name=role,
        permissions=frozenset(),
        tenant_id=uuid4(),
        tenant_ids=frozenset(),
        company_id=1,
        allowed_company_ids=frozenset({1}),
        tryton_user_id=1,
        mfa_required=mfa_required,
        mfa_verified=mfa_verified,
        expires_at=datetime.now(timezone.utc) + timedelta(hours=1),
    )


def _make_app(session: SessionRecord | None = None, *, rate_allow: bool = True, repo=None):
    app = FastAPI()
    audit = _RecordingAuditSink()
    limiter = _ToggleRateLimiter(allow_result=rate_allow)
    repo = repo if repo is not None else InMemoryContactRepository()

    def _require_session() -> SessionRecord:
        if session is None:
            raise HTTPException(status_code=401, detail="Authentication required")
        return session

    app.include_router(
        build_contact_router(
            repository=repo,
            rate_limiter=limiter,
            audit_sink=audit,
            require_session=_require_session,
        )
    )
    return app, repo, audit, limiter


def test_valid_public_submission_and_audit_privacy() -> None:
    app, repo, audit, _ = _make_app()
    client = TestClient(app)
    res = client.post(
        "/api/v1/public/contact",
        json={
            "name": "Alice Rahman",
            "email": "ALICE@Example.com",
            "company": "Acme Ltd",
            "subject": "Demo Request",
            "message": "Super secret message content",
        },
    )
    assert res.status_code == 201
    body = res.json()
    assert body["accepted"] is True
    assert "id" in body

    assert len(audit.events) == 1
    ev = audit.events[0]
    assert ev["event_type"] == "contact_enquiry_submitted"
    serialized = str(ev["detail"])
    assert "Super secret message content" not in serialized
    assert "alice@example.com" not in serialized.lower()
    assert "Alice Rahman" not in serialized


def test_invalid_email_and_missing_fields_rejected() -> None:
    app, _, _, _ = _make_app()
    client = TestClient(app)
    assert client.post("/api/v1/public/contact", json={"name": "A", "email": "not-an-email", "subject": "S", "message": "M"}).status_code == 422
    assert client.post("/api/v1/public/contact", json={"name": "   ", "email": "a@b.co", "subject": "S", "message": "M"}).status_code == 422
    assert client.post("/api/v1/public/contact", json={"name": "A", "email": "a@b.co", "subject": "S", "message": "x" * 4001}).status_code == 422


def test_honeypot_silently_drops_spam() -> None:
    app, repo, audit, _ = _make_app()
    client = TestClient(app)
    res = client.post(
        "/api/v1/public/contact",
        json={
            "name": "Bot",
            "email": "bot@spam.test",
            "subject": "Buy now",
            "message": "Spam",
            "website": "https://spam.example",
        },
    )
    assert res.status_code == 201
    assert res.json() == {"accepted": True}
    assert repo.list_enquiries()["total"] == 0
    assert len(audit.events) == 0


def test_rate_limit_enforced() -> None:
    app, _, _, _ = _make_app(rate_allow=False)
    client = TestClient(app)
    res = client.post(
        "/api/v1/public/contact",
        json={"name": "A", "email": "a@b.co", "subject": "S", "message": "M"},
    )
    assert res.status_code == 429


def test_admin_requires_super_admin_and_supports_filter_and_status_update() -> None:
    repo = InMemoryContactRepository()
    created = repo.create_enquiry(name="Bob", email="bob@example.com", company=None, subject="Hello", message="Hi")

    # Non-super_admin denied
    cms_app, _, _, _ = _make_app(session=_make_session("cms_author"), repo=repo)
    assert TestClient(cms_app).get("/api/v1/admin/contact-enquiries").status_code == 403
    assert TestClient(cms_app).patch(f"/api/v1/admin/contact-enquiries/{created['id']}", json={"status": "resolved"}).status_code == 403

    # Super Admin allowed
    admin_app, _, audit, _ = _make_app(session=_make_session("super_admin"), repo=repo)
    client = TestClient(admin_app)
    listing = client.get("/api/v1/admin/contact-enquiries?status=new&limit=10")
    assert listing.status_code == 200
    assert listing.json()["total"] == 1

    # Missing or invalid CSRF token rejected
    assert client.patch(f"/api/v1/admin/contact-enquiries/{created['id']}", json={"status": "in_review"}).status_code == 403
    assert client.patch(
        f"/api/v1/admin/contact-enquiries/{created['id']}",
        json={"status": "in_review"},
        headers={"X-CSRF-Token": "wrong-csrf"},
    ).status_code == 403

    # Invalid status rejected (with valid CSRF)
    assert client.patch(
        f"/api/v1/admin/contact-enquiries/{created['id']}",
        json={"status": "invalid"},
        headers={"X-CSRF-Token": "csrf-1"},
    ).status_code == 422

    # Valid status transition (with valid CSRF)
    upd = client.patch(
        f"/api/v1/admin/contact-enquiries/{created['id']}",
        json={"status": "in_review"},
        headers={"X-CSRF-Token": "csrf-1"},
    )
    assert upd.status_code == 200
    assert upd.json()["status"] == "in_review"
    assert upd.json()["reviewed_by"] == "super_admin@erasyntech.test"
    assert len(audit.events) == 1
    assert audit.events[0]["event_type"] == "contact_enquiry_status_updated"


def test_real_app_contact_audit_sink_does_not_crash() -> None:
    """Regression test: create_bff_app's _ContactAuditSink must match emit_audit_event signature."""
    from unittest.mock import MagicMock
    from erasyntech_bff.app import create_bff_app

    app = create_bff_app(control_plane=MagicMock(), tryton=MagicMock(), environment="development")
    client = TestClient(app, raise_server_exceptions=False)
    res = client.post(
        "/api/v1/public/contact",
        json={
            "name": "Audit Smoke",
            "email": "smoke@example.com",
            "company": "Smoke Co",
            "subject": "Contact audit sink check",
            "message": "Verify emit_audit_event accepts sink kwargs without TypeError",
        },
    )
    assert res.status_code == 201
    assert res.json()["accepted"] is True
