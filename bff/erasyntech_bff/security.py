"""Fail-closed security, session management, CSRF, rate limiting, and audit logging.

Mitigates SEC-GAP-02 by enforcing explicit deny-by-default permissions on every
BFF route before delegating to Tryton.
"""

from __future__ import annotations

from collections import defaultdict, deque
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from enum import Enum
import json
import logging
import re
import secrets
import sys
import threading
import time
from typing import Any, Protocol, runtime_checkable
from uuid import UUID, uuid4

from .platform_permissions import PlatformPermission


logger = logging.getLogger("erasyntech.bff.audit")

_SENSITIVE_KEYS = frozenset(
    {
        "password",
        "token",
        "secret",
        "totp_secret",
        "recovery_code",
        "recovery_codes",
        "otp",
        "code",
        "secret_ref",
        "dsn",
        "authorization",
        "cookie",
        "csrf_token",
    }
)


class Permission(str, Enum):
    DASHBOARD_READ = "dashboard:read"
    COMPANY_READ = "company:read"
    PARTY_READ = "party:read"
    PARTY_WRITE = "party:write"
    PRODUCT_READ = "product:read"
    PRODUCT_WRITE = "product:write"
    PRODUCT_CONSUMABLE_CREATE = "product:consumable:create"
    ACCOUNTING_READ = "accounting:read"
    ACCOUNTING_WRITE = "accounting:write"
    INVENTORY_READ = "inventory:read"
    INVENTORY_WRITE = "inventory:write"
    INVENTORY_WAREHOUSE_WRITE = "inventory:warehouse:write"
    INVENTORY_ADJUST_APPROVE = "inventory:adjust:approve"
    INVENTORY_TRANSFER_APPROVE = "inventory:transfer:approve"
    INVENTORY_AUDIT_READ = "inventory:audit:read"
    SUPPLIER_READ = "supplier:read"
    SUPPLIER_WRITE = "supplier:write"
    PROCUREMENT_READ = "procurement:read"
    PROCUREMENT_WRITE = "procurement:write"
    PROCUREMENT_APPROVE = "procurement:approve"
    REPORT_SCHEDULE_MANAGE = "report:schedule:manage"
    ASSET_READ = "asset:read"
    ASSET_WRITE = "asset:write"
    ASSET_ASSIGN_REQUEST = "asset:assign:request"
    ASSET_ASSIGN_APPROVE = "asset:assign:approve"
    ASSET_ASSIGN_EXECUTE = "asset:assign:execute"
    ASSET_MAINT_REQUEST = "asset:maintenance:request"
    ASSET_MAINT_APPROVE = "asset:maintenance:approve"
    ASSET_MAINT_EXECUTE = "asset:maintenance:execute"
    ASSET_REPORT_EXPORT = "asset:report:export"
    ASSET_ATTACH_READ = "asset:attachment:read"
    ASSET_ATTACH_UPLOAD = "asset:attachment:upload"
    ASSET_ATTACH_DELETE = "asset:attachment:delete"
    ASSET_INSPECT = "asset:inspect"
    ASSET_DISPOSE_REQUEST = "asset:dispose:request"
    ASSET_DISPOSE_APPROVE = "asset:dispose:approve"
    STOCK_ADJUST_REQUEST = "stock:adjust:request"
    STOCK_ADJUST_APPROVE = "stock:adjust:approve"
    ACTIVITY_LOG_READ = "activity_log:read"
    REPORT_SCHEDULE = "report:schedule"
    SALE_READ = "sale:read"
    SALE_WRITE = "sale:write"
    PURCHASE_READ = "purchase:read"
    PURCHASE_WRITE = "purchase:write"
    PRODUCTION_READ = "production:read"
    PRODUCTION_WRITE = "production:write"
    PROJECT_READ = "project:read"
    TIMESHEET_READ = "timesheet:read"
    ATTENDANCE_READ = "attendance:read"
    ADMIN_USERS_READ = "admin:users:read"


