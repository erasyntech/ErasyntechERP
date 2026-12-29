"""Phase 5 Backup, Restore & Disaster Recovery utilities (local/disposable safe).

Uses AES-256-GCM authenticated encryption (via `cryptography`), SHA-256 manifests,
strict fail-closed target guards (blocking Production/Preview/Supabase targets by
default), and read-only DB-to-attachment consistency verification.

Never logs encryption keys, DSNs, passwords, tokens, or signed URLs.
"""

from __future__ import annotations

import hashlib
import io
import json
import os
import subprocess
import tarfile
import tempfile
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

MAGIC = b"ERADR1\x00\x01"
NONCE_LEN = 12
KEY_LEN = 32
_FORBIDDEN_TARGET_MARKERS = ("prod", "production", "supabase", "render", "neon.tech", "purple-forest", "delicate-dust")


class BackupError(RuntimeError):
    """Generic backup/restore error (never contains secrets)."""


class BackupSecurityError(BackupError):
    """Raised on encryption, key, tampering, or unauthorized target violation."""


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _validate_key(key: bytes) -> bytes:
    if not isinstance(key, (bytes, bytearray)) or len(key) != KEY_LEN:
        raise BackupSecurityError(f"Backup encryption key must be exactly {KEY_LEN} bytes (AES-256).")
    return bytes(key)


def assert_disposable_restore_target(target_name: str, *, allow_non_disposable: bool = False) -> None:
    """Fail-closed guard preventing accidental restore to Production or Preview targets."""
    cleaned = (target_name or "").strip().lower()
    if not cleaned:
        raise BackupSecurityError("Restore target name is required.")
    if allow_non_disposable:
        return
    for marker in _FORBIDDEN_TARGET_MARKERS:
        if marker in cleaned:
            raise BackupSecurityError(
                f"Restore blocked: target '{target_name}' matches protected marker '{marker}'."
            )
    if not any(tag in cleaned for tag in ("disposable", "test", "tmp", "local_rst", "scratch")):
        raise BackupSecurityError(
            f"Restore blocked: target '{target_name}' is not marked as a disposable test target."
        )


def encrypt_backup_bytes(plaintext: bytes, key: bytes, *, backup_id: str) -> bytes:
    """Encrypt backup bytes using AES-256-GCM bound to backup_id via AAD."""
    k = _validate_key(key)
    nonce = os.urandom(NONCE_LEN)
    aad = backup_id.encode("utf-8")
    ct = AESGCM(k).encrypt(nonce, plaintext, aad)
    return MAGIC + nonce + ct


def decrypt_backup_bytes(blob: bytes, key: bytes, *, backup_id: str) -> bytes:
    """Decrypt and authenticate an AES-256-GCM backup artifact."""
    k = _validate_key(key)
    if not blob.startswith(MAGIC) or len(blob) <= len(MAGIC) + NONCE_LEN + 16:
        raise BackupSecurityError("Corrupted or incomplete encrypted backup artifact.")
    nonce_start = len(MAGIC)
    nonce_end = nonce_start + NONCE_LEN
    nonce = blob[nonce_start:nonce_end]
    ct = blob[nonce_end:]
    aad = backup_id.encode("utf-8")
    try:
        return AESGCM(k).decrypt(nonce, ct, aad)
    except InvalidTag as exc:
        raise BackupSecurityError(
            "Backup authentication failed: wrong key, wrong backup_id, or tampered artifact."
        ) from exc


@dataclass(frozen=True)
class BackupManifest:
    backup_id: str
    created_at_utc: str
    artifact_filename: str
    artifact_size_bytes: int
    artifact_sha256: str
    db_label: str
    pg_major_version: int
    schema_version: str
    backup_format: str
    encrypted: bool
    attachment_count: int = 0


def create_backup_manifest(
    *,
    backup_id: str,
    artifact_path: Path,
    db_label: str,
    pg_major_version: int,
    schema_version: str,
    backup_format: str = "pg_dump-fc+aes256gcm",
    attachment_count: int = 0,
) -> BackupManifest:
    raw = artifact_path.read_bytes()
    if len(raw) == 0:
        raise BackupError("Cannot create manifest for empty backup artifact.")
    # Reject credential leakage in db_label
    low = db_label.lower()
    if "://" in low or "password=" in low or "@" in low:
        raise BackupSecurityError("Manifest db_label must not contain connection strings or credentials.")
    return BackupManifest(
        backup_id=backup_id,
        created_at_utc=datetime.now(timezone.utc).isoformat(),
        artifact_filename=artifact_path.name,
        artifact_size_bytes=len(raw),
        artifact_sha256=sha256_bytes(raw),
        db_label=db_label,
        pg_major_version=pg_major_version,
        schema_version=schema_version,
        backup_format=backup_format,
        encrypted=True,
        attachment_count=attachment_count,
    )


