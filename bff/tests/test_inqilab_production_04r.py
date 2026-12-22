"""Focused tests for INQILAB-PRODUCTION-04R encrypted PostgreSQL MFA SecretStore."""

from __future__ import annotations

import base64
from contextlib import contextmanager
import os
from pathlib import Path
from typing import Any

import pytest

from erasyntech_control.errors import SecretStoreError
from erasyntech_bff.encrypted_secret_store import EncryptedPostgresSecretStore
from erasyntech_bff.mfa import PRIVILEGED_MFA_ROLES, MfaService, compute_totp
from erasyntech_bff.postgres_runtime_state import PostgresMfaRecordStore


class _FakeSecretPool:
    def __init__(self) -> None:
        self.secrets: dict[str, tuple[str, bytes, bytes]] = {}
        self.mfa_records: dict[str, dict[str, Any]] = {}

    @contextmanager
    def connection(self):
        pool = self

        class _Cur:
            def __enter__(self):
                return self

            def __exit__(self, *args: Any):
                return None

            def execute(self, sql: str, params: tuple[Any, ...] = ()) -> None:
                q = " ".join(sql.lower().split())
                self._one = None
                self.rowcount = 0
                if q.startswith("insert into encrypted_secret"):
                    pool.secrets[params[0]] = (params[1], params[2], params[3])
                    self.rowcount = 1
                elif q.startswith("select") and "from encrypted_secret" in q:
                    self._one = pool.secrets.get(params[0])
                elif q.startswith("update encrypted_secret"):
                    sid = params[3]
                    if sid in pool.secrets:
                        pool.secrets[sid] = (params[0], params[1], params[2])
                        self.rowcount = 1
                elif q.startswith("insert into bff_mfa_record"):
                    pool.mfa_records[params[0]] = {
                        "subject": params[0],
                        "secret_ref": params[1],
                        "enrolled": params[2],
                        "last_used_step": params[3],
                        "recovery_salt": params[4],
                        "recovery_hashes": params[5],
                        "used_recovery_hashes": params[6],
                    }
                    self.rowcount = 1
                elif q.startswith("select") and "from bff_mfa_record" in q:
                    self._one = pool.mfa_records.get(params[0])
                elif q.startswith("delete from bff_mfa_record"):
                    if params[0] in pool.mfa_records:
                        pool.mfa_records.pop(params[0])
                        self.rowcount = 1

            def fetchone(self):
                return self._one

        class _Conn:
            def cursor(self):
                return _Cur()

            def commit(self):
                return None

        yield _Conn()


def test_missing_or_invalid_master_key_fails_closed() -> None:
    pool = _FakeSecretPool()
    with pytest.raises(SecretStoreError, match="ERASYNTECH_MFA_MASTER_KEY"):
        EncryptedPostgresSecretStore.from_env(pool=pool, environ={})

    with pytest.raises(SecretStoreError, match="Base64"):
        EncryptedPostgresSecretStore.from_env(
            pool=pool, environ={"ERASYNTECH_MFA_MASTER_KEY": "not-valid-base64!!!"}
        )

    short_key = base64.b64encode(b"too-short").decode("ascii")
    with pytest.raises(SecretStoreError, match="32 bytes"):
        EncryptedPostgresSecretStore.from_env(
            pool=pool, environ={"ERASYNTECH_MFA_MASTER_KEY": short_key}
        )


def test_privileged_roles_require_mfa() -> None:
    assert "super_admin" in PRIVILEGED_MFA_ROLES
    assert "inqilab_manager" in PRIVILEGED_MFA_ROLES


def test_migration_008_declares_encrypted_secret_table() -> None:
    sql_path = (
        Path(__file__).resolve().parents[2]
        / "platform"
        / "erasyntech_control"
        / "sql"
        / "008_encrypted_mfa_secrets.sql"
    )
    assert sql_path.is_file()
    content = sql_path.read_text(encoding="utf-8")
    assert "create table if not exists encrypted_secret" in content


def test_encrypt_decrypt_tamper_rotation_and_mfa_flow() -> None:
    pytest.importorskip("cryptography")
    key_v1 = base64.b64encode(os.urandom(32)).decode("ascii")
    key_v2 = base64.b64encode(os.urandom(32)).decode("ascii")
    pool = _FakeSecretPool()

    store_v1 = EncryptedPostgresSecretStore.from_env(
        pool=pool,
        environ={"ERASYNTECH_MFA_MASTER_KEY": key_v1, "ERASYNTECH_MFA_KEY_VERSION": "v1"},
    )
    ref = store_v1.create("JBSWY3DPEHPK3PXP")
    assert ref.startswith("pgenc://")
    assert store_v1.retrieve(ref) == "JBSWY3DPEHPK3PXP"

    # Key rotation reads old v1 secrets via previous_keys
    store_v2 = EncryptedPostgresSecretStore.from_env(
        pool=pool,
        environ={
            "ERASYNTECH_MFA_MASTER_KEY": key_v2,
            "ERASYNTECH_MFA_KEY_VERSION": "v2",
            "ERASYNTECH_MFA_PREVIOUS_KEYS_JSON": f'{{"v1": "{key_v1}"}}',
        },
    )
    assert store_v2.retrieve(ref) == "JBSWY3DPEHPK3PXP"

    # Tampered ciphertext fails closed
    sid = ref.removeprefix("pgenc://")
    kv, nonce, ct = pool.secrets[sid]
    pool.secrets[sid] = (kv, nonce, bytes([ct[0] ^ 0xFF]) + ct[1:])
    with pytest.raises(SecretStoreError, match="authentication or decryption failed"):
        store_v2.retrieve(ref)

    # End-to-end MfaService enroll -> confirm -> verify -> recover -> reset
    mfa_store = PostgresMfaRecordStore(pool=pool)
    svc = MfaService(secret_store=store_v2, record_store=mfa_store, environment="production")
    challenge = svc.start_enrollment("manager@inqilab.org")
    assert challenge.secret not in str(pool.secrets)
    assert svc.is_enrolled("manager@inqilab.org") is False
    now_step = int(__import__("time").time()) // 30
    code = compute_totp(challenge.secret, counter=now_step)
    recovery_codes = svc.confirm_enrollment("manager@inqilab.org", code)
    assert svc.is_enrolled("manager@inqilab.org") is True
    assert len(recovery_codes) == 8
    next_code = compute_totp(challenge.secret, counter=now_step + 1)
    svc.verify_totp("manager@inqilab.org", next_code, now=float((now_step + 1) * 30))
    remaining = svc.verify_recovery_code("manager@inqilab.org", recovery_codes[0])
    assert remaining == 7
    svc.reset_mfa("manager@inqilab.org")
    assert mfa_store.get("manager@inqilab.org") is None
