"""Automated tests for INQILAB-PHASE-05A-DATABASE-BACKUP-RESTORE-VERIFICATION."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path
from unittest.mock import patch

import pytest

from erasyntech_bff.backup_dr import (
    BackupError,
    BackupSecurityError,
    backup_postgres_database,
    restore_postgres_database,
)


def _fake_pg_dump(cmd: list[str], env=None, capture_output=True, text=True, timeout=180):
    out_idx = cmd.index("-f") + 1
    Path(cmd[out_idx]).write_bytes(b"PGDMP-custom-format-payload")
    return subprocess.CompletedProcess(cmd, 0, "", "")


def _fake_pg_restore(cmd: list[str], env=None, capture_output=True, text=True, timeout=180):
    dump_path = Path(cmd[-1])
    assert dump_path.read_bytes() == b"PGDMP-custom-format-payload"
    return subprocess.CompletedProcess(cmd, 0, "", "")


def test_postgres_backup_encrypt_overwrite_guard_and_restore(tmp_path: Path) -> None:
    key = os.urandom(32)
    out_dir = tmp_path / "pg_backups"

    with patch("erasyntech_bff.backup_dr.subprocess.run", side_effect=_fake_pg_dump):
        art, manifest = backup_postgres_database(
            pg_dump_bin=Path("pg_dump"),
            host="127.0.0.1",
            port=5432,
            user="local_user",
            password="super-secret-password",
            dbname="disposable_local_src",
            key=key,
            backup_id="pg-bkp-001",
            output_dir=out_dir,
            pg_major_version=18,
            schema_version="8.0.15",
        )
    assert art.exists()
    assert b"PGDMP-custom-format-payload" not in art.read_bytes()
    assert not list(out_dir.glob("*.tmp"))

    # Refuse overwrite of existing backup artifact
    with pytest.raises(BackupError):
        backup_postgres_database(
            pg_dump_bin=Path("pg_dump"),
            host="127.0.0.1",
            port=5432,
            user="local_user",
            password="super-secret-password",
            dbname="disposable_local_src",
            key=key,
            backup_id="pg-bkp-001",
            output_dir=out_dir,
        )

    # Restore rejects protected targets (Production / Preview / Neon / Supabase)
    for target in ("production_db", "purple-forest-68820500", "supabase_prod"):
        with pytest.raises(BackupSecurityError):
            restore_postgres_database(
                pg_restore_bin=Path("pg_restore"),
                artifact_path=art,
                manifest=manifest,
                key=key,
                host="127.0.0.1",
                port=5432,
                user="local_user",
                password="pw",
                target_dbname=target,
            )

    # Restore rejects incompatible PG major version
    with pytest.raises(BackupError):
        restore_postgres_database(
            pg_restore_bin=Path("pg_restore"),
            artifact_path=art,
            manifest=manifest,
            key=key,
            host="127.0.0.1",
            port=5432,
            user="local_user",
            password="pw",
            target_dbname="disposable_local_rst",
            expected_pg_major=16,
        )

    # Restore rejects wrong key
    with pytest.raises(BackupSecurityError):
        restore_postgres_database(
            pg_restore_bin=Path("pg_restore"),
            artifact_path=art,
            manifest=manifest,
            key=os.urandom(32),
            host="127.0.0.1",
            port=5432,
            user="local_user",
            password="pw",
            target_dbname="disposable_local_rst",
        )

    # Valid restore into disposable target succeeds
    with patch("erasyntech_bff.backup_dr.subprocess.run", side_effect=_fake_pg_restore):
        res = restore_postgres_database(
            pg_restore_bin=Path("pg_restore"),
            artifact_path=art,
            manifest=manifest,
            key=key,
            host="127.0.0.1",
            port=5432,
            user="local_user",
            password="pw",
            target_dbname="disposable_local_rst",
        )
    assert res["status"] == "restored"
    assert res["returncode"] == 0
    assert res["target_dbname"] == "disposable_local_rst"


def test_postgres_backup_redacts_password_on_failure(tmp_path: Path) -> None:
    def _fail(cmd, env=None, capture_output=True, text=True, timeout=180):
        return subprocess.CompletedProcess(cmd, 1, "", "auth failed for topsecret123")

    with patch("erasyntech_bff.backup_dr.subprocess.run", side_effect=_fail):
        with pytest.raises(BackupError) as exc_info:
            backup_postgres_database(
                pg_dump_bin=Path("pg_dump"),
                host="127.0.0.1",
                port=5432,
                user="local_user",
                password="topsecret123",
                dbname="disposable_local_src",
                key=os.urandom(32),
                backup_id="pg-fail-01",
                output_dir=tmp_path,
            )
    assert "topsecret123" not in str(exc_info.value)
    assert "[REDACTED]" in str(exc_info.value)
