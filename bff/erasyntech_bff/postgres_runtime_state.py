"""PostgreSQL-backed runtime state adapters for production BFF (TB-06).

Implements SessionStoreProtocol, RateLimiterProtocol, and MfaRecordStoreProtocol
using the existing Control Plane PostgreSQL ConnectionPool. Raw session tokens
are never persisted (SHA-256 hex digest only); MFA records store secret_ref
only (never plaintext TOTP secrets or recovery codes). Fail-closed on DB errors.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
import hashlib
import json
import logging
import secrets
from typing import Any
from uuid import UUID, uuid4

from .mfa import MfaEnrollmentRecord
from .platform_permissions import PlatformPermission
from .security import Permission, SessionRecord, redact_dict

logger = logging.getLogger("erasyntech.bff.runtime_state")


def hash_session_token(session_id: str) -> str:
    """Return SHA-256 hex digest for storing/looking up a session token safely."""
    return hashlib.sha256(session_id.encode("utf-8")).hexdigest()


def _parse_permissions(values: list[str] | None) -> frozenset[Permission]:
    out: set[Permission] = set()
    for val in values or ():
        try:
            out.add(Permission(val))
        except ValueError:
            continue
    return frozenset(out)


def _parse_platform_permissions(values: list[str] | None) -> frozenset[PlatformPermission]:
    out: set[PlatformPermission] = set()
    for val in values or ():
        try:
            out.add(PlatformPermission(val))
        except ValueError:
            continue
    return frozenset(out)


class PostgresSessionStore:
    """Persistent, hash-keyed SessionStoreProtocol backed by PostgreSQL."""

    def __init__(self, *, pool: Any, ttl_seconds: int = 3600) -> None:
        self._pool = pool
        self._ttl = timedelta(seconds=ttl_seconds)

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
        expires_at = datetime.now(timezone.utc) + self._ttl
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
            expires_at=expires_at,
            revoked=False,
            mfa_required=mfa_required,
            mfa_verified=mfa_verified,
            platform_permissions=platform_permissions,
        )
        self.save(rec)
        return rec

    def get(self, session_id: str | None) -> SessionRecord | None:
        if not session_id:
            return None
        token_hash = hash_session_token(session_id)
        now = datetime.now(timezone.utc)
        try:
            with self._pool.connection() as conn:
                with conn.cursor() as cur:
                    cur.execute(
                        """
                        select
                            subject, display_name, role_name,
                            permissions, platform_permissions,
                            tenant_id, tenant_ids,
                            company_id, allowed_company_ids,
                            tryton_user_id, csrf_token,
                            expires_at, revoked, mfa_required, mfa_verified
                        from bff_session
                        where session_token_hash = %s
                        """,
                        (token_hash,),
                    )
                    row = cur.fetchone()
        except Exception:
            logger.warning("session store lookup failed; failing closed")
            return None
        if not row:
            return None
        if isinstance(row, dict):
            data = row
        else:
            cols = (
                "subject", "display_name", "role_name",
                "permissions", "platform_permissions",
                "tenant_id", "tenant_ids",
                "company_id", "allowed_company_ids",
                "tryton_user_id", "csrf_token",
                "expires_at", "revoked", "mfa_required", "mfa_verified",
            )
            data = dict(zip(cols, row))
        expires_at = data["expires_at"]
        if expires_at.tzinfo is None:
            expires_at = expires_at.replace(tzinfo=timezone.utc)
        if data["revoked"] or expires_at <= now:
            return None
        raw_mfa_required = data.get("mfa_required")
        raw_mfa_verified = data.get("mfa_verified")
        if not isinstance(raw_mfa_required, bool) or not isinstance(
            raw_mfa_verified, bool
        ):
            logger.warning("session record has missing or malformed MFA flags; failing closed")
            return None
        return SessionRecord(
            session_id=session_id,
            subject=data["subject"],
            display_name=data["display_name"],
            role_name=data["role_name"],
            permissions=_parse_permissions(data["permissions"]),
            tenant_id=UUID(str(data["tenant_id"])),
            tenant_ids=frozenset(UUID(str(t)) for t in data["tenant_ids"]),
            company_id=int(data["company_id"]),
            allowed_company_ids=frozenset(int(c) for c in data["allowed_company_ids"]),
            tryton_user_id=int(data["tryton_user_id"]),
            csrf_token=data["csrf_token"],
            expires_at=expires_at,
            revoked=bool(data["revoked"]),
            mfa_required=raw_mfa_required,
            mfa_verified=raw_mfa_verified,
            platform_permissions=_parse_platform_permissions(data["platform_permissions"]),
        )

    def save(self, rec: SessionRecord) -> None:
        token_hash = hash_session_token(rec.session_id)
        with self._pool.connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    insert into bff_session (
                        session_token_hash, subject, display_name, role_name,
                        permissions, platform_permissions,
                        tenant_id, tenant_ids,
                        company_id, allowed_company_ids,
                        tryton_user_id, csrf_token,
                        expires_at, revoked, mfa_required, mfa_verified,
                        updated_at
                    ) values (
                        %s, %s, %s, %s,
                        %s, %s,
                        %s, %s,
                        %s, %s,
                        %s, %s,
                        %s, %s, %s, %s,
                        now()
                    )
                    on conflict (session_token_hash) do update set
                        display_name = excluded.display_name,
                        role_name = excluded.role_name,
                        permissions = excluded.permissions,
                        platform_permissions = excluded.platform_permissions,
                        tenant_id = excluded.tenant_id,
                        tenant_ids = excluded.tenant_ids,
                        company_id = excluded.company_id,
                        allowed_company_ids = excluded.allowed_company_ids,
                        tryton_user_id = excluded.tryton_user_id,
                        csrf_token = excluded.csrf_token,
                        expires_at = excluded.expires_at,
                        revoked = excluded.revoked,
                        mfa_required = excluded.mfa_required,
                        mfa_verified = excluded.mfa_verified,
                        updated_at = now()
                    """,
                    (
                        token_hash,
                        rec.subject,
                        rec.display_name,
                        rec.role_name,
                        sorted(p.value for p in rec.permissions),
                        sorted(p.value for p in rec.platform_permissions),
                        rec.tenant_id,
                        list(rec.tenant_ids),
                        rec.company_id,
                        list(rec.allowed_company_ids),
                        rec.tryton_user_id,
                        rec.csrf_token,
                        rec.expires_at,
                        rec.revoked,
                        rec.mfa_required,
                        rec.mfa_verified,
                    ),
                )
            conn.commit()

    def revoke(self, session_id: str | None) -> None:
        if not session_id:
            return
        token_hash = hash_session_token(session_id)
        with self._pool.connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    update bff_session
                       set revoked = true, updated_at = now()
                     where session_token_hash = %s
                    """,
                    (token_hash,),
                )
            conn.commit()

    def revoke_subject(self, subject: str) -> int:
        target = subject.strip().lower()
        with self._pool.connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    update bff_session
                       set revoked = true, updated_at = now()
                     where lower(subject) = %s and not revoked
                    """,
                    (target,),
                )
                count = cur.rowcount or 0
            conn.commit()
        return int(count)

    def cleanup_expired(self) -> int:
        with self._pool.connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "delete from bff_session where expires_at <= now() or revoked"
                )
                count = cur.rowcount or 0
            conn.commit()
        return int(count)


