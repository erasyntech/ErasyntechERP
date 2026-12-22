"""Focused tests for INQILAB-PRODUCTION-02 persistent PostgreSQL runtime state."""

from __future__ import annotations

from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any
from uuid import UUID

import pytest

from erasyntech_bff.app import create_bff_app
from erasyntech_bff.mfa import MfaEnrollmentRecord
from erasyntech_bff.platform_permissions import PlatformPermission
from erasyntech_bff.postgres_runtime_state import (
    PostgresMfaRecordStore,
    PostgresRateLimiter,
    PostgresSessionStore,
    hash_session_token,
)
from erasyntech_bff.security import Permission
from erasyntech_bff.tryton_adapter import TrytonAdapter

TENANT_ID = UUID("21aeac32-605a-43ae-90f5-a4939d77f3d1")


class _FakeDb:
    def __init__(self) -> None:
        self.sessions: dict[str, dict[str, Any]] = {}
        self.rate_hits: list[tuple[str, datetime]] = []
        self.mfa_records: dict[str, dict[str, Any]] = {}
        self.fail_queries = False


class _FakeCursor:
    def __init__(self, db: _FakeDb) -> None:
        self._db = db
        self._one: Any = None
        self.rowcount = 0

    def __enter__(self) -> _FakeCursor:
        return self

    def __exit__(self, *args: Any) -> None:
        return None

    def execute(self, sql: str, params: tuple[Any, ...] = ()) -> None:
        if self._db.fail_queries:
            raise RuntimeError("simulated DB outage")
        q = " ".join(sql.lower().split())
        self._one = None
        self.rowcount = 0

        if "pg_advisory_xact_lock" in q:
            return
        if q.startswith("insert into bff_session"):
            h = params[0]
            self._db.sessions[h] = {
                "subject": params[1],
                "display_name": params[2],
                "role_name": params[3],
                "permissions": params[4],
                "platform_permissions": params[5],
                "tenant_id": params[6],
                "tenant_ids": params[7],
                "company_id": params[8],
                "allowed_company_ids": params[9],
                "tryton_user_id": params[10],
                "csrf_token": params[11],
                "expires_at": params[12],
                "revoked": params[13],
                "mfa_required": params[14],
                "mfa_verified": params[15],
            }
            self.rowcount = 1
        elif "from bff_session where session_token_hash" in q:
            self._one = self._db.sessions.get(params[0])
        elif q.startswith("update bff_session set revoked = true") and "session_token_hash" in q:
            rec = self._db.sessions.get(params[0])
            if rec:
                rec["revoked"] = True
                self.rowcount = 1
        elif q.startswith("update bff_session set revoked = true") and "lower(subject)" in q:
            target = params[0]
            for rec in self._db.sessions.values():
                if rec["subject"].lower() == target and not rec["revoked"]:
                    rec["revoked"] = True
                    self.rowcount += 1
        elif q.startswith("delete from bff_session"):
            now = datetime.now(timezone.utc)
            to_del = [
                h for h, r in self._db.sessions.items() if r["revoked"] or r["expires_at"] <= now
            ]
            for h in to_del:
                self._db.sessions.pop(h, None)
            self.rowcount = len(to_del)
        elif q.startswith("delete from bff_rate_limit"):
            bucket, cutoff = params
            before = len(self._db.rate_hits)
            self._db.rate_hits = [
                (b, ts) for (b, ts) in self._db.rate_hits if not (b == bucket and ts < cutoff)
            ]
            self.rowcount = before - len(self._db.rate_hits)
        elif "select count(*) from bff_rate_limit" in q:
            bucket = params[0]
            self._one = (sum(1 for b, _ in self._db.rate_hits if b == bucket),)
        elif q.startswith("insert into bff_rate_limit"):
            self._db.rate_hits.append((params[0], datetime.now(timezone.utc)))
            self.rowcount = 1
        elif q.startswith("insert into bff_mfa_record"):
            self._db.mfa_records[params[0]] = {
                "subject": params[0],
                "secret_ref": params[1],
                "enrolled": params[2],
                "last_used_step": params[3],
                "recovery_salt": params[4],
                "recovery_hashes": params[5],
                "used_recovery_hashes": params[6],
            }
            self.rowcount = 1
        elif q.startswith("select") and "from bff_mfa_record where subject" in q:
            self._one = self._db.mfa_records.get(params[0])
        elif q.startswith("delete from bff_mfa_record"):
            if params[0] in self._db.mfa_records:
                self._db.mfa_records.pop(params[0])
                self.rowcount = 1

    def fetchone(self) -> Any:
        return self._one


class _FakeConn:
    def __init__(self, db: _FakeDb) -> None:
        self._db = db

    def cursor(self) -> _FakeCursor:
        return _FakeCursor(self._db)

    @contextmanager
    def transaction(self):
        yield

    def commit(self) -> None:
        return None


class _FakePool:
    def __init__(self, db: _FakeDb | None = None) -> None:
        self.db = db or _FakeDb()

    @contextmanager
    def connection(self):
        yield _FakeConn(self.db)


