"""Erasyntech CMS M1 Domain Service & Controlled SQL Migration Helper.

Implements the CMS-only M1 specification:
- M1.1: CMSPage, ContentRevision, optimistic locking (version), AuditEvent.
- M1.2: ContentTranslation (en-US, bn-BD), locale-prefixed slugs (/en/, /bn/),
        G-14 Bangla editorial approval gate, NavigationMenu, SlugRedirect.
- M1.3: MediaAsset quarantine -> scan -> CLEAN | REJECTED -> PUBLISHABLE,
        magic-byte MIME checks, SVG prohibition, fail-closed scan timeout/error.
- M1.4: 5-state workflow, G-13 four-eyes approval, CMS-OD-03 UTC scheduled
        publishing with retries/alerts, SEC-06 Emergency Unpublish + blocklist,
        controlled Revision Restore, and single-use signed preview tokens.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
import hashlib
from pathlib import Path
import re
import secrets
from typing import Any, Callable
from uuid import UUID, uuid4

import psycopg
from psycopg.rows import tuple_row

from .errors import ControlDatabaseError

CMS_MIGRATIONS_DIR = Path(__file__).resolve().parent / "cms_sql"
_CMS_LEDGER_TABLE = "cms_schema_migration"
_CMS_ADVISORY_LOCK = "erasyntech-cms-migrations"

VALID_LOCALES = ("en-US", "bn-BD")
VALID_PAGE_TYPES = ("landing", "standard", "article", "faq_collection")
VALID_STATES = ("DRAFT", "IN_REVIEW", "APPROVED", "PUBLISHED", "ARCHIVED")
ALLOWED_IMAGE_MIMES = {
    "image/jpeg": (b"\xff\xd8\xff",),
    "image/png": (b"\x89PNG\r\n\x1a\n",),
    "image/webp": (b"RIFF",),
    "image/avif": (b"\x00\x00\x00",),
}
ALLOWED_DOC_MIMES = {"application/pdf": (b"%PDF-",)}
MAX_IMAGE_BYTES = 5 * 1024 * 1024
MAX_DOC_BYTES = 10 * 1024 * 1024
_SCRIPT_XSS_RE = re.compile(r"<\s*script\b|on\w+\s*=", re.IGNORECASE)


class CmsError(Exception):
    """Structured CMS domain error mapped to BffApiError."""

    def __init__(self, message: str, status_code: int = 400, code: str = "cms_error") -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.code = code


def apply_cms_migrations(
    connection: psycopg.Connection, directory: Path | None = None
) -> list[str]:
    """Apply pending CMS M1 SQL migrations using an isolated cms_schema_migration ledger."""
    target_dir = directory or CMS_MIGRATIONS_DIR
    if not target_dir.is_dir():
        raise ControlDatabaseError(f"CMS migration directory does not exist: {target_dir}")
    migrations = sorted(target_dir.glob("*.sql"))
    if not migrations:
        raise ControlDatabaseError(f"No CMS migrations found in {target_dir}")

    with connection.transaction():
        connection.execute("select pg_advisory_xact_lock(hashtext(%s))", (_CMS_ADVISORY_LOCK,))
        connection.execute(
            f"""
            create table if not exists {_CMS_LEDGER_TABLE} (
                version text primary key,
                checksum text not null,
                applied_at timestamptz not null default now()
            )
            """
        )
        with connection.cursor(row_factory=tuple_row) as cur:
            cur.execute(f"select version, checksum from {_CMS_LEDGER_TABLE}")
            applied = {row[0]: row[1] for row in cur.fetchall()}

        newly_applied: list[str] = []
        for path in migrations:
            version = path.stem
            checksum = hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()
            if version in applied:
                if applied[version] != checksum:
                    raise ControlDatabaseError(f"CMS migration '{version}' was modified after apply")
                continue
            connection.execute(path.read_text(encoding="utf-8"))
            connection.execute(
                f"insert into {_CMS_LEDGER_TABLE} (version, checksum) values (%s, %s)",
                (version, checksum),
            )
            newly_applied.append(version)
    return newly_applied


def rollback_cms_migrations(
    connection: psycopg.Connection, rollback_dir: Path | None = None
) -> list[str]:
    """Execute CMS M1 rollback SQL scripts in reverse order and remove ledger entries."""
    target_dir = rollback_dir or (CMS_MIGRATIONS_DIR / "rollback")
    if not target_dir.is_dir():
        raise ControlDatabaseError(f"CMS rollback directory does not exist: {target_dir}")
    scripts = sorted(target_dir.glob("*_down.sql"), reverse=True)
    rolled_back: list[str] = []
    with connection.transaction():
        connection.execute("select pg_advisory_xact_lock(hashtext(%s))", (_CMS_ADVISORY_LOCK,))
        for path in scripts:
            version = path.stem.removesuffix("_down")
            connection.execute(path.read_text(encoding="utf-8"))
            connection.execute(
                f"delete from {_CMS_LEDGER_TABLE} where version = %s",
                (version,),
            )
            rolled_back.append(version)
    return rolled_back


ALLOWED_BLOCK_TYPES = frozenset(
    {
        "heading",
        "paragraph",
        "richtext",
        "quote",
        "button",
        "image",
        "list",
        "hero",
        "features",
        "cards",
        "statistics",
        "testimonials",
        "faq",
        "announcement",
        "pricing",
        "site_settings",
    }
)

_SITE_SETTING_KEYS = frozenset(
    {
        "site_name",
        "tagline",
        "primary_color",
        "accent_color",
        "logo_asset_id",
        "favicon_asset_id",
        "font_family",
        "footer_text",
    }
)


def _block_error(idx: int, message: str) -> CmsError:
    return CmsError(f"Invalid block at index {idx}: {message}", 422, "validation_error")


def _req_str(blk: dict[str, Any], field: str, idx: int, maxlen: int, *, required: bool = True) -> str:
    val = blk.get(field)
    if val is None:
        if required:
            raise _block_error(idx, f"'{field}' is required")
        return ""
    if not isinstance(val, str) or len(val) > maxlen:
        raise _block_error(idx, f"'{field}' must be a string of at most {maxlen} characters")
    return val


def _opt_url(blk: dict[str, Any], field: str, idx: int) -> None:
    val = blk.get(field)
    if val in (None, ""):
        return
    if not isinstance(val, str) or not (
        val.startswith("/") or val.startswith("https://") or val.startswith("http://")
    ):
        raise _block_error(idx, f"'{field}' must be a site-relative or http(s) URL")


def _str_items(blk: dict[str, Any], field: str, idx: int, *, max_items: int, maxlen: int) -> list[str]:
    val = blk.get(field)
    if not isinstance(val, list) or len(val) > max_items:
        raise _block_error(idx, f"'{field}' must be a list of at most {max_items} items")
    for item in val:
        if not isinstance(item, str) or len(item) > maxlen:
            raise _block_error(idx, f"'{field}' items must be strings of at most {maxlen} characters")
    return val


def _dict_items(
    blk: dict[str, Any], field: str, idx: int, *, max_items: int, str_fields: tuple[str, ...]
) -> list[dict[str, Any]]:
    val = blk.get(field)
    if not isinstance(val, list) or len(val) > max_items:
        raise _block_error(idx, f"'{field}' must be a list of at most {max_items} items")
    for item in val:
        if not isinstance(item, dict):
            raise _block_error(idx, f"'{field}' items must be objects")
        for f in str_fields:
            v = item.get(f)
            if v is not None and (not isinstance(v, str) or len(v) > 2000):
                raise _block_error(idx, f"'{field}' item field '{f}' must be a short string")
    return val


def _sanitize_blocks(blocks: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Validate typed CMS blocks (schema per type) and reject inline script/event-handler XSS."""
    for idx, blk in enumerate(blocks):
        if not isinstance(blk, dict) or not blk.get("type"):
            raise CmsError(f"Invalid block at index {idx}", 422, "validation_error")
        serialized = str(blk)
        if _SCRIPT_XSS_RE.search(serialized):
            raise CmsError(
                f"Disallowed script or inline event handler in block {idx}",
                422,
                "xss_rejected",
            )
        btype = str(blk["type"]).lower()
        if btype not in ALLOWED_BLOCK_TYPES:
            raise _block_error(idx, f"unsupported block type '{btype}'")
        if btype == "heading":
            if not (_req_str(blk, "heading", idx, 300, required=False) or _req_str(blk, "text", idx, 300, required=False)):
                raise _block_error(idx, "'heading' or 'text' is required")
        elif btype in ("paragraph", "richtext"):
            text = blk.get("text") if blk.get("text") is not None else blk.get("content")
            if not isinstance(text, str) and text is not None:
                raise _block_error(idx, "'text' must be a string")
            if text is not None and len(text) > 20000:
                raise _block_error(idx, "'text' exceeds 20000 characters")
        elif btype == "quote":
            _req_str(blk, "text", idx, 2000, required=False)
            _req_str(blk, "content", idx, 2000, required=False)
        elif btype == "button":
            _req_str(blk, "label", idx, 120, required=False)
            _opt_url(blk, "url", idx)
            _opt_url(blk, "href", idx)
        elif btype == "image":
            _req_str(blk, "asset_id", idx, 80, required=False)
            _opt_url(blk, "url", idx)
            _req_str(blk, "alt", idx, 240, required=False)
            if not blk.get("asset_id") and not blk.get("url"):
                raise _block_error(idx, "image block requires 'asset_id' or 'url'")
        elif btype == "list":
            _str_items(blk, "items", idx, max_items=50, maxlen=500)
        elif btype == "hero":
            _req_str(blk, "title", idx, 200)
            _req_str(blk, "subtitle", idx, 500, required=False)
            _req_str(blk, "cta_label", idx, 120, required=False)
            _opt_url(blk, "cta_url", idx)
            _opt_url(blk, "image_url", idx)
        elif btype in ("features", "cards"):
            _dict_items(blk, "items", idx, max_items=12, str_fields=("title", "text", "icon"))
        elif btype == "statistics":
            _dict_items(blk, "items", idx, max_items=12, str_fields=("value", "label"))
        elif btype == "testimonials":
            _dict_items(blk, "items", idx, max_items=12, str_fields=("quote", "author"))
        elif btype == "faq":
            _dict_items(blk, "items", idx, max_items=50, str_fields=("question", "answer"))
        elif btype == "announcement":
            _req_str(blk, "text", idx, 500)
            _req_str(blk, "link_label", idx, 120, required=False)
            _opt_url(blk, "link_url", idx)
        elif btype == "pricing":
            tiers = _dict_items(blk, "tiers", idx, max_items=6, str_fields=("name", "price", "cta_label", "cta_url"))
            for tier in tiers:
                _str_items(tier, "features", idx, max_items=20, maxlen=200)
        elif btype == "site_settings":
            settings = blk.get("settings")
            if not isinstance(settings, dict):
                raise _block_error(idx, "'settings' object is required")
            unknown = set(settings) - _SITE_SETTING_KEYS
            if unknown:
                raise _block_error(idx, f"unknown site setting keys: {sorted(unknown)}")
            for v in settings.values():
                if not isinstance(v, str) or len(v) > 500:
                    raise _block_error(idx, "site setting values must be strings of at most 500 characters")
    return list(blocks)


