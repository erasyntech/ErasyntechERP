"""Focused tests for INQILAB-LAUNCH-03: Super Admin perms, audit API, connect_timeout."""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace
from typing import Any
from uuid import UUID

import pytest
from fastapi.testclient import TestClient

from erasyntech_bff.app import ControlPlaneBackend, TenantAccessDenied, create_bff_app
from erasyntech_bff.asset_storage import InMemoryAssetStorageBackend
from erasyntech_bff.hosted_app import HostedConfigError, _resolve_tenant_database_uri
from erasyntech_bff.mfa import PRIVILEGED_MFA_ROLES
from erasyntech_bff.platform_permissions import (
    PlatformPermission,
    resolve_platform_permissions,
)
from erasyntech_bff.security import ROLE_PERMISSIONS, Permission, ServerSessionStore
from erasyntech_bff.tryton_adapter import TrytonAdapter

TENANT_A = UUID("11111111-1111-1111-1111-111111111111")
TENANT_B = UUID("22222222-2222-2222-2222-222222222222")


class _StubControlPlane(ControlPlaneBackend):
    def __init__(self, entitled: dict[UUID, frozenset[str]]) -> None:
        self._entitled = entitled

    def authenticate_account(self, email: str, password: str):
        raise PermissionError("Not used")

    def resolve_tenant_db(self, principal: Any, tenant_id: UUID) -> str:
        if tenant_id not in principal.tenant_ids:
            raise TenantAccessDenied("Tenant access denied")
        return f"db_{str(tenant_id)[:8]}"

    def check_entitlement(self, tenant_id: UUID, module_code: str) -> bool:
        return module_code in self._entitled.get(tenant_id, frozenset())

    def is_healthy(self) -> bool:
        return True


class _StubTryton(TrytonAdapter):
    def __init__(self) -> None:
        super().__init__(Path("/tmp/nonexistent-trytond.conf"))
        self.last_audit_call: dict[str, Any] | None = None

    def list_records(self, *args, **kwargs):
        return {"items": [], "total": 0, "offset": 0, "limit": 50}

    def list_asset_audit_events(
        self,
        db_name: str,
        user_id: int,
        *,
        company_id: int | None = None,
        asset_id: int | None = None,
        event_type: str | None = None,
        occurred_from: Any = None,
        occurred_to: Any = None,
        offset: int = 0,
        limit: int = 50,
    ) -> dict[str, Any]:
        self.last_audit_call = {
            "db_name": db_name,
            "user_id": user_id,
            "company_id": company_id,
            "asset_id": asset_id,
            "event_type": event_type,
            "occurred_from": occurred_from,
            "occurred_to": occurred_to,
            "offset": offset,
            "limit": limit,
        }
        return {
            "items": [
                {
                    "id": 9,
                    "company_id": company_id or 1,
                    "asset_id": asset_id or 3,
                    "event_type": event_type or "asset_registered",
                    "actor": "manager@inqilab.test",
                    "assignment_id": None,
                    "transfer_id": None,
                    "maintenance_id": None,
                    "attachment_id": None,
                    "detail": "Registered Grand Piano",
                    "occurred_at": "2026-12-22T06:00:00",
                }
            ],
            "total": 1,
            "offset": offset,
            "limit": limit,
        }


def _make_app_and_session(
    *,
    role: str,
    tenant_ids: frozenset[UUID] = frozenset({TENANT_A}),
    entitled: dict[UUID, frozenset[str]] | None = None,
    mfa_required: bool = False,
    mfa_verified: bool = True,
):
    sessions = ServerSessionStore()
    sess = sessions.create(
        subject=f"{role}@erasyntech.test",
        display_name=role,
        role_name=role,
        permissions=ROLE_PERMISSIONS.get(role, frozenset()),
        tenant_id=next(iter(tenant_ids)),
        tenant_ids=tenant_ids,
        company_id=1,
        allowed_company_ids=frozenset({1}),
        tryton_user_id=1,
        mfa_required=mfa_required,
        mfa_verified=mfa_verified,
        platform_permissions=resolve_platform_permissions(role),
    )
    tryton = _StubTryton()
    cp = _StubControlPlane(entitled or {TENANT_A: frozenset({"MOD-04", "MOD-21"})})
    app = create_bff_app(
        control_plane=cp,
        tryton=tryton,
        session_store=sessions,
        asset_storage=InMemoryAssetStorageBackend(),
        environment="development",
    )
    return TestClient(app), sess, tryton