def test_session_store_hashes_token_persists_revokes_and_expires() -> None:
    pool = _FakePool()
    store_a = PostgresSessionStore(pool=pool, ttl_seconds=60)
    store_b = PostgresSessionStore(pool=pool, ttl_seconds=60)

    rec = store_a.create(
        subject="manager@inqilab.org",
        display_name="Inqilab Manager",
        role_name="inqilab_manager",
        permissions=frozenset({Permission.ASSET_READ, Permission.INVENTORY_READ}),
        tenant_id=TENANT_ID,
        tenant_ids=frozenset({TENANT_ID}),
        company_id=1,
        allowed_company_ids=frozenset({1}),
        tryton_user_id=5,
        platform_permissions=frozenset({PlatformPermission.SECURITY_AUDIT_READ}),
    )

    # Raw session token is NEVER stored as DB key
    assert rec.session_id not in pool.db.sessions
    assert hash_session_token(rec.session_id) in pool.db.sessions

    # Visible from a separate store instance (restart simulation)
    loaded = store_b.get(rec.session_id)
    assert loaded is not None
    assert loaded.subject == "manager@inqilab.org"
    assert loaded.tenant_id == TENANT_ID
    assert Permission.ASSET_READ in loaded.permissions
    assert PlatformPermission.SECURITY_AUDIT_READ in loaded.platform_permissions

    # Revoke works across instances
    store_b.revoke(rec.session_id)
    assert store_a.get(rec.session_id) is None

    # Expired session rejected and cleaned up
    rec2 = store_a.create(
        subject="manager@inqilab.org",
        display_name="Inqilab Manager",
        role_name="inqilab_manager",
        permissions=frozenset({Permission.ASSET_READ}),
        tenant_id=TENANT_ID,
        tenant_ids=frozenset({TENANT_ID}),
        company_id=1,
        allowed_company_ids=frozenset({1}),
        tryton_user_id=5,
    )
    pool.db.sessions[hash_session_token(rec2.session_id)]["expires_at"] = (
        datetime.now(timezone.utc) - timedelta(seconds=5)
    )
    assert store_b.get(rec2.session_id) is None
    assert store_b.cleanup_expired() == 2

    # DB outage fails closed (returns None)
    rec3 = store_a.create(
        subject="other@inqilab.org",
        display_name="Other",
        role_name="inqilab_read_only",
        permissions=frozenset({Permission.ASSET_READ}),
        tenant_id=TENANT_ID,
        tenant_ids=frozenset({TENANT_ID}),
        company_id=1,
        allowed_company_ids=frozenset({1}),
        tryton_user_id=6,
    )
    pool.db.fail_queries = True
    assert store_b.get(rec3.session_id) is None


def test_rate_limiter_shared_namespace_expiry_and_fail_closed() -> None:
    pool = _FakePool()
    login_a = PostgresRateLimiter(pool=pool, namespace="login", max_requests=2, window_seconds=60)
    login_b = PostgresRateLimiter(pool=pool, namespace="login", max_requests=2, window_seconds=60)
    mfa = PostgresRateLimiter(pool=pool, namespace="mfa", max_requests=2, window_seconds=60)

    assert login_a.allow("ip:1") is True
    assert login_b.allow("ip:1") is True
    assert login_a.allow("ip:1") is False  # shared limit hit across workers
    assert mfa.allow("ip:1") is True  # separate namespace

    # Expire old login hits
    pool.db.rate_hits = [
        (b, datetime.now(timezone.utc) - timedelta(seconds=120) if b == "login:ip:1" else ts)
        for b, ts in pool.db.rate_hits
    ]
    assert login_a.allow("ip:1") is True

    # DB outage fails closed
    pool.db.fail_queries = True
    assert login_a.allow("ip:1") is False


def test_mfa_record_store_persists_secret_ref_and_fails_closed() -> None:
    pool = _FakePool()
    store_a = PostgresMfaRecordStore(pool=pool)
    store_b = PostgresMfaRecordStore(pool=pool)

    rec = MfaEnrollmentRecord(
        subject="Admin@Inqilab.Org",
        secret_ref="env://TOTP_SECRET_ADMIN",
        enrolled=True,
        last_used_step=12345,
        recovery_salt="salt",
        recovery_hashes=["h1", "h2"],
        used_recovery_hashes={"h1"},
    )
    store_a.put(rec)
    loaded = store_b.get("admin@inqilab.org")
    assert loaded is not None
    assert loaded.secret_ref == "env://TOTP_SECRET_ADMIN"
    assert loaded.enrolled is True
    assert loaded.last_used_step == 12345
    assert loaded.used_recovery_hashes == {"h1"}

    pool.db.fail_queries = True
    assert store_b.get("admin@inqilab.org") is None

    pool.db.fail_queries = False
    store_b.delete("admin@inqilab.org")
    assert store_a.get("admin@inqilab.org") is None


def test_production_rejects_missing_persistent_stores() -> None:
    class _DummyCP:
        def authenticate_account(self, e, p): ...
        def resolve_tenant_db(self, p, t): return "db"
        def check_entitlement(self, t, m): return True
        def is_healthy(self): return True

    with pytest.raises(RuntimeError, match="TB-06"):
        create_bff_app(
            control_plane=_DummyCP(),
            tryton=TrytonAdapter(Path("/tmp/nonexistent-trytond.conf")),
            environment="production",
        )


def test_migration_006_file_exists_and_declares_all_tables() -> None:
    sql_path = (
        Path(__file__).resolve().parents[2]
        / "platform"
        / "erasyntech_control"
        / "sql"
        / "006_bff_runtime_state.sql"
    )
    assert sql_path.is_file()
    content = sql_path.read_text(encoding="utf-8")
    for table in ("bff_session", "bff_rate_limit", "bff_mfa_record"):
        assert f"create table if not exists {table}" in content