def verify_backup_artifact(
    artifact_path: Path,
    manifest: BackupManifest,
    *,
    expected_pg_major: int | None = None,
) -> None:
    if not artifact_path.exists():
        raise BackupError(f"Backup artifact missing: {artifact_path.name}")
    raw = artifact_path.read_bytes()
    if len(raw) != manifest.artifact_size_bytes:
        raise BackupSecurityError("Backup artifact size mismatch (incomplete or tampered).")
    if sha256_bytes(raw) != manifest.artifact_sha256:
        raise BackupSecurityError("Backup artifact SHA-256 mismatch (corrupted or tampered).")
    if expected_pg_major is not None and manifest.pg_major_version != expected_pg_major:
        raise BackupError(
            f"Incompatible PostgreSQL major version: backup={manifest.pg_major_version}, target={expected_pg_major}"
        )


def verify_attachment_consistency(
    db_records: list[dict[str, Any]],
    storage_objects: dict[str, bytes],
) -> dict[str, Any]:
    """Strictly read-only consistency check between DB attachment metadata and storage objects."""
    missing_objects: list[str] = []
    checksum_mismatches: list[str] = []
    size_mismatches: list[str] = []
    duplicate_keys: list[str] = []
    seen_keys: set[str] = set()

    for rec in db_records:
        key = str(rec["storage_object_key"])
        if key in seen_keys:
            duplicate_keys.append(key)
        seen_keys.add(key)
        if key not in storage_objects:
            missing_objects.append(key)
            continue
        blob = storage_objects[key]
        if rec.get("file_size") is not None and len(blob) != int(rec["file_size"]):
            size_mismatches.append(key)
        if rec.get("sha256_checksum") and sha256_bytes(blob) != str(rec["sha256_checksum"]):
            checksum_mismatches.append(key)

    orphan_objects = sorted(set(storage_objects.keys()) - seen_keys)
    is_clean = not any(
        [missing_objects, checksum_mismatches, size_mismatches, duplicate_keys, orphan_objects]
    )
    return {
        "consistent": is_clean,
        "db_record_count": len(db_records),
        "storage_object_count": len(storage_objects),
        "missing_objects": sorted(missing_objects),
        "orphan_objects": orphan_objects,
        "checksum_mismatches": sorted(checksum_mismatches),
        "size_mismatches": sorted(size_mismatches),
        "duplicate_keys": sorted(set(duplicate_keys)),
    }


def backup_attachment_bundle(
    storage_objects: dict[str, bytes],
    key: bytes,
    *,
    backup_id: str,
    output_dir: Path,
    db_label: str = "disposable_local_test",
    pg_major_version: int = 18,
    schema_version: str = "8.0.15",
) -> tuple[Path, BackupManifest]:
    """Bundle private attachment objects into an AES-256-GCM encrypted tar archive + manifest."""
    output_dir.mkdir(parents=True, exist_ok=True)
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w:gz") as tf:
        for obj_key, data in sorted(storage_objects.items()):
            info = tarfile.TarInfo(name=obj_key.lstrip("/"))
            info.size = len(data)
            tf.addfile(info, io.BytesIO(data))
    enc = encrypt_backup_bytes(buf.getvalue(), key, backup_id=backup_id)
    artifact_path = output_dir / f"{backup_id}.tar.gz.enc"
    tmp_path = output_dir / f".{backup_id}.tmp"
    try:
        tmp_path.write_bytes(enc)
        tmp_path.replace(artifact_path)
    finally:
        if tmp_path.exists():
            tmp_path.unlink()

    manifest = create_backup_manifest(
        backup_id=backup_id,
        artifact_path=artifact_path,
        db_label=db_label,
        pg_major_version=pg_major_version,
        schema_version=schema_version,
        backup_format="tar.gz+aes256gcm",
        attachment_count=len(storage_objects),
    )
    manifest_path = output_dir / f"{backup_id}.manifest.json"
    manifest_path.write_text(json.dumps(asdict(manifest), indent=2), encoding="utf-8")
    return artifact_path, manifest


def restore_attachment_bundle(
    artifact_path: Path,
    manifest: BackupManifest,
    key: bytes,
    *,
    target_label: str,
) -> dict[str, bytes]:
    """Verify target guard, manifest, SHA-256, and AES-GCM tag before extracting objects."""
    assert_disposable_restore_target(target_label)
    verify_backup_artifact(artifact_path, manifest)
    plaintext = decrypt_backup_bytes(artifact_path.read_bytes(), key, backup_id=manifest.backup_id)
    restored: dict[str, bytes] = {}
    with tarfile.open(fileobj=io.BytesIO(plaintext), mode="r:gz") as tf:
        for member in tf.getmembers():
            if not member.isfile():
                continue
            if ".." in member.name or member.name.startswith("/"):
                raise BackupSecurityError(f"Unsafe path in backup archive: {member.name}")
            extracted = tf.extractfile(member)
            if extracted is None:
                continue
            restored[member.name] = extracted.read()
    return restored


