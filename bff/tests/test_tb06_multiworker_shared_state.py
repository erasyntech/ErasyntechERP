"""TB-06 Local Multi-Worker Shared Session, MFA, and Rate-Limit State Tests."""

from __future__ import annotations

from collections import defaultdict, deque
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from pathlib import Path
import secrets
import sys
import time
from uuid import UUID

from fastapi.testclient import TestClient
import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
PLATFORM_ROOT = REPO_ROOT / "platform"

from erasyntech_control.secrets import FileSecretStore  # noqa: E402

from erasyntech_bff.app import create_bff_app  # noqa: E402
from erasyntech_bff.mfa import (  # noqa: E402
    MfaEnrollmentRecord,
    MfaError,
    MfaService,
    compute_totp,
)
from erasyntech_bff.security import (  # noqa: E402
    Permission,
    SessionRecord,
)
from bff.tests.test_phase7_closure_security import (  # noqa: E402
    _FakeControlPlane,
    _FakeTryton,
)


class _SharedTestSessionStore:
    """Simulates a shared external store (copies records on get/save to avoid shared-ref illusions)."""

    def __init__(self, ttl_seconds: int = 3600) -> None:
        self._ttl = timedelta(seconds=ttl_seconds)
        self._rows: dict[str, SessionRecord] = {}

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
        platform_permissions: frozenset = frozenset(),
    ) -> SessionRecord:
        rec = SessionRecord(
            session_id=secrets.token_urlsafe(32),
            subject=subject,
            display_name=display_name,
            role_name=role_name,
            permissions=permissions,
            tenant_id=tenant_id,
            tenant_ids=tenant_ids,
            company_id=company_id,
            allowed_company_ids=allowed_company_ids,
            tryton_user_id=tryton_user_id,
            csrf_token=secrets.token_urlsafe(24),
            expires_at=datetime.now(timezone.utc) + self._ttl,
            mfa_required=mfa_required,
            mfa_verified=mfa_verified,
            platform_permissions=platform_permissions,
        )
        self._rows[rec.session_id] = replace(rec)
        return replace(rec)

    def get(self, session_id: str | None) -> SessionRecord | None:
        if not session_id:
            return None
        rec = self._rows.get(session_id)
        if rec is None or rec.revoked or rec.expires_at <= datetime.now(timezone.utc):
            return None
        return replace(rec)

    def save(self, rec: SessionRecord) -> None:
        self._rows[rec.session_id] = replace(rec)

    def revoke(self, session_id: str | None) -> None:
        if session_id and session_id in self._rows:
            self._rows[session_id] = replace(self._rows[session_id], revoked=True)

    def revoke_subject(self, subject: str) -> int:
        target = subject.strip().lower()
        count = 0
        for sid, rec in list(self._rows.items()):
            if rec.subject.lower() == target and not rec.revoked:
                self._rows[sid] = replace(rec, revoked=True)
                count += 1
        return count


class _SharedTestMfaRecordStore:
    def __init__(self) -> None:
        self._rows: dict[str, MfaEnrollmentRecord] = {}

    def get(self, subject: str) -> MfaEnrollmentRecord | None:
        rec = self._rows.get(subject.lower())
        return replace(rec, recovery_hashes=list(rec.recovery_hashes), used_recovery_hashes=set(rec.used_recovery_hashes)) if rec else None

    def put(self, record: MfaEnrollmentRecord) -> None:
        self._rows[record.subject.lower()] = replace(
            record,
            recovery_hashes=list(record.recovery_hashes),
            used_recovery_hashes=set(record.used_recovery_hashes),
        )

    def delete(self, subject: str) -> None:
        self._rows.pop(subject.lower(), None)


class _SharedTestRateLimiter:
    def __init__(self, max_requests: int = 3, window_seconds: int = 60) -> None:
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


