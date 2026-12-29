"""Phase 4 Security Hardening verification tests (INQILAB-PHASE-04-SECURITY-HARDENING-01)."""

from __future__ import annotations

from pathlib import Path

from erasyntech_bff.asset_reports import render_csv, sanitize_cell_value
from erasyntech_bff.qr_codes import normalize_asset_code_for_qr
from erasyntech_bff.security import ROLE_PERMISSIONS, Permission, _SENSITIVE_KEYS

REPO_ROOT = Path(__file__).resolve().parents[2]
MOD_DIR = REPO_ROOT / "tryton-modules" / "inqilab_asset" / "inqilab_asset"


def test_sensitive_keys_redaction_list_complete() -> None:
    required = {
        "password",
        "token",
        "secret",
        "totp_secret",
        "recovery_code",
        "recovery_codes",
        "otp",
        "dsn",
        "authorization",
        "cookie",
        "csrf_token",
    }
    assert required <= _SENSITIVE_KEYS


def test_rbac_least_privilege_all_roles() -> None:
    # Viewer must never have any write, approve, delete, export, audit, or schedule-manage permission
    vwr = ROLE_PERMISSIONS["inqilab_read_only"]
    forbidden_for_viewer = {
        Permission.INVENTORY_WRITE,
        Permission.INVENTORY_WAREHOUSE_WRITE,
        Permission.INVENTORY_ADJUST_APPROVE,
        Permission.INVENTORY_TRANSFER_APPROVE,
        Permission.INVENTORY_AUDIT_READ,
        Permission.ASSET_WRITE,
        Permission.ASSET_ATTACH_UPLOAD,
        Permission.ASSET_ATTACH_DELETE,
        Permission.ASSET_REPORT_EXPORT,
        Permission.SUPPLIER_WRITE,
        Permission.PROCUREMENT_WRITE,
        Permission.PROCUREMENT_APPROVE,
        Permission.REPORT_SCHEDULE_MANAGE,
    }
    assert vwr.isdisjoint(forbidden_for_viewer)

    # Super Admin must not silently hold Inqilab mutation permissions
    sa = ROLE_PERMISSIONS["super_admin"]
    assert Permission.INVENTORY_WRITE not in sa
    assert Permission.ASSET_WRITE not in sa
    assert Permission.PROCUREMENT_APPROVE not in sa

    # CMS roles must not exist in ERP/Inqilab ROLE_PERMISSIONS
    for cms_role in ("cms_author", "cms_editor", "cms_reviewer", "cms_publisher"):
        assert cms_role not in ROLE_PERMISSIONS


def test_od04_zero_accounting_or_gl_dependencies_in_inqilab_asset() -> None:
    cfg = (MOD_DIR / "tryton.cfg").read_text(encoding="utf-8")
    for forbidden in ("account", "account_invoice", "account_asset", "purchase", "stock_supply"):
        assert forbidden not in cfg, f"Forbidden dependency found in tryton.cfg: {forbidden}"

    for py_file in MOD_DIR.glob("*.py"):
        src = py_file.read_text(encoding="utf-8")
        assert "account.move" not in src, f"GL reference in {py_file.name}"
        assert "account.invoice" not in src, f"Invoice reference in {py_file.name}"


def test_audit_models_are_append_only() -> None:
    asset_audit = (MOD_DIR / "assignment.py").read_text(encoding="utf-8")
    assert "AssetAuditLog" in asset_audit
    inv_audit = (MOD_DIR / "stock_control.py").read_text(encoding="utf-8")
    assert "InventoryAuditLog" in inv_audit
    assert "append-only and cannot be modified" in inv_audit
    assert "append-only and cannot be deleted" in inv_audit


def test_qr_and_export_injection_hardening() -> None:
    for bad in ("https://evil.test/x", "http://127.0.0.1", "a@b.com", "AST-1\r\nINJECT"):
        try:
            normalize_asset_code_for_qr(bad)
            raise AssertionError(f"Expected ValueError for {bad!r}")
        except ValueError:
            pass

    for payload in ("=1+1", "+cmd|' /C calc'!A0", "-2+3", "@SUM(1+1)", "\t=1"):
        sanitized = sanitize_cell_value(payload)
        assert sanitized.startswith("'"), f"Payload not neutralized: {payload!r} -> {sanitized!r}"
    csv_out = render_csv(["col"], [{"col": "=1+1"}])
    assert b"'=1+1" in csv_out
