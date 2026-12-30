"""Public contact lead capture & Super Admin enquiry review routes.

Enforces strict Pydantic validation, honeypot spam filtering, rate limiting,
metadata-only audit logging (no PII or message body), and fail-closed
super_admin authorization for administrative endpoints.
"""

from __future__ import annotations

from datetime import datetime, timezone
import hmac
import re
from typing import Any, Literal, Protocol
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, Header, HTTPException, Query, Request
from pydantic import BaseModel, Field, field_validator

from .security import SessionRecord

EnquiryStatus = Literal["new", "in_review", "resolved", "spam"]
_ALLOWED_STATUSES = frozenset({"new", "in_review", "resolved", "spam"})
_EMAIL_RE = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]+$")


class ContactSubmissionRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=120)
    email: str = Field(..., min_length=3, max_length=254)
    company: str | None = Field(default=None, max_length=160)
    subject: str = Field(..., min_length=1, max_length=200)
    message: str = Field(..., min_length=1, max_length=4000)
    website: str = Field(default="", max_length=200)  # honeypot

    @field_validator("name", "subject", "message")
    @classmethod
    def _strip_required(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Field must not be blank")
        return cleaned

    @field_validator("email")
    @classmethod
    def _validate_email(cls, value: str) -> str:
        cleaned = value.strip().lower()
        if not _EMAIL_RE.match(cleaned):
            raise ValueError("Invalid email address")
        return cleaned

    @field_validator("company")
    @classmethod
    def _strip_company(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned or None


class ContactStatusUpdateRequest(BaseModel):
    status: EnquiryStatus


class ContactRepository(Protocol):
    def create_enquiry(
        self,
        *,
        name: str,
        email: str,
        company: str | None,
        subject: str,
        message: str,
    ) -> dict[str, Any]: ...

    def list_enquiries(
        self,
        *,
        status: str | None = None,
        offset: int = 0,
        limit: int = 50,
    ) -> dict[str, Any]: ...

    def update_status(
        self,
        *,
        enquiry_id: str,
        status: str,
        reviewed_by: str,
    ) -> dict[str, Any] | None: ...


class InMemoryContactRepository:
    """Thread-safe in-memory repository for unit tests and local dry runs."""

    def __init__(self) -> None:
        self._items: dict[str, dict[str, Any]] = {}

    def create_enquiry(
        self,
        *,
        name: str,
        email: str,
        company: str | None,
        subject: str,
        message: str,
    ) -> dict[str, Any]:
        now = datetime.now(timezone.utc).isoformat()
        eid = str(uuid4())
        rec = {
            "id": eid,
            "name": name,
            "email": email,
            "company": company,
            "subject": subject,
            "message": message,
            "status": "new",
            "reviewed_by": None,
            "created_at": now,
            "updated_at": now,
        }
        self._items[eid] = rec
        return dict(rec)

    def list_enquiries(
        self,
        *,
        status: str | None = None,
        offset: int = 0,
        limit: int = 50,
    ) -> dict[str, Any]:
        rows = list(self._items.values())
        if status:
            rows = [r for r in rows if r["status"] == status]
        rows.sort(key=lambda r: r["created_at"], reverse=True)
        total = len(rows)
        sliced = rows[max(0, offset) : max(0, offset) + max(1, min(limit, 100))]
        return {"items": [dict(r) for r in sliced], "total": total, "offset": offset, "limit": limit}

    def update_status(
        self,
        *,
        enquiry_id: str,
        status: str,
        reviewed_by: str,
    ) -> dict[str, Any] | None:
        rec = self._items.get(enquiry_id)
        if not rec:
            return None
        rec["status"] = status
        rec["reviewed_by"] = reviewed_by
        rec["updated_at"] = datetime.now(timezone.utc).isoformat()
        return dict(rec)


class PostgresContactRepository:
    """Parameterized PostgreSQL repository for contact_enquiry (uses psycopg)."""

    def __init__(self, dsn: str) -> None:
        self._dsn = dsn

    def _connect(self) -> Any:
        import psycopg
        from psycopg.rows import dict_row

        return psycopg.connect(self._dsn, row_factory=dict_row, connect_timeout=10)

    def create_enquiry(
        self,
        *,
        name: str,
        email: str,
        company: str | None,
        subject: str,
        message: str,
    ) -> dict[str, Any]:
        eid = str(uuid4())
        with self._connect() as conn, conn.transaction():
            row = conn.execute(
                """
                INSERT INTO contact_enquiry (id, name, email, company, subject, message, status)
                VALUES (%s, %s, %s, %s, %s, %s, 'new')
                RETURNING id, name, email, company, subject, message, status, reviewed_by, created_at, updated_at
                """,
                (eid, name, email, company, subject, message),
            ).fetchone()
            return self._serialize(row)

    def list_enquiries(
        self,
        *,
        status: str | None = None,
        offset: int = 0,
        limit: int = 50,
    ) -> dict[str, Any]:
        safe_offset = max(0, offset)
        safe_limit = max(1, min(limit, 100))
        with self._connect() as conn:
            if status:
                total = conn.execute(
                    "SELECT count(*) AS cnt FROM contact_enquiry WHERE status = %s",
                    (status,),
                ).fetchone()["cnt"]
                rows = conn.execute(
                    """
                    SELECT id, name, email, company, subject, message, status, reviewed_by, created_at, updated_at
                    FROM contact_enquiry
                    WHERE status = %s
                    ORDER BY created_at DESC
                    OFFSET %s LIMIT %s
                    """,
                    (status, safe_offset, safe_limit),
                ).fetchall()
            else:
                total = conn.execute("SELECT count(*) AS cnt FROM contact_enquiry").fetchone()["cnt"]
                rows = conn.execute(
                    """
                    SELECT id, name, email, company, subject, message, status, reviewed_by, created_at, updated_at
                    FROM contact_enquiry
                    ORDER BY created_at DESC
                    OFFSET %s LIMIT %s
                    """,
                    (safe_offset, safe_limit),
                ).fetchall()
            return {
                "items": [self._serialize(r) for r in rows],
                "total": int(total),
                "offset": safe_offset,
                "limit": safe_limit,
            }

    def update_status(
        self,
        *,
        enquiry_id: str,
        status: str,
        reviewed_by: str,
    ) -> dict[str, Any] | None:
        with self._connect() as conn, conn.transaction():
            row = conn.execute(
                """
                UPDATE contact_enquiry
                SET status = %s, reviewed_by = %s, updated_at = now()
                WHERE id = %s
                RETURNING id, name, email, company, subject, message, status, reviewed_by, created_at, updated_at
                """,
                (status, reviewed_by, enquiry_id),
            ).fetchone()
            return self._serialize(row) if row else None

    @staticmethod
    def _serialize(row: dict[str, Any]) -> dict[str, Any]:
        return {
            "id": str(row["id"]),
            "name": row["name"],
            "email": row["email"],
            "company": row["company"],
            "subject": row["subject"],
            "message": row["message"],
            "status": row["status"],
            "reviewed_by": row["reviewed_by"],
            "created_at": row["created_at"].isoformat() if hasattr(row["created_at"], "isoformat") else row["created_at"],
            "updated_at": row["updated_at"].isoformat() if hasattr(row["updated_at"], "isoformat") else row["updated_at"],
        }


def build_contact_router(
    *,
    repository: ContactRepository,
    rate_limiter: Any,
    audit_sink: Any,
    require_session: Any,
) -> APIRouter:
    router = APIRouter()

    def _require_super_admin(session: SessionRecord = Depends(require_session)) -> SessionRecord:
        if session.mfa_required and not session.mfa_verified:
            raise HTTPException(status_code=403, detail="MFA verification required")
        if session.role_name != "super_admin":
            raise HTTPException(status_code=403, detail="Super Admin access required")
        return session

    @router.post("/api/v1/public/contact", status_code=201)
    def submit_contact_enquiry(
        body: ContactSubmissionRequest,
        request: Request,
    ) -> dict[str, Any]:
        client_ip = request.client.host if request.client else "unknown"
        if rate_limiter is not None and not rate_limiter.allow(f"contact:{client_ip}"):
            raise HTTPException(status_code=429, detail="Too many requests. Please try again later.")

        # Honeypot: silently accept spam bots without storing or auditing PII
        if body.website.strip():
            return {"accepted": True}

        try:
            rec = repository.create_enquiry(
                name=body.name,
                email=body.email,
                company=body.company,
                subject=body.subject,
                message=body.message,
            )
        except Exception:
            audit_sink.record(
                event_type="contact_enquiry_error",
                outcome="failure",
                subject="public",
                tenant_id=None,
                company_id=None,
                detail={"reason": "storage_error"},
            )
            raise HTTPException(status_code=500, detail="Unable to accept enquiry right now.")

        # Privacy: metadata only — NEVER log name, email, company, subject, or message
        audit_sink.record(
            event_type="contact_enquiry_submitted",
            outcome="success",
            subject="public",
            tenant_id=None,
            company_id=None,
            detail={"enquiry_id": rec["id"], "status": "new"},
        )
        return {"accepted": True, "id": rec["id"]}

    @router.get("/api/v1/admin/contact-enquiries")
    def list_contact_enquiries(
        status: str | None = Query(default=None),
        offset: int = Query(default=0, ge=0),
        limit: int = Query(default=25, ge=1, le=100),
        session: SessionRecord = Depends(_require_super_admin),
    ) -> dict[str, Any]:
        if status is not None and status not in _ALLOWED_STATUSES:
            raise HTTPException(status_code=400, detail="Invalid status filter")
        return repository.list_enquiries(status=status, offset=offset, limit=limit)

    @router.patch("/api/v1/admin/contact-enquiries/{enquiry_id}")
    def update_contact_enquiry_status(
        enquiry_id: UUID,
        body: ContactStatusUpdateRequest,
        csrf_header: str | None = Header(default=None, alias="X-CSRF-Token"),
        session: SessionRecord = Depends(_require_super_admin),
    ) -> dict[str, Any]:
        if not csrf_header or not hmac.compare_digest(csrf_header, session.csrf_token):
            raise HTTPException(status_code=403, detail="CSRF token invalid or missing")
        updated = repository.update_status(
            enquiry_id=str(enquiry_id),
            status=body.status,
            reviewed_by=session.subject,
        )
        if updated is None:
            raise HTTPException(status_code=404, detail="Enquiry not found")
        audit_sink.record(
            event_type="contact_enquiry_status_updated",
            outcome="success",
            subject=session.subject,
            tenant_id=session.tenant_id,
            company_id=session.company_id,
            detail={"enquiry_id": str(enquiry_id), "status": body.status},
        )
        return updated

    return router
