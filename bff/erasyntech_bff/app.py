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
from datetime import date, datetime
from decimal import Decimal
import hmac
import logging
import os
from pathlib import Path
import sys
from typing import Any, Callable, Protocol
from uuid import UUID, uuid4

from fastapi import Cookie, Depends, FastAPI, File, Form, Header, HTTPException, Query, Request, Response, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field


from erasyntech_control.errors import (  # noqa: E402
    TenantAccessDenied,
    TenantNotActive,
    TenantUnavailable,
)
from erasyntech_control.resolution import AuthenticatedPrincipal  # noqa: E402

from .asset_storage import (  # noqa: E402
    AssetStorageBackend,
    DEFAULT_MAX_UPLOAD_BYTES,
    DEFAULT_SIGNED_URL_TTL_SECONDS,
    build_asset_storage_backend_from_env,
)
from .cms_routes import create_cms_router  # noqa: E402
from .media_scanner import build_clamd_scanner_fn_from_env  # noqa: E402
from .mfa import (  # noqa: E402
    MfaEnrollmentError,
    MfaService,
    MfaVerificationError,
    authorize_mfa_reset,
)
from .platform_permissions import PlatformPermission, resolve_platform_permissions  # noqa: E402
from .security import (  # noqa: E402
    ROLE_PERMISSIONS,
    Permission,
    RateLimiterProtocol,
    ServerSessionStore,
    SessionRecord,
    SessionStoreProtocol,
    SlidingWindowRateLimiter,
    emit_audit_event,
    extract_safe_exception_metadata,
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


class ConsumableProductCreateRequest(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    default_uom_id: int = Field(gt=0)
    code: str | None = Field(default=None, max_length=64)
    product_type: str = Field(default="goods", max_length=32)
    list_price: Decimal = Field(default=Decimal("0"), ge=0)


class StockInventoryLineRequest(BaseModel):
    product_id: int = Field(gt=0)
    quantity: float = Field(ge=0)


class StockInventoryCreateRequest(BaseModel):
    location_id: int = Field(gt=0)
    lines: list[StockInventoryLineRequest] = Field(min_length=1)
    inventory_date: date | None = None


class StockShipmentLineRequest(BaseModel):
    product_id: int = Field(gt=0)
    quantity: float = Field(gt=0)
    unit_price: Decimal = Field(default=Decimal("0"), ge=0)


class StockShipmentCreateRequest(BaseModel):
    kind: str = Field(pattern="^(in|out|internal)$")
    lines: list[StockShipmentLineRequest] = Field(min_length=1)
    supplier_id: int | None = Field(default=None, gt=0)
    customer_id: int | None = Field(default=None, gt=0)
    warehouse_id: int | None = Field(default=None, gt=0)
    from_location_id: int | None = Field(default=None, gt=0)
    to_location_id: int | None = Field(default=None, gt=0)
    planned_date: date | None = None


class StockLocationCreateRequest(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    type: str = Field(default="storage", pattern="^(warehouse|storage|view)$")
    code: str | None = Field(default=None, max_length=64)
    parent_id: int | None = Field(default=None, gt=0)


class StockLocationUpdateRequest(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=200)
    code: str | None = Field(default=None, max_length=64)
    active: bool | None = None


class ReorderRuleCreateRequest(BaseModel):
    product_id: int = Field(gt=0)
    location_id: int = Field(gt=0)
    min_qty: float = Field(ge=0)
    reorder_qty: float = Field(ge=0)
    target_qty: float = Field(ge=0)


class ReorderRuleUpdateRequest(BaseModel):
    min_qty: float | None = Field(default=None, ge=0)
    reorder_qty: float | None = Field(default=None, ge=0)
    target_qty: float | None = Field(default=None, ge=0)
    active: bool | None = None


class StockAdjustmentCreateRequest(BaseModel):
    location_id: int = Field(gt=0)
    product_id: int = Field(gt=0)
    adjustment_qty: float
    reason_code: str = Field(
        pattern="^(count_variance|damage|loss|expiry|correction|found|other)$"
    )
    notes: str | None = Field(default=None, max_length=2000)


class StockAdjustmentReasonRequest(BaseModel):
    reason: str | None = Field(default=None, max_length=1000)


class SupplierCreateRequest(BaseModel):
    supplier_code: str = Field(min_length=1, max_length=64)
    name: str = Field(min_length=1, max_length=200)
    party_id: int | None = Field(default=None, gt=0)
    contact_person: str | None = Field(default=None, max_length=160)
    phone: str | None = Field(default=None, max_length=64)
    email: str | None = Field(default=None, max_length=200)
    address: str | None = Field(default=None, max_length=1000)
    notes: str | None = Field(default=None, max_length=2000)


class SupplierUpdateRequest(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=200)
    contact_person: str | None = Field(default=None, max_length=160)
    phone: str | None = Field(default=None, max_length=64)
    email: str | None = Field(default=None, max_length=200)
    address: str | None = Field(default=None, max_length=1000)
    notes: str | None = Field(default=None, max_length=2000)
    active: bool | None = None


class ProcurementQtyLine(BaseModel):
    product_id: int = Field(gt=0)
    quantity: float = Field(gt=0)
    notes: str | None = Field(default=None, max_length=500)


class RequisitionCreateRequest(BaseModel):
    req_number: str = Field(min_length=1, max_length=64)
    warehouse_id: int = Field(gt=0)
    lines: list[ProcurementQtyLine] = Field(min_length=1)
    notes: str | None = Field(default=None, max_length=2000)


class PurchaseOrderCreateRequest(BaseModel):
    po_number: str = Field(min_length=1, max_length=64)
    supplier_id: int = Field(gt=0)
    warehouse_id: int = Field(gt=0)
    requisition_id: int | None = Field(default=None, gt=0)
    lines: list[ProcurementQtyLine] = Field(min_length=1)
    notes: str | None = Field(default=None, max_length=2000)


class GrnLineInput(BaseModel):
    po_line_id: int = Field(gt=0)
    received_qty: float = Field(ge=0)
    rejected_qty: float = Field(default=0.0, ge=0)


class GrnCreateRequest(BaseModel):
    grn_number: str = Field(min_length=1, max_length=64)
    purchase_order_id: int = Field(gt=0)
    lines: list[GrnLineInput] = Field(min_length=1)
    notes: str | None = Field(default=None, max_length=2000)


class PurchaseReturnLineInput(BaseModel):
    grn_line_id: int = Field(gt=0)
    return_qty: float = Field(gt=0)
    reason: str = Field(min_length=1, max_length=500)


class PurchaseReturnCreateRequest(BaseModel):
    return_number: str = Field(min_length=1, max_length=64)
    grn_id: int = Field(gt=0)
    lines: list[PurchaseReturnLineInput] = Field(min_length=1)
    notes: str | None = Field(default=None, max_length=2000)


class ProcurementReasonRequest(BaseModel):
    reason: str | None = Field(default=None, max_length=1000)


class StockBatchCreateRequest(BaseModel):
    product_id: int = Field(gt=0)
    lot_number: str = Field(min_length=1, max_length=64)
    barcode: str | None = Field(default=None, max_length=64)
    manufacture_date: date | None = None
    expiry_date: date | None = None
    notes: str | None = Field(default=None, max_length=1000)


class StockTransferLineInput(BaseModel):
    product_id: int = Field(gt=0)
    quantity: float = Field(gt=0)
    batch_id: int | None = Field(default=None, gt=0)


class StockTransferCreateRequest(BaseModel):
    transfer_number: str = Field(min_length=1, max_length=64)
    from_warehouse_id: int = Field(gt=0)
    to_warehouse_id: int = Field(gt=0)
    lines: list[StockTransferLineInput] = Field(min_length=1)
    notes: str | None = Field(default=None, max_length=1000)


class ReportScheduleCreateRequest(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    report_key: str = Field(min_length=1, max_length=64)
    export_format: str = Field(default="csv", pattern="^(csv|xlsx|pdf)$")
    frequency: str = Field(pattern="^(daily|weekly|monthly)$")
    timezone: str = Field(default="UTC", min_length=1, max_length=64)
    filters_json: str | None = Field(default=None, max_length=2000)


class ReportScheduleUpdateRequest(BaseModel):
    enabled: bool | None = None
    frequency: str | None = Field(default=None, pattern="^(daily|weekly|monthly)$")
    export_format: str | None = Field(default=None, pattern="^(csv|xlsx|pdf)$")


class AssetCategoryCreateRequest(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    code: str = Field(min_length=1, max_length=64)
    description: str | None = Field(default=None, max_length=1000)


class PhysicalAssetCreateRequest(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    category_id: int = Field(gt=0)
    location_id: int = Field(gt=0)
    product_id: int | None = Field(default=None, gt=0)
    serial_number: str | None = Field(default=None, max_length=128)
    brand: str | None = Field(default=None, max_length=120)
    model_name: str | None = Field(default=None, max_length=120)
    description: str | None = Field(default=None, max_length=2000)
    purchase_reference: str | None = Field(default=None, max_length=128)
    purchase_date: date | None = None


class AssetWarrantyUpdateRequest(BaseModel):
    warranty_start_date: date | None = None
    warranty_end_date: date | None = None
    warranty_provider: str | None = Field(default=None, max_length=200)
    warranty_reference: str | None = Field(default=None, max_length=128)
    warranty_notes: str | None = Field(default=None, max_length=2000)


class AssetDisposeRequest(BaseModel):
    disposal_reason: str = Field(min_length=1, max_length=1000)
    disposal_method: str = Field(
        pattern="^(scrap|donation|sale|lost|write_off|other)$"
    )
    disposal_notes: str | None = Field(default=None, max_length=2000)
    disposal_date: date | None = None


class AssetQrLabelsRequest(BaseModel):
    asset_ids: list[int] = Field(min_length=1, max_length=100)


class AssetAssignmentCreateRequest(BaseModel):
    employee_id: int = Field(gt=0)
    effective_date: date
    location_id: int | None = Field(default=None, gt=0)
    notes: str | None = Field(default=None, max_length=2000)
    auto_approve: bool = False


class AssetAssignmentReturnRequest(BaseModel):
    return_date: date
    location_id: int | None = Field(default=None, gt=0)
    notes: str | None = Field(default=None, max_length=2000)


class AssetTransferCreateRequest(BaseModel):
    to_employee_id: int | None = Field(default=None, gt=0)
    to_location_id: int | None = Field(default=None, gt=0)
    effective_date: date
    reason: str | None = Field(default=None, max_length=2000)
    auto_approve: bool = False


class AssetRejectRequest(BaseModel):
    reason: str | None = Field(default=None, max_length=2000)


class AssetMaintenanceCreateRequest(BaseModel):
    maintenance_type: str = Field(default="corrective", pattern="^(preventive|corrective|inspection|calibration)$")
    title: str = Field(min_length=1, max_length=200)
    start_date: date
    expected_completion_date: date | None = None
    description: str | None = Field(default=None, max_length=2000)
    service_provider_id: int | None = Field(default=None, gt=0)
    technician_employee_id: int | None = Field(default=None, gt=0)
    technician_name: str | None = Field(default=None, max_length=120)
    location_id: int | None = Field(default=None, gt=0)
    operational_cost: Decimal | None = Field(default=None, ge=Decimal("0"))
    notes: str | None = Field(default=None, max_length=2000)


class AssetMaintenanceStartRequest(BaseModel):
    start_date: date | None = None
    service_provider_id: int | None = Field(default=None, gt=0)
    technician_employee_id: int | None = Field(default=None, gt=0)
    technician_name: str | None = Field(default=None, max_length=120)


class AssetMaintenanceCompleteRequest(BaseModel):
    actual_completion_date: date
    operational_cost: Decimal | None = Field(default=None, ge=Decimal("0"))
    notes: str | None = Field(default=None, max_length=2000)


def create_bff_app(
    *,
    control_plane: ControlPlaneBackend,
    tryton: TrytonAdapter,
    mfa_service: MfaService | None = None,
    cms_service: Any | None = None,
    cms_control_dsn: str | None = None,
    media_scanner_fn: Callable[[bytes, str], str] | None = None,
    session_store: SessionStoreProtocol | None = None,
    rate_limiter: RateLimiterProtocol | None = None,
    mfa_rate_limiter: RateLimiterProtocol | None = None,
    environment: str | None = None,
    cookie_secure: bool = False,
    cors_origins: list[str] | None = None,
    asset_storage: AssetStorageBackend | None = None,
    asset_max_upload_bytes: int | None = None,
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
    resolved_asset_storage: AssetStorageBackend = (
        asset_storage if asset_storage is not None else build_asset_storage_backend_from_env()
    )
    resolved_max_upload_bytes = (
        asset_max_upload_bytes
        if asset_max_upload_bytes is not None
        else int(os.environ.get("ASSET_MAX_UPLOAD_BYTES", str(DEFAULT_MAX_UPLOAD_BYTES)))
    )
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
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Content-Type", "X-CSRF-Token", "X-Request-Id", "Idempotency-Key"],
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
        except Exception as exc:
            meta = extract_safe_exception_metadata(exc, max_depth=3)
            emit_audit_event(
                event_type="unhandled_exception",
                outcome="error",
                correlation_id=corr_id,
                detail={
                    "method": request.method,
                    "path": request.url.path,
                    **meta,
                },
                log_level=logging.ERROR,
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

    def require_authenticated_session(
        session_id: str | None = Cookie(default=None, alias=SESSION_COOKIE_NAME),
    ) -> SessionRecord:
        """Authentication-only dependency for identity/session introspection."""
        session = sessions.get(session_id)
        if session is None:
            raise HTTPException(status_code=401, detail="Authentication required")
        return session

    def require_mfa_self_service_session(
        request: Request,
        session_id: str | None = Cookie(default=None, alias=SESSION_COOKIE_NAME),
        x_csrf_token: str | None = Header(default=None, alias="X-CSRF-Token"),
    ) -> SessionRecord:
        """Fail-closed session + CSRF dependency for MFA self-service endpoints.

        Binds every MFA enroll/confirm/verify/recover call strictly to the
        authenticated session's own subject without requiring tenant ERP
        permissions (so CMS-only privileged roles can complete mandatory MFA).
        """
        corr_id = _get_corr_id(request)
        session = sessions.get(session_id)
        if session is None or not session.subject or not session.subject.strip():
            raise HTTPException(status_code=401, detail="Authentication required")
        if not x_csrf_token or not hmac.compare_digest(
            x_csrf_token, session.csrf_token
        ):
            emit_audit_event(
                event_type="csrf_denied",
                outcome="deny",
                correlation_id=corr_id,
                subject=session.subject,
                tenant_id=str(session.tenant_id),
                detail={"path": request.url.path},
            )
            raise HTTPException(status_code=403, detail="Invalid CSRF token")
        return session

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
            ("inqilab_asset", "MOD-21"),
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
        platform_permissions = resolve_platform_permissions(role_name)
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
            platform_permissions=platform_permissions,
        )

        # Cross-site hosted frontends (e.g. Cloudflare Pages -> Render BFF)
        # require SameSite=None with Secure; same-site/local dev keeps Lax.
        _set_session_cookies(response, session)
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
        samesite = "none" if cookie_secure else "lax"
        response.delete_cookie(
            SESSION_COOKIE_NAME,
            path="/",
            httponly=True,
            secure=cookie_secure,
            samesite=samesite,
        )
        response.delete_cookie(
            CSRF_COOKIE_NAME,
            path="/",
            httponly=False,
            secure=cookie_secure,
            samesite=samesite,
        )
        emit_audit_event(
            event_type="auth_logout",
            outcome="allow",
            correlation_id=_get_corr_id(request),
        )
        return {"logged_out": True}

    @app.get("/api/v1/auth/me")
    def me(
        s: SessionRecord = Depends(require_authenticated_session),
    ) -> dict[str, Any]:
        entitled_modules = _compute_entitled_modules(s)
        return {
            "authenticated": True,
            "user": {
                "subject": s.subject,
                "display_name": s.display_name,
                "role": s.role_name,
                "permissions": sorted(p.value for p in s.permissions),
                "platform_permissions": sorted(p.value for p in s.platform_permissions),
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

    def _set_session_cookies(response: Response, session: SessionRecord) -> None:
        samesite = "none" if cookie_secure else "lax"
        response.set_cookie(
            key=SESSION_COOKIE_NAME,
            value=session.session_id,
            httponly=True,
            secure=cookie_secure,
            samesite=samesite,
            path="/",
            max_age=3600,
        )
        response.set_cookie(
            key=CSRF_COOKIE_NAME,
            value=session.csrf_token,
            httponly=False,
            secure=cookie_secure,
            samesite=samesite,
            path="/",
            max_age=3600,
        )

    def _rotate_verified_session(
        old_session: SessionRecord, response: Response
    ) -> SessionRecord:
        """Issue a fresh session ID + CSRF token on MFA step-up and revoke the old session."""
        new_session = sessions.create(
            subject=old_session.subject,
            display_name=old_session.display_name,
            role_name=old_session.role_name,
            permissions=old_session.permissions,
            tenant_id=old_session.tenant_id,
            tenant_ids=old_session.tenant_ids,
            company_id=old_session.company_id,
            allowed_company_ids=old_session.allowed_company_ids,
            tryton_user_id=old_session.tryton_user_id,
            mfa_required=old_session.mfa_required,
            mfa_verified=True,
            platform_permissions=old_session.platform_permissions,
        )
        sessions.revoke(old_session.session_id)
        _set_session_cookies(response, new_session)
        return new_session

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
        session: SessionRecord = Depends(require_mfa_self_service_session),
    ) -> dict[str, Any]:
        svc = _require_mfa_service()
        corr_id = _get_corr_id(request)
        _enforce_mfa_rate_limit(session.subject, corr_id, "enroll")
        try:
            challenge = svc.start_enrollment(session.subject)
        except MfaEnrollmentError as exc:
            emit_audit_event(
                event_type="mfa_enroll_denied",
                outcome="deny",
                correlation_id=corr_id,
                subject=session.subject,
                tenant_id=str(session.tenant_id),
            )
            raise HTTPException(status_code=409, detail=str(exc)) from exc
        emit_audit_event(
            event_type="mfa_enroll_started",
            outcome="allow",
            correlation_id=corr_id,
            subject=session.subject,
            tenant_id=str(session.tenant_id),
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
        response: Response,
        session: SessionRecord = Depends(require_mfa_self_service_session),
    ) -> dict[str, Any]:
        svc = _require_mfa_service()
        corr_id = _get_corr_id(request)
        _enforce_mfa_rate_limit(session.subject, corr_id, "enroll_confirm")
        try:
            recovery_codes = svc.confirm_enrollment(session.subject, body.code)
        except (MfaEnrollmentError, MfaVerificationError) as exc:
            emit_audit_event(
                event_type="mfa_enroll_confirm_failed",
                outcome="deny",
                correlation_id=corr_id,
                subject=session.subject,
                tenant_id=str(session.tenant_id),
            )
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        rotated = _rotate_verified_session(session, response)
        emit_audit_event(
            event_type="mfa_enroll_confirmed",
            outcome="allow",
            correlation_id=corr_id,
            subject=rotated.subject,
            tenant_id=str(rotated.tenant_id),
        )
        return {
            "mfa_verified": True,
            "recovery_codes": recovery_codes,
            "csrf_token": rotated.csrf_token,
        }

    @app.post("/api/v1/auth/mfa/verify")
    def mfa_verify(
        body: MfaCodeRequest,
        request: Request,
        response: Response,
        session: SessionRecord = Depends(require_mfa_self_service_session),
    ) -> dict[str, Any]:
        svc = _require_mfa_service()
        corr_id = _get_corr_id(request)
        _enforce_mfa_rate_limit(session.subject, corr_id, "verify")
        try:
            svc.verify_totp(session.subject, body.code)
        except MfaVerificationError as exc:
            emit_audit_event(
                event_type="mfa_verify_failed",
                outcome="deny",
                correlation_id=corr_id,
                subject=session.subject,
                tenant_id=str(session.tenant_id),
            )
            raise HTTPException(status_code=401, detail=str(exc)) from exc
        rotated = _rotate_verified_session(session, response)
        emit_audit_event(
            event_type="mfa_verify_success",
            outcome="allow",
            correlation_id=corr_id,
            subject=rotated.subject,
            tenant_id=str(rotated.tenant_id),
        )
        return {"mfa_verified": True, "csrf_token": rotated.csrf_token}

    @app.post("/api/v1/auth/mfa/recover")
    def mfa_recover(
        body: MfaRecoveryRequest,
        request: Request,
        response: Response,
        session: SessionRecord = Depends(require_mfa_self_service_session),
    ) -> dict[str, Any]:
        svc = _require_mfa_service()
        corr_id = _get_corr_id(request)
        _enforce_mfa_rate_limit(session.subject, corr_id, "recover")
        try:
            remaining = svc.verify_recovery_code(session.subject, body.recovery_code)
        except MfaVerificationError as exc:
            emit_audit_event(
                event_type="mfa_recovery_failed",
                outcome="deny",
                correlation_id=corr_id,
                subject=session.subject,
                tenant_id=str(session.tenant_id),
            )
            raise HTTPException(status_code=401, detail=str(exc)) from exc
        rotated = _rotate_verified_session(session, response)
        emit_audit_event(
            event_type="mfa_recovery_used",
            outcome="allow",
            correlation_id=corr_id,
            subject=rotated.subject,
            tenant_id=str(rotated.tenant_id),
            detail={"remaining_recovery_codes": remaining},
        )
        return {
            "mfa_verified": True,
            "remaining_recovery_codes": remaining,
            "csrf_token": rotated.csrf_token,
        }

    @app.post("/api/v1/auth/mfa/reset")
    def mfa_reset(
        body: MfaResetRequest,
        request: Request,
        ctx: ResolvedRequestContext = Depends(require_access(Permission.ADMIN_USERS_READ)),
    ) -> dict[str, Any]:
        svc = _require_mfa_service()
        corr_id = _get_corr_id(request)
        _enforce_mfa_rate_limit(ctx.session.subject, corr_id, "reset")
        target_key = body.target_subject.strip().lower()
        lookup = getattr(control_plane, "get_account_metadata", None)
        if lookup is None:
            emit_audit_event(
                event_type="mfa_reset_denied",
                outcome="deny",
                correlation_id=corr_id,
                subject=ctx.session.subject,
                tenant_id=str(ctx.session.tenant_id),
                detail={
                    "target_subject": target_key,
                    "reason": "target_directory_unavailable",
                },
            )
            raise HTTPException(
                status_code=403,
                detail="MFA reset denied: target account cannot be verified",
            )
        target_meta = lookup(target_key)
        if target_meta is None:
            emit_audit_event(
                event_type="mfa_reset_denied",
                outcome="deny",
                correlation_id=corr_id,
                subject=ctx.session.subject,
                tenant_id=str(ctx.session.tenant_id),
                detail={
                    "target_subject": target_key,
                    "reason": "target_not_found",
                },
            )
            raise HTTPException(status_code=404, detail="Target account not found")
        resolved_subject, target_role, target_tenant_ids, _default_tid = target_meta
        allowed, reason = authorize_mfa_reset(
            actor_subject=ctx.session.subject,
            actor_role=ctx.session.role_name,
            actor_tenant_id=ctx.session.tenant_id,
            target_subject=resolved_subject,
            target_role=target_role,
            target_tenant_ids=target_tenant_ids,
        )
        if not allowed:
            emit_audit_event(
                event_type="mfa_reset_denied",
                outcome="deny",
                correlation_id=corr_id,
                subject=ctx.session.subject,
                tenant_id=str(ctx.session.tenant_id),
                detail={
                    "target_subject": resolved_subject,
                    "actor_role": ctx.session.role_name,
                    "target_role": target_role,
                    "reason": reason,
                },
            )
            raise HTTPException(
                status_code=403,
                detail=f"MFA reset denied: {reason}",
            )
        svc.reset_mfa(resolved_subject)
        revoked_count = sessions.revoke_subject(resolved_subject)
        emit_audit_event(
            event_type="mfa_reset",
            outcome="allow",
            correlation_id=corr_id,
            subject=ctx.session.subject,
            tenant_id=str(ctx.session.tenant_id),
            detail={
                "target_subject": resolved_subject,
                "target_role": target_role,
                "reason": reason,
                "revoked_sessions": revoked_count,
            },
        )
        return {"reset": True, "target_subject": resolved_subject}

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

    @app.post("/api/v1/products", status_code=201)
    def create_product(
        body: ConsumableProductCreateRequest,
        ctx: ResolvedRequestContext = Depends(
            require_access(Permission.PRODUCT_CONSUMABLE_CREATE, mod_id="MOD-05")
        ),
    ) -> dict[str, Any]:
        result = tryton.create_consumable_product(
            ctx.db_name,
            ctx.session.tryton_user_id,
            ctx.session.company_id,
            name=body.name,
            default_uom_id=body.default_uom_id,
            code=body.code,
            product_type=body.product_type,
            list_price=body.list_price,
        )
        emit_audit_event(
            event_type="product_create",
            outcome="allow",
            correlation_id=ctx.correlation_id,
            subject=ctx.session.subject,
            tenant_id=str(ctx.session.tenant_id),
            detail={"resource_id": str(result["product_id"])},
        )
        return result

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

    @app.post("/api/v1/inventory/locations", status_code=201)
    def create_location(
        body: StockLocationCreateRequest,
        ctx: ResolvedRequestContext = Depends(
            require_access(Permission.INVENTORY_WAREHOUSE_WRITE, mod_id="MOD-04")
        ),
    ) -> dict[str, Any]:
        result = tryton.create_stock_location(
            ctx.db_name,
            ctx.session.tryton_user_id,
            ctx.session.company_id,
            name=body.name,
            loc_type=body.type,
            code=body.code,
            parent_id=body.parent_id,
        )
        emit_audit_event(
            event_type="inventory_location_create",
            outcome="allow",
            correlation_id=ctx.correlation_id,
            subject=ctx.session.subject,
            tenant_id=str(ctx.session.tenant_id),
            detail={"resource_id": str(result["id"]), "type": result["type"]},
        )
        return result

    @app.patch("/api/v1/inventory/locations/{location_id}")
    def update_location(
        location_id: int,
        body: StockLocationUpdateRequest,
        ctx: ResolvedRequestContext = Depends(
            require_access(Permission.INVENTORY_WAREHOUSE_WRITE, mod_id="MOD-04")
        ),
    ) -> dict[str, Any]:
        result = tryton.update_stock_location(
            ctx.db_name,
            ctx.session.tryton_user_id,
            ctx.session.company_id,
            location_id,
            name=body.name,
            code=body.code,
            active=body.active,
        )
        emit_audit_event(
            event_type="inventory_location_update",
            outcome="allow",
            correlation_id=ctx.correlation_id,
            subject=ctx.session.subject,
            tenant_id=str(ctx.session.tenant_id),
            detail={"resource_id": str(result["id"]), "active": result["active"]},
        )
        return result

    @app.get("/api/v1/inventory/on-hand")
    def get_inventory_on_hand(
        product_id: int | None = None,
        location_id: int | None = None,
        offset: int = 0,
        limit: int = 50,
        ctx: ResolvedRequestContext = Depends(
            require_access(Permission.INVENTORY_READ, mod_id="MOD-04")
        ),
    ) -> dict[str, Any]:
        return tryton.get_inventory_on_hand(
            ctx.db_name,
            ctx.session.tryton_user_id,
            ctx.session.company_id,
            product_id=product_id,
            location_id=location_id,
            offset=offset,
            limit=limit,
        )

    @app.get("/api/v1/inventory/counts")
    def list_inventory_counts(
        state: str | None = None,
        location_id: int | None = None,
        offset: int = 0,
        limit: int = 50,
        ctx: ResolvedRequestContext = Depends(
            require_access(Permission.INVENTORY_READ, mod_id="MOD-04")
        ),
    ) -> dict[str, Any]:
        return tryton.list_stock_inventories(
            ctx.db_name,
            ctx.session.tryton_user_id,
            ctx.session.company_id,
            state=state,
            location_id=location_id,
            offset=offset,
            limit=limit,
        )

    @app.get("/api/v1/inventory/counts/{inventory_id}")
    def get_inventory_count_detail(
        inventory_id: int,
        ctx: ResolvedRequestContext = Depends(
            require_access(Permission.INVENTORY_READ, mod_id="MOD-04")
        ),
    ) -> dict[str, Any]:
        return tryton.get_stock_inventory(
            ctx.db_name,
            ctx.session.tryton_user_id,
            ctx.session.company_id,
            inventory_id,
        )

    @app.get("/api/v1/inventory/shipments")
    def list_inventory_shipments(
        kind: str | None = None,
        state: str | None = None,
        offset: int = 0,
        limit: int = 50,
        ctx: ResolvedRequestContext = Depends(
            require_access(Permission.INVENTORY_READ, mod_id="MOD-04")
        ),
    ) -> dict[str, Any]:
        return tryton.list_stock_shipments(
            ctx.db_name,
            ctx.session.tryton_user_id,
            ctx.session.company_id,
            kind=kind,
            state=state,
            offset=offset,
            limit=limit,
        )

    @app.get("/api/v1/inventory/shipments/{kind}/{shipment_id}")
    def get_inventory_shipment_detail(
        kind: str,
        shipment_id: int,
        ctx: ResolvedRequestContext = Depends(
            require_access(Permission.INVENTORY_READ, mod_id="MOD-04")
        ),
    ) -> dict[str, Any]:
        return tryton.get_stock_shipment(
            ctx.db_name,
            ctx.session.tryton_user_id,
            ctx.session.company_id,
            kind=kind,
            shipment_id=shipment_id,
        )

    @app.get("/api/v1/inventory/reorder-rules")
    def list_reorder_rules(
        active_only: bool = False,
        location_id: int | None = None,
        offset: int = 0,
        limit: int = 50,
        ctx: ResolvedRequestContext = Depends(
            require_access(Permission.INVENTORY_READ, mod_id="MOD-04")
        ),
    ) -> dict[str, Any]:
        return tryton.list_reorder_rules(
            ctx.db_name,
            ctx.session.tryton_user_id,
            ctx.session.company_id,
            active_only=active_only,
            location_id=location_id,
            offset=offset,
            limit=limit,
        )

    @app.post("/api/v1/inventory/reorder-rules", status_code=201)
    def create_reorder_rule(
        body: ReorderRuleCreateRequest,
        ctx: ResolvedRequestContext = Depends(
            require_access(Permission.INVENTORY_WRITE, mod_id="MOD-04")
        ),
    ) -> dict[str, Any]:
        result = tryton.create_reorder_rule(
            ctx.db_name,
            ctx.session.tryton_user_id,
            ctx.session.company_id,
            actor_subject=ctx.session.subject,
            product_id=body.product_id,
            location_id=body.location_id,
            min_qty=body.min_qty,
            reorder_qty=body.reorder_qty,
            target_qty=body.target_qty,
        )
        emit_audit_event(
            event_type="inventory_reorder_rule_create",
            outcome="allow",
            correlation_id=ctx.correlation_id,
            subject=ctx.session.subject,
            tenant_id=str(ctx.session.tenant_id),
            detail={"resource_id": str(result["id"])},
        )
        return result

    @app.patch("/api/v1/inventory/reorder-rules/{rule_id}")
    def update_reorder_rule(
        rule_id: int,
        body: ReorderRuleUpdateRequest,
        ctx: ResolvedRequestContext = Depends(
            require_access(Permission.INVENTORY_WRITE, mod_id="MOD-04")
        ),
    ) -> dict[str, Any]:
        result = tryton.update_reorder_rule(
            ctx.db_name,
            ctx.session.tryton_user_id,
            ctx.session.company_id,
            rule_id,
            actor_subject=ctx.session.subject,
            min_qty=body.min_qty,
            reorder_qty=body.reorder_qty,
            target_qty=body.target_qty,
            active=body.active,
        )
        emit_audit_event(
            event_type="inventory_reorder_rule_update",
            outcome="allow",
            correlation_id=ctx.correlation_id,
            subject=ctx.session.subject,
            tenant_id=str(ctx.session.tenant_id),
            detail={"resource_id": str(result["id"]), "active": result["active"]},
        )
        return result

    @app.get("/api/v1/inventory/alerts/low-stock")
    def get_low_stock_alerts(
        location_id: int | None = None,
        ctx: ResolvedRequestContext = Depends(
            require_access(Permission.INVENTORY_READ, mod_id="MOD-04")
        ),
    ) -> dict[str, Any]:
        return tryton.get_low_stock_alerts(
            ctx.db_name,
            ctx.session.tryton_user_id,
            ctx.session.company_id,
            location_id=location_id,
        )

    @app.get("/api/v1/inventory/adjustments")
    def list_adjustment_requests(
        state: str | None = None,
        offset: int = 0,
        limit: int = 50,
        ctx: ResolvedRequestContext = Depends(
            require_access(Permission.INVENTORY_READ, mod_id="MOD-04")
        ),
    ) -> dict[str, Any]:
        return tryton.list_adjustment_requests(
            ctx.db_name,
            ctx.session.tryton_user_id,
            ctx.session.company_id,
            state=state,
            offset=offset,
            limit=limit,
        )

    @app.post("/api/v1/inventory/adjustments", status_code=201)
    def create_adjustment_request(
        body: StockAdjustmentCreateRequest,
        ctx: ResolvedRequestContext = Depends(
            require_access(Permission.INVENTORY_WRITE, mod_id="MOD-04")
        ),
    ) -> dict[str, Any]:
        result = tryton.create_adjustment_request(
            ctx.db_name,
            ctx.session.tryton_user_id,
            ctx.session.company_id,
            actor_subject=ctx.session.subject,
            location_id=body.location_id,
            product_id=body.product_id,
            adjustment_qty=body.adjustment_qty,
            reason_code=body.reason_code,
            notes=body.notes,
        )
        emit_audit_event(
            event_type="inventory_adjustment_request",
            outcome="allow",
            correlation_id=ctx.correlation_id,
            subject=ctx.session.subject,
            tenant_id=str(ctx.session.tenant_id),
            detail={"resource_id": str(result["id"]), "reason_code": result["reason_code"]},
        )
        return result

    @app.post("/api/v1/inventory/adjustments/{request_id}/approve")
    def approve_adjustment_request(
        request_id: int,
        ctx: ResolvedRequestContext = Depends(
            require_access(Permission.INVENTORY_ADJUST_APPROVE, mod_id="MOD-04")
        ),
    ) -> dict[str, Any]:
        result = tryton.approve_adjustment_request(
            ctx.db_name,
            ctx.session.tryton_user_id,
            ctx.session.company_id,
            request_id,
            actor_subject=ctx.session.subject,
            enforce_maker_checker=True,
        )
        emit_audit_event(
            event_type="inventory_adjustment_approve",
            outcome="allow",
            correlation_id=ctx.correlation_id,
            subject=ctx.session.subject,
            tenant_id=str(ctx.session.tenant_id),
            detail={"resource_id": str(result["id"]), "state": result["state"]},
        )
        return result

    @app.post("/api/v1/inventory/adjustments/{request_id}/reject")
    def reject_adjustment_request(
        request_id: int,
        body: StockAdjustmentReasonRequest | None = None,
        ctx: ResolvedRequestContext = Depends(
            require_access(Permission.INVENTORY_ADJUST_APPROVE, mod_id="MOD-04")
        ),
    ) -> dict[str, Any]:
        result = tryton.reject_adjustment_request(
            ctx.db_name,
            ctx.session.tryton_user_id,
            ctx.session.company_id,
            request_id,
            actor_subject=ctx.session.subject,
            reason=body.reason if body else None,
        )
        emit_audit_event(
            event_type="inventory_adjustment_reject",
            outcome="allow",
            correlation_id=ctx.correlation_id,
            subject=ctx.session.subject,
            tenant_id=str(ctx.session.tenant_id),
            detail={"resource_id": str(result["id"]), "state": result["state"]},
        )
        return result

    @app.post("/api/v1/inventory/adjustments/{request_id}/cancel")
    def cancel_adjustment_request(
        request_id: int,
        body: StockAdjustmentReasonRequest | None = None,
        ctx: ResolvedRequestContext = Depends(
            require_access(Permission.INVENTORY_WRITE, mod_id="MOD-04")
        ),
    ) -> dict[str, Any]:
        result = tryton.cancel_adjustment_request(
            ctx.db_name,
            ctx.session.tryton_user_id,
            ctx.session.company_id,
            request_id,
            actor_subject=ctx.session.subject,
            reason=body.reason if body else None,
        )
        emit_audit_event(
            event_type="inventory_adjustment_cancel",
            outcome="allow",
            correlation_id=ctx.correlation_id,
            subject=ctx.session.subject,
            tenant_id=str(ctx.session.tenant_id),
            detail={"resource_id": str(result["id"]), "state": result["state"]},
        )
        return result

    @app.get("/api/v1/inventory/audit")
    def list_inventory_audit(
        entity_type: str | None = None,
        event_type: str | None = None,
        offset: int = 0,
        limit: int = 50,
        ctx: ResolvedRequestContext = Depends(
            require_access(Permission.INVENTORY_AUDIT_READ, mod_id="MOD-04")
        ),
    ) -> dict[str, Any]:
        return tryton.list_inventory_audit_events(
            ctx.db_name,
            ctx.session.tryton_user_id,
            ctx.session.company_id,
            entity_type=entity_type,
            event_type=event_type,
            offset=offset,
            limit=limit,
        )

    @app.get("/api/v1/inventory/suppliers")
    def list_suppliers(
        search: str | None = None,
        active: bool | None = None,
        offset: int = 0,
        limit: int = 50,
        ctx: ResolvedRequestContext = Depends(
            require_access(Permission.SUPPLIER_READ, mod_id="MOD-04")
        ),
    ) -> dict[str, Any]:
        return tryton.list_suppliers(
            ctx.db_name,
            ctx.session.tryton_user_id,
            ctx.session.company_id,
            search=search,
            active=active,
            offset=offset,
            limit=limit,
        )

    @app.get("/api/v1/inventory/suppliers/{supplier_id}")
    def get_supplier(
        supplier_id: int,
        ctx: ResolvedRequestContext = Depends(
            require_access(Permission.SUPPLIER_READ, mod_id="MOD-04")
        ),
    ) -> dict[str, Any]:
        return tryton.get_supplier(
            ctx.db_name,
            ctx.session.tryton_user_id,
            ctx.session.company_id,
            supplier_id,
        )

    @app.post("/api/v1/inventory/suppliers", status_code=201)
    def create_supplier(
        body: SupplierCreateRequest,
        ctx: ResolvedRequestContext = Depends(
            require_access(Permission.SUPPLIER_WRITE, mod_id="MOD-04")
        ),
    ) -> dict[str, Any]:
        result = tryton.create_supplier(
            ctx.db_name,
            ctx.session.tryton_user_id,
            ctx.session.company_id,
            actor_subject=ctx.session.subject,
            supplier_code=body.supplier_code,
            name=body.name,
            party_id=body.party_id,
            contact_person=body.contact_person,
            phone=body.phone,
            email=body.email,
            address=body.address,
            notes=body.notes,
        )
        emit_audit_event(
            event_type="inventory_supplier_create",
            outcome="allow",
            correlation_id=ctx.correlation_id,
            subject=ctx.session.subject,
            tenant_id=str(ctx.session.tenant_id),
            detail={"resource_id": str(result["id"]), "supplier_code": result["supplier_code"]},
        )
        return result

    @app.patch("/api/v1/inventory/suppliers/{supplier_id}")
    def update_supplier(
        supplier_id: int,
        body: SupplierUpdateRequest,
        ctx: ResolvedRequestContext = Depends(
            require_access(Permission.SUPPLIER_WRITE, mod_id="MOD-04")
        ),
    ) -> dict[str, Any]:
        result = tryton.update_supplier(
            ctx.db_name,
            ctx.session.tryton_user_id,
            ctx.session.company_id,
            supplier_id,
            actor_subject=ctx.session.subject,
            name=body.name,
            contact_person=body.contact_person,
            phone=body.phone,
            email=body.email,
            address=body.address,
            notes=body.notes,
            active=body.active,
        )
        emit_audit_event(
            event_type="inventory_supplier_update",
            outcome="allow",
            correlation_id=ctx.correlation_id,
            subject=ctx.session.subject,
            tenant_id=str(ctx.session.tenant_id),
            detail={"resource_id": str(result["id"]), "active": result["active"]},
        )
        return result

    # ------------------------------------------------------------------
    # Phase 3C-2 Non-GL Procurement Workflows (MOD-04)
    # ------------------------------------------------------------------
    @app.get("/api/v1/inventory/procurement/requisitions")
    def list_requisitions(
        state: str | None = None,
        offset: int = 0,
        limit: int = 50,
        ctx: ResolvedRequestContext = Depends(
            require_access(Permission.PROCUREMENT_READ, mod_id="MOD-04")
        ),
    ) -> dict[str, Any]:
        return tryton.list_requisitions(
            ctx.db_name, ctx.session.tryton_user_id, ctx.session.company_id,
            state=state, offset=offset, limit=limit,
        )

    @app.get("/api/v1/inventory/procurement/requisitions/{req_id}")
    def get_requisition(
        req_id: int,
        ctx: ResolvedRequestContext = Depends(
            require_access(Permission.PROCUREMENT_READ, mod_id="MOD-04")
        ),
    ) -> dict[str, Any]:
        return tryton.get_requisition(
            ctx.db_name, ctx.session.tryton_user_id, ctx.session.company_id, req_id
        )

    @app.post("/api/v1/inventory/procurement/requisitions", status_code=201)
    def create_requisition(
        body: RequisitionCreateRequest,
        ctx: ResolvedRequestContext = Depends(
            require_access(Permission.PROCUREMENT_WRITE, mod_id="MOD-04")
        ),
    ) -> dict[str, Any]:
        return tryton.create_requisition(
            ctx.db_name, ctx.session.tryton_user_id, ctx.session.company_id,
            actor_subject=ctx.session.subject,
            req_number=body.req_number,
            warehouse_id=body.warehouse_id,
            lines=[ln.model_dump() for ln in body.lines],
            notes=body.notes,
        )

    @app.post("/api/v1/inventory/procurement/requisitions/{req_id}/{action}")
    def transition_requisition(
        req_id: int,
        action: str,
        body: ProcurementReasonRequest | None = None,
        ctx: ResolvedRequestContext = Depends(
            require_access(Permission.PROCUREMENT_READ, mod_id="MOD-04")
        ),
    ) -> dict[str, Any]:
        required = (
            Permission.PROCUREMENT_APPROVE
            if action in ("approve", "reject")
            else Permission.PROCUREMENT_WRITE
        )
        if required not in ctx.session.permissions:
            raise HTTPException(status_code=403, detail=f"Missing permission: {required.value}")
        return tryton.transition_requisition(
            ctx.db_name, ctx.session.tryton_user_id, ctx.session.company_id,
            req_id=req_id,
            action=action,
            actor_subject=ctx.session.subject,
            reason=body.reason if body else None,
        )

    @app.get("/api/v1/inventory/procurement/purchase-orders")
    def list_procurement_pos(
        state: str | None = None,
        offset: int = 0,
        limit: int = 50,
        ctx: ResolvedRequestContext = Depends(
            require_access(Permission.PROCUREMENT_READ, mod_id="MOD-04")
        ),
    ) -> dict[str, Any]:
        return tryton.list_procurement_pos(
            ctx.db_name, ctx.session.tryton_user_id, ctx.session.company_id,
            state=state, offset=offset, limit=limit,
        )

    @app.get("/api/v1/inventory/procurement/purchase-orders/{po_id}")
    def get_procurement_po(
        po_id: int,
        ctx: ResolvedRequestContext = Depends(
            require_access(Permission.PROCUREMENT_READ, mod_id="MOD-04")
        ),
    ) -> dict[str, Any]:
        return tryton.get_procurement_po(
            ctx.db_name, ctx.session.tryton_user_id, ctx.session.company_id, po_id
        )

    @app.post("/api/v1/inventory/procurement/purchase-orders", status_code=201)
    def create_procurement_po(
        body: PurchaseOrderCreateRequest,
        ctx: ResolvedRequestContext = Depends(
            require_access(Permission.PROCUREMENT_WRITE, mod_id="MOD-04")
        ),
    ) -> dict[str, Any]:
        return tryton.create_procurement_po(
            ctx.db_name, ctx.session.tryton_user_id, ctx.session.company_id,
            actor_subject=ctx.session.subject,
            po_number=body.po_number,
            supplier_id=body.supplier_id,
            warehouse_id=body.warehouse_id,
            requisition_id=body.requisition_id,
            lines=[ln.model_dump() for ln in body.lines],
            notes=body.notes,
        )

    @app.post("/api/v1/inventory/procurement/purchase-orders/{po_id}/{action}")
    def transition_procurement_po(
        po_id: int,
        action: str,
        body: ProcurementReasonRequest | None = None,
        ctx: ResolvedRequestContext = Depends(
            require_access(Permission.PROCUREMENT_READ, mod_id="MOD-04")
        ),
    ) -> dict[str, Any]:
        required = (
            Permission.PROCUREMENT_APPROVE
            if action in ("approve", "reject")
            else Permission.PROCUREMENT_WRITE
        )
        if required not in ctx.session.permissions:
            raise HTTPException(status_code=403, detail=f"Missing permission: {required.value}")
        return tryton.transition_procurement_po(
            ctx.db_name, ctx.session.tryton_user_id, ctx.session.company_id,
            po_id=po_id,
            action=action,
            actor_subject=ctx.session.subject,
            reason=body.reason if body else None,
        )

    @app.get("/api/v1/inventory/procurement/grns")
    def list_grns(
        state: str | None = None,
        offset: int = 0,
        limit: int = 50,
        ctx: ResolvedRequestContext = Depends(
            require_access(Permission.PROCUREMENT_READ, mod_id="MOD-04")
        ),
    ) -> dict[str, Any]:
        return tryton.list_grns(
            ctx.db_name, ctx.session.tryton_user_id, ctx.session.company_id,
            state=state, offset=offset, limit=limit,
        )

    @app.post("/api/v1/inventory/procurement/grns", status_code=201)
    def create_grn(
        body: GrnCreateRequest,
        ctx: ResolvedRequestContext = Depends(
            require_access(Permission.PROCUREMENT_WRITE, mod_id="MOD-04")
        ),
    ) -> dict[str, Any]:
        return tryton.create_grn(
            ctx.db_name, ctx.session.tryton_user_id, ctx.session.company_id,
            actor_subject=ctx.session.subject,
            grn_number=body.grn_number,
            purchase_order_id=body.purchase_order_id,
            lines=[ln.model_dump() for ln in body.lines],
            notes=body.notes,
        )

    @app.post("/api/v1/inventory/procurement/grns/{grn_id}/post")
    def post_grn(
        grn_id: int,
        ctx: ResolvedRequestContext = Depends(
            require_access(Permission.PROCUREMENT_WRITE, mod_id="MOD-04")
        ),
    ) -> dict[str, Any]:
        return tryton.post_grn(
            ctx.db_name, ctx.session.tryton_user_id, ctx.session.company_id,
            grn_id=grn_id, actor_subject=ctx.session.subject,
        )

    @app.get("/api/v1/inventory/procurement/returns")
    def list_purchase_returns(
        state: str | None = None,
        offset: int = 0,
        limit: int = 50,
        ctx: ResolvedRequestContext = Depends(
            require_access(Permission.PROCUREMENT_READ, mod_id="MOD-04")
        ),
    ) -> dict[str, Any]:
        return tryton.list_purchase_returns(
            ctx.db_name, ctx.session.tryton_user_id, ctx.session.company_id,
            state=state, offset=offset, limit=limit,
        )

    @app.post("/api/v1/inventory/procurement/returns", status_code=201)
    def create_purchase_return(
        body: PurchaseReturnCreateRequest,
        ctx: ResolvedRequestContext = Depends(
            require_access(Permission.PROCUREMENT_WRITE, mod_id="MOD-04")
        ),
    ) -> dict[str, Any]:
        return tryton.create_purchase_return(
            ctx.db_name, ctx.session.tryton_user_id, ctx.session.company_id,
            actor_subject=ctx.session.subject,
            return_number=body.return_number,
            grn_id=body.grn_id,
            lines=[ln.model_dump() for ln in body.lines],
            notes=body.notes,
        )

    @app.post("/api/v1/inventory/procurement/returns/{return_id}/post")
    def post_purchase_return(
        return_id: int,
        ctx: ResolvedRequestContext = Depends(
            require_access(Permission.PROCUREMENT_WRITE, mod_id="MOD-04")
        ),
    ) -> dict[str, Any]:
        return tryton.post_purchase_return(
            ctx.db_name, ctx.session.tryton_user_id, ctx.session.company_id,
            return_id=return_id, actor_subject=ctx.session.subject,
        )

    # ------------------------------------------------------------------
    # Phase 3D-1 Batch/Lot, Expiry, Barcode & Inter-Warehouse Transfers
    # ------------------------------------------------------------------
    @app.get("/api/v1/inventory/batches")
    def list_stock_batches(
        product_id: int | None = None,
        offset: int = 0,
        limit: int = 50,
        ctx: ResolvedRequestContext = Depends(
            require_access(Permission.INVENTORY_READ, mod_id="MOD-04")
        ),
    ) -> dict[str, Any]:
        return tryton.list_stock_batches(
            ctx.db_name, ctx.session.tryton_user_id, ctx.session.company_id,
            product_id=product_id, offset=offset, limit=limit,
        )

    @app.post("/api/v1/inventory/batches", status_code=201)
    def create_stock_batch(
        body: StockBatchCreateRequest,
        ctx: ResolvedRequestContext = Depends(
            require_access(Permission.INVENTORY_WRITE, mod_id="MOD-04")
        ),
    ) -> dict[str, Any]:
        return tryton.create_stock_batch(
            ctx.db_name, ctx.session.tryton_user_id, ctx.session.company_id,
            actor_subject=ctx.session.subject,
            product_id=body.product_id,
            lot_number=body.lot_number,
            barcode=body.barcode,
            manufacture_date=body.manufacture_date,
            expiry_date=body.expiry_date,
            notes=body.notes,
        )

    @app.get("/api/v1/inventory/batches/expiry-alerts")
    def get_batch_expiry_alerts(
        ctx: ResolvedRequestContext = Depends(
            require_access(Permission.INVENTORY_READ, mod_id="MOD-04")
        ),
    ) -> dict[str, Any]:
        return tryton.get_batch_expiry_alerts(
            ctx.db_name, ctx.session.tryton_user_id, ctx.session.company_id
        )

    @app.get("/api/v1/inventory/barcode/{barcode}")
    def lookup_barcode(
        barcode: str,
        ctx: ResolvedRequestContext = Depends(
            require_access(Permission.INVENTORY_READ, mod_id="MOD-04")
        ),
    ) -> dict[str, Any]:
        return tryton.lookup_barcode(
            ctx.db_name, ctx.session.tryton_user_id, ctx.session.company_id, barcode
        )

    @app.get("/api/v1/inventory/transfers")
    def list_stock_transfers(
        state: str | None = None,
        offset: int = 0,
        limit: int = 50,
        ctx: ResolvedRequestContext = Depends(
            require_access(Permission.INVENTORY_READ, mod_id="MOD-04")
        ),
    ) -> dict[str, Any]:
        return tryton.list_stock_transfers(
            ctx.db_name, ctx.session.tryton_user_id, ctx.session.company_id,
            state=state, offset=offset, limit=limit,
        )

    @app.get("/api/v1/inventory/transfers/{transfer_id}")
    def get_stock_transfer(
        transfer_id: int,
        ctx: ResolvedRequestContext = Depends(
            require_access(Permission.INVENTORY_READ, mod_id="MOD-04")
        ),
    ) -> dict[str, Any]:
        return tryton.get_stock_transfer(
            ctx.db_name, ctx.session.tryton_user_id, ctx.session.company_id, transfer_id
        )

    @app.post("/api/v1/inventory/transfers", status_code=201)
    def create_stock_transfer(
        body: StockTransferCreateRequest,
        ctx: ResolvedRequestContext = Depends(
            require_access(Permission.INVENTORY_WRITE, mod_id="MOD-04")
        ),
    ) -> dict[str, Any]:
        return tryton.create_stock_transfer(
            ctx.db_name, ctx.session.tryton_user_id, ctx.session.company_id,
            actor_subject=ctx.session.subject,
            transfer_number=body.transfer_number,
            from_warehouse_id=body.from_warehouse_id,
            to_warehouse_id=body.to_warehouse_id,
            lines=[ln.model_dump() for ln in body.lines],
            notes=body.notes,
        )

    @app.post("/api/v1/inventory/transfers/{transfer_id}/{action}")
    def transition_stock_transfer(
        transfer_id: int,
        action: str,
        ctx: ResolvedRequestContext = Depends(
            require_access(Permission.INVENTORY_READ, mod_id="MOD-04")
        ),
    ) -> dict[str, Any]:
        required = (
            Permission.INVENTORY_TRANSFER_APPROVE
            if action == "approve"
            else Permission.INVENTORY_WRITE
        )
        if required not in ctx.session.permissions:
            raise HTTPException(status_code=403, detail=f"Missing permission: {required.value}")
        return tryton.transition_stock_transfer(
            ctx.db_name, ctx.session.tryton_user_id, ctx.session.company_id,
            transfer_id=transfer_id,
            action=action,
            actor_subject=ctx.session.subject,
        )

    # ------------------------------------------------------------------
    # Phase 3E Advanced Reports, Operational Valuation, Approvals & Schedules
    # ------------------------------------------------------------------
    @app.get("/api/v1/inventory/reports/{report_key}")
    def run_inventory_report(
        report_key: str,
        offset: int = 0,
        limit: int = 50,
        ctx: ResolvedRequestContext = Depends(
            require_access(Permission.INVENTORY_READ, mod_id="MOD-04")
        ),
    ) -> dict[str, Any]:
        return tryton.run_inventory_report(
            ctx.db_name, ctx.session.tryton_user_id, ctx.session.company_id,
            report_key=report_key, offset=offset, limit=limit,
        )

    @app.get("/api/v1/inventory/reports/{report_key}/export")
    def export_inventory_report(
        report_key: str,
        format: str = "csv",
        ctx: ResolvedRequestContext = Depends(
            require_access(Permission.ASSET_REPORT_EXPORT, mod_id="MOD-04")
        ),
    ) -> Response:
        content, media_type, filename = tryton.export_inventory_report(
            ctx.db_name, ctx.session.tryton_user_id, ctx.session.company_id,
            report_key=report_key, fmt=format,
        )
        return Response(
            content=content,
            media_type=media_type,
            headers={
                "Content-Disposition": f'attachment; filename="{filename}"',
                "Cache-Control": "no-store",
            },
        )

    @app.get("/api/v1/inventory/approvals/queue")
    def get_central_approval_queue(
        ctx: ResolvedRequestContext = Depends(
            require_access(Permission.INVENTORY_READ, mod_id="MOD-04")
        ),
    ) -> dict[str, Any]:
        return tryton.get_central_approval_queue(
            ctx.db_name, ctx.session.tryton_user_id, ctx.session.company_id
        )

    @app.get("/api/v1/inventory/report-schedules")
    def list_report_schedules(
        offset: int = 0,
        limit: int = 50,
        ctx: ResolvedRequestContext = Depends(
            require_access(Permission.INVENTORY_READ, mod_id="MOD-04")
        ),
    ) -> dict[str, Any]:
        return tryton.list_report_schedules(
            ctx.db_name, ctx.session.tryton_user_id, ctx.session.company_id,
            offset=offset, limit=limit,
        )

    @app.post("/api/v1/inventory/report-schedules", status_code=201)
    def create_report_schedule(
        body: ReportScheduleCreateRequest,
        ctx: ResolvedRequestContext = Depends(
            require_access(Permission.REPORT_SCHEDULE_MANAGE, mod_id="MOD-04")
        ),
    ) -> dict[str, Any]:
        return tryton.create_report_schedule(
            ctx.db_name, ctx.session.tryton_user_id, ctx.session.company_id,
            actor_subject=ctx.session.subject,
            name=body.name,
            report_key=body.report_key,
            export_format=body.export_format,
            frequency=body.frequency,
            timezone_name=body.timezone,
            filters_json=body.filters_json,
        )

    @app.patch("/api/v1/inventory/report-schedules/{schedule_id}")
    def update_report_schedule(
        schedule_id: int,
        body: ReportScheduleUpdateRequest,
        ctx: ResolvedRequestContext = Depends(
            require_access(Permission.REPORT_SCHEDULE_MANAGE, mod_id="MOD-04")
        ),
    ) -> dict[str, Any]:
        return tryton.update_report_schedule(
            ctx.db_name, ctx.session.tryton_user_id, ctx.session.company_id,
            schedule_id,
            actor_subject=ctx.session.subject,
            enabled=body.enabled,
            frequency=body.frequency,
            export_format=body.export_format,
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

    @app.post("/api/v1/inventory/counts", status_code=201)
    def create_inventory_count(
        body: StockInventoryCreateRequest,
        ctx: ResolvedRequestContext = Depends(
            require_access(Permission.INVENTORY_WRITE, mod_id="MOD-04")
        ),
    ) -> dict[str, Any]:
        result = tryton.create_stock_inventory(
            ctx.db_name,
            ctx.session.tryton_user_id,
            ctx.session.company_id,
            location_id=body.location_id,
            lines=[line.model_dump() for line in body.lines],
            inventory_date=body.inventory_date,
        )
        emit_audit_event(
            event_type="inventory_count_create",
            outcome="allow",
            correlation_id=ctx.correlation_id,
            subject=ctx.session.subject,
            tenant_id=str(ctx.session.tenant_id),
            detail={"resource_id": str(result["id"])},
        )
        return result

    @app.post("/api/v1/inventory/counts/{inventory_id}/confirm")
    def confirm_inventory_count(
        inventory_id: int,
        ctx: ResolvedRequestContext = Depends(
            require_access(Permission.INVENTORY_WRITE, mod_id="MOD-04")
        ),
    ) -> dict[str, Any]:
        result = tryton.confirm_stock_inventory(
            ctx.db_name,
            ctx.session.tryton_user_id,
            ctx.session.company_id,
            inventory_id,
        )
        emit_audit_event(
            event_type="inventory_count_confirm",
            outcome="allow",
            correlation_id=ctx.correlation_id,
            subject=ctx.session.subject,
            tenant_id=str(ctx.session.tenant_id),
            detail={"resource_id": str(result["id"])},
        )
        return result

    @app.post("/api/v1/inventory/shipments", status_code=201)
    def create_inventory_shipment(
        body: StockShipmentCreateRequest,
        ctx: ResolvedRequestContext = Depends(
            require_access(Permission.INVENTORY_WRITE, mod_id="MOD-04")
        ),
    ) -> dict[str, Any]:
        result = tryton.create_stock_shipment(
            ctx.db_name,
            ctx.session.tryton_user_id,
            ctx.session.company_id,
            kind=body.kind,
            lines=[line.model_dump() for line in body.lines],
            supplier_id=body.supplier_id,
            customer_id=body.customer_id,
            warehouse_id=body.warehouse_id,
            from_location_id=body.from_location_id,
            to_location_id=body.to_location_id,
            planned_date=body.planned_date,
        )
        emit_audit_event(
            event_type="inventory_shipment_create",
            outcome="allow",
            correlation_id=ctx.correlation_id,
            subject=ctx.session.subject,
            tenant_id=str(ctx.session.tenant_id),
            detail={"resource_id": str(result["id"])},
        )
        return result

    @app.post("/api/v1/inventory/shipments/{kind}/{shipment_id}/{action}")
    def transition_inventory_shipment(
        kind: str,
        shipment_id: int,
        action: str,
        ctx: ResolvedRequestContext = Depends(
            require_access(Permission.INVENTORY_WRITE, mod_id="MOD-04")
        ),
    ) -> dict[str, Any]:
        result = tryton.transition_stock_shipment(
            ctx.db_name,
            ctx.session.tryton_user_id,
            ctx.session.company_id,
            kind=kind,
            shipment_id=shipment_id,
            action=action,
        )
        emit_audit_event(
            event_type="inventory_shipment_transition",
            outcome="allow",
            correlation_id=ctx.correlation_id,
            subject=ctx.session.subject,
            tenant_id=str(ctx.session.tenant_id),
            detail={"resource_id": str(result["id"])},
        )
        return result

    # ------------------------------------------------------------------
    # Physical Fixed Asset Register (M2-1.2 — inqilab_asset, MOD-21)
    # ------------------------------------------------------------------
    @app.get("/api/v1/assets/categories")
    def list_asset_categories(
        offset: int = 0,
        limit: int = 50,
        ctx: ResolvedRequestContext = Depends(
            require_access(Permission.ASSET_READ, mod_id="MOD-21")
        ),
    ) -> dict[str, Any]:
        return tryton.list_asset_categories(
            ctx.db_name,
            ctx.session.tryton_user_id,
            ctx.session.company_id,
            offset=offset,
            limit=limit,
        )

    @app.post("/api/v1/assets/categories", status_code=201)
    def create_asset_category(
        body: AssetCategoryCreateRequest,
        ctx: ResolvedRequestContext = Depends(
            require_access(Permission.ASSET_WRITE, mod_id="MOD-21")
        ),
    ) -> dict[str, Any]:
        result = tryton.create_asset_category(
            ctx.db_name,
            ctx.session.tryton_user_id,
            ctx.session.company_id,
            name=body.name,
            code=body.code,
            description=body.description,
        )
        emit_audit_event(
            event_type="asset_category_create",
            outcome="allow",
            correlation_id=ctx.correlation_id,
            subject=ctx.session.subject,
            tenant_id=str(ctx.session.tenant_id),
            detail={"resource_id": str(result["id"])},
        )
        return result

    @app.get("/api/v1/assets")
    def list_physical_assets(
        offset: int = 0,
        limit: int = 50,
        status: str | None = None,
        category_id: int | None = None,
        location_id: int | None = None,
        ctx: ResolvedRequestContext = Depends(
            require_access(Permission.ASSET_READ, mod_id="MOD-21")
        ),
    ) -> dict[str, Any]:
        return tryton.list_physical_assets(
            ctx.db_name,
            ctx.session.tryton_user_id,
            ctx.session.company_id,
            status=status,
            category_id=category_id,
            location_id=location_id,
            offset=offset,
            limit=limit,
        )

    @app.get("/api/v1/assets/employees")
    def list_asset_employees(
        offset: int = 0,
        limit: int = 50,
        ctx: ResolvedRequestContext = Depends(
            require_access(Permission.ASSET_READ, mod_id="MOD-21")
        ),
    ) -> dict[str, Any]:
        return tryton.list_company_employees(
            ctx.db_name,
            ctx.session.tryton_user_id,
            ctx.session.company_id,
            offset=offset,
            limit=limit,
        )

    @app.get("/api/v1/assets/reports/{report_key}")
    def get_asset_report(
        report_key: str,
        asset_id: int | None = None,
        category_id: int | None = None,
        location_id: int | None = None,
        employee_id: int | None = None,
        service_provider_id: int | None = None,
        technician_employee_id: int | None = None,
        technician_name: str | None = None,
        status: str | None = None,
        availability_status: str | None = None,
        date_from: date | None = None,
        date_to: date | None = None,
        offset: int = 0,
        limit: int = 50,
        ctx: ResolvedRequestContext = Depends(
            require_access(Permission.ASSET_READ, mod_id="MOD-21")
        ),
    ) -> dict[str, Any]:
        return tryton.run_asset_report(
            ctx.db_name,
            ctx.session.tryton_user_id,
            ctx.session.company_id,
            report_key=report_key,
            filters={
                "asset_id": asset_id,
                "category_id": category_id,
                "location_id": location_id,
                "employee_id": employee_id,
                "service_provider_id": service_provider_id,
                "technician_employee_id": technician_employee_id,
                "technician_name": technician_name,
                "status": status,
                "availability_status": availability_status,
                "date_from": date_from,
                "date_to": date_to,
                "offset": offset,
                "limit": limit,
            },
        )

    @app.get("/api/v1/assets/reports/{report_key}/export")
    def export_asset_report(
        report_key: str,
        format: str = "csv",
        asset_id: int | None = None,
        category_id: int | None = None,
        location_id: int | None = None,
        employee_id: int | None = None,
        service_provider_id: int | None = None,
        technician_employee_id: int | None = None,
        technician_name: str | None = None,
        status: str | None = None,
        availability_status: str | None = None,
        date_from: date | None = None,
        date_to: date | None = None,
        ctx: ResolvedRequestContext = Depends(
            require_access(Permission.ASSET_REPORT_EXPORT, mod_id="MOD-21")
        ),
    ) -> Response:
        payload, media_type, filename = tryton.export_asset_report(
            ctx.db_name,
            ctx.session.tryton_user_id,
            ctx.session.company_id,
            report_key=report_key,
            export_format=format,
            filters={
                "asset_id": asset_id,
                "category_id": category_id,
                "location_id": location_id,
                "employee_id": employee_id,
                "service_provider_id": service_provider_id,
                "technician_employee_id": technician_employee_id,
                "technician_name": technician_name,
                "status": status,
                "availability_status": availability_status,
                "date_from": date_from,
                "date_to": date_to,
            },
        )
        emit_audit_event(
            event_type="asset_report_export",
            outcome="allow",
            correlation_id=ctx.correlation_id,
            subject=ctx.session.subject,
            tenant_id=str(ctx.session.tenant_id),
            detail={"report_key": report_key, "format": format},
        )
        return Response(
            content=payload,
            media_type=media_type,
            headers={"Content-Disposition": f'attachment; filename="{filename}"'},
        )

    # ------------------------------------------------------------------
    # Physical Asset Attachments (M2-1.6 — MOD-04, private storage)
    # ------------------------------------------------------------------
    @app.get("/api/v1/assets/attachments/{attachment_id}")
    def get_asset_attachment(
        attachment_id: int,
        ctx: ResolvedRequestContext = Depends(
            require_access(Permission.ASSET_ATTACH_READ, mod_id="MOD-21")
        ),
    ) -> dict[str, Any]:
        return tryton.get_asset_attachment(
            ctx.db_name,
            ctx.session.tryton_user_id,
            ctx.session.company_id,
            tenant_id=str(ctx.session.tenant_id),
            attachment_id=attachment_id,
        )

    @app.get("/api/v1/assets/attachments/{attachment_id}/download")
    def download_asset_attachment(
        attachment_id: int,
        ctx: ResolvedRequestContext = Depends(
            require_access(Permission.ASSET_ATTACH_READ, mod_id="MOD-21")
        ),
    ) -> Response:
        payload, mime_type, filename = tryton.download_asset_attachment(
            ctx.db_name,
            ctx.session.tryton_user_id,
            ctx.session.company_id,
            tenant_id=str(ctx.session.tenant_id),
            attachment_id=attachment_id,
            actor_subject=ctx.session.subject,
            storage_backend=resolved_asset_storage,
        )
        emit_audit_event(
            event_type="asset_attachment_download",
            outcome="allow",
            correlation_id=ctx.correlation_id,
            subject=ctx.session.subject,
            tenant_id=str(ctx.session.tenant_id),
            detail={"attachment_id": str(attachment_id), "size": len(payload)},
        )
        return Response(
            content=payload,
            media_type=mime_type,
            headers={
                "Content-Disposition": f'attachment; filename="{filename}"',
                "X-Content-Type-Options": "nosniff",
                "Cache-Control": "private, no-store",
            },
        )

    @app.post("/api/v1/assets/attachments/{attachment_id}/signed-url")
    def create_asset_attachment_signed_url(
        attachment_id: int,
        expires_in: int = DEFAULT_SIGNED_URL_TTL_SECONDS,
        ctx: ResolvedRequestContext = Depends(
            require_access(Permission.ASSET_ATTACH_READ, mod_id="MOD-21")
        ),
    ) -> dict[str, Any]:
        result = tryton.create_attachment_signed_url(
            ctx.db_name,
            ctx.session.tryton_user_id,
            ctx.session.company_id,
            tenant_id=str(ctx.session.tenant_id),
            attachment_id=attachment_id,
            expires_in=expires_in,
            actor_subject=ctx.session.subject,
            storage_backend=resolved_asset_storage,
        )
        emit_audit_event(
            event_type="asset_attachment_signed_url",
            outcome="allow",
            correlation_id=ctx.correlation_id,
            subject=ctx.session.subject,
            tenant_id=str(ctx.session.tenant_id),
            detail={"attachment_id": str(attachment_id), "expires_in": result["expires_in"]},
        )
        return result

    @app.delete("/api/v1/assets/attachments/{attachment_id}")
    def delete_asset_attachment(
        attachment_id: int,
        reason: str | None = None,
        archive_only: bool = False,
        ctx: ResolvedRequestContext = Depends(
            require_access(Permission.ASSET_ATTACH_DELETE, mod_id="MOD-21")
        ),
    ) -> dict[str, Any]:
        result = tryton.delete_asset_attachment(
            ctx.db_name,
            ctx.session.tryton_user_id,
            ctx.session.company_id,
            tenant_id=str(ctx.session.tenant_id),
            attachment_id=attachment_id,
            actor_subject=ctx.session.subject,
            reason=reason,
            archive_only=archive_only,
        )
        emit_audit_event(
            event_type="asset_attachment_delete",
            outcome="allow",
            correlation_id=ctx.correlation_id,
            subject=ctx.session.subject,
            tenant_id=str(ctx.session.tenant_id),
            detail={"attachment_id": str(attachment_id), "state": result["state"]},
        )
        return result

    @app.get("/api/v1/assets/maintenance/{maintenance_id}/attachments")
    def list_maintenance_attachments(
        maintenance_id: int,
        offset: int = 0,
        limit: int = 50,
        ctx: ResolvedRequestContext = Depends(
            require_access(Permission.ASSET_ATTACH_READ, mod_id="MOD-21")
        ),
    ) -> dict[str, Any]:
        return tryton.list_maintenance_attachments(
            ctx.db_name,
            ctx.session.tryton_user_id,
            ctx.session.company_id,
            tenant_id=str(ctx.session.tenant_id),
            maintenance_id=maintenance_id,
            offset=offset,
            limit=limit,
        )

    @app.get("/api/v1/assets/{asset_id}/attachments")
    def list_asset_attachments(
        asset_id: int,
        include_archived: bool = False,
        offset: int = 0,
        limit: int = 50,
        ctx: ResolvedRequestContext = Depends(
            require_access(Permission.ASSET_ATTACH_READ, mod_id="MOD-21")
        ),
    ) -> dict[str, Any]:
        return tryton.list_asset_attachments(
            ctx.db_name,
            ctx.session.tryton_user_id,
            ctx.session.company_id,
            tenant_id=str(ctx.session.tenant_id),
            asset_id=asset_id,
            include_archived=include_archived,
            offset=offset,
            limit=limit,
        )

    @app.post("/api/v1/assets/{asset_id}/attachments", status_code=201)
    async def upload_asset_attachment(
        asset_id: int,
        file: UploadFile = File(...),
        category: str = Form("supporting_document"),
        maintenance_id: int | None = Form(None),
        ctx: ResolvedRequestContext = Depends(
            require_access(Permission.ASSET_ATTACH_UPLOAD, mod_id="MOD-21")
        ),
    ) -> dict[str, Any]:
        data = await file.read(resolved_max_upload_bytes + 1)
        result = tryton.create_asset_attachment(
            ctx.db_name,
            ctx.session.tryton_user_id,
            ctx.session.company_id,
            tenant_id=str(ctx.session.tenant_id),
            asset_id=asset_id,
            maintenance_id=maintenance_id,
            category=category,
            filename=file.filename,
            content_type=file.content_type,
            data=data,
            actor_subject=ctx.session.subject,
            storage_backend=resolved_asset_storage,
            max_upload_bytes=resolved_max_upload_bytes,
        )
        emit_audit_event(
            event_type="asset_attachment_upload",
            outcome="allow",
            correlation_id=ctx.correlation_id,
            subject=ctx.session.subject,
            tenant_id=str(ctx.session.tenant_id),
            detail={
                "asset_id": str(asset_id),
                "attachment_id": str(result["id"]),
                "category": category,
                "size": result["file_size"],
            },
        )
        return result

    @app.post("/api/v1/assets/qr-labels/pdf")
    def export_asset_qr_labels_pdf(
        body: AssetQrLabelsRequest,
        ctx: ResolvedRequestContext = Depends(
            require_access(Permission.ASSET_READ, mod_id="MOD-21")
        ),
    ) -> Response:
        from .qr_codes import render_qr_labels_pdf

        label_data = tryton.get_assets_for_labels(
            ctx.db_name,
            ctx.session.tryton_user_id,
            ctx.session.company_id,
            asset_ids=body.asset_ids,
        )
        pdf_bytes = render_qr_labels_pdf(
            label_data["assets"],
            company_name=label_data["company_name"],
        )
        emit_audit_event(
            event_type="asset_qr_labels_export",
            outcome="allow",
            correlation_id=ctx.correlation_id,
            subject=ctx.session.subject,
            tenant_id=str(ctx.session.tenant_id),
            detail={"asset_count": len(label_data["assets"])},
        )
        return Response(
            content=pdf_bytes,
            media_type="application/pdf",
            headers={
                "Content-Disposition": 'attachment; filename="inqilab-asset-qr-labels.pdf"',
                "Cache-Control": "no-store",
            },
        )

    @app.get("/api/v1/assets/{asset_id}/qr")
    def get_asset_qr_code(
        asset_id: int,
        format: str = "svg",
        ctx: ResolvedRequestContext = Depends(
            require_access(Permission.ASSET_READ, mod_id="MOD-21")
        ),
    ) -> Response:
        from .qr_codes import normalize_asset_code_for_qr, render_qr_svg

        if format not in ("svg", "json"):
            raise HTTPException(status_code=400, detail="Unsupported QR format. Use 'svg' or 'json'.")
        asset = tryton.get_physical_asset(
            ctx.db_name,
            ctx.session.tryton_user_id,
            ctx.session.company_id,
            asset_id,
        )
        try:
            normalized_code = normalize_asset_code_for_qr(str(asset["asset_code"]))
        except ValueError as exc:
            raise HTTPException(
                status_code=422,
                detail=f"Invalid asset code for QR generation: {exc}",
            ) from exc
        if format == "json":
            return JSONResponse(
                content={
                    "asset_id": asset["id"],
                    "asset_code": normalized_code,
                    "name": asset["name"],
                    "qr_payload": normalized_code,
                },
                headers={"Cache-Control": "no-store"},
            )
        svg = render_qr_svg(normalized_code)
        return Response(
            content=svg.encode("utf-8"),
            media_type="image/svg+xml",
            headers={
                "Content-Disposition": f'inline; filename="{normalized_code}-qr.svg"',
                "Cache-Control": "no-store",
            },
        )

    @app.patch("/api/v1/assets/{asset_id}/warranty")
    def update_asset_warranty(
        asset_id: int,
        body: AssetWarrantyUpdateRequest,
        ctx: ResolvedRequestContext = Depends(
            require_access(Permission.ASSET_WRITE, mod_id="MOD-21")
        ),
    ) -> dict[str, Any]:
        result = tryton.update_asset_warranty(
            ctx.db_name,
            ctx.session.tryton_user_id,
            ctx.session.company_id,
            asset_id=asset_id,
            actor_subject=ctx.session.subject,
            warranty_start_date=body.warranty_start_date,
            warranty_end_date=body.warranty_end_date,
            warranty_provider=body.warranty_provider,
            warranty_reference=body.warranty_reference,
            warranty_notes=body.warranty_notes,
        )
        emit_audit_event(
            event_type="asset_warranty_update",
            outcome="allow",
            correlation_id=ctx.correlation_id,
            subject=ctx.session.subject,
            tenant_id=str(ctx.session.tenant_id),
            detail={"resource_id": str(result["id"]), "warranty_status": result["warranty_status"]},
        )
        return result

    @app.post("/api/v1/assets/{asset_id}/dispose")
    def dispose_physical_asset(
        asset_id: int,
        body: AssetDisposeRequest,
        ctx: ResolvedRequestContext = Depends(
            require_access(Permission.ASSET_WRITE, mod_id="MOD-21")
        ),
    ) -> dict[str, Any]:
        result = tryton.dispose_physical_asset(
            ctx.db_name,
            ctx.session.tryton_user_id,
            ctx.session.company_id,
            asset_id=asset_id,
            actor_subject=ctx.session.subject,
            disposal_reason=body.disposal_reason,
            disposal_method=body.disposal_method,
            disposal_notes=body.disposal_notes,
            disposal_date=body.disposal_date,
        )
        emit_audit_event(
            event_type="asset_dispose",
            outcome="allow",
            correlation_id=ctx.correlation_id,
            subject=ctx.session.subject,
            tenant_id=str(ctx.session.tenant_id),
            detail={
                "resource_id": str(result["id"]),
                "disposal_method": result["disposal_method"],
                "status": result["status"],
            },
        )
        return result

    @app.get("/api/v1/assets/{asset_id}")
    def get_physical_asset(
        asset_id: int,
        ctx: ResolvedRequestContext = Depends(
            require_access(Permission.ASSET_READ, mod_id="MOD-21")
        ),
    ) -> dict[str, Any]:
        return tryton.get_physical_asset(
            ctx.db_name,
            ctx.session.tryton_user_id,
            ctx.session.company_id,
            asset_id,
        )

    @app.post("/api/v1/assets", status_code=201)
    def create_physical_asset(
        body: PhysicalAssetCreateRequest,
        ctx: ResolvedRequestContext = Depends(
            require_access(Permission.ASSET_WRITE, mod_id="MOD-21")
        ),
    ) -> dict[str, Any]:
        result = tryton.create_physical_asset(
            ctx.db_name,
            ctx.session.tryton_user_id,
            ctx.session.company_id,
            name=body.name,
            category_id=body.category_id,
            location_id=body.location_id,
            product_id=body.product_id,
            serial_number=body.serial_number,
            brand=body.brand,
            model_name=body.model_name,
            description=body.description,
            purchase_reference=body.purchase_reference,
            purchase_date=body.purchase_date,
        )
        emit_audit_event(
            event_type="asset_create",
            outcome="allow",
            correlation_id=ctx.correlation_id,
            subject=ctx.session.subject,
            tenant_id=str(ctx.session.tenant_id),
            detail={"resource_id": str(result["id"]), "asset_code": result["asset_code"]},
        )
        return result

    @app.post("/api/v1/assets/{asset_id}/transitions/{action}")
    def transition_physical_asset(
        asset_id: int,
        action: str,
        ctx: ResolvedRequestContext = Depends(
            require_access(Permission.ASSET_WRITE, mod_id="MOD-21")
        ),
    ) -> dict[str, Any]:
        result = tryton.transition_physical_asset(
            ctx.db_name,
            ctx.session.tryton_user_id,
            ctx.session.company_id,
            asset_id=asset_id,
            action=action,
        )
        emit_audit_event(
            event_type="asset_transition",
            outcome="allow",
            correlation_id=ctx.correlation_id,
            subject=ctx.session.subject,
            tenant_id=str(ctx.session.tenant_id),
            detail={"resource_id": str(result["id"]), "action": action, "status": result["status"]},
        )
        return result

    # ------------------------------------------------------------------
    # Physical Asset Assignment, Transfer & History (M2-1.3 — MOD-04)
    # ------------------------------------------------------------------
    @app.get("/api/v1/assets/{asset_id}/assignments")
    def list_asset_assignments(
        asset_id: int,
        offset: int = 0,
        limit: int = 50,
        ctx: ResolvedRequestContext = Depends(
            require_access(Permission.ASSET_READ, mod_id="MOD-21")
        ),
    ) -> dict[str, Any]:
        return tryton.list_asset_assignments(
            ctx.db_name,
            ctx.session.tryton_user_id,
            ctx.session.company_id,
            asset_id=asset_id,
            offset=offset,
            limit=limit,
        )

    @app.post("/api/v1/assets/{asset_id}/assignments", status_code=201)
    def create_asset_assignment(
        asset_id: int,
        body: AssetAssignmentCreateRequest,
        ctx: ResolvedRequestContext = Depends(
            require_access(Permission.ASSET_ASSIGN_REQUEST, mod_id="MOD-21")
        ),
    ) -> dict[str, Any]:
        if body.auto_approve and (
            Permission.ASSET_ASSIGN_APPROVE not in ctx.session.permissions
            or Permission.ASSET_ASSIGN_EXECUTE not in ctx.session.permissions
        ):
            raise HTTPException(
                status_code=403,
                detail="Insufficient permissions to auto-approve asset assignment",
            )
        result = tryton.request_asset_assignment(
            ctx.db_name,
            ctx.session.tryton_user_id,
            ctx.session.company_id,
            asset_id=asset_id,
            employee_id=body.employee_id,
            effective_date=body.effective_date,
            location_id=body.location_id,
            notes=body.notes,
            actor_subject=ctx.session.subject,
            auto_approve=body.auto_approve,
        )
        emit_audit_event(
            event_type="asset_assignment_create",
            outcome="allow",
            correlation_id=ctx.correlation_id,
            subject=ctx.session.subject,
            tenant_id=str(ctx.session.tenant_id),
            detail={
                "asset_id": str(asset_id),
                "assignment_id": str(result["id"]),
                "state": result["state"],
            },
        )
        return result

    @app.post("/api/v1/assets/assignments/{assignment_id}/approve")
    def approve_asset_assignment(
        assignment_id: int,
        ctx: ResolvedRequestContext = Depends(
            require_access(Permission.ASSET_ASSIGN_APPROVE, mod_id="MOD-21")
        ),
    ) -> dict[str, Any]:
        result = tryton.approve_asset_assignment(
            ctx.db_name,
            ctx.session.tryton_user_id,
            ctx.session.company_id,
            assignment_id=assignment_id,
            actor_subject=ctx.session.subject,
        )
        emit_audit_event(
            event_type="asset_assignment_approve",
            outcome="allow",
            correlation_id=ctx.correlation_id,
            subject=ctx.session.subject,
            tenant_id=str(ctx.session.tenant_id),
            detail={"assignment_id": str(assignment_id), "asset_id": str(result["asset_id"])},
        )
        return result

    @app.post("/api/v1/assets/assignments/{assignment_id}/reject")
    def reject_asset_assignment(
        assignment_id: int,
        body: AssetRejectRequest | None = None,
        ctx: ResolvedRequestContext = Depends(
            require_access(Permission.ASSET_ASSIGN_APPROVE, mod_id="MOD-21")
        ),
    ) -> dict[str, Any]:
        result = tryton.reject_asset_assignment(
            ctx.db_name,
            ctx.session.tryton_user_id,
            ctx.session.company_id,
            assignment_id=assignment_id,
            actor_subject=ctx.session.subject,
            reason=body.reason if body else None,
        )
        emit_audit_event(
            event_type="asset_assignment_reject",
            outcome="allow",
            correlation_id=ctx.correlation_id,
            subject=ctx.session.subject,
            tenant_id=str(ctx.session.tenant_id),
            detail={"assignment_id": str(assignment_id), "asset_id": str(result["asset_id"])},
        )
        return result

    @app.post("/api/v1/assets/assignments/{assignment_id}/return")
    def return_asset_assignment(
        assignment_id: int,
        body: AssetAssignmentReturnRequest,
        ctx: ResolvedRequestContext = Depends(
            require_access(Permission.ASSET_ASSIGN_EXECUTE, mod_id="MOD-21")
        ),
    ) -> dict[str, Any]:
        result = tryton.return_asset_assignment(
            ctx.db_name,
            ctx.session.tryton_user_id,
            ctx.session.company_id,
            assignment_id=assignment_id,
            return_date=body.return_date,
            actor_subject=ctx.session.subject,
            location_id=body.location_id,
            notes=body.notes,
        )
        emit_audit_event(
            event_type="asset_assignment_return",
            outcome="allow",
            correlation_id=ctx.correlation_id,
            subject=ctx.session.subject,
            tenant_id=str(ctx.session.tenant_id),
            detail={"assignment_id": str(assignment_id), "asset_id": str(result["asset_id"])},
        )
        return result

    @app.get("/api/v1/assets/{asset_id}/audit")
    def list_asset_audit(
        asset_id: int,
        event_type: str | None = None,
        offset: int = 0,
        limit: int = 50,
        ctx: ResolvedRequestContext = Depends(
            require_access(Permission.ASSET_READ, mod_id="MOD-21")
        ),
    ) -> dict[str, Any]:
        # Enforce company/tenant ownership of the target asset before returning audit rows.
        tryton.get_physical_asset(
            ctx.db_name,
            ctx.session.tryton_user_id,
            ctx.session.company_id,
            asset_id,
        )
        return tryton.list_asset_audit_events(
            ctx.db_name,
            ctx.session.tryton_user_id,
            company_id=ctx.session.company_id,
            asset_id=asset_id,
            event_type=event_type,
            offset=offset,
            limit=limit,
        )

    @app.get("/api/v1/assets/{asset_id}/transfers")
    def list_asset_transfers(
        asset_id: int,
        offset: int = 0,
        limit: int = 50,
        ctx: ResolvedRequestContext = Depends(
            require_access(Permission.ASSET_READ, mod_id="MOD-21")
        ),
    ) -> dict[str, Any]:
        return tryton.list_asset_transfers(
            ctx.db_name,
            ctx.session.tryton_user_id,
            ctx.session.company_id,
            asset_id=asset_id,
            offset=offset,
            limit=limit,
        )

    @app.post("/api/v1/assets/{asset_id}/transfers", status_code=201)
    def create_asset_transfer(
        asset_id: int,
        body: AssetTransferCreateRequest,
        ctx: ResolvedRequestContext = Depends(
            require_access(Permission.ASSET_ASSIGN_REQUEST, mod_id="MOD-21")
        ),
    ) -> dict[str, Any]:
        if body.auto_approve and (
            Permission.ASSET_ASSIGN_APPROVE not in ctx.session.permissions
            or Permission.ASSET_ASSIGN_EXECUTE not in ctx.session.permissions
        ):
            raise HTTPException(
                status_code=403,
                detail="Insufficient permissions to auto-approve asset transfer",
            )
        result = tryton.request_asset_transfer(
            ctx.db_name,
            ctx.session.tryton_user_id,
            ctx.session.company_id,
            asset_id=asset_id,
            to_employee_id=body.to_employee_id,
            to_location_id=body.to_location_id,
            effective_date=body.effective_date,
            reason=body.reason,
            actor_subject=ctx.session.subject,
            auto_approve=body.auto_approve,
        )
        emit_audit_event(
            event_type="asset_transfer_create",
            outcome="allow",
            correlation_id=ctx.correlation_id,
            subject=ctx.session.subject,
            tenant_id=str(ctx.session.tenant_id),
            detail={
                "asset_id": str(asset_id),
                "transfer_id": str(result["id"]),
                "state": result["state"],
            },
        )
        return result

    @app.post("/api/v1/assets/transfers/{transfer_id}/approve")
    def approve_asset_transfer(
        transfer_id: int,
        ctx: ResolvedRequestContext = Depends(
            require_access(Permission.ASSET_ASSIGN_APPROVE, mod_id="MOD-21")
        ),
    ) -> dict[str, Any]:
        result = tryton.approve_asset_transfer(
            ctx.db_name,
            ctx.session.tryton_user_id,
            ctx.session.company_id,
            transfer_id=transfer_id,
            actor_subject=ctx.session.subject,
        )
        emit_audit_event(
            event_type="asset_transfer_approve",
            outcome="allow",
            correlation_id=ctx.correlation_id,
            subject=ctx.session.subject,
            tenant_id=str(ctx.session.tenant_id),
            detail={"transfer_id": str(transfer_id), "asset_id": str(result["asset_id"])},
        )
        return result

    @app.post("/api/v1/assets/transfers/{transfer_id}/reject")
    def reject_asset_transfer(
        transfer_id: int,
        body: AssetRejectRequest | None = None,
        ctx: ResolvedRequestContext = Depends(
            require_access(Permission.ASSET_ASSIGN_APPROVE, mod_id="MOD-21")
        ),
    ) -> dict[str, Any]:
        result = tryton.reject_asset_transfer(
            ctx.db_name,
            ctx.session.tryton_user_id,
            ctx.session.company_id,
            transfer_id=transfer_id,
            actor_subject=ctx.session.subject,
            reason=body.reason if body else None,
        )
        emit_audit_event(
            event_type="asset_transfer_reject",
            outcome="allow",
            correlation_id=ctx.correlation_id,
            subject=ctx.session.subject,
            tenant_id=str(ctx.session.tenant_id),
            detail={"transfer_id": str(transfer_id), "asset_id": str(result["asset_id"])},
        )
        return result

    @app.get("/api/v1/assets/{asset_id}/history")
    def get_asset_history(
        asset_id: int,
        offset: int = 0,
        limit: int = 100,
        ctx: ResolvedRequestContext = Depends(
            require_access(Permission.ASSET_READ, mod_id="MOD-21")
        ),
    ) -> dict[str, Any]:
        return tryton.get_asset_history(
            ctx.db_name,
            ctx.session.tryton_user_id,
            ctx.session.company_id,
            asset_id=asset_id,
            offset=offset,
            limit=limit,
        )

    # ------------------------------------------------------------------
    # Physical Asset Maintenance (M2-1.4 — MOD-04, operational cost only)
    # ------------------------------------------------------------------
    @app.get("/api/v1/assets/{asset_id}/maintenance")
    def list_asset_maintenance(
        asset_id: int,
        offset: int = 0,
        limit: int = 50,
        ctx: ResolvedRequestContext = Depends(
            require_access(Permission.ASSET_READ, mod_id="MOD-21")
        ),
    ) -> dict[str, Any]:
        return tryton.list_asset_maintenance(
            ctx.db_name,
            ctx.session.tryton_user_id,
            ctx.session.company_id,
            asset_id=asset_id,
            offset=offset,
            limit=limit,
        )

    @app.get("/api/v1/assets/maintenance/{maintenance_id}")
    def get_asset_maintenance(
        maintenance_id: int,
        ctx: ResolvedRequestContext = Depends(
            require_access(Permission.ASSET_READ, mod_id="MOD-21")
        ),
    ) -> dict[str, Any]:
        return tryton.get_asset_maintenance(
            ctx.db_name,
            ctx.session.tryton_user_id,
            ctx.session.company_id,
            maintenance_id=maintenance_id,
        )

    @app.post("/api/v1/assets/{asset_id}/maintenance", status_code=201)
    def create_asset_maintenance(
        asset_id: int,
        body: AssetMaintenanceCreateRequest,
        ctx: ResolvedRequestContext = Depends(
            require_access(Permission.ASSET_MAINT_REQUEST, mod_id="MOD-21")
        ),
    ) -> dict[str, Any]:
        result = tryton.request_asset_maintenance(
            ctx.db_name,
            ctx.session.tryton_user_id,
            ctx.session.company_id,
            asset_id=asset_id,
            maintenance_type=body.maintenance_type,
            title=body.title,
            start_date=body.start_date,
            expected_completion_date=body.expected_completion_date,
            description=body.description,
            service_provider_id=body.service_provider_id,
            technician_employee_id=body.technician_employee_id,
            technician_name=body.technician_name,
            location_id=body.location_id,
            operational_cost=body.operational_cost,
            notes=body.notes,
            actor_subject=ctx.session.subject,
        )
        emit_audit_event(
            event_type="asset_maintenance_request",
            outcome="allow",
            correlation_id=ctx.correlation_id,
            subject=ctx.session.subject,
            tenant_id=str(ctx.session.tenant_id),
            detail={"asset_id": str(asset_id), "maintenance_id": str(result["id"]), "state": result["state"]},
        )
        return result

    @app.post("/api/v1/assets/maintenance/{maintenance_id}/approve")
    def approve_asset_maintenance(
        maintenance_id: int,
        ctx: ResolvedRequestContext = Depends(
            require_access(Permission.ASSET_MAINT_APPROVE, mod_id="MOD-21")
        ),
    ) -> dict[str, Any]:
        result = tryton.approve_asset_maintenance(
            ctx.db_name,
            ctx.session.tryton_user_id,
            ctx.session.company_id,
            maintenance_id=maintenance_id,
            actor_subject=ctx.session.subject,
        )
        emit_audit_event(
            event_type="asset_maintenance_approve",
            outcome="allow",
            correlation_id=ctx.correlation_id,
            subject=ctx.session.subject,
            tenant_id=str(ctx.session.tenant_id),
            detail={"maintenance_id": str(maintenance_id), "asset_id": str(result["asset_id"])},
        )
        return result

    @app.post("/api/v1/assets/maintenance/{maintenance_id}/reject")
    def reject_asset_maintenance(
        maintenance_id: int,
        body: AssetRejectRequest | None = None,
        ctx: ResolvedRequestContext = Depends(
            require_access(Permission.ASSET_MAINT_APPROVE, mod_id="MOD-21")
        ),
    ) -> dict[str, Any]:
        result = tryton.reject_asset_maintenance(
            ctx.db_name,
            ctx.session.tryton_user_id,
            ctx.session.company_id,
            maintenance_id=maintenance_id,
            actor_subject=ctx.session.subject,
            reason=body.reason if body else None,
        )
        emit_audit_event(
            event_type="asset_maintenance_reject",
            outcome="allow",
            correlation_id=ctx.correlation_id,
            subject=ctx.session.subject,
            tenant_id=str(ctx.session.tenant_id),
            detail={"maintenance_id": str(maintenance_id), "asset_id": str(result["asset_id"])},
        )
        return result

    @app.post("/api/v1/assets/maintenance/{maintenance_id}/start")
    def start_asset_maintenance(
        maintenance_id: int,
        body: AssetMaintenanceStartRequest | None = None,
        ctx: ResolvedRequestContext = Depends(
            require_access(Permission.ASSET_MAINT_EXECUTE, mod_id="MOD-21")
        ),
    ) -> dict[str, Any]:
        result = tryton.start_asset_maintenance(
            ctx.db_name,
            ctx.session.tryton_user_id,
            ctx.session.company_id,
            maintenance_id=maintenance_id,
            actor_subject=ctx.session.subject,
            start_date=body.start_date if body else None,
            service_provider_id=body.service_provider_id if body else None,
            technician_employee_id=body.technician_employee_id if body else None,
            technician_name=body.technician_name if body else None,
        )
        emit_audit_event(
            event_type="asset_maintenance_start",
            outcome="allow",
            correlation_id=ctx.correlation_id,
            subject=ctx.session.subject,
            tenant_id=str(ctx.session.tenant_id),
            detail={"maintenance_id": str(maintenance_id), "asset_id": str(result["asset_id"])},
        )
        return result

    @app.post("/api/v1/assets/maintenance/{maintenance_id}/complete")
    def complete_asset_maintenance(
        maintenance_id: int,
        body: AssetMaintenanceCompleteRequest,
        ctx: ResolvedRequestContext = Depends(
            require_access(Permission.ASSET_MAINT_EXECUTE, mod_id="MOD-21")
        ),
    ) -> dict[str, Any]:
        result = tryton.complete_asset_maintenance(
            ctx.db_name,
            ctx.session.tryton_user_id,
            ctx.session.company_id,
            maintenance_id=maintenance_id,
            actual_completion_date=body.actual_completion_date,
            actor_subject=ctx.session.subject,
            operational_cost=body.operational_cost,
            notes=body.notes,
        )
        emit_audit_event(
            event_type="asset_maintenance_complete",
            outcome="allow",
            correlation_id=ctx.correlation_id,
            subject=ctx.session.subject,
            tenant_id=str(ctx.session.tenant_id),
            detail={"maintenance_id": str(maintenance_id), "asset_id": str(result["asset_id"])},
        )
        return result

    @app.post("/api/v1/assets/maintenance/{maintenance_id}/cancel")
    def cancel_asset_maintenance(
        maintenance_id: int,
        body: AssetRejectRequest | None = None,
        ctx: ResolvedRequestContext = Depends(
            require_access(Permission.ASSET_MAINT_APPROVE, mod_id="MOD-21")
        ),
    ) -> dict[str, Any]:
        result = tryton.cancel_asset_maintenance(
            ctx.db_name,
            ctx.session.tryton_user_id,
            ctx.session.company_id,
            maintenance_id=maintenance_id,
            actor_subject=ctx.session.subject,
            reason=body.reason if body else None,
        )
        emit_audit_event(
            event_type="asset_maintenance_cancel",
            outcome="allow",
            correlation_id=ctx.correlation_id,
            subject=ctx.session.subject,
            tenant_id=str(ctx.session.tenant_id),
            detail={"maintenance_id": str(maintenance_id), "asset_id": str(result["asset_id"])},
        )
        return result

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
                ("inqilab_asset", "MOD-21"),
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

    @app.get("/api/v1/admin/audit/inqilab")
    def list_inqilab_audit_events(
        request: Request,
        tenant_id: UUID | None = None,
        company_id: int | None = Query(default=None, ge=1),
        asset_id: int | None = Query(default=None, ge=1),
        event_type: str | None = Query(default=None, min_length=1, max_length=64),
        occurred_from: datetime | None = None,
        occurred_to: datetime | None = None,
        offset: int = Query(default=0, ge=0),
        limit: int = Query(default=50, ge=1, le=200),
        session: SessionRecord = Depends(require_authenticated_session),
    ) -> dict[str, Any]:
        """Read-only Super Admin query over persistent inqilab.asset.audit records."""
        corr_id = getattr(request.state, "correlation_id", str(uuid4()))
        if session.mfa_required and not session.mfa_verified:
            emit_audit_event(
                event_type="platform_audit_denied",
                outcome="deny",
                correlation_id=corr_id,
                subject=session.subject,
                tenant_id=str(session.tenant_id),
                permission=PlatformPermission.SECURITY_AUDIT_READ.value,
                detail={"reason": "mfa_required"},
            )
            raise HTTPException(status_code=403, detail="MFA verification required")
        if PlatformPermission.SECURITY_AUDIT_READ not in session.platform_permissions:
            emit_audit_event(
                event_type="platform_audit_denied",
                outcome="deny",
                correlation_id=corr_id,
                subject=session.subject,
                tenant_id=str(session.tenant_id),
                permission=PlatformPermission.SECURITY_AUDIT_READ.value,
                detail={"reason": "permission_denied", "role": session.role_name},
            )
            raise HTTPException(
                status_code=403,
                detail="Platform Super Admin audit permission required",
            )
        if (
            occurred_from is not None
            and occurred_to is not None
            and occurred_from > occurred_to
        ):
            raise HTTPException(
                status_code=400,
                detail="occurred_from must be less than or equal to occurred_to",
            )

        target_tenant_id = tenant_id or session.tenant_id
        is_platform_super_admin = session.role_name == "super_admin"
        if not is_platform_super_admin and target_tenant_id not in session.tenant_ids:
            emit_audit_event(
                event_type="platform_audit_denied",
                outcome="deny",
                correlation_id=corr_id,
                subject=session.subject,
                tenant_id=str(target_tenant_id),
                permission=PlatformPermission.SECURITY_AUDIT_READ.value,
                detail={"reason": "tenant_not_authorized"},
            )
            raise HTTPException(
                status_code=403,
                detail="Tenant is not authorized for this session",
            )

        principal = AuthenticatedPrincipal(
            subject=session.subject,
            tenant_ids=(
                frozenset({target_tenant_id})
                if is_platform_super_admin
                else session.tenant_ids
            ),
        )
        try:
            db_name = control_plane.resolve_tenant_db(principal, target_tenant_id)
        except (TenantAccessDenied, TenantNotActive):
            raise HTTPException(status_code=403, detail="Tenant access denied")
        except TenantUnavailable:
            raise HTTPException(status_code=503, detail="Tenant database unavailable")

        if not control_plane.check_entitlement(target_tenant_id, "MOD-21"):
            raise HTTPException(
                status_code=403,
                detail="MOD-21 (inqilab_asset) is not entitled for target tenant",
            )

        result = tryton.list_asset_audit_events(
            db_name,
            session.tryton_user_id,
            company_id=company_id,
            asset_id=asset_id,
            event_type=event_type,
            occurred_from=occurred_from,
            occurred_to=occurred_to,
            offset=offset,
            limit=limit,
        )
        emit_audit_event(
            event_type="platform_audit_read",
            outcome="allow",
            correlation_id=corr_id,
            subject=session.subject,
            tenant_id=str(target_tenant_id),
            permission=PlatformPermission.SECURITY_AUDIT_READ.value,
            detail={
                "source": "inqilab.asset.audit",
                "company_id": company_id,
                "asset_id": asset_id,
                "event_type": event_type,
                "offset": offset,
                "limit": limit,
            },
        )
        return {
            "source": "inqilab.asset.audit",
            "tenant_id": str(target_tenant_id),
            **result,
        }

    if cms_service is not None:
        resolved_cms_service = cms_service
    else:
        from erasyntech_control.cms import CmsService
        from erasyntech_control.cms_repository import PostgresCmsRepository

        resolved_cms_dsn = (
            cms_control_dsn
            or getattr(control_plane, "_control_dsn", None)
            or os.environ.get("ERASYNTECH_CONTROL_DSN", "").strip()
            or None
        )
        resolved_scanner_fn = (
            media_scanner_fn
            if media_scanner_fn is not None
            else build_clamd_scanner_fn_from_env()
        )
        if resolved_cms_dsn:
            resolved_cms_service = CmsService(
                repo=PostgresCmsRepository(resolved_cms_dsn),
                scanner_fn=resolved_scanner_fn,
                storage_backend=resolved_asset_storage,
            )
        elif env_name in {"production", "prod", "staging"}:
            raise RuntimeError(
                "ERASYNTECH_CONTROL_DSN (or explicit cms_service) is required for persistent CMS storage in production/staging"
            )
        else:
            resolved_cms_service = CmsService(scanner_fn=resolved_scanner_fn, storage_backend=resolved_asset_storage)

    app.state.cms_service = resolved_cms_service
    app.include_router(create_cms_router(sessions=sessions, cms_service=resolved_cms_service))

    from .contact_routes import (
        InMemoryContactRepository,
        PostgresContactRepository,
        build_contact_router,
    )

    control_dsn = os.environ.get("ERASYNTECH_CONTROL_DSN", "").strip()
    contact_repo = (
        PostgresContactRepository(control_dsn)
        if control_dsn and os.environ.get("ERASYNTECH_ENV", "").lower() in {"preview", "staging", "production"}
        else InMemoryContactRepository()
    )
    class _ContactAuditSink:
        @staticmethod
        def record(**kwargs: Any) -> None:
            detail = dict(kwargs.get("detail") or {})
            if kwargs.get("company_id") is not None:
                detail.setdefault("company_id", kwargs.get("company_id"))
            emit_audit_event(
                event_type=str(kwargs.get("event_type", "contact_event")),
                outcome=str(kwargs.get("outcome", "success")),
                correlation_id=str(kwargs.get("correlation_id") or uuid4()),
                subject=str(kwargs.get("subject", "public")),
                tenant_id=str(kwargs["tenant_id"]) if kwargs.get("tenant_id") else None,
                detail=detail,
            )

    app.state.contact_repository = contact_repo
    app.include_router(
        build_contact_router(
            repository=contact_repo,
            rate_limiter=rate_limiter,
            audit_sink=_ContactAuditSink(),
            require_session=require_authenticated_session,
        )
    )

    from .user_access_routes import (
        InMemoryUserAccessRepository,
        PostgresUserAccessRepository,
        create_user_access_router,
    )

    user_access_repo = (
        PostgresUserAccessRepository(control_dsn)
        if control_dsn and os.environ.get("ERASYNTECH_ENV", "").lower() in {"preview", "staging", "production"}
        else InMemoryUserAccessRepository()
    )
    def _real_tryton_provisioner(
        *,
        tenant_id: UUID,
        company_id: int,
        tryton_login: str,
        display_name: str,
        password: str,
        group_name: str,
    ) -> int:
        from erasyntech_control.resolution import AuthenticatedPrincipal

        principal = AuthenticatedPrincipal(
            subject=tryton_login, tenant_ids=frozenset({tenant_id})
        )
        db_name = control_plane.resolve_tenant_db(principal, tenant_id)
        pool = tryton._get_pool(db_name)
        from trytond.transaction import Transaction

        with Transaction().start(db_name, 0, readonly=False) as tx:
            try:
                User = pool.get("res.user")
                Group = pool.get("res.group")
                groups = Group.search([("name", "=", group_name)])
                if not groups:
                    raise RuntimeError(f"Required Tryton group not found: {group_name}")
                existing = User.search([("login", "=", tryton_login)])
                if existing:
                    raise ValueError(f"Tryton login already exists: {tryton_login}")
                (user,) = User.create(
                    [
                        {
                            "name": display_name,
                            "login": tryton_login,
                            "password": password,
                            "active": True,
                            "companies": [("add", [company_id])],
                            "company": company_id,
                            "groups": [("add", [groups[0].id])],
                        }
                    ]
                )
                tx.commit()
                return int(user.id)
            except Exception:
                tx.rollback()
                raise

    app.state.user_access_repository = user_access_repo
    app.include_router(
        create_user_access_router(
            repository=user_access_repo,
            sessions=sessions,
            require_authenticated_session=require_authenticated_session,
            tryton_provisioner=_real_tryton_provisioner,
        )
    )

    return app
