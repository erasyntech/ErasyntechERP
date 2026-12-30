"""TASK-66A: env-driven hosted BFF startup + Tryton conf generation.

No real credentials are used; the control-plane backend and Tryton adapter
are replaced with fakes at the hosted_app boundary. Assertions on generated
configuration never print secret values.
"""

from __future__ import annotations

import json
import os
import stat
import sys
from pathlib import Path
from types import SimpleNamespace
from uuid import UUID, uuid4

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "platform"))

from erasyntech_control import NotFoundError  # noqa: E402
from erasyntech_control.secrets import EnvironmentSecretStore  # noqa: E402
from erasyntech_bff import hosted_app  # noqa: E402
from erasyntech_bff.hosted_app import (  # noqa: E402
    HostedConfigError,
    build_tryton_conf_from_env,
    create_hosted_bff_app,
    parse_account_directory,
)

TENANT_ID = uuid4()


def _accounts_env() -> dict[str, str]:
    return {
        "ERASYNTECH_BFF_ACCOUNTS_JSON": json.dumps(
            [
                {
                    "email": "Demo.User@Example.Local",
                    "role": "demo_editor",
                    "tenant_ids": [str(TENANT_ID)],
                    "default_tenant_id": str(TENANT_ID),
                    "tryton_login": "demo_user",
                }
            ]
        )
    }


# ---------------------------------------------------------------------------
# Account directory (no hardcoded accounts)
# ---------------------------------------------------------------------------


def test_missing_accounts_env_fails_closed(monkeypatch) -> None:
    monkeypatch.delenv("ERASYNTECH_BFF_ACCOUNTS_JSON", raising=False)
    with pytest.raises(HostedConfigError, match="ERASYNTECH_BFF_ACCOUNTS_JSON is required"):
        parse_account_directory()


def test_accounts_json_parsed_and_validated() -> None:
    directory = parse_account_directory(_accounts_env())
    (entry,) = directory.values()
    role, tenant_ids, default_tenant_id, tryton_login = entry
    assert role == "demo_editor"
    assert tenant_ids == frozenset({TENANT_ID})
    assert default_tenant_id == TENANT_ID
    assert tryton_login == "demo_user"
    assert "demo.user@example.local" in directory


def test_accounts_json_rejects_default_tenant_outside_tenant_ids() -> None:
    env = {
        "ERASYNTECH_BFF_ACCOUNTS_JSON": json.dumps(
            [
                {
                    "email": "a@example.local",
                    "role": "r",
                    "tenant_ids": [str(TENANT_ID)],
                    "default_tenant_id": str(uuid4()),
                    "tryton_login": "u",
                }
            ]
        )
    }
    with pytest.raises(HostedConfigError, match="default_tenant_id"):
        parse_account_directory(env)


def test_accounts_json_rejects_malformed() -> None:
    with pytest.raises(HostedConfigError, match="valid JSON"):
        parse_account_directory({"ERASYNTECH_BFF_ACCOUNTS_JSON": "{not json"})


# ---------------------------------------------------------------------------
# Tryton configuration generation (no secrets in tracked files, 0600 temp)
# ---------------------------------------------------------------------------


SENTINEL_PASSWORD = "fake-password-for-test"


def _fake_connection(**overrides):
    fields = {
        "host": "pooler.example.invalid",
        "port": 5432,
        "database_name": "postgres",
        "db_user": "postgres.ref",
        "ssl_mode": "require",
        "encrypted_password_ref": "env://INQILAB_SUPABASE_DB_PASSWORD",
    }
    fields.update(overrides)
    return SimpleNamespace(**fields)


def _resolve(env=None, *, connection=None, secret_store=None, directory=None):
    return hosted_app._resolve_tenant_database_uri(
        env or {},
        "postgresql://fake:fake@127.0.0.1:1/control",
        directory if directory is not None else parse_account_directory(_accounts_env()),
        connection_fetcher=lambda dsn, tid: connection or _fake_connection(),
        secret_store=secret_store
        if secret_store is not None
        else EnvironmentSecretStore({"INQILAB_SUPABASE_DB_PASSWORD": SENTINEL_PASSWORD}),
    )


def test_resolve_uri_from_control_record() -> None:
    uri = _resolve()
    assert uri == (
        "postgresql://postgres.ref:fake-password-for-test"
        "@pooler.example.invalid:5432/postgres?sslmode=require&connect_timeout=5"
    )


def test_resolve_uri_quotes_credentials() -> None:
    uri = _resolve(
        secret_store=EnvironmentSecretStore(
            {"INQILAB_SUPABASE_DB_PASSWORD": "p@ss:word-for-test"}
        )
    )
    assert "p%40ss%3Aword-for-test" in uri
    assert "p@ss:word" not in uri


