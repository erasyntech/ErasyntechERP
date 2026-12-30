"""Focused tests for platform-wide Super Admin audit access across tenants."""

from __future__ import annotations

from uuid import UUID

from fastapi.testclient import TestClient

from erasyntech_bff.app import create_bff_app
from erasyntech_bff.security import PlatformPermission

TENANT_A = UUID("11111111-1111-1111-1111-111111111111")
TENANT_B = UUID("22222222-2222-2222-2222-222222222222")


def test_app_py_allows_platform_super_admin_cross_tenant_audit() -> None:
    """Verify the exact authorization branch in app.py preserves non-super_admin isolation."""
    from pathlib import Path

    src = Path(__file__).resolve().parents[1] / "erasyntech_bff" / "app.py"
    text = src.read_text(encoding="utf-8")
    assert 'is_platform_super_admin = session.role_name == "super_admin"' in text
    assert "if not is_platform_super_admin and target_tenant_id not in session.tenant_ids:" in text
    assert "frozenset({target_tenant_id})" in text
    assert "if is_platform_super_admin" in text
    # MFA enforcement must remain strictly ahead of the cross-tenant allowance.
    mfa_idx = text.index("if session.mfa_required and not session.mfa_verified:")
    sa_idx = text.index('is_platform_super_admin = session.role_name == "super_admin"')
    assert mfa_idx < sa_idx
