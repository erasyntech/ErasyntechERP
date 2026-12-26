from __future__ import annotations

from pathlib import Path

import pytest

from erasyntech_control import (
    EnvironmentSecretStore,
    FileSecretStore,
    SchemeRoutingSecretStore,
    SecretStoreError,
    ValidationError,
)
from erasyntech_control.secrets import build_secret_store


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


SENTINEL_SECRET = "sentinel-secret-value-for-tests"


def test_env_secret_store_retrieves_named_variable(monkeypatch) -> None:
    monkeypatch.setenv("INQILAB_SUPABASE_DB_PASSWORD", SENTINEL_SECRET)
    store = EnvironmentSecretStore()
    assert store.retrieve("env://INQILAB_SUPABASE_DB_PASSWORD") == SENTINEL_SECRET
    assert SENTINEL_SECRET not in repr(store)


def test_env_secret_store_fails_closed_when_missing_or_empty(monkeypatch) -> None:
    monkeypatch.delenv("INQILAB_SUPABASE_DB_PASSWORD", raising=False)
    monkeypatch.setenv("OTHER_SENTINEL", SENTINEL_SECRET)
    store = EnvironmentSecretStore()
    with pytest.raises(SecretStoreError, match="INQILAB_SUPABASE_DB_PASSWORD is not set") as exc:
        store.retrieve("env://INQILAB_SUPABASE_DB_PASSWORD")
    assert SENTINEL_SECRET not in str(exc.value)

    monkeypatch.setenv("INQILAB_SUPABASE_DB_PASSWORD", "")
    with pytest.raises(SecretStoreError, match="is not set"):
        store.retrieve("env://INQILAB_SUPABASE_DB_PASSWORD")


def test_env_secret_store_rejects_malformed_refs_and_is_immutable() -> None:
    store = EnvironmentSecretStore({"MY_SECRET": SENTINEL_SECRET})
    for bad in ("env://", "env://a/b", "env://a.b", "file:///tmp/x", "plaintext-secret"):
        with pytest.raises((SecretStoreError, ValidationError)):
            store.retrieve(bad)
    with pytest.raises(SecretStoreError, match="operator-injected"):
        store.create(SENTINEL_SECRET)
    with pytest.raises(SecretStoreError, match="operator-injected"):
        store.rotate("env://MY_SECRET", SENTINEL_SECRET)


def test_routing_store_delegates_by_scheme(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.delenv("ERASYNTECH_SECRET_BACKEND", raising=False)
    monkeypatch.setenv("INQILAB_SUPABASE_DB_PASSWORD", SENTINEL_SECRET)
    store = build_secret_store("demo", file_dir=tmp_path / "secrets")
    assert isinstance(store, SchemeRoutingSecretStore)
    assert store.retrieve("env://INQILAB_SUPABASE_DB_PASSWORD") == SENTINEL_SECRET

    ref = store.create(SENTINEL_SECRET)
    assert ref.startswith("file://")
    assert store.retrieve(ref) == SENTINEL_SECRET
    assert SENTINEL_SECRET not in repr(store)

    with pytest.raises(SecretStoreError, match="no secret store"):
        store.retrieve("vault://kv/data/secret")
    with pytest.raises(SecretStoreError, match="no Secrets Manager store"):
        store.retrieve("secretsmanager://erasyntech/prod/tenant-a")
    with pytest.raises(ValidationError):
        store.retrieve("plaintext-secret")


@pytest.mark.parametrize("env_name", ["production", "prod", "staging"])
def test_build_secret_store_environment_backend_in_hosted_envs(
    env_name: str, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setenv("ERASYNTECH_SECRET_BACKEND", "environment")
    monkeypatch.delenv("ERASYNTECH_AWS_REGION", raising=False)
    monkeypatch.setenv("INQILAB_SUPABASE_DB_PASSWORD", SENTINEL_SECRET)

    store = build_secret_store(env_name, file_dir=tmp_path / "secrets")
    assert isinstance(store, EnvironmentSecretStore)
    assert store.retrieve("env://INQILAB_SUPABASE_DB_PASSWORD") == SENTINEL_SECRET
    assert SENTINEL_SECRET not in repr(store)

    # file:// and secretsmanager:// are rejected by the environment-only backend
    with pytest.raises(SecretStoreError, match="env://"):
        store.retrieve("file:///tmp/any.secret")
    with pytest.raises(SecretStoreError, match="env://"):
        store.retrieve("secretsmanager://erasyntech/prod/tenant-a")

    # Immutable from application
    with pytest.raises(SecretStoreError, match="operator-injected"):
        store.create(SENTINEL_SECRET)
    with pytest.raises(SecretStoreError, match="operator-injected"):
        store.rotate("env://INQILAB_SUPABASE_DB_PASSWORD", SENTINEL_SECRET)

    # Missing or empty env var fails closed
    monkeypatch.delenv("INQILAB_SUPABASE_DB_PASSWORD", raising=False)
    with pytest.raises(SecretStoreError, match="is not set"):
        store.retrieve("env://INQILAB_SUPABASE_DB_PASSWORD")
    monkeypatch.setenv("INQILAB_SUPABASE_DB_PASSWORD", "")
    with pytest.raises(SecretStoreError, match="is not set"):
        store.retrieve("env://INQILAB_SUPABASE_DB_PASSWORD")


def test_build_secret_store_rejects_unknown_backend(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ERASYNTECH_SECRET_BACKEND", "vault")
    with pytest.raises(SecretStoreError, match="ERASYNTECH_SECRET_BACKEND"):
        build_secret_store("production")
    with pytest.raises(SecretStoreError, match="Unsupported ERASYNTECH_SECRET_BACKEND"):
        build_secret_store("development")
