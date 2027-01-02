"""BFF FastAPI Router for Erasyntech CMS M1 (Public Delivery & Admin Authoring)."""

from __future__ import annotations

from datetime import datetime
import hashlib
import hmac
import json
from typing import Any
from uuid import uuid4

from fastapi import APIRouter, Cookie, Depends, Header, HTTPException, Query, Response
import psycopg
from pydantic import BaseModel, Field

from erasyntech_control.cms import CmsError, CmsService

from .platform_permissions import PLATFORM_ROLE_PERMISSIONS, PlatformPermission
from .security import SessionRecord, SessionStoreProtocol, emit_audit_event

SESSION_COOKIE_NAME = "erasyntech_session"


class CmsPageCreateBody(BaseModel):
    page_type: str = Field(min_length=1, max_length=40)
    slug: str = Field(min_length=1, max_length=160)
    title_en: str = Field(min_length=1, max_length=200)
    blocks: list[dict[str, Any]] = Field(default_factory=list)
    seo_title_en: str = Field(default="", max_length=160)
    seo_description_en: str = Field(default="", max_length=320)
    change_summary: str = Field(default="Initial draft", max_length=240)


class CmsPageUpdateBody(BaseModel):
    expected_version: int = Field(ge=1)
    blocks: list[dict[str, Any]] = Field(default_factory=list)
    change_summary: str = Field(min_length=1, max_length=240)


class CmsTranslationUpsertBody(BaseModel):
    locale: str
    title: str = Field(min_length=1, max_length=200)
    localized_slug: str = Field(min_length=1, max_length=160)
    blocks_localized: list[dict[str, Any]] = Field(default_factory=list)
    seo_title: str = Field(default="", max_length=160)
    seo_description: str = Field(default="", max_length=320)
    excerpt: str = Field(default="", max_length=320)
    og_image_asset_id: str | None = None


class CmsDecisionNoteBody(BaseModel):
    note: str = Field(default="", max_length=500)


class CmsPublishBody(BaseModel):
    scheduled_publish_at: datetime | None = None
    publish_locales: list[str] = Field(default_factory=lambda: ["en-US"])


class CmsEmergencyUnpublishBody(BaseModel):
    reason: str = Field(min_length=3, max_length=500)


class CmsRestoreRevisionBody(BaseModel):
    target_revision_id: str = Field(min_length=1)


class CmsNavigationUpsertBody(BaseModel):
    location: str
    items: list[dict[str, Any]] = Field(default_factory=list)
    publish: bool = False


class CmsMediaUploadBody(BaseModel):
    filename: str = Field(min_length=1, max_length=160)
    declared_mime: str = Field(min_length=3, max_length=80)
    content_base64: str = Field(min_length=1)
    alt_text_en: str = Field(default="", max_length=240)
    alt_text_bn: str = Field(default="", max_length=240)
    visibility: str = Field(default="PUBLIC")


class CmsMediaUpdateBody(BaseModel):
    alt_text_en: str | None = Field(default=None, max_length=240)
    alt_text_bn: str | None = Field(default=None, max_length=240)
    visibility: str | None = Field(default=None, max_length=20)


class CmsPreviewExchangeBody(BaseModel):
    token: str = Field(min_length=8)
    locale: str = Field(default="en-US")


