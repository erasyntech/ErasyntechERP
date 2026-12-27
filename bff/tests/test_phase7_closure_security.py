"""Phase 7 Closure Security Tests: Admin Overview, Entitlement Consistency, MFA & Tenant Isolation."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
import sys
from typing import Any
from uuid import UUID, uuid4

from fastapi.testclient import TestClient
import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
PLATFORM_ROOT = REPO_ROOT / "platform"

from erasyntech_control.errors import (  # noqa: E402
    TenantAccessDenied,
    TenantNotActive,
    TenantUnavailable,
)
from erasyntech_control.resolution import AuthenticatedPrincipal  # noqa: E402

from erasyntech_bff.app import create_bff_app  # noqa: E402
from erasyntech_bff.mfa import MfaService, compute_totp  # noqa: E402
from erasyntech_bff.security import (  # noqa: E402
    SlidingWindowRateLimiter,
)
from erasyntech_bff.tryton_adapter import BffAuthError  # noqa: E402
from erasyntech_control.secrets import FileSecretStore  # noqa: E402


class _FakeTryton:
    def ensure_started(self) -> None:
        return None

    def count_model(
        self,
        db_name: str,
        user_id: int,
        company_id: int | None,
        model_name: str,
        domain: list[Any] | None = None,
    ) -> int:
        return 3

    def list_records(
        self,
        db_name: str,
        user_id: int,
        company_id: int | None,
        model_name: str,
        fields: list[str],
        *,
        domain: list[Any] | None = None,
        offset: int = 0,
        limit: int = 50,
    ) -> dict[str, Any]:
        return {
            "items": [
                {"id": 1, "login": f"ops@{db_name}", "name": "Ops", "active": True}
            ],
            "total": 1,
            "offset": offset,
            "limit": limit,
        }


@dataclass
class _FakeControlPlane:
    tenant_a: UUID = field(default_factory=uuid4)
    tenant_b: UUID = field(default_factory=uuid4)
    tenant_inactive: UUID = field(default_factory=uuid4)
    tenant_entitlements: dict[UUID, set[str]] = field(default_factory=dict)

    def __post_init__(self) -> None:
        self.tenant_entitlements = {
            self.tenant_a: {"MOD-01", "MOD-04"},
            self.tenant_b: {"MOD-02"},
        }

    def authenticate_account(
        self, email: str, password: str
    ) -> tuple[str, str, str, frozenset[UUID], UUID, int, frozenset[int]]:
        if password != "Secret#123":
            raise BffAuthError("Invalid credentials")
        if email == "admin@erasyntech.test":
            return (
                "admin@erasyntech.test",
                "Platform Operator",
                "platform_operator",
                frozenset({self.tenant_a, self.tenant_b, self.tenant_inactive}),
                self.tenant_a,
                1,
                frozenset({1}),
            )
        if email == "viewer@erasyntech.test":
            return (
                "viewer@erasyntech.test",
                "Read Only Viewer",
                "read_only_viewer",
                frozenset({self.tenant_a, self.tenant_b}),
                self.tenant_a,
                2,
                frozenset({1}),
            )
        raise BffAuthError("Invalid credentials")

    def resolve_tenant_db(
        self, principal: AuthenticatedPrincipal, tenant_id: UUID
    ) -> str:
        if tenant_id not in principal.tenant_ids:
            raise TenantAccessDenied("Tenant not assigned")
        if tenant_id == self.tenant_inactive:
            raise TenantNotActive("Tenant is suspended")
        if tenant_id == self.tenant_a:
            return "erp_tenant_a"
        if tenant_id == self.tenant_b:
            return "erp_tenant_b"
        raise TenantUnavailable("Tenant database unavailable")

    def check_entitlement(self, tenant_id: UUID, module_code: str) -> bool:
        return module_code in self.tenant_entitlements.get(tenant_id, set())

    def is_healthy(self) -> bool:
        return True


def _build_client(tmp_path: Path):
    cp = _FakeControlPlane()
    mfa = MfaService(secret_store=FileSecretStore(tmp_path / "mfa_secrets"))
    app = create_bff_app(
        control_plane=cp,
        tryton=_FakeTryton(),  # type: ignore[arg-type]
        mfa_service=mfa,
    )
    return TestClient(app), cp


def _login_verified_admin(client: TestClient) -> str:
    r = client.post(
        "/api/v1/auth/login",
        json={"email": "admin@erasyntech.test", "password": "Secret#123"},
    )
    assert r.status_code == 200
    csrf = r.json()["csrf_token"]
    enroll = client.post(
        "/api/v1/auth/mfa/enroll", headers={"X-CSRF-Token": csrf}
    )
    assert enroll.status_code == 200
    secret = enroll.json()["secret"]
    import time

    code = compute_totp(secret, counter=int(time.time() // 30))
    confirm = client.post(
        "/api/v1/auth/mfa/enroll/confirm",
        json={"code": code},
        headers={"X-CSRF-Token": csrf},
    )
    assert confirm.status_code == 200
    return confirm.json()["csrf_token"]


def test_admin_overview_enforces_auth_mfa_and_cache_headers(tmp_path: Path) -> None:
    client, _ = _build_client(tmp_path)

    # Unauthenticated denied
    assert client.get("/api/v1/admin/overview").status_code == 401

    # Non-admin viewer denied
    v_login = client.post(
        "/api/v1/auth/login",
        json={"email": "viewer@erasyntech.test", "password": "Secret#123"},
    )
    assert v_login.status_code == 200
    v_res = client.get("/api/v1/admin/overview")
    assert v_res.status_code == 403
    assert "no-store" in v_res.headers["cache-control"]

    # Admin with unverified MFA denied
    client.cookies.clear()
    a_login = client.post(
        "/api/v1/auth/login",
        json={"email": "admin@erasyntech.test", "password": "Secret#123"},
    )
    assert a_login.status_code == 200
    assert a_login.json()["mfa"]["required"] is True
    assert a_login.json()["mfa"]["verified"] is False
    assert client.get("/api/v1/admin/overview").status_code == 403

    # Verified admin allowed with strict cache headers and no blocked modules
    client.cookies.clear()
    _login_verified_admin(client)
    ok_res = client.get("/api/v1/admin/overview")
    assert ok_res.status_code == 200
    assert ok_res.headers["cache-control"] == "no-store, private"
    assert ok_res.headers["pragma"] == "no-cache"
    assert ok_res.headers["vary"] == "Cookie"
    payload = ok_res.json()
    assert payload["authorized"] is True
    slugs = {m["slug"] for m in payload["module_catalogue"]}
    assert "payroll" not in slugs
    assert "healthcare" not in slugs


def test_entitlement_consistency_and_fail_closed_protection(tmp_path: Path) -> None:
    client, _ = _build_client(tmp_path)

    # Viewer on tenant_a (entitled only to MOD-01 accounting, MOD-04 inventory)
    login_res = client.post(
        "/api/v1/auth/login",
        json={"email": "viewer@erasyntech.test", "password": "Secret#123"},
    )
    assert login_res.status_code == 200
    login_mods = login_res.json()["entitled_modules"]
    assert "administration" not in login_mods
    assert "sales" not in login_mods
    assert "accounting" in login_mods
    assert "inventory" in login_mods

    me_res = client.get("/api/v1/auth/me")
    assert me_res.status_code == 200
    assert me_res.json()["entitled_modules"] == login_mods

    # Viewer cannot access non-entitled MOD-02 sales endpoint
    assert client.get("/api/v1/sales/orders").status_code == 403

    # Dashboard summary omits counts for non-entitled MOD-02
    dash = client.get("/api/v1/dashboard/summary").json()
    assert dash["counts"]["sales"] is None
    assert dash["counts"]["warehouses"] == 3


def test_tenant_switching_isolates_entitlements_and_fails_closed(tmp_path: Path) -> None:
    client, cp = _build_client(tmp_path)
    csrf = _login_verified_admin(client)

    # Initially on tenant_a (MOD-01, MOD-04; not MOD-02)
    assert client.get("/api/v1/sales/orders").status_code == 403
    assert client.get("/api/v1/inventory/moves").status_code == 200

    # Attempt switch to unauthorized random tenant -> 403, session unchanged
    bad_switch = client.post(
        "/api/v1/context/tenant",
        json={"tenant_id": str(uuid4())},
        headers={"X-CSRF-Token": csrf},
    )
    assert bad_switch.status_code == 403
    assert client.get("/api/v1/auth/me").json()["context"]["tenant_id"] == str(
        cp.tenant_a
    )

    # Attempt switch to inactive/suspended tenant -> 403, session unchanged
    inactive_switch = client.post(
        "/api/v1/context/tenant",
        json={"tenant_id": str(cp.tenant_inactive)},
        headers={"X-CSRF-Token": csrf},
    )
    assert inactive_switch.status_code == 403
    assert client.get("/api/v1/auth/me").json()["context"]["tenant_id"] == str(
        cp.tenant_a
    )

    # Valid switch to tenant_b (MOD-02 entitled; MOD-04 not entitled)
    ok_switch = client.post(
        "/api/v1/context/tenant",
        json={"tenant_id": str(cp.tenant_b)},
        headers={"X-CSRF-Token": csrf},
    )
    assert ok_switch.status_code == 200
    me_b = client.get("/api/v1/auth/me").json()
    assert me_b["context"]["tenant_id"] == str(cp.tenant_b)
    assert "sales" in me_b["entitled_modules"]
    assert "inventory" not in me_b["entitled_modules"]

    # Subsequent requests reflect tenant_b entitlements cleanly
    assert client.get("/api/v1/sales/orders").status_code == 200
    assert client.get("/api/v1/inventory/moves").status_code == 403