ROLE_PERMISSIONS: dict[str, frozenset[Permission]] = {
    "super_admin": frozenset(
        {
            Permission.DASHBOARD_READ,
            Permission.COMPANY_READ,
            Permission.ADMIN_USERS_READ,
            Permission.ACTIVITY_LOG_READ,
        }
    ),
    "tenant_admin": frozenset(Permission),
    "platform_operator": frozenset(Permission),
    "erp_operator": frozenset(
        {
            Permission.DASHBOARD_READ,
            Permission.COMPANY_READ,
            Permission.PARTY_READ,
            Permission.PARTY_WRITE,
            Permission.PRODUCT_READ,
            Permission.ACCOUNTING_READ,
            Permission.INVENTORY_READ,
            Permission.ASSET_READ,
            Permission.ASSET_ASSIGN_REQUEST,
            Permission.ASSET_MAINT_REQUEST,
            Permission.ASSET_REPORT_EXPORT,
            Permission.ASSET_ATTACH_READ,
            Permission.ASSET_ATTACH_UPLOAD,
            Permission.SALE_READ,
            Permission.SALE_WRITE,
            Permission.PURCHASE_READ,
            Permission.PRODUCTION_READ,
            Permission.PROJECT_READ,
            Permission.TIMESHEET_READ,
            Permission.ATTENDANCE_READ,
        }
    ),
    "read_only_viewer": frozenset(
        {
            Permission.DASHBOARD_READ,
            Permission.COMPANY_READ,
            Permission.PRODUCT_READ,
            Permission.INVENTORY_READ,
            Permission.ASSET_READ,
            Permission.ASSET_ATTACH_READ,
        }
    ),
    "inqilab_read_only": frozenset(
        {
            Permission.ASSET_READ,
            Permission.INVENTORY_READ,
            Permission.PRODUCT_READ,
            Permission.ASSET_ATTACH_READ,
            Permission.SUPPLIER_READ,
            Permission.PROCUREMENT_READ,
        }
    ),
    "inqilab_manager": frozenset(
        {
            Permission.DASHBOARD_READ,
            Permission.COMPANY_READ,
            Permission.PRODUCT_READ,
            Permission.PRODUCT_CONSUMABLE_CREATE,
            Permission.INVENTORY_READ,
            Permission.INVENTORY_WRITE,
            Permission.INVENTORY_WAREHOUSE_WRITE,
            Permission.INVENTORY_ADJUST_APPROVE,
            Permission.INVENTORY_TRANSFER_APPROVE,
            Permission.INVENTORY_AUDIT_READ,
            Permission.SUPPLIER_READ,
            Permission.SUPPLIER_WRITE,
            Permission.PROCUREMENT_READ,
            Permission.PROCUREMENT_WRITE,
            Permission.PROCUREMENT_APPROVE,
            Permission.REPORT_SCHEDULE_MANAGE,
            Permission.ASSET_READ,
            Permission.ASSET_WRITE,
            Permission.ASSET_ASSIGN_REQUEST,
            Permission.ASSET_ASSIGN_APPROVE,
            Permission.ASSET_ASSIGN_EXECUTE,
            Permission.ASSET_MAINT_REQUEST,
            Permission.ASSET_MAINT_APPROVE,
            Permission.ASSET_MAINT_EXECUTE,
            Permission.ASSET_REPORT_EXPORT,
            Permission.ASSET_ATTACH_READ,
            Permission.ASSET_ATTACH_UPLOAD,
            Permission.ASSET_ATTACH_DELETE,
            Permission.ASSET_INSPECT,
            Permission.ASSET_DISPOSE_REQUEST,
            Permission.ASSET_DISPOSE_APPROVE,
            Permission.STOCK_ADJUST_REQUEST,
            Permission.STOCK_ADJUST_APPROVE,
            Permission.ACTIVITY_LOG_READ,
            Permission.REPORT_SCHEDULE,
        }
    ),
}


@dataclass(slots=True)
class SessionRecord:
    session_id: str
    subject: str
    display_name: str
    role_name: str
    permissions: frozenset[Permission]
    tenant_id: UUID
    tenant_ids: frozenset[UUID]
    company_id: int
    allowed_company_ids: frozenset[int]
    tryton_user_id: int
    csrf_token: str
    expires_at: datetime
    revoked: bool = False
    mfa_required: bool = True
    mfa_verified: bool = False
    platform_permissions: frozenset[PlatformPermission] = frozenset()

    def __post_init__(self) -> None:
        if not isinstance(self.mfa_required, bool) or not isinstance(
            self.mfa_verified, bool
        ):
            raise ValueError("mfa_required and mfa_verified must be strict booleans")


