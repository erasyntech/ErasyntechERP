"""Input validation for control-database entities.

Validation happens in Python so callers receive a domain error instead of a
raw database constraint violation. Every rule here is mirrored by a database
constraint in ``sql/001_control_db_core.sql``; neither layer is authoritative
on its own.

Reference data policy: only shapes are validated (ISO 4217/639-1 style,
IANA timezone lookup). No currency, language or tax values are invented.
"""

from __future__ import annotations

import re
from datetime import datetime
from urllib.parse import urlsplit
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from psycopg.conninfo import conninfo_to_dict

from .errors import ValidationError

_TENANT_CODE = re.compile(r"^[a-z0-9][a-z0-9-]{1,48}[a-z0-9]$")
_INDUSTRY_ID = re.compile(r"^[A-Z][A-Z0-9]{1,9}-[0-9]{2}$")
_CURRENCY = re.compile(r"^[A-Z]{3}$")
_LANGUAGE = re.compile(r"^[a-z]{2}$")
_DATABASE_NAME = re.compile(r"^[a-z_][a-z0-9_]{0,62}$")
_PROVISIONING_PREFIX = re.compile(r"^[a-z_][a-z0-9_]*$")
_CONNECTION_IDENTIFIER = re.compile(r"^[A-Za-z_][A-Za-z0-9_.$-]{0,62}$")
_SECRET_REFERENCE = re.compile(r"^(vault|secretsmanager|env|file)://\S+$")
_MODULE_CODE = re.compile(r"^MOD-[0-9]{2}$")

_RESERVED_PG_NAMES = frozenset({"postgres", "template0", "template1"})

_SECRET_SCHEMES = ("vault://", "secretsmanager://", "env://", "file://")


def _require_text(value: object, field: str, *, max_length: int) -> str:
    if not isinstance(value, str):
        raise ValidationError(f"{field} must be a string")
    text = value.strip()
    if not text:
        raise ValidationError(f"{field} must not be blank")
    if len(text) > max_length:
        raise ValidationError(f"{field} must be at most {max_length} characters")
    return text


def validate_legal_name(value: object) -> str:
    return _require_text(value, "legal_name", max_length=255)


def validate_trade_name(value: object | None) -> str | None:
    if value is None:
        return None
    return _require_text(value, "trade_name", max_length=255)


def validate_optional_text(value: object | None, field: str, *, max_length: int) -> str | None:
    if value is None:
        return None
    return _require_text(value, field, max_length=max_length)


def validate_email(value: object) -> str:
    email = _require_text(value, "primary_contact_email", max_length=255)
    local, separator, domain = email.partition("@")
    if not separator or not local or "." not in domain or domain.startswith("."):
        raise ValidationError("primary_contact_email must be a valid email address")
    return email


def validate_tenant_code(value: object) -> str:
    """Normalise and validate a tenant code (subdomain-safe identifier).

    Tenant codes are lower-cased so that lookups are deterministic.
    """

    if not isinstance(value, str):
        raise ValidationError("tenant_code must be a string")
    code = value.strip().lower()
    if not _TENANT_CODE.match(code):
        raise ValidationError(
            "tenant_code must be 3-50 characters of lowercase letters, digits "
            "or hyphens, and must start and end with a letter or digit"
        )
    if "--" in code:
        raise ValidationError("tenant_code must not contain consecutive hyphens")
    return code


def validate_display_name(value: object) -> str:
    return _require_text(value, "display_name", max_length=255)


def validate_industry_id(value: object) -> str:
    industry = _require_text(value, "industry_id", max_length=20)
    if not _INDUSTRY_ID.match(industry):
        raise ValidationError(
            "industry_id must look like an approved industry code, e.g. 'MANU-01'"
        )
    return industry


def validate_package_code(value: object | None) -> str | None:
    if value is None:
        return None
    return _require_text(value, "industry_package_code", max_length=50)


def validate_timezone(value: object) -> str:
    key = _require_text(value, "timezone", max_length=64)
    try:
        ZoneInfo(key)
    except (ZoneInfoNotFoundError, ValueError) as exc:
        raise ValidationError(f"unknown IANA timezone: {key}") from exc
    return key


def validate_currency(value: object) -> str:
    currency = _require_text(value, "default_currency", max_length=3).upper()
    if not _CURRENCY.match(currency):
        raise ValidationError("default_currency must be a 3-letter ISO 4217 code")
    return currency


def validate_language(value: object) -> str:
    language = _require_text(value, "default_language", max_length=2).lower()
    if not _LANGUAGE.match(language):
        raise ValidationError("default_language must be a 2-letter ISO 639-1 code")
    return language


def validate_host(value: object) -> str:
    host = _require_text(value, "host", max_length=255)
    if any(character.isspace() for character in host):
        raise ValidationError("host must not contain whitespace")
    if "://" in host:
        raise ValidationError("host must be a hostname, not a connection string")
    return host


def validate_port(value: object) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValidationError("port must be an integer")
    if not 1 <= value <= 65535:
        raise ValidationError("port must be between 1 and 65535")
    return value


