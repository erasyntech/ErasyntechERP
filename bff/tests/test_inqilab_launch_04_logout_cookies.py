"""Focused tests for INQILAB-LAUNCH-04 logout cookie attributes & CSRF enforcement."""

from __future__ import annotations

from pathlib import Path
from typing import Any
from uuid import UUID

import pytest
from fastapi.testclient import TestClient

from erasyntech_bff.app import (
    CSRF_COOKIE_NAME,
    SESSION_COOKIE_NAME,
    ControlPlaneBackend,
    TenantAccessDenied,
    create_bff_app,
)
from erasyntech_bff.asset_storage import InMemoryAssetStorageBackend
from erasyntech_bff.security import ServerSessionStore
from erasyntech_bff.tryton_adapter import TrytonAdapter

TENANT_ID = UUID("11111111-1111-1111-1111-111111111111")


class _StubControlPlane(ControlPlaneBackend):
    def authenticate_account(self, email: str, password: str):
        return (
            email,
            "Test User",
            "inqilab_manager",
            frozenset({TENANT_ID}),
            TENANT_ID,
            1,
            frozenset({1}),
        )

    def resolve_tenant_db(self, principal: Any, tenant_id: UUID) -> str:
        if tenant_id not in principal.tenant_ids:
            raise TenantAccessDenied("Tenant access denied")
        return "inqilab_test_db"

    def check_entitlement(self, tenant_id: UUID, module_code: str) -> bool:
        return True

    def is_healthy(self) -> bool:
        return True


class _StubTryton(TrytonAdapter):
    def __init__(self) -> None:
        super().__init__(Path("/tmp/nonexistent-trytond.conf"))


def _make_client(cookie_secure: bool) -> TestClient:
    app = create_bff_app(
        control_plane=_StubControlPlane(),
        tryton=_StubTryton(),
        session_store=ServerSessionStore(),
        asset_storage=InMemoryAssetStorageBackend(),
        environment="demo" if cookie_secure else "development",
        cookie_secure=cookie_secure,
    )
    return TestClient(app)


@pytest.mark.parametrize(
    ("cookie_secure", "expected_samesite"),
    [(True, "samesite=none"), (False, "samesite=lax")],
)
def test_logout_deletes_cookies_with_matching_attributes(
    cookie_secure: bool, expected_samesite: str
) -> None:
    client = _make_client(cookie_secure=cookie_secure)

    login_res = client.post(
        "/api/v1/auth/login",
        json={"email": "user@inqilab.test", "password": "pw"},
    )
    assert login_res.status_code == 200
    assert login_res.json()["csrf_token"]

    logout_res = client.post("/api/v1/auth/logout")
    assert logout_res.status_code == 200
    assert logout_res.json() == {"logged_out": True}

    set_cookies = [v.lower() for v in logout_res.headers.get_list("set-cookie")]
    session_cookie = next(v for v in set_cookies if v.startswith(f"{SESSION_COOKIE_NAME}="))
    csrf_cookie = next(v for v in set_cookies if v.startswith(f"{CSRF_COOKIE_NAME}="))

    assert "path=/" in session_cookie
    assert "httponly" in session_cookie
    assert expected_samesite in session_cookie
    assert ("secure" in session_cookie) is cookie_secure

    assert "path=/" in csrf_cookie
    assert "httponly" not in csrf_cookie
    assert expected_samesite in csrf_cookie
    assert ("secure" in csrf_cookie) is cookie_secure


def test_mutating_request_still_requires_matching_csrf_token() -> None:
    client = _make_client(cookie_secure=False)
    login_res = client.post(
        "/api/v1/auth/login",
        json={"email": "user@inqilab.test", "password": "pw"},
    )
    assert login_res.status_code == 200
    csrf_token = login_res.json()["csrf_token"]

    denied = client.post("/api/v1/context/company", json={"company_id": 1})
    assert denied.status_code == 403

    allowed = client.post(
        "/api/v1/context/company",
        json={"company_id": 1},
        headers={"X-CSRF-Token": csrf_token},
    )
    assert allowed.status_code == 200
