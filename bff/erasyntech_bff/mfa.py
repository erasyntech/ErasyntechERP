"""OQ-013 Option A — Admin & Operator TOTP MFA Service.

Implements RFC 6238 TOTP enrollment, verification, OTP replay prevention,
single-use salted-hash recovery codes, and protected MFA reset.
TOTP secrets are stored exclusively through the approved SecretStore abstraction
(FileSecretStore in bootstrap/dev per D-04; OQ-014 production SecretStore remains
unapproved).
"""

from __future__ import annotations

import base64
from dataclasses import dataclass, field
import hashlib
import hmac
import os
from pathlib import Path
import secrets
import struct
import sys
import time
from typing import Protocol, runtime_checkable
from urllib.parse import quote
from uuid import UUID


from erasyntech_control.secrets import SecretStore  # noqa: E402


PRIVILEGED_MFA_ROLES: frozenset[str] = frozenset(
    {
        "super_admin",
        "tenant_admin",
        "platform_operator",
        "inqilab_manager",
        "cms_author",
        "cms_editor",
        "cms_reviewer",
        "cms_publisher",
    }
)

KNOWN_MFA_RESET_ROLES: frozenset[str] = frozenset(
    {
        "super_admin",
        "tenant_admin",
        "platform_operator",
        "inqilab_manager",
        "inqilab_read_only",
        "erp_operator",
        "read_only_viewer",
        "cms_author",
        "cms_editor",
        "cms_reviewer",
        "cms_publisher",
        "customer_user",
    }
)

_CMS_PLATFORM_ROLES: frozenset[str] = frozenset(
    {"cms_author", "cms_editor", "cms_reviewer", "cms_publisher"}
)

_TENANT_ADMIN_ALLOWED_TARGETS: frozenset[str] = frozenset(
    {
        "inqilab_manager",
        "inqilab_read_only",
        "erp_operator",
        "read_only_viewer",
        "customer_user",
    }
)

_PLATFORM_OPERATOR_FORBIDDEN_TARGETS: frozenset[str] = (
    frozenset({"super_admin", "platform_operator"}) | _CMS_PLATFORM_ROLES
)


def authorize_mfa_reset(
    *,
    actor_subject: str,
    actor_role: str,
    actor_tenant_id: UUID | None,
    target_subject: str,
    target_role: str | None,
    target_tenant_ids: frozenset[UUID] | None,
) -> tuple[bool, str]:
    """Evaluate strict role-hierarchy and tenant-isolation policy for MFA reset.

    Returns ``(allowed, reason_code)``. Fails closed on any missing, empty,
    or unrecognized identity, role, or tenant scope.
    """
    actor_sub = actor_subject.strip().lower()
    target_sub = target_subject.strip().lower()
    norm_actor_role = actor_role.strip().lower()
    norm_target_role = (target_role or "").strip().lower()

    if not actor_sub or not target_sub:
        return False, "invalid_subject"
    if actor_sub == target_sub:
        return False, "self_reset_forbidden"
    if not norm_target_role or norm_target_role not in KNOWN_MFA_RESET_ROLES:
        return False, "unknown_target_role"
    if not target_tenant_ids:
        return False, "target_tenant_unverified"

    if norm_actor_role == "super_admin":
        return True, "allowed_super_admin"

    if norm_actor_role == "tenant_admin":
        if actor_tenant_id is None or actor_tenant_id not in target_tenant_ids:
            return False, "cross_tenant_forbidden"
        if norm_target_role not in _TENANT_ADMIN_ALLOWED_TARGETS:
            return False, "target_role_forbidden"
        return True, "allowed_tenant_admin"

    if norm_actor_role == "platform_operator":
        if actor_tenant_id is None or actor_tenant_id not in target_tenant_ids:
            return False, "cross_tenant_forbidden"
        if norm_target_role in _PLATFORM_OPERATOR_FORBIDDEN_TARGETS:
            return False, "target_role_forbidden"
        return True, "allowed_platform_operator"

    return False, "actor_role_forbidden"


class MfaError(Exception):
    """Base error for MFA operations."""


class MfaEnrollmentError(MfaError):
    """Raised on invalid enrollment state or confirmation failure."""


