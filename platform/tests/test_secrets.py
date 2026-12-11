from __future__ import annotations

from pathlib import Path

import pytest

from erasyntech_control import FileSecretStore, SecretStoreError, ValidationError


def test_file_secret_store_create_retrieve_rotate(tmp_path: Path) -> None:
    store = FileSecretStore(tmp_path / "secrets")
    ref = store.create("super-secret-value-1")

    assert ref.startswith("file://")
    assert len(ref) <= 255
    assert store.retrieve(ref) == "super-secret-value-1"

    rotated_ref = store.rotate(ref, "super-secret-value-2")
    assert rotated_ref == ref
    assert store.retrieve(rotated_ref) == "super-secret-value-2"


def test_file_secret_store_rejects_relative_and_in_repo_paths(tmp_path: Path) -> None:
    with pytest.raises(SecretStoreError, match="absolute"):
        FileSecretStore(Path("relative/secrets"))

    repo_dir = tmp_path / "repo"
    repo_dir.mkdir()
    with pytest.raises(SecretStoreError, match="outside the Git repository"):
        FileSecretStore(repo_dir / "secrets", repo_root=repo_dir)


def test_file_secret_store_rejects_traversal_and_external_refs(tmp_path: Path) -> None:
    store = FileSecretStore(tmp_path / "secrets")
    outside = tmp_path / "outside.secret"
    outside.write_text("leaked", encoding="utf-8")

    with pytest.raises(SecretStoreError):
        store.retrieve(outside.as_uri())

    with pytest.raises(SecretStoreError):
        store.retrieve(f"file:///{tmp_path.as_posix()}/secrets/../outside.secret")

    with pytest.raises(SecretStoreError):
        store.retrieve("vault://erasyntech/tenants/acme/db")

    with pytest.raises(ValidationError):
        store.retrieve("plaintext-password")


def test_file_secret_store_fails_closed_on_missing_file(tmp_path: Path) -> None:
    store = FileSecretStore(tmp_path / "secrets")
    missing = (tmp_path / "secrets" / "missing.secret").as_uri()
    with pytest.raises(SecretStoreError, match="does not exist"):
        store.retrieve(missing)