def test_super_admin_permissions_are_explicit_and_mfa_protected() -> None:
    assert "super_admin" in PRIVILEGED_MFA_ROLES
    perms = ROLE_PERMISSIONS["super_admin"]
    assert Permission.ADMIN_USERS_READ in perms
    assert Permission.COMPANY_READ in perms
    assert Permission.DASHBOARD_READ in perms
    assert Permission.PRODUCT_WRITE not in perms
    assert Permission.ACCOUNTING_WRITE not in perms
    assert Permission.SALE_WRITE not in perms
    assert Permission.ASSET_WRITE not in perms

    platform_perms = resolve_platform_permissions("super_admin")
    assert PlatformPermission.SECURITY_AUDIT_READ in platform_perms
    for non_super in (
        "tenant_admin",
        "platform_operator",
        "erp_operator",
        "read_only_viewer",
        "inqilab_manager",
        "inqilab_read_only",
        "cms_publisher",
    ):
        assert PlatformPermission.SECURITY_AUDIT_READ not in resolve_platform_permissions(
            non_super
        )


def test_super_admin_can_access_admin_overview_and_users() -> None:
    client, sess, _ = _make_app_and_session(role="super_admin")
    client.cookies.set("erasyntech_session", sess.session_id)
    assert client.get("/api/v1/admin/overview").status_code == 200
    assert client.get("/api/v1/admin/users").status_code == 200


def test_audit_api_denies_unauthenticated() -> None:
    client, _, _ = _make_app_and_session(role="super_admin")
    assert client.get("/api/v1/admin/audit/inqilab").status_code == 401


def test_audit_api_denies_unverified_mfa() -> None:
    client, sess, _ = _make_app_and_session(
        role="super_admin", mfa_required=True, mfa_verified=False
    )
    client.cookies.set("erasyntech_session", sess.session_id)
    assert client.get("/api/v1/admin/audit/inqilab").status_code == 403


@pytest.mark.parametrize(
    "role",
    [
        "tenant_admin",
        "platform_operator",
        "erp_operator",
        "read_only_viewer",
        "inqilab_manager",
        "inqilab_read_only",
        "cms_publisher",
    ],
)
def test_audit_api_denies_non_super_admin_roles(role: str) -> None:
    client, sess, _ = _make_app_and_session(role=role)
    client.cookies.set("erasyntech_session", sess.session_id)
    assert client.get("/api/v1/admin/audit/inqilab").status_code == 403


def test_audit_api_enforces_tenant_isolation_and_entitlement() -> None:
    client, sess, _ = _make_app_and_session(
        role="super_admin",
        tenant_ids=frozenset({TENANT_A}),
        entitled={TENANT_A: frozenset({"MOD-04"})},
    )
    client.cookies.set("erasyntech_session", sess.session_id)
    # Unauthorized tenant
    assert (
        client.get(f"/api/v1/admin/audit/inqilab?tenant_id={TENANT_B}").status_code == 403
    )
    # Authorized tenant without MOD-21 entitlement
    assert (
        client.get(f"/api/v1/admin/audit/inqilab?tenant_id={TENANT_A}").status_code == 403
    )


def test_audit_api_filters_pagination_and_read_only() -> None:
    client, sess, tryton = _make_app_and_session(role="super_admin")
    client.cookies.set("erasyntech_session", sess.session_id)

    res = client.get(
        "/api/v1/admin/audit/inqilab",
        params={
            "tenant_id": str(TENANT_A),
            "company_id": 1,
            "asset_id": 3,
            "event_type": "asset_registered",
            "occurred_from": "2026-12-01T00:00:00Z",
            "occurred_to": "2026-12-31T23:59:59Z",
            "offset": 10,
            "limit": 25,
        },
    )
    assert res.status_code == 200
    body = res.json()
    assert body["source"] == "inqilab.asset.audit"
    assert body["tenant_id"] == str(TENANT_A)
    assert body["total"] == 1
    assert tryton.last_audit_call is not None
    assert tryton.last_audit_call["offset"] == 10
    assert tryton.last_audit_call["limit"] == 25
    assert tryton.last_audit_call["event_type"] == "asset_registered"

    # Invalid date range
    bad_range = client.get(
        "/api/v1/admin/audit/inqilab",
        params={
            "occurred_from": "2026-12-31T00:00:00Z",
            "occurred_to": "2026-12-01T00:00:00Z",
        },
    )
    assert bad_range.status_code == 400

    # Bounded pagination
    assert client.get("/api/v1/admin/audit/inqilab?limit=201").status_code == 422
    assert client.get("/api/v1/admin/audit/inqilab?offset=-1").status_code == 422

    # Read-only endpoint
    assert client.post("/api/v1/admin/audit/inqilab").status_code == 405
    assert client.delete("/api/v1/admin/audit/inqilab").status_code == 405