def validate_database_name(value: object) -> str:
    name = _require_text(value, "database_name", max_length=63)
    if not _DATABASE_NAME.match(name):
        raise ValidationError(
            "database_name must be a lowercase PostgreSQL identifier "
            "(letters, digits, underscore; max 63 characters)"
        )
    return name


def validate_db_user(value: object) -> str:
    user = _require_text(value, "db_user", max_length=63)
    if not _CONNECTION_IDENTIFIER.match(user):
        raise ValidationError("db_user must be a valid database role name")
    return user


def validate_secret_reference(value: object) -> str:
    """Validate an external secret-store reference.

    Plaintext passwords and inline DSNs must never reach the control database.
    """

    reference = _require_text(value, "encrypted_password_ref", max_length=255)
    if not _SECRET_REFERENCE.match(reference):
        raise ValidationError(
            "encrypted_password_ref must reference an external secret store "
            "(vault://, secretsmanager://, env:// or file://); plaintext "
            "credentials are not accepted"
        )
    if any(scheme in reference.lower() for scheme in ("password=", "passwd=")):
        raise ValidationError("encrypted_password_ref must not embed credentials")
    return reference


def validate_ssl_mode(value: object) -> str:
    mode = _require_text(value, "ssl_mode", max_length=20).lower()
    if mode not in ("require", "verify-full", "verify-ca", "disable"):
        raise ValidationError(
            "ssl_mode must be one of: require, verify-full, verify-ca, disable"
        )
    return mode


def validate_pool_size(value: object) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValidationError("pool_size must be an integer")
    if not 1 <= value <= 1000:
        raise ValidationError("pool_size must be between 1 and 1000")
    return value


def validate_pool_timeout(value: object) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValidationError("pool_timeout must be an integer")
    if not 1 <= value <= 3600:
        raise ValidationError("pool_timeout must be between 1 and 3600 seconds")
    return value


def validate_module_code(value: object) -> str:
    """Normalise a canonical module code (``MOD-NN``)."""

    text = _require_text(value, "module_code", max_length=20).upper()
    if not _MODULE_CODE.match(text):
        raise ValidationError("module_code must look like 'MOD-01'")
    return text


def validate_granted_by(value: object) -> str:
    return _require_text(value, "granted_by", max_length=255)


def validate_grant_reason(value: object | None) -> str | None:
    if value is None:
        return None
    return _require_text(value, "grant_reason", max_length=100)


def validate_json_object(value: object, field: str) -> dict:
    if not isinstance(value, dict):
        raise ValidationError(f"{field} must be a JSON object")
    return value


def validate_validity_window(
    valid_from: datetime | None, valid_until: datetime | None
) -> None:
    if valid_from is not None and valid_until is not None and valid_until < valid_from:
        raise ValidationError("valid_until must not be earlier than valid_from")


def validate_prefix(value: object) -> str:
    """Validate a D-03 tenant database/role naming prefix."""

    prefix = _require_text(value, "db_prefix", max_length=63)
    if len(prefix.encode("utf-8")) > 63 or not _PROVISIONING_PREFIX.match(prefix):
        raise ValidationError(
            "db_prefix must be non-empty lowercase ASCII letters, digits, or "
            "underscores starting with a letter or underscore (max 63 bytes)"
        )
    return prefix


def validate_provisioning_role_name(value: object) -> str:
    """Validate a D-03 tenant database role name (stricter than validate_db_user)."""

    name = _require_text(value, "role_name", max_length=63)
    if len(name.encode("utf-8")) > 63 or not _DATABASE_NAME.match(name):
        raise ValidationError(
            "role_name must be a lowercase PostgreSQL identifier "
            "(letters, digits, underscore; max 63 bytes)"
        )
    return name


def validate_reserved_pg_name(
    name: str, *, control_db_name: str | None = None
) -> str:
    """Reject PostgreSQL reserved names, pg_* prefixes, and the control database."""

    if name in _RESERVED_PG_NAMES or name.startswith("pg_"):
        raise ValidationError(f"identifier '{name}' is reserved by PostgreSQL")
    if control_db_name is not None and name == control_db_name:
        raise ValidationError(
            f"identifier '{name}' collides with the control database name"
        )
    return name


def validate_dsn_no_inline_password(value: object, *, field: str = "dsn") -> str:
    """Validate that a DSN is non-empty and contains no inline password."""

    if not isinstance(value, str) or not value.strip():
        raise ValidationError(f"{field} must be a non-empty connection string")
    dsn = value.strip()
    if "://" in dsn:
        parsed_url = urlsplit(dsn)
        if parsed_url.password is not None:
            raise ValidationError(f"{field} must not contain an inline password")
    try:
        parsed = conninfo_to_dict(dsn)
    except Exception as exc:
        raise ValidationError(f"{field} is not a valid PostgreSQL connection string") from exc
    if "password" in parsed:
        raise ValidationError(f"{field} must not contain an inline password")
    return dsn
