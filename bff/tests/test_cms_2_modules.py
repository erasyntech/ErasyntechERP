"""CMS 2.0 all-modules backend tests: dashboard, navigation, media update,
revision detail, audit filters, roles matrix, scheduled run-due, page_type filter."""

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
from erasyntech_bff.tryton_adapter import TrytonAdapter  # noqa: E402
from erasyntech_control.cms import CmsService  # noqa: E402


class _FakeTrytonAdapter:
    pass


class _FakeControlPlane:
    def __init__(self) -> None:
        self.tenant_id = uuid4()

    def authenticate_account(self, email: str, password: str):
        role = {
            "author@erasyntech.test": "cms_author",
            "editor@erasyntech.test": "cms_editor",
            "reviewer@erasyntech.test": "cms_reviewer",
            "publisher@erasyntech.test": "cms_publisher",
            "tenant@erasyntech.test": "tenant_admin",
            "super@erasyntech.test": "super_admin",
        }[email]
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


def _clients(app):
    out = {}
    for name, email in (
        ("author", "author@erasyntech.test"),
        ("editor", "editor@erasyntech.test"),
        ("reviewer", "reviewer@erasyntech.test"),
        ("publisher", "publisher@erasyntech.test"),
        ("tenant", "tenant@erasyntech.test"),
        ("super", "super@erasyntech.test"),
    ):
        c = TestClient(app)
        out[name] = (c, _login(c, email))
    out["anon"] = (TestClient(app), "")
    return out


def test_cms2_dashboard_roles_and_page_type_filter() -> None:
    cms = CmsService(scanner_fn=lambda _d, _m: "CLEAN")
    app = create_bff_app(control_plane=_FakeControlPlane(), tryton=_FakeTrytonAdapter(), cms_service=cms)
    cl = _clients(app)
    author, a_csrf = cl["author"]
    anon, _ = cl["anon"]
    tenant, _ = cl["tenant"]

    assert anon.get("/api/v1/admin/cms/dashboard").status_code == 401
    assert tenant.get("/api/v1/admin/cms/dashboard").status_code == 403

    for slug, ptype in (("dash-blog", "article"), ("dash-faq", "faq_collection"), ("dash-page", "standard")):
        r = author.post(
            "/api/v1/admin/cms/pages",
            headers={"X-CSRF-Token": a_csrf},
            json={"page_type": ptype, "slug": slug, "title_en": slug, "blocks": [{"type": "paragraph", "text": "x"}]},
        )
        assert r.status_code == 201

    dash = author.get("/api/v1/admin/cms/dashboard")
    assert dash.status_code == 200
    body = dash.json()
    assert body["pages_total"] == 3
    assert body["pages_by_type"] == {"article": 1, "faq_collection": 1, "standard": 1}
    assert body["drafts"] == 3
    assert isinstance(body["recent_audit"], list) and len(body["recent_audit"]) >= 3

    filtered = author.get("/api/v1/admin/cms/pages?page_type=article")
    assert filtered.status_code == 200
    assert filtered.json()["total"] == 1
    assert filtered.json()["items"][0]["slug"] == "dash-blog"

    roles = author.get("/api/v1/admin/cms/roles")
    assert roles.status_code == 200
    matrix = {r["role"]: r["permissions"] for r in roles.json()["roles"]}
    assert "cms:media:manage" in matrix["super_admin"]
    assert "cms:page:publish" in matrix["super_admin"]
    assert matrix["tenant_admin"] == []
    assert "cms:page:review" in matrix["cms_reviewer"]
    assert anon.get("/api/v1/admin/cms/roles").status_code == 401