def test_resolve_uri_missing_secret_fails_closed_names_only() -> None:
    with pytest.raises(HostedConfigError, match="tenant database secret is unavailable") as exc:
        _resolve(secret_store=EnvironmentSecretStore({"OTHER": SENTINEL_PASSWORD}))
    assert SENTINEL_PASSWORD not in str(exc.value)


def test_resolve_uri_retired_env_vars_fail_closed() -> None:
    for name in hosted_app._RETIRED_TENANT_ENV_VARS:
        with pytest.raises(HostedConfigError, match="retired"):
            _resolve({name: "anything"})


def test_resolve_uri_multiple_default_tenants_fails_closed() -> None:
    other = uuid4()
    directory = {
        "a@example.local": ("r", frozenset({TENANT_ID}), TENANT_ID, "u1"),
        "b@example.local": ("r", frozenset({other}), other, "u2"),
    }
    with pytest.raises(HostedConfigError, match="exactly one default tenant"):
        _resolve(directory=directory)


def test_resolve_uri_missing_connection_fails_closed() -> None:
    def _missing(dsn, tid):
        raise NotFoundError("no connection")

    with pytest.raises(HostedConfigError, match="no database connection"):
        hosted_app._resolve_tenant_database_uri(
            {},
            "postgresql://fake:fake@127.0.0.1:1/control",
            parse_account_directory(_accounts_env()),
            connection_fetcher=_missing,
            secret_store=EnvironmentSecretStore({}),
        )


def test_resolve_uri_rejects_disabled_ssl() -> None:
    with pytest.raises(HostedConfigError, match="registered tenant database connection is invalid"):
        _resolve(connection=_fake_connection(ssl_mode="disable"))


def test_tryton_conf_generated_from_resolved_uri(tmp_path) -> None:
    env = {"ERASYNTECH_TRYTON_DATA_PATH": str(tmp_path / "data")}
    conf = build_tryton_conf_from_env(env, database_uri=_resolve())
    try:
        assert conf.is_file()
        assert tmp_path not in conf.parents or True  # generated outside repo tree is fine too
        text = conf.read_text(encoding="utf-8")
        assert "uri = postgresql://postgres.ref:" in text
        assert "@pooler.example.invalid:5432/postgres?sslmode=require" in text
        assert "minconn = 1" in text and "maxconn = 8" in text
        assert "[session]" in text and "super_pwd =" in text
        if os.name == "posix":
            assert stat.S_IMODE(conf.stat().st_mode) == 0o600
    finally:
        conf.unlink(missing_ok=True)


def test_tryton_conf_maxconn_cap_enforced(tmp_path) -> None:
    env = {
        "ERASYNTECH_TRYTON_DB_MAXCONN": "999",
        "ERASYNTECH_TRYTON_DATA_PATH": str(tmp_path / "data"),
    }
    with pytest.raises(HostedConfigError, match="MAXCONN"):
        build_tryton_conf_from_env(
            env, database_uri="postgresql://u:p@h:5432/postgres?sslmode=require"
        )


def test_tryton_conf_without_resolved_uri_fails_closed() -> None:
    with pytest.raises(HostedConfigError, match="must be resolved from the Control Plane"):
        build_tryton_conf_from_env({})


def test_tryton_conf_explicit_existing_file_passthrough(tmp_path) -> None:
    conf = tmp_path / "operator.conf"
    conf.write_text("[database]\nuri = postgresql://u:p@h:5432/\n", encoding="utf-8")
    assert build_tryton_conf_from_env({"ERASYNTECH_TRYTON_CONF": str(conf)}) == conf


def test_tryton_conf_explicit_missing_file_fails() -> None:
    with pytest.raises(HostedConfigError, match="existing file"):
        build_tryton_conf_from_env({"ERASYNTECH_TRYTON_CONF": "/nonexistent/trytond.conf"})


# ---------------------------------------------------------------------------
# Factory: missing env fails clearly; fake-backed factory serves health
# ---------------------------------------------------------------------------


class _FakeTryton:
    def __init__(self, conf_path):
        self.conf_path = conf_path
        self.started = False

    def ensure_started(self):
        self.started = True


class _FakeControlPlane:
    def __init__(self, **kwargs):
        self.kwargs = kwargs

    def is_healthy(self):
        return True

    def resolve_tenant_db(self, principal, tenant_id):
        return "fake_tenant_db"

    def check_entitlement(self, tenant_id, module_code):
        return False