class PostgresRateLimiter:
    """Atomic, multi-worker sliding-window RateLimiterProtocol backed by PostgreSQL."""

    def __init__(
        self,
        *,
        pool: Any,
        namespace: str = "default",
        max_requests: int = 10,
        window_seconds: int = 60,
    ) -> None:
        self._pool = pool
        self._namespace = namespace.strip()
        self._max = max(1, int(max_requests))
        self._window_seconds = max(1, int(window_seconds))

    def allow(self, key: str) -> bool:
        bucket_key = f"{self._namespace}:{key}"
        cutoff = datetime.now(timezone.utc) - timedelta(seconds=self._window_seconds)
        try:
            with self._pool.connection() as conn:
                with conn.transaction():
                    with conn.cursor() as cur:
                        cur.execute(
                            "select pg_advisory_xact_lock(hashtext(%s))",
                            (bucket_key,),
                        )
                        cur.execute(
                            "delete from bff_rate_limit where bucket_key = %s and hit_at < %s",
                            (bucket_key, cutoff),
                        )
                        cur.execute(
                            "select count(*) from bff_rate_limit where bucket_key = %s",
                            (bucket_key,),
                        )
                        row = cur.fetchone()
                        count = int(row[0] if not isinstance(row, dict) else next(iter(row.values())))
                        if count >= self._max:
                            return False
                        cur.execute(
                            "insert into bff_rate_limit (bucket_key, hit_at) values (%s, now())",
                            (bucket_key,),
                        )
                        return True
        except Exception:
            logger.warning("rate limiter DB check failed; failing closed")
            return False


