"""AES-256-GCM encrypted PostgreSQL SecretStore for production MFA (no AWS).

Stores only random 12-byte nonces, key version labels, and AES-256-GCM
ciphertexts bound via AAD to ``<secret_id>:<key_version>``. Master keys come
exclusively from server-side environment variables:

- ``ERASYNTECH_MFA_MASTER_KEY``: Base64-encoded 32-byte (256-bit) key (required)
- ``ERASYNTECH_MFA_KEY_VERSION``: active key version label (default: ``v1``)
- ``ERASYNTECH_MFA_PREVIOUS_KEYS_JSON``: optional JSON map ``{"v0": "<b64>"}``
  for decrypting secrets encrypted with older key versions during rotation.
"""

from __future__ import annotations

import base64
import json
import os
import secrets
from typing import Any, Mapping
from uuid import uuid4

from erasyntech_control.errors import SecretStoreError

_REF_SCHEME = "pgenc://"
_NONCE_BYTES = 12
_KEY_BYTES = 32


def _decode_key(raw_b64: str, env_name: str) -> bytes:
    value = (raw_b64 or "").strip()
    if not value:
        raise SecretStoreError(f"{env_name} is required for encrypted MFA secret storage")
    try:
        key = base64.b64decode(value, validate=True)
    except Exception:
        raise SecretStoreError(f"{env_name} must be valid Base64") from None
    if len(key) != _KEY_BYTES:
        raise SecretStoreError(f"{env_name} must decode to exactly 32 bytes (256 bits)")
    return key


def _aad(secret_id: str, key_version: str) -> bytes:
    return f"{secret_id}:{key_version}".encode("utf-8")


