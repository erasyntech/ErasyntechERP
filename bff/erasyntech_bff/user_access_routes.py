"""Inqilab Manager-Controlled User & Access Management BFF router.

Security invariants:
- Scoped strictly to authenticated session's server-verified (tenant_id, company_id).
  Never trusts client-supplied tenant/company IDs.
- Only approved Inqilab role templates may be assigned (`inqilab_manager`, `inqilab_read_only`).
  Explicitly blocks `super_admin`, `tenant_admin`, `platform_operator`, and `cms_*` roles.
- Permission grants are validated against a strict allowlist and bounded by the caller's
  own `session.permissions` (no privilege escalation).
- Creating a Manager or changing a Manager's role/permissions requires `mfa_verified=True`.
- Self-promotion, self-suspension, and suspending/demoting the last active Manager are denied.
- Never returns passwords, invite token hashes, MFA secrets, or recovery codes.
- Revokes target user sessions on suspend or role/permission changes.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
import hashlib
import hmac
import os
import re
import secrets
import threading
from typing import Any, Literal, Protocol
from uuid import UUID, uuid4

from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from fastapi import APIRouter, Depends, Header, HTTPException, Query, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field, field_validator

from .security import Permission, SessionRecord, SessionStoreProtocol, emit_audit_event


def _is_staging_env() -> bool:
    return os.environ.get("ERASYNTECH_ENV", "").strip().lower() in {"staging", "preview"}


class _InviteAcceptRateLimiter:
    """Thread-safe per-client-IP sliding-window rate limiter for invitation acceptance.

    Uses only ``request.client.host``; does not trust arbitrary forwarded headers.
    """

    def __init__(self, *, max_attempts: int = 10, window_seconds: float = 60.0) -> None:
        self._max_attempts = max_attempts
        self._window_seconds = window_seconds
        self._lock = threading.Lock()
        self._buckets: dict[str, list[float]] = {}

    def check(self, client_key: str) -> None:
        import time

        now = time.monotonic()
        cutoff = now - self._window_seconds
        with self._lock:
            hits = [t for t in self._buckets.get(client_key, []) if t > cutoff]
            if len(hits) >= self._max_attempts:
                self._buckets[client_key] = hits
                raise HTTPException(
                    status_code=429,
                    detail="Too many invitation acceptance attempts. Please try again later.",
                    headers={"Retry-After": str(int(self._window_seconds))},
                )
            hits.append(now)
            self._buckets[client_key] = hits

    def reset(self) -> None:
        with self._lock:
            self._buckets.clear()


_INVITE_ACCEPT_RATE_LIMITER = _InviteAcceptRateLimiter(max_attempts=10, window_seconds=60.0)


class _StagingInviteOutbox:
    """Preview/staging-only AES-256-GCM encrypted one-time invitation outbox.

    Never stores plaintext tokens and never activates outside ERASYNTECH_ENV=staging.
    """

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._entries: dict[tuple[UUID, int, str], tuple[bytes, bytes, datetime]] = {}
        raw_key = os.environ.get("ERASYNTECH_MFA_MASTER_KEY", "").strip()
        if raw_key:
            self._key = hashlib.sha256(f"preview-invite-outbox:{raw_key}".encode("utf-8")).digest()
        else:
            self._key = secrets.token_bytes(32)

    @staticmethod
    def _aad(tenant_id: UUID, company_id: int, email: str) -> bytes:
        return f"{tenant_id}|{company_id}|{email.strip().lower()}".encode("utf-8")

    def store(
        self,
        *,
        tenant_id: UUID,
        company_id: int,
        email: str,
        raw_token: str,
        expires_at: datetime,
    ) -> None:
        if not _is_staging_env():
            return
        norm_email = email.strip().lower()
        nonce = secrets.token_bytes(12)
        ct = AESGCM(self._key).encrypt(
            nonce,
            raw_token.encode("utf-8"),
            self._aad(tenant_id, company_id, norm_email),
        )
        with self._lock:
            self._entries[(tenant_id, company_id, norm_email)] = (nonce, ct, expires_at)

    def retrieve_once(
        self,
        *,
        tenant_id: UUID,
        company_id: int,
        email: str,
    ) -> tuple[str, datetime]:
        if not _is_staging_env():
            raise HTTPException(status_code=404, detail="Not found")
        norm_email = email.strip().lower()
        key = (tenant_id, company_id, norm_email)
        with self._lock:
            entry = self._entries.pop(key, None)
        if entry is None:
            raise HTTPException(status_code=404, detail="No pending preview invitation link")
        nonce, ct, expires_at = entry
        if expires_at <= datetime.now(timezone.utc):
            raise HTTPException(status_code=410, detail="Invitation link has expired")
        plaintext = AESGCM(self._key).decrypt(
            nonce,
            ct,
            self._aad(tenant_id, company_id, norm_email),
        )
        return plaintext.decode("utf-8"), expires_at


_PREVIEW_INVITE_OUTBOX = _StagingInviteOutbox()

AllowedRoleTemplate = Literal["inqilab_manager", "inqilab_read_only"]

ROLE_TEMPLATE_TO_TRYTON_GROUP: dict[str, str] = {
    "inqilab_manager": "Inqilab Asset Manager",
    "inqilab_read_only": "Inqilab Read-Only",
}

ROLE_TEMPLATE_LABELS: dict[str, str] = {
    "inqilab_manager": "Inqilab Manager (Operational + Access Admin)",
    "inqilab_read_only": "Inqilab Staff Viewer (Read-Only)",
}

MODULE_PERMISSION_CATALOG: dict[str, list[str]] = {
    "assets": [
        "asset:read",
        "asset:write",
        "asset:inspect",
        "asset:dispose:request",
        "asset:dispose:approve",
        "asset:attachment:read",
        "asset:attachment:upload",
        "asset:attachment:delete",
    ],
    "assignments": [
        "asset:assign:request",
        "asset:assign:approve",
        "asset:assign:execute",
    ],
    "maintenance": [
        "asset:maintenance:request",
        "asset:maintenance:approve",
        "asset:maintenance:execute",
    ],
    "consumables": [
        "product:read",
        "product:consumable:create",
        "inventory:read",
        "inventory:write",
    ],
    "warehouse": [
        "inventory:warehouse:write",
        "inventory:transfer:approve",
        "stock:adjust:request",
        "stock:adjust:approve",
        "inventory:adjust:approve",
    ],
    "procurement": [
        "supplier:read",
        "supplier:write",
        "procurement:read",
        "procurement:write",
        "procurement:approve",
    ],
    "reports": [
        "asset:report:export",
        "report:schedule",
        "report:schedule:manage",
        "inventory:audit:read",
        "activity_log:read",
    ],
    "access": [
        "inqilab:access:manage",
    ],
}

ALLOWED_PERMISSIONS_SET: frozenset[str] = frozenset(
    perm for perms in MODULE_PERMISSION_CATALOG.values() for perm in perms
)

_EMAIL_RE = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]+$")


def _normalize_email(raw: str) -> str:
    cleaned = raw.strip().lower()
    if not _EMAIL_RE.match(cleaned) or len(cleaned) > 254:
        raise ValueError("Invalid email address")
    return cleaned


def _public_user_dto(row: dict[str, Any]) -> dict[str, Any]:
    """Strip any internal secret/hash columns before returning to callers."""
    return {
        "id": str(row["id"]),
        "email": row["email"],
        "display_name": row["display_name"],
        "tenant_id": str(row["tenant_id"]),
        "company_id": int(row["company_id"]),
        "tryton_login": row["tryton_login"],
        "role_template": row["role_template"],
        "tryton_group": ROLE_TEMPLATE_TO_TRYTON_GROUP.get(row["role_template"], ""),
        "granted_permissions": sorted(set(row.get("granted_permissions") or [])),
        "status": row["status"],
        "created_by": row["created_by"],
        "created_at": row["created_at"].isoformat() if hasattr(row["created_at"], "isoformat") else row["created_at"],
        "updated_at": row["updated_at"].isoformat() if hasattr(row["updated_at"], "isoformat") else row["updated_at"],
    }


class CreateUserAccountRequest(BaseModel):
    email: str = Field(..., min_length=3, max_length=254)
    display_name: str = Field(..., min_length=1, max_length=120)
    tryton_login: str = Field(..., min_length=1, max_length=120)
    role_template: str = Field(..., min_length=1, max_length=64)
    granted_permissions: list[str] = Field(default_factory=list)

    @field_validator("email")
    @classmethod
    def _v_email(cls, value: str) -> str:
        return _normalize_email(value)

    @field_validator("display_name", "tryton_login")
    @classmethod
    def _v_strip(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Field must not be blank")
        return cleaned


class UpdateUserAccessRequest(BaseModel):
    role_template: str | None = Field(default=None, max_length=64)
    granted_permissions: list[str] | None = None


class AcceptInvitationRequest(BaseModel):
    token: str = Field(..., min_length=16, max_length=256)
    password: str = Field(..., min_length=12, max_length=256)


class UserAccessRepository(Protocol):
    def list_users(self, *, tenant_id: UUID, company_id: int) -> list[dict[str, Any]]: ...
    def get_user(self, *, tenant_id: UUID, company_id: int, email: str) -> dict[str, Any] | None: ...
    def count_active_managers(self, *, tenant_id: UUID, company_id: int) -> int: ...
    def create_user(
        self,
        *,
        tenant_id: UUID,
        company_id: int,
        email: str,
        display_name: str,
        tryton_login: str,
        role_template: str,
        granted_permissions: list[str],
        invite_token_hash: str,
        invite_expires_at: datetime,
        created_by: str,
    ) -> dict[str, Any]: ...
    def update_user_access(
        self,
        *,
        tenant_id: UUID,
        company_id: int,
        email: str,
        role_template: str,
        granted_permissions: list[str],
    ) -> dict[str, Any] | None: ...
    def set_user_status(
        self,
        *,
        tenant_id: UUID,
        company_id: int,
        email: str,
        status: str,
    ) -> dict[str, Any] | None: ...
    def record_audit(
        self,
        *,
        tenant_id: UUID,
        company_id: int,
        actor_subject: str,
        target_email: str,
        event_type: str,
        detail: dict[str, Any],
    ) -> None: ...
    def list_audit(self, *, tenant_id: UUID, company_id: int, limit: int = 50) -> list[dict[str, Any]]: ...


class InMemoryUserAccessRepository:
    """In-memory repository for unit tests and non-PG environments."""

    def __init__(self) -> None:
        self._users: dict[tuple[UUID, int, str], dict[str, Any]] = {}
        self._audit: list[dict[str, Any]] = []

    def list_users(self, *, tenant_id: UUID, company_id: int) -> list[dict[str, Any]]:
        rows = [
            dict(r)
            for (tid, cid, _), r in self._users.items()
            if tid == tenant_id and cid == company_id
        ]
        rows.sort(key=lambda r: r["email"])
        return rows

    def get_user(self, *, tenant_id: UUID, company_id: int, email: str) -> dict[str, Any] | None:
        row = self._users.get((tenant_id, company_id, email.strip().lower()))
        return dict(row) if row else None

    def count_active_managers(self, *, tenant_id: UUID, company_id: int) -> int:
        return sum(
            1
            for (tid, cid, _), r in self._users.items()
            if tid == tenant_id
            and cid == company_id
            and r["role_template"] == "inqilab_manager"
            and r["status"] == "active"
        )

    def create_user(
        self,
        *,
        tenant_id: UUID,
        company_id: int,
        email: str,
        display_name: str,
        tryton_login: str,
        role_template: str,
        granted_permissions: list[str],
        invite_token_hash: str,
        invite_expires_at: datetime,
        created_by: str,
    ) -> dict[str, Any]:
        key = (tenant_id, company_id, email.strip().lower())
        if key in self._users:
            raise ValueError("User already exists in this company")
        now = datetime.now(timezone.utc)
        rec = {
            "id": uuid4(),
            "email": key[2],
            "display_name": display_name,
            "tenant_id": tenant_id,
            "company_id": company_id,
            "tryton_login": tryton_login,
            "role_template": role_template,
            "granted_permissions": sorted(set(granted_permissions)),
            "status": "invited",
            "invite_token_hash": invite_token_hash,
            "invite_expires_at": invite_expires_at,
            "created_by": created_by,
            "created_at": now,
            "updated_at": now,
        }
        self._users[key] = rec
        return dict(rec)

    def update_user_access(
        self,
        *,
        tenant_id: UUID,
        company_id: int,
        email: str,
        role_template: str,
        granted_permissions: list[str],
    ) -> dict[str, Any] | None:
        key = (tenant_id, company_id, email.strip().lower())
        rec = self._users.get(key)
        if not rec:
            return None
        rec["role_template"] = role_template
        rec["granted_permissions"] = sorted(set(granted_permissions))
        rec["updated_at"] = datetime.now(timezone.utc)
        return dict(rec)

    def set_user_status(
        self,
        *,
        tenant_id: UUID,
        company_id: int,
        email: str,
        status: str,
    ) -> dict[str, Any] | None:
        key = (tenant_id, company_id, email.strip().lower())
        rec = self._users.get(key)
        if not rec:
            return None
        rec["status"] = status
        rec["updated_at"] = datetime.now(timezone.utc)
        return dict(rec)

    def record_audit(
        self,
        *,
        tenant_id: UUID,
        company_id: int,
        actor_subject: str,
        target_email: str,
        event_type: str,
        detail: dict[str, Any],
    ) -> None:
        self._audit.append(
            {
                "id": str(uuid4()),
                "occurred_at": datetime.now(timezone.utc).isoformat(),
                "tenant_id": str(tenant_id),
                "company_id": company_id,
                "actor_subject": actor_subject,
                "target_email": target_email,
                "event_type": event_type,
                "detail": dict(detail),
            }
        )

    def list_audit(self, *, tenant_id: UUID, company_id: int, limit: int = 50) -> list[dict[str, Any]]:
        rows = [
            r for r in self._audit if r["tenant_id"] == str(tenant_id) and r["company_id"] == company_id
        ]
        rows.reverse()
        return rows[: max(1, min(limit, 200))]

    def get_by_invite_hash(self, invite_token_hash: str) -> dict[str, Any] | None:
        for r in self._users.values():
            if r.get("invite_token_hash") == invite_token_hash:
                return dict(r)
        return None

    def mark_invite_accepted(
        self, *, tenant_id: UUID, company_id: int, email: str
    ) -> dict[str, Any] | None:
        key = (tenant_id, company_id, email.strip().lower())
        rec = self._users.get(key)
        if not rec:
            return None
        rec["status"] = "active"
        rec["invite_token_hash"] = None
        rec["invite_expires_at"] = None
        rec["updated_at"] = datetime.now(timezone.utc)
        return dict(rec)


class PostgresUserAccessRepository:
    """Parameterized PostgreSQL repository for Control Plane migration 011."""

    def __init__(self, dsn: str) -> None:
        self._dsn = dsn

    def _connect(self) -> Any:
        import psycopg
        from psycopg.rows import dict_row

        return psycopg.connect(self._dsn, row_factory=dict_row, connect_timeout=5)

    def list_users(self, *, tenant_id: UUID, company_id: int) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT id, email, display_name, tenant_id, company_id, tryton_login,
                       role_template, granted_permissions, status, created_by,
                       created_at, updated_at
                FROM public.inqilab_user_account
                WHERE tenant_id = %s AND company_id = %s
                ORDER BY email
                """,
                (str(tenant_id), company_id),
            ).fetchall()
            return [dict(r) for r in rows]

    def get_user(self, *, tenant_id: UUID, company_id: int, email: str) -> dict[str, Any] | None:
        with self._connect() as conn:
            row = conn.execute(
                """
                SELECT id, email, display_name, tenant_id, company_id, tryton_login,
                       role_template, granted_permissions, status, invite_token_hash,
                       invite_expires_at, created_by, created_at, updated_at
                FROM public.inqilab_user_account
                WHERE tenant_id = %s AND company_id = %s AND email = %s
                """,
                (str(tenant_id), company_id, email.strip().lower()),
            ).fetchone()
            return dict(row) if row else None

    def count_active_managers(self, *, tenant_id: UUID, company_id: int) -> int:
        with self._connect() as conn:
            row = conn.execute(
                """
                SELECT count(*) AS cnt
                FROM public.inqilab_user_account
                WHERE tenant_id = %s AND company_id = %s
                  AND role_template = 'inqilab_manager' AND status = 'active'
                """,
                (str(tenant_id), company_id),
            ).fetchone()
            return int(row["cnt"]) if row else 0

    def create_user(
        self,
        *,
        tenant_id: UUID,
        company_id: int,
        email: str,
        display_name: str,
        tryton_login: str,
        role_template: str,
        granted_permissions: list[str],
        invite_token_hash: str,
        invite_expires_at: datetime,
        created_by: str,
    ) -> dict[str, Any]:
        import psycopg

        clean_email = email.strip().lower()
        try:
            with self._connect() as conn, conn.transaction():
                row = conn.execute(
                    """
                    INSERT INTO public.inqilab_user_account (
                        id, email, display_name, tenant_id, company_id, tryton_login,
                        role_template, granted_permissions, status,
                        invite_token_hash, invite_expires_at, created_by
                    )
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, 'invited', %s, %s, %s)
                    RETURNING id, email, display_name, tenant_id, company_id, tryton_login,
                              role_template, granted_permissions, status, created_by,
                              created_at, updated_at
                    """,
                    (
                        str(uuid4()),
                        clean_email,
                        display_name,
                        str(tenant_id),
                        company_id,
                        tryton_login,
                        role_template,
                        sorted(set(granted_permissions)),
                        invite_token_hash,
                        invite_expires_at,
                        created_by,
                    ),
                ).fetchone()
                return dict(row)
        except psycopg.errors.UniqueViolation:
            raise ValueError("User already exists in this company") from None

    def update_user_access(
        self,
        *,
        tenant_id: UUID,
        company_id: int,
        email: str,
        role_template: str,
        granted_permissions: list[str],
    ) -> dict[str, Any] | None:
        with self._connect() as conn, conn.transaction():
            row = conn.execute(
                """
                UPDATE public.inqilab_user_account
                SET role_template = %s, granted_permissions = %s, updated_at = now()
                WHERE tenant_id = %s AND company_id = %s AND email = %s
                RETURNING id, email, display_name, tenant_id, company_id, tryton_login,
                          role_template, granted_permissions, status, created_by,
                          created_at, updated_at
                """,
                (
                    role_template,
                    sorted(set(granted_permissions)),
                    str(tenant_id),
                    company_id,
                    email.strip().lower(),
                ),
            ).fetchone()
            return dict(row) if row else None

    def set_user_status(
        self,
        *,
        tenant_id: UUID,
        company_id: int,
        email: str,
        status: str,
    ) -> dict[str, Any] | None:
        with self._connect() as conn, conn.transaction():
            row = conn.execute(
                """
                UPDATE public.inqilab_user_account
                SET status = %s, updated_at = now()
                WHERE tenant_id = %s AND company_id = %s AND email = %s
                RETURNING id, email, display_name, tenant_id, company_id, tryton_login,
                          role_template, granted_permissions, status, created_by,
                          created_at, updated_at
                """,
                (status, str(tenant_id), company_id, email.strip().lower()),
            ).fetchone()
            return dict(row) if row else None

    def get_by_invite_hash(self, invite_token_hash: str) -> dict[str, Any] | None:
        with self._connect() as conn:
            row = conn.execute(
                """
                SELECT id, email, display_name, tenant_id, company_id, tryton_login,
                       role_template, granted_permissions, status,
                       invite_token_hash, invite_expires_at, created_by,
                       created_at, updated_at
                FROM public.inqilab_user_account
                WHERE invite_token_hash = %s
                """,
                (invite_token_hash,),
            ).fetchone()
            return dict(row) if row else None

    def mark_invite_accepted(
        self, *, tenant_id: UUID, company_id: int, email: str
    ) -> dict[str, Any] | None:
        with self._connect() as conn, conn.transaction():
            row = conn.execute(
                """
                UPDATE public.inqilab_user_account
                SET status = 'active', invite_token_hash = NULL,
                    invite_expires_at = NULL, updated_at = now()
                WHERE tenant_id = %s AND company_id = %s AND email = %s
                RETURNING id, email, display_name, tenant_id, company_id, tryton_login,
                          role_template, granted_permissions, status, created_by,
                          created_at, updated_at
                """,
                (str(tenant_id), company_id, email.strip().lower()),
            ).fetchone()
            return dict(row) if row else None

    def record_audit(
        self,
        *,
        tenant_id: UUID,
        company_id: int,
        actor_subject: str,
        target_email: str,
        event_type: str,
        detail: dict[str, Any],
    ) -> None:
        from psycopg.types.json import Jsonb

        with self._connect() as conn, conn.transaction():
            conn.execute(
                """
                INSERT INTO public.inqilab_user_access_audit
                    (id, tenant_id, company_id, actor_subject, target_email, event_type, detail_json)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
                """,
                (
                    str(uuid4()),
                    str(tenant_id),
                    company_id,
                    actor_subject,
                    target_email,
                    event_type,
                    Jsonb(detail),
                ),
            )

    def list_audit(self, *, tenant_id: UUID, company_id: int, limit: int = 50) -> list[dict[str, Any]]:
        safe_limit = max(1, min(limit, 200))
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT id, occurred_at, tenant_id, company_id, actor_subject,
                       target_email, event_type, detail_json AS detail
                FROM public.inqilab_user_access_audit
                WHERE tenant_id = %s AND company_id = %s
                ORDER BY occurred_at DESC
                LIMIT %s
                """,
                (str(tenant_id), company_id, safe_limit),
            ).fetchall()
            out: list[dict[str, Any]] = []
            for r in rows:
                d = dict(r)
                d["id"] = str(d["id"])
                d["tenant_id"] = str(d["tenant_id"])
                d["occurred_at"] = (
                    d["occurred_at"].isoformat()
                    if hasattr(d["occurred_at"], "isoformat")
                    else d["occurred_at"]
                )
                out.append(d)
            return out


def create_user_access_router(
    *,
    repository: UserAccessRepository,
    sessions: SessionStoreProtocol,
    require_authenticated_session: Any,
    tryton_provisioner: Any | None = None,
) -> APIRouter:
    router = APIRouter(prefix="/api/v1/inqilab/access")

    def _require_manager(
        session: SessionRecord = Depends(require_authenticated_session),
    ) -> SessionRecord:
        if Permission.USER_ACCESS_MANAGE not in session.permissions:
            raise HTTPException(
                status_code=403,
                detail="Missing required permission: inqilab:access:manage",
            )
        return session

    def _require_csrf(session: SessionRecord, csrf_header: str | None) -> None:
        if not csrf_header or not hmac.compare_digest(csrf_header, session.csrf_token):
            raise HTTPException(status_code=403, detail="CSRF token invalid or missing")

    def _validate_role(role_template: str) -> str:
        role = role_template.strip().lower()
        if role not in ROLE_TEMPLATE_TO_TRYTON_GROUP:
            raise HTTPException(
                status_code=403,
                detail="Only approved Inqilab role templates may be assigned",
            )
        return role

    def _validate_permissions(session: SessionRecord, requested: list[str]) -> list[str]:
        caller_perms = {p.value for p in session.permissions}
        cleaned: list[str] = []
        for perm in requested:
            p = perm.strip()
            if p not in ALLOWED_PERMISSIONS_SET:
                raise HTTPException(status_code=403, detail=f"Disallowed permission: {p}")
            if p not in caller_perms:
                raise HTTPException(
                    status_code=403,
                    detail=f"Cannot grant permission outside caller authority: {p}",
                )
            if p not in cleaned:
                cleaned.append(p)
        return sorted(cleaned)

    def _require_mfa_step_up(session: SessionRecord) -> None:
        if session.mfa_required and not session.mfa_verified:
            raise HTTPException(
                status_code=403,
                detail="Recent MFA verification required for privileged access changes",
            )

    @router.get("/meta")
    def get_access_meta(session: SessionRecord = Depends(_require_manager)) -> dict[str, Any]:
        caller_perms = {p.value for p in session.permissions}
        filtered_catalog = {
            mod: [p for p in perms if p in caller_perms]
            for mod, perms in MODULE_PERMISSION_CATALOG.items()
        }
        return {
            "role_templates": [
                {
                    "id": role_id,
                    "label": ROLE_TEMPLATE_LABELS[role_id],
                    "tryton_group": group_name,
                    "requires_mfa_step_up": role_id == "inqilab_manager",
                }
                for role_id, group_name in ROLE_TEMPLATE_TO_TRYTON_GROUP.items()
            ],
            "module_permissions": filtered_catalog,
        }

    @router.get("/users")
    def list_users(session: SessionRecord = Depends(_require_manager)) -> dict[str, Any]:
        items = repository.list_users(tenant_id=session.tenant_id, company_id=session.company_id)
        return {"items": [_public_user_dto(r) for r in items], "total": len(items)}

    @router.post("/users", status_code=201)
    def create_user(
        body: CreateUserAccountRequest,
        request: Request,
        csrf_header: str | None = Header(default=None, alias="X-CSRF-Token"),
        session: SessionRecord = Depends(_require_manager),
    ) -> dict[str, Any]:
        _require_csrf(session, csrf_header)
        role = _validate_role(body.role_template)
        if role == "inqilab_manager":
            _require_mfa_step_up(session)
        perms = _validate_permissions(session, body.granted_permissions)

        raw_invite = secrets.token_urlsafe(32)
        invite_hash = hashlib.sha256(raw_invite.encode("utf-8")).hexdigest()
        expires_at = datetime.now(timezone.utc) + timedelta(hours=24)

        try:
            created = repository.create_user(
                tenant_id=session.tenant_id,
                company_id=session.company_id,
                email=body.email,
                display_name=body.display_name,
                tryton_login=body.tryton_login,
                role_template=role,
                granted_permissions=perms,
                invite_token_hash=invite_hash,
                invite_expires_at=expires_at,
                created_by=session.subject,
            )
        except ValueError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from None

        if _is_staging_env():
            _PREVIEW_INVITE_OUTBOX.store(
                tenant_id=session.tenant_id,
                company_id=session.company_id,
                email=body.email,
                raw_token=raw_invite,
                expires_at=expires_at,
            )

        event_type = "inqilab_manager_created" if role == "inqilab_manager" else "inqilab_user_created"
        repository.record_audit(
            tenant_id=session.tenant_id,
            company_id=session.company_id,
            actor_subject=session.subject,
            target_email=body.email,
            event_type=event_type,
            detail={"role_template": role, "permission_count": len(perms)},
        )
        emit_audit_event(
            event_type=event_type,
            outcome="allow",
            correlation_id=getattr(request.state, "correlation_id", str(uuid4())),
            subject=session.subject,
            tenant_id=str(session.tenant_id),
            detail={"target_email": body.email, "role_template": role},
        )
        # Never expose passwords or invite hashes in response
        return _public_user_dto(created)

    @router.patch("/users/{email}")
    def update_user_access(
        email: str,
        body: UpdateUserAccessRequest,
        request: Request,
        csrf_header: str | None = Header(default=None, alias="X-CSRF-Token"),
        session: SessionRecord = Depends(_require_manager),
    ) -> dict[str, Any]:
        _require_csrf(session, csrf_header)
        target_email = email.strip().lower()
        existing = repository.get_user(
            tenant_id=session.tenant_id,
            company_id=session.company_id,
            email=target_email,
        )
        if existing is None:
            raise HTTPException(status_code=404, detail="User not found")

        new_role = (
            _validate_role(body.role_template)
            if body.role_template is not None
            else existing["role_template"]
        )
        new_perms = (
            _validate_permissions(session, body.granted_permissions)
            if body.granted_permissions is not None
            else list(existing.get("granted_permissions") or [])
        )

        # Self-promotion / self-privilege changes blocked
        if target_email == session.subject.lower() and new_role != existing["role_template"]:
            raise HTTPException(status_code=403, detail="Cannot change your own role template")

        if existing["role_template"] == "inqilab_manager" or new_role == "inqilab_manager":
            _require_mfa_step_up(session)

        # Protect the final active Manager
        if (
            existing["role_template"] == "inqilab_manager"
            and existing["status"] == "active"
            and new_role != "inqilab_manager"
            and repository.count_active_managers(
                tenant_id=session.tenant_id, company_id=session.company_id
            )
            <= 1
        ):
            raise HTTPException(
                status_code=409,
                detail="Cannot demote the final active Inqilab Manager",
            )

        updated = repository.update_user_access(
            tenant_id=session.tenant_id,
            company_id=session.company_id,
            email=target_email,
            role_template=new_role,
            granted_permissions=new_perms,
        )
        assert updated is not None
        sessions.revoke_subject(target_email)

        repository.record_audit(
            tenant_id=session.tenant_id,
            company_id=session.company_id,
            actor_subject=session.subject,
            target_email=target_email,
            event_type="inqilab_user_access_updated",
            detail={
                "from_role": existing["role_template"],
                "to_role": new_role,
                "permission_count": len(new_perms),
            },
        )
        emit_audit_event(
            event_type="inqilab_user_access_updated",
            outcome="allow",
            correlation_id=getattr(request.state, "correlation_id", str(uuid4())),
            subject=session.subject,
            tenant_id=str(session.tenant_id),
            detail={"target_email": target_email, "to_role": new_role},
        )
        return _public_user_dto(updated)

    @router.post("/users/{email}/suspend")
    def suspend_user(
        email: str,
        request: Request,
        csrf_header: str | None = Header(default=None, alias="X-CSRF-Token"),
        session: SessionRecord = Depends(_require_manager),
    ) -> dict[str, Any]:
        _require_csrf(session, csrf_header)
        target_email = email.strip().lower()
        if target_email == session.subject.lower():
            raise HTTPException(status_code=403, detail="Cannot suspend your own account")

        existing = repository.get_user(
            tenant_id=session.tenant_id,
            company_id=session.company_id,
            email=target_email,
        )
        if existing is None:
            raise HTTPException(status_code=404, detail="User not found")
        if existing["role_template"] == "inqilab_manager":
            _require_mfa_step_up(session)
            if (
                existing["status"] == "active"
                and repository.count_active_managers(
                    tenant_id=session.tenant_id, company_id=session.company_id
                )
                <= 1
            ):
                raise HTTPException(
                    status_code=409,
                    detail="Cannot suspend the final active Inqilab Manager",
                )

        updated = repository.set_user_status(
            tenant_id=session.tenant_id,
            company_id=session.company_id,
            email=target_email,
            status="suspended",
        )
        assert updated is not None
        sessions.revoke_subject(target_email)

        repository.record_audit(
            tenant_id=session.tenant_id,
            company_id=session.company_id,
            actor_subject=session.subject,
            target_email=target_email,
            event_type="inqilab_user_suspended",
            detail={"previous_status": existing["status"]},
        )
        emit_audit_event(
            event_type="inqilab_user_suspended",
            outcome="allow",
            correlation_id=getattr(request.state, "correlation_id", str(uuid4())),
            subject=session.subject,
            tenant_id=str(session.tenant_id),
            detail={"target_email": target_email},
        )
        return _public_user_dto(updated)

    @router.post("/users/{email}/reactivate")
    def reactivate_user(
        email: str,
        request: Request,
        csrf_header: str | None = Header(default=None, alias="X-CSRF-Token"),
        session: SessionRecord = Depends(_require_manager),
    ) -> dict[str, Any]:
        _require_csrf(session, csrf_header)
        target_email = email.strip().lower()
        existing = repository.get_user(
            tenant_id=session.tenant_id,
            company_id=session.company_id,
            email=target_email,
        )
        if existing is None:
            raise HTTPException(status_code=404, detail="User not found")
        if existing["role_template"] == "inqilab_manager":
            _require_mfa_step_up(session)

        updated = repository.set_user_status(
            tenant_id=session.tenant_id,
            company_id=session.company_id,
            email=target_email,
            status="active",
        )
        assert updated is not None
        repository.record_audit(
            tenant_id=session.tenant_id,
            company_id=session.company_id,
            actor_subject=session.subject,
            target_email=target_email,
            event_type="inqilab_user_reactivated",
            detail={"previous_status": existing["status"]},
        )
        emit_audit_event(
            event_type="inqilab_user_reactivated",
            outcome="allow",
            correlation_id=getattr(request.state, "correlation_id", str(uuid4())),
            subject=session.subject,
            tenant_id=str(session.tenant_id),
            detail={"target_email": target_email},
        )
        return _public_user_dto(updated)

    @router.post("/invitations/{email}/preview-link")
    def retrieve_preview_invite_link(
        email: str,
        request: Request,
        csrf_header: str | None = Header(default=None, alias="X-CSRF-Token"),
        session: SessionRecord = Depends(_require_manager),
    ) -> JSONResponse:
        """Preview/staging-only, MFA-protected one-time invitation link retrieval.

        Strictly returns 404 outside ERASYNTECH_ENV=staging. Never logs the token.
        """
        if not _is_staging_env():
            raise HTTPException(status_code=404, detail="Not found")
        _require_csrf(session, csrf_header)
        _require_mfa_step_up(session)
        target_email = email.strip().lower()
        existing = repository.get_user(
            tenant_id=session.tenant_id,
            company_id=session.company_id,
            email=target_email,
        )
        if existing is None or existing.get("status") != "invited":
            raise HTTPException(status_code=404, detail="No pending preview invitation link")
        raw_token, expires_at = _PREVIEW_INVITE_OUTBOX.retrieve_once(
            tenant_id=session.tenant_id,
            company_id=session.company_id,
            email=target_email,
        )
        repository.record_audit(
            tenant_id=session.tenant_id,
            company_id=session.company_id,
            actor_subject=session.subject,
            target_email=target_email,
            event_type="inqilab_preview_invite_link_retrieved",
            detail={"one_time": True},
        )
        emit_audit_event(
            event_type="inqilab_preview_invite_link_retrieved",
            outcome="allow",
            correlation_id=getattr(request.state, "correlation_id", str(uuid4())),
            subject=session.subject,
            tenant_id=str(session.tenant_id),
            detail={"target_email": target_email, "one_time": True},
        )
        return JSONResponse(
            content={
                "accept_url": f"/invite/accept#token={raw_token}",
                "expires_at": expires_at.isoformat(),
            },
            headers={"Cache-Control": "no-store"},
        )

    @router.post("/invitations/accept")
    def accept_invitation(
        body: AcceptInvitationRequest,
        request: Request,
    ) -> dict[str, Any]:
        """Complete single-use invitation acceptance & activate account without exposing secrets."""
        client_ip = request.client.host if request.client and request.client.host else "unknown"
        _INVITE_ACCEPT_RATE_LIMITER.check(client_ip)
        token_hash = hashlib.sha256(body.token.encode("utf-8")).hexdigest()
        rec = repository.get_by_invite_hash(token_hash)
        if rec is None:
            raise HTTPException(status_code=404, detail="Invalid or already-used invitation token")
        if rec["status"] != "invited":
            raise HTTPException(status_code=410, detail="Invitation is no longer active")
        expires_at = rec.get("invite_expires_at")
        if expires_at is not None:
            if expires_at.tzinfo is None:
                expires_at = expires_at.replace(tzinfo=timezone.utc)
            if expires_at <= datetime.now(timezone.utc):
                raise HTTPException(status_code=410, detail="Invitation token has expired")

        tenant_uuid = (
            rec["tenant_id"]
            if isinstance(rec["tenant_id"], UUID)
            else UUID(str(rec["tenant_id"]))
        )
        company_id = int(rec["company_id"])
        group_name = ROLE_TEMPLATE_TO_TRYTON_GROUP[rec["role_template"]]

        # Provision Tryton res.user + password hash BEFORE consuming invitation
        # so any failure leaves the invitation unconsumed (atomic compensation).
        if tryton_provisioner is not None:
            try:
                tryton_provisioner(
                    tenant_id=tenant_uuid,
                    company_id=company_id,
                    tryton_login=rec["tryton_login"],
                    display_name=rec["display_name"],
                    password=body.password,
                    group_name=group_name,
                )
            except Exception:
                emit_audit_event(
                    event_type="inqilab_user_provision_failed",
                    outcome="error",
                    correlation_id=getattr(request.state, "correlation_id", str(uuid4())),
                    subject=rec["email"],
                    tenant_id=str(tenant_uuid),
                    detail={"role_template": rec["role_template"]},
                )
                raise HTTPException(
                    status_code=502,
                    detail="Unable to provision user account in Tryton",
                ) from None

        updated = repository.mark_invite_accepted(
            tenant_id=tenant_uuid,
            company_id=company_id,
            email=rec["email"],
        )
        assert updated is not None
        repository.record_audit(
            tenant_id=rec["tenant_id"] if isinstance(rec["tenant_id"], UUID) else UUID(str(rec["tenant_id"])),
            company_id=int(rec["company_id"]),
            actor_subject=rec["email"],
            target_email=rec["email"],
            event_type="inqilab_user_invite_accepted",
            detail={"role_template": rec["role_template"]},
        )
        emit_audit_event(
            event_type="inqilab_user_invite_accepted",
            outcome="allow",
            correlation_id=getattr(request.state, "correlation_id", str(uuid4())),
            subject=rec["email"],
            tenant_id=str(rec["tenant_id"]),
            detail={"role_template": rec["role_template"]},
        )
        return _public_user_dto(updated)

    @router.get("/audit")
    def list_audit(
        limit: int = Query(default=50, ge=1, le=200),
        session: SessionRecord = Depends(_require_manager),
    ) -> dict[str, Any]:
        items = repository.list_audit(
            tenant_id=session.tenant_id,
            company_id=session.company_id,
            limit=limit,
        )
        return {"items": items, "total": len(items)}

    return router