def test_cms2_navigation_media_revision_and_audit() -> None:
    cms = CmsService(scanner_fn=lambda _d, _m: "CLEAN")
    app = create_bff_app(control_plane=_FakeControlPlane(), tryton=_FakeTrytonAdapter(), cms_service=cms)
    cl = _clients(app)
    author, a_csrf = cl["author"]
    editor, e_csrf = cl["editor"]
    anon, _ = cl["anon"]

    # Navigation: draft save is not public; publish makes it public.
    items = [{"label": "Home", "url": "/"}, {"label": "Products", "url": "/products"}]
    put = editor.put(
        "/api/v1/admin/cms/navigation",
        headers={"X-CSRF-Token": e_csrf},
        json={"location": "public_header", "items": items, "publish": False},
    )
    assert put.status_code == 200
    assert anon.get("/api/v1/public/cms/navigation?location=public_header").json()["items"] == []
    admin_view = editor.get("/api/v1/admin/cms/navigation?location=public_header")
    assert admin_view.status_code == 200
    assert admin_view.json()["items"] == items
    assert admin_view.json()["status"] == "DRAFT"
    put_pub = editor.put(
        "/api/v1/admin/cms/navigation",
        headers={"X-CSRF-Token": e_csrf},
        json={"location": "public_header", "items": items, "publish": True},
    )
    assert put_pub.status_code == 403  # editor lacks cms:nav:publish (super_admin in matrix has it)
    super_client, s_csrf = cl["super"]
    assert super_client.put(
        "/api/v1/admin/cms/navigation",
        headers={"X-CSRF-Token": s_csrf},
        json={"location": "public_header", "items": items, "publish": True},
    ).status_code == 200
    assert anon.get("/api/v1/public/cms/navigation?location=public_header").json()["items"] == items

    # Media: upload (author) then update alt/visibility (editor only).
    png = base64.b64encode(b"\x89PNG\r\n\x1a\n" + b"\x00" * 32).decode()
    up = author.post(
        "/api/v1/admin/cms/media",
        headers={"X-CSRF-Token": a_csrf},
        json={"filename": "hero2.png", "declared_mime": "image/png", "content_base64": png, "alt_text_en": "Hero"},
    )
    assert up.status_code == 201
    mid = up.json()["id"]
    assert author.put(
        f"/api/v1/admin/cms/media/{mid}",
        headers={"X-CSRF-Token": a_csrf},
        json={"alt_text_en": "Author edit"},
    ).status_code == 403
    upd = editor.put(
        f"/api/v1/admin/cms/media/{mid}",
        headers={"X-CSRF-Token": e_csrf},
        json={"alt_text_en": "Updated hero", "alt_text_bn": "আপডেট", "visibility": "ADMIN_ONLY"},
    )
    assert upd.status_code == 200
    assert upd.json()["alt_text_en"] == "Updated hero"
    assert upd.json()["visibility"] == "ADMIN_ONLY"
    assert anon.get("/api/v1/public/cms/media/" + mid).status_code == 404

    # Page + revision detail + single-page GET (with bn blocks preserved).
    created = author.post(
        "/api/v1/admin/cms/pages",
        headers={"X-CSRF-Token": a_csrf},
        json={"page_type": "article", "slug": "rev-detail", "title_en": "Rev Detail", "blocks": [{"type": "paragraph", "text": "EN"}]},
    ).json()
    pid, rev_id = created["id"], created["current_revision_id"]
    bn = author.put(
        f"/api/v1/admin/cms/revisions/{rev_id}/translations",
        headers={"X-CSRF-Token": a_csrf},
        json={
            "locale": "bn-BD", "title": "বাংলা", "localized_slug": "rev-detail-bn",
            "blocks_localized": [{"type": "paragraph", "text": "বাংলা ব্লক"}],
            "seo_title": "বাংলা", "seo_description": "বিবরণ", "excerpt": "সারাংশ",
        },
    )
    assert bn.status_code == 200
    page = author.get(f"/api/v1/admin/cms/pages/{pid}")
    assert page.status_code == 200
    assert page.json()["translations"]["bn-BD"]["blocks_localized"] == [{"type": "paragraph", "text": "বাংলা ব্লক"}]
    detail = author.get(f"/api/v1/admin/cms/pages/{pid}/revisions/{rev_id}")
    assert detail.status_code == 200
    assert detail.json()["blocks"] == [{"type": "paragraph", "text": "EN"}]
    assert author.get(f"/api/v1/admin/cms/pages/{uuid4()}/revisions/{rev_id}").status_code == 404

    # Audit: submission + approval success events exist; filters work.
    reviewer, r_csrf = cl["reviewer"]
    assert author.post(f"/api/v1/admin/cms/pages/{pid}/submit-review", headers={"X-CSRF-Token": a_csrf}).status_code == 200
    assert reviewer.post(f"/api/v1/admin/cms/pages/{pid}/approve", headers={"X-CSRF-Token": r_csrf}).status_code == 200
    submitted = author.get("/api/v1/admin/cms/audit?event_type=cms_page_submitted")
    # author lacks cms:audit:read -> 403 expected; use super admin for audit reads
    assert submitted.status_code == 403
    audit = super_client.get("/api/v1/admin/cms/audit?event_type=cms_page_submitted")
    assert audit.status_code == 200
    assert audit.json()["total"] >= 1
    assert all(e["event_type"] == "cms_page_submitted" for e in audit.json()["items"])
    by_actor = super_client.get("/api/v1/admin/cms/audit?actor=author@erasyntech.test")
    assert by_actor.json()["total"] >= 1
    assert all("author@erasyntech.test" in e["actor_id"] for e in by_actor.json()["items"])


