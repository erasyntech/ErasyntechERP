"""Erasyntech ERP — FastAPI Backend-for-Frontend (BFF) Application.

Enforces:
1. Server-side session & CSRF validation.
2. Server-side TenantResolver (never trust client-provided tenant/DB/DSN).
3. Fail-closed EntitlementService evaluation.
4. Explicit deny-by-default permission guards on every route (mitigating SEC-GAP-02).
5. Authoritative Tryton 8.0.15 delegation via TrytonAdapter.
"""

from __future__ import annotations

from dataclasses import dataclass
import os
from pathlib import Path
import sys
from typing import Any, Protocol
from uuid import UUID, uuid4

from fastapi import Cookie, Depends, FastAPI, Header, HTTPException, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field


from erasyntech_control.errors import (  # noqa: E402
    TenantAccessDenied,
    TenantNotActive,
    TenantUnavailable,
)
from erasyntech_control.resolution import AuthenticatedPrincipal  # noqa: E402

from .mfa import (  # noqa: E402
    MfaEnrollmentError,
    MfaService,
    MfaVerificationError,
)
from .security import (  # noqa: E402
    ROLE_PERMISSIONS,
    Permission,
    RateLimiterProtocol,
    ServerSessionStore,
    SessionRecord,
    SessionStoreProtocol,
    SlidingWindowRateLimiter,
    emit_audit_event,
)
from .tryton_adapter import (  # noqa: E402
    BffError,
    TrytonAdapter,
)

SESSION_COOKIE_NAME = "erasyntech_session"
CSRF_COOKIE_NAME = "erasyntech_csrf"


class ControlPlaneBackend(Protocol):
    """Abstracts TenantResolver + EntitlementService + user identity lookup."""

    def authenticate_account(
        self, email: str, password: str
    ) -> tuple[str, str, str, frozenset[UUID], UUID, int, frozenset[int]]:
        """Return (subject, display_name, role_name, tenant_ids, default_tenant_id, tryton_user_id, allowed_company_ids)."""
        ...

    def resolve_tenant_db(
        self, principal: AuthenticatedPrincipal, tenant_id: UUID
    ) -> str:
        """Resolve verified active tenant database name via TenantResolver."""
        ...

    def check_entitlement(self, tenant_id: UUID, module_code: str) -> bool:
        """Evaluate fail-closed entitlement via EntitlementService."""
        ...

    def is_healthy(self) -> bool:
        ...


@dataclass
class ResolvedRequestContext:
    session: SessionRecord
    db_name: str
    correlation_id: str


class LoginRequest(BaseModel):
    email: str = Field(min_length=3, max_length=254)
    password: str = Field(min_length=1, max_length=256)


class CompanySwitchRequest(BaseModel):
    company_id: int = Field(gt=0)


class TenantSwitchRequest(BaseModel):
    tenant_id: UUID


class MfaCodeRequest(BaseModel):
    code: str = Field(min_length=6, max_length=16)


class MfaRecoveryRequest(BaseModel):
    recovery_code: str = Field(min_length=6, max_length=32)


class MfaResetRequest(BaseModel):
    target_subject: str = Field(min_length=3, max_length=254)


