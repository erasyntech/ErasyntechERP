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
    svc1 = CmsService(repo=PostgresCmsRepository(disposable_cms_dsn), scanner_fn=lambda _d, _m: "CLEAN")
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
