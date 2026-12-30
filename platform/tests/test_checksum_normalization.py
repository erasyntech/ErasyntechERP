"""Regression test: SQL migration checksums are identical for LF and CRLF line endings."""

from __future__ import annotations

from pathlib import Path

from erasyntech_control.migrations import _checksum


def test_migration_checksum_normalizes_crlf_to_lf(tmp_path: Path) -> None:
    lf_sql = b"-- sample migration\nCREATE TABLE demo (id int);\n"
    crlf_sql = lf_sql.replace(b"\n", b"\r\n")

    lf_file = tmp_path / "001_lf.sql"
    crlf_file = tmp_path / "001_crlf.sql"
    lf_file.write_bytes(lf_sql)
    crlf_file.write_bytes(crlf_sql)

    assert _checksum(lf_file) == _checksum(crlf_file)
