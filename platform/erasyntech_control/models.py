"""Immutable read models for the control database."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from typing import Any
from uuid import UUID

from .errors import ValidationError
from .lifecycle import TenantStatus


class CustomerStatus(str, Enum):
    ACTIVE = "active"
    SUSPENDED = "suspended"
    CLOSED = "closed"


class ConnectionStatus(str, Enum):
    ACTIVE = "active"
    MAINTENANCE = "maintenance"
    FAILED = "failed"
    ROTATING = "rotating"


@dataclass(frozen=True, slots=True)
class Customer:
    customer_id: UUID
    legal_name: str
    trade_name: str | None
    registration_number: str | None
    tax_id: str | None
    primary_contact_email: str
    primary_contact_phone: str | None
    billing_address: dict[str, Any] | None
    status: CustomerStatus
    created_at: datetime
    updated_at: datetime

    @classmethod
    def from_row(cls, row: dict[str, Any]) -> "Customer":
        return cls(
            customer_id=row["customer_id"],
            legal_name=row["legal_name"],
            trade_name=row["trade_name"],
            registration_number=row["registration_number"],
            tax_id=row["tax_id"],
            primary_contact_email=row["primary_contact_email"],
            primary_contact_phone=row["primary_contact_phone"],
            billing_address=row["billing_address"],
            status=CustomerStatus(row["status"]),
            created_at=row["created_at"],
            updated_at=row["updated_at"],
        )


@dataclass(frozen=True, slots=True)
class Tenant:
    tenant_id: UUID
    customer_id: UUID
    tenant_code: str
    display_name: str
    industry_id: str
    industry_package_code: str | None
    status: TenantStatus
    timezone: str
    default_currency: str
    default_language: str
    created_at: datetime
    updated_at: datetime
    activated_at: datetime | None

    @classmethod
    def from_row(cls, row: dict[str, Any]) -> "Tenant":
        return cls(
            tenant_id=row["tenant_id"],
            customer_id=row["customer_id"],
            tenant_code=row["tenant_code"],
            display_name=row["display_name"],
            industry_id=row["industry_id"],
            industry_package_code=row["industry_package_code"],
            status=TenantStatus(row["status"]),
            timezone=row["timezone"],
            default_currency=row["default_currency"],
            default_language=row["default_language"],
            created_at=row["created_at"],
            updated_at=row["updated_at"],
            activated_at=row["activated_at"],
        )


@dataclass(frozen=True, slots=True)
class DatabaseConnection:
    """Tenant database connection metadata.

    This object deliberately carries no password. ``encrypted_password_ref`` is
    a reference to an external secret store (ADR-002 §5, DR-013).
    """

    connection_id: UUID
    tenant_id: UUID
    host: str
    port: int
    database_name: str
    db_user: str
    encrypted_password_ref: str
    ssl_mode: str
    pool_size: int
    pool_timeout: int
    is_primary: bool
    status: ConnectionStatus
    last_verified_at: datetime | None
    created_at: datetime
    updated_at: datetime

    @classmethod
    def from_row(cls, row: dict[str, Any]) -> "DatabaseConnection":
        return cls(
            connection_id=row["connection_id"],
            tenant_id=row["tenant_id"],
            host=row["host"],
            port=row["port"],
            database_name=row["database_name"],
            db_user=row["db_user"],
            encrypted_password_ref=row["encrypted_password_ref"],
            ssl_mode=row["ssl_mode"],
            pool_size=row["pool_size"],
            pool_timeout=row["pool_timeout"],
            is_primary=row["is_primary"],
            status=ConnectionStatus(row["status"]),
            last_verified_at=row["last_verified_at"],
            created_at=row["created_at"],
            updated_at=row["updated_at"],
        )

    def __repr__(self) -> str:  # never leak secret-store references into logs
        return (
            f"DatabaseConnection(connection_id={self.connection_id!r}, "
            f"tenant_id={self.tenant_id!r}, host={self.host!r}, "
            f"port={self.port!r}, database_name={self.database_name!r}, "
            f"db_user={self.db_user!r}, status={self.status.value!r})"
        )


def coerce_uuid(value: object, field: str) -> UUID:
    if isinstance(value, UUID):
        return value
    try:
        return UUID(str(value))
    except (TypeError, ValueError, AttributeError) as exc:
        raise ValidationError(f"{field} must be a UUID") from exc