class EncryptedPostgresSecretStore:
    """Writable SecretStore encrypting values with AES-256-GCM in PostgreSQL."""

    def __init__(
        self,
        *,
        pool: Any,
        master_key: bytes,
        key_version: str = "v1",
        previous_keys: Mapping[str, bytes] | None = None,
    ) -> None:
        if len(master_key) != _KEY_BYTES:
            raise SecretStoreError("MFA master key must be exactly 32 bytes (256 bits)")
        ver = (key_version or "").strip()
        if not ver:
            raise SecretStoreError("MFA key version must be non-empty")
        self._pool = pool
        self._active_version = ver
        self._keys: dict[str, bytes] = dict(previous_keys or {})
        self._keys[ver] = master_key

    @classmethod
    def from_env(
        cls, *, pool: Any, environ: Mapping[str, str] | None = None
    ) -> EncryptedPostgresSecretStore:
        env = os.environ if environ is None else environ
        master_key = _decode_key(
            env.get("ERASYNTECH_MFA_MASTER_KEY", ""),
            "ERASYNTECH_MFA_MASTER_KEY",
        )
        key_version = (env.get("ERASYNTECH_MFA_KEY_VERSION") or "v1").strip()
        prev_raw = (env.get("ERASYNTECH_MFA_PREVIOUS_KEYS_JSON") or "").strip()
        previous_keys: dict[str, bytes] = {}
        if prev_raw:
            try:
                parsed = json.loads(prev_raw)
            except Exception:
                raise SecretStoreError(
                    "ERASYNTECH_MFA_PREVIOUS_KEYS_JSON must be valid JSON"
                ) from None
            if not isinstance(parsed, dict):
                raise SecretStoreError(
                    "ERASYNTECH_MFA_PREVIOUS_KEYS_JSON must be a JSON object"
                )
            for ver, b64_key in parsed.items():
                previous_keys[str(ver).strip()] = _decode_key(
                    str(b64_key),
                    f"ERASYNTECH_MFA_PREVIOUS_KEYS_JSON[{ver}]",
                )
        return cls(
            pool=pool,
            master_key=master_key,
            key_version=key_version,
            previous_keys=previous_keys,
        )

    @staticmethod
    def _secret_id_from_ref(reference: str) -> str:
        ref = (reference or "").strip()
        if not ref.startswith(_REF_SCHEME):
            raise SecretStoreError("EncryptedPostgresSecretStore accepts pgenc:// references only")
        sid = ref[len(_REF_SCHEME):].strip()
        if not sid or "/" in sid or " " in sid:
            raise SecretStoreError("Invalid pgenc:// secret reference")
        return sid

    def _encrypt(self, secret_id: str, plaintext: str) -> tuple[str, bytes, bytes]:
        from cryptography.hazmat.primitives.ciphers.aead import AESGCM

        if not isinstance(plaintext, str) or not plaintext:
            raise SecretStoreError("Secret value must be a non-empty string")
        nonce = secrets.token_bytes(_NONCE_BYTES)
        key = self._keys[self._active_version]
        ciphertext = AESGCM(key).encrypt(
            nonce, plaintext.encode("utf-8"), _aad(secret_id, self._active_version)
        )
        return self._active_version, nonce, ciphertext

    def _decrypt(self, secret_id: str, key_version: str, nonce: bytes, ciphertext: bytes) -> str:
        from cryptography.hazmat.primitives.ciphers.aead import AESGCM

        key = self._keys.get(key_version)
        if key is None:
            raise SecretStoreError(
                f"MFA master key version '{key_version}' is unavailable for decryption"
            )
        try:
            plaintext = AESGCM(key).decrypt(
                bytes(nonce), bytes(ciphertext), _aad(secret_id, key_version)
            )
        except Exception:
            raise SecretStoreError("Encrypted secret authentication or decryption failed") from None
        return plaintext.decode("utf-8")

    def self_test(self) -> None:
        """Verify active MFA master key encrypt/decrypt round-trip without touching PostgreSQL."""
        test_id = f"self-test-{secrets.token_hex(16)}"
        plaintext = secrets.token_urlsafe(32)
        try:
            key_version, nonce, ciphertext = self._encrypt(test_id, plaintext)
            recovered = self._decrypt(test_id, key_version, nonce, ciphertext)
        except Exception:
            raise SecretStoreError("MFA master key crypto self-test failed") from None
        if not isinstance(recovered, str) or not secrets.compare_digest(recovered, plaintext):
            raise SecretStoreError("MFA master key crypto self-test failed")

    def create(self, secret_value: str) -> str:
        secret_id = uuid4().hex
        key_version, nonce, ciphertext = self._encrypt(secret_id, secret_value)
        with self._pool.connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    insert into encrypted_secret (secret_id, key_version, nonce, ciphertext)
                    values (%s, %s, %s, %s)
                    """,
                    (secret_id, key_version, nonce, ciphertext),
                )
            conn.commit()
        return f"{_REF_SCHEME}{secret_id}"

    def retrieve(self, reference: str) -> str:
        secret_id = self._secret_id_from_ref(reference)
        try:
            with self._pool.connection() as conn:
                with conn.cursor() as cur:
                    cur.execute(
                        """
                        select key_version, nonce, ciphertext
                        from encrypted_secret
                        where secret_id = %s
                        """,
                        (secret_id,),
                    )
                    row = cur.fetchone()
        except Exception:
            raise SecretStoreError("Encrypted secret store lookup failed") from None
        if not row:
            raise SecretStoreError("Encrypted secret reference not found")
        if isinstance(row, dict):
            key_version, nonce, ciphertext = row["key_version"], row["nonce"], row["ciphertext"]
        else:
            key_version, nonce, ciphertext = row
        return self._decrypt(secret_id, key_version, nonce, ciphertext)

    def rotate(self, reference: str, new_secret_value: str) -> str:
        secret_id = self._secret_id_from_ref(reference)
        key_version, nonce, ciphertext = self._encrypt(secret_id, new_secret_value)
        with self._pool.connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    update encrypted_secret
                       set key_version = %s,
                           nonce = %s,
                           ciphertext = %s,
                           updated_at = now()
                     where secret_id = %s
                    """,
                    (key_version, nonce, ciphertext, secret_id),
                )
                if cur.rowcount != 1:
                    raise SecretStoreError("Encrypted secret reference not found for rotation")
            conn.commit()
        return f"{_REF_SCHEME}{secret_id}"
