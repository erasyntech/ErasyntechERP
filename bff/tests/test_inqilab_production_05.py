"""Focused tests for INQILAB-PRODUCTION-05 durable PostgreSQL security audit logging."""

from __future__ import annotations

from contextlib import contextmanager
import json
from pathlib import Path
from typing import Any
from uuid import UUID

from erasyntech_bff.postgres_runtime_state import PostgresSecurityAuditSink
from erasyntech_bff.security import emit_audit_event, set_audit_sink

TENANT_A = UUID("21aeac32-605a-43ae-90f5-a4939d77f3d1")
TENANT_B = UUID("99999999-9999-4999-8999-999999999999")


class _FakeAuditPool:
    def __init__(self, fail: bool = False) -> None:
        self.rows: list[dict[str, Any]] = []
        self.fail = fail

    @contextmanager
    def connection(self):
        pool = self

        class _Cur:
            def __enter__(self):
                return self

            def __exit__(self, *args: Any):
                return None

            def execute(self, sql: str, params: tuple[Any, ...] = ()) -> None:
                if pool.fail:
                    raise RuntimeError("simulated audit DB failure")
                q = " ".join(sql.lower().split())
                if q.startswith("insert into security_audit_event"):
                    pool.rows.append(
                        {
                            "event_id": params[0],
                            "occurred_at": params[1],
                            "correlation_id": params[2],
                            "event_type": params[3],
                            "outcome": params[4],
                            "subject": params[5],
                            "tenant_id": params[6],
                            "permission": params[7],
                            "detail": json.loads(params[8]),
                        }
                    )
                elif q.startswith("select event_id"):
                    self._rows = list(pool.rows)
                    if "tenant_id = %s" in q:
                        self._rows = [r for r in self._rows if r["tenant_id"] == params[0]]

            def fetchall(self):
                return getattr(self, "_rows", [])

        class _Conn:
            def cursor(self):
                return _Cur()

            def commit(self):
                return None

        yield _Conn()


def test_audit_sink_persists_redacted_events_and_filters_by_tenant() -> None:
    pool = _FakeAuditPool()
    sink = PostgresSecurityAuditSink(pool=pool)
    set_audit_sink(sink)
    try:
        emit_audit_event(
            event_type="auth_login_failed",
            outcome="deny",
            correlation_id="corr-1",
            subject="user@inqilab.org",
            tenant_id=str(TENANT_A),
            detail={"password": "SuperSecretPassword!", "token": "tok_123", "reason": "bad_login"},
        )
        emit_audit_event(
            event_type="auth_login_success",
            outcome="allow",
            correlation_id="corr-2",
            subject="other@tenant.org",
            tenant_id=str(TENANT_B),
            detail={"note": "ok"},
        )
    finally:
        set_audit_sink(None)

    assert len(pool.rows) == 2
    row_a = sink.list_events(tenant_id=TENANT_A)
    assert len(row_a) == 1
    assert row_a[0]["detail"]["password"] == "[REDACTED]"
    assert row_a[0]["detail"]["token"] == "[REDACTED]"
    assert row_a[0]["detail"]["reason"] == "bad_login"

    # Append-only API surface
    assert not hasattr(sink, "update")
    assert not hasattr(sink, "delete")


def test_audit_sink_failure_does_not_recurse_or_crash() -> None:
    pool = _FakeAuditPool(fail=True)
    sink = PostgresSecurityAuditSink(pool=pool)
    set_audit_sink(sink)
    try:
        payload = emit_audit_event(
            event_type="auth_login_failed",
            outcome="deny",
            correlation_id="corr-err",
            subject="user@inqilab.org",
            detail={"secret": "should_redact"},
        )
    finally:
        set_audit_sink(None)

    assert payload["detail"]["secret"] == "[REDACTED]"
    assert pool.rows == []


def test_migration_007_declares_table_and_append_only_trigger() -> None:
    sql_path = (
        Path(__file__).resolve().parents[2]
        / "platform"
        / "erasyntech_control"
        / "sql"
        / "007_durable_security_audit.sql"
    )
    assert sql_path.is_file()
    content = sql_path.read_text(encoding="utf-8")
    assert "create table if not exists security_audit_event" in content
    assert "prevent_security_audit_mutation" in content
    assert "before update or delete on security_audit_event" in content