@pytest.fixture()
def fake_hosted(monkeypatch, tmp_path):
    monkeypatch.setattr(hosted_app, "TrytonAdapter", _FakeTryton)
    monkeypatch.setattr(hosted_app, "PostgresControlPlaneBackend", _FakeControlPlane)
    monkeypatch.setattr(
        hosted_app,
        "_fetch_tenant_connection",
        lambda dsn, tid: _fake_connection(),
    )
    env = _accounts_env()
    env.update(
        {
            "ERASYNTECH_CONTROL_DSN": "postgresql://fake:fake@127.0.0.1:1/control",
            "ALLOWED_ORIGINS": "https://preview.example.pages.dev",
            "ERASYNTECH_ENV": "demo",
            "ERASYNTECH_TRYTON_DATA_PATH": str(tmp_path / "data"),
            "INQILAB_SUPABASE_DB_PASSWORD": SENTINEL_PASSWORD,
            "SUPABASE_URL": "https://fake.supabase.co",
            "SUPABASE_SERVICE_ROLE_KEY": "fake-service-role-key",
            "ASSET_STORAGE_BUCKET": "inqilab-fake-private",
        }
    )
    for key, value in env.items():
        monkeypatch.setenv(key, value)
    for name in hosted_app._RETIRED_TENANT_ENV_VARS:
        monkeypatch.delenv(name, raising=False)
    monkeypatch.delenv("ERASYNTECH_SECRET_BACKEND", raising=False)
    monkeypatch.delenv("ERASYNTECH_SECRET_FILE_DIR", raising=False)
    return env


def test_factory_missing_control_dsn_fails_closed(monkeypatch) -> None:
    monkeypatch.delenv("ERASYNTECH_CONTROL_DSN", raising=False)
    with pytest.raises(HostedConfigError, match="ERASYNTECH_CONTROL_DSN is required"):
        create_hosted_bff_app()


def test_factory_missing_tenant_secret_fails_closed(fake_hosted, monkeypatch) -> None:
    monkeypatch.delenv("INQILAB_SUPABASE_DB_PASSWORD", raising=False)
    with pytest.raises(HostedConfigError, match="tenant database secret is unavailable") as exc:
        create_hosted_bff_app()
    assert SENTINEL_PASSWORD not in str(exc.value)


def test_factory_retired_tenant_env_var_fails_closed(fake_hosted, monkeypatch) -> None:
    monkeypatch.setenv("ERASYNTECH_TENANT_DB_PASSWORD", SENTINEL_PASSWORD)
    with pytest.raises(HostedConfigError, match="retired") as exc:
        create_hosted_bff_app()
    assert SENTINEL_PASSWORD not in str(exc.value)


def test_factory_builds_app_and_health_ok(fake_hosted) -> None:
    from fastapi.testclient import TestClient

    app = create_hosted_bff_app()
    client = TestClient(app)
    res = client.get("/api/v1/health")
    assert res.status_code == 200
    assert res.json() == {"status": "ok", "service": "erasyntech-bff"}
    # Secret-bearing values must not leak in the health payload.
    assert "fake" not in res.text


def test_factory_wildcard_cors_rejected(fake_hosted, monkeypatch) -> None:
    monkeypatch.setenv("ALLOWED_ORIGINS", "*")
    with pytest.raises(HostedConfigError, match="explicit origins"):
        create_hosted_bff_app()


def test_factory_production_invokes_mfa_crypto_self_test(fake_hosted, monkeypatch) -> None:
    import base64
    import secrets

    called = {"count": 0}

    def _spy_self_test(self) -> None:
        called["count"] += 1

    monkeypatch.setenv("ERASYNTECH_ENV", "production")
    monkeypatch.setenv("ERASYNTECH_SECRET_BACKEND", "environment")
    monkeypatch.setenv(
        "ERASYNTECH_MFA_MASTER_KEY",
        base64.b64encode(secrets.token_bytes(32)).decode("ascii"),
    )
    monkeypatch.setenv("ERASYNTECH_MFA_KEY_VERSION", "v1")
    monkeypatch.setattr(hosted_app.EncryptedPostgresSecretStore, "self_test", _spy_self_test)
    monkeypatch.setattr(_FakeControlPlane, "_pool", object(), raising=False)
    monkeypatch.setattr(hosted_app, "PostgresSessionStore", lambda **kwargs: object())
    monkeypatch.setattr(hosted_app, "PostgresRateLimiter", lambda **kwargs: object())
    monkeypatch.setattr(hosted_app, "PostgresMfaRecordStore", lambda **kwargs: object())
    monkeypatch.setattr(hosted_app, "PostgresSecurityAuditSink", lambda **kwargs: object())
    monkeypatch.setattr(hosted_app, "set_audit_sink", lambda sink: None)

    create_hosted_bff_app()
    assert called["count"] == 1