def test_cms2_typed_blocks_and_media_content_delivery() -> None:
    cms = CmsService(scanner_fn=lambda _d, _m: "CLEAN")
    app = create_bff_app(control_plane=_FakeControlPlane(), tryton=_FakeTrytonAdapter(), cms_service=cms)
    cl = _clients(app)
    author, a_csrf = cl["author"]
    editor, e_csrf = cl["editor"]
    anon, _ = cl["anon"]

    # Unknown block type and unsafe button URL are rejected (422).
    bad_type = author.post(
        "/api/v1/admin/cms/pages",
        headers={"X-CSRF-Token": a_csrf},
        json={"page_type": "standard", "slug": "bad-block", "title_en": "Bad", "blocks": [{"type": "script-widget", "text": "x"}]},
    )
    assert bad_type.status_code == 422
    bad_url = author.post(
        "/api/v1/admin/cms/pages",
        headers={"X-CSRF-Token": a_csrf},
        json={"page_type": "standard", "slug": "bad-url", "title_en": "Bad", "blocks": [{"type": "button", "label": "Go", "url": "javascript:alert(1)"}]},
    )
    assert bad_url.status_code == 422

    # Typed marketing blocks round-trip into the published public page.
    blocks = [
        {"type": "hero", "title": "Hero", "subtitle": "Sub", "cta_label": "Start", "cta_url": "/onboarding"},
        {"type": "features", "items": [{"title": "Fast", "text": "Speed"}]},
        {"type": "faq", "items": [{"question": "Why?", "answer": "Because."}]},
        {"type": "pricing", "tiers": [{"name": "Team", "price": "$10", "features": ["F1"], "cta_label": "Choose", "cta_url": "/pricing"}]},
    ]
    created = author.post(
        "/api/v1/admin/cms/pages",
        headers={"X-CSRF-Token": a_csrf},
        json={"page_type": "landing", "slug": "typed-home", "title_en": "Typed Home", "blocks": blocks},
    )
    assert created.status_code == 201
    pid = created.json()["id"]
    reviewer, r_csrf = cl["reviewer"]
    publisher, p_csrf = cl["publisher"]
    assert author.post(f"/api/v1/admin/cms/pages/{pid}/submit-review", headers={"X-CSRF-Token": a_csrf}).status_code == 200
    assert reviewer.post(f"/api/v1/admin/cms/pages/{pid}/approve", headers={"X-CSRF-Token": r_csrf}).status_code == 200
    assert publisher.post(f"/api/v1/admin/cms/pages/{pid}/publish", headers={"X-CSRF-Token": p_csrf}).status_code == 200
    public_page = anon.get("/api/v1/public/cms/pages/typed-home")
    assert public_page.status_code == 200
    assert public_page.json()["blocks"] == blocks

    # Real media bytes: PUBLIC asset content is served; ADMIN_ONLY is not public.
    png_raw = b"\x89PNG\r\n\x1a\n" + b"\x00" * 32
    png = base64.b64encode(png_raw).decode()
    up_pub = author.post(
        "/api/v1/admin/cms/media",
        headers={"X-CSRF-Token": a_csrf},
        json={"filename": "typed-pub.png", "declared_mime": "image/png", "content_base64": png, "alt_text_en": "Pub", "visibility": "PUBLIC"},
    )
    assert up_pub.status_code == 201
    assert up_pub.json()["cdn_url"] == f"/api/v1/public/cms/media/{up_pub.json()['id']}/content"
    content = anon.get(f"/api/v1/public/cms/media/{up_pub.json()['id']}/content")
    assert content.status_code == 200
    assert content.content == png_raw

    up_admin = author.post(
        "/api/v1/admin/cms/media",
        headers={"X-CSRF-Token": a_csrf},
        json={"filename": "typed-admin.png", "declared_mime": "image/png", "content_base64": png, "alt_text_en": "Admin", "visibility": "ADMIN_ONLY"},
    )
    assert up_admin.status_code == 201
    admin_media_id = up_admin.json()["id"]
    super_client, _ = cl["super"]
    tenant_client, _ = cl["tenant"]

    # Unauthenticated and roles without cms:media:manage fail closed.
    assert anon.get(f"/api/v1/public/cms/media/{admin_media_id}/content").status_code == 404
    assert anon.get(f"/api/v1/admin/cms/media/{admin_media_id}/content").status_code == 401
    assert tenant_client.get(f"/api/v1/admin/cms/media/{admin_media_id}/content").status_code == 403
    assert author.get(f"/api/v1/admin/cms/media/{admin_media_id}/content").status_code == 403
    assert reviewer.get(f"/api/v1/admin/cms/media/{admin_media_id}/content").status_code == 403
    assert publisher.get(f"/api/v1/admin/cms/media/{admin_media_id}/content").status_code == 403

    # Roles with cms:media:manage (cms_editor, super_admin) can retrieve ADMIN_ONLY content.
    for authorized_client in (editor, super_client):
        admin_content = authorized_client.get(f"/api/v1/admin/cms/media/{admin_media_id}/content")
        assert admin_content.status_code == 200
        assert admin_content.content == png_raw
        assert admin_content.headers.get("cache-control") == "no-store, private"

    # Public media remains served only when visibility is PUBLIC and scan_status is CLEAN.
    pub_media_id = up_pub.json()["id"]
    assert anon.get(f"/api/v1/public/cms/media/{pub_media_id}/content").status_code == 200
    cms.media[pub_media_id].scan_status = "QUARANTINED"
    assert anon.get(f"/api/v1/public/cms/media/{pub_media_id}/content").status_code == 404
    cms.media[pub_media_id].scan_status = "CLEAN"
    assert anon.get(f"/api/v1/public/cms/media/{pub_media_id}/content").status_code == 200
    cms.media[pub_media_id].visibility = "ADMIN_ONLY"
    assert anon.get(f"/api/v1/public/cms/media/{pub_media_id}/content").status_code == 404


