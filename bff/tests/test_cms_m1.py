"""CMS M1.1-M1.4 Backend, RBAC, Media, Workflow & Security Tests."""

from __future__ import annotations

import base64
from datetime import datetime, timedelta, timezone
from pathlib import Path
import sys
from uuid import uuid4

from fastapi.testclient import TestClient
import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
for p in (REPO_ROOT / "bff", REPO_ROOT / "platform"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

from erasyntech_bff.app import create_bff_app  # noqa: E402
from erasyntech_bff.platform_permissions import (  # noqa: E402
    PlatformPermission,
    resolve_platform_permissions,
)
from erasyntech_bff.tryton_adapter import TrytonAdapter  # noqa: E402
from erasyntech_control.cms import CmsError, CmsService  # noqa: E402


class _FakeTrytonAdapter:
    pass


class _FakeControlPlane:
    def __init__(self) -> None:
        self.tenant_id = uuid4()

    def authenticate_account(self, email: str, password: str):
        role_map = {
            "author@erasyntech.test": "cms_author",
            "editor@erasyntech.test": "cms_editor",
            "reviewer@erasyntech.test": "cms_reviewer",
            "publisher@erasyntech.test": "cms_publisher",
            "tenant@erasyntech.test": "tenant_admin",
            "super@erasyntech.test": "super_admin",
        }
        role = role_map[email]
        return (email, role, role, frozenset({self.tenant_id}), self.tenant_id, 1, frozenset({1}))

    def resolve_tenant_db(self, principal, tenant_id):
        return "erasyntech_test"

    def check_entitlement(self, tenant_id, module_code):
        return True

    def is_healthy(self):
        return True


def _login(client: TestClient, email: str) -> str:
    res = client.post("/api/v1/auth/login", json={"email": email, "password": "pw"})
    assert res.status_code == 200
    return res.json()["csrf_token"]


def test_platform_permission_isolation_from_tenant_admin() -> None:
    assert resolve_platform_permissions("tenant_admin") == frozenset()
    assert resolve_platform_permissions("erp_operator") == frozenset()
    assert resolve_platform_permissions("customer_user") == frozenset()
    assert PlatformPermission.CMS_PAGE_PUBLISH not in resolve_platform_permissions("cms_author")
    assert PlatformPermission.CMS_PAGE_REVIEW in resolve_platform_permissions("cms_reviewer")


def test_cms_rbac_and_admin_session_scope() -> None:
    cp = _FakeControlPlane()
    cms = CmsService()
    app = create_bff_app(control_plane=cp, tryton=_FakeTrytonAdapter(), cms_service=cms)

    # Tenant admin is denied CMS access (403)
    t_client = TestClient(app)
    t_csrf = _login(t_client, "tenant@erasyntech.test")
    assert t_client.get("/api/v1/admin/session?scope=cms").status_code == 403
    assert t_client.get("/api/v1/admin/cms/pages").status_code == 403
    assert (
        t_client.post(
            "/api/v1/admin/cms/pages",
            headers={"X-CSRF-Token": t_csrf},
            json={"page_type": "landing", "slug": "home", "title_en": "Home", "blocks": []},
        ).status_code
        == 403
    )

    # CMS Author passes /api/v1/admin/session?scope=cms but cannot access superadmin scope or publish
    a_client = TestClient(app)
    a_csrf = _login(a_client, "author@erasyntech.test")
    assert a_client.get("/api/v1/admin/session?scope=cms").status_code == 200
    assert a_client.get("/api/v1/admin/session?scope=superadmin").status_code == 403

    created = a_client.post(
        "/api/v1/admin/cms/pages",
        headers={"X-CSRF-Token": a_csrf, "Idempotency-Key": "idem-1"},
        json={
            "page_type": "landing",
            "slug": "cloud-home",
            "title_en": "Cloud Home",
            "blocks": [{"type": "paragraph", "text": "Hello"}],
        },
    )
    assert created.status_code == 201
    page_id = created.json()["id"]

    # Idempotent replay returns same object; mismatch returns 409
    replay = a_client.post(
        "/api/v1/admin/cms/pages",
        headers={"X-CSRF-Token": a_csrf, "Idempotency-Key": "idem-1"},
        json={
            "page_type": "landing",
            "slug": "cloud-home",
            "title_en": "Cloud Home",
            "blocks": [{"type": "paragraph", "text": "Hello"}],
        },
    )
    assert replay.status_code == 201
    assert replay.json()["id"] == page_id

    mismatch = a_client.post(
        "/api/v1/admin/cms/pages",
        headers={"X-CSRF-Token": a_csrf, "Idempotency-Key": "idem-1"},
        json={
            "page_type": "landing",
            "slug": "different-slug",
            "title_en": "Different",
            "blocks": [],
        },
    )
    assert mismatch.status_code == 409

    # Stale optimistic lock returns 409
    stale = a_client.put(
        f"/api/v1/admin/cms/pages/{page_id}",
        headers={"X-CSRF-Token": a_csrf},
        json={"expected_version": 99, "blocks": [], "change_summary": "stale"},
    )
    assert stale.status_code == 409


def test_four_eyes_bangla_review_emergency_unpublish_and_restore() -> None:
    cp = _FakeControlPlane()
    # Simulate revalidate failure to test blocklist protection
    cms = CmsService(revalidate_fn=lambda _tags: False)
    app = create_bff_app(control_plane=cp, tryton=_FakeTrytonAdapter(), cms_service=cms)

    author = TestClient(app)
    a_csrf = _login(author, "author@erasyntech.test")
    reviewer = TestClient(app)
    r_csrf = _login(reviewer, "reviewer@erasyntech.test")
    publisher = TestClient(app)
    p_csrf = _login(publisher, "publisher@erasyntech.test")

    page = author.post(
        "/api/v1/admin/cms/pages",
        headers={"X-CSRF-Token": a_csrf},
        json={
            "page_type": "standard",
            "slug": "inventory",
            "title_en": "Inventory",
            "blocks": [{"type": "paragraph", "text": "ERP Inventory"}],
            "seo_title_en": "Inventory SEO",
            "seo_description_en": "Desc",
        },
    ).json()
    pid = page["id"]
    rev_id = page["current_revision_id"]

    # Add bn-BD translation
    author.put(
        f"/api/v1/admin/cms/revisions/{rev_id}/translations",
        headers={"X-CSRF-Token": a_csrf},
        json={
            "locale": "bn-BD",
            "title": "ইনভেন্টরি",
            "localized_slug": "inventory-bn",
            "blocks_localized": [{"type": "paragraph", "text": "বাংলা"}],
            "seo_title": "ইনভেন্টরি",
            "seo_description": "বিবরণ",
        },
    )

    assert author.post(f"/api/v1/admin/cms/pages/{pid}/submit-review", headers={"X-CSRF-Token": a_csrf}).status_code == 200
    # Author cannot approve own content (403)
    assert author.post(f"/api/v1/admin/cms/pages/{pid}/approve", headers={"X-CSRF-Token": a_csrf}).status_code == 403
    # Reviewer approves
    assert reviewer.post(f"/api/v1/admin/cms/pages/{pid}/approve", headers={"X-CSRF-Token": r_csrf}).status_code == 200

    # Publishing bn-BD without G-14 Bangla approval is blocked (422)
    blocked = publisher.post(
        f"/api/v1/admin/cms/pages/{pid}/publish",
        headers={"X-CSRF-Token": p_csrf},
        json={"publish_locales": ["en-US", "bn-BD"]},
    )
    assert blocked.status_code == 422

    # Reviewer approves Bangla, then Publisher publishes
    assert reviewer.post(f"/api/v1/admin/cms/revisions/{rev_id}/approve-bangla", headers={"X-CSRF-Token": r_csrf}).status_code == 200
    pub = publisher.post(
        f"/api/v1/admin/cms/pages/{pid}/publish",
        headers={"X-CSRF-Token": p_csrf},
        json={"publish_locales": ["en-US", "bn-BD"]},
    )
    assert pub.status_code == 200

    # Public delivery works for both locales
    pub_client = TestClient(app)
    assert pub_client.get("/api/v1/public/cms/pages/inventory?locale=en-US").status_code == 200
    assert pub_client.get("/api/v1/public/cms/pages/inventory-bn?locale=bn-BD").status_code == 200

    # Emergency unpublish blocks public delivery & populates blocklist even when revalidate fails
    em = publisher.post(
        f"/api/v1/admin/cms/pages/{pid}/emergency-unpublish",
        headers={"X-CSRF-Token": p_csrf},
        json={"reason": "Legal takedown"},
    )
    assert em.status_code == 200
    assert pub_client.get("/api/v1/public/cms/pages/inventory").status_code == 404
    status_res = pub_client.get("/api/v1/public/cms/status/inventory").json()
    assert status_res["revoked"] is True and status_res["published"] is False

    # Revision restore creates new DRAFT without overwriting history
    restored = author.post(
        f"/api/v1/admin/cms/pages/{pid}/restore-revision",
        headers={"X-CSRF-Token": a_csrf},
        json={"target_revision_id": rev_id},
    )
    assert restored.status_code == 200
    assert restored.json()["status"] == "DRAFT"
    assert restored.json()["current_revision_id"] != rev_id


def test_media_security_and_preview_tokens_and_scheduler() -> None:
    # Scanner timeout fails closed
    failing_cms = CmsService(scanner_fn=lambda _d, _m: (_ for _ in ()).throw(TimeoutError("scanner timeout")))
    png_bytes = b"\x89PNG\r\n\x1a\n" + b"\x00" * 32
    with pytest.raises(CmsError, match="failed closed"):
        failing_cms.upload_and_scan_media(
            filename="hero.png",
            declared_mime="image/png",
            payload=png_bytes,
            alt_text_en="Hero",
            actor_id="author",
            actor_role="cms_author",
        )

    # SVG rejected
    with pytest.raises(CmsError, match="SVG"):
        failing_cms.upload_and_scan_media(
            filename="bad.svg",
            declared_mime="image/svg+xml",
            payload=b"<svg xmlns='http://www.w3.org/2000/svg'></svg>",
            alt_text_en="Bad",
            actor_id="author",
            actor_role="cms_author",
        )

    # XSS in block rejected
    with pytest.raises(CmsError, match="script"):
        failing_cms.create_page(
            page_type="standard",
            slug="xss",
            title_en="XSS",
            blocks=[{"type": "paragraph", "text": "<script>alert(1)</script>"}],
            actor_id="author",
            actor_role="cms_author",
        )

    # Clean media (explicit deterministic test scanner) + preview single-use + scheduled publish
    cms = CmsService(scanner_fn=lambda _d, _m: "CLEAN")
    media = cms.upload_and_scan_media(
        filename="ok.png",
        declared_mime="image/png",
        payload=png_bytes,
        alt_text_en="OK",
        actor_id="author",
        actor_role="cms_author",
    )
    assert media["scan_status"] == "CLEAN" and media["exif_stripped"] is True

    page = cms.create_page(
        page_type="landing",
        slug="sched",
        title_en="Scheduled",
        blocks=[{"type": "image", "asset_id": media["id"]}],
        actor_id="author",
        actor_role="cms_author",
    )
    tok = cms.create_preview_token(page_id=page["id"], actor_id="author", actor_role="cms_author")
    ex1 = cms.exchange_preview_token(token=tok["token"], locale="en-US")
    assert ex1["preview"] is True
    with pytest.raises(CmsError, match="consumed"):
        cms.exchange_preview_token(token=tok["token"], locale="en-US")

    cms.submit_for_review(page_id=page["id"], actor_id="author", actor_role="cms_author")
    cms.approve_page(page_id=page["id"], actor_id="reviewer", actor_role="cms_reviewer")
    due = datetime.now(timezone.utc) - timedelta(minutes=1)
    cms.publish_page(page_id=page["id"], actor_id="publisher", actor_role="cms_publisher", scheduled_publish_at=due)
    jobs = cms.run_due_scheduled_jobs()
    assert jobs and jobs[0]["status"] == "SUCCEEDED"
    assert cms.get_public_page(slug="sched")["title"] == "Scheduled"
