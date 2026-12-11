"""Platform administration and read-only control-plane views (Phase 6, D-05).

Strictly requires :class:`PlatformOperatorPrincipal`. Tenant users and tenant
administrators are denied with :class:`PlatformAccessDenied`. Per D-05, this
module provides operator inspection, lifecycle governance, and entitlement
administration only — it does NOT expose HTTP or CLI provisioning endpoints.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Any
from uuid import UUID

import psycopg

from .entitlements import EntitlementService, ModuleActivationRepository, ModuleEntitlementRepository
from .errors import NotFoundError, PlatformAccessDenied, ValidationError
from .lifecycle import TenantStatus
from .modules import ModuleRegistryRepository
from .models import (
    ActivationState,
    Customer,
    DatabaseConnection,
    EntitlementSource,
    ModuleActivation,
    ModuleEntitlement,
    Tenant,
    coerce_uuid,
)
from .provisioning import ProvisioningAttempt, ProvisioningAttemptRepository
from .repositories import ConnectionRegistryRepository, CustomerRepository, TenantRepository
from .resolution import PlatformOperatorPrincipal, PlatformPermission


@dataclass(frozen=True, slots=True)
class TenantOverview:
    """Sanitized platform operator summary of a tenant (no secret values)."""

    tenant_id: UUID
    customer_id: UUID
    tenant_code: str
    status: TenantStatus
    database_name: str | None
    connection_status: str | None
    last_verified_at: datetime | None
    created_at: datetime


@dataclass(frozen=True, slots=True)
class TenantDetail:
    """Sanitized platform operator detail view of a tenant and its control state."""

    tenant: Tenant
    customer: Customer
    connection: DatabaseConnection | None
    provisioning_attempts: tuple[ProvisioningAttempt, ...]
    entitlements: tuple[ModuleEntitlement, ...]
    activations: tuple[ModuleActivation, ...]


class PlatformAdminService:
    """Server-side platform operator control-plane service (no D-05 provisioning)."""

    def __init__(self, control_connection: psycopg.Connection) -> None:
        self._conn = control_connection
        self._customers = CustomerRepository(control_connection)
        self._connections = ConnectionRegistryRepository(control_connection)
        self._tenants = TenantRepository(control_connection, self._connections)
        self._attempts = ProvisioningAttemptRepository(control_connection)
        self._modules = ModuleRegistryRepository(control_connection)
        self._entitlements = EntitlementService(control_connection)
        self._entitlement_repo = ModuleEntitlementRepository(
            control_connection, self._modules
        )
        self._activation_repo = ModuleActivationRepository(
            control_connection, self._modules
        )

    @staticmethod
    def _require_operator(
        principal: object, permission: PlatformPermission
    ) -> PlatformOperatorPrincipal:
        if not isinstance(principal, PlatformOperatorPrincipal):
            raise PlatformAccessDenied("authenticated platform operator is required")
        if permission not in principal.permissions:
            raise PlatformAccessDenied(
                f"platform operator lacks '{permission.value}' permission"
            )
        return principal

    def list_tenants(
        self,
        principal: object,
        *,
        status: TenantStatus | str | None = None,
    ) -> list[TenantOverview]:
        """List tenants and sanitized DB metadata for platform operators."""
        self._require_operator(principal, PlatformPermission.VIEW_CONTROL_PLANE)
        params: list[Any] = []
        where_clause = ""
        if status is not None:
            try:
                target_status = TenantStatus(status)
            except ValueError as exc:
                raise ValidationError(f"unknown tenant status: {status!r}") from exc
            where_clause = "where t.status = %s"
            params.append(target_status.value)

        rows = self._conn.execute(
            f"""
            select t.tenant_id,
                   t.customer_id,
                   t.tenant_code,
                   t.status,
                   t.created_at,
                   dc.database_name,
                   dc.status as connection_status,
                   dc.last_verified_at
              from tenant t
              left join database_connection dc on dc.tenant_id = t.tenant_id
              {where_clause}
             order by t.created_at asc, t.tenant_code asc
            """,
            params,
        ).fetchall()

        return [
            TenantOverview(
                tenant_id=row["tenant_id"],
                customer_id=row["customer_id"],
                tenant_code=row["tenant_code"],
                status=TenantStatus(row["status"]),
                database_name=row["database_name"],
                connection_status=row["connection_status"],
                last_verified_at=row["last_verified_at"],
                created_at=row["created_at"],
            )
            for row in rows
        ]

    def list_provisioning_attempts(
        self, principal: object, tenant_id: UUID | str
    ) -> list[ProvisioningAttempt]:
        """Return append-only provisioning attempt history for a tenant."""
        self._require_operator(principal, PlatformPermission.VIEW_CONTROL_PLANE)
        tid = coerce_uuid(tenant_id, "tenant_id")
        return self._attempts.list_for_tenant(tid)

    def get_tenant_detail(
        self, principal: object, tenant_id: UUID | str
    ) -> TenantDetail:
        """Return sanitized tenant, customer, connection, attempt, and entitlement state."""
        self._require_operator(principal, PlatformPermission.VIEW_CONTROL_PLANE)
        tid = coerce_uuid(tenant_id, "tenant_id")
        tenant = self._tenants.get(tid)
        customer = self._customers.get(tenant.customer_id)
        try:
            connection: DatabaseConnection | None = self._connections.get_for_tenant(tid)
        except NotFoundError:
            connection = None
        attempts = tuple(self._attempts.list_for_tenant(tid))
        entitlements = tuple(self._entitlement_repo.list_for_tenant(tid))
        act_rows = self._conn.execute(
            "select * from module_activation_sync where tenant_id = %s order by module_id",
            (tid,),
        ).fetchall()
        activations = tuple(ModuleActivation.from_row(r) for r in act_rows)
        return TenantDetail(
            tenant=tenant,
            customer=customer,
            connection=connection,
            provisioning_attempts=attempts,
            entitlements=entitlements,
            activations=activations,
        )

    def transition_tenant_status(
        self,
        principal: object,
        tenant_id: UUID | str,
        target_status: TenantStatus | str,
    ) -> Tenant:
        """Transition a tenant through the lifecycle state machine."""
        self._require_operator(principal, PlatformPermission.MANAGE_TENANT_LIFECYCLE)
        return self._tenants.transition(tenant_id, target_status)

    def grant_entitlement(
        self,
        principal: object,
        tenant_id: UUID | str,
        module_code: str,
        *,
        source: EntitlementSource | str = EntitlementSource.PLAN_BASE,
        valid_until: datetime | None = None,
    ) -> ModuleEntitlement:
        """Grant a module entitlement to a tenant as a platform operator."""
        operator = self._require_operator(principal, PlatformPermission.MANAGE_ENTITLEMENTS)
        kwargs: dict[str, Any] = {
            "tenant_id": tenant_id,
            "module_code": module_code,
            "source": source,
            "granted_by": operator.subject,
        }
        if valid_until is not None:
            kwargs["valid_until"] = valid_until
        return self._entitlements.grant(**kwargs)

    def revoke_entitlement(
        self,
        principal: object,
        tenant_id: UUID | str,
        module_code: str,
    ) -> ModuleEntitlement:
        """Revoke a tenant's active entitlement for a module."""
        self._require_operator(principal, PlatformPermission.MANAGE_ENTITLEMENTS)
        return self._entitlements.revoke(tenant_id, module_code)

    def record_module_activation(
        self,
        principal: object,
        tenant_id: UUID | str,
        module_code: str,
        state: ActivationState | str,
    ) -> ModuleActivation:
        """Record a tenant module activation state in the control database."""
        self._require_operator(principal, PlatformPermission.MANAGE_ENTITLEMENTS)
        return self._entitlements.record_activation(
            tenant_id=tenant_id,
            module_code=module_code,
            activation_state=state,
        )
