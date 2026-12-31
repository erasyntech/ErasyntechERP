"""CMS M1.1-M1.4 Backend, RBAC, Media, Workflow & Security Tests."""

from __future__ import annotations

import base64
from datetime import datetime, timedelta, timezone
import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import tempfile
from uuid import uuid4

from fastapi.testclient import TestClient
import psycopg
from psycopg import sql
from psycopg.conninfo import make_conninfo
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
from erasyntech_control.cms import CmsError, CmsService, apply_cms_migrations  # noqa: E402
from erasyntech_control.cms_repository import PostgresCmsRepository  # noqa: E402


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


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


@pytest.fixture(scope="module")
def disposable_m1_pg_dsn():
    env_admin_dsn = (os.environ.get("ERASYNTECH_TEST_PG_DSN") or "").strip()
    if env_admin_dsn:
        db_name = f"erasyntech_cms_m1_{uuid4().hex[:8]}"
        admin = psycopg.connect(env_admin_dsn, autocommit=True, connect_timeout=5)
        try:
            admin.execute(sql.SQL("create database {}").format(sql.Identifier(db_name)))
            dsn = make_conninfo(env_admin_dsn, dbname=db_name)
            with psycopg.connect(dsn, autocommit=True, connect_timeout=5) as conn:
                apply_cms_migrations(conn)
            yield dsn
        finally:
            admin.execute(
                sql.SQL("drop database if exists {} with (force)").format(sql.Identifier(db_name))
            )
            admin.close()
        return

    pg_bin = None
    for candidate in (
        Path(r"C:\Program Files\PostgreSQL\18\bin"),
        Path(shutil.which("initdb.exe") or "").parent,
        Path("/usr/lib/postgresql/18/bin"),
        Path("/usr/lib/postgresql/17/bin"),
        Path("/usr/lib/postgresql/16/bin"),
    ):
        if (candidate / "initdb.exe").exists() or (candidate / "initdb").exists():
            pg_bin = candidate
            break
    if pg_bin is None:
        pytest.skip("PostgreSQL binaries (initdb, pg_ctl) not available")

    initdb_name = "initdb.exe" if (pg_bin / "initdb.exe").exists() else "initdb"
    pg_ctl_name = "pg_ctl.exe" if (pg_bin / "pg_ctl.exe").exists() else "pg_ctl"
    tmp = Path(tempfile.mkdtemp(prefix="erasyntech_cms_m1_pg_"))
    pgdata = tmp / "pgdata"
    port = _free_port()
    started = False
    try:
        initdb_log = tmp / "initdb.log"
        with initdb_log.open("w", encoding="utf-8") as log_fh:
            subprocess.run(
                [
                    str(pg_bin / initdb_name),
                    "-D",
                    str(pgdata),
                    "-U",
                    "postgres",
                    "-A",
                    "trust",
                    "--encoding=UTF8",
                    "--locale=C",
                    "--no-sync",
                ],
                check=True,
                stdin=subprocess.DEVNULL,
                stdout=log_fh,
                stderr=subprocess.STDOUT,
                timeout=60,
            )
        with (pgdata / "postgresql.conf").open("a", encoding="utf-8") as fh:
            extra = (
                f"\nport = {port}\n"
                "listen_addresses = '127.0.0.1'\n"
                "timezone = 'UTC'\n"
                "fsync = off\n"
                "synchronous_commit = off\n"
                "full_page_writes = off\n"
            )
            if not sys.platform.startswith("win"):
                extra += f"unix_socket_directories = '{tmp.as_posix()}'\n"
            fh.write(extra)
        subprocess.run(
            [str(pg_bin / pg_ctl_name), "-D", str(pgdata), "-l", str(tmp / "pg.log"), "start"],
            check=True,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=60,
        )
        started = True
        admin_dsn = f"host=127.0.0.1 port={port} dbname=postgres user=postgres"
        with psycopg.connect(admin_dsn, autocommit=True) as conn:
            conn.execute("create database erasyntech_cms_m1")
        dsn = f"host=127.0.0.1 port={port} dbname=erasyntech_cms_m1 user=postgres"
        with psycopg.connect(dsn, autocommit=True) as conn:
            apply_cms_migrations(conn)
        yield dsn
    finally:
        if started:
            subprocess.run(
                [str(pg_bin / pg_ctl_name), "-D", str(pgdata), "stop", "-m", "immediate"],
                check=False,
                capture_output=True,
                timeout=30,
            )
        shutil.rmtree(tmp, ignore_errors=True)