def backup_postgres_database(
    *,
    pg_dump_bin: Path,
    host: str,
    port: int,
    user: str,
    password: str,
    dbname: str,
    key: bytes,
    backup_id: str,
    output_dir: Path,
    pg_major_version: int = 18,
    schema_version: str = "8.0.15",
) -> tuple[Path, BackupManifest]:
    """Run pg_dump -Fc, encrypt with AES-256-GCM, emit manifest, clean temp plaintext."""
    output_dir.mkdir(parents=True, exist_ok=True)
    tmp_dump = output_dir / f".{backup_id}.dump.tmp"
    tmp_enc = output_dir / f".{backup_id}.enc.tmp"
    artifact_path = output_dir / f"{backup_id}.dump.enc"

    if artifact_path.exists():
        raise BackupError(f"Backup artifact already exists (refusing overwrite): {artifact_path.name}")

    sub_env = os.environ.copy()
    sub_env["PGPASSWORD"] = password
    try:
        proc = subprocess.run(
            [
                str(pg_dump_bin),
                "-h", host,
                "-p", str(port),
                "-U", user,
                "-d", dbname,
                "--no-owner",
                "--no-acl",
                "-Fc",
                "-f", str(tmp_dump),
            ],
            env=sub_env,
            capture_output=True,
            text=True,
            timeout=180,
        )
        if proc.returncode != 0 or not tmp_dump.exists() or tmp_dump.stat().st_size == 0:
            err = (proc.stderr or "").replace(password, "[REDACTED]") if password else (proc.stderr or "")
            raise BackupError(f"pg_dump failed (rc={proc.returncode}): {err[:300]}")
        enc = encrypt_backup_bytes(tmp_dump.read_bytes(), key, backup_id=backup_id)
        tmp_enc.write_bytes(enc)
        tmp_enc.replace(artifact_path)
    finally:
        for p in (tmp_dump, tmp_enc):
            if p.exists():
                p.unlink()

    manifest = create_backup_manifest(
        backup_id=backup_id,
        artifact_path=artifact_path,
        db_label=dbname,
        pg_major_version=pg_major_version,
        schema_version=schema_version,
        backup_format="pg_dump-fc+aes256gcm",
    )
    (output_dir / f"{backup_id}.manifest.json").write_text(
        json.dumps(asdict(manifest), indent=2), encoding="utf-8"
    )
    return artifact_path, manifest


def restore_postgres_database(
    *,
    pg_restore_bin: Path,
    artifact_path: Path,
    manifest: BackupManifest,
    key: bytes,
    host: str,
    port: int,
    user: str,
    password: str,
    target_dbname: str,
    expected_pg_major: int = 18,
) -> dict[str, Any]:
    """Verify target guard, manifest, checksum, and AES-GCM before running pg_restore."""
    assert_disposable_restore_target(target_dbname)
    verify_backup_artifact(artifact_path, manifest, expected_pg_major=expected_pg_major)
    plaintext = decrypt_backup_bytes(
        artifact_path.read_bytes(), key, backup_id=manifest.backup_id
    )

    tmp_dir = Path(tempfile.mkdtemp(prefix="eradr_rst_"))
    tmp_dump = tmp_dir / f"{manifest.backup_id}.dump"
    sub_env = os.environ.copy()
    sub_env["PGPASSWORD"] = password
    try:
        tmp_dump.write_bytes(plaintext)
        proc = subprocess.run(
            [
                str(pg_restore_bin),
                "-h", host,
                "-p", str(port),
                "-U", user,
                "-d", target_dbname,
                "--no-owner",
                "--no-acl",
                str(tmp_dump),
            ],
            env=sub_env,
            capture_output=True,
            text=True,
            timeout=180,
        )
        if proc.returncode != 0:
            err = (proc.stderr or "").replace(password, "[REDACTED]") if password else (proc.stderr or "")
            raise BackupError(f"pg_restore failed (rc={proc.returncode}): {err[:300]}")
        return {
            "status": "restored",
            "backup_id": manifest.backup_id,
            "target_dbname": target_dbname,
            "artifact_sha256": manifest.artifact_sha256,
            "returncode": proc.returncode,
        }
    finally:
        if tmp_dump.exists():
            tmp_dump.unlink()
        if tmp_dir.exists():
            try:
                tmp_dir.rmdir()
            except OSError:
                pass
