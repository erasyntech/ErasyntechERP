"""Runtime FastAPI TestClient tests for platform-wide Super Admin audit access."""

from __future__ import annotations

from uuid import UUID

from fastapi.testclient import TestClient

from erasyntech_bff.app import create_bff_app
from erasyntech_bff.security import PlatformPermission, ServerSessionStore

TENANT_A = UUID("11111111-1111-1111-1111-111111111111")
TENANT_B = UUID("22222222-2222-2222-2222-222222222222")


class _StubCP:
    def resolve_tenant_db(self, principal, tenant_id: UUID) -> str:
        assert tenant_id in principal.tenant_ids
        return f"db_{tenant_id.hex[:8]}"

    def check_entitlement(self, tenant_id: UUID, module_code: str) -> bool:
        return True

    def is_healthy(self) -> bool:
        return True


class _StubTryton:
    def list_asset_audit_events(self, db_name, user_id, **kwargs):
        return {"items": [{"tenant_db": db_name, "id": 1}], "total": 1}


def _make_client_and_store() -> tuple[TestClient, ServerSessionStore]:
    store = ServerSessionStore()
    app = create_bff_app(
        control_plane=_StubCP(),
        tryton=_StubTryton(),
        session_store=store,
    )
    return TestClient(app), store


def _create_session(
    store: ServerSessionStore,
    *,
    subject: str,
    role_name: str,
    mfa_required: bool = True,
    mfa_verified: bool = True,
    platform_permissions: frozenset[PlatformPermission] = frozenset(
        {PlatformPermission.SECURITY_AUDIT_READ}
    ),
) -> str:
    sess = store.create(
        subject=subject,
        display_name=subject,
        role_name=role_name,
        permissions=frozenset(),
        tenant_id=TENANT_A,
        tenant_ids=frozenset({TENANT_A}),
        company_id=1,
        allowed_company_ids=frozenset({1}),
        tryton_user_id=1,
        mfa_required=mfa_required,
        mfa_verified=mfa_verified,
        platform_permissions=platform_permissions,
    )
    return sess.session_id


def test_sa_primary_and_sa_breakglass_access_both_tenants() -> None:
    client, store = _make_client_and_store()
    for subject in ("sa_primary", "sa_breakglass"):
        sid = _create_session(store, subject=subject, role_name="super_admin")
        for tid in (TENANT_A, TENANT_B):
            r = client.get(
                f"/api/v1/admin/audit/inqilab?tenant_id={tid}",
                cookies={"erasyntech_session": sid},
            )
            assert r.status_code == 200, f"{subject} failed for {tid}: {r.text}"
            assert r.json()["items"][0]["tenant_db"] == f"db_{tid.hex[:8]}"


def test_inqilab_manager_denied_on_second_tenant() -> None:
    client, store = _make_client_and_store()
    sid = _create_session(
        store, subject="inqilab_manager", role_name="inqilab_manager"
    )
    r_b = client.get(
        f"/api/v1/admin/audit/inqilab?tenant_id={TENANT_B}",
        cookies={"erasyntech_session": sid},
    )
    assert r_b.status_code == 403


def test_unverified_mfa_and_missing_permission_and_unauth() -> None:
    client, store = _make_client_and_store()
    assert client.get(f"/api/v1/admin/audit/inqilab?tenant_id={TENANT_A}").status_code == 401

    sid_no_mfa = _create_session(
        store,
        subject="sa_primary",
        role_name="super_admin",
        mfa_required=True,
        mfa_verified=False,
    )
    assert (
        client.get(
            f"/api/v1/admin/audit/inqilab?tenant_id={TENANT_B}",
            cookies={"erasyntech_session": sid_no_mfa},
        ).status_code
        == 403
    )

    sid_no_perm = _create_session(
        store,
        subject="sa_primary",
        role_name="super_admin",
        platform_permissions=frozenset(),
    )
    assert (
        client.get(
            f"/api/v1/admin/audit/inqilab?tenant_id={TENANT_B}",
            cookies={"erasyntech_session": sid_no_perm},
        ).status_code
        == 403
    )