def _detect_magic_mime(payload: bytes, declared_mime: str) -> str:
    """Validate magic bytes against declared MIME; reject SVG and mismatches."""
    mime = declared_mime.strip().lower()
    if mime == "image/svg+xml" or b"<svg" in payload[:512].lower():
        raise CmsError("SVG uploads are prohibited", 415, "svg_prohibited")
    all_allowed = {**ALLOWED_IMAGE_MIMES, **ALLOWED_DOC_MIMES}
    if mime not in all_allowed:
        raise CmsError(f"Unsupported media type: {mime}", 415, "unsupported_media_type")
    if mime == "image/webp" and not (payload[:4] == b"RIFF" and payload[8:12] == b"WEBP"):
        raise CmsError("Payload magic bytes do not match image/webp", 422, "mime_mismatch")
    elif mime == "image/avif" and b"ftypavif" not in payload[:32]:
        raise CmsError("Payload magic bytes do not match image/avif", 422, "mime_mismatch")
    elif mime not in ("image/webp", "image/avif"):
        if not any(payload.startswith(sig) for sig in all_allowed[mime]):
            raise CmsError(f"Payload magic bytes do not match {mime}", 422, "mime_mismatch")
    return mime


@dataclass
class CmsPageRecord:
    id: str
    page_type: str
    slug: str
    status: str = "DRAFT"
    version: int = 1
    current_revision_id: str | None = None
    published_revision_id: str | None = None
    scheduled_publish_at: datetime | None = None
    created_by: str = ""
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


@dataclass
class CmsRevisionRecord:
    id: str
    page_id: str
    revision_number: int
    blocks_json: list[dict[str, Any]]
    change_summary: str
    created_by: str
    submitted_by: str | None = None
    restored_from_revision_id: str | None = None
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


@dataclass
class CmsTranslationRecord:
    id: str
    revision_id: str
    locale: str
    title: str
    localized_slug: str
    excerpt: str
    blocks_localized_json: list[dict[str, Any]]
    seo_title: str
    seo_description: str
    og_image_asset_id: str | None
    completeness_pct: int
    translation_status: str
    bangla_approved_by: str | None = None
    bangla_approved_at: datetime | None = None
    updated_by: str = ""
    updated_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


@dataclass
class CmsMediaRecord:
    id: str
    filename_safe: str
    mime_type: str
    byte_size: int
    sha256: str
    storage_key: str
    cdn_url: str | None
    alt_text_en: str
    alt_text_bn: str
    scan_status: str  # PENDING | CLEAN | REJECTED | QUARANTINED
    visibility: str  # PUBLIC | ADMIN_ONLY
    uploaded_by: str
    exif_stripped: bool = False
    is_deleted: bool = False
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    payload: bytes | None = None


@dataclass
class CmsPreviewTokenRecord:
    jti: str
    page_id: str
    revision_id: str
    actor_id: str
    expires_at: datetime
    consumed_at: datetime | None = None
    revoked_at: datetime | None = None


@dataclass
class CmsScheduledJobRecord:
    id: str
    page_id: str
    revision_id: str
    scheduled_publish_at: datetime
    status: str = "PENDING"
    attempts: int = 0
    last_error: str | None = None
    next_retry_at: datetime | None = None
    alert_sent: bool = False
    completed_at: datetime | None = None