class PartyCreateRequest(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    city: str | None = Field(default=None, max_length=120)


class SaleCreateRequest(BaseModel):
    party_id: int = Field(gt=0)
    currency_id: int = Field(gt=0)
    warehouse_id: int | None = Field(default=None, gt=0)


def create_bff_app(
    *,
    control_plane: ControlPlaneBackend,
    tryton: TrytonAdapter,
    mfa_service: MfaService | None = None,
    session_store: SessionStoreProtocol | None = None,
    rate_limiter: RateLimiterProtocol | None = None,
    mfa_rate_limiter: RateLimiterProtocol | None = None,
    environment: str | None = None,
    cookie_secure: bool = False,
    cors_origins: list[str] | None = None,
) -> FastAPI:
    env_name = (
        environment or os.environ.get("ERASYNTECH_ENV", "development")
    ).strip().lower()
    if env_name in {"production", "prod", "staging"}:
        if session_store is None or rate_limiter is None or mfa_rate_limiter is None:
            raise RuntimeError(
                "In-memory ServerSessionStore/SlidingWindowRateLimiter is prohibited in production/staging (TB-06)"
            )

    app = FastAPI(
        title="Erasyntech ERP BFF",
        version="0.1.0",
        docs_url="/api/v1/docs",
        openapi_url="/api/v1/openapi.json",
    )

    sessions: SessionStoreProtocol = session_store or ServerSessionStore(ttl_seconds=3600)
    login_rate_limiter: RateLimiterProtocol = rate_limiter or SlidingWindowRateLimiter(
        max_requests=10, window_seconds=60
    )
    mfa_limiter: RateLimiterProtocol = mfa_rate_limiter or SlidingWindowRateLimiter(
        max_requests=8, window_seconds=60
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=cors_origins or ["http://localhost:3000"],
        allow_credentials=True,
        allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Content-Type", "X-CSRF-Token", "X-Request-Id"],
    )

    @app.middleware("http")
    async def correlation_and_error_middleware(request: Request, call_next):
        corr_id = request.headers.get("X-Request-Id") or str(uuid4())
        request.state.correlation_id = corr_id
        try:
            response = await call_next(request)
        except BffError as exc:
            response = JSONResponse(
                status_code=exc.status_code,
                content={
                    "error": exc.code,
                    "message": str(exc),
                    "correlation_id": corr_id,
                },
            )
        except Exception:
            emit_audit_event(
                event_type="unhandled_exception",
                outcome="error",
                correlation_id=corr_id,
                detail={"path": request.url.path},
            )
            response = JSONResponse(
                status_code=500,
                content={
                    "error": "internal_error",
                    "message": "An unexpected internal error occurred.",
                    "correlation_id": corr_id,
                },
            )
        response.headers["X-Request-Id"] = corr_id
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        if request.url.path.startswith(
            ("/api/v1/admin/", "/api/v1/auth/", "/api/v1/context/")
        ):
            response.headers["Cache-Control"] = "no-store, private"
            response.headers["Pragma"] = "no-cache"
            response.headers["Vary"] = "Cookie"
        elif request.url.path.startswith("/api/"):
            response.headers["Cache-Control"] = "no-store"
        return response

    def _get_corr_id(request: Request) -> str:
        return getattr(request.state, "correlation_id", str(uuid4()))

    def require_access(
        permission: Permission | None,
        *,
        mod_id: str | None = None,
        allow_unverified_mfa: bool = False,
    ):
        """Explicit deny-by-default dependency. Missing permission denies access."""

        def _dependency(
            request: Request,
            session_id: str | None = Cookie(default=None, alias=SESSION_COOKIE_NAME),
            x_csrf_token: str | None = Header(default=None, alias="X-CSRF-Token"),
        ) -> ResolvedRequestContext:
            corr_id = _get_corr_id(request)

            if permission is None:
                emit_audit_event(
                    event_type="authorization_denied",
                    outcome="deny",
                    correlation_id=corr_id,
                    detail={"path": request.url.path, "reason": "undeclared_permission"},
                )
                raise HTTPException(status_code=403, detail="Access denied")

            session = sessions.get(session_id)
            if session is None:
                raise HTTPException(status_code=401, detail="Authentication required")

            if request.method in {"POST", "PUT", "PATCH", "DELETE"}:
                if not x_csrf_token or x_csrf_token != session.csrf_token:
                    emit_audit_event(
                        event_type="csrf_denied",
                        outcome="deny",
                        correlation_id=corr_id,
                        subject=session.subject,
                        tenant_id=str(session.tenant_id),
                    )
                    raise HTTPException(status_code=403, detail="Invalid CSRF token")

            if permission not in session.permissions:
                emit_audit_event(
                    event_type="authorization_denied",
                    outcome="deny",
                    correlation_id=corr_id,
                    subject=session.subject,
                    tenant_id=str(session.tenant_id),
                    permission=permission.value,
                    detail={"path": request.url.path, "reason": "missing_permission"},
                )
                raise HTTPException(status_code=403, detail="Insufficient permissions")

            if (
                session.mfa_required
                and not session.mfa_verified
                and not allow_unverified_mfa
            ):
                emit_audit_event(
                    event_type="mfa_required_denied",
                    outcome="deny",
                    correlation_id=corr_id,
                    subject=session.subject,
                    tenant_id=str(session.tenant_id),
                    detail={"path": request.url.path},
                )
                raise HTTPException(status_code=403, detail="MFA verification required")

            principal = AuthenticatedPrincipal(
                subject=session.subject, tenant_ids=session.tenant_ids
            )
            try:
                db_name = control_plane.resolve_tenant_db(principal, session.tenant_id)
            except (TenantAccessDenied, TenantNotActive, TenantUnavailable) as exc:
                emit_audit_event(
                    event_type="tenant_resolution_denied",
                    outcome="deny",
                    correlation_id=corr_id,
                    subject=session.subject,
                    tenant_id=str(session.tenant_id),
                    detail={"reason": type(exc).__name__},
                )
                raise HTTPException(status_code=403, detail="Tenant access denied")

            if mod_id is not None:
                if not control_plane.check_entitlement(session.tenant_id, mod_id):
                    emit_audit_event(
                        event_type="entitlement_denied",
                        outcome="deny",
                        correlation_id=corr_id,
                        subject=session.subject,
                        tenant_id=str(session.tenant_id),
                        detail={"mod_id": mod_id},
                    )
                    raise HTTPException(
                        status_code=403, detail=f"Module {mod_id} is not entitled"
                    )

            return ResolvedRequestContext(
                session=session, db_name=db_name, correlation_id=corr_id
            )

        return _dependency

    # ------------------------------------------------------------------
    # Health & Readiness
    # ------------------------------------------------------------------
    @app.get("/api/v1/health")
    def health() -> dict[str, str]:
        return {"status": "ok", "service": "erasyntech-bff"}

    @app.get("/api/v1/ready")
    def ready() -> dict[str, Any]:
        cp_ok = control_plane.is_healthy()
        tryton.ensure_started()
        if not cp_ok:
            raise HTTPException(status_code=503, detail="Control plane unavailable")
        return {"status": "ready", "control_plane": "ok", "tryton": "ok"}

    def _compute_entitled_modules(sess: SessionRecord) -> list[str]:
        module_map = (
            ("accounting", "MOD-01"),
            ("sales", "MOD-02"),
            ("purchase", "MOD-03"),
            ("inventory", "MOD-04"),
            ("shipment", "MOD-04"),
            ("products", "MOD-05"),
            ("attendance", "MOD-08"),
            ("projects", "MOD-11"),
            ("timesheets", "MOD-12"),
            ("manufacturing", "MOD-13"),
        )
        entitled: list[str] = []
        for slug, mod_id in module_map:
            try:
                if control_plane.check_entitlement(sess.tenant_id, mod_id) is True:
                    entitled.append(slug)
            except Exception:
                continue
        if (
            Permission.COMPANY_READ in sess.permissions
            or Permission.PARTY_READ in sess.permissions
        ):
            entitled.append("organization")
        if Permission.DASHBOARD_READ in sess.permissions:
            entitled.append("reports")
        if Permission.ADMIN_USERS_READ in sess.permissions:
            entitled.append("administration")
        return sorted(set(entitled))

    # ------------------------------------------------------------------
    # Authentication & Session
    # ------------------------------------------------------------------
    @app.post("/api/v1/auth/login")
    def login(body: LoginRequest, request: Request, response: Response) -> dict[str, Any]:
        corr_id = _get_corr_id(request)
        client_ip = request.client.host if request.client else "unknown"
        if not login_rate_limiter.allow(f"login:{client_ip}:{body.email.lower()}"):
            emit_audit_event(
                event_type="auth_rate_limited",
                outcome="deny",
                correlation_id=corr_id,
                subject=body.email.lower(),
            )
            raise HTTPException(status_code=429, detail="Too many login attempts")

        try:
            (
                subject,
                display_name,
                role_name,
                tenant_ids,
                default_tenant_id,
                tryton_user_id,
                allowed_company_ids,
            ) = control_plane.authenticate_account(body.email, body.password)
        except (TenantAccessDenied, TenantNotActive, TenantUnavailable) as exc:
            emit_audit_event(
                event_type="auth_login_denied",
                outcome="deny",
                correlation_id=corr_id,
                subject=body.email.lower(),
                detail={"reason": str(exc)},
            )
            raise HTTPException(status_code=403, detail=str(exc)) from exc
        except BffError:
            emit_audit_event(
                event_type="auth_login_failed",
                outcome="deny",
                correlation_id=corr_id,
                subject=body.email.lower(),
            )
            raise

        permissions = ROLE_PERMISSIONS.get(role_name, frozenset())
        default_company_id = min(allowed_company_ids)
        mfa_required = bool(mfa_service is not None and mfa_service.requires_mfa(role_name))
        session = sessions.create(
            subject=subject,
            display_name=display_name,
            role_name=role_name,
            permissions=permissions,
            tenant_id=default_tenant_id,
            tenant_ids=tenant_ids,
            company_id=default_company_id,
            allowed_company_ids=allowed_company_ids,
            tryton_user_id=tryton_user_id,
            mfa_required=mfa_required,
            mfa_verified=not mfa_required,
        )

        response.set_cookie(
            key=SESSION_COOKIE_NAME,
            value=session.session_id,
            httponly=True,
            secure=cookie_secure,
            samesite="lax",
            path="/",
            max_age=3600,
        )
        response.set_cookie(
            key=CSRF_COOKIE_NAME,
            value=session.csrf_token,
            httponly=False,
            secure=cookie_secure,
            samesite="lax",
            path="/",
            max_age=3600,
        )
        emit_audit_event(
            event_type="auth_login_success",
            outcome="allow",
            correlation_id=corr_id,
            subject=subject,
            tenant_id=str(default_tenant_id),
        )
        entitled_modules = _compute_entitled_modules(session)
        return {
            "authenticated": True,
            "user": {
                "subject": session.subject,
                "display_name": session.display_name,
                "role": session.role_name,
                "permissions": sorted(p.value for p in session.permissions),
            },
            "context": {
                "tenant_id": str(session.tenant_id),
                "allowed_tenant_ids": sorted(str(t) for t in session.tenant_ids),
                "company_id": session.company_id,
                "allowed_company_ids": sorted(session.allowed_company_ids),
            },
            "entitled_modules": sorted(set(entitled_modules)),
            "csrf_token": session.csrf_token,
            "mfa": {
                "required": session.mfa_required,
                "verified": session.mfa_verified,
                "enrolled": bool(
                    mfa_service is not None and mfa_service.is_enrolled(session.subject)
                ),
            },
        }

    @app.post("/api/v1/auth/logout")
    def logout(
        request: Request,
        response: Response,
        session_id: str | None = Cookie(default=None, alias=SESSION_COOKIE_NAME),
    ) -> dict[str, bool]:
        sessions.revoke(session_id)
        response.delete_cookie(SESSION_COOKIE_NAME, path="/")
        response.delete_cookie(CSRF_COOKIE_NAME, path="/")
        emit_audit_event(
            event_type="auth_logout",
            outcome="allow",
            correlation_id=_get_corr_id(request),
        )
        return {"logged_out": True}

    @app.get("/api/v1/auth/me")
    def me(
        ctx: ResolvedRequestContext = Depends(require_access(Permission.DASHBOARD_READ)),
    ) -> dict[str, Any]:
        s = ctx.session
        entitled_modules = _compute_entitled_modules(s)
        return {
            "authenticated": True,
            "user": {
                "subject": s.subject,
                "display_name": s.display_name,
                "role": s.role_name,
                "permissions": sorted(p.value for p in s.permissions),
            },
            "context": {
                "tenant_id": str(s.tenant_id),
                "allowed_tenant_ids": sorted(str(t) for t in s.tenant_ids),
                "company_id": s.company_id,
                "allowed_company_ids": sorted(s.allowed_company_ids),
            },
            "entitled_modules": sorted(set(entitled_modules)),
            "csrf_token": s.csrf_token,
            "mfa": {
                "required": s.mfa_required,
                "verified": s.mfa_verified,
            },
        }

    def _require_mfa_service() -> MfaService:
        if mfa_service is None:
            raise HTTPException(status_code=503, detail="MFA service unavailable")
        return mfa_service

    def _enforce_mfa_rate_limit(subject: str, corr_id: str, action: str) -> None:
        if not mfa_limiter.allow(f"mfa:{action}:{subject.lower()}"):
            emit_audit_event(
                event_type=f"mfa_{action}_rate_limited",
                outcome="deny",
                correlation_id=corr_id,
                subject=subject,
            )
            raise HTTPException(status_code=429, detail="Too many MFA attempts")

    @app.post("/api/v1/auth/mfa/enroll")
    def mfa_enroll(
        request: Request,
        ctx: ResolvedRequestContext = Depends(
            require_access(Permission.DASHBOARD_READ, allow_unverified_mfa=True)
        ),
    ) -> dict[str, Any]:
        svc = _require_mfa_service()
        corr_id = _get_corr_id(request)
        _enforce_mfa_rate_limit(ctx.session.subject, corr_id, "enroll")
        try:
            challenge = svc.start_enrollment(ctx.session.subject)
        except MfaEnrollmentError as exc:
            emit_audit_event(
                event_type="mfa_enroll_denied",
                outcome="deny",
                correlation_id=corr_id,
                subject=ctx.session.subject,
                tenant_id=str(ctx.session.tenant_id),
            )
            raise HTTPException(status_code=409, detail=str(exc)) from exc
        emit_audit_event(
            event_type="mfa_enroll_started",
            outcome="allow",
            correlation_id=corr_id,
            subject=ctx.session.subject,
            tenant_id=str(ctx.session.tenant_id),
        )
        return {
            "otpauth_uri": challenge.otpauth_uri,
            "secret": challenge.secret,
            "issuer": challenge.issuer,
        }

    @app.post("/api/v1/auth/mfa/enroll/confirm")
    def mfa_enroll_confirm(
        body: MfaCodeRequest,
        request: Request,
        ctx: ResolvedRequestContext = Depends(
            require_access(Permission.DASHBOARD_READ, allow_unverified_mfa=True)
        ),
    ) -> dict[str, Any]:
        svc = _require_mfa_service()
        corr_id = _get_corr_id(request)
        _enforce_mfa_rate_limit(ctx.session.subject, corr_id, "enroll_confirm")
        try:
            recovery_codes = svc.confirm_enrollment(ctx.session.subject, body.code)
        except (MfaEnrollmentError, MfaVerificationError) as exc:
            emit_audit_event(
                event_type="mfa_enroll_confirm_failed",
                outcome="deny",
                correlation_id=corr_id,
                subject=ctx.session.subject,
                tenant_id=str(ctx.session.tenant_id),
            )
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        ctx.session.mfa_verified = True
        sessions.save(ctx.session)
        emit_audit_event(
            event_type="mfa_enroll_confirmed",
            outcome="allow",
            correlation_id=corr_id,
            subject=ctx.session.subject,
            tenant_id=str(ctx.session.tenant_id),
        )
        return {
            "mfa_verified": True,
            "recovery_codes": recovery_codes,
        }

    @app.post("/api/v1/auth/mfa/verify")
    def mfa_verify(
        body: MfaCodeRequest,
        request: Request,
        ctx: ResolvedRequestContext = Depends(
            require_access(Permission.DASHBOARD_READ, allow_unverified_mfa=True)
        ),
    ) -> dict[str, Any]:
        svc = _require_mfa_service()
        corr_id = _get_corr_id(request)
        _enforce_mfa_rate_limit(ctx.session.subject, corr_id, "verify")
        try:
            svc.verify_totp(ctx.session.subject, body.code)
        except MfaVerificationError as exc:
            emit_audit_event(
                event_type="mfa_verify_failed",
                outcome="deny",
                correlation_id=corr_id,
                subject=ctx.session.subject,
                tenant_id=str(ctx.session.tenant_id),
            )
            raise HTTPException(status_code=401, detail=str(exc)) from exc
        ctx.session.mfa_verified = True
        sessions.save(ctx.session)
        emit_audit_event(
            event_type="mfa_verify_success",
            outcome="allow",
            correlation_id=corr_id,
            subject=ctx.session.subject,
            tenant_id=str(ctx.session.tenant_id),
        )
        return {"mfa_verified": True}

    @app.post("/api/v1/auth/mfa/recover")
    def mfa_recover(
        body: MfaRecoveryRequest,
        request: Request,
        ctx: ResolvedRequestContext = Depends(
            require_access(Permission.DASHBOARD_READ, allow_unverified_mfa=True)
        ),
    ) -> dict[str, Any]:
        svc = _require_mfa_service()
        corr_id = _get_corr_id(request)
        _enforce_mfa_rate_limit(ctx.session.subject, corr_id, "recover")
        try:
            remaining = svc.verify_recovery_code(ctx.session.subject, body.recovery_code)
        except MfaVerificationError as exc:
            emit_audit_event(
                event_type="mfa_recovery_failed",
                outcome="deny",
                correlation_id=corr_id,
                subject=ctx.session.subject,
                tenant_id=str(ctx.session.tenant_id),
            )
            raise HTTPException(status_code=401, detail=str(exc)) from exc
        ctx.session.mfa_verified = True
        sessions.save(ctx.session)
        emit_audit_event(
            event_type="mfa_recovery_used",
            outcome="allow",
            correlation_id=corr_id,
            subject=ctx.session.subject,
            tenant_id=str(ctx.session.tenant_id),
            detail={"remaining_recovery_codes": remaining},
        )
        return {"mfa_verified": True, "remaining_recovery_codes": remaining}

    @app.post("/api/v1/auth/mfa/reset")
    def mfa_reset(
        body: MfaResetRequest,
        request: Request,
        ctx: ResolvedRequestContext = Depends(require_access(Permission.ADMIN_USERS_READ)),
    ) -> dict[str, Any]:
        svc = _require_mfa_service()
        corr_id = _get_corr_id(request)
        _enforce_mfa_rate_limit(ctx.session.subject, corr_id, "reset")
        svc.reset_mfa(body.target_subject)
        revoked_count = sessions.revoke_subject(body.target_subject)
        emit_audit_event(
            event_type="mfa_reset",
            outcome="allow",
            correlation_id=corr_id,
            subject=ctx.session.subject,
            tenant_id=str(ctx.session.tenant_id),
            detail={"target_subject": body.target_subject.lower(), "revoked_sessions": revoked_count},
        )
        return {"reset": True, "target_subject": body.target_subject.lower()}

    @app.post("/api/v1/context/company")
    def switch_company(
        body: CompanySwitchRequest,
        ctx: ResolvedRequestContext = Depends(require_access(Permission.COMPANY_READ)),
    ) -> dict[str, Any]:
        if body.company_id not in ctx.session.allowed_company_ids:
            raise HTTPException(
                status_code=403, detail="Company not authorized for this user"
            )
        ctx.session.company_id = body.company_id
        sessions.save(ctx.session)
        return {"company_id": ctx.session.company_id}

    @app.post("/api/v1/context/tenant")
    def switch_tenant(
        body: TenantSwitchRequest,
        request: Request,
        ctx: ResolvedRequestContext = Depends(require_access(Permission.DASHBOARD_READ)),
    ) -> dict[str, Any]:
        corr_id = _get_corr_id(request)
        s = ctx.session
        if body.tenant_id not in s.tenant_ids:
            emit_audit_event(
                event_type="tenant_switch_denied",
                outcome="deny",
                correlation_id=corr_id,
                subject=s.subject,
                tenant_id=str(body.tenant_id),
            )
            raise HTTPException(
                status_code=403, detail="Tenant not authorized for this user"
            )
        principal = AuthenticatedPrincipal(
            subject=s.subject,
            tenant_ids=s.tenant_ids,
        )
        try:
            control_plane.resolve_tenant_db(principal, body.tenant_id)
        except (TenantAccessDenied, TenantNotActive, TenantUnavailable) as exc:
            emit_audit_event(
                event_type="tenant_switch_denied",
                outcome="deny",
                correlation_id=corr_id,
                subject=s.subject,
                tenant_id=str(body.tenant_id),
            )
            raise HTTPException(status_code=403, detail=str(exc)) from exc
        s.tenant_id = body.tenant_id
        sessions.save(s)
        emit_audit_event(
            event_type="tenant_switch_success",
            outcome="allow",
            correlation_id=corr_id,
            subject=s.subject,
            tenant_id=str(s.tenant_id),
        )
        return {
            "tenant_id": str(s.tenant_id),
            "company_id": s.company_id,
        }

    # ------------------------------------------------------------------
    # Dashboard (Real Tryton Counts, Permission & Entitlement Filtered)
    # ------------------------------------------------------------------
    @app.get("/api/v1/dashboard/summary")
    def dashboard_summary(
        ctx: ResolvedRequestContext = Depends(require_access(Permission.DASHBOARD_READ)),
    ) -> dict[str, Any]:
        s = ctx.session
        counts: dict[str, int | None] = {}
        checks: list[tuple[str, Permission, str | None, str, list[Any] | None]] = [
            ("parties", Permission.PARTY_READ, None, "party.party", None),
            ("products", Permission.PRODUCT_READ, "MOD-05", "product.product", None),
            ("invoices", Permission.ACCOUNTING_READ, "MOD-01", "account.invoice", [("company", "=", s.company_id)]),
            ("sales", Permission.SALE_READ, "MOD-02", "sale.sale", [("company", "=", s.company_id)]),
            ("purchases", Permission.PURCHASE_READ, "MOD-03", "purchase.purchase", [("company", "=", s.company_id)]),
            ("warehouses", Permission.INVENTORY_READ, "MOD-04", "stock.location", [("type", "=", "warehouse")]),
            ("productions", Permission.PRODUCTION_READ, "MOD-13", "production", [("company", "=", s.company_id)]),
            ("projects", Permission.PROJECT_READ, "MOD-11", "project.work", [("company", "=", s.company_id), ("type", "=", "project")]),
        ]
        for key, perm, mod_id, model_name, dom in checks:
            if perm in s.permissions and (
                mod_id is None or control_plane.check_entitlement(s.tenant_id, mod_id)
            ):
                counts[key] = tryton.count_model(
                    ctx.db_name, s.tryton_user_id, s.company_id, model_name, dom
                )
            else:
                counts[key] = None
        return {
            "tenant_id": str(s.tenant_id),
            "company_id": s.company_id,
            "counts": counts,
        }

    # ------------------------------------------------------------------
    # Organization (Company & Party — SEC-GAP-02 Explicit Guard)
    # ------------------------------------------------------------------
    @app.get("/api/v1/organization/companies")
    def list_companies(
        offset: int = 0,
        limit: int = 50,
        ctx: ResolvedRequestContext = Depends(require_access(Permission.COMPANY_READ)),
    ) -> dict[str, Any]:
        return tryton.list_records(
            ctx.db_name,
            ctx.session.tryton_user_id,
            ctx.session.company_id,
            "company.company",
            ["id", "rec_name", "currency"],
            domain=[("id", "in", list(ctx.session.allowed_company_ids))],
            offset=offset,
            limit=limit,
        )

    @app.get("/api/v1/organization/parties")
    def list_parties(
        offset: int = 0,
        limit: int = 50,
        ctx: ResolvedRequestContext = Depends(require_access(Permission.PARTY_READ)),
    ) -> dict[str, Any]:
        return tryton.list_records(
            ctx.db_name,
            ctx.session.tryton_user_id,
            ctx.session.company_id,
            "party.party",
            ["id", "name", "rec_name"],
            offset=offset,
            limit=limit,
        )

    @app.post("/api/v1/organization/parties", status_code=201)
    def create_party(
        body: PartyCreateRequest,
        ctx: ResolvedRequestContext = Depends(require_access(Permission.PARTY_WRITE)),
    ) -> dict[str, Any]:
        return tryton.create_party(
            ctx.db_name,
            ctx.session.tryton_user_id,
            ctx.session.company_id,
            name=body.name,
            city=body.city,
        )

    # ------------------------------------------------------------------
    # Product & UOM (MOD-05)
    # ------------------------------------------------------------------
    @app.get("/api/v1/products")
    def list_products(
        offset: int = 0,
        limit: int = 50,
        ctx: ResolvedRequestContext = Depends(
            require_access(Permission.PRODUCT_READ, mod_id="MOD-05")
        ),
    ) -> dict[str, Any]:
        return tryton.list_records(
            ctx.db_name,
            ctx.session.tryton_user_id,
            ctx.session.company_id,
            "product.product",
            ["id", "code", "rec_name", "type"],
            offset=offset,
            limit=limit,
        )

    @app.get("/api/v1/uoms")
    def list_uoms(
        offset: int = 0,
        limit: int = 50,
        ctx: ResolvedRequestContext = Depends(
            require_access(Permission.PRODUCT_READ, mod_id="MOD-05")
        ),
    ) -> dict[str, Any]:
        return tryton.list_records(
            ctx.db_name,
            ctx.session.tryton_user_id,
            ctx.session.company_id,
            "product.uom",
            ["id", "name", "symbol", "factor"],
            offset=offset,
            limit=limit,
        )

    # ------------------------------------------------------------------
    # Accounting & Finance (MOD-01)
    # ------------------------------------------------------------------
    @app.get("/api/v1/accounting/accounts")
    def list_accounts(
        offset: int = 0,
        limit: int = 50,
        ctx: ResolvedRequestContext = Depends(
            require_access(Permission.ACCOUNTING_READ, mod_id="MOD-01")
        ),
    ) -> dict[str, Any]:
        return tryton.list_records(
            ctx.db_name,
            ctx.session.tryton_user_id,
            ctx.session.company_id,
            "account.account",
            ["id", "code", "name"],
            domain=[("company", "=", ctx.session.company_id)],
            offset=offset,
            limit=limit,
        )

    @app.get("/api/v1/accounting/invoices")
    def list_invoices(
        offset: int = 0,
        limit: int = 50,
        ctx: ResolvedRequestContext = Depends(
            require_access(Permission.ACCOUNTING_READ, mod_id="MOD-01")
        ),
    ) -> dict[str, Any]:
        return tryton.list_records(
            ctx.db_name,
            ctx.session.tryton_user_id,
            ctx.session.company_id,
            "account.invoice",
            ["id", "number", "type", "state", "total_amount", "party"],
            domain=[("company", "=", ctx.session.company_id)],
            offset=offset,
            limit=limit,
        )

    # ------------------------------------------------------------------
    # Inventory & Warehouse (MOD-04)
    # ------------------------------------------------------------------
    @app.get("/api/v1/inventory/locations")
    def list_locations(
        offset: int = 0,
        limit: int = 50,
        ctx: ResolvedRequestContext = Depends(
            require_access(Permission.INVENTORY_READ, mod_id="MOD-04")
        ),
    ) -> dict[str, Any]:
        return tryton.list_records(
            ctx.db_name,
            ctx.session.tryton_user_id,
            ctx.session.company_id,
            "stock.location",
            ["id", "name", "type"],
            offset=offset,
            limit=limit,
        )

    @app.get("/api/v1/inventory/moves")
    def list_stock_moves(
        offset: int = 0,
        limit: int = 50,
        ctx: ResolvedRequestContext = Depends(
            require_access(Permission.INVENTORY_READ, mod_id="MOD-04")
        ),
    ) -> dict[str, Any]:
        return tryton.list_records(
            ctx.db_name,
            ctx.session.tryton_user_id,
            ctx.session.company_id,
            "stock.move",
            ["id", "product", "quantity", "state", "effective_date"],
            domain=[("company", "=", ctx.session.company_id)],
            offset=offset,
            limit=limit,
        )

    # ------------------------------------------------------------------
    # Sales (MOD-02)
    # ------------------------------------------------------------------
    @app.get("/api/v1/sales/orders")
    def list_sales(
        offset: int = 0,
        limit: int = 50,
        ctx: ResolvedRequestContext = Depends(
            require_access(Permission.SALE_READ, mod_id="MOD-02")
        ),
    ) -> dict[str, Any]:
        return tryton.list_records(
            ctx.db_name,
            ctx.session.tryton_user_id,
            ctx.session.company_id,
            "sale.sale",
            ["id", "number", "state", "sale_date", "party", "total_amount"],
            domain=[("company", "=", ctx.session.company_id)],
            offset=offset,
            limit=limit,
        )

    @app.post("/api/v1/sales/orders", status_code=201)
    def create_sale(
        body: SaleCreateRequest,
        ctx: ResolvedRequestContext = Depends(
            require_access(Permission.SALE_WRITE, mod_id="MOD-02")
        ),
    ) -> dict[str, Any]:
        return tryton.create_sale_draft(
            ctx.db_name,
            ctx.session.tryton_user_id,
            ctx.session.company_id,
            party_id=body.party_id,
            currency_id=body.currency_id,
            warehouse_id=body.warehouse_id,
        )

    @app.post("/api/v1/sales/orders/{sale_id}/{action}")
    def transition_sale(
        sale_id: int,
        action: str,
        ctx: ResolvedRequestContext = Depends(
            require_access(Permission.SALE_WRITE, mod_id="MOD-02")
        ),
    ) -> dict[str, Any]:
        return tryton.transition_sale(
            ctx.db_name,
            ctx.session.tryton_user_id,
            ctx.session.company_id,
            sale_id,
            action,
        )

    # ------------------------------------------------------------------
    # Purchase (MOD-03), Manufacturing (MOD-13), Projects (MOD-11),
    # Timesheets (MOD-12), Attendance (MOD-08), Admin (MOD-18)
    # ------------------------------------------------------------------
    @app.get("/api/v1/purchases/orders")
    def list_purchases(
        offset: int = 0,
        limit: int = 50,
        ctx: ResolvedRequestContext = Depends(
            require_access(Permission.PURCHASE_READ, mod_id="MOD-03")
        ),
    ) -> dict[str, Any]:
        return tryton.list_records(
            ctx.db_name,
            ctx.session.tryton_user_id,
            ctx.session.company_id,
            "purchase.purchase",
            ["id", "number", "state", "purchase_date", "party", "total_amount"],
            domain=[("company", "=", ctx.session.company_id)],
            offset=offset,
            limit=limit,
        )

    @app.get("/api/v1/manufacturing/orders")
    def list_productions(
        offset: int = 0,
        limit: int = 50,
        ctx: ResolvedRequestContext = Depends(
            require_access(Permission.PRODUCTION_READ, mod_id="MOD-13")
        ),
    ) -> dict[str, Any]:
        return tryton.list_records(
            ctx.db_name,
            ctx.session.tryton_user_id,
            ctx.session.company_id,
            "production",
            ["id", "number", "state", "product", "quantity", "planned_date"],
            domain=[("company", "=", ctx.session.company_id)],
            offset=offset,
            limit=limit,
        )

    @app.get("/api/v1/projects")
    def list_projects(
        offset: int = 0,
        limit: int = 50,
        ctx: ResolvedRequestContext = Depends(
            require_access(Permission.PROJECT_READ, mod_id="MOD-11")
        ),
    ) -> dict[str, Any]:
        return tryton.list_records(
            ctx.db_name,
            ctx.session.tryton_user_id,
            ctx.session.company_id,
            "project.work",
            ["id", "name", "type", "state"],
            domain=[("company", "=", ctx.session.company_id)],
            offset=offset,
            limit=limit,
        )

    @app.get("/api/v1/timesheets")
    def list_timesheets(
        offset: int = 0,
        limit: int = 50,
        ctx: ResolvedRequestContext = Depends(
            require_access(Permission.TIMESHEET_READ, mod_id="MOD-12")
        ),
    ) -> dict[str, Any]:
        return tryton.list_records(
            ctx.db_name,
            ctx.session.tryton_user_id,
            ctx.session.company_id,
            "timesheet.line",
            ["id", "date", "employee", "work", "duration"],
            domain=[("company", "=", ctx.session.company_id)],
            offset=offset,
            limit=limit,
        )

    @app.get("/api/v1/attendance")
    def list_attendance(
        offset: int = 0,
        limit: int = 50,
        ctx: ResolvedRequestContext = Depends(
            require_access(Permission.ATTENDANCE_READ, mod_id="MOD-08")
        ),
    ) -> dict[str, Any]:
        return tryton.list_records(
            ctx.db_name,
            ctx.session.tryton_user_id,
            ctx.session.company_id,
            "attendance.line",
            ["id", "date", "employee", "type", "at"],
            domain=[("company", "=", ctx.session.company_id)],
            offset=offset,
            limit=limit,
        )

    @app.get("/api/v1/admin/users")
    def list_admin_users(
        offset: int = 0,
        limit: int = 50,
        ctx: ResolvedRequestContext = Depends(
            require_access(Permission.ADMIN_USERS_READ)
        ),
    ) -> dict[str, Any]:
        return tryton.list_records(
            ctx.db_name,
            ctx.session.tryton_user_id,
            ctx.session.company_id,
            "res.user",
            ["id", "login", "name", "active"],
            offset=offset,
            limit=limit,
        )

    @app.get("/api/v1/admin/overview")
    def admin_overview(
        offset: int = 0,
        limit: int = 50,
        ctx: ResolvedRequestContext = Depends(
            require_access(Permission.ADMIN_USERS_READ)
        ),
    ) -> dict[str, Any]:
        s = ctx.session
        users = tryton.list_records(
            ctx.db_name,
            s.tryton_user_id,
            s.company_id,
            "res.user",
            ["id", "login", "name", "active"],
            offset=offset,
            limit=limit,
        )
        catalogue = [
            {
                "slug": slug,
                "mod_id": mod_id,
                "entitled": control_plane.check_entitlement(s.tenant_id, mod_id),
            }
            for slug, mod_id in (
                ("accounting", "MOD-01"),
                ("sales", "MOD-02"),
                ("purchase", "MOD-03"),
                ("inventory", "MOD-04"),
                ("products", "MOD-05"),
                ("attendance", "MOD-08"),
                ("projects", "MOD-11"),
                ("timesheets", "MOD-12"),
                ("manufacturing", "MOD-13"),
            )
        ]
        return {
            "authorized": True,
            "operator": {
                "subject": s.subject,
                "display_name": s.display_name,
                "role": s.role_name,
                "tenant_id": str(s.tenant_id),
            },
            "users": users,
            "module_catalogue": catalogue,
        }

    return app
