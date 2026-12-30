"""Tests for sanitized exception metadata logging and stdout audit handler."""
from __future__ import annotations

import json
import logging
from io import StringIO
from unittest.mock import MagicMock

from fastapi.testclient import TestClient

from erasyntech_bff.app import create_bff_app
from erasyntech_bff.security import (
    _AUDIT_STDOUT_HANDLER_NAME,
    configure_audit_stdout_logging,
    extract_safe_exception_metadata,
    logger as audit_logger,
    set_audit_sink,
)


class _FakeDbError(Exception):
    def __init__(self, message: str = "sensitive", *, sqlstate=None, pgcode=None):
        super().__init__(message)
        if sqlstate is not None:
            self.sqlstate = sqlstate
        if pgcode is not None:
            self.pgcode = pgcode


def test_sqlstate_42p01_undefined_table():
    exc = _FakeDbError(
        "relation inqilab_supplier does not exist DSN=postgres://secret:pw@host/db",
        sqlstate="42P01",
    )
    meta = extract_safe_exception_metadata(exc)
    assert meta == {
        "exception_type": "_FakeDbError",
        "cause_type": None,
        "sqlstate": "42P01",
        "error_category": "undefined_table",
        "missing_module": None,
        "top_frame": None,
    }
    assert "secret" not in json.dumps(meta)
    assert "inqilab_supplier" not in json.dumps(meta)


def test_sqlstate_42703_undefined_column():
    exc = _FakeDbError("column qr_token does not exist", sqlstate="42703")
    meta = extract_safe_exception_metadata(exc)
    assert meta["sqlstate"] == "42703"
    assert meta["error_category"] == "undefined_column"


def test_sqlstate_42501_insufficient_privilege():
    exc = _FakeDbError("permission denied for table", pgcode="42501")
    meta = extract_safe_exception_metadata(exc)
    assert meta["sqlstate"] == "42501"
    assert meta["error_category"] == "insufficient_privilege"


def test_other_valid_sqlstate_maps_to_other_database_error():
    exc = _FakeDbError("serialization failure", sqlstate="40001")
    meta = extract_safe_exception_metadata(exc)
    assert meta["sqlstate"] == "40001"
    assert meta["error_category"] == "other_database_error"


def test_missing_sqlstate_maps_to_unclassified():
    exc = RuntimeError("unexpected boom with secret token=abc123")
    meta = extract_safe_exception_metadata(exc)
    assert meta == {
        "exception_type": "RuntimeError",
        "cause_type": None,
        "sqlstate": None,
        "error_category": "unclassified",
        "missing_module": None,
        "top_frame": None,
    }


def test_invalid_sqlstate_values_rejected():
    for bad in ("42p01", "42P0", "42P011", "42P0!", "", 42001, "SELECT * FROM x"):
        exc = _FakeDbError("msg", sqlstate=bad)
        meta = extract_safe_exception_metadata(exc)
        assert meta["sqlstate"] is None, f"should reject {bad!r}"
        assert meta["error_category"] == "unclassified"


def test_cause_and_context_traversal_respects_max_depth_3():
    root_db = _FakeDbError("root", sqlstate="42P01")
    lvl1 = ValueError("lvl1")
    lvl1.__cause__ = root_db
    lvl2 = TypeError("lvl2")
    lvl2.__context__ = lvl1
    top = RuntimeError("top")
    top.__cause__ = lvl2

    # depth 3 reaches root_db: top(0) -> lvl2(1) -> lvl1(2) -> root_db(3)
    meta = extract_safe_exception_metadata(top, max_depth=3)
    assert meta["exception_type"] == "RuntimeError"
    assert meta["cause_type"] == "TypeError"
    assert meta["sqlstate"] == "42P01"
    assert meta["error_category"] == "undefined_table"

    # One hop deeper (4 hops) must NOT be reached at max_depth=3
    too_deep_root = _FakeDbError("too deep", sqlstate="42703")
    lvl0 = KeyError("lvl0")
    lvl0.__cause__ = too_deep_root
    d1 = ValueError("d1")
    d1.__cause__ = lvl0
    d2 = TypeError("d2")
    d2.__cause__ = d1
    d3 = LookupError("d3")
    d3.__cause__ = d2
    d4 = RuntimeError("d4")
    d4.__cause__ = d3

    deep_meta = extract_safe_exception_metadata(d4, max_depth=3)
    assert deep_meta["sqlstate"] is None
    assert deep_meta["error_category"] == "unclassified"