class MfaVerificationError(MfaError):
    """Raised when an OTP or recovery code is invalid or replayed."""


def generate_totp_secret() -> str:
    """Generate a 160-bit Base32-encoded TOTP secret (no padding)."""
    return base64.b32encode(secrets.token_bytes(20)).decode("ascii").rstrip("=")


def build_otpauth_uri(
    *, secret: str, subject: str, issuer: str = "Erasyntech ERP"
) -> str:
    label = f"{quote(issuer)}:{quote(subject)}"
    return (
        f"otpauth://totp/{label}?secret={secret}"
        f"&issuer={quote(issuer)}&algorithm=SHA1&digits=6&period=30"
    )


def compute_totp(secret: str, *, counter: int, digits: int = 6) -> str:
    """Compute RFC 6238 HOTP/TOTP code for a given 30s time-step counter."""
    padded = secret.strip().upper()
    rem = len(padded) % 8
    if rem:
        padded += "=" * (8 - rem)
    key = base64.b32decode(padded, casefold=True)
    msg = struct.pack(">Q", counter)
    digest = hmac.new(key, msg, hashlib.sha1).digest()
    offset = digest[-1] & 0x0F
    code_int = struct.unpack(">I", digest[offset : offset + 4])[0] & 0x7FFFFFFF
    return str(code_int % (10**digits)).zfill(digits)


def _hash_recovery_code(code: str, salt: str) -> str:
    normalized = code.strip().upper().replace("-", "")
    return hashlib.sha256(f"{salt}:{normalized}".encode("utf-8")).hexdigest()


@dataclass(slots=True)
class MfaEnrollmentRecord:
    subject: str
    secret_ref: str
    enrolled: bool = False
    last_used_step: int = -1
    recovery_salt: str = ""
    recovery_hashes: list[str] = field(default_factory=list)
    used_recovery_hashes: set[str] = field(default_factory=set)


@dataclass(frozen=True, slots=True)
class EnrollmentChallenge:
    otpauth_uri: str
    secret: str
    issuer: str


@runtime_checkable
class MfaRecordStoreProtocol(Protocol):
    """Shared-state MFA enrollment store contract (TB-06 multi-worker readiness)."""

    def get(self, subject: str) -> MfaEnrollmentRecord | None: ...

    def put(self, record: MfaEnrollmentRecord) -> None: ...

    def delete(self, subject: str) -> None: ...


class InMemoryMfaRecordStore:
    """Default single-process in-memory MFA record store."""

    def __init__(self) -> None:
        self._records: dict[str, MfaEnrollmentRecord] = {}

    def get(self, subject: str) -> MfaEnrollmentRecord | None:
        return self._records.get(subject.lower())

    def put(self, record: MfaEnrollmentRecord) -> None:
        self._records[record.subject.lower()] = record

    def delete(self, subject: str) -> None:
        self._records.pop(subject.lower(), None)