@runtime_checkable
class SessionStoreProtocol(Protocol):
    """Shared-state session store contract (TB-06 multi-worker readiness)."""

    def create(
        self,
        *,
        subject: str,
        display_name: str,
        role_name: str,
        permissions: frozenset[Permission],
        tenant_id: UUID,
        tenant_ids: frozenset[UUID],
        company_id: int,
        allowed_company_ids: frozenset[int],
        tryton_user_id: int,
        mfa_required: bool = True,
        mfa_verified: bool = False,
        platform_permissions: frozenset[PlatformPermission] = frozenset(),
    ) -> SessionRecord: ...

    def get(self, session_id: str | None) -> SessionRecord | None: ...

    def save(self, rec: SessionRecord) -> None: ...

    def save(self, rec: SessionRecord) -> None:
        self._sessions[rec.session_id] = rec

    def revoke(self, session_id: str | None) -> None: ...

    def revoke_subject(self, subject: str) -> int: ...


@runtime_checkable
class RateLimiterProtocol(Protocol):
    """Shared-state sliding-window rate limiter contract (TB-06)."""

    def allow(self, key: str) -> bool: ...


class ServerSessionStore:
    """In-memory server-side session store with expiry and revocation."""

    def __init__(self, ttl_seconds: int = 3600) -> None:
        self._ttl = timedelta(seconds=ttl_seconds)
        self._sessions: dict[str, SessionRecord] = {}

    def create(
        self,
        *,
        subject: str,
        display_name: str,
        role_name: str,
        permissions: frozenset[Permission],
        tenant_id: UUID,
        tenant_ids: frozenset[UUID],
        company_id: int,
        allowed_company_ids: frozenset[int],
        tryton_user_id: int,
        mfa_required: bool = True,
        mfa_verified: bool = False,
        platform_permissions: frozenset[PlatformPermission] = frozenset(),
    ) -> SessionRecord:
        if company_id not in allowed_company_ids:
            raise ValueError("Initial company_id must belong to allowed_company_ids")
        if tenant_id not in tenant_ids:
            raise ValueError("Initial tenant_id must belong to tenant_ids")
        if not isinstance(mfa_required, bool) or not isinstance(mfa_verified, bool):
            raise ValueError("mfa_required and mfa_verified must be strict booleans")
        sid = secrets.token_urlsafe(32)
        csrf = secrets.token_urlsafe(24)
        rec = SessionRecord(
            session_id=sid,
            subject=subject,
            display_name=display_name,
            role_name=role_name,
            permissions=permissions,
            tenant_id=tenant_id,
            tenant_ids=tenant_ids,
            company_id=company_id,
            allowed_company_ids=allowed_company_ids,
            tryton_user_id=tryton_user_id,
            csrf_token=csrf,
            expires_at=datetime.now(timezone.utc) + self._ttl,
            mfa_required=mfa_required,
            mfa_verified=mfa_verified,
            platform_permissions=platform_permissions,
        )
        self._sessions[sid] = rec
        return rec

    def get(self, session_id: str | None) -> SessionRecord | None:
        if not session_id:
            return None
        rec = self._sessions.get(session_id)
        if rec is None or rec.revoked:
            return None
        if rec.expires_at <= datetime.now(timezone.utc):
            rec.revoked = True
            return None
        return rec

    def save(self, rec: SessionRecord) -> None:
        self._sessions[rec.session_id] = rec

    def revoke(self, session_id: str | None) -> None:
        if session_id and session_id in self._sessions:
            self._sessions[session_id].revoked = True

    def revoke_subject(self, subject: str) -> int:
        target = subject.strip().lower()
        count = 0
        for rec in self._sessions.values():
            if rec.subject.lower() == target and not rec.revoked:
                rec.revoked = True
                count += 1
        return count


class SlidingWindowRateLimiter:
    """Simple per-key sliding-window rate limiter for auth endpoints."""

    def __init__(self, max_requests: int = 10, window_seconds: int = 60) -> None:
        self._max = max_requests
        self._window = window_seconds
        self._hits: dict[str, deque[float]] = defaultdict(deque)

    def allow(self, key: str) -> bool:
        now = time.monotonic()
        bucket = self._hits[key]
        while bucket and now - bucket[0] > self._window:
            bucket.popleft()
        if len(bucket) >= self._max:
            return False
        bucket.append(now)
        return True


def redact_dict(data: dict[str, Any]) -> dict[str, Any]:
    return {
        k: ("[REDACTED]" if k.lower() in _SENSITIVE_KEYS else v)
        for k, v in data.items()
    }


_audit_sink: Any | None = None
_audit_guard = threading.local()