def test_middleware_logs_sanitized_metadata_and_keeps_generic_500_and_correlation_id():
    recorded: list[dict] = []

    class _Sink:
        def record(self, payload: dict) -> None:
            recorded.append(payload)

    buf = StringIO()
    orig_handlers = list(audit_logger.handlers)
    orig_propagate = audit_logger.propagate
    orig_level = audit_logger.level
    audit_logger.handlers.clear()
    mem_handler = logging.StreamHandler(buf)
    mem_handler.setFormatter(logging.Formatter("%(message)s"))
    audit_logger.addHandler(mem_handler)
    audit_logger.setLevel(logging.INFO)
    audit_logger.propagate = False
    set_audit_sink(_Sink())

    try:
        cp = MagicMock()
        tryton = MagicMock()
        app = create_bff_app(control_plane=cp, tryton=tryton, environment="development")

        @app.get("/api/v1/test-boom")
        def _boom():
            cause = _FakeDbError(
                "SECRET_PASSWORD=hunter2 postgres://user:pass@db/inqilab SELECT * FROM inqilab_supplier",
                sqlstate="42P01",
            )
            raise RuntimeError("TOKEN=eyJhbGciOiJIUzI1NiJ9.secret") from cause

        client = TestClient(app, raise_server_exceptions=False)
        res = client.get(
            "/api/v1/test-boom",
            headers={
                "X-Request-Id": "req-corr-12345",
                "Authorization": "Bearer super-secret-header",
                "Cookie": "erasyntech_session=secret-cookie",
            },
        )

        assert res.status_code == 500
        assert res.headers["X-Request-Id"] == "req-corr-12345"
        assert res.json() == {
            "error": "internal_error",
            "message": "An unexpected internal error occurred.",
            "correlation_id": "req-corr-12345",
        }

        assert len(recorded) == 1
        event = recorded[0]
        assert event["event_type"] == "unhandled_exception"
        assert event["outcome"] == "error"
        assert event["correlation_id"] == "req-corr-12345"
        detail = dict(event["detail"])
        top_frame = detail.pop("top_frame")
        assert isinstance(top_frame, str)
        assert top_frame.startswith("test_sanitized_exception_logging.py:")
        assert top_frame.endswith(":_boom")
        assert detail == {
            "method": "GET",
            "path": "/api/v1/test-boom",
            "exception_type": "RuntimeError",
            "cause_type": "_FakeDbError",
            "sqlstate": "42P01",
            "error_category": "undefined_table",
            "missing_module": None,
        }

        raw_log = buf.getvalue()
        log_lines = [ln for ln in raw_log.splitlines() if ln.strip()]
        assert len(log_lines) == 1
        for forbidden in (
            "hunter2",
            "postgres://",
            "SELECT *",
            "inqilab_supplier",
            "eyJhbGciOiJIUzI1NiJ9",
            "super-secret-header",
            "secret-cookie",
            "Traceback",
        ):
            assert forbidden not in raw_log
    finally:
        set_audit_sink(None)
        audit_logger.handlers[:] = orig_handlers
        audit_logger.propagate = orig_propagate
        audit_logger.setLevel(orig_level)


def test_configure_audit_stdout_logging_is_idempotent_and_no_duplicates():
    orig_handlers = list(audit_logger.handlers)
    orig_propagate = audit_logger.propagate
    orig_level = audit_logger.level
    audit_logger.handlers.clear()
    try:
        l1 = configure_audit_stdout_logging()
        l2 = configure_audit_stdout_logging()
        l3 = configure_audit_stdout_logging()
        assert l1 is l2 is l3 is audit_logger
        assert audit_logger.propagate is False
        assert audit_logger.level == logging.INFO
        matching = [
            h
            for h in audit_logger.handlers
            if getattr(h, "name", None) == _AUDIT_STDOUT_HANDLER_NAME
        ]
        assert len(matching) == 1
    finally:
        audit_logger.handlers[:] = orig_handlers
        audit_logger.propagate = orig_propagate
        audit_logger.setLevel(orig_level)