def test_hosted_tryton_uri_includes_connect_timeout_and_preserves_ssl() -> None:
    account_directory = {
        "user@example.test": ("inqilab_manager", frozenset({TENANT_A}), TENANT_A, "user")
    }
    fake_conn = SimpleNamespace(
        host="aws-0-ap-southeast-1.pooler.supabase.com",
        port=5432,
        database_name="postgres",
        db_user="postgres.ref",
        ssl_mode="require",
        encrypted_password_ref="env://INQILAB_SUPABASE_DB_PASSWORD",
    )

    class _FakeSecretStore:
        def retrieve(self, ref: str) -> str:
            assert ref == "env://INQILAB_SUPABASE_DB_PASSWORD"
            return "fake-pass"

    uri = _resolve_tenant_database_uri(
        {"ERASYNTECH_ENV": "demo"},
        "postgresql://fake/control",
        account_directory,
        connection_fetcher=lambda dsn, tid: fake_conn,
        secret_store=_FakeSecretStore(),
    )
    assert "sslmode=require" in uri
    assert "connect_timeout=5" in uri

    with pytest.raises(HostedConfigError, match="retired"):
        _resolve_tenant_database_uri(
            {"ERASYNTECH_ENV": "demo", "ERASYNTECH_TENANT_DB_HOST": "evil.example"},
            "postgresql://fake/control",
            account_directory,
            connection_fetcher=lambda dsn, tid: fake_conn,
            secret_store=_FakeSecretStore(),
        )


def test_audit_detail_sanitization_redacts_secrets_and_preserves_metadata() -> None:
    # Empty and None preserved
    assert TrytonAdapter.sanitize_audit_detail(None) is None
    assert TrytonAdapter.sanitize_audit_detail("") == ""

    # Ordinary operational details preserved intact
    ordinary = "category=photo;filename=grand_piano.jpg;size=2048"
    assert TrytonAdapter.sanitize_audit_detail(ordinary) == ordinary
    ordinary_assign = "employee=42;effective_date=2026-12-22"
    assert TrytonAdapter.sanitize_audit_detail(ordinary_assign) == ordinary_assign

    # Database connection strings redacted
    dsn = "Failed after postgresql://admin:supersecret@db.example:5432/prod?sslmode=require"
    redacted_dsn = TrytonAdapter.sanitize_audit_detail(dsn)
    assert redacted_dsn is not None
    assert "supersecret" not in redacted_dsn
    assert "db.example" not in redacted_dsn
    assert "[REDACTED_URI]" in redacted_dsn

    # Bearer tokens redacted
    bearer = "Header was Bearer eyJhbGciOiJIUzI1NiJ9.abcdef.ghijkl"
    redacted_bearer = TrytonAdapter.sanitize_audit_detail(bearer)
    assert redacted_bearer is not None
    assert "eyJhbGciOiJIUzI1NiJ9" not in redacted_bearer
    assert "Bearer [REDACTED]" in redacted_bearer

    # Key-value secret assignments redacted
    kv = "password=MySecretPass1; api_key: abc123xyz, token=tok_999 service_role_key=srk_888"
    redacted_kv = TrytonAdapter.sanitize_audit_detail(kv)
    assert redacted_kv is not None
    for secret in ("MySecretPass1", "abc123xyz", "tok_999", "srk_888"):
        assert secret not in redacted_kv
    assert redacted_kv.count("[REDACTED]") >= 4

    # Supabase secret key and JWT redacted
    sb = "sb_secret_very_private_token_123 and eyJhbGciOi.payloadPart.sigPart"
    redacted_sb = TrytonAdapter.sanitize_audit_detail(sb)
    assert redacted_sb is not None
    assert "sb_secret_very_private_token_123" not in redacted_sb
    assert "payloadPart" not in redacted_sb
    assert "[REDACTED_KEY]" in redacted_sb
    assert "[REDACTED_JWT]" in redacted_sb

    # Long text truncated to documented maximum
    long_text = "x" * (TrytonAdapter.MAX_AUDIT_DETAIL_LENGTH + 150)
    truncated = TrytonAdapter.sanitize_audit_detail(long_text)
    assert truncated is not None
    assert len(truncated) == TrytonAdapter.MAX_AUDIT_DETAIL_LENGTH
    assert truncated.endswith("...[truncated]")

    # Serializer applies sanitization without mutating persisted record
    fake_rec = SimpleNamespace(
        id=1,
        asset=SimpleNamespace(id=5),
        event_type="attachment_deleted",
        actor_subject="admin@inqilab.test",
        assignment=None,
        transfer=None,
        maintenance=None,
        attachment=SimpleNamespace(id=7),
        detail="Removed reason password=TopSecretValue!",
        occurred_at=None,
    )
    serialized = TrytonAdapter._serialize_asset_audit(fake_rec)
    assert "TopSecretValue!" not in serialized["detail"]
    assert "[REDACTED]" in serialized["detail"]
    assert fake_rec.detail == "Removed reason password=TopSecretValue!"
