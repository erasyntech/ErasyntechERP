"""Focused tests for temporary Production Control DB identity diagnostic endpoint."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from fastapi import FastAPI
from fastapi.testclient import TestClient

from erasyntech_bff.control_db_identity_diagnostic import (
    SESSION_COOKIE_NAME,
    create_control_db_identity_router,
)
from erasyntech_bff.security import PlatformPermission


@dataclass
class _StubSession:
    role_name: str
    mfa_required: bool = True
    mfa_verified: bool = True
    revoked: bool = False
    platform_permissions: set[PlatformPermission] = field(default_factory=set)


class _StubSessionStore:
    def __init__(self, sessions: dict[str, _StubSession]) -> None:
        self._sessions = sessions

    def get(self, token: str) -> _StubSession | None:
        return self._sessions.get(token)


class _StubConn:
    def __init__(self, row: Any, *, raise_exc: Exception | None = None) -> None:
        self._row = row
        self._raise_exc = raise_exc

    def execute(self, sql: str) -> "_StubConn":
        if self._raise_exc is not None:
            raise self._raise_exc
        assert sql.lstrip().upper().startswith("WITH ")
        return self

    def fetchone(self) -> Any:
        return self._row


class _StubCtx:
    def __init__(self, conn: _StubConn) -> None:
        self._conn = conn

    def __enter__(self) -> _StubConn:
        return self._conn

    def __exit__(self, *args: object) -> None:
        return None


class _StubPool:
    def __init__(self, row: Any, *, raise_exc: Exception | None = None) -> None:
        self._row = row
        self._raise_exc = raise_exc

    def connection(self) -> _StubCtx:
        return _StubCtx(_StubConn(self._row, raise_exc=self._raise_exc))


class _StubControlPlane:
    def __init__(self, pool: Any) -> None:
        self._pool = pool


def _build_client(sessions: dict[str, _StubSession], pool: Any) -> TestClient:
    app = FastAPI()
    app.include_router(
        create_control_db_identity_router(
            session_store=_StubSessionStore(sessions),
            control_plane=_StubControlPlane(pool),
        )
    )
    return TestClient(app)


def test_diagnostic_authorized_super_admin_mfa_returns_safe_payload() -> None:
    row = (
        "postgres",
        "postgres",
        False,
        True,
        False,
        True,
        True,
        "postgres",
        True,
        False,
        True,
        True,
        True,
        False,
    )
    client = _build_client(
        {
            "tok_ok": _StubSession(
                role_name="super_admin",
                mfa_required=True,
                mfa_verified=True,
                platform_permissions={PlatformPermission.SECURITY_AUDIT_READ},
            )
        },
        _StubPool(row),
    )
    r = client.get(
        "/api/v1/admin/diagnostics/control-db-identity",
        cookies={SESSION_COOKIE_NAME: "tok_ok"},
    )
    assert r.status_code == 200
    assert r.headers.get("cache-control") == "no-store"
    data = r.json()
    assert data == {
        "current_user": "postgres",
        "session_user": "postgres",
        "current_user_rolsuper": False,
        "current_user_rolbypassrls": True,
        "session_user_rolsuper": False,
        "session_user_rolbypassrls": True,
        "contact_enquiry_exists": True,
        "contact_enquiry_owner": "postgres",
        "relrowsecurity": True,
        "relforcerowsecurity": False,
        "can_select": True,
        "can_insert": True,
        "can_update": True,
        "can_delete": False,
    }


def test_diagnostic_unauthenticated_401() -> None:
    client = _build_client({}, _StubPool(None))
    assert client.get("/api/v1/admin/diagnostics/control-db-identity").status_code == 401
    assert (
        client.get(
            "/api/v1/admin/diagnostics/control-db-identity",
            cookies={SESSION_COOKIE_NAME: "unknown"},
        ).status_code
        == 401
    )


def test_diagnostic_denies_non_super_admin_and_unverified_mfa_and_missing_perm() -> None:
    client = _build_client(
        {
            "tok_mgr": _StubSession(
                role_name="inqilab_manager",
                platform_permissions={PlatformPermission.SECURITY_AUDIT_READ},
            ),
            "tok_no_mfa": _StubSession(
                role_name="super_admin",
                mfa_required=True,
                mfa_verified=False,
                platform_permissions={PlatformPermission.SECURITY_AUDIT_READ},
            ),
            "tok_no_perm": _StubSession(
                role_name="super_admin",
                mfa_required=True,
                mfa_verified=True,
                platform_permissions=set(),
            ),
        },
        _StubPool(None),
    )
    for tok in ("tok_mgr", "tok_no_mfa", "tok_no_perm"):
        r = client.get(
            "/api/v1/admin/diagnostics/control-db-identity",
            cookies={SESSION_COOKIE_NAME: tok},
        )
        assert r.status_code == 403, f"Expected 403 for {tok}, got {r.status_code}"


def test_diagnostic_missing_pool_and_query_error_fail_closed_503() -> None:
    sessions = {
        "tok_ok": _StubSession(
            role_name="super_admin",
            platform_permissions={PlatformPermission.SECURITY_AUDIT_READ},
        )
    }
    c_no_pool = _build_client(sessions, None)
    r1 = c_no_pool.get(
        "/api/v1/admin/diagnostics/control-db-identity",
        cookies={SESSION_COOKIE_NAME: "tok_ok"},
    )
    assert r1.status_code == 503

    c_err = _build_client(
        sessions, _StubPool(None, raise_exc=RuntimeError("secret-dsn-must-not-leak"))
    )
    r2 = c_err.get(
        "/api/v1/admin/diagnostics/control-db-identity",
        cookies={SESSION_COOKIE_NAME: "tok_ok"},
    )
    assert r2.status_code == 503
    assert "secret-dsn" not in r2.text
