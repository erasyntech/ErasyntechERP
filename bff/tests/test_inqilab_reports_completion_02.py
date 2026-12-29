"""Tests for INQILAB-PREVIEW-REPORTS-COMPLETION-02: PDF export & location-summary report."""

from __future__ import annotations

from erasyntech_bff.asset_reports import (
    REPORT_RUNNERS,
    render_pdf,
    sanitize_cell_value,
)


def test_location_summary_registered():
    assert "location-summary" in REPORT_RUNNERS
    assert len(REPORT_RUNNERS) == 8


def test_render_pdf_empty_and_multipage_and_sanitization():
    empty_pdf = render_pdf("Empty Report", ["col_a", "col_b"], [], company_label="Company #1")
    assert empty_pdf.startswith(b"%PDF-1.4\n")
    assert empty_pdf.rstrip().endswith(b"%%EOF")
    assert b"Page 1 of 1" in empty_pdf
    assert b"No matching records" in empty_pdf
    assert b"Company #1" in empty_pdf

    rows = [{"asset_code": f"AST-{i:04d}", "name": f"=HYPERLINK({i})"} for i in range(45)]
    multi_pdf = render_pdf("Asset Register", ["asset_code", "name"], rows, company_label="Preview Co")
    assert multi_pdf.startswith(b"%PDF-1.4\n")
    assert b"Page 1 of 2" in multi_pdf
    assert b"Page 2 of 2" in multi_pdf
    assert b"'=HYPERLINK" in multi_pdf
    assert sanitize_cell_value("=SUM(A1)") == "'=SUM(A1)"