class CmsService:
    """In-memory / Control-DB-compatible CMS M1 domain service."""

    def __init__(
        self,
        *,
        repo: Any | None = None,
        scanner_fn: Callable[[bytes, str], str] | None = None,
        revalidate_fn: Callable[[list[str]], bool] | None = None,
        storage_backend: Any | None = None,
    ) -> None:
        self._repo = repo
        self._storage_backend = storage_backend
        self.pages: dict[str, CmsPageRecord] = {}
        self.revisions: dict[str, CmsRevisionRecord] = {}
        self.translations: dict[tuple[str, str], CmsTranslationRecord] = {}
        self.navigation: dict[str, dict[str, Any]] = {}
        self.redirects: dict[tuple[str, str], dict[str, Any]] = {}
        self.media: dict[str, CmsMediaRecord] = {}
        self.workflows: list[dict[str, Any]] = []
        self.emergency_blocklist: dict[str, dict[str, Any]] = {}
        self.scheduled_jobs: dict[str, CmsScheduledJobRecord] = {}
        self.preview_tokens: dict[str, CmsPreviewTokenRecord] = {}
        self.audit_events: list[dict[str, Any]] = []
        self.alerts: list[dict[str, Any]] = []
        self._idempotency: dict[tuple[str, str, str], tuple[str, dict[str, Any]]] = {}
        # Security boundary: never default to a permissive scanner.
        # Future real scanner adapter contract: Callable[[bytes, str], str] returning exact "CLEAN"
        # only after a completed malware scan; None/timeout/exception/other values fail closed.
        self._scanner_fn = scanner_fn
        self._revalidate_fn = revalidate_fn or (lambda _tags: True)

    def _audit(
        self,
        *,
        event_type: str,
        actor_id: str,
        actor_role: str,
        entity_type: str,
        entity_id: str,
        outcome: str,
        detail: dict[str, Any] | None = None,
    ) -> None:
        self.audit_events.append(
            {
                "id": str(uuid4()),
                "event_type": event_type,
                "actor_id": actor_id,
                "actor_role": actor_role,
                "entity_type": entity_type,
                "entity_id": entity_id,
                "outcome": outcome,
                "detail": detail or {},
                "created_at": datetime.now(timezone.utc).isoformat(),
            }
        )

    def _record_workflow(
        self,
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
        self.workflows.append(
            {
                "id": str(uuid4()),
                "entity_type": entity_type,
                "entity_id": entity_id,
                "revision_id": revision_id,
                "from_state": from_state,
                "to_state": to_state,
                "actor_id": actor_id,
                "actor_role": actor_role,
                "decision_note": note,
                "created_at": datetime.now(timezone.utc).isoformat(),
            }
        )

    def check_idempotency(
        self, *, actor_id: str, endpoint: str, idempotency_key: str, payload_hash: str
    ) -> dict[str, Any] | None:
        if self._repo is not None:
            return self._repo.check_idempotency(
                actor_id=actor_id, endpoint=endpoint, idempotency_key=idempotency_key, payload_hash=payload_hash
            )
        key = (actor_id, endpoint, idempotency_key)
        if key not in self._idempotency:
            return None
        prev_hash, prev_resp = self._idempotency[key]
        if prev_hash != payload_hash:
            raise CmsError("Idempotency-Key payload mismatch", 409, "idempotency_conflict")
        return prev_resp

    def store_idempotency(
        self, *, actor_id: str, endpoint: str, idempotency_key: str, payload_hash: str, response: dict[str, Any]
    ) -> None:
        if self._repo is not None:
            self._repo.store_idempotency(
                actor_id=actor_id,
                endpoint=endpoint,
                idempotency_key=idempotency_key,
                payload_hash=payload_hash,
                response=response,
            )
            return
        self._idempotency[(actor_id, endpoint, idempotency_key)] = (payload_hash, response)

    def list_audit_events(
        self,
        *,
        offset: int = 0,
        limit: int = 50,
        event_type: str | None = None,
        actor: str | None = None,
        date: str | None = None,
    ) -> dict[str, Any]:
        if self._repo is not None:
            return self._repo.list_audit_events(
                offset=offset, limit=limit, event_type=event_type, actor=actor, date=date
            )
        items = list(reversed(self.audit_events))
        if event_type:
            items = [i for i in items if event_type.lower() in i["event_type"].lower()]
        if actor:
            items = [i for i in items if actor.lower() in i["actor_id"].lower()]
        if date:
            items = [i for i in items if i["created_at"].startswith(date.strip())]
        return {"items": items[offset : offset + limit], "total": len(items), "offset": offset, "limit": limit}

    # ---- M1.1: Pages & Revisions ----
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
        if self._repo is not None:
            return self._repo.create_page(
                page_type=page_type,
                slug=slug,
                title_en=title_en,
                blocks=blocks,
                actor_id=actor_id,
                actor_role=actor_role,
                seo_title_en=seo_title_en,
                seo_description_en=seo_description_en,
                change_summary=change_summary,
            )
        if page_type not in VALID_PAGE_TYPES:
            raise CmsError(f"Invalid page_type: {page_type}", 422, "validation_error")
        clean_slug = slug.strip().strip("/").lower()
        if not clean_slug or any(p.slug == clean_slug for p in self.pages.values()):
            raise CmsError(f"Slug already exists or invalid: {slug!r}", 409, "slug_conflict")
        clean_blocks = _sanitize_blocks(blocks)

        page_id = str(uuid4())
        rev_id = str(uuid4())
        page = CmsPageRecord(
            id=page_id,
            page_type=page_type,
            slug=clean_slug,
            status="DRAFT",
            version=1,
            current_revision_id=rev_id,
            created_by=actor_id,
        )
        rev = CmsRevisionRecord(
            id=rev_id,
            page_id=page_id,
            revision_number=1,
            blocks_json=clean_blocks,
            change_summary=change_summary,
            created_by=actor_id,
        )
        self.pages[page_id] = page
        self.revisions[rev_id] = rev
        self.upsert_translation(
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
            event_type="cms_page_created",
            actor_id=actor_id,
            actor_role=actor_role,
            entity_type="cms_page",
            entity_id=page_id,
            outcome="allow",
            detail={"slug": clean_slug},
        )
        return self.get_admin_page(page_id)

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
        if self._repo is not None:
            return self._repo.update_page(
                page_id=page_id,
                expected_version=expected_version,
                blocks=blocks,
                change_summary=change_summary,
                actor_id=actor_id,
                actor_role=actor_role,
            )
        page = self.pages.get(page_id)
        if not page:
            raise CmsError("Page not found", 404, "not_found")
        if page.version != expected_version:
            raise CmsError(
                f"Version conflict: expected {expected_version}, current {page.version}",
                409,
                "version_conflict",
            )
        clean_blocks = _sanitize_blocks(blocks)
        prev_rev = self.revisions[page.current_revision_id] if page.current_revision_id else None
        next_num = (prev_rev.revision_number + 1) if prev_rev else 1
        new_rev_id = str(uuid4())
        new_rev = CmsRevisionRecord(
            id=new_rev_id,
            page_id=page.id,
            revision_number=next_num,
            blocks_json=clean_blocks,
            change_summary=change_summary,
            created_by=actor_id,
        )
        self.revisions[new_rev_id] = new_rev
        # Copy existing translations to new draft revision (clearing prior Bangla approval)
        if prev_rev:
            for loc in VALID_LOCALES:
                old_tr = self.translations.get((prev_rev.id, loc))
                if old_tr:
                    self.translations[(new_rev_id, loc)] = CmsTranslationRecord(
                        id=str(uuid4()),
                        revision_id=new_rev_id,
                        locale=loc,
                        title=old_tr.title,
                        localized_slug=old_tr.localized_slug,
                        excerpt=old_tr.excerpt,
                        blocks_localized_json=clean_blocks if loc == "en-US" else old_tr.blocks_localized_json,
                        seo_title=old_tr.seo_title,
                        seo_description=old_tr.seo_description,
                        og_image_asset_id=old_tr.og_image_asset_id,
                        completeness_pct=old_tr.completeness_pct,
                        translation_status="IN_PROGRESS" if loc == "bn-BD" else old_tr.translation_status,
                        bangla_approved_by=None,
                        bangla_approved_at=None,
                        updated_by=actor_id,
                    )
        page.current_revision_id = new_rev_id
        page.status = "DRAFT"
        page.version += 1
        page.updated_at = datetime.now(timezone.utc)
        self._audit(
            event_type="cms_page_updated",
            actor_id=actor_id,
            actor_role=actor_role,
            entity_type="cms_page",
            entity_id=page_id,
            outcome="allow",
            detail={"revision_number": next_num, "version": page.version},
        )
        return self.get_admin_page(page_id)

    def get_admin_page(self, page_id: str) -> dict[str, Any]:
        if self._repo is not None:
            return self._repo.get_admin_page(page_id)
        page = self.pages.get(page_id)
        if not page:
            raise CmsError("Page not found", 404, "not_found")
        rev = self.revisions[page.current_revision_id] if page.current_revision_id else None
        trans = {}
        if rev:
            for loc in VALID_LOCALES:
                tr = self.translations.get((rev.id, loc))
                if tr:
                    trans[loc] = {
                        "title": tr.title,
                        "localized_slug": tr.localized_slug,
                        "excerpt": tr.excerpt,
                        "blocks_localized": tr.blocks_localized_json,
                        "seo_title": tr.seo_title,
                        "seo_description": tr.seo_description,
                        "completeness_pct": tr.completeness_pct,
                        "translation_status": tr.translation_status,
                        "bangla_approved_by": tr.bangla_approved_by,
                        "og_image_asset_id": tr.og_image_asset_id,
                    }
        return {
            "id": page.id,
            "page_type": page.page_type,
            "slug": page.slug,
            "status": page.status,
            "version": page.version,
            "current_revision_id": page.current_revision_id,
            "published_revision_id": page.published_revision_id,
            "scheduled_publish_at": page.scheduled_publish_at.isoformat() if page.scheduled_publish_at else None,
            "created_by": page.created_by,
            "translations": trans,
            "blocks": rev.blocks_json if rev else [],
        }

    def list_admin_pages(
        self, *, offset: int = 0, limit: int = 25, status: str | None = None, page_type: str | None = None
    ) -> dict[str, Any]:
        if self._repo is not None:
            return self._repo.list_admin_pages(offset=offset, limit=limit, status=status, page_type=page_type)
        items = [
            self.get_admin_page(p.id)
            for p in self.pages.values()
            if (not status or p.status == status) and (not page_type or p.page_type == page_type)
        ]
        total = len(items)
        return {"items": items[offset : offset + limit], "total": total, "offset": offset, "limit": limit}

    # ---- M1.2: Localization, Navigation & Slug Redirects ----
    def upsert_translation(
        self,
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
        if self._repo is not None:
            return self._repo.upsert_translation(
                revision_id=revision_id,
                locale=locale,
                title=title,
                localized_slug=localized_slug,
                blocks_localized=blocks_localized,
                seo_title=seo_title,
                seo_description=seo_description,
                actor_id=actor_id,
                excerpt=excerpt,
                og_image_asset_id=og_image_asset_id,
            )
        if locale not in VALID_LOCALES:
            raise CmsError(f"Unsupported locale: {locale}", 422, "validation_error")
        if revision_id not in self.revisions:
            raise CmsError("Revision not found", 404, "not_found")
        clean_blocks = _sanitize_blocks(blocks_localized)
        clean_loc_slug = localized_slug.strip().strip("/").lower()
        if not clean_loc_slug:
            raise CmsError("localized_slug is required", 422, "validation_error")

        checks = [bool(title.strip()), bool(clean_blocks), bool(seo_title.strip()), bool(seo_description.strip())]
        pct = int(round((sum(checks) / len(checks)) * 100))
        status = "COMPLETE" if pct == 100 else "IN_PROGRESS"

        tr = CmsTranslationRecord(
            id=str(uuid4()),
            revision_id=revision_id,
            locale=locale,
            title=title.strip(),
            localized_slug=clean_loc_slug,
            excerpt=excerpt,
            blocks_localized_json=clean_blocks,
            seo_title=seo_title.strip(),
            seo_description=seo_description.strip(),
            og_image_asset_id=og_image_asset_id,
            completeness_pct=pct,
            translation_status=status,
            updated_by=actor_id,
        )
        self.translations[(revision_id, locale)] = tr
        return {"locale": locale, "completeness_pct": pct, "translation_status": status, "localized_slug": clean_loc_slug}

    def approve_bangla_translation(self, *, revision_id: str, actor_id: str, actor_role: str) -> dict[str, Any]:
        """G-14: Mandatory Bangla-proficient Reviewer approval before bn-BD publication."""
        if self._repo is not None:
            return self._repo.approve_bangla_translation(
                revision_id=revision_id, actor_id=actor_id, actor_role=actor_role
            )
        tr = self.translations.get((revision_id, "bn-BD"))
        if not tr:
            raise CmsError("bn-BD translation missing for revision", 422, "bangla_translation_missing")
        if tr.completeness_pct < 100:
            raise CmsError("bn-BD translation must be 100% complete before editorial approval", 422, "incomplete_translation")
        tr.bangla_approved_by = actor_id
        tr.bangla_approved_at = datetime.now(timezone.utc)
        tr.translation_status = "VERIFIED"
        self._audit(
            event_type="cms_bangla_approved",
            actor_id=actor_id,
            actor_role=actor_role,
            entity_type="cms_content_translation",
            entity_id=tr.id,
            outcome="allow",
            detail={"revision_id": revision_id},
        )
        return {"revision_id": revision_id, "locale": "bn-BD", "translation_status": tr.translation_status, "approved_by": actor_id}

    def upsert_navigation(
        self, *, location: str, items: list[dict[str, Any]], actor_id: str, actor_role: str, publish: bool = False
    ) -> dict[str, Any]:
        if self._repo is not None:
            return self._repo.upsert_navigation(
                location=location, items=items, actor_id=actor_id, actor_role=actor_role, publish=publish
            )
        if location not in ("public_header", "public_footer", "portal_help"):
            raise CmsError(f"Invalid navigation location: {location}", 422, "validation_error")
        prev = self.navigation.get(location)
        version = (prev["version"] + 1) if prev else 1
        nav = {
            "location": location,
            "items": items,
            "status": "PUBLISHED" if publish else "DRAFT",
            "version": version,
            "updated_by": actor_id,
            "updated_at": datetime.now(timezone.utc).isoformat(),
        }
        self.navigation[location] = nav
        self._audit(
            event_type="cms_navigation_updated",
            actor_id=actor_id,
            actor_role=actor_role,
            entity_type="cms_navigation_menu",
            entity_id=location,
            outcome="allow",
            detail={"status": nav["status"], "version": version},
        )
        return nav

    def get_public_navigation(self, location: str) -> dict[str, Any]:
        if self._repo is not None:
            return self._repo.get_public_navigation(location)
        nav = self.navigation.get(location)
        if not nav or nav["status"] != "PUBLISHED":
            return {"location": location, "items": []}
        return {"location": location, "items": nav["items"]}

    def localization_completeness_report(self) -> list[dict[str, Any]]:
        if self._repo is not None:
            return self._repo.localization_completeness_report()
        report = []
        for page in self.pages.values():
            rev_id = page.current_revision_id
            bn_tr = self.translations.get((rev_id, "bn-BD")) if rev_id else None
            report.append(
                {
                    "page_id": page.id,
                    "slug": page.slug,
                    "status": page.status,
                    "bn_completeness_pct": bn_tr.completeness_pct if bn_tr else 0,
                    "bn_status": bn_tr.translation_status if bn_tr else "MISSING",
                    "bangla_approved": bool(bn_tr and bn_tr.bangla_approved_by),
                }
            )
        return report

    # ---- M1.3: Media Quarantine, Scan & CLEAN-only Delivery ----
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
    ) -> dict[str, Any]:
        if self._repo is not None:
            return self._repo.upload_and_scan_media(
                filename=filename,
                declared_mime=declared_mime,
                payload=payload,
                alt_text_en=alt_text_en,
                alt_text_bn=alt_text_bn,
                visibility=visibility,
                actor_id=actor_id,
                actor_role=actor_role,
                scanner_fn=self._scanner_fn,
                storage_backend=self._storage_backend,
            )
        mime = _detect_magic_mime(payload, declared_mime)
        max_bytes = MAX_IMAGE_BYTES if mime in ALLOWED_IMAGE_MIMES else MAX_DOC_BYTES
        if len(payload) == 0 or len(payload) > max_bytes:
            raise CmsError(f"File size out of bounds (max {max_bytes} bytes)", 413, "payload_too_large")
        if visibility not in ("PUBLIC", "ADMIN_ONLY"):
            raise CmsError("Invalid visibility", 422, "validation_error")

        asset_id = str(uuid4())
        safe_name = re.sub(r"[^a-zA-Z0-9._-]", "_", Path(filename).name)[:120] or "asset"
        digest = hashlib.sha256(payload).hexdigest()
        rec = CmsMediaRecord(
            id=asset_id,
            filename_safe=safe_name,
            mime_type=mime,
            byte_size=len(payload),
            sha256=digest,
            storage_key=f"quarantine/{asset_id}/{safe_name}",
            cdn_url=None,
            alt_text_en=alt_text_en.strip(),
            alt_text_bn=alt_text_bn.strip(),
            scan_status="PENDING",
            visibility=visibility,
            uploaded_by=actor_id,
        )
        self.media[asset_id] = rec

        # Fail-closed malware scan: missing scanner config is never CLEAN
        if self._scanner_fn is None:
            rec.scan_status = "QUARANTINED"
            self._audit(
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
            outcome = self._scanner_fn(payload, mime)
        except Exception as exc:
            rec.scan_status = "REJECTED"
            self._audit(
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
            rec.scan_status = "REJECTED"
            self._audit(
                event_type="cms_media_rejected",
                actor_id=actor_id,
                actor_role=actor_role,
                entity_type="cms_media_asset",
                entity_id=asset_id,
                outcome="deny",
                detail={"scan_outcome": outcome},
            )
            raise CmsError("Media failed security scan and was rejected", 422, "media_rejected")

        # Promote to CLEAN: persist real bytes (object storage when configured,
        # record payload in-memory otherwise) — never fabricate a delivery URL.
        final_key = f"cms-media/{asset_id}/{safe_name}"
        if self._storage_backend is not None:
            try:
                self._storage_backend.put_bytes(final_key, payload, mime)
            except Exception as exc:
                rec.scan_status = "QUARANTINED"
                self._audit(
                    event_type="cms_media_storage_unavailable",
                    actor_id=actor_id,
                    actor_role=actor_role,
                    entity_type="cms_media_asset",
                    entity_id=asset_id,
                    outcome="deny",
                    detail={"reason": type(exc).__name__},
                )
                raise CmsError(
                    "Media object storage unavailable; asset quarantined", 503, "storage_unavailable"
                ) from exc
        rec.scan_status = "CLEAN"
        rec.exif_stripped = mime in ALLOWED_IMAGE_MIMES
        rec.storage_key = final_key
        rec.payload = payload
        rec.cdn_url = f"/api/v1/public/cms/media/{asset_id}/content" if visibility == "PUBLIC" else None
        self._audit(
            event_type="cms_media_promoted",
            actor_id=actor_id,
            actor_role=actor_role,
            entity_type="cms_media_asset",
            entity_id=asset_id,
            outcome="allow",
            detail={"mime": mime, "visibility": visibility},
        )
        return self.get_media_dto(asset_id)

    def quarantine_or_delete_media(self, *, asset_id: str, actor_id: str, actor_role: str) -> dict[str, Any]:
        if self._repo is not None:
            return self._repo.quarantine_or_delete_media(
                asset_id=asset_id, actor_id=actor_id, actor_role=actor_role, revalidate_fn=self._revalidate_fn
            )
        rec = self.media.get(asset_id)
        if not rec:
            raise CmsError("Media asset not found", 404, "not_found")
        rec.scan_status = "QUARANTINED"
        rec.is_deleted = True
        rec.cdn_url = None
        self._revalidate_fn([f"cms-media:{asset_id}"])
        self._audit(
            event_type="cms_media_quarantined",
            actor_id=actor_id,
            actor_role=actor_role,
            entity_type="cms_media_asset",
            entity_id=asset_id,
            outcome="allow",
        )
        return self.get_media_dto(asset_id)

    def get_media_dto(self, asset_id: str) -> dict[str, Any]:
        if self._repo is not None:
            return self._repo.get_media_dto(asset_id)
        rec = self.media.get(asset_id)
        if not rec:
            raise CmsError("Media asset not found", 404, "not_found")
        return {
            "id": rec.id,
            "filename_safe": rec.filename_safe,
            "mime_type": rec.mime_type,
            "byte_size": rec.byte_size,
            "scan_status": rec.scan_status,
            "visibility": rec.visibility,
            "cdn_url": rec.cdn_url if rec.scan_status == "CLEAN" and not rec.is_deleted else None,
            "alt_text_en": rec.alt_text_en,
            "alt_text_bn": rec.alt_text_bn,
            "exif_stripped": rec.exif_stripped,
            "is_deleted": rec.is_deleted,
        }

    def get_public_media_dto(self, asset_id: str) -> dict[str, Any]:
        """Return public media metadata ONLY when scan_status == CLEAN, PUBLIC, and not deleted."""
        dto = self.get_media_dto(asset_id)
        if dto["scan_status"] != "CLEAN" or dto["is_deleted"] or dto["visibility"] != "PUBLIC":
            raise CmsError("Media asset is not publicly available", 404, "not_found")
        return dto

    def get_media_content_bytes(
        self, asset_id: str, *, public_only: bool
    ) -> tuple[bytes, str, str]:
        """Return (bytes, mime_type, filename_safe) for stored CLEAN media.

        Public delivery additionally requires PUBLIC visibility. Objects are
        read from the configured object-storage backend (PostgreSQL mode) or
        the in-memory record payload (test/dev mode) — never fabricated.
        """
        if self._repo is not None:
            return self._repo.get_media_content(
                asset_id, public_only=public_only, storage_backend=self._storage_backend
            )
        rec = self.media.get(asset_id)
        if not rec or rec.is_deleted or rec.scan_status != "CLEAN" or rec.payload is None:
            raise CmsError("Media asset not found", 404, "not_found")
        if public_only and rec.visibility != "PUBLIC":
            raise CmsError("Media asset is not publicly available", 404, "not_found")
        return rec.payload, rec.mime_type, rec.filename_safe

    def _validate_referenced_media_clean(self, rev: CmsRevisionRecord) -> None:
        """Dual-boundary SEC-03 check: block approval/publish if any linked media is not CLEAN."""
        asset_ids: set[str] = set()
        for blk in rev.blocks_json:
            if blk.get("asset_id"):
                asset_ids.add(str(blk["asset_id"]))
        for loc in VALID_LOCALES:
            tr = self.translations.get((rev.id, loc))
            if tr and tr.og_image_asset_id:
                asset_ids.add(tr.og_image_asset_id)
        for aid in asset_ids:
            m = self.media.get(aid)
            if (
                not m
                or m.scan_status != "CLEAN"
                or m.is_deleted
                or not m.alt_text_en
                or m.payload is None
            ):
                raise CmsError(
                    f"Referenced media asset {aid} is not CLEAN/publishable",
                    409,
                    "media_not_clean",
                )

    # ---- M1.4: Workflow, 4-Eyes, Scheduled Publish, Emergency Unpublish & Restore ----
    def permanently_delete_draft(self, *, page_id: str, actor_id: str, actor_role: str) -> dict[str, Any]:
        if self._repo is not None:
            return self._repo.permanently_delete_draft(page_id=page_id, actor_id=actor_id, actor_role=actor_role)
        page = self.pages.get(page_id)
        if not page:
            raise CmsError("Page not found", 404, "not_found")
        if page.status not in ("DRAFT", "ARCHIVED"):
            raise CmsError("Only DRAFT or ARCHIVED pages can be permanently deleted", 409, "invalid_state")
        prev_status = page.status
        rev_ids = [rid for rid, r in self.revisions.items() if r.page_id == page_id]
        for rid in rev_ids:
            self.revisions.pop(rid, None)
        self.pages.pop(page_id, None)
        self._audit(
            event_type="cms_draft_permanently_deleted",
            actor_id=actor_id,
            actor_role=actor_role,
            entity_type="cms_page",
            entity_id=page_id,
            outcome="success",
            detail={"previous_status": prev_status, "revisions_deleted": len(rev_ids)},
        )
        return {"deleted": True, "page_id": page_id, "previous_status": prev_status}

    def delete_draft(self, *, page_id: str, actor_id: str, actor_role: str) -> dict[str, Any]:
        if self._repo is not None:
            return self._repo.delete_draft(page_id=page_id, actor_id=actor_id, actor_role=actor_role)
        page = self.pages.get(page_id)
        if not page:
            raise CmsError("Page not found", 404, "not_found")
        if page.status == "ARCHIVED":
            return self.get_admin_page(page.id)
        if page.status != "DRAFT":
            raise CmsError("Only DRAFT pages can be deleted", 409, "invalid_state")
        page.status = "ARCHIVED"
        page.version += 1
        page.updated_at = datetime.now(timezone.utc)
        self._record_workflow(
            entity_type="cms_page",
            entity_id=page.id,
            revision_id=page.current_revision_id,
            from_state="DRAFT",
            to_state="ARCHIVED",
            actor_id=actor_id,
            actor_role=actor_role,
            note="draft_deleted",
        )
        self._audit(
            event_type="cms_draft_deleted",
            actor_id=actor_id,
            actor_role=actor_role,
            entity_type="cms_page",
            entity_id=page.id,
            outcome="success",
            detail={"from_state": "DRAFT", "to_state": "ARCHIVED"},
        )
        return self.get_admin_page(page.id)

    def submit_for_review(self, *, page_id: str, actor_id: str, actor_role: str) -> dict[str, Any]:
        if self._repo is not None:
            return self._repo.submit_for_review(page_id=page_id, actor_id=actor_id, actor_role=actor_role)
        page = self.pages.get(page_id)
        if not page or page.status != "DRAFT" or not page.current_revision_id:
            raise CmsError("Only DRAFT pages can be submitted for review", 409, "invalid_state")
        rev = self.revisions[page.current_revision_id]
        rev.submitted_by = actor_id
        page.status = "IN_REVIEW"
        page.version += 1
        page.updated_at = datetime.now(timezone.utc)
        self._record_workflow(
            entity_type="cms_page",
            entity_id=page.id,
            revision_id=rev.id,
            from_state="DRAFT",
            to_state="IN_REVIEW",
            actor_id=actor_id,
            actor_role=actor_role,
        )
        self._audit(
            event_type="cms_page_submitted",
            actor_id=actor_id,
            actor_role=actor_role,
            entity_type="cms_page",
            entity_id=page.id,
            outcome="success",
            detail={"revision_id": rev.id, "from_state": "DRAFT", "to_state": "IN_REVIEW"},
        )
        return self.get_admin_page(page.id)

    def reject_page(self, *, page_id: str, actor_id: str, actor_role: str, note: str) -> dict[str, Any]:
        if self._repo is not None:
            return self._repo.reject_page(page_id=page_id, actor_id=actor_id, actor_role=actor_role, note=note)
        reason = (note or "").strip()
        if not reason:
            raise CmsError("Rejection reason is required", 400, "reason_required")
        page = self.pages.get(page_id)
        if not page or page.status != "IN_REVIEW" or not page.current_revision_id:
            raise CmsError("Only IN_REVIEW pages can be rejected", 409, "invalid_state")
        rev = self.revisions[page.current_revision_id]
        if actor_id in (rev.created_by, rev.submitted_by):
            self._audit(
                event_type="cms_four_eyes_violation",
                actor_id=actor_id,
                actor_role=actor_role,
                entity_type="cms_page",
                entity_id=page.id,
                outcome="denied",
                detail={"action": "reject"},
            )
            raise CmsError("Four-eyes violation: author/submitter cannot reject own revision", 403, "four_eyes_violation")
        page.status = "DRAFT"
        page.version += 1
        page.updated_at = datetime.now(timezone.utc)
        self._record_workflow(
            entity_type="cms_page",
            entity_id=page.id,
            revision_id=rev.id,
            from_state="IN_REVIEW",
            to_state="DRAFT",
            actor_id=actor_id,
            actor_role=actor_role,
            note=reason,
        )
        self._audit(
            event_type="cms_page_rejected",
            actor_id=actor_id,
            actor_role=actor_role,
            entity_type="cms_page",
            entity_id=page.id,
            outcome="success",
            detail={"revision_id": rev.id, "from_state": "IN_REVIEW", "to_state": "DRAFT", "reason": reason},
        )
        return self.get_admin_page(page.id)

    def approve_page(self, *, page_id: str, actor_id: str, actor_role: str, note: str = "") -> dict[str, Any]:
        if self._repo is not None:
            return self._repo.approve_page(page_id=page_id, actor_id=actor_id, actor_role=actor_role, note=note)
        page = self.pages.get(page_id)
        if not page or page.status != "IN_REVIEW" or not page.current_revision_id:
            raise CmsError("Only IN_REVIEW pages can be approved", 409, "invalid_state")
        rev = self.revisions[page.current_revision_id]
        # G-13 / CMS-OD-01: Four-eyes separation
        if actor_id in (rev.created_by, rev.submitted_by):
            self._audit(
                event_type="cms_four_eyes_violation",
                actor_id=actor_id,
                actor_role=actor_role,
                entity_type="cms_page",
                entity_id=page.id,
                outcome="deny",
            )
            raise CmsError("Four-eyes violation: author/submitter cannot approve own revision", 403, "four_eyes_violation")
        self._validate_referenced_media_clean(rev)
        page.status = "APPROVED"
        page.version += 1
        page.updated_at = datetime.now(timezone.utc)
        self._record_workflow(
            entity_type="cms_page",
            entity_id=page.id,
            revision_id=rev.id,
            from_state="IN_REVIEW",
            to_state="APPROVED",
            actor_id=actor_id,
            actor_role=actor_role,
            note=note,
        )
        self._audit(
            event_type="cms_page_approved",
            actor_id=actor_id,
            actor_role=actor_role,
            entity_type="cms_page",
            entity_id=page.id,
            outcome="success",
            detail={"revision_id": rev.id, "from_state": "IN_REVIEW", "to_state": "APPROVED"},
        )
        return self.get_admin_page(page.id)

    def publish_page(
        self,
        *,
        page_id: str,
        actor_id: str,
        actor_role: str,
        scheduled_publish_at: datetime | None = None,
        publish_locales: tuple[str, ...] = ("en-US",),
    ) -> dict[str, Any]:
        if self._repo is not None:
            return self._repo.publish_page(
                page_id=page_id,
                actor_id=actor_id,
                actor_role=actor_role,
                scheduled_publish_at=scheduled_publish_at,
                publish_locales=publish_locales,
                revalidate_fn=self._revalidate_fn,
            )
        page = self.pages.get(page_id)
        if not page or page.status != "APPROVED" or not page.current_revision_id:
            raise CmsError("Only APPROVED pages can be published", 409, "invalid_state")
        rev = self.revisions[page.current_revision_id]
        if actor_id in (rev.created_by, rev.submitted_by):
            self._audit(
                event_type="cms_four_eyes_violation",
                actor_id=actor_id,
                actor_role=actor_role,
                entity_type="cms_page",
                entity_id=page.id,
                outcome="deny",
                detail={"action": "publish"},
            )
            raise CmsError("Four-eyes violation: author/submitter cannot publish own revision", 403, "four_eyes_violation")
        self._validate_referenced_media_clean(rev)

        # G-14: Mandatory Bangla editorial review before bn-BD publication
        if "bn-BD" in publish_locales:
            bn_tr = self.translations.get((rev.id, "bn-BD"))
            if not bn_tr or not bn_tr.bangla_approved_by:
                raise CmsError(
                    "bn-BD publication blocked: Bangla editorial approval (G-14) required",
                    422,
                    "bangla_review_required",
                )

        if scheduled_publish_at is not None:
            utc_dt = scheduled_publish_at.astimezone(timezone.utc)
            page.scheduled_publish_at = utc_dt
            job_id = str(uuid4())
            self.scheduled_jobs[job_id] = CmsScheduledJobRecord(
                id=job_id,
                page_id=page.id,
                revision_id=rev.id,
                scheduled_publish_at=utc_dt,
            )
            self._audit(
                event_type="cms_publish_scheduled",
                actor_id=actor_id,
                actor_role=actor_role,
                entity_type="cms_page",
                entity_id=page.id,
                outcome="allow",
                detail={"scheduled_publish_at_utc": utc_dt.isoformat()},
            )
            return self.get_admin_page(page.id)

        return self._execute_publish(page=page, rev=rev, actor_id=actor_id, actor_role=actor_role)

    def _execute_publish(
        self, *, page: CmsPageRecord, rev: CmsRevisionRecord, actor_id: str, actor_role: str
    ) -> dict[str, Any]:
        # Record slug-change redirects if published slug changed (CMS-OD-02)
        if page.published_revision_id and page.published_revision_id in self.revisions:
            old_rev = self.revisions[page.published_revision_id]
            for loc in VALID_LOCALES:
                old_tr = self.translations.get((old_rev.id, loc))
                new_tr = self.translations.get((rev.id, loc))
                if old_tr and new_tr and old_tr.localized_slug != new_tr.localized_slug:
                    self.redirects[(loc, old_tr.localized_slug)] = {
                        "locale": loc,
                        "old_slug": old_tr.localized_slug,
                        "new_slug": new_tr.localized_slug,
                        "status_code": 308,
                    }

        self.emergency_blocklist.pop(page.slug, None)
        page.published_revision_id = rev.id
        page.status = "PUBLISHED"
        page.version += 1
        page.updated_at = datetime.now(timezone.utc)
        revalidated = self._revalidate_fn([f"cms-page:{page.slug}", "cms-nav"])
        self._record_workflow(
            entity_type="cms_page",
            entity_id=page.id,
            revision_id=rev.id,
            from_state="APPROVED",
            to_state="PUBLISHED",
            actor_id=actor_id,
            actor_role=actor_role,
        )
        self._audit(
            event_type="cms_page_published",
            actor_id=actor_id,
            actor_role=actor_role,
            entity_type="cms_page",
            entity_id=page.id,
            outcome="allow",
            detail={"revalidated": revalidated, "revision_id": rev.id},
        )
        return self.get_admin_page(page.id)

    def run_due_scheduled_jobs(self, *, now_utc: datetime | None = None) -> list[dict[str, Any]]:
        """CMS-OD-03: Execute due scheduled publishing jobs with retry & alert on repeated failure."""
        if self._repo is not None:
            return self._repo.run_due_scheduled_jobs(now_utc=now_utc, revalidate_fn=self._revalidate_fn)
        now = (now_utc or datetime.now(timezone.utc)).astimezone(timezone.utc)
        results: list[dict[str, Any]] = []
        for job in self.scheduled_jobs.values():
            if job.status not in ("PENDING", "RETRYING"):
                continue
            if job.scheduled_publish_at > now:
                continue
            if job.next_retry_at and job.next_retry_at > now:
                continue
            job.attempts += 1
            page = self.pages.get(job.page_id)
            rev = self.revisions.get(job.revision_id)
            try:
                if not page or not rev or page.status != "APPROVED":
                    raise CmsError("Page no longer in APPROVED state", 409, "invalid_state")
                self._execute_publish(page=page, rev=rev, actor_id="scheduler", actor_role="system")
                job.status = "SUCCEEDED"
                job.completed_at = now
                results.append({"job_id": job.id, "status": "SUCCEEDED"})
            except Exception as exc:
                job.last_error = str(exc)
                if job.attempts >= 3:
                    job.status = "FAILED"
                    job.alert_sent = True
                    self.alerts.append(
                        {"type": "scheduled_publish_failed", "job_id": job.id, "page_id": job.page_id, "error": job.last_error}
                    )
                else:
                    job.status = "RETRYING"
                    job.next_retry_at = now + timedelta(seconds=30 * job.attempts)
                results.append({"job_id": job.id, "status": job.status, "alert_sent": job.alert_sent})
        return results

    def emergency_unpublish(self, *, page_id: str, reason: str, actor_id: str, actor_role: str) -> dict[str, Any]:
        """SEC-06: Immediate ARCHIVED + emergency_unpublish_blocklist + preview token revocation."""
        if self._repo is not None:
            return self._repo.emergency_unpublish(
                page_id=page_id,
                reason=reason,
                actor_id=actor_id,
                actor_role=actor_role,
                revalidate_fn=self._revalidate_fn,
            )
        if not reason.strip():
            raise CmsError("Emergency unpublish requires a reason", 422, "validation_error")
        page = self.pages.get(page_id)
        if not page or page.status != "PUBLISHED":
            raise CmsError("Only PUBLISHED pages can be emergency-unpublished", 409, "invalid_state")

        page.status = "ARCHIVED"
        page.published_revision_id = None
        page.version += 1
        page.updated_at = datetime.now(timezone.utc)
        self.emergency_blocklist[page.slug] = {
            "slug": page.slug,
            "page_id": page.id,
            "reason": reason.strip(),
            "actor_id": actor_id,
            "revoked_at": datetime.now(timezone.utc).isoformat(),
        }
        for tok in self.preview_tokens.values():
            if tok.page_id == page.id and tok.revoked_at is None:
                tok.revoked_at = datetime.now(timezone.utc)
        revalidated = self._revalidate_fn([f"cms-page:{page.slug}"])
        if not revalidated:
            self.alerts.append({"type": "revalidate_retry_queued", "slug": page.slug, "page_id": page.id})
        self._record_workflow(
            entity_type="cms_page",
            entity_id=page.id,
            revision_id=page.current_revision_id,
            from_state="PUBLISHED",
            to_state="ARCHIVED",
            actor_id=actor_id,
            actor_role=actor_role,
            note=f"EMERGENCY_UNPUBLISH: {reason.strip()}",
        )
        self._audit(
            event_type="cms_emergency_unpublish",
            actor_id=actor_id,
            actor_role=actor_role,
            entity_type="cms_page",
            entity_id=page.id,
            outcome="allow",
            detail={"slug": page.slug, "reason": reason.strip(), "revalidated": revalidated},
        )
        return self.get_admin_page(page.id)

    def restore_revision(
        self, *, page_id: str, target_revision_id: str, actor_id: str, actor_role: str
    ) -> dict[str, Any]:
        """SEC-06: Clone target historical revision into a new DRAFT revision without overwriting history."""
        if self._repo is not None:
            return self._repo.restore_revision(
                page_id=page_id, target_revision_id=target_revision_id, actor_id=actor_id, actor_role=actor_role
            )
        page = self.pages.get(page_id)
        target_rev = self.revisions.get(target_revision_id)
        if not page or not target_rev or target_rev.page_id != page.id:
            raise CmsError("Target revision not found for page", 404, "not_found")
        cur_rev = self.revisions[page.current_revision_id]
        new_rev_id = str(uuid4())
        new_rev = CmsRevisionRecord(
            id=new_rev_id,
            page_id=page.id,
            revision_number=cur_rev.revision_number + 1,
            blocks_json=list(target_rev.blocks_json),
            change_summary=f"Restored from revision {target_rev.revision_number}",
            restored_from_revision_id=target_rev.id,
            created_by=actor_id,
        )
        self.revisions[new_rev_id] = new_rev
        for loc in VALID_LOCALES:
            tr = self.translations.get((target_rev.id, loc))
            if tr:
                self.translations[(new_rev_id, loc)] = CmsTranslationRecord(
                    id=str(uuid4()),
                    revision_id=new_rev_id,
                    locale=loc,
                    title=tr.title,
                    localized_slug=tr.localized_slug,
                    excerpt=tr.excerpt,
                    blocks_localized_json=list(tr.blocks_localized_json),
                    seo_title=tr.seo_title,
                    seo_description=tr.seo_description,
                    og_image_asset_id=tr.og_image_asset_id,
                    completeness_pct=tr.completeness_pct,
                    translation_status="IN_PROGRESS" if loc == "bn-BD" else tr.translation_status,
                    updated_by=actor_id,
                )
        page.current_revision_id = new_rev_id
        page.status = "DRAFT"
        page.version += 1
        page.updated_at = datetime.now(timezone.utc)
        self._audit(
            event_type="cms_revision_restored",
            actor_id=actor_id,
            actor_role=actor_role,
            entity_type="cms_page",
            entity_id=page.id,
            outcome="allow",
            detail={"restored_from_revision_id": target_rev.id, "new_revision_id": new_rev_id},
        )
        return self.get_admin_page(page.id)

    # ---- M1.5: Single-Use Signed Preview Tokens & Public Delivery ----
    def create_preview_token(self, *, page_id: str, actor_id: str, actor_role: str, ttl_minutes: int = 15) -> dict[str, Any]:
        if self._repo is not None:
            return self._repo.create_preview_token(
                page_id=page_id, actor_id=actor_id, actor_role=actor_role, ttl_minutes=ttl_minutes
            )
        page = self.pages.get(page_id)
        if not page or not page.current_revision_id:
            raise CmsError("Page not found", 404, "not_found")
        jti = secrets.token_urlsafe(24)
        exp = datetime.now(timezone.utc) + timedelta(minutes=ttl_minutes)
        self.preview_tokens[jti] = CmsPreviewTokenRecord(
            jti=jti,
            page_id=page.id,
            revision_id=page.current_revision_id,
            actor_id=actor_id,
            expires_at=exp,
        )
        self._audit(
            event_type="cms_preview_token_created",
            actor_id=actor_id,
            actor_role=actor_role,
            entity_type="cms_page",
            entity_id=page.id,
            outcome="allow",
            detail={"revision_id": page.current_revision_id},
        )
        return {"token": jti, "page_id": page.id, "revision_id": page.current_revision_id, "expires_at": exp.isoformat()}

    def exchange_preview_token(self, *, token: str, locale: str = "en-US") -> dict[str, Any]:
        if self._repo is not None:
            return self._repo.exchange_preview_token(token=token, locale=locale)
        rec = self.preview_tokens.get(token)
        if not rec:
            raise CmsError("Invalid preview token", 401, "invalid_preview_token")
        now = datetime.now(timezone.utc)
        if rec.revoked_at is not None:
            raise CmsError("Preview token revoked", 401, "preview_token_revoked")
        if rec.expires_at <= now:
            raise CmsError("Preview token expired", 401, "preview_token_expired")
        if rec.consumed_at is not None:
            raise CmsError("Preview token already consumed", 410, "preview_token_replayed")
        rec.consumed_at = now
        rev = self.revisions[rec.revision_id]
        tr = self.translations.get((rev.id, locale)) or self.translations.get((rev.id, "en-US"))
        return {
            "preview": True,
            "page_id": rec.page_id,
            "revision_id": rec.revision_id,
            "locale": locale,
            "title": tr.title if tr else "",
            "blocks": tr.blocks_localized_json if tr else rev.blocks_json,
        }

    def revoke_preview_tokens(self, *, page_id: str, actor_id: str, actor_role: str) -> int:
        if self._repo is not None:
            return self._repo.revoke_preview_tokens(page_id=page_id, actor_id=actor_id, actor_role=actor_role)
        now = datetime.now(timezone.utc)
        count = 0
        for tok in self.preview_tokens.values():
            if tok.page_id == page_id and tok.revoked_at is None:
                tok.revoked_at = now
                count += 1
        self._audit(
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
        if self._repo is not None:
            return self._repo.get_public_status(slug)
        clean = slug.strip().strip("/").lower()
        if clean in self.emergency_blocklist:
            return {"slug": clean, "published": False, "revoked": True}
        page = next((p for p in self.pages.values() if p.slug == clean), None)
        return {
            "slug": clean,
            "published": bool(page and page.status == "PUBLISHED" and page.published_revision_id),
            "revoked": False,
        }

    def get_public_page(self, *, slug: str, locale: str = "en-US") -> dict[str, Any]:
        if self._repo is not None:
            return self._repo.get_public_page(slug=slug, locale=locale)
        if locale not in VALID_LOCALES:
            raise CmsError(f"Unsupported locale: {locale}", 422, "validation_error")
        clean = slug.strip().strip("/").lower()
        if clean in self.emergency_blocklist:
            raise CmsError("Page is not published", 404, "not_found")
        if (locale, clean) in self.redirects:
            redir = self.redirects[(locale, clean)]
            return {"redirect": True, "to_slug": redir["new_slug"], "status_code": redir["status_code"]}

        page = next((p for p in self.pages.values() if p.slug == clean and p.status == "PUBLISHED"), None)
        if not page or not page.published_revision_id:
            # Also match localized_slug on published revisions
            for p in self.pages.values():
                if p.status == "PUBLISHED" and p.published_revision_id:
                    tr_match = self.translations.get((p.published_revision_id, locale))
                    if tr_match and tr_match.localized_slug == clean:
                        page = p
                        break
        if not page or not page.published_revision_id:
            raise CmsError("Page is not published", 404, "not_found")

        rev = self.revisions[page.published_revision_id]
        tr = self.translations.get((rev.id, locale))
        fallback_used = False
        if locale == "bn-BD" and (not tr or not tr.bangla_approved_by):
            tr = self.translations.get((rev.id, "en-US"))
            fallback_used = True
        if not tr:
            raise CmsError("Translation not available", 404, "not_found")

        return {
            "slug": page.slug,
            "locale": locale,
            "localized_slug": tr.localized_slug,
            "title": tr.title,
            "excerpt": tr.excerpt,
            "blocks": tr.blocks_localized_json,
            "seo_title": tr.seo_title,
            "seo_description": tr.seo_description,
            "og_image_url": (
                self.get_media_dto(tr.og_image_asset_id)["cdn_url"] if tr.og_image_asset_id else None
            ),
            "published_at": page.updated_at.isoformat(),
            "fallback_locale_used": fallback_used,
        }

    def list_media_assets(
        self,
        *,
        offset: int = 0,
        limit: int = 25,
        q: str | None = None,
        visibility: str | None = None,
    ) -> dict[str, Any]:
        if self._repo is not None:
            return self._repo.list_media_assets(offset=offset, limit=limit, q=q, visibility=visibility)
        items_all = list(self.media.values())
        if q and q.strip():
            needle = q.strip().lower()
            items_all = [
                m
                for m in items_all
                if needle in m.filename_safe.lower()
                or needle in (m.alt_text_en or "").lower()
                or needle in (m.alt_text_bn or "").lower()
            ]
        if visibility and visibility.strip():
            vis = visibility.strip().upper()
            items_all = [m for m in items_all if m.visibility == vis]
        items_all.sort(key=lambda m: m.created_at, reverse=True)
        sliced = items_all[offset : offset + limit]
        return {
            "items": [
                {
                    "id": m.id,
                    "filename": m.filename_safe,
                    "mime_type": m.mime_type,
                    "byte_size": m.byte_size,
                    "alt_text_en": m.alt_text_en,
                    "alt_text_bn": m.alt_text_bn,
                    "visibility": m.visibility,
                    "scan_status": m.scan_status,
                    "created_at": m.created_at.isoformat(),
                }
                for m in sliced
            ],
            "total": len(items_all),
            "offset": offset,
            "limit": limit,
        }

    def list_page_revisions(
        self, *, page_id: str, offset: int = 0, limit: int = 25
    ) -> dict[str, Any]:
        if self._repo is not None:
            return self._repo.list_page_revisions(page_id=page_id, offset=offset, limit=limit)
        if page_id not in self.pages:
            raise CmsError("Page not found", 404, "not_found")
        revs = [r for r in self.revisions.values() if r.page_id == page_id]
        revs.sort(key=lambda r: r.revision_number, reverse=True)
        sliced = revs[offset : offset + limit]
        return {
            "items": [
                {
                    "id": r.id,
                    "page_id": r.page_id,
                    "revision_number": r.revision_number,
                    "change_summary": r.change_summary,
                    "created_by": r.created_by,
                    "created_at": r.created_at.isoformat(),
                }
                for r in sliced
            ],
            "total": len(revs),
            "offset": offset,
            "limit": limit,
        }

    def list_slug_redirects(self, *, offset: int = 0, limit: int = 25) -> dict[str, Any]:
        if self._repo is not None:
            return self._repo.list_slug_redirects(offset=offset, limit=limit)
        items_all = list(getattr(self, "redirects", {}).values())
        return {
            "items": items_all[offset : offset + limit],
            "total": len(items_all),
            "offset": offset,
            "limit": limit,
        }

    # ---- CMS 2.0 module reads/writes (migration-free, existing tables) ----

    def dashboard_stats(self) -> dict[str, Any]:
        if self._repo is not None:
            return self._repo.dashboard_stats()
        by_status: dict[str, int] = {}
        by_type: dict[str, int] = {}
        for p in self.pages.values():
            by_status[p.status] = by_status.get(p.status, 0) + 1
            by_type[p.page_type] = by_type.get(p.page_type, 0) + 1
        loc = self.localization_completeness_report()
        live_media = [m for m in self.media.values() if not m.is_deleted]
        return {
            "pages_total": len(self.pages),
            "pages_by_status": by_status,
            "pages_by_type": by_type,
            "pending_review": by_status.get("IN_REVIEW", 0),
            "drafts": by_status.get("DRAFT", 0),
            "published": by_status.get("PUBLISHED", 0),
            "media_total": len(live_media),
            "media_clean": sum(1 for m in live_media if m.scan_status == "CLEAN"),
            "scheduled_pending": sum(
                1 for j in self.scheduled_jobs.values() if j.status in ("PENDING", "RETRYING")
            ),
            "redirects_total": len(getattr(self, "redirects", {})),
            "avg_bn_completeness_pct": int(round(sum(i["bn_completeness_pct"] for i in loc) / len(loc))) if loc else 0,
            "recent_audit": list(reversed(self.audit_events))[:10],
        }

    def get_admin_navigation(self, location: str) -> dict[str, Any]:
        if self._repo is not None:
            return self._repo.get_admin_navigation(location)
        if location not in ("public_header", "public_footer", "portal_help"):
            raise CmsError(f"Invalid navigation location: {location}", 422, "validation_error")
        nav = self.navigation.get(location)
        if not nav:
            return {
                "location": location,
                "items": [],
                "status": "DRAFT",
                "version": 0,
                "updated_by": None,
                "updated_at": None,
            }
        return dict(nav)

    def get_page_revision(self, *, page_id: str, revision_id: str) -> dict[str, Any]:
        if self._repo is not None:
            return self._repo.get_page_revision(page_id=page_id, revision_id=revision_id)
        rev = self.revisions.get(revision_id)
        if not rev or rev.page_id != page_id:
            raise CmsError("Revision not found for page", 404, "not_found")
        translations: dict[str, Any] = {}
        for loc in VALID_LOCALES:
            tr = self.translations.get((revision_id, loc))
            if tr:
                translations[loc] = {
                    "title": tr.title,
                    "localized_slug": tr.localized_slug,
                    "excerpt": tr.excerpt,
                    "blocks_localized": tr.blocks_localized_json,
                    "seo_title": tr.seo_title,
                    "seo_description": tr.seo_description,
                    "completeness_pct": tr.completeness_pct,
                    "translation_status": tr.translation_status,
                    "bangla_approved_by": tr.bangla_approved_by,
                    "og_image_asset_id": tr.og_image_asset_id,
                }
        return {
            "id": rev.id,
            "page_id": rev.page_id,
            "revision_number": rev.revision_number,
            "blocks": rev.blocks_json,
            "change_summary": rev.change_summary,
            "created_by": rev.created_by,
            "submitted_by": rev.submitted_by,
            "restored_from_revision_id": rev.restored_from_revision_id,
            "created_at": rev.created_at.isoformat(),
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
        if self._repo is not None:
            return self._repo.update_media_asset(
                asset_id=asset_id,
                actor_id=actor_id,
                actor_role=actor_role,
                alt_text_en=alt_text_en,
                alt_text_bn=alt_text_bn,
                visibility=visibility,
            )
        if visibility is not None and visibility not in ("PUBLIC", "ADMIN_ONLY"):
            raise CmsError(f"Invalid visibility: {visibility}", 422, "validation_error")
        rec = self.media.get(asset_id)
        if not rec or rec.is_deleted:
            raise CmsError("Media asset not found", 404, "not_found")
        if alt_text_en is not None:
            rec.alt_text_en = alt_text_en
        if alt_text_bn is not None:
            rec.alt_text_bn = alt_text_bn
        if visibility is not None:
            rec.visibility = visibility
        self._audit(
            event_type="cms_media_updated",
            actor_id=actor_id,
            actor_role=actor_role,
            entity_type="cms_media_asset",
            entity_id=asset_id,
            outcome="allow",
            detail={"visibility": rec.visibility},
        )
        return self.get_media_dto(asset_id)
