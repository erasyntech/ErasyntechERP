"""Server-side tenant resolution and authorization.

Implements the ADR-002 §5 / SC-009 / SC-018 rule that tenant access is decided
on the server from an authenticated principal, never from a client-supplied
tenant identifier, and that a tenant is only usable when it is active, its
customer is active, and its database connection is active.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Iterable
from uuid import UUID

from .errors import (
    NotFoundError,
    TenantAccessDenied,
    TenantNotActive,
    TenantUnavailable,
    ValidationError,
)
from .models import (
    ConnectionStatus,
    Customer,
    CustomerStatus,
    DatabaseConnection,
    Tenant,
    coerce_uuid,
)
from .lifecycle import TenantStatus
from .repositories import CustomerRepository, ConnectionRegistryRepository, TenantRepository


@dataclass(frozen=True, slots=True)
class AuthenticatedPrincipal:
    """A server-authenticated identity together with its tenant grants."""

    subject: str
    tenant_ids: frozenset[UUID]

    @classmethod
    def from_grants(cls, subject: str, tenant_ids: Iterable[UUID | str]) -> "AuthenticatedPrincipal":
        if not isinstance(subject, str) or not subject.strip():
            raise ValueError("subject must be a non-empty string")
        return cls(
            subject=subject.strip(),
            tenant_ids=frozenset(
                coerce_uuid(tenant_id, "tenant_id") for tenant_id in tenant_ids
            ),
        )


class PlatformPermission(str, Enum):
    """Explicit capabilities for platform-level control-plane operations."""

    PROVISION_TENANT = "provision_tenant"
    CLEANUP_PROVISIONING = "cleanup_provisioning"
    VIEW_CONTROL_PLANE = "view_control_plane"
    MANAGE_TENANT_LIFECYCLE = "manage_tenant_lifecycle"
    MANAGE_ENTITLEMENTS = "manage_entitlements"
    MANAGE_RETENTION = "manage_retention"


@dataclass(frozen=True, slots=True)
class PlatformOperatorPrincipal:
    """Server-authenticated platform operator, strictly separate from tenant users."""

    subject: str
    permissions: frozenset[PlatformPermission]

    @classmethod
    def from_verified(
        cls,
        subject: object,
        permissions: Iterable[PlatformPermission | str],
    ) -> "PlatformOperatorPrincipal":
        if not isinstance(subject, str) or not subject.strip():
            raise ValidationError("platform operator subject must be a non-empty string")
        clean_subject = subject.strip()
        if len(clean_subject) > 255:
            raise ValidationError("platform operator subject must be at most 255 characters")
        coerced: set[PlatformPermission] = set()
        for perm in permissions:
            try:
                coerced.add(PlatformPermission(perm))
            except ValueError as exc:
                raise ValidationError(f"unknown platform permission: {perm!r}") from exc
        if not coerced:
            raise ValidationError("platform operator must have at least one permission")
        return cls(subject=clean_subject, permissions=frozenset(coerced))


@dataclass(frozen=True, slots=True)
class TenantRuntime:
    """Everything needed to open a tenant database session (no secrets)."""

    tenant: Tenant
    connection: DatabaseConnection
    customer: Customer


class TenantResolver:
    def __init__(
        self,
        tenants: TenantRepository,
        customers: CustomerRepository,
        connections: ConnectionRegistryRepository,
    ) -> None:
        self._tenants = tenants
        self._customers = customers
        self._connections = connections

    def resolve(
        self, principal: AuthenticatedPrincipal, requested_tenant_id: UUID | str
    ) -> TenantRuntime:
        tenant_id = coerce_uuid(requested_tenant_id, "requested_tenant_id")

        # A tenant outside the principal's grants is reported exactly like a
        # non-existent tenant, so tenant IDs cannot be enumerated.
        if tenant_id not in principal.tenant_ids:
            raise TenantAccessDenied("tenant is not available to this principal")
        try:
            tenant = self._tenants.get(tenant_id)
        except NotFoundError as exc:
            raise TenantAccessDenied("tenant is not available to this principal") from exc

        if tenant.status is not TenantStatus.ACTIVE:
            raise TenantNotActive(
                f"tenant is '{tenant.status.value}', not 'active'"
            )

        customer = self._customers.get(tenant.customer_id)
        if customer.status is not CustomerStatus.ACTIVE:
            raise TenantNotActive(f"customer is '{customer.status.value}', not 'active'")

        try:
            connection = self._connections.get_for_tenant(tenant_id)
        except NotFoundError as exc:
            raise TenantUnavailable("tenant has no database connection") from exc
        if connection.status is not ConnectionStatus.ACTIVE:
            raise TenantUnavailable(
                f"tenant database connection is '{connection.status.value}'"
            )

        return TenantRuntime(tenant=tenant, connection=connection, customer=customer)
