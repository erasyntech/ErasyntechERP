"""PostgreSQL Control-Database Repository for Erasyntech CMS M1."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
import hashlib
from pathlib import Path
import re
import secrets
from typing import Any, Callable
from uuid import uuid4

import psycopg
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb

from .cms import (
    ALLOWED_IMAGE_MIMES,
    MAX_DOC_BYTES,
    MAX_IMAGE_BYTES,
    VALID_LOCALES,
    VALID_PAGE_TYPES,
    CmsError,
    _detect_magic_mime,
    _sanitize_blocks,
)


class PostgresCmsRepository:
    """Persistent PostgreSQL repository for CMS M1."""

    def __init__(self, dsn: str) -> None:
        self._dsn = dsn

    def _connect(self) -> psycopg.Connection[dict[str, Any]]:
        return psycopg.connect(self._dsn, row_factory=dict_row, connect_timeout=5)

    def _audit(
        self,
        conn: psycopg.Connection[dict[str, Any]],
        *,
        event_type: str,
        actor_id: str,
        actor_role: str,
        entity_type: str,
        entity_id: str,
        outcome: str,
        detail: dict[str, Any] | None = None,
    ) -> None:
        conn.execute(
            """
            insert into cms_audit_event (id, event_type, actor_id, actor_role, entity_type, entity_id, outcome, detail_json)
            values (%s, %s, %s, %s, %s, %s, %s, %s)
            """,
            (str(uuid4()), event_type, actor_id, actor_role, entity_type, entity_id, outcome, Jsonb(detail or {})),
        )

    def _record_workflow(
        self,
        conn: psycopg.Connection[dict[str, Any]],
        *,
        entity_type: str,
        entity_id: str,
        revision_id: str | None,
        from_state: str,
        to_state: str,
        actor_id: str,
        actor_role: str,
        note: str = "",
    ) -> None:
        conn.execute(
            """
            insert into cms_publishing_workflow
                (id, entity_type, entity_id, revision_id, from_state, to_state, actor_id, actor_role, decision_note)
            values (%s, %s, %s, %s, %s, %s, %s, %s, %s)
            """,
            (str(uuid4()), entity_type, entity_id, revision_id, from_state, to_state, actor_id, actor_role, note),
        )

    def _build_admin_page(
        self, conn: psycopg.Connection[dict[str, Any]], page_row: dict[str, Any]
    ) -> dict[str, Any]:
        rev_row = None
        trans: dict[str, Any] = {}
        cur_rev_id = page_row["current_revision_id"]
        if cur_rev_id:
            rev_row = conn.execute(
                "select * from cms_content_revision where id = %s", (cur_rev_id,)
            ).fetchone()
            tr_rows = conn.execute(
                "select * from cms_content_translation where revision_id = %s", (cur_rev_id,)
            ).fetchall()
            for tr in tr_rows:
                trans[tr["locale"]] = {
                    "title": tr["title"],
                    "localized_slug": tr["localized_slug"],
                    "excerpt": tr["excerpt"],
                    "blocks_localized": tr["blocks_localized_json"],
                    "seo_title": tr["seo_title"],
                    "seo_description": tr["seo_description"],
                    "completeness_pct": tr["completeness_pct"],
                    "translation_status": tr["translation_status"],
                    "bangla_approved_by": tr["bangla_approved_by"],
                    "og_image_asset_id": str(tr["og_image_asset_id"]) if tr["og_image_asset_id"] else None,
                }
        return {
            "id": str(page_row["id"]),
            "page_type": page_row["page_type"],
            "slug": page_row["slug"],
            "status": page_row["status"],
            "version": int(page_row["version"]),
            "current_revision_id": str(cur_rev_id) if cur_rev_id else None,
            "published_revision_id": str(page_row["published_revision_id"])
            if page_row["published_revision_id"]
            else None,
            "scheduled_publish_at": page_row["scheduled_publish_at"].isoformat()
            if page_row["scheduled_publish_at"]
            else None,
            "created_by": page_row["created_by"],
            "translations": trans,
            "blocks": rev_row["blocks_json"] if rev_row else [],
        }

    # ---- Idempotency ----
    def check_idempotency(
        self, *, actor_id: str, endpoint: str, idempotency_key: str, payload_hash: str
    ) -> dict[str, Any] | None:
        with self._connect() as conn:
            row = conn.execute(
                """
                select payload_hash, response_json
                  from cms_idempotency
                 where actor_id = %s and endpoint = %s and idempotency_key = %s
                """,
                (actor_id, endpoint, idempotency_key),
            ).fetchone()
        if not row:
            return None
        if row["payload_hash"] != payload_hash:
            raise CmsError("Idempotency-Key payload mismatch", 409, "idempotency_conflict")
        return dict(row["response_json"])

    def store_idempotency(
        self, *, actor_id: str, endpoint: str, idempotency_key: str, payload_hash: str, response: dict[str, Any]
    ) -> None:
        with self._connect() as conn, conn.transaction():
            conn.execute(
                """
                insert into cms_idempotency (actor_id, endpoint, idempotency_key, payload_hash, response_json)
                values (%s, %s, %s, %s, %s)
                on conflict (actor_id, endpoint, idempotency_key) do nothing
                """,
                (actor_id, endpoint, idempotency_key, payload_hash, Jsonb(response)),
            )

    # ---- Pages & Revisions ----
    def create_page(
        self,
        *,
        page_type: str,
        slug: str,
        title_en: str,
        blocks: list[dict[str, Any]],
        actor_id: str,
        actor_role: str,
        seo_title_en: str = "",
        seo_description_en: str = "",
        change_summary: str = "Initial draft",
    ) -> dict[str, Any]:
        if page_type not in VALID_PAGE_TYPES:
            raise CmsError(f"Invalid page_type: {page_type}", 422, "validation_error")
        clean_slug = slug.strip().strip("/").lower()
        if not clean_slug:
            raise CmsError(f"Invalid slug: {slug!r}", 409, "slug_conflict")
        clean_blocks = _sanitize_blocks(blocks)

        page_id = str(uuid4())
        rev_id = str(uuid4())
        with self._connect() as conn, conn.transaction():
            existing = conn.execute("select 1 from cms_page where slug = %s", (clean_slug,)).fetchone()
            if existing:
                raise CmsError(f"Slug already exists: {slug!r}", 409, "slug_conflict")
            conn.execute(
                """
                insert into cms_page (id, page_type, slug, status, version, current_revision_id, created_by)
                values (%s, %s, %s, 'DRAFT', 1, %s, %s)
                """,
                (page_id, page_type, clean_slug, rev_id, actor_id),
            )
            conn.execute(
                """
                insert into cms_content_revision (id, page_id, revision_number, blocks_json, change_summary, created_by)
                values (%s, %s, 1, %s, %s, %s)
                """,
                (rev_id, page_id, Jsonb(clean_blocks), change_summary, actor_id),
            )
            self._upsert_translation_in_tx(
                conn,
                revision_id=rev_id,
                locale="en-US",
                title=title_en,
                localized_slug=clean_slug,
                blocks_localized=clean_blocks,
                seo_title=seo_title_en or title_en,
                seo_description=seo_description_en,
                actor_id=actor_id,
            )
            self._audit(
                conn,
                event_type="cms_page_created",
                actor_id=actor_id,
                actor_role=actor_role,
                entity_type="cms_page",
                entity_id=page_id,
                outcome="allow",
                detail={"slug": clean_slug},
            )
            row = conn.execute("select * from cms_page where id = %s", (page_id,)).fetchone()
            return self._build_admin_page(conn, row)

    def update_page(
        self,
        *,
        page_id: str,
        expected_version: int,
        blocks: list[dict[str, Any]],
        change_summary: str,
        actor_id: str,
        actor_role: str,
    ) -> dict[str, Any]:
        clean_blocks = _sanitize_blocks(blocks)
        with self._connect() as conn, conn.transaction():
            page = conn.execute("select * from cms_page where id = %s for update", (page_id,)).fetchone()
            if not page:
                raise CmsError("Page not found", 404, "not_found")
            if int(page["version"]) != expected_version:
                raise CmsError(
                    f"Version conflict: expected {expected_version}, current {page['version']}",
                    409,
                    "version_conflict",
                )
            prev_rev_id = page["current_revision_id"]
            next_num = 1
            if prev_rev_id:
                prev_rev = conn.execute(
                    "select revision_number from cms_content_revision where id = %s", (prev_rev_id,)
                ).fetchone()
                if prev_rev:
                    next_num = int(prev_rev["revision_number"]) + 1
            new_rev_id = str(uuid4())
            conn.execute(
                """
                insert into cms_content_revision (id, page_id, revision_number, blocks_json, change_summary, created_by)
                values (%s, %s, %s, %s, %s, %s)
                """,
                (new_rev_id, page_id, next_num, Jsonb(clean_blocks), change_summary, actor_id),
            )
            if prev_rev_id:
                old_trs = conn.execute(
                    "select * from cms_content_translation where revision_id = %s", (prev_rev_id,)
                ).fetchall()
                for tr in old_trs:
                    loc = tr["locale"]
                    conn.execute(
                        """
                        insert into cms_content_translation
                            (id, revision_id, locale, title, localized_slug, excerpt, blocks_localized_json,
                             seo_title, seo_description, og_image_asset_id, completeness_pct, translation_status, updated_by)
                        values (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                        """,
                        (
                            str(uuid4()),
                            new_rev_id,
                            loc,
                            tr["title"],
                            tr["localized_slug"],
                            tr["excerpt"],
                            Jsonb(clean_blocks) if loc == "en-US" else Jsonb(tr["blocks_localized_json"]),
                            tr["seo_title"],
                            tr["seo_description"],
                            tr["og_image_asset_id"],
                            tr["completeness_pct"],
                            "IN_PROGRESS" if loc == "bn-BD" else tr["translation_status"],
                            actor_id,
                        ),
                    )
            updated = conn.execute(
                """
                update cms_page
                   set current_revision_id = %s,
                       status = 'DRAFT',
                       version = version + 1,
                       updated_at = now()
                 where id = %s and version = %s
                returning *
                """,
                (new_rev_id, page_id, expected_version),
            ).fetchone()
            if not updated:
                raise CmsError("Concurrent version conflict", 409, "version_conflict")
            self._audit(
                conn,
                event_type="cms_page_updated",
                actor_id=actor_id,
                actor_role=actor_role,
                entity_type="cms_page",
                entity_id=page_id,
                outcome="allow",
                detail={"revision_number": next_num, "version": int(updated["version"])},
            )
            return self._build_admin_page(conn, updated)

    def get_admin_page(self, page_id: str) -> dict[str, Any]:
        with self._connect() as conn:
            row = conn.execute("select * from cms_page where id = %s", (page_id,)).fetchone()
            if not row:
                raise CmsError("Page not found", 404, "not_found")
            return self._build_admin_page(conn, row)

    def list_admin_pages(
        self, *, offset: int = 0, limit: int = 25, status: str | None = None, page_type: str | None = None
    ) -> dict[str, Any]:
        clauses: list[str] = []
        params: list[Any] = []
        if status:
            clauses.append("status = %s")
            params.append(status)
        if page_type:
            clauses.append("page_type = %s")
            params.append(page_type)
        where = f"where {' and '.join(clauses)}" if clauses else ""
        with self._connect() as conn:
            total = conn.execute(f"select count(*) as c from cms_page {where}", params).fetchone()["c"]
            rows = conn.execute(
                f"select * from cms_page {where} order by created_at desc offset %s limit %s",
                [*params, offset, limit],
            ).fetchall()
            items = [self._build_admin_page(conn, r) for r in rows]
        return {"items": items, "total": int(total), "offset": offset, "limit": limit}

    def _upsert_translation_in_tx(
        self,
        conn: psycopg.Connection[dict[str, Any]],
        *,
        revision_id: str,
        locale: str,
        title: str,
        localized_slug: str,
        blocks_localized: list[dict[str, Any]],
        seo_title: str,
        seo_description: str,
        actor_id: str,
        excerpt: str = "",
        og_image_asset_id: str | None = None,
    ) -> dict[str, Any]:
        if locale not in VALID_LOCALES:
            raise CmsError(f"Unsupported locale: {locale}", 422, "validation_error")
        rev = conn.execute("select 1 from cms_content_revision where id = %s", (revision_id,)).fetchone()
        if not rev:
            raise CmsError("Revision not found", 404, "not_found")
        clean_blocks = _sanitize_blocks(blocks_localized)
        clean_loc_slug = localized_slug.strip().strip("/").lower()
        if not clean_loc_slug:
            raise CmsError("localized_slug is required", 422, "validation_error")

        checks = [bool(title.strip()), bool(clean_blocks), bool(seo_title.strip()), bool(seo_description.strip())]
        pct = int(round((sum(checks) / len(checks)) * 100))
        status = "COMPLETE" if pct == 100 else "IN_PROGRESS"

        conn.execute(
            """
            insert into cms_content_translation
                (id, revision_id, locale, title, localized_slug, excerpt, blocks_localized_json,
                 seo_title, seo_description, og_image_asset_id, completeness_pct, translation_status, updated_by)
            values (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            on conflict (revision_id, locale) do update set
                title = excluded.title,
                localized_slug = excluded.localized_slug,
                excerpt = excluded.excerpt,
                blocks_localized_json = excluded.blocks_localized_json,
                seo_title = excluded.seo_title,
                seo_description = excluded.seo_description,
                og_image_asset_id = excluded.og_image_asset_id,
                completeness_pct = excluded.completeness_pct,
                translation_status = excluded.translation_status,
                bangla_approved_by = null,
                bangla_approved_at = null,
                updated_by = excluded.updated_by,
                updated_at = now()
            """,
            (
                str(uuid4()),
                revision_id,
                locale,
                title.strip(),
                clean_loc_slug,
                excerpt,
                Jsonb(clean_blocks),
                seo_title.strip(),
                seo_description.strip(),
                og_image_asset_id,
                pct,
                status,
                actor_id,
            ),
        )
        return {"locale": locale, "completeness_pct": pct, "translation_status": status, "localized_slug": clean_loc_slug}

    def upsert_translation(self, **kwargs: Any) -> dict[str, Any]:
        with self._connect() as conn, conn.transaction():
            return self._upsert_translation_in_tx(conn, **kwargs)

    def approve_bangla_translation(self, *, revision_id: str, actor_id: str, actor_role: str) -> dict[str, Any]:
        with self._connect() as conn, conn.transaction():
            tr = conn.execute(
                "select * from cms_content_translation where revision_id = %s and locale = 'bn-BD'",
                (revision_id,),
            ).fetchone()
            if not tr:
                raise CmsError("bn-BD translation missing for revision", 422, "bangla_translation_missing")
            if int(tr["completeness_pct"]) < 100:
                raise CmsError(
                    "bn-BD translation must be 100% complete before editorial approval",
                    422,
                    "incomplete_translation",
                )
            conn.execute(
                """
                update cms_content_translation
                   set bangla_approved_by = %s,
                       bangla_approved_at = now(),
                       translation_status = 'VERIFIED',
                       updated_at = now()
                 where id = %s
                """,
                (actor_id, tr["id"]),
            )
            self._audit(
                conn,
                event_type="cms_bangla_approved",
                actor_id=actor_id,
                actor_role=actor_role,
                entity_type="cms_content_translation",
                entity_id=str(tr["id"]),
                outcome="allow",
                detail={"revision_id": revision_id},
            )
            return {"revision_id": revision_id, "locale": "bn-BD", "translation_status": "VERIFIED", "approved_by": actor_id}

    def upsert_navigation(
        self, *, location: str, items: list[dict[str, Any]], actor_id: str, actor_role: str, publish: bool = False
    ) -> dict[str, Any]:
        if location not in ("public_header", "public_footer", "portal_help"):
            raise CmsError(f"Invalid navigation location: {location}", 422, "validation_error")
        status = "PUBLISHED" if publish else "DRAFT"
        with self._connect() as conn, conn.transaction():
            row = conn.execute(
                """
                insert into cms_navigation_menu (id, location, items_json, status, version, updated_by)
                values (%s, %s, %s, %s, 1, %s)
                on conflict (location) do update set
                    items_json = excluded.items_json,
                    status = excluded.status,
                    version = cms_navigation_menu.version + 1,
                    updated_by = excluded.updated_by,
                    updated_at = now()
                returning *
                """,
                (str(uuid4()), location, Jsonb(items), status, actor_id),
            ).fetchone()
            self._audit(
                conn,
                event_type="cms_navigation_updated",
                actor_id=actor_id,
                actor_role=actor_role,
                entity_type="cms_navigation_menu",
                entity_id=location,
                outcome="allow",
                detail={"status": status, "version": int(row["version"])},
            )
            return {
                "location": location,
                "items": row["items_json"],
                "status": row["status"],
                "version": int(row["version"]),
                "updated_by": row["updated_by"],
                "updated_at": row["updated_at"].isoformat(),
            }

    def get_public_navigation(self, location: str) -> dict[str, Any]:
        with self._connect() as conn:
            row = conn.execute(
                "select items_json, status from cms_navigation_menu where location = %s", (location,)
            ).fetchone()
        if not row or row["status"] != "PUBLISHED":
            return {"location": location, "items": []}
        return {"location": location, "items": row["items_json"]}

    def localization_completeness_report(self) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                """
                select p.id as page_id, p.slug, p.status,
                       t.completeness_pct, t.translation_status, t.bangla_approved_by
                  from cms_page p
                  left join cms_content_translation t
                    on t.revision_id = p.current_revision_id and t.locale = 'bn-BD'
                 order by p.created_at desc
                """
            ).fetchall()
        return [
            {
                "page_id": str(r["page_id"]),
                "slug": r["slug"],
                "status": r["status"],
                "bn_completeness_pct": int(r["completeness_pct"]) if r["completeness_pct"] is not None else 0,
                "bn_status": r["translation_status"] or "MISSING",
                "bangla_approved": bool(r["bangla_approved_by"]),
            }
            for r in rows
        ]

    # ---- Media ----
    def upload_and_scan_media(
        self,
        *,
        filename: str,
        declared_mime: str,
        payload: bytes,
        alt_text_en: str,
        alt_text_bn: str = "",
        visibility: str = "PUBLIC",
        actor_id: str,
        actor_role: str,
        scanner_fn: Callable[[bytes, str], str] | None,
        storage_backend: Any | None = None,
    ) -> dict[str, Any]:
        mime = _detect_magic_mime(payload, declared_mime)
        max_bytes = MAX_IMAGE_BYTES if mime in ALLOWED_IMAGE_MIMES else MAX_DOC_BYTES
        if len(payload) == 0 or len(payload) > max_bytes:
            raise CmsError(f"File size out of bounds (max {max_bytes} bytes)", 413, "payload_too_large")
        if visibility not in ("PUBLIC", "ADMIN_ONLY"):
            raise CmsError("Invalid visibility", 422, "validation_error")

        asset_id = str(uuid4())
        safe_name = re.sub(r"[^a-zA-Z0-9._-]", "_", Path(filename).name)[:120] or "asset"
        digest = hashlib.sha256(payload).hexdigest()

        with self._connect() as conn, conn.transaction():
            conn.execute(
                """
                insert into cms_media_asset
                    (id, filename_safe, mime_type, byte_size, sha256, storage_key, alt_text_en, alt_text_bn,
                     scan_status, visibility, uploaded_by)
                values (%s, %s, %s, %s, %s, %s, %s, %s, 'PENDING', %s, %s)
                """,
                (
                    asset_id,
                    safe_name,
                    mime,
                    len(payload),
                    digest,
                    f"quarantine/{asset_id}/{safe_name}",
                    alt_text_en.strip(),
                    alt_text_bn.strip(),
                    visibility,
                    actor_id,
                ),
            )

        if scanner_fn is None:
            with self._connect() as conn, conn.transaction():
                conn.execute("update cms_media_asset set scan_status = 'QUARANTINED' where id = %s", (asset_id,))
                self._audit(
                    conn,
                    event_type="cms_media_scan_unavailable",
                    actor_id=actor_id,
                    actor_role=actor_role,
                    entity_type="cms_media_asset",
                    entity_id=asset_id,
                    outcome="deny",
                    detail={"reason": "scanner_not_configured"},
                )
            raise CmsError(
                "Media antivirus scanner not configured; asset quarantined",
                503,
                "scanner_unavailable",
            )

        try:
            outcome = scanner_fn(payload, mime)
        except Exception as exc:
            with self._connect() as conn, conn.transaction():
                conn.execute("update cms_media_asset set scan_status = 'REJECTED' where id = %s", (asset_id,))
                self._audit(
                    conn,
                    event_type="cms_media_scan_failed",
                    actor_id=actor_id,
                    actor_role=actor_role,
                    entity_type="cms_media_asset",
                    entity_id=asset_id,
                    outcome="deny",
                    detail={"reason": str(exc)},
                )
            raise CmsError("Media scan failed closed; asset rejected", 422, "media_scan_failed") from exc

        if outcome != "CLEAN":
            with self._connect() as conn, conn.transaction():
                conn.execute("update cms_media_asset set scan_status = 'REJECTED' where id = %s", (asset_id,))
                self._audit(
                    conn,
                    event_type="cms_media_rejected",
                    actor_id=actor_id,
                    actor_role=actor_role,
                    entity_type="cms_media_asset",
                    entity_id=asset_id,
                    outcome="deny",
                    detail={"scan_outcome": outcome},
                )
            raise CmsError("Media failed security scan and was rejected", 422, "media_rejected")

        # Persist real bytes to object storage before promotion. No storage
        # backend in PostgreSQL mode means no fabricated delivery URL: fail closed.
        final_key = f"cms-media/{asset_id}/{safe_name}"
        if storage_backend is None:
            with self._connect() as conn, conn.transaction():
                conn.execute("update cms_media_asset set scan_status = 'QUARANTINED' where id = %s", (asset_id,))
                self._audit(
                    conn,
                    event_type="cms_media_storage_unavailable",
                    actor_id=actor_id,
                    actor_role=actor_role,
                    entity_type="cms_media_asset",
                    entity_id=asset_id,
                    outcome="deny",
                    detail={"reason": "storage_backend_not_configured"},
                )
            raise CmsError("Media object storage unavailable; asset quarantined", 503, "storage_unavailable")
        try:
            storage_backend.put_bytes(final_key, payload, mime)
        except Exception as exc:
            with self._connect() as conn, conn.transaction():
                conn.execute("update cms_media_asset set scan_status = 'QUARANTINED' where id = %s", (asset_id,))
                self._audit(
                    conn,
                    event_type="cms_media_storage_unavailable",
                    actor_id=actor_id,
                    actor_role=actor_role,
                    entity_type="cms_media_asset",
                    entity_id=asset_id,
                    outcome="deny",
                    detail={"reason": type(exc).__name__},
                )
            raise CmsError("Media object storage unavailable; asset quarantined", 503, "storage_unavailable") from exc

        cdn_url = f"/api/v1/public/cms/media/{asset_id}/content" if visibility == "PUBLIC" else None
        with self._connect() as conn, conn.transaction():
            conn.execute(
                """
                update cms_media_asset
                   set scan_status = 'CLEAN',
                       storage_key = %s,
                       cdn_url = %s,
                       updated_at = now()
                 where id = %s
                """,
                (final_key, cdn_url, asset_id),
            )
            self._audit(
                conn,
                event_type="cms_media_promoted",
                actor_id=actor_id,
                actor_role=actor_role,
                entity_type="cms_media_asset",
                entity_id=asset_id,
                outcome="allow",
                detail={"mime": mime, "visibility": visibility},
            )
        return self.get_media_dto(asset_id)

    def quarantine_or_delete_media(
        self, *, asset_id: str, actor_id: str, actor_role: str, revalidate_fn: Callable[[list[str]], bool]
    ) -> dict[str, Any]:
        with self._connect() as conn, conn.transaction():
            row = conn.execute(
                """
                update cms_media_asset
                   set scan_status = 'QUARANTINED', is_deleted = true, cdn_url = null, updated_at = now()
                 where id = %s
                returning id
                """,
                (asset_id,),
            ).fetchone()
            if not row:
                raise CmsError("Media asset not found", 404, "not_found")
            self._audit(
                conn,
                event_type="cms_media_quarantined",
                actor_id=actor_id,
                actor_role=actor_role,
                entity_type="cms_media_asset",
                entity_id=asset_id,
                outcome="allow",
            )
        revalidate_fn([f"cms-media:{asset_id}"])
        return self.get_media_dto(asset_id)

    def get_media_dto(self, asset_id: str) -> dict[str, Any]:
        with self._connect() as conn:
            r = conn.execute("select * from cms_media_asset where id = %s", (asset_id,)).fetchone()
        if not r:
            raise CmsError("Media asset not found", 404, "not_found")
        return {
            "id": str(r["id"]),
            "filename_safe": r["filename_safe"],
            "mime_type": r["mime_type"],
            "byte_size": int(r["byte_size"]),
            "scan_status": r["scan_status"],
            "visibility": r["visibility"],
            "cdn_url": r["cdn_url"] if r["scan_status"] == "CLEAN" and not r["is_deleted"] else None,
            "alt_text_en": r["alt_text_en"],
            "alt_text_bn": r["alt_text_bn"],
            "exif_stripped": r["mime_type"] in ALLOWED_IMAGE_MIMES and r["scan_status"] == "CLEAN",
            "is_deleted": bool(r["is_deleted"]),
        }

    def get_media_content(
        self, asset_id: str, *, public_only: bool, storage_backend: Any | None
    ) -> tuple[bytes, str, str]:
        with self._connect() as conn:
            r = conn.execute("select * from cms_media_asset where id = %s", (asset_id,)).fetchone()
        if not r or r["is_deleted"] or r["scan_status"] != "CLEAN":
            raise CmsError("Media asset not found", 404, "not_found")
        if public_only and r["visibility"] != "PUBLIC":
            raise CmsError("Media asset is not publicly available", 404, "not_found")
        if storage_backend is None:
            raise CmsError("Media object storage unavailable", 503, "storage_unavailable")
        if not str(r["storage_key"]).startswith("cms-media/"):
            raise CmsError("Media asset not found", 404, "not_found")
        try:
            data = storage_backend.get_bytes(r["storage_key"])
        except Exception as exc:
            raise CmsError("Media asset not found", 404, "not_found") from exc
        return data, r["mime_type"], r["filename_safe"]

    def _validate_referenced_media_clean(
        self, conn: psycopg.Connection[dict[str, Any]], rev_row: dict[str, Any]
    ) -> None:
        asset_ids: set[str] = set()
        for blk in rev_row["blocks_json"] or []:
            if isinstance(blk, dict) and blk.get("asset_id"):
                asset_ids.add(str(blk["asset_id"]))
        tr_rows = conn.execute(
            "select og_image_asset_id from cms_content_translation where revision_id = %s and og_image_asset_id is not null",
            (rev_row["id"],),
        ).fetchall()
        for tr in tr_rows:
            asset_ids.add(str(tr["og_image_asset_id"]))
        for aid in asset_ids:
            m = conn.execute("select * from cms_media_asset where id = %s", (aid,)).fetchone()
            if (
                not m
                or m["scan_status"] != "CLEAN"
                or m["is_deleted"]
                or not str(m["alt_text_en"]).strip()
                or not str(m["storage_key"]).startswith("cms-media/")
            ):
                raise CmsError(f"Referenced media asset {aid} is not CLEAN/publishable", 409, "media_not_clean")

    # ---- Workflow, Schedule, Emergency Unpublish & Restore ----
    def permanently_delete_draft(self, *, page_id: str, actor_id: str, actor_role: str) -> dict[str, Any]:
        with self._connect() as conn, conn.transaction():
            page = conn.execute("select * from cms_page where id = %s for update", (page_id,)).fetchone()
            if not page:
                raise CmsError("Page not found", 404, "not_found")
            if page["status"] not in ("DRAFT", "ARCHIVED"):
                raise CmsError("Only DRAFT or ARCHIVED pages can be permanently deleted", 409, "invalid_state")
            prev_status = page["status"]
            tokens_deleted = conn.execute("delete from cms_preview_token where page_id = %s", (page_id,)).rowcount
            revs = conn.execute("select id from cms_content_revision where page_id = %s", (page_id,)).fetchall()
            rev_ids = [r["id"] for r in revs]
            translations_deleted = 0
            for rid in rev_ids:
                translations_deleted += conn.execute(
                    "delete from cms_content_translation where revision_id = %s", (rid,)
                ).rowcount
            revisions_deleted = conn.execute(
                "delete from cms_content_revision where page_id = %s", (page_id,)
            ).rowcount
            conn.execute("delete from cms_page where id = %s", (page_id,))
            self._audit(
                conn,
                event_type="cms_draft_permanently_deleted",
                actor_id=actor_id,
                actor_role=actor_role,
                entity_type="cms_page",
                entity_id=page_id,
                outcome="success",
                detail={
                    "previous_status": prev_status,
                    "preview_tokens_deleted": tokens_deleted,
                    "translations_deleted": translations_deleted,
                    "revisions_deleted": revisions_deleted,
                },
            )
            return {
                "deleted": True,
                "page_id": page_id,
                "previous_status": prev_status,
                "preview_tokens_deleted": tokens_deleted,
                "translations_deleted": translations_deleted,
                "revisions_deleted": revisions_deleted,
            }

    def delete_draft(self, *, page_id: str, actor_id: str, actor_role: str) -> dict[str, Any]:
        with self._connect() as conn, conn.transaction():
            page = conn.execute("select * from cms_page where id = %s for update", (page_id,)).fetchone()
            if not page:
                raise CmsError("Page not found", 404, "not_found")
            if page["status"] == "ARCHIVED":
                return self._build_admin_page(conn, page)
            if page["status"] != "DRAFT":
                raise CmsError("Only DRAFT pages can be deleted", 409, "invalid_state")
            rev_id = str(page["current_revision_id"]) if page["current_revision_id"] else None
            updated = conn.execute(
                "update cms_page set status = 'ARCHIVED', version = version + 1, updated_at = now() where id = %s returning *",
                (page_id,),
            ).fetchone()
            self._record_workflow(
                conn,
                entity_type="cms_page",
                entity_id=page_id,
                revision_id=rev_id,
                from_state="DRAFT",
                to_state="ARCHIVED",
                actor_id=actor_id,
                actor_role=actor_role,
                note="draft_deleted",
            )
            self._audit(
                conn,
                event_type="cms_draft_deleted",
                actor_id=actor_id,
                actor_role=actor_role,
                entity_type="cms_page",
                entity_id=page_id,
                outcome="success",
                detail={"from_state": "DRAFT", "to_state": "ARCHIVED"},
            )
            return self._build_admin_page(conn, updated)

    def submit_for_review(self, *, page_id: str, actor_id: str, actor_role: str) -> dict[str, Any]:
        with self._connect() as conn, conn.transaction():
            page = conn.execute("select * from cms_page where id = %s for update", (page_id,)).fetchone()
            if not page or page["status"] != "DRAFT" or not page["current_revision_id"]:
                raise CmsError("Only DRAFT pages can be submitted for review", 409, "invalid_state")
            rev_id = str(page["current_revision_id"])
            conn.execute("update cms_content_revision set submitted_by = %s where id = %s", (actor_id, rev_id))
            updated = conn.execute(
                "update cms_page set status = 'IN_REVIEW', version = version + 1, updated_at = now() where id = %s returning *",
                (page_id,),
            ).fetchone()
            self._record_workflow(
                conn,
                entity_type="cms_page",
                entity_id=page_id,
                revision_id=rev_id,
                from_state="DRAFT",
                to_state="IN_REVIEW",
                actor_id=actor_id,
                actor_role=actor_role,
            )
            self._audit(
                conn,
                event_type="cms_page_submitted",
                actor_id=actor_id,
                actor_role=actor_role,
                entity_type="cms_page",
                entity_id=page_id,
                outcome="success",
                detail={"revision_id": rev_id, "from_state": "DRAFT", "to_state": "IN_REVIEW"},
            )
            return self._build_admin_page(conn, updated)

    def reject_page(self, *, page_id: str, actor_id: str, actor_role: str, note: str) -> dict[str, Any]:
        reason = (note or "").strip()
        if not reason:
            raise CmsError("Rejection reason is required", 400, "reason_required")
        with self._connect() as conn, conn.transaction():
            page = conn.execute("select * from cms_page where id = %s for update", (page_id,)).fetchone()
            if not page or page["status"] != "IN_REVIEW" or not page["current_revision_id"]:
                raise CmsError("Only IN_REVIEW pages can be rejected", 409, "invalid_state")
            rev_id = str(page["current_revision_id"])
            rev = conn.execute("select * from cms_content_revision where id = %s", (rev_id,)).fetchone()
            if actor_id in (rev["created_by"], rev["submitted_by"]):
                self._audit(
                    conn,
                    event_type="cms_four_eyes_violation",
                    actor_id=actor_id,
                    actor_role=actor_role,
                    entity_type="cms_page",
                    entity_id=page_id,
                    outcome="denied",
                    detail={"action": "reject"},
                )
                raise CmsError("Four-eyes violation: author/submitter cannot reject own revision", 403, "four_eyes_violation")
            updated = conn.execute(
                "update cms_page set status = 'DRAFT', version = version + 1, updated_at = now() where id = %s returning *",
                (page_id,),
            ).fetchone()
            self._record_workflow(
                conn,
                entity_type="cms_page",
                entity_id=page_id,
                revision_id=rev_id,
                from_state="IN_REVIEW",
                to_state="DRAFT",
                actor_id=actor_id,
                actor_role=actor_role,
                note=reason,
            )
            self._audit(
                conn,
                event_type="cms_page_rejected",
                actor_id=actor_id,
                actor_role=actor_role,
                entity_type="cms_page",
                entity_id=page_id,
                outcome="success",
                detail={"revision_id": rev_id, "from_state": "IN_REVIEW", "to_state": "DRAFT", "reason": reason},
            )
            return self._build_admin_page(conn, updated)

    def approve_page(self, *, page_id: str, actor_id: str, actor_role: str, note: str = "") -> dict[str, Any]:
        with self._connect() as conn, conn.transaction():
            page = conn.execute("select * from cms_page where id = %s for update", (page_id,)).fetchone()
            if not page or page["status"] != "IN_REVIEW" or not page["current_revision_id"]:
                raise CmsError("Only IN_REVIEW pages can be approved", 409, "invalid_state")
            rev = conn.execute(
                "select * from cms_content_revision where id = %s", (page["current_revision_id"],)
            ).fetchone()
            if actor_id in (rev["created_by"], rev["submitted_by"]):
                self._audit(
                    conn,
                    event_type="cms_four_eyes_violation",
                    actor_id=actor_id,
                    actor_role=actor_role,
                    entity_type="cms_page",
                    entity_id=page_id,
                    outcome="deny",
                )
                raise CmsError(
                    "Four-eyes violation: author/submitter cannot approve own revision", 403, "four_eyes_violation"
                )
            self._validate_referenced_media_clean(conn, rev)
            updated = conn.execute(
                "update cms_page set status = 'APPROVED', version = version + 1, updated_at = now() where id = %s returning *",
                (page_id,),
            ).fetchone()
            self._record_workflow(
                conn,
                entity_type="cms_page",
                entity_id=page_id,
                revision_id=str(rev["id"]),
                from_state="IN_REVIEW",
                to_state="APPROVED",
                actor_id=actor_id,
                actor_role=actor_role,
                note=note,
            )
            self._audit(
                conn,
                event_type="cms_page_approved",
                actor_id=actor_id,
                actor_role=actor_role,
                entity_type="cms_page",
                entity_id=page_id,
                outcome="success",
                detail={"revision_id": str(rev["id"]), "from_state": "IN_REVIEW", "to_state": "APPROVED"},
            )
            return self._build_admin_page(conn, updated)

    def publish_page(
        self,
        *,
        page_id: str,
        actor_id: str,
        actor_role: str,
        scheduled_publish_at: datetime | None = None,
        publish_locales: tuple[str, ...] = ("en-US",),
        revalidate_fn: Callable[[list[str]], bool],
    ) -> dict[str, Any]:
        with self._connect() as conn, conn.transaction():
            page = conn.execute("select * from cms_page where id = %s for update", (page_id,)).fetchone()
            if not page or page["status"] != "APPROVED" or not page["current_revision_id"]:
                raise CmsError("Only APPROVED pages can be published", 409, "invalid_state")
            rev = conn.execute(
                "select * from cms_content_revision where id = %s", (page["current_revision_id"],)
            ).fetchone()
            if actor_id in (rev["created_by"], rev["submitted_by"]):
                self._audit(
                    conn,
                    event_type="cms_four_eyes_violation",
                    actor_id=actor_id,
                    actor_role=actor_role,
                    entity_type="cms_page",
                    entity_id=page_id,
                    outcome="deny",
                    detail={"action": "publish"},
                )
                raise CmsError(
                    "Four-eyes violation: author/submitter cannot publish own revision", 403, "four_eyes_violation"
                )
            self._validate_referenced_media_clean(conn, rev)
            if "bn-BD" in publish_locales:
                bn_tr = conn.execute(
                    "select bangla_approved_by from cms_content_translation where revision_id = %s and locale = 'bn-BD'",
                    (rev["id"],),
                ).fetchone()
                if not bn_tr or not bn_tr["bangla_approved_by"]:
                    raise CmsError(
                        "bn-BD publication blocked: Bangla editorial approval (G-14) required",
                        422,
                        "bangla_review_required",
                    )

            if scheduled_publish_at is not None:
                utc_dt = scheduled_publish_at.astimezone(timezone.utc)
                updated = conn.execute(
                    "update cms_page set scheduled_publish_at = %s, updated_at = now() where id = %s returning *",
                    (utc_dt, page_id),
                ).fetchone()
                conn.execute(
                    """
                    insert into cms_scheduled_job (id, page_id, revision_id, scheduled_publish_at, status)
                    values (%s, %s, %s, %s, 'PENDING')
                    """,
                    (str(uuid4()), page_id, str(rev["id"]), utc_dt),
                )
                self._audit(
                    conn,
                    event_type="cms_publish_scheduled",
                    actor_id=actor_id,
                    actor_role=actor_role,
                    entity_type="cms_page",
                    entity_id=page_id,
                    outcome="allow",
                    detail={"scheduled_publish_at_utc": utc_dt.isoformat()},
                )
                return self._build_admin_page(conn, updated)

            return self._execute_publish_in_tx(
                conn, page=page, rev=rev, actor_id=actor_id, actor_role=actor_role, revalidate_fn=revalidate_fn
            )

    def _execute_publish_in_tx(
        self,
        conn: psycopg.Connection[dict[str, Any]],
        *,
        page: dict[str, Any],
        rev: dict[str, Any],
        actor_id: str,
        actor_role: str,
        revalidate_fn: Callable[[list[str]], bool],
    ) -> dict[str, Any]:
        if page["published_revision_id"]:
            old_trs = conn.execute(
                "select locale, localized_slug from cms_content_translation where revision_id = %s",
                (page["published_revision_id"],),
            ).fetchall()
            new_trs = conn.execute(
                "select locale, localized_slug from cms_content_translation where revision_id = %s",
                (rev["id"],),
            ).fetchall()
            old_map = {r["locale"]: r["localized_slug"] for r in old_trs}
            for nr in new_trs:
                loc = nr["locale"]
                if loc in old_map and old_map[loc] != nr["localized_slug"]:
                    conn.execute(
                        """
                        insert into cms_slug_redirect (id, locale, old_slug, new_slug, status_code)
                        values (%s, %s, %s, %s, 308)
                        on conflict (locale, old_slug) do update set new_slug = excluded.new_slug
                        """,
                        (str(uuid4()), loc, old_map[loc], nr["localized_slug"]),
                    )
        conn.execute("delete from cms_emergency_unpublish_blocklist where slug = %s", (page["slug"],))
        updated = conn.execute(
            """
            update cms_page
               set published_revision_id = %s,
                   status = 'PUBLISHED',
                   version = version + 1,
                   updated_at = now()
             where id = %s
            returning *
            """,
            (rev["id"], page["id"]),
        ).fetchone()
        revalidated = revalidate_fn([f"cms-page:{page['slug']}", "cms-nav"])
        self._record_workflow(
            conn,
            entity_type="cms_page",
            entity_id=str(page["id"]),
            revision_id=str(rev["id"]),
            from_state="APPROVED",
            to_state="PUBLISHED",
            actor_id=actor_id,
            actor_role=actor_role,
        )
        self._audit(
            conn,
            event_type="cms_page_published",
            actor_id=actor_id,
            actor_role=actor_role,
            entity_type="cms_page",
            entity_id=str(page["id"]),
            outcome="allow",
            detail={"revalidated": revalidated, "revision_id": str(rev["id"])},
        )
        return self._build_admin_page(conn, updated)

    def run_due_scheduled_jobs(
        self, *, now_utc: datetime | None = None, revalidate_fn: Callable[[list[str]], bool]
    ) -> list[dict[str, Any]]:
        now = (now_utc or datetime.now(timezone.utc)).astimezone(timezone.utc)
        results: list[dict[str, Any]] = []
        with self._connect() as conn:
            jobs = conn.execute(
                """
                select * from cms_scheduled_job
                 where status in ('PENDING', 'RETRYING')
                   and scheduled_publish_at <= %s
                   and (next_retry_at is null or next_retry_at <= %s)
                """,
                (now, now),
            ).fetchall()
        for job in jobs:
            attempts = int(job["attempts"]) + 1
            try:
                with self._connect() as conn, conn.transaction():
                    page = conn.execute("select * from cms_page where id = %s for update", (job["page_id"],)).fetchone()
                    rev = conn.execute(
                        "select * from cms_content_revision where id = %s", (job["revision_id"],)
                    ).fetchone()
                    if not page or not rev or page["status"] != "APPROVED":
                        raise CmsError("Page no longer in APPROVED state", 409, "invalid_state")
                    self._execute_publish_in_tx(
                        conn, page=page, rev=rev, actor_id="scheduler", actor_role="system", revalidate_fn=revalidate_fn
                    )
                    conn.execute(
                        "update cms_scheduled_job set status = 'SUCCEEDED', attempts = %s, completed_at = %s where id = %s",
                        (attempts, now, job["id"]),
                    )
                results.append({"job_id": str(job["id"]), "status": "SUCCEEDED"})
            except Exception as exc:
                status = "FAILED" if attempts >= 3 else "RETRYING"
                alert_sent = attempts >= 3
                next_retry = None if alert_sent else now + timedelta(seconds=30 * attempts)
                with self._connect() as conn, conn.transaction():
                    conn.execute(
                        """
                        update cms_scheduled_job
                           set status = %s, attempts = %s, last_error = %s, next_retry_at = %s, alert_sent = %s
                         where id = %s
                        """,
                        (status, attempts, str(exc), next_retry, alert_sent, job["id"]),
                    )
                results.append({"job_id": str(job["id"]), "status": status, "alert_sent": alert_sent})
        return results

    def emergency_unpublish(
        self,
        *,
        page_id: str,
        reason: str,
        actor_id: str,
        actor_role: str,
        revalidate_fn: Callable[[list[str]], bool],
    ) -> dict[str, Any]:
        if not reason.strip():
            raise CmsError("Emergency unpublish requires a reason", 422, "validation_error")
        with self._connect() as conn, conn.transaction():
            page = conn.execute("select * from cms_page where id = %s for update", (page_id,)).fetchone()
            if not page or page["status"] != "PUBLISHED":
                raise CmsError("Only PUBLISHED pages can be emergency-unpublished", 409, "invalid_state")
            updated = conn.execute(
                """
                update cms_page
                   set status = 'ARCHIVED', published_revision_id = null, version = version + 1, updated_at = now()
                 where id = %s
                returning *
                """,
                (page_id,),
            ).fetchone()
            conn.execute(
                """
                insert into cms_emergency_unpublish_blocklist (slug, page_id, reason, actor_id)
                values (%s, %s, %s, %s)
                on conflict (slug) do update set reason = excluded.reason, actor_id = excluded.actor_id, revoked_at = now()
                """,
                (page["slug"], page_id, reason.strip(), actor_id),
            )
            conn.execute(
                "update cms_preview_token set revoked_at = now() where page_id = %s and revoked_at is null",
                (page_id,),
            )
            revalidated = revalidate_fn([f"cms-page:{page['slug']}"])
            self._record_workflow(
                conn,
                entity_type="cms_page",
                entity_id=page_id,
                revision_id=str(page["current_revision_id"]) if page["current_revision_id"] else None,
                from_state="PUBLISHED",
                to_state="ARCHIVED",
                actor_id=actor_id,
                actor_role=actor_role,
                note=f"EMERGENCY_UNPUBLISH: {reason.strip()}",
            )
            self._audit(
                conn,
                event_type="cms_emergency_unpublish",
                actor_id=actor_id,
                actor_role=actor_role,
                entity_type="cms_page",
                entity_id=page_id,
                outcome="allow",
                detail={"slug": page["slug"], "reason": reason.strip(), "revalidated": revalidated},
            )
            return self._build_admin_page(conn, updated)

    def restore_revision(
        self, *, page_id: str, target_revision_id: str, actor_id: str, actor_role: str
    ) -> dict[str, Any]:
        with self._connect() as conn, conn.transaction():
            page = conn.execute("select * from cms_page where id = %s for update", (page_id,)).fetchone()
            target_rev = conn.execute(
                "select * from cms_content_revision where id = %s and page_id = %s",
                (target_revision_id, page_id),
            ).fetchone()
            if not page or not target_rev:
                raise CmsError("Target revision not found for page", 404, "not_found")
            cur_rev = conn.execute(
                "select revision_number from cms_content_revision where id = %s",
                (page["current_revision_id"],),
            ).fetchone()
            new_rev_id = str(uuid4())
            conn.execute(
                """
                insert into cms_content_revision
                    (id, page_id, revision_number, restored_from_revision_id, blocks_json, change_summary, created_by)
                values (%s, %s, %s, %s, %s, %s, %s)
                """,
                (
                    new_rev_id,
                    page_id,
                    int(cur_rev["revision_number"]) + 1,
                    target_revision_id,
                    Jsonb(target_rev["blocks_json"]),
                    f"Restored from revision {target_rev['revision_number']}",
                    actor_id,
                ),
            )
            trs = conn.execute(
                "select * from cms_content_translation where revision_id = %s", (target_revision_id,)
            ).fetchall()
            for tr in trs:
                loc = tr["locale"]
                conn.execute(
                    """
                    insert into cms_content_translation
                        (id, revision_id, locale, title, localized_slug, excerpt, blocks_localized_json,
                         seo_title, seo_description, og_image_asset_id, completeness_pct, translation_status, updated_by)
                    values (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                    """,
                    (
                        str(uuid4()),
                        new_rev_id,
                        loc,
                        tr["title"],
                        tr["localized_slug"],
                        tr["excerpt"],
                        Jsonb(tr["blocks_localized_json"]),
                        tr["seo_title"],
                        tr["seo_description"],
                        tr["og_image_asset_id"],
                        tr["completeness_pct"],
                        "IN_PROGRESS" if loc == "bn-BD" else tr["translation_status"],
                        actor_id,
                    ),
                )
            updated = conn.execute(
                """
                update cms_page
                   set current_revision_id = %s, status = 'DRAFT', version = version + 1, updated_at = now()
                 where id = %s
                returning *
                """,
                (new_rev_id, page_id),
            ).fetchone()
            self._audit(
                conn,
                event_type="cms_revision_restored",
                actor_id=actor_id,
                actor_role=actor_role,
                entity_type="cms_page",
                entity_id=page_id,
                outcome="allow",
                detail={"restored_from_revision_id": target_revision_id, "new_revision_id": new_rev_id},
            )
            return self._build_admin_page(conn, updated)

    # ---- Preview & Public ----
    def create_preview_token(
        self, *, page_id: str, actor_id: str, actor_role: str, ttl_minutes: int = 15
    ) -> dict[str, Any]:
        with self._connect() as conn, conn.transaction():
            page = conn.execute("select * from cms_page where id = %s", (page_id,)).fetchone()
            if not page or not page["current_revision_id"]:
                raise CmsError("Page not found", 404, "not_found")
            jti = secrets.token_urlsafe(24)
            exp = datetime.now(timezone.utc) + timedelta(minutes=ttl_minutes)
            conn.execute(
                """
                insert into cms_preview_token (jti, page_id, revision_id, actor_id, expires_at)
                values (%s, %s, %s, %s, %s)
                """,
                (jti, page_id, page["current_revision_id"], actor_id, exp),
            )
            self._audit(
                conn,
                event_type="cms_preview_token_created",
                actor_id=actor_id,
                actor_role=actor_role,
                entity_type="cms_page",
                entity_id=page_id,
                outcome="allow",
                detail={"revision_id": str(page["current_revision_id"])},
            )
            return {
                "token": jti,
                "page_id": page_id,
                "revision_id": str(page["current_revision_id"]),
                "expires_at": exp.isoformat(),
            }

    def exchange_preview_token(self, *, token: str, locale: str = "en-US") -> dict[str, Any]:
        with self._connect() as conn, conn.transaction():
            rec = conn.execute("select * from cms_preview_token where jti = %s for update", (token,)).fetchone()
            if not rec:
                raise CmsError("Invalid preview token", 401, "invalid_preview_token")
            now = datetime.now(timezone.utc)
            if rec["revoked_at"] is not None:
                raise CmsError("Preview token revoked", 401, "preview_token_revoked")
            if rec["expires_at"] <= now:
                raise CmsError("Preview token expired", 401, "preview_token_expired")
            if rec["consumed_at"] is not None:
                raise CmsError("Preview token already consumed", 410, "preview_token_replayed")
            conn.execute("update cms_preview_token set consumed_at = %s where jti = %s", (now, token))
            rev = conn.execute(
                "select * from cms_content_revision where id = %s", (rec["revision_id"],)
            ).fetchone()
            tr = conn.execute(
                "select * from cms_content_translation where revision_id = %s and locale = %s",
                (rev["id"], locale),
            ).fetchone() or conn.execute(
                "select * from cms_content_translation where revision_id = %s and locale = 'en-US'",
                (rev["id"],),
            ).fetchone()
            return {
                "preview": True,
                "page_id": str(rec["page_id"]),
                "revision_id": str(rec["revision_id"]),
                "locale": locale,
                "title": tr["title"] if tr else "",
                "blocks": tr["blocks_localized_json"] if tr else rev["blocks_json"],
            }

    def revoke_preview_tokens(self, *, page_id: str, actor_id: str, actor_role: str) -> int:
        with self._connect() as conn, conn.transaction():
            rows = conn.execute(
                "update cms_preview_token set revoked_at = now() where page_id = %s and revoked_at is null returning jti",
                (page_id,),
            ).fetchall()
            count = len(rows)
            self._audit(
                conn,
                event_type="cms_preview_tokens_revoked",
                actor_id=actor_id,
                actor_role=actor_role,
                entity_type="cms_page",
                entity_id=page_id,
                outcome="allow",
                detail={"revoked_count": count},
            )
            return count

    def get_public_status(self, slug: str) -> dict[str, Any]:
        clean = slug.strip().strip("/").lower()
        with self._connect() as conn:
            blk = conn.execute(
                "select 1 from cms_emergency_unpublish_blocklist where slug = %s", (clean,)
            ).fetchone()
            if blk:
                return {"slug": clean, "published": False, "revoked": True}
            page = conn.execute(
                "select status, published_revision_id from cms_page where slug = %s", (clean,)
            ).fetchone()
        return {
            "slug": clean,
            "published": bool(page and page["status"] == "PUBLISHED" and page["published_revision_id"]),
            "revoked": False,
        }

    def get_public_page(self, *, slug: str, locale: str = "en-US") -> dict[str, Any]:
        if locale not in VALID_LOCALES:
            raise CmsError(f"Unsupported locale: {locale}", 422, "validation_error")
        clean = slug.strip().strip("/").lower()
        with self._connect() as conn:
            if conn.execute("select 1 from cms_emergency_unpublish_blocklist where slug = %s", (clean,)).fetchone():
                raise CmsError("Page is not published", 404, "not_found")
            redir = conn.execute(
                "select new_slug, status_code from cms_slug_redirect where locale = %s and old_slug = %s",
                (locale, clean),
            ).fetchone()
            if redir:
                return {"redirect": True, "to_slug": redir["new_slug"], "status_code": int(redir["status_code"])}

            page = conn.execute(
                "select * from cms_page where slug = %s and status = 'PUBLISHED'", (clean,)
            ).fetchone()
            if not page:
                page = conn.execute(
                    """
                    select p.* from cms_page p
                      join cms_content_translation t on t.revision_id = p.published_revision_id
                     where p.status = 'PUBLISHED' and t.locale = %s and t.localized_slug = %s
                    """,
                    (locale, clean),
                ).fetchone()
            if not page or not page["published_revision_id"]:
                raise CmsError("Page is not published", 404, "not_found")

            tr = conn.execute(
                "select * from cms_content_translation where revision_id = %s and locale = %s",
                (page["published_revision_id"], locale),
            ).fetchone()
            fallback_used = False
            if locale == "bn-BD" and (not tr or not tr["bangla_approved_by"]):
                tr = conn.execute(
                    "select * from cms_content_translation where revision_id = %s and locale = 'en-US'",
                    (page["published_revision_id"],),
                ).fetchone()
                fallback_used = True
            if not tr:
                raise CmsError("Translation not available", 404, "not_found")

            og_url = None
            if tr["og_image_asset_id"]:
                og_url = self.get_media_dto(str(tr["og_image_asset_id"]))["cdn_url"]
            return {
                "slug": page["slug"],
                "locale": locale,
                "localized_slug": tr["localized_slug"],
                "title": tr["title"],
                "excerpt": tr["excerpt"],
                "blocks": tr["blocks_localized_json"],
                "seo_title": tr["seo_title"],
                "seo_description": tr["seo_description"],
                "og_image_url": og_url,
                "published_at": page["updated_at"].isoformat(),
                "fallback_locale_used": fallback_used,
            }

    def list_audit_events(
        self,
        *,
        offset: int = 0,
        limit: int = 50,
        event_type: str | None = None,
        actor: str | None = None,
        date: str | None = None,
    ) -> dict[str, Any]:
        clauses: list[str] = []
        params: list[Any] = []
        if event_type:
            clauses.append("event_type ilike %s")
            params.append(f"%{event_type.strip()}%")
        if actor:
            clauses.append("actor_id ilike %s")
            params.append(f"%{actor.strip()}%")
        if date:
            clauses.append("created_at::date = %s::date")
            params.append(date.strip())
        where = f"where {' and '.join(clauses)}" if clauses else ""
        with self._connect() as conn:
            total = conn.execute(f"select count(*) as c from cms_audit_event {where}", params).fetchone()["c"]
            rows = conn.execute(
                f"select * from cms_audit_event {where} order by created_at desc offset %s limit %s",
                [*params, offset, limit],
            ).fetchall()
        items = [
            {
                "id": str(r["id"]),
                "event_type": r["event_type"],
                "actor_id": r["actor_id"],
                "actor_role": r["actor_role"],
                "entity_type": r["entity_type"],
                "entity_id": r["entity_id"],
                "outcome": r["outcome"],
                "detail": r["detail_json"],
                "created_at": r["created_at"].isoformat(),
            }
            for r in rows
        ]
        return {"items": items, "total": int(total), "offset": offset, "limit": limit}

    def list_media_assets(
        self,
        *,
        offset: int = 0,
        limit: int = 25,
        q: str | None = None,
        visibility: str | None = None,
    ) -> dict[str, Any]:
        clauses: list[str] = []
        params: list[Any] = []
        if q and q.strip():
            like = f"%{q.strip()}%"
            clauses.append("(filename_safe ilike %s or alt_text_en ilike %s or alt_text_bn ilike %s)")
            params.extend([like, like, like])
        if visibility and visibility.strip():
            clauses.append("visibility = %s")
            params.append(visibility.strip().upper())
        where = f"where {' and '.join(clauses)}" if clauses else ""
        with self._connect() as conn:
            total = conn.execute(f"select count(*) as c from cms_media_asset {where}", params).fetchone()["c"]
            rows = conn.execute(
                f"select id, filename_safe as filename, mime_type, byte_size, alt_text_en, alt_text_bn, visibility, scan_status, created_at "
                f"from cms_media_asset {where} order by created_at desc offset %s limit %s",
                [*params, offset, limit],
            ).fetchall()
        items = [
            {
                "id": str(r["id"]),
                "filename": r["filename"],
                "mime_type": r["mime_type"],
                "byte_size": int(r["byte_size"]),
                "alt_text_en": r["alt_text_en"],
                "alt_text_bn": r["alt_text_bn"],
                "visibility": r["visibility"],
                "scan_status": r["scan_status"],
                "created_at": r["created_at"].isoformat(),
            }
            for r in rows
        ]
        return {"items": items, "total": int(total), "offset": offset, "limit": limit}

    def list_page_revisions(
        self, *, page_id: str, offset: int = 0, limit: int = 25
    ) -> dict[str, Any]:
        with self._connect() as conn:
            page = conn.execute("select 1 from cms_page where id = %s", (page_id,)).fetchone()
            if not page:
                raise CmsError("Page not found", 404, "not_found")
            total = conn.execute(
                "select count(*) as c from cms_content_revision where page_id = %s",
                (page_id,),
            ).fetchone()["c"]
            rows = conn.execute(
                "select id, page_id, revision_number, change_summary, created_by, created_at "
                "from cms_content_revision where page_id = %s order by revision_number desc offset %s limit %s",
                (page_id, offset, limit),
            ).fetchall()
        items = [
            {
                "id": str(r["id"]),
                "page_id": str(r["page_id"]),
                "revision_number": int(r["revision_number"]),
                "change_summary": r["change_summary"],
                "created_by": r["created_by"],
                "created_at": r["created_at"].isoformat(),
            }
            for r in rows
        ]
        return {"items": items, "total": int(total), "offset": offset, "limit": limit}

    def list_slug_redirects(self, *, offset: int = 0, limit: int = 25) -> dict[str, Any]:
        with self._connect() as conn:
            total = conn.execute("select count(*) as c from cms_slug_redirect").fetchone()["c"]
            rows = conn.execute(
                "select id, old_slug as from_slug, new_slug as to_slug, status_code, created_at "
                "from cms_slug_redirect order by created_at desc offset %s limit %s",
                (offset, limit),
            ).fetchall()
        items = [
            {
                "id": str(r["id"]),
                "from_slug": r["from_slug"],
                "to_slug": r["to_slug"],
                "status_code": int(r["status_code"]),
                "created_at": r["created_at"].isoformat(),
            }
            for r in rows
        ]
        return {"items": items, "total": int(total), "offset": offset, "limit": limit}

    # ---- CMS 2.0 module reads/writes (migration-free, existing tables) ----

    def dashboard_stats(self) -> dict[str, Any]:
        with self._connect() as conn:
            by_status = {
                str(r["status"]): int(r["c"])
                for r in conn.execute("select status, count(*) as c from cms_page group by status").fetchall()
            }
            by_type = {
                str(r["page_type"]): int(r["c"])
                for r in conn.execute("select page_type, count(*) as c from cms_page group by page_type").fetchall()
            }
            media_total = conn.execute("select count(*) as c from cms_media_asset where not is_deleted").fetchone()["c"]
            media_clean = conn.execute(
                "select count(*) as c from cms_media_asset where not is_deleted and scan_status = 'CLEAN'"
            ).fetchone()["c"]
            scheduled_pending = conn.execute(
                "select count(*) as c from cms_scheduled_job where status in ('PENDING', 'RETRYING')"
            ).fetchone()["c"]
            redirects_total = conn.execute("select count(*) as c from cms_slug_redirect").fetchone()["c"]
        loc = self.localization_completeness_report()
        avg_bn = (
            int(round(sum(i["bn_completeness_pct"] for i in loc) / len(loc))) if loc else 0
        )
        return {
            "pages_total": int(sum(by_status.values())),
            "pages_by_status": by_status,
            "pages_by_type": by_type,
            "pending_review": int(by_status.get("IN_REVIEW", 0)),
            "drafts": int(by_status.get("DRAFT", 0)),
            "published": int(by_status.get("PUBLISHED", 0)),
            "media_total": int(media_total),
            "media_clean": int(media_clean),
            "scheduled_pending": int(scheduled_pending),
            "redirects_total": int(redirects_total),
            "avg_bn_completeness_pct": avg_bn,
            "recent_audit": self.list_audit_events(offset=0, limit=10)["items"],
        }

    def get_admin_navigation(self, location: str) -> dict[str, Any]:
        if location not in ("public_header", "public_footer", "portal_help"):
            raise CmsError(f"Invalid navigation location: {location}", 422, "validation_error")
        with self._connect() as conn:
            row = conn.execute(
                "select location, items_json, status, version, updated_by, updated_at "
                "from cms_navigation_menu where location = %s",
                (location,),
            ).fetchone()
        if not row:
            return {
                "location": location,
                "items": [],
                "status": "DRAFT",
                "version": 0,
                "updated_by": None,
                "updated_at": None,
            }
        return {
            "location": row["location"],
            "items": row["items_json"],
            "status": row["status"],
            "version": int(row["version"]),
            "updated_by": row["updated_by"],
            "updated_at": row["updated_at"].isoformat() if row["updated_at"] else None,
        }

    def get_page_revision(self, *, page_id: str, revision_id: str) -> dict[str, Any]:
        with self._connect() as conn:
            rev = conn.execute(
                "select * from cms_content_revision where id = %s and page_id = %s",
                (revision_id, page_id),
            ).fetchone()
            if not rev:
                raise CmsError("Revision not found for page", 404, "not_found")
            trs = conn.execute(
                "select * from cms_content_translation where revision_id = %s", (revision_id,)
            ).fetchall()
        translations = {
            tr["locale"]: {
                "title": tr["title"],
                "localized_slug": tr["localized_slug"],
                "excerpt": tr["excerpt"],
                "blocks_localized": tr["blocks_localized_json"],
                "seo_title": tr["seo_title"],
                "seo_description": tr["seo_description"],
                "completeness_pct": int(tr["completeness_pct"]),
                "translation_status": tr["translation_status"],
                "bangla_approved_by": tr["bangla_approved_by"],
                "og_image_asset_id": str(tr["og_image_asset_id"]) if tr["og_image_asset_id"] else None,
            }
            for tr in trs
        }
        return {
            "id": str(rev["id"]),
            "page_id": str(rev["page_id"]),
            "revision_number": int(rev["revision_number"]),
            "blocks": rev["blocks_json"],
            "change_summary": rev["change_summary"],
            "created_by": rev["created_by"],
            "submitted_by": rev["submitted_by"],
            "restored_from_revision_id": str(rev["restored_from_revision_id"])
            if rev["restored_from_revision_id"]
            else None,
            "created_at": rev["created_at"].isoformat(),
            "translations": translations,
        }

    def update_media_asset(
        self,
        *,
        asset_id: str,
        actor_id: str,
        actor_role: str,
        alt_text_en: str | None = None,
        alt_text_bn: str | None = None,
        visibility: str | None = None,
    ) -> dict[str, Any]:
        if visibility is not None and visibility not in ("PUBLIC", "ADMIN_ONLY"):
            raise CmsError(f"Invalid visibility: {visibility}", 422, "validation_error")
        with self._connect() as conn, conn.transaction():
            row = conn.execute(
                "select * from cms_media_asset where id = %s and not is_deleted for update",
                (asset_id,),
            ).fetchone()
            if not row:
                raise CmsError("Media asset not found", 404, "not_found")
            conn.execute(
                "update cms_media_asset set alt_text_en = coalesce(%s, alt_text_en), "
                "alt_text_bn = coalesce(%s, alt_text_bn), visibility = coalesce(%s, visibility), "
                "updated_at = now() where id = %s",
                (alt_text_en, alt_text_bn, visibility, asset_id),
            )
            updated = conn.execute("select * from cms_media_asset where id = %s", (asset_id,)).fetchone()
            self._audit(
                conn,
                event_type="cms_media_updated",
                actor_id=actor_id,
                actor_role=actor_role,
                entity_type="cms_media_asset",
                entity_id=asset_id,
                outcome="allow",
                detail={"visibility": updated["visibility"]},
            )
        return self.get_media_dto(asset_id)