def test_cms2_admin_media_content_explicit_permission_grant() -> None:
    from erasyntech_bff.platform_permissions import PlatformPermission
    from erasyntech_bff.security import ServerSessionStore

    cms = CmsService(scanner_fn=lambda _d, _m: "CLEAN")
    session_store = ServerSessionStore()
    app = create_bff_app(
        control_plane=_FakeControlPlane(),
        tryton=_FakeTrytonAdapter(),
        cms_service=cms,
        session_store=session_store,
    )
    cl = _clients(app)
    author, a_csrf = cl["author"]
    publisher, _ = cl["publisher"]

    png_raw = b"\x89PNG\r\n\x1a\n" + b"\x00" * 32
    png = base64.b64encode(png_raw).decode()
    up_admin = author.post(
        "/api/v1/admin/cms/media",
        headers={"X-CSRF-Token": a_csrf},
        json={
            "filename": "pub-perm-admin.png",
            "declared_mime": "image/png",
            "content_base64": png,
            "alt_text_en": "Admin Only",
            "visibility": "ADMIN_ONLY",
        },
    )
    assert up_admin.status_code == 201
    admin_media_id = up_admin.json()["id"]

    # By default, cms_publisher does not hold cms:media:manage and is denied.
    assert publisher.get(f"/api/v1/admin/cms/media/{admin_media_id}/content").status_code == 403

    # Explicitly granting cms:media:manage on the session allows retrieval without altering role defaults.
    sid = publisher.cookies.get("erasyntech_session")
    assert sid is not None
    rec = session_store.get(sid)
    assert rec is not None
    rec.platform_permissions = rec.platform_permissions | frozenset({PlatformPermission.CMS_MEDIA_MANAGE})
    allowed = publisher.get(f"/api/v1/admin/cms/media/{admin_media_id}/content")
    assert allowed.status_code == 200
    assert allowed.content == png_raw


def test_cms2_scheduled_run_due_endpoint() -> None:
    cms = CmsService(scanner_fn=lambda _d, _m: "CLEAN")
    app = create_bff_app(control_plane=_FakeControlPlane(), tryton=_FakeTrytonAdapter(), cms_service=cms)
    cl = _clients(app)
    author, a_csrf = cl["author"]
    reviewer, r_csrf = cl["reviewer"]
    publisher, p_csrf = cl["publisher"]
    anon, _ = cl["anon"]

    page = author.post(
        "/api/v1/admin/cms/pages",
        headers={"X-CSRF-Token": a_csrf},
        json={"page_type": "standard", "slug": "sched-run", "title_en": "Sched Run", "blocks": [{"type": "paragraph", "text": "x"}]},
    ).json()
    pid = page["id"]
    author.post(f"/api/v1/admin/cms/pages/{pid}/submit-review", headers={"X-CSRF-Token": a_csrf})
    reviewer.post(f"/api/v1/admin/cms/pages/{pid}/approve", headers={"X-CSRF-Token": r_csrf})
    due = (datetime.now(timezone.utc) - timedelta(minutes=1)).isoformat()
    scheduled = publisher.post(
        f"/api/v1/admin/cms/pages/{pid}/publish",
        headers={"X-CSRF-Token": p_csrf},
        json={"publish_locales": ["en-US"], "scheduled_publish_at": due},
    )
    assert scheduled.status_code == 200
    assert anon.get("/api/v1/public/cms/pages/sched-run").status_code == 404

    assert author.post("/api/v1/admin/cms/scheduled/run-due", headers={"X-CSRF-Token": a_csrf}).status_code == 403
    assert anon.post("/api/v1/admin/cms/scheduled/run-due").status_code == 401
    ran = publisher.post("/api/v1/admin/cms/scheduled/run-due", headers={"X-CSRF-Token": p_csrf})
    assert ran.status_code == 200
    assert ran.json()["jobs"] and ran.json()["jobs"][0]["status"] == "SUCCEEDED"
    assert anon.get("/api/v1/public/cms/pages/sched-run").status_code == 200