class _Tb06ControlPlane(_FakeControlPlane):
    """Extends _FakeControlPlane with a separate super_admin and metadata lookup."""

    def authenticate_account(
        self, email: str, password: str
    ) -> tuple[str, str, str, frozenset[UUID], UUID, int, frozenset[int]]:
        if password == "Secret#123" and email.strip().lower() == "superadmin@erasyntech.test":
            return (
                "superadmin@erasyntech.test",
                "Super Admin",
                "super_admin",
                frozenset({self.tenant_a, self.tenant_b, self.tenant_inactive}),
                self.tenant_a,
                99,
                frozenset({1}),
            )
        return super().authenticate_account(email, password)

    def get_account_metadata(
        self, email: str
    ) -> tuple[str, str, frozenset[UUID], UUID] | None:
        key = email.strip().lower()
        if key == "admin@erasyntech.test":
            return (
                key,
                "platform_operator",
                frozenset({self.tenant_a, self.tenant_b, self.tenant_inactive}),
                self.tenant_a,
            )
        if key == "superadmin@erasyntech.test":
            return (
                key,
                "super_admin",
                frozenset({self.tenant_a, self.tenant_b, self.tenant_inactive}),
                self.tenant_a,
            )
        if key == "viewer@erasyntech.test":
            return (
                key,
                "read_only_viewer",
                frozenset({self.tenant_a, self.tenant_b}),
                self.tenant_a,
            )
        return None