class _FakeObjectStorage:
    def __init__(self) -> None:
        self.objects: dict[str, tuple[bytes, str]] = {}

    def verify_private_bucket(self) -> bool:
        return True

    def put_bytes(self, object_key: str, data: bytes, content_type: str) -> None:
        self.objects[object_key] = (bytes(data), content_type)

    def get_bytes(self, object_key: str) -> bytes:
        return self.objects[object_key][0]

    def create_signed_download_url(self, object_key: str, *, expires_in: int = 60) -> str:
        return f"https://storage.test/{object_key}?expires_in={expires_in}"

    def delete_object(self, object_key: str) -> None:
        self.objects.pop(object_key, None)


def test_cms_pg_backed_list_endpoints_with_persisted_data(disposable_m1_pg_dsn: str) -> None:
    cp = _FakeControlPlane()
    cms = CmsService(
        repo=PostgresCmsRepository(disposable_m1_pg_dsn),
        scanner_fn=lambda _d, _m: "CLEAN",
        storage_backend=_FakeObjectStorage(),
    )
    app = create_bff_app(control_plane=cp, tryton=_FakeTrytonAdapter(), cms_service=cms)

    author = TestClient(app)
    a_csrf = _login(author, "author@erasyntech.test")
    editor = TestClient(app)
    e_csrf = _login(editor, "editor@erasyntech.test")
    reviewer = TestClient(app)
    r_csrf = _login(reviewer, "reviewer@erasyntech.test")
    publisher = TestClient(app)
    p_csrf = _login(publisher, "publisher@erasyntech.test")
    tenant = TestClient(app)
    _login(tenant, "tenant@erasyntech.test")
    anon = TestClient(app)

    # Persist a media asset through the real upload endpoint (editor: upload + manage).
    png_bytes = b"\x89PNG\r\n\x1a\n" + b"\x00" * 32
    uploaded = editor.post(
        "/api/v1/admin/cms/media",
        headers={"X-CSRF-Token": e_csrf},
        json={
            "filename": "pg-list-hero.png",
            "declared_mime": "image/png",
            "content_base64": base64.b64encode(png_bytes).decode("ascii"),
            "alt_text_en": "PG List Hero",
            "visibility": "PUBLIC",
        },
    )
    assert uploaded.status_code == 201
    media_id = uploaded.json()["id"]

    # Create + publish v1, then update with a changed slug and publish v2 (creates redirect).
    created = author.post(
        "/api/v1/admin/cms/pages",
        headers={"X-CSRF-Token": a_csrf},
        json={
            "page_type": "standard",
            "slug": "pg-list-page",
            "title_en": "PG List Page",
            "blocks": [{"type": "paragraph", "text": "Version one"}],
        },
    )
    assert created.status_code == 201
    pid = created.json()["id"]
    assert author.post(f"/api/v1/admin/cms/pages/{pid}/submit-review", headers={"X-CSRF-Token": a_csrf}).status_code == 200
    assert reviewer.post(f"/api/v1/admin/cms/pages/{pid}/approve", headers={"X-CSRF-Token": r_csrf}).status_code == 200
    assert publisher.post(f"/api/v1/admin/cms/pages/{pid}/publish", headers={"X-CSRF-Token": p_csrf}).status_code == 200

    pages = author.get("/api/v1/admin/cms/pages?offset=0&limit=25").json()["items"]
    version = next(p["version"] for p in pages if p["id"] == pid)
    updated = author.put(
        f"/api/v1/admin/cms/pages/{pid}",
        headers={"X-CSRF-Token": a_csrf},
        json={
            "expected_version": version,
            "blocks": [{"type": "paragraph", "text": "Version two"}],
            "change_summary": "Slug change",
        },
    )
    assert updated.status_code == 200
    rev2_id = updated.json()["current_revision_id"]
    translated = author.put(
        f"/api/v1/admin/cms/revisions/{rev2_id}/translations",
        headers={"X-CSRF-Token": a_csrf},
        json={
            "locale": "en-US",
            "title": "PG List Page New",
            "localized_slug": "pg-list-page-new",
            "blocks_localized": [{"type": "paragraph", "text": "Version two"}],
            "seo_title": "PG List Page New",
            "seo_description": "Version two",
        },
    )
    assert translated.status_code == 200
    assert author.post(f"/api/v1/admin/cms/pages/{pid}/submit-review", headers={"X-CSRF-Token": a_csrf}).status_code == 200
    assert reviewer.post(f"/api/v1/admin/cms/pages/{pid}/approve", headers={"X-CSRF-Token": r_csrf}).status_code == 200
    assert publisher.post(f"/api/v1/admin/cms/pages/{pid}/publish", headers={"X-CSRF-Token": p_csrf}).status_code == 200

    # Fresh app + service over the same PostgreSQL database (in-memory state is empty).
    cms2 = CmsService(repo=PostgresCmsRepository(disposable_m1_pg_dsn))
    app2 = create_bff_app(control_plane=cp, tryton=_FakeTrytonAdapter(), cms_service=cms2)
    editor2 = TestClient(app2)
    _login(editor2, "editor@erasyntech.test")
    author2 = TestClient(app2)
    _login(author2, "author@erasyntech.test")
    tenant2 = TestClient(app2)
    _login(tenant2, "tenant@erasyntech.test")
    anon2 = TestClient(app2)

    # Media: persisted asset visible to a manage-permitted role, incl. search filter.
    media_res = editor2.get("/api/v1/admin/cms/media?offset=0&limit=25")
    assert media_res.status_code == 200
    item = next((m for m in media_res.json()["items"] if m["id"] == media_id), None)
    assert item is not None
    assert item["filename"] == "pg-list-hero.png"
    assert item["visibility"] == "PUBLIC"
    searched = editor2.get("/api/v1/admin/cms/media?q=pg-list")
    assert searched.status_code == 200
    assert any(m["id"] == media_id for m in searched.json()["items"])
    # Author lacks cms:media:manage (existing mapping preserved); anon/tenant denied.
    assert author2.get("/api/v1/admin/cms/media").status_code == 403
    assert tenant2.get("/api/v1/admin/cms/media").status_code == 403
    assert anon2.get("/api/v1/admin/cms/media").status_code == 401

    # Redirects: persisted old->new slug mapping.
    redirects_res = author2.get("/api/v1/admin/cms/redirects?offset=0&limit=25")
    assert redirects_res.status_code == 200
    match = next(
        (r for r in redirects_res.json()["items"] if r["from_slug"] == "pg-list-page"),
        None,
    )
    assert match is not None
    assert match["to_slug"] == "pg-list-page-new"
    assert anon2.get("/api/v1/admin/cms/redirects").status_code == 401
    assert tenant2.get("/api/v1/admin/cms/redirects").status_code == 403

    # Revisions: persisted, page-scoped, paginated; unknown page is 404.
    revs_res = author2.get(f"/api/v1/admin/cms/pages/{pid}/revisions?offset=0&limit=25")
    assert revs_res.status_code == 200
    revs = revs_res.json()
    assert revs["total"] == 2
    assert all(r["page_id"] == pid for r in revs["items"])
    first_page = author2.get(f"/api/v1/admin/cms/pages/{pid}/revisions?offset=0&limit=1").json()
    assert first_page["total"] == 2
    assert len(first_page["items"]) == 1
    assert author2.get(f"/api/v1/admin/cms/pages/{uuid4()}/revisions").status_code == 404
    assert anon2.get(f"/api/v1/admin/cms/pages/{pid}/revisions").status_code == 401
    assert tenant2.get(f"/api/v1/admin/cms/pages/{pid}/revisions").status_code == 403
