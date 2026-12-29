"""Regression tests for INQILAB-PREVIEW-ASSET-REGISTER-DATA-MAPPING-FIX-01."""

from __future__ import annotations

from pathlib import Path


def test_list_physical_assets_uses_serialize_asset_not_list_records():
    adapter_src = Path(
        r"D:\Erasyntech-ERP\bff\erasyntech_bff\tryton_adapter.py"
    ).read_text(encoding="utf-8")
    # Single consolidated definition must serialize category/location via _serialize_asset
    assert adapter_src.count('"items": [self._serialize_asset(r) for r in records]') == 1
    assert 'self.list_records(\n            db_name,\n            user_id,\n            company_id,\n            "inqilab.asset",' not in adapter_src


def test_assets_page_never_renders_undefined_for_category_or_location():
    page_src = Path(
        r"D:\Erasyntech-ERP\frontend\src\app\(app)\workspace\inqilab\assets\page.tsx"
    ).read_text(encoding="utf-8")
    assert "cat && typeof cat === \"object\" && cat.name" in page_src
    assert "loc && typeof loc === \"object\" && loc.name" in page_src
