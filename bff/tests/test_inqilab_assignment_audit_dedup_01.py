"""Regression tests for INQILAB-PREVIEW-ASSIGNMENT-AUDIT-DUPLICATE-FIX-01."""

from __future__ import annotations

from pathlib import Path


def test_tryton_adapter_skips_orm_audit_on_explicit_audit_transitions():
    adapter_src = Path(
        r"D:\Erasyntech-ERP\bff\erasyntech_bff\tryton_adapter.py"
    ).read_text(encoding="utf-8")

    # Zero bare workflow transitions left without _skip_asset_audit=True
    assert "set_context(_allow_assignment_state=True)" not in adapter_src
    assert "set_context(_allow_transfer_state=True)" not in adapter_src
    assert "set_context(_allow_maintenance_state=True)" not in adapter_src

    assert adapter_src.count("set_context(_allow_assignment_state=True, _skip_asset_audit=True)") == 4
    assert adapter_src.count("set_context(_allow_transfer_state=True, _skip_asset_audit=True)") == 3
    assert adapter_src.count("set_context(_allow_maintenance_state=True, _skip_asset_audit=True)") == 5