class MfaService:
    """Manages TOTP MFA enrollment, verification, recovery, and reset."""

    def __init__(
        self,
        *,
        secret_store: SecretStore,
        record_store: MfaRecordStoreProtocol | None = None,
        environment: str | None = None,
        issuer: str = "Erasyntech ERP",
        period_seconds: int = 30,
        allowed_skew_steps: int = 1,
        recovery_code_count: int = 8,
    ) -> None:
        env_name = (
            environment or os.environ.get("ERASYNTECH_ENV", "development")
        ).strip().lower()
        if env_name in {"production", "prod", "staging"} and record_store is None:
            raise MfaError(
                "In-memory MfaRecordStore is prohibited in production/staging (TB-06)"
            )
        self._secret_store = secret_store
        self._issuer = issuer
        self._period = period_seconds
        self._skew = allowed_skew_steps
        self._recovery_count = recovery_code_count
        self._store: MfaRecordStoreProtocol = record_store or InMemoryMfaRecordStore()
        if isinstance(self._store, InMemoryMfaRecordStore):
            self._records = self._store._records

    @staticmethod
    def requires_mfa(role_name: str) -> bool:
        return role_name.strip().lower() in PRIVILEGED_MFA_ROLES

    def is_enrolled(self, subject: str) -> bool:
        rec = self._store.get(subject.lower())
        return bool(rec is not None and rec.enrolled)

    def start_enrollment(self, subject: str) -> EnrollmentChallenge:
        key = subject.lower()
        existing = self._store.get(key)
        if existing is not None and existing.enrolled:
            raise MfaEnrollmentError("MFA is already enrolled for this account")

        raw_secret = generate_totp_secret()
        secret_ref = self._secret_store.create(raw_secret)
        self._store.put(
            MfaEnrollmentRecord(
                subject=key,
                secret_ref=secret_ref,
                enrolled=False,
            )
        )
        return EnrollmentChallenge(
            otpauth_uri=build_otpauth_uri(
                secret=raw_secret, subject=key, issuer=self._issuer
            ),
            secret=raw_secret,
            issuer=self._issuer,
        )

    def _match_totp_step(
        self, rec: MfaEnrollmentRecord, code: str, *, now: float | None = None
    ) -> int:
        clean = code.strip()
        if len(clean) != 6 or not clean.isdigit():
            raise MfaVerificationError("OTP must be a 6-digit numeric code")

        raw_secret = self._secret_store.retrieve(rec.secret_ref)
        ts = time.time() if now is None else now
        current_step = int(ts // self._period)

        matched_step: int | None = None
        for delta in range(-self._skew, self._skew + 1):
            step = current_step + delta
            if step < 0:
                continue
            expected = compute_totp(raw_secret, counter=step)
            if hmac.compare_digest(expected, clean):
                matched_step = step
                break

        if matched_step is None:
            raise MfaVerificationError("Invalid TOTP code")
        if matched_step <= rec.last_used_step:
            raise MfaVerificationError("OTP code already used (replay rejected)")
        return matched_step

    def confirm_enrollment(
        self, subject: str, code: str, *, now: float | None = None
    ) -> list[str]:
        key = subject.lower()
        rec = self._store.get(key)
        if rec is None:
            raise MfaEnrollmentError("MFA enrollment has not been started")
        if rec.enrolled:
            raise MfaEnrollmentError("MFA is already enrolled for this account")

        matched_step = self._match_totp_step(rec, code, now=now)
        rec.last_used_step = matched_step
        rec.enrolled = True

        salt = secrets.token_hex(16)
        raw_codes: list[str] = []
        hashes: list[str] = []
        for _ in range(self._recovery_count):
            part1 = secrets.token_hex(2).upper()
            part2 = secrets.token_hex(2).upper()
            raw = f"{part1}-{part2}"
            raw_codes.append(raw)
            hashes.append(_hash_recovery_code(raw, salt))
        rec.recovery_salt = salt
        rec.recovery_hashes = hashes
        rec.used_recovery_hashes = set()
        self._store.put(rec)
        return raw_codes

    def verify_totp(
        self, subject: str, code: str, *, now: float | None = None
    ) -> None:
        key = subject.lower()
        rec = self._store.get(key)
        if rec is None or not rec.enrolled:
            raise MfaVerificationError("MFA is not enrolled for this account")
        matched_step = self._match_totp_step(rec, code, now=now)
        rec.last_used_step = matched_step
        self._store.put(rec)

    def verify_recovery_code(self, subject: str, recovery_code: str) -> int:
        """Consume a single-use recovery code; returns remaining unused codes."""
        key = subject.lower()
        rec = self._store.get(key)
        if rec is None or not rec.enrolled:
            raise MfaVerificationError("MFA is not enrolled for this account")

        candidate_hash = _hash_recovery_code(recovery_code, rec.recovery_salt)
        matched_hash: str | None = None
        for stored_hash in rec.recovery_hashes:
            if hmac.compare_digest(stored_hash, candidate_hash):
                matched_hash = stored_hash
                break

        if matched_hash is None or matched_hash in rec.used_recovery_hashes:
            raise MfaVerificationError("Invalid or already-used recovery code")

        rec.used_recovery_hashes.add(matched_hash)
        self._store.put(rec)
        return len(rec.recovery_hashes) - len(rec.used_recovery_hashes)

    def reset_mfa(self, target_subject: str) -> None:
        """Reset MFA enrollment for a target account (forces re-enrollment)."""
        key = target_subject.lower()
        self._store.delete(key)
