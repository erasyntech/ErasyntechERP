"""Automated tests for INQILAB-PHASE-05-BACKUP-RESTORE-DISASTER-RECOVERY-01."""

from __future__ import annotations

import os
from pathlib import Path

import pytest

from erasyntech_bff.backup_dr import (
    BackupError,
    BackupSecurityError,
    assert_disposable_restore_target,
    backup_attachment_bundle,
    create_backup_manifest,
    decrypt_backup_bytes,
    encrypt_backup_bytes,
    restore_attachment_bundle,
    sha256_bytes,
    verify_attachment_consistency,
    verify_backup_artifact,
)


def test_encrypt_decrypt_wrong_key_tamper_and_incomplete() -> None:
    key = os.urandom(32)
    wrong_key = os.urandom(32)
    payload = b"PGDMP-synthetic-backup-data"

    enc = encrypt_backup_bytes(payload, key, backup_id="bkp-001")
    assert payload not in enc
    assert decrypt_backup_bytes(enc, key, backup_id="bkp-001") == payload

    with pytest.raises(BackupSecurityError):
        decrypt_backup_bytes(enc, wrong_key, backup_id="bkp-001")

    with pytest.raises(BackupSecurityError):
        decrypt_backup_bytes(enc, key, backup_id="wrong-id")

    # Tampered ciphertext
    tampered = bytearray(enc)
    tampered[-1] ^= 0xFF
    with pytest.raises(BackupSecurityError):
        decrypt_backup_bytes(bytes(tampered), key, backup_id="bkp-001")

    # Incomplete/truncated backup
    with pytest.raises(BackupSecurityError):
        decrypt_backup_bytes(enc[:10], key, backup_id="bkp-001")

    # Bad key length
    with pytest.raises(BackupSecurityError):
        encrypt_backup_bytes(payload, b"short", backup_id="bkp-001")


def test_restore_target_guard_blocks_production_and_preview() -> None:
    for bad in (
        "production-db",
        "supabase-prod",
        "purple-forest-68820500",
        "delicate-dust-43077653",
        "ep-example.neon.tech",
        "arbitrary_name",
    ):
        with pytest.raises(BackupSecurityError):
            assert_disposable_restore_target(bad)

    for ok in ("disposable_test_db", "inqilab_local_rst_20261228", "scratch_restore"):
        assert_disposable_restore_target(ok)


def test_manifest_checksum_version_and_credential_leak_guards(tmp_path: Path) -> None:
    art = tmp_path / "bkp.enc"
    art.write_bytes(b"encrypted-content")
    with pytest.raises(BackupSecurityError):
        create_backup_manifest(
            backup_id="b1",
            artifact_path=art,
            db_label="postgresql://user:secret@host/db",
            pg_major_version=18,
            schema_version="8.0.15",
        )

    m = create_backup_manifest(
        backup_id="b1",
        artifact_path=art,
        db_label="disposable_local_src",
        pg_major_version=18,
        schema_version="8.0.15",
    )
    verify_backup_artifact(art, m, expected_pg_major=18)

    with pytest.raises(BackupError):
        verify_backup_artifact(art, m, expected_pg_major=16)

    art.write_bytes(b"corrupted-content")
    with pytest.raises(BackupSecurityError):
        verify_backup_artifact(art, m)


def test_attachment_backup_restore_and_temp_cleanup(tmp_path: Path) -> None:
    key = os.urandom(32)
    objects = {
        "tenant-a/company-1/asset-4/photo.png": b"PNGDATA-1",
        "tenant-a/company-1/asset-4/invoice.pdf": b"PDFDATA-2",
    }
    out_dir = tmp_path / "backups"
    art_path, manifest = backup_attachment_bundle(
        objects, key, backup_id="att-bkp-01", output_dir=out_dir
    )
    assert art_path.exists()
    assert not list(out_dir.glob("*.tmp"))

    restored = restore_attachment_bundle(
        art_path, manifest, key, target_label="disposable_restore_test"
    )
    assert restored == objects

    with pytest.raises(BackupSecurityError):
        restore_attachment_bundle(art_path, manifest, key, target_label="production-bucket")


def test_attachment_consistency_detection_read_only() -> None:
    data_a = b"hello-world"
    storage = {
        "k1": data_a,
        "k-orphan": b"orphan",
        "k-bad-sum": b"actual",
    }
    db_recs = [
        {"storage_object_key": "k1", "file_size": len(data_a), "sha256_checksum": sha256_bytes(data_a)},
        {"storage_object_key": "k-missing", "file_size": 10, "sha256_checksum": "abc"},
        {"storage_object_key": "k-bad-sum", "file_size": len(b"actual"), "sha256_checksum": "wrong"},
        {"storage_object_key": "k1", "file_size": len(data_a), "sha256_checksum": sha256_bytes(data_a)},
    ]
    res = verify_attachment_consistency(db_recs, storage)
    assert res["consistent"] is False
    assert res["missing_objects"] == ["k-missing"]
    assert res["orphan_objects"] == ["k-orphan"]
    assert res["checksum_mismatches"] == ["k-bad-sum"]
    assert res["duplicate_keys"] == ["k1"]

    clean = verify_attachment_consistency(
        [{"storage_object_key": "k1", "file_size": len(data_a), "sha256_checksum": sha256_bytes(data_a)}],
        {"k1": data_a},
    )
    assert clean["consistent"] is True