class PostgresMfaRecordStore:
    """Persistent MfaRecordStoreProtocol backed by PostgreSQL (stores secret_ref only)."""

    def __init__(self, *, pool: Any) -> None:
        self._pool = pool

    def get(self, subject: str) -> MfaEnrollmentRecord | None:
        key = subject.strip().lower()
        try:
            with self._pool.connection() as conn:
                with conn.cursor() as cur:
                    cur.execute(
                        """
                        select subject, secret_ref, enrolled, last_used_step,
                               recovery_salt, recovery_hashes, used_recovery_hashes
                        from bff_mfa_record
                        where subject = %s
                        """,
                        (key,),
                    )
                    row = cur.fetchone()
        except Exception:
            logger.warning("MFA record lookup failed; failing closed")
            return None
        if not row:
            return None
        if isinstance(row, dict):
            data = row
        else:
            cols = (
                "subject", "secret_ref", "enrolled", "last_used_step",
                "recovery_salt", "recovery_hashes", "used_recovery_hashes",
            )
            data = dict(zip(cols, row))
        return MfaEnrollmentRecord(
            subject=data["subject"],
            secret_ref=data["secret_ref"],
            enrolled=bool(data["enrolled"]),
            last_used_step=int(data["last_used_step"]),
            recovery_salt=data["recovery_salt"] or "",
            recovery_hashes=list(data["recovery_hashes"] or ()),
            used_recovery_hashes=set(data["used_recovery_hashes"] or ()),
        )

    def put(self, record: MfaEnrollmentRecord) -> None:
        key = record.subject.strip().lower()
        with self._pool.connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    insert into bff_mfa_record (
                        subject, secret_ref, enrolled, last_used_step,
                        recovery_salt, recovery_hashes, used_recovery_hashes,
                        updated_at
                    ) values (
                        %s, %s, %s, %s, %s, %s, %s, now()
                    )
                    on conflict (subject) do update set
                        secret_ref = excluded.secret_ref,
                        enrolled = excluded.enrolled,
                        last_used_step = excluded.last_used_step,
                        recovery_salt = excluded.recovery_salt,
                        recovery_hashes = excluded.recovery_hashes,
                        used_recovery_hashes = excluded.used_recovery_hashes,
                        updated_at = now()
                    """,
                    (
                        key,
                        record.secret_ref,
                        record.enrolled,
                        record.last_used_step,
                        record.recovery_salt,
                        list(record.recovery_hashes),
                        sorted(record.used_recovery_hashes),
                    ),
                )
            conn.commit()

    def delete(self, subject: str) -> None:
        key = subject.strip().lower()
        with self._pool.connection() as conn:
            with conn.cursor() as cur:
                cur.execute("delete from bff_mfa_record where subject = %s", (key,))
            conn.commit()


class PostgresSecurityAuditSink:
    """Append-only durable security audit event sink backed by PostgreSQL."""

    def __init__(self, *, pool: Any) -> None:
        self._pool = pool

    def record(self, payload: dict[str, Any]) -> None:
        event_id = uuid4()
        raw_tenant = payload.get("tenant_id")
        tenant_uuid = UUID(str(raw_tenant)) if raw_tenant else None
        safe_detail = redact_dict(payload.get("detail") or {})
        with self._pool.connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    insert into security_audit_event (
                        event_id, occurred_at, correlation_id, event_type,
                        outcome, subject, tenant_id, permission, detail
                    ) values (
                        %s, %s, %s, %s, %s, %s, %s, %s, %s::jsonb
                    )
                    """,
                    (
                        event_id,
                        payload.get("timestamp") or datetime.now(timezone.utc).isoformat(),
                        str(payload.get("correlation_id") or ""),
                        str(payload.get("event_type") or ""),
                        str(payload.get("outcome") or ""),
                        payload.get("subject"),
                        tenant_uuid,
                        payload.get("permission"),
                        json.dumps(safe_detail, default=str),
                    ),
                )
            conn.commit()

    def list_events(
        self,
        *,
        tenant_id: UUID | None = None,
        event_type: str | None = None,
        offset: int = 0,
        limit: int = 50,
    ) -> list[dict[str, Any]]:
        safe_limit = max(1, min(int(limit), 200))
        safe_offset = max(0, int(offset))
        clauses: list[str] = []
        params: list[Any] = []
        if tenant_id is not None:
            clauses.append("tenant_id = %s")
            params.append(tenant_id)
        if event_type:
            clauses.append("event_type = %s")
            params.append(event_type.strip())
        where_sql = f"where {' and '.join(clauses)}" if clauses else ""
        params.extend([safe_limit, safe_offset])
        with self._pool.connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    f"""
                    select event_id, occurred_at, correlation_id, event_type,
                           outcome, subject, tenant_id, permission, detail
                    from security_audit_event
                    {where_sql}
                    order by occurred_at desc, event_id desc
                    limit %s offset %s
                    """,
                    tuple(params),
                )
                rows = cur.fetchall()
        cols = (
            "event_id", "occurred_at", "correlation_id", "event_type",
            "outcome", "subject", "tenant_id", "permission", "detail",
        )
        return [r if isinstance(r, dict) else dict(zip(cols, r)) for r in rows]
