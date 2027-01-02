"""CMS M1 PostgreSQL Persistence, Migration Up/Down & Transaction Rollback Tests.

Runs against an isolated, disposable local PostgreSQL 18.6 cluster on an
ephemeral port (never touching any existing user, staging, or production DB).
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from pathlib import Path
import shutil
import socket
import subprocess
import tempfile

import psycopg
import pytest

from erasyntech_control.cms import (
    CmsError,
    CmsService,
    apply_cms_migrations,
    rollback_cms_migrations,
)
from erasyntech_control.cms_repository import PostgresCmsRepository

PG_BIN = Path(r"C:\Program Files\PostgreSQL\18\bin")


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


@pytest.fixture(scope="module")
def disposable_cms_dsn():
    if not (PG_BIN / "initdb.exe").exists():
        pytest.skip("PostgreSQL 18 binaries not available")

    tmp = Path(tempfile.mkdtemp(prefix="erasyntech_cms_pg_"))
    pgdata = tmp / "pgdata"
    port = _free_port()
    started = False
    try:
        subprocess.run(
            [
                str(PG_BIN / "initdb.exe"),
                "-D",
                str(pgdata),
                "-U",
                "postgres",
                "-A",
                "trust",
                "--encoding=UTF8",
                "--locale=C",
            ],
            check=True,
            capture_output=True,
            text=True,
            timeout=60,
        )
        with (pgdata / "postgresql.conf").open("a", encoding="utf-8") as fh:
            fh.write(f"\nport = {port}\nlisten_addresses = '127.0.0.1'\ntimezone = 'UTC'\n")

        subprocess.run(
            [
                str(PG_BIN / "pg_ctl.exe"),
                "-D",
                str(pgdata),
                "-l",
                str(tmp / "pg.log"),
                "start",
            ],
            check=True,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=60,
        )
        started = True

        admin_dsn = f"host=127.0.0.1 port={port} dbname=postgres user=postgres"
        with psycopg.connect(admin_dsn, autocommit=True) as conn:
            conn.execute("create database erasyntech_cms_dev")

        yield f"host=127.0.0.1 port={port} dbname=erasyntech_cms_dev user=postgres"
    finally:
        if started:
            subprocess.run(
                [str(PG_BIN / "pg_ctl.exe"), "-D", str(pgdata), "stop", "-m", "immediate"],
                check=False,
                capture_output=True,
                timeout=30,
            )
        shutil.rmtree(tmp, ignore_errors=True)


def test_cms_migration_up_idempotent_and_rollback(disposable_cms_dsn: str) -> None:
    with psycopg.connect(disposable_cms_dsn, autocommit=True) as conn:
        applied = apply_cms_migrations(conn)
        assert applied == ["001_cms_core"]
        assert apply_cms_migrations(conn) == []

        tables = {
            r[0]
            for r in conn.execute(
                "select table_name from information_schema.tables where table_schema = 'public'"
            ).fetchall()
        }
        assert {
            "cms_page",
            "cms_content_revision",
            "cms_content_translation",
            "cms_navigation_menu",
            "cms_slug_redirect",
            "cms_media_asset",
            "cms_publishing_workflow",
            "cms_emergency_unpublish_blocklist",
            "cms_scheduled_job",
            "cms_preview_token",
            "cms_audit_event",
            "cms_idempotency",
        } <= tables

        rolled = rollback_cms_migrations(conn)
        assert rolled == ["001_cms_core"]
        remaining = {
            r[0]
            for r in conn.execute(
                "select table_name from information_schema.tables where table_schema = 'public'"
            ).fetchall()
        }
        assert "cms_page" not in remaining
        assert "cms_idempotency" not in remaining

        # Re-apply cleanly for subsequent persistence tests
        assert apply_cms_migrations(conn) == ["001_cms_core"]


def test_cms_persistence_across_restarts_revisions_locking_and_idempotency(
    disposable_cms_dsn: str,
) -> None:
    # 1. Service instance 1 creates page, media (explicit test scanner), translation, and stores idempotency
    svc1 = CmsService(repo=PostgresCmsRepository(disposable_cms_dsn), scanner_fn=lambda _d, _m: "CLEAN", storage_backend=_SHARED_STORAGE)
    png_bytes = b"\x89PNG\r\n\x1a\n" + b"\x00" * 32
    media = svc1.upload_and_scan_media(
        filename="banner.png",
        declared_mime="image/png",
        payload=png_bytes,
        alt_text_en="Banner",
        actor_id="author1",
        actor_role="cms_author",
    )
    assert media["scan_status"] == "CLEAN"

    created = svc1.create_page(
        page_type="landing",
        slug="persisted-home",
        title_en="Persisted Home",
        blocks=[{"type": "image", "asset_id": media["id"]}],
        seo_title_en="Persisted Home SEO",
        seo_description_en="Desc",
        actor_id="author1",
        actor_role="cms_author",
    )
    pid = created["id"]
    svc1.store_idempotency(
        actor_id="author1",
        endpoint="POST:/api/v1/admin/cms/pages",
        idempotency_key="persist-key-1",
        payload_hash="hash-abc",
        response=created,
    )

    # 2. Simulate service restart with fresh PostgresCmsRepository & CmsService
    svc2 = CmsService(repo=PostgresCmsRepository(disposable_cms_dsn))
    loaded = svc2.get_admin_page(pid)
    assert loaded["slug"] == "persisted-home"
    assert loaded["version"] == 1

    # Idempotency survives restart
    replay = svc2.check_idempotency(
        actor_id="author1",
        endpoint="POST:/api/v1/admin/cms/pages",
        idempotency_key="persist-key-1",
        payload_hash="hash-abc",
    )
    assert replay is not None and replay["id"] == pid
    with pytest.raises(CmsError, match="mismatch"):
        svc2.check_idempotency(
            actor_id="author1",
            endpoint="POST:/api/v1/admin/cms/pages",
            idempotency_key="persist-key-1",
            payload_hash="hash-different",
        )

    # 3. Update creates revision 2; stale version fails and rolls back cleanly
    updated = svc2.update_page(
        page_id=pid,
        expected_version=1,
        blocks=[{"type": "paragraph", "text": "Rev 2"}, {"type": "image", "asset_id": media["id"]}],
        change_summary="Update 2",
        actor_id="author1",
        actor_role="cms_author",
    )
    assert updated["version"] == 2
    rev2_id = updated["current_revision_id"]

    with pytest.raises(CmsError, match="Version conflict"):
        svc2.update_page(
            page_id=pid,
            expected_version=1,
            blocks=[{"type": "paragraph", "text": "Stale"}],
            change_summary="Stale",
            actor_id="author1",
            actor_role="cms_author",
        )
    assert svc2.get_admin_page(pid)["version"] == 2

    # XSS rejection rolls back cleanly without incrementing version
    with pytest.raises(CmsError, match="script"):
        svc2.update_page(
            page_id=pid,
            expected_version=2,
            blocks=[{"type": "paragraph", "text": "<script>alert(1)</script>"}],
            change_summary="XSS",
            actor_id="author1",
            actor_role="cms_author",
        )
    assert svc2.get_admin_page(pid)["version"] == 2

    # 4. Workflow, Bangla approval, scheduled publish, preview, emergency unpublish, restore
    svc2.upsert_translation(
        revision_id=rev2_id,
        locale="bn-BD",
        title="হোম",
        localized_slug="persisted-home-bn",
        blocks_localized=[{"type": "paragraph", "text": "বাংলা"}],
        seo_title="হোম",
        seo_description="বিবরণ",
        actor_id="author1",
    )
    svc2.submit_for_review(page_id=pid, actor_id="author1", actor_role="cms_author")
    svc2.approve_page(page_id=pid, actor_id="reviewer1", actor_role="cms_reviewer")
    svc2.approve_bangla_translation(revision_id=rev2_id, actor_id="reviewer1", actor_role="cms_reviewer")
    due = datetime.now(timezone.utc) - timedelta(seconds=5)
    svc2.publish_page(
        page_id=pid,
        actor_id="publisher1",
        actor_role="cms_publisher",
        scheduled_publish_at=due,
        publish_locales=("en-US", "bn-BD"),
    )

    # Fresh instance runs due scheduled job
    svc3 = CmsService(repo=PostgresCmsRepository(disposable_cms_dsn))
    jobs = svc3.run_due_scheduled_jobs()
    assert jobs and jobs[0]["status"] == "SUCCEEDED"
    assert svc3.get_public_page(slug="persisted-home-bn", locale="bn-BD")["title"] == "হোম"

    # Single-use preview token across restarts
    tok = svc3.create_preview_token(page_id=pid, actor_id="author1", actor_role="cms_author")
    ex = svc3.exchange_preview_token(token=tok["token"], locale="en-US")
    assert ex["preview"] is True
    with pytest.raises(CmsError, match="consumed"):
        svc3.exchange_preview_token(token=tok["token"], locale="en-US")

    # Emergency unpublish & revision restore persisted
    svc3.emergency_unpublish(page_id=pid, reason="Audit check", actor_id="publisher1", actor_role="cms_publisher")
    assert svc3.get_public_status("persisted-home")["revoked"] is True
    restored = svc3.restore_revision(
        page_id=pid, target_revision_id=rev2_id, actor_id="author1", actor_role="cms_author"
    )
    assert restored["status"] == "DRAFT"
    assert svc3.list_audit_events()["total"] >= 5


class _FakeStorage:
    """Dict-backed object storage with the BFF backend protocol shape."""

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


_SHARED_STORAGE = _FakeStorage()


def _ensure_cms_schema(dsn: str) -> None:
    # Idempotent: safe whether or not the migration test has already run.
    with psycopg.connect(dsn, autocommit=True) as conn:
        apply_cms_migrations(conn)


def test_cms_media_listing_persists_across_service_restart(disposable_cms_dsn: str) -> None:
    _ensure_cms_schema(disposable_cms_dsn)
    # Upload through the PostgreSQL-backed service, then list via a fresh instance.
    svc1 = CmsService(repo=PostgresCmsRepository(disposable_cms_dsn), scanner_fn=lambda _d, _m: "CLEAN", storage_backend=_SHARED_STORAGE)
    png_bytes = b"\x89PNG\r\n\x1a\n" + b"\x00" * 32
    media = svc1.upload_and_scan_media(
        filename="list-check-banner.png",
        declared_mime="image/png",
        payload=png_bytes,
        alt_text_en="List Check Banner",
        alt_text_bn="তালিকা ব্যানার",
        actor_id="author1",
        actor_role="cms_author",
    )
    assert media["scan_status"] == "CLEAN"

    listed = svc1.list_media_assets()
    item = next((m for m in listed["items"] if m["id"] == media["id"]), None)
    assert item is not None
    assert item["filename"] == "list-check-banner.png"
    assert item["mime_type"] == "image/png"
    assert item["byte_size"] == len(png_bytes)
    assert item["visibility"] == "PUBLIC"
    assert item["scan_status"] == "CLEAN"
    assert item["alt_text_en"] == "List Check Banner"

    # Search filter exercises the filename_safe ILIKE clause.
    searched = svc1.list_media_assets(q="list-check")
    assert any(m["id"] == media["id"] for m in searched["items"])
    public_only = svc1.list_media_assets(visibility="PUBLIC")
    assert any(m["id"] == media["id"] for m in public_only["items"])
    admin_only = svc1.list_media_assets(visibility="ADMIN_ONLY")
    assert all(m["id"] != media["id"] for m in admin_only["items"])

    # Pagination contract is preserved.
    page = svc1.list_media_assets(offset=0, limit=1)
    assert page["total"] >= 1
    assert len(page["items"]) == 1

    # Fresh service instance against the same database still lists the asset.
    svc2 = CmsService(repo=PostgresCmsRepository(disposable_cms_dsn), storage_backend=_SHARED_STORAGE)
    relisted = svc2.list_media_assets(q="list-check")
    item2 = next((m for m in relisted["items"] if m["id"] == media["id"]), None)
    assert item2 is not None
    assert item2["filename"] == "list-check-banner.png"
    assert item2["alt_text_bn"] == "তালিকা ব্যানার"
    # Real stored bytes round-trip through object storage after restart.
    data, mime, _name = svc2.get_media_content_bytes(media["id"], public_only=True)
    assert data == png_bytes
    assert mime == "image/png"
    assert svc2.get_media_dto(media["id"])["cdn_url"] == f"/api/v1/public/cms/media/{media['id']}/content"


def test_cms_redirect_listing_persists_across_service_restart(disposable_cms_dsn: str) -> None:
    _ensure_cms_schema(disposable_cms_dsn)
    svc1 = CmsService(repo=PostgresCmsRepository(disposable_cms_dsn), scanner_fn=lambda _d, _m: "CLEAN", storage_backend=_SHARED_STORAGE)

    created = svc1.create_page(
        page_type="standard",
        slug="redirect-old-slug",
        title_en="Redirect Old",
        blocks=[{"type": "paragraph", "text": "Version one"}],
        actor_id="author1",
        actor_role="cms_author",
    )
    pid = created["id"]
    svc1.submit_for_review(page_id=pid, actor_id="author1", actor_role="cms_author")
    svc1.approve_page(page_id=pid, actor_id="reviewer1", actor_role="cms_reviewer")
    svc1.publish_page(page_id=pid, actor_id="publisher1", actor_role="cms_publisher")

    # New revision with a changed en-US localized slug, then the full workflow again.
    current_version = svc1.get_admin_page(pid)["version"]
    updated = svc1.update_page(
        page_id=pid,
        expected_version=current_version,
        blocks=[{"type": "paragraph", "text": "Version two"}],
        change_summary="Slug change",
        actor_id="author1",
        actor_role="cms_author",
    )
    rev2_id = updated["current_revision_id"]
    svc1.upsert_translation(
        revision_id=rev2_id,
        locale="en-US",
        title="Redirect New",
        localized_slug="redirect-new-slug",
        blocks_localized=[{"type": "paragraph", "text": "Version two"}],
        seo_title="Redirect New",
        seo_description="Version two",
        actor_id="author1",
    )
    svc1.submit_for_review(page_id=pid, actor_id="author1", actor_role="cms_author")
    svc1.approve_page(page_id=pid, actor_id="reviewer1", actor_role="cms_reviewer")
    svc1.publish_page(page_id=pid, actor_id="publisher1", actor_role="cms_publisher")

    redirects = svc1.list_slug_redirects()
    match = next(
        (r for r in redirects["items"] if r["from_slug"] == "redirect-old-slug"),
        None,
    )
    assert match is not None
    assert match["to_slug"] == "redirect-new-slug"
    assert match["status_code"] == 308

    # Fresh service instance against the same database still lists the redirect.
    svc2 = CmsService(repo=PostgresCmsRepository(disposable_cms_dsn))
    relisted = svc2.list_slug_redirects()
    match2 = next(
        (r for r in relisted["items"] if r["from_slug"] == "redirect-old-slug"),
        None,
    )
    assert match2 is not None
    assert match2["to_slug"] == "redirect-new-slug"


def test_cms_revision_listing_persists_and_is_page_scoped(disposable_cms_dsn: str) -> None:
    _ensure_cms_schema(disposable_cms_dsn)
    svc1 = CmsService(repo=PostgresCmsRepository(disposable_cms_dsn), scanner_fn=lambda _d, _m: "CLEAN", storage_backend=_SHARED_STORAGE)

    page_a = svc1.create_page(
        page_type="standard",
        slug="rev-scope-a",
        title_en="Revision Scope A",
        blocks=[{"type": "paragraph", "text": "A1"}],
        actor_id="author1",
        actor_role="cms_author",
    )
    pid_a = page_a["id"]
    for text in ("A2", "A3"):
        version = svc1.get_admin_page(pid_a)["version"]
        svc1.update_page(
            page_id=pid_a,
            expected_version=version,
            blocks=[{"type": "paragraph", "text": text}],
            change_summary=f"Update {text}",
            actor_id="author1",
            actor_role="cms_author",
        )

    page_b = svc1.create_page(
        page_type="standard",
        slug="rev-scope-b",
        title_en="Revision Scope B",
        blocks=[{"type": "paragraph", "text": "B1"}],
        actor_id="author1",
        actor_role="cms_author",
    )
    pid_b = page_b["id"]

    listed_a = svc1.list_page_revisions(page_id=pid_a)
    assert listed_a["total"] == 3
    assert {r["revision_number"] for r in listed_a["items"]} == {1, 2, 3}
    assert all(r["page_id"] == pid_a for r in listed_a["items"])

    listed_b = svc1.list_page_revisions(page_id=pid_b)
    assert listed_b["total"] == 1
    assert all(r["page_id"] == pid_b for r in listed_b["items"])

    # Pagination stays page-scoped.
    tail = svc1.list_page_revisions(page_id=pid_a, offset=2, limit=2)
    assert tail["total"] == 3
    assert len(tail["items"]) == 1
    assert tail["items"][0]["revision_number"] == 1

    # Fresh service instance against the same database still lists page A's revisions.
    svc2 = CmsService(repo=PostgresCmsRepository(disposable_cms_dsn))
    relisted = svc2.list_page_revisions(page_id=pid_a)
    assert relisted["total"] == 3
    assert all(r["page_id"] == pid_a for r in relisted["items"])

    # Unknown page is a 404, not an empty in-memory result.
    with pytest.raises(CmsError, match="not found"):
        svc2.list_page_revisions(page_id="00000000-0000-0000-0000-000000000000")


def test_cms2_module_methods_persist_across_service_restart(disposable_cms_dsn: str) -> None:
    _ensure_cms_schema(disposable_cms_dsn)
    svc1 = CmsService(repo=PostgresCmsRepository(disposable_cms_dsn), scanner_fn=lambda _d, _m: "CLEAN", storage_backend=_SHARED_STORAGE)
    png_bytes = b"\x89PNG\r\n\x1a\n" + b"\x00" * 32
    media = svc1.upload_and_scan_media(
        filename="module-media.png",
        declared_mime="image/png",
        payload=png_bytes,
        alt_text_en="Module Media",
        actor_id="editor1",
        actor_role="cms_editor",
    )
    created = svc1.create_page(
        page_type="article",
        slug="module-blog-post",
        title_en="Module Blog",
        blocks=[{"type": "paragraph", "text": "Post"}],
        actor_id="author1",
        actor_role="cms_author",
    )
    pid = created["id"]
    rev_id = created["current_revision_id"]
    items = [{"label": "Home", "url": "/"}, {"label": "Blog", "url": "/en/module-blog-post"}]
    svc1.upsert_navigation(
        location="public_header", items=items, actor_id="editor1", actor_role="cms_editor", publish=True
    )

    svc2 = CmsService(repo=PostgresCmsRepository(disposable_cms_dsn))

    # Dashboard aggregates read back from PostgreSQL.
    dash = svc2.dashboard_stats()
    assert dash["pages_by_type"].get("article", 0) >= 1
    assert dash["media_total"] >= 1

    # page_type filter is applied in SQL.
    blogs = svc2.list_admin_pages(page_type="article", limit=100)
    assert any(p["id"] == pid for p in blogs["items"])
    others = svc2.list_admin_pages(page_type="faq_collection", limit=100)
    assert all(p["id"] != pid for p in others["items"])

    # Admin navigation read returns the published draft row, public read matches.
    assert svc2.get_admin_navigation("public_header")["items"] == items
    assert svc2.get_public_navigation("public_header")["items"] == items

    # Revision detail round-trips blocks.
    detail = svc2.get_page_revision(page_id=pid, revision_id=rev_id)
    assert detail["blocks"] == [{"type": "paragraph", "text": "Post"}]
    with pytest.raises(CmsError, match="not found"):
        svc2.get_page_revision(page_id="00000000-0000-0000-0000-000000000000", revision_id=rev_id)

    # Media update persists across restart.
    updated = svc2.update_media_asset(
        asset_id=media["id"],
        actor_id="editor1",
        actor_role="cms_editor",
        alt_text_en="Module Media Updated",
        visibility="ADMIN_ONLY",
    )
    assert updated["alt_text_en"] == "Module Media Updated"
    svc3 = CmsService(repo=PostgresCmsRepository(disposable_cms_dsn))
    listed = svc3.list_media_assets(q="module-media")
    item = next(m for m in listed["items"] if m["id"] == media["id"])
    assert item["alt_text_en"] == "Module Media Updated"
    assert item["visibility"] == "ADMIN_ONLY"

    # Server-side audit filters hit the persisted audit table.
    created_events = svc3.list_audit_events(event_type="cms_page_created", limit=100)
    assert created_events["total"] >= 1
    assert all(e["event_type"] == "cms_page_created" for e in created_events["items"])
    by_actor = svc3.list_audit_events(actor="author1", limit=100)
    assert by_actor["total"] >= 1
    assert all(e["actor_id"] == "author1" for e in by_actor["items"])
