"""Focused tests for INQILAB-LAUNCH-01 fixes (storage fail-closed + MOD-21 visibility)."""

from __future__ import annotations

from pathlib import Path
from typing import Any
from uuid import UUID

import pytest
from fastapi.testclient import TestClient

from erasyntech_bff.app import ControlPlaneBackend, TenantAccessDenied, create_bff_app
from erasyntech_bff.asset_storage import (
    AssetStorageError,
    InMemoryAssetStorageBackend,
    SupabaseAssetStorageBackend,
    build_asset_storage_backend_from_env,
)
from erasyntech_bff.platform_permissions import resolve_platform_permissions
from erasyntech_bff.security import ROLE_PERMISSIONS, ServerSessionStore
from erasyntech_bff.tryton_adapter import TrytonAdapter

TENANT_ID = UUID("11111111-1111-1111-1111-111111111111")
SENTINEL_KEY = "sb_secret_do_not_leak_12345"


@pytest.mark.parametrize("env_name", ["demo", "staging", "production", "prod"])
@pytest.mark.parametrize(
    "missing_var",
    ["SUPABASE_URL", "SUPABASE_SERVICE_ROLE_KEY", "ASSET_STORAGE_BUCKET"],
)
def test_hosted_storage_fails_closed_when_var_missing(
    env_name: str, missing_var: str
) -> None:
    env = {
        "ERASYNTECH_ENV": env_name,
        "SUPABASE_URL": "https://example.supabase.co",
        "SUPABASE_SERVICE_ROLE_KEY": SENTINEL_KEY,
        "ASSET_STORAGE_BUCKET": "inqilab-private",
    }
    env.pop(missing_var)

    with pytest.raises(AssetStorageError) as exc_info:
        build_asset_storage_backend_from_env(env)

    message = str(exc_info.value)
    assert missing_var in message
    assert SENTINEL_KEY not in message


@pytest.mark.parametrize("env_name", ["demo", "staging", "production", "prod"])
def test_hosted_storage_succeeds_with_all_required_vars(env_name: str) -> None:
    env = {
        "ERASYNTECH_ENV": env_name,
        "SUPABASE_URL": "https://example.supabase.co",
        "SUPABASE_SERVICE_ROLE_KEY": SENTINEL_KEY,
        "ASSET_STORAGE_BUCKET": "inqilab-private",
    }
    backend = build_asset_storage_backend_from_env(env)
    assert isinstance(backend, SupabaseAssetStorageBackend)


@pytest.mark.parametrize("env_name", ["development", "dev", "local", "test"])
def test_local_storage_preserves_in_memory_fallback(env_name: str) -> None:
    backend = build_asset_storage_backend_from_env({"ERASYNTECH_ENV": env_name})
    assert isinstance(backend, InMemoryAssetStorageBackend)


class _StubControlPlane(ControlPlaneBackend):
    def __init__(self, entitled: frozenset[str]) -> None:
        self._entitled = entitled

    def authenticate_account(self, email: str, password: str):
        raise PermissionError("Not used")

    def resolve_tenant_db(self, principal: Any, tenant_id: UUID) -> str:
        if tenant_id not in principal.tenant_ids:
            raise TenantAccessDenied("Tenant access denied")
        return "inqilab_test_db"

    def check_entitlement(self, tenant_id: UUID, module_code: str) -> bool:
        return tenant_id == TENANT_ID and module_code in self._entitled

    def is_healthy(self) -> bool:
        return True


class _StubTryton(TrytonAdapter):
    def __init__(self) -> None:
        super().__init__(Path("/tmp/nonexistent-trytond.conf"))

    def list_records(self, *args, **kwargs):
        return {"items": [], "total": 0, "offset": 0, "limit": 50}

    def list_assets(self, *args, **kwargs):
        return {"items": [], "total": 0, "offset": 0, "limit": 50}

    def list_physical_assets(self, *args, **kwargs):
        return {"items": [], "total": 0, "offset": 0, "limit": 50}


def _make_client(entitled: frozenset[str], role: str = "tenant_admin") -> tuple[TestClient, str]:
    sessions = ServerSessionStore()
    sess = sessions.create(
        subject="admin@inqilab.test",
        display_name="Admin User",
        role_name=role,
        permissions=ROLE_PERMISSIONS[role],
        tenant_id=TENANT_ID,
        tenant_ids=frozenset({TENANT_ID}),
        company_id=1,
        allowed_company_ids=frozenset({1}),
        tryton_user_id=1,
        mfa_required=False,
        mfa_verified=True,
        platform_permissions=resolve_platform_permissions(role),
    )
    app = create_bff_app(
        control_plane=_StubControlPlane(entitled),
        tryton=_StubTryton(),
        session_store=sessions,
        asset_storage=InMemoryAssetStorageBackend(),
        environment="development",
    )
    return TestClient(app), sess.session_id


def test_mod21_visible_in_auth_me_and_admin_overview_when_entitled() -> None:
    client, sid = _make_client(frozenset({"MOD-04", "MOD-21"}))
    client.cookies.set("erasyntech_session", sid)

    me_res = client.get("/api/v1/auth/me")
    assert me_res.status_code == 200
    assert "inqilab_asset" in me_res.json()["entitled_modules"]

    overview_res = client.get("/api/v1/admin/overview")
    assert overview_res.status_code == 200
    catalogue = {m["slug"]: m for m in overview_res.json()["module_catalogue"]}
    assert catalogue["inqilab_asset"] == {
        "slug": "inqilab_asset",
        "mod_id": "MOD-21",
        "entitled": True,
    }

    assets_res = client.get("/api/v1/assets")
    assert assets_res.status_code == 200


def test_mod21_absent_and_access_denied_when_not_entitled() -> None:
    client, sid = _make_client(frozenset({"MOD-04"}))
    client.cookies.set("erasyntech_session", sid)

    me_res = client.get("/api/v1/auth/me")
    assert me_res.status_code == 200
    assert "inqilab_asset" not in me_res.json()["entitled_modules"]

    overview_res = client.get("/api/v1/admin/overview")
    assert overview_res.status_code == 200
    catalogue = {m["slug"]: m for m in overview_res.json()["module_catalogue"]}
    assert catalogue["inqilab_asset"] == {
        "slug": "inqilab_asset",
        "mod_id": "MOD-21",
        "entitled": False,
    }

    assets_res = client.get("/api/v1/assets")
    assert assets_res.status_code == 403