def create_cms_router(
    *,
    sessions: SessionStoreProtocol,
    cms_service: CmsService,
) -> APIRouter:
    router = APIRouter()
    idem_cache: dict[tuple[str, str, str], tuple[str, dict[str, Any]]] = {}

    def _require_session(
        session_id: str | None = Cookie(default=None, alias=SESSION_COOKIE_NAME),
    ) -> SessionRecord:
        rec = sessions.get(session_id)
        if rec is None:
            raise HTTPException(status_code=401, detail="Authentication required")
        return rec

    def _require_csrf(
        session: SessionRecord,
        csrf_header: str | None,
    ) -> None:
        if not csrf_header or not hmac.compare_digest(csrf_header, session.csrf_token):
            raise HTTPException(status_code=403, detail="CSRF token invalid or missing")

    def require_platform_access(perm: PlatformPermission, *, write: bool = False):
        def _dep(
            session: SessionRecord = Depends(_require_session),
            csrf_header: str | None = Header(default=None, alias="X-CSRF-Token"),
        ) -> SessionRecord:
            corr_id = str(uuid4())
            if session.mfa_required and not session.mfa_verified:
                raise HTTPException(status_code=403, detail="MFA verification required")
            if write:
                _require_csrf(session, csrf_header)
            if perm not in session.platform_permissions:
                emit_audit_event(
                    event_type="cms_access_denied",
                    outcome="deny",
                    correlation_id=corr_id,
                    subject=session.subject,
                    permission=perm.value,
                )
                raise HTTPException(
                    status_code=403,
                    detail=f"Missing required platform permission: {perm.value}",
                )
            return session

        return _dep

    def _handle_cms_error(exc: CmsError) -> HTTPException:
        return HTTPException(
            status_code=exc.status_code,
            detail=exc.message,
            headers={"X-Error-Code": exc.code},
        )

    def _handle_db_error(exc: psycopg.Error) -> HTTPException:
        return HTTPException(
            status_code=503,
            detail="CMS database unavailable",
            headers={"X-Error-Code": "cms_db_unavailable"},
        )

    # ---- Admin Proxy Session Endpoint (SEC-02) ----
    @router.get("/api/v1/admin/session")
    def admin_session_check(
        scope: str = Query(default="cms"),
        session: SessionRecord = Depends(_require_session),
    ) -> dict[str, Any]:
        if session.mfa_required and not session.mfa_verified:
            raise HTTPException(status_code=403, detail="MFA verification required")
        if scope == "cms":
            if PlatformPermission.CMS_PAGE_READ not in session.platform_permissions:
                raise HTTPException(status_code=403, detail="CMS administrator access required")
        elif scope == "superadmin":
            if session.role_name != "super_admin":
                raise HTTPException(status_code=403, detail="Super Admin access required")
        else:
            raise HTTPException(status_code=403, detail=f"Unauthorized admin scope: {scope}")
        return {
            "authorized": True,
            "scope": scope,
            "role": session.role_name,
            "subject": session.subject,
            "platform_permissions": sorted(p.value for p in session.platform_permissions),
            "mfa_verified": session.mfa_verified,
        }

    # ---- Public CMS Delivery Endpoints (No Auth; Published Only) ----
    @router.get("/api/v1/public/cms/status/{slug}")
    def public_cms_status(slug: str, response: Response) -> dict[str, Any]:
        response.headers["Cache-Control"] = "no-store, private"
        try:
            return cms_service.get_public_status(slug)
        except psycopg.Error as exc:
            raise _handle_db_error(exc) from exc

    @router.get("/api/v1/public/cms/pages/{slug}")
    def public_cms_page(
        slug: str,
        response: Response,
        locale: str = Query(default="en-US"),
    ) -> dict[str, Any]:
        try:
            data = cms_service.get_public_page(slug=slug, locale=locale)
            response.headers["Cache-Control"] = "public, s-maxage=60, stale-while-revalidate=0"
            return data
        except CmsError as exc:
            raise _handle_cms_error(exc) from exc
        except psycopg.Error as exc:
            raise _handle_db_error(exc) from exc

    @router.get("/api/v1/public/cms/navigation")
    def public_cms_navigation(
        location: str = Query(default="public_header"),
    ) -> dict[str, Any]:
        return cms_service.get_public_navigation(location)

    @router.get("/api/v1/public/cms/media/{asset_id}/content")
    def public_cms_media_content(asset_id: str) -> Response:
        try:
            data, mime, filename = cms_service.get_media_content_bytes(asset_id, public_only=True)
        except CmsError as exc:
            raise _handle_cms_error(exc) from exc
        except Exception as exc:
            raise HTTPException(status_code=503, detail="Media storage unavailable") from exc
        return Response(
            content=data,
            media_type=mime,
            headers={
                "Cache-Control": "public, max-age=60",
                "Content-Disposition": f'inline; filename="{filename}"',
            },
        )

    @router.get("/api/v1/public/cms/media/{asset_id}")
    def public_cms_media(asset_id: str) -> dict[str, Any]:
        try:
            return cms_service.get_public_media_dto(asset_id)
        except CmsError as exc:
            raise _handle_cms_error(exc) from exc
        except psycopg.Error as exc:
            raise _handle_db_error(exc) from exc

    # ---- Admin CMS Page & Workflow Endpoints ----
    @router.get("/api/v1/admin/cms/pages")
    def admin_list_pages(
        offset: int = Query(default=0, ge=0),
        limit: int = Query(default=25, ge=1, le=100),
        status: str | None = Query(default=None),
        page_type: str | None = Query(default=None),
        _session: SessionRecord = Depends(require_platform_access(PlatformPermission.CMS_PAGE_READ)),
    ) -> dict[str, Any]:
        return cms_service.list_admin_pages(offset=offset, limit=limit, status=status, page_type=page_type)

    @router.get("/api/v1/admin/cms/dashboard")
    def admin_cms_dashboard(
        _session: SessionRecord = Depends(require_platform_access(PlatformPermission.CMS_PAGE_READ)),
    ) -> dict[str, Any]:
        return cms_service.dashboard_stats()

    @router.get("/api/v1/admin/cms/pages/{page_id}")
    def admin_get_page(
        page_id: str,
        _session: SessionRecord = Depends(require_platform_access(PlatformPermission.CMS_PAGE_READ)),
    ) -> dict[str, Any]:
        try:
            return cms_service.get_admin_page(page_id)
        except CmsError as exc:
            raise _handle_cms_error(exc) from exc

    @router.get("/api/v1/admin/cms/roles")
    def admin_cms_roles(
        _session: SessionRecord = Depends(require_platform_access(PlatformPermission.CMS_PAGE_READ)),
    ) -> dict[str, Any]:
        roles = [
            {"role": role, "permissions": sorted(p.value for p in perms)}
            for role, perms in sorted(PLATFORM_ROLE_PERMISSIONS.items())
        ]
        return {"roles": roles}

    @router.post("/api/v1/admin/cms/scheduled/run-due")
    def admin_run_due_scheduled(
        _session: SessionRecord = Depends(
            require_platform_access(PlatformPermission.CMS_PAGE_PUBLISH, write=True)
        ),
    ) -> dict[str, Any]:
        jobs = cms_service.run_due_scheduled_jobs()
        return {"jobs": jobs, "executed": len(jobs)}

    @router.post("/api/v1/admin/cms/pages", status_code=201)
    def admin_create_page(
        body: CmsPageCreateBody,
        idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
        session: SessionRecord = Depends(
            require_platform_access(PlatformPermission.CMS_PAGE_WRITE, write=True)
        ),
    ) -> dict[str, Any]:
        payload_hash = hashlib.sha256(body.model_dump_json().encode("utf-8")).hexdigest()
        if idempotency_key:
            try:
                cached = cms_service.check_idempotency(
                    actor_id=session.subject,
                    endpoint="POST:/api/v1/admin/cms/pages",
                    idempotency_key=idempotency_key,
                    payload_hash=payload_hash,
                )
            except CmsError as exc:
                raise _handle_cms_error(exc) from exc
            if cached is not None:
                return cached
        try:
            res = cms_service.create_page(
                page_type=body.page_type,
                slug=body.slug,
                title_en=body.title_en,
                blocks=body.blocks,
                seo_title_en=body.seo_title_en,
                seo_description_en=body.seo_description_en,
                change_summary=body.change_summary,
                actor_id=session.subject,
                actor_role=session.role_name,
            )
            if idempotency_key:
                cms_service.store_idempotency(
                    actor_id=session.subject,
                    endpoint="POST:/api/v1/admin/cms/pages",
                    idempotency_key=idempotency_key,
                    payload_hash=payload_hash,
                    response=res,
                )
            return res
        except CmsError as exc:
            raise _handle_cms_error(exc) from exc

    @router.put("/api/v1/admin/cms/pages/{page_id}")
    def admin_update_page(
        page_id: str,
        body: CmsPageUpdateBody,
        session: SessionRecord = Depends(
            require_platform_access(PlatformPermission.CMS_PAGE_WRITE, write=True)
        ),
    ) -> dict[str, Any]:
        try:
            return cms_service.update_page(
                page_id=page_id,
                expected_version=body.expected_version,
                blocks=body.blocks,
                change_summary=body.change_summary,
                actor_id=session.subject,
                actor_role=session.role_name,
            )
        except CmsError as exc:
            raise _handle_cms_error(exc) from exc

    @router.delete("/api/v1/admin/cms/pages/{page_id}/permanent")
    def admin_permanently_delete_draft(
        page_id: str,
        session: SessionRecord = Depends(
            require_platform_access(PlatformPermission.CMS_PAGE_WRITE, write=True)
        ),
    ) -> dict[str, Any]:
        try:
            return cms_service.permanently_delete_draft(
                page_id=page_id, actor_id=session.subject, actor_role=session.role_name
            )
        except CmsError as exc:
            raise _handle_cms_error(exc) from exc

    @router.delete("/api/v1/admin/cms/pages/{page_id}")
    def admin_delete_draft(
        page_id: str,
        session: SessionRecord = Depends(
            require_platform_access(PlatformPermission.CMS_PAGE_WRITE, write=True)
        ),
    ) -> dict[str, Any]:
        try:
            return cms_service.delete_draft(
                page_id=page_id, actor_id=session.subject, actor_role=session.role_name
            )
        except CmsError as exc:
            raise _handle_cms_error(exc) from exc

    @router.post("/api/v1/admin/cms/pages/{page_id}/submit-review")
    def admin_submit_review(
        page_id: str,
        session: SessionRecord = Depends(
            require_platform_access(PlatformPermission.CMS_PAGE_SUBMIT_REVIEW, write=True)
        ),
    ) -> dict[str, Any]:
        try:
            return cms_service.submit_for_review(
                page_id=page_id, actor_id=session.subject, actor_role=session.role_name
            )
        except CmsError as exc:
            raise _handle_cms_error(exc) from exc

    @router.post("/api/v1/admin/cms/pages/{page_id}/reject")
    def admin_reject_page(
        page_id: str,
        body: CmsDecisionNoteBody = CmsDecisionNoteBody(),
        session: SessionRecord = Depends(
            require_platform_access(PlatformPermission.CMS_PAGE_REVIEW, write=True)
        ),
    ) -> dict[str, Any]:
        try:
            return cms_service.reject_page(
                page_id=page_id,
                actor_id=session.subject,
                actor_role=session.role_name,
                note=body.note,
            )
        except CmsError as exc:
            raise _handle_cms_error(exc) from exc

    @router.post("/api/v1/admin/cms/pages/{page_id}/approve")
    def admin_approve_page(
        page_id: str,
        body: CmsDecisionNoteBody = CmsDecisionNoteBody(),
        session: SessionRecord = Depends(
            require_platform_access(PlatformPermission.CMS_PAGE_REVIEW, write=True)
        ),
    ) -> dict[str, Any]:
        try:
            return cms_service.approve_page(
                page_id=page_id,
                actor_id=session.subject,
                actor_role=session.role_name,
                note=body.note,
            )
        except CmsError as exc:
            raise _handle_cms_error(exc) from exc

    @router.post("/api/v1/admin/cms/pages/{page_id}/publish")
    def admin_publish_page(
        page_id: str,
        body: CmsPublishBody = CmsPublishBody(),
        session: SessionRecord = Depends(
            require_platform_access(PlatformPermission.CMS_PAGE_PUBLISH, write=True)
        ),
    ) -> dict[str, Any]:
        try:
            return cms_service.publish_page(
                page_id=page_id,
                actor_id=session.subject,
                actor_role=session.role_name,
                scheduled_publish_at=body.scheduled_publish_at,
                publish_locales=tuple(body.publish_locales),
            )
        except CmsError as exc:
            raise _handle_cms_error(exc) from exc

    @router.post("/api/v1/admin/cms/pages/{page_id}/emergency-unpublish")
    def admin_emergency_unpublish(
        page_id: str,
        body: CmsEmergencyUnpublishBody,
        session: SessionRecord = Depends(
            require_platform_access(PlatformPermission.CMS_PAGE_EMERGENCY_UNPUBLISH, write=True)
        ),
    ) -> dict[str, Any]:
        try:
            return cms_service.emergency_unpublish(
                page_id=page_id,
                reason=body.reason,
                actor_id=session.subject,
                actor_role=session.role_name,
            )
        except CmsError as exc:
            raise _handle_cms_error(exc) from exc

    @router.post("/api/v1/admin/cms/pages/{page_id}/restore-revision")
    def admin_restore_revision(
        page_id: str,
        body: CmsRestoreRevisionBody,
        session: SessionRecord = Depends(
            require_platform_access(PlatformPermission.CMS_PAGE_WRITE, write=True)
        ),
    ) -> dict[str, Any]:
        try:
            return cms_service.restore_revision(
                page_id=page_id,
                target_revision_id=body.target_revision_id,
                actor_id=session.subject,
                actor_role=session.role_name,
            )
        except CmsError as exc:
            raise _handle_cms_error(exc) from exc

    # ---- Localization & Navigation Endpoints ----
    @router.put("/api/v1/admin/cms/revisions/{revision_id}/translations")
    def admin_upsert_translation(
        revision_id: str,
        body: CmsTranslationUpsertBody,
        session: SessionRecord = Depends(
            require_platform_access(PlatformPermission.CMS_LOCALIZATION_WRITE, write=True)
        ),
    ) -> dict[str, Any]:
        try:
            return cms_service.upsert_translation(
                revision_id=revision_id,
                locale=body.locale,
                title=body.title,
                localized_slug=body.localized_slug,
                blocks_localized=body.blocks_localized,
                seo_title=body.seo_title,
                seo_description=body.seo_description,
                excerpt=body.excerpt,
                og_image_asset_id=body.og_image_asset_id,
                actor_id=session.subject,
            )
        except CmsError as exc:
            raise _handle_cms_error(exc) from exc

    @router.post("/api/v1/admin/cms/revisions/{revision_id}/approve-bangla")
    def admin_approve_bangla(
        revision_id: str,
        session: SessionRecord = Depends(
            require_platform_access(PlatformPermission.CMS_LOCALIZATION_REVIEW, write=True)
        ),
    ) -> dict[str, Any]:
        try:
            return cms_service.approve_bangla_translation(
                revision_id=revision_id,
                actor_id=session.subject,
                actor_role=session.role_name,
            )
        except CmsError as exc:
            raise _handle_cms_error(exc) from exc

    @router.get("/api/v1/admin/cms/localization/completeness")
    def admin_localization_completeness(
        _session: SessionRecord = Depends(require_platform_access(PlatformPermission.CMS_PAGE_READ)),
    ) -> dict[str, Any]:
        items = cms_service.localization_completeness_report()
        return {"items": items, "total": len(items), "offset": 0, "limit": len(items) or 25}

    @router.get("/api/v1/admin/cms/navigation")
    def admin_get_navigation(
        location: str = Query(default="public_header"),
        _session: SessionRecord = Depends(require_platform_access(PlatformPermission.CMS_PAGE_READ)),
    ) -> dict[str, Any]:
        try:
            return cms_service.get_admin_navigation(location)
        except CmsError as exc:
            raise _handle_cms_error(exc) from exc

    @router.put("/api/v1/admin/cms/navigation")
    def admin_upsert_navigation(
        body: CmsNavigationUpsertBody,
        session: SessionRecord = Depends(
            require_platform_access(PlatformPermission.CMS_NAV_WRITE, write=True)
        ),
    ) -> dict[str, Any]:
        if body.publish and PlatformPermission.CMS_NAV_PUBLISH not in session.platform_permissions:
            raise HTTPException(status_code=403, detail="Missing cms:nav:publish permission")
        try:
            return cms_service.upsert_navigation(
                location=body.location,
                items=body.items,
                actor_id=session.subject,
                actor_role=session.role_name,
                publish=body.publish,
            )
        except CmsError as exc:
            raise _handle_cms_error(exc) from exc

    # ---- Media Endpoints ----
    @router.post("/api/v1/admin/cms/media", status_code=201)
    def admin_upload_media(
        body: CmsMediaUploadBody,
        session: SessionRecord = Depends(
            require_platform_access(PlatformPermission.CMS_MEDIA_UPLOAD, write=True)
        ),
    ) -> dict[str, Any]:
        import base64

        try:
            raw = base64.b64decode(body.content_base64, validate=True)
        except Exception as exc:
            raise HTTPException(status_code=422, detail="Invalid base64 payload") from exc
        try:
            return cms_service.upload_and_scan_media(
                filename=body.filename,
                declared_mime=body.declared_mime,
                payload=raw,
                alt_text_en=body.alt_text_en,
                alt_text_bn=body.alt_text_bn,
                visibility=body.visibility,
                actor_id=session.subject,
                actor_role=session.role_name,
            )
        except CmsError as exc:
            raise _handle_cms_error(exc) from exc

    @router.put("/api/v1/admin/cms/media/{asset_id}")
    def admin_update_media(
        asset_id: str,
        body: CmsMediaUpdateBody,
        session: SessionRecord = Depends(
            require_platform_access(PlatformPermission.CMS_MEDIA_MANAGE, write=True)
        ),
    ) -> dict[str, Any]:
        try:
            return cms_service.update_media_asset(
                asset_id=asset_id,
                actor_id=session.subject,
                actor_role=session.role_name,
                alt_text_en=body.alt_text_en,
                alt_text_bn=body.alt_text_bn,
                visibility=body.visibility,
            )
        except CmsError as exc:
            raise _handle_cms_error(exc) from exc

    @router.delete("/api/v1/admin/cms/media/{asset_id}")
    def admin_delete_media(
        asset_id: str,
        session: SessionRecord = Depends(
            require_platform_access(PlatformPermission.CMS_MEDIA_MANAGE, write=True)
        ),
    ) -> dict[str, Any]:
        try:
            return cms_service.quarantine_or_delete_media(
                asset_id=asset_id, actor_id=session.subject, actor_role=session.role_name
            )
        except CmsError as exc:
            raise _handle_cms_error(exc) from exc

    # ---- Preview Token Endpoints (Single-Use, No-Store) ----
    @router.post("/api/v1/admin/cms/pages/{page_id}/preview-token")
    def admin_create_preview_token(
        page_id: str,
        session: SessionRecord = Depends(
            require_platform_access(PlatformPermission.CMS_PREVIEW_CREATE, write=True)
        ),
    ) -> dict[str, Any]:
        try:
            return cms_service.create_preview_token(
                page_id=page_id, actor_id=session.subject, actor_role=session.role_name
            )
        except CmsError as exc:
            raise _handle_cms_error(exc) from exc

    @router.post("/api/v1/admin/cms/preview/exchange")
    def admin_exchange_preview_token(
        body: CmsPreviewExchangeBody,
        response: Response,
    ) -> dict[str, Any]:
        response.headers["Cache-Control"] = "no-store, private"
        try:
            return cms_service.exchange_preview_token(token=body.token, locale=body.locale)
        except CmsError as exc:
            raise _handle_cms_error(exc) from exc

    @router.delete("/api/v1/admin/cms/pages/{page_id}/preview-token")
    def admin_revoke_preview_tokens(
        page_id: str,
        session: SessionRecord = Depends(
            require_platform_access(PlatformPermission.CMS_PREVIEW_CREATE, write=True)
        ),
    ) -> dict[str, Any]:
        count = cms_service.revoke_preview_tokens(
            page_id=page_id, actor_id=session.subject, actor_role=session.role_name
        )
        return {"revoked_count": count}

    @router.get("/api/v1/admin/cms/media")
    def admin_list_media(
        offset: int = Query(default=0, ge=0),
        limit: int = Query(default=25, ge=1, le=100),
        q: str | None = Query(default=None, max_length=120),
        visibility: str | None = Query(default=None, max_length=20),
        _session: SessionRecord = Depends(require_platform_access(PlatformPermission.CMS_MEDIA_MANAGE)),
    ) -> dict[str, Any]:
        return cms_service.list_media_assets(offset=offset, limit=limit, q=q, visibility=visibility)

    @router.get("/api/v1/admin/cms/media/{asset_id}/content")
    def admin_cms_media_content(
        asset_id: str,
        _session: SessionRecord = Depends(require_platform_access(PlatformPermission.CMS_MEDIA_MANAGE)),
    ) -> Response:
        try:
            data, mime, filename = cms_service.get_media_content_bytes(asset_id, public_only=False)
        except CmsError as exc:
            raise _handle_cms_error(exc) from exc
        except Exception as exc:
            raise HTTPException(status_code=503, detail="Media storage unavailable") from exc
        return Response(
            content=data,
            media_type=mime,
            headers={
                "Cache-Control": "no-store, private",
                "Content-Disposition": f'inline; filename="{filename}"',
            },
        )

    @router.get("/api/v1/admin/cms/pages/{page_id}/revisions")
    def admin_list_page_revisions(
        page_id: str,
        offset: int = Query(default=0, ge=0),
        limit: int = Query(default=25, ge=1, le=100),
        _session: SessionRecord = Depends(require_platform_access(PlatformPermission.CMS_PAGE_READ)),
    ) -> dict[str, Any]:
        try:
            return cms_service.list_page_revisions(page_id=page_id, offset=offset, limit=limit)
        except CmsError as exc:
            raise _handle_cms_error(exc) from exc

    @router.get("/api/v1/admin/cms/pages/{page_id}/revisions/{revision_id}")
    def admin_get_page_revision(
        page_id: str,
        revision_id: str,
        _session: SessionRecord = Depends(require_platform_access(PlatformPermission.CMS_PAGE_READ)),
    ) -> dict[str, Any]:
        try:
            return cms_service.get_page_revision(page_id=page_id, revision_id=revision_id)
        except CmsError as exc:
            raise _handle_cms_error(exc) from exc

    @router.get("/api/v1/admin/cms/redirects")
    def admin_list_redirects(
        offset: int = Query(default=0, ge=0),
        limit: int = Query(default=25, ge=1, le=100),
        _session: SessionRecord = Depends(require_platform_access(PlatformPermission.CMS_PAGE_READ)),
    ) -> dict[str, Any]:
        return cms_service.list_slug_redirects(offset=offset, limit=limit)

    @router.get("/api/v1/admin/cms/audit")
    def admin_cms_audit(
        offset: int = Query(default=0, ge=0),
        limit: int = Query(default=50, ge=1, le=100),
        event_type: str | None = Query(default=None, max_length=80),
        actor: str | None = Query(default=None, max_length=120),
        date: str | None = Query(default=None, max_length=10),
        _session: SessionRecord = Depends(require_platform_access(PlatformPermission.CMS_AUDIT_READ)),
    ) -> dict[str, Any]:
        return cms_service.list_audit_events(
            offset=offset, limit=limit, event_type=event_type, actor=actor, date=date
        )

    return router