def test_tb06_shared_session_mfa_tenant_and_rate_limit_across_two_workers(tmp_path: Path) -> None:
    cp = _Tb06ControlPlane()
    shared_sessions = _SharedTestSessionStore()
    shared_mfa_records = _SharedTestMfaRecordStore()
    shared_login_limiter = _SharedTestRateLimiter(max_requests=4, window_seconds=60)
    shared_mfa_limiter = _SharedTestRateLimiter(max_requests=10, window_seconds=60)
    secret_store = FileSecretStore(tmp_path / "mfa_secrets")

    app_1 = create_bff_app(
        control_plane=cp,
        tryton=_FakeTryton(),  # type: ignore[arg-type]
        mfa_service=MfaService(secret_store=secret_store, record_store=shared_mfa_records),
        session_store=shared_sessions,
        rate_limiter=shared_login_limiter,
        mfa_rate_limiter=shared_mfa_limiter,
    )
    app_2 = create_bff_app(
        control_plane=cp,
        tryton=_FakeTryton(),  # type: ignore[arg-type]
        mfa_service=MfaService(secret_store=secret_store, record_store=shared_mfa_records),
        session_store=shared_sessions,
        rate_limiter=shared_login_limiter,
        mfa_rate_limiter=shared_mfa_limiter,
    )
    worker_1 = TestClient(app_1)
    worker_2 = TestClient(app_2)

    # 1. Login on Worker 1, enroll MFA on Worker 1, confirm MFA on Worker 2 (rotates session & CSRF)
    login_r = worker_1.post(
        "/api/v1/auth/login",
        json={"email": "admin@erasyntech.test", "password": "Secret#123"},
    )
    assert login_r.status_code == 200
    pre_mfa_sid = worker_1.cookies.get("erasyntech_session")
    pre_mfa_csrf = login_r.json()["csrf_token"]
    worker_2.cookies.update(worker_1.cookies)

    enroll_r = worker_1.post(
        "/api/v1/auth/mfa/enroll", headers={"X-CSRF-Token": pre_mfa_csrf}
    )
    assert enroll_r.status_code == 200
    code = compute_totp(enroll_r.json()["secret"], counter=int(time.time() // 30))

    confirm_r = worker_2.post(
        "/api/v1/auth/mfa/enroll/confirm",
        json={"code": code},
        headers={"X-CSRF-Token": pre_mfa_csrf},
    )
    assert confirm_r.status_code == 200
    csrf = confirm_r.json()["csrf_token"]
    post_mfa_sid = worker_2.cookies.get("erasyntech_session")
    assert post_mfa_sid != pre_mfa_sid
    assert csrf != pre_mfa_csrf

    # Pre-MFA session is immediately revoked on Worker 1 (session fixation prevented)
    assert worker_1.get("/api/v1/auth/me").status_code == 401

    # Sync rotated cookie to Worker 1 -> observes mfa_verified=True on /api/v1/auth/me
    worker_1.cookies.set("erasyntech_session", post_mfa_sid)
    worker_1.cookies.set("erasyntech_csrf", csrf)
    me_w1 = worker_1.get("/api/v1/auth/me")
    assert me_w1.status_code == 200
    assert me_w1.json()["mfa"]["verified"] is True

    # 2. Switch tenant on Worker 1 -> Worker 2 observes new tenant_b context
    sw_r = worker_1.post(
        "/api/v1/context/tenant",
        json={"tenant_id": str(cp.tenant_b)},
        headers={"X-CSRF-Token": csrf},
    )
    assert sw_r.status_code == 200
    me_w2 = worker_2.get("/api/v1/auth/me")
    assert me_w2.status_code == 200
    assert me_w2.json()["context"]["tenant_id"] == str(cp.tenant_b)

    # 3. Self-reset is forbidden (403); separate verified super_admin reset on Worker 1 revokes Worker 2 session
    self_reset_r = worker_1.post(
        "/api/v1/auth/mfa/reset",
        json={"target_subject": "admin@erasyntech.test"},
        headers={"X-CSRF-Token": csrf},
    )
    assert self_reset_r.status_code == 403
    assert worker_2.get("/api/v1/auth/me").status_code == 200

    super_w1 = TestClient(app_1)
    sa_login = super_w1.post(
        "/api/v1/auth/login",
        json={"email": "superadmin@erasyntech.test", "password": "Secret#123"},
    )
    assert sa_login.status_code == 200
    sa_csrf = sa_login.json()["csrf_token"]
    sa_enroll = super_w1.post("/api/v1/auth/mfa/enroll", headers={"X-CSRF-Token": sa_csrf})
    assert sa_enroll.status_code == 200
    sa_code = compute_totp(sa_enroll.json()["secret"], counter=int(time.time() // 30))
    sa_confirm = super_w1.post(
        "/api/v1/auth/mfa/enroll/confirm",
        json={"code": sa_code},
        headers={"X-CSRF-Token": sa_csrf},
    )
    assert sa_confirm.status_code == 200
    sa_csrf = sa_confirm.json()["csrf_token"]

    reset_r = super_w1.post(
        "/api/v1/auth/mfa/reset",
        json={"target_subject": "admin@erasyntech.test"},
        headers={"X-CSRF-Token": sa_csrf},
    )
    assert reset_r.status_code == 200
    assert worker_2.get("/api/v1/auth/me").status_code == 401

    # 4. Shared rate limiter enforces limit across Worker 1 + Worker 2 combined
    for idx in range(3):
        res = (worker_1 if idx % 2 == 0 else worker_2).post(
            "/api/v1/auth/login",
            json={"email": "admin@erasyntech.test", "password": "wrong"},
        )
        assert res.status_code == 401
    # 5th total attempt (1st login + 3 wrong + this one) trips shared limit across workers
    limited = worker_2.post(
        "/api/v1/auth/login",
        json={"email": "admin@erasyntech.test", "password": "wrong"},
    )
    assert limited.status_code == 429


def test_tb06_prohibits_in_memory_stores_in_production_and_staging(tmp_path: Path) -> None:
    cp = _FakeControlPlane()
    secret_store = FileSecretStore(tmp_path / "mfa_secrets")

    with pytest.raises(RuntimeError, match="prohibited in production/staging"):
        create_bff_app(control_plane=cp, tryton=_FakeTryton(), environment="production")  # type: ignore[arg-type]

    with pytest.raises(RuntimeError, match="prohibited in production/staging"):
        create_bff_app(
            control_plane=cp,
            tryton=_FakeTryton(),  # type: ignore[arg-type]
            session_store=_SharedTestSessionStore(),
            environment="staging",
        )

    with pytest.raises(MfaError, match="prohibited in production/staging"):
        MfaService(secret_store=secret_store, environment="production")

    with pytest.raises(MfaError, match="prohibited in production/staging"):
        MfaService(secret_store=secret_store, environment="staging")