def set_audit_sink(sink: Any | None) -> None:
    """Register an optional durable audit sink (None disables DB persistence)."""
    global _audit_sink
    _audit_sink = sink


_SQLSTATE_RE = re.compile(r"^[0-9A-Z]{5}$")
_SQLSTATE_CATEGORIES: dict[str, str] = {
    "42P01": "undefined_table",
    "42703": "undefined_column",
    "42501": "insufficient_privilege",
}
_AUDIT_STDOUT_HANDLER_NAME = "erasyntech_audit_stdout"


def configure_audit_stdout_logging() -> logging.Logger:
    """Idempotently attach a single stdout StreamHandler to the audit logger."""
    logger.setLevel(logging.INFO)
    logger.propagate = False
    if not any(
        getattr(h, "name", None) == _AUDIT_STDOUT_HANDLER_NAME
        for h in logger.handlers
    ):
        handler = logging.StreamHandler(sys.stdout)
        handler.set_name(_AUDIT_STDOUT_HANDLER_NAME)
        handler.setLevel(logging.INFO)
        handler.setFormatter(logging.Formatter("%(message)s"))
        logger.addHandler(handler)
    return logger


def extract_safe_exception_metadata(
    exc: BaseException,
    *,
    max_depth: int = 3,
) -> dict[str, str | None]:
    """Extract allowlisted exception metadata without messages, tracebacks, or secrets.

    Traverses ``__cause__`` / ``__context__`` up to ``max_depth`` hops looking
    for a strictly validated 5-character SQLSTATE code (``^[0-9A-Z]{5}$``).
    Never calls ``str(exc)`` or ``repr(exc)``.
    """
    exception_type = type(exc).__name__
    first_cause = exc.__cause__ if exc.__cause__ is not None else exc.__context__
    cause_type = type(first_cause).__name__ if first_cause is not None else None

    sqlstate: str | None = None
    seen: set[int] = set()
    cur: BaseException | None = exc
    for _ in range(max_depth + 1):
        if cur is None or id(cur) in seen:
            break
        seen.add(id(cur))
        raw_code = getattr(cur, "sqlstate", None)
        if raw_code is None:
            raw_code = getattr(cur, "pgcode", None)
        if isinstance(raw_code, str) and _SQLSTATE_RE.match(raw_code):
            sqlstate = raw_code
            break
        cur = cur.__cause__ if cur.__cause__ is not None else cur.__context__

    if sqlstate is None:
        error_category = "unclassified"
    else:
        error_category = _SQLSTATE_CATEGORIES.get(sqlstate, "other_database_error")

    missing_module: str | None = None
    if isinstance(exc, ImportError):
        raw_mod = getattr(exc, "name", None)
        if isinstance(raw_mod, str) and re.fullmatch(r"[A-Za-z0-9_.]{1,128}", raw_mod):
            missing_module = raw_mod

    top_frame: str | None = None
    tb = exc.__traceback__
    if tb is not None:
        while tb.tb_next is not None:
            tb = tb.tb_next
        import os as _os
        fname = _os.path.basename(tb.tb_frame.f_code.co_filename)
        top_frame = f"{fname}:{tb.tb_lineno}:{tb.tb_frame.f_code.co_name}"

    return {
        "exception_type": exception_type,
        "cause_type": cause_type,
        "sqlstate": sqlstate,
        "error_category": error_category,
        "missing_module": missing_module,
        "top_frame": top_frame,
    }


def emit_audit_event(
    *,
    event_type: str,
    outcome: str,
    correlation_id: str,
    subject: str | None = None,
    tenant_id: str | None = None,
    permission: str | None = None,
    detail: dict[str, Any] | None = None,
    log_level: int = logging.INFO,
) -> dict[str, Any]:
    payload = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "correlation_id": correlation_id,
        "event_type": event_type,
        "outcome": outcome,
        "subject": subject,
        "tenant_id": tenant_id,
        "permission": permission,
        "detail": redact_dict(detail or {}),
    }
    logger.log(log_level, json.dumps(payload, default=str))
    sink = _audit_sink
    if sink is not None and not getattr(_audit_guard, "in_sink", False):
        _audit_guard.in_sink = True
        try:
            sink.record(payload)
        except Exception:
            logger.error(
                "durable security audit persistence failed for correlation_id=%s event_type=%s",
                correlation_id,
                event_type,
            )
        finally:
            _audit_guard.in_sink = False
    return payload
