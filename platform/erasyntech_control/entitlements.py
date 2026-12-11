"""Per-tenant module entitlements and fail-closed access evaluation.

Implements the entitlement/activation separation from ADR-002 and SRS FR-034:
access requires BOTH a valid central entitlement AND an active tenant-side
module activation. Every missing or ambiguous input denies access.

This module is a control-plane decision point only. It does not assume an
application-server enforcement location (ADR-003 is Proposed).
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from enum import Enum
from typing import Any
from uuid import UUID, uuid4

import psycopg
from psycopg import errors as pg_errors
from psycopg.types.json import Jsonb

from . import validation
from .errors import (
    ControlDatabaseError,
    DuplicateEntityError,
    HealthcareResearchOnlyError,
    ModuleBlockedError,
    ModuleNotAvailableError,
    NotFoundError,
    ValidationError,
)
from .lifecycle import TenantStatus
from .models import (
    ActivationState,
    CustomerStatus,
    EntitlementSource,
    Module,
    ModuleActivation,
    ModuleClassification,
    ModuleEntitlement,
    ModuleStatus,
    SyncStatus,
    coerce_uuid,
)
from .modules import ModuleRegistryRepository
from .repositories import CustomerRepository, TenantRepository
from .resolution import AuthenticatedPrincipal

_TRYTON_MODULE_STATES = frozenset(
    {"to activate", "to upgrade", "to remove", "active", "inactive"}
)


class AccessDenialReason(str, Enum):
    ACCESS_DENIED = "access_denied"
    TENANT_NOT_FOUND = "tenant_not_found"
    TENANT_NOT_ACTIVE = "tenant_not_active"
    CUSTOMER_NOT_ACTIVE = "customer_not_active"
    MODULE_NOT_FOUND = "module_not_found"
    MODULE_BLOCKED = "module_blocked"
    MODULE_NOT_AVAILABLE = "module_not_available"
    HEALTHCARE_RESEARCH_ONLY = "healthcare_research_only"
    NOT_ENTITLED = "not_entitled"
    ENTITLEMENT_NOT_YET_VALID = "entitlement_not_yet_valid"
    ENTITLEMENT_EXPIRED = "entitlement_expired"
    NOT_ACTIVE = "not_active"


@dataclass(frozen=True, slots=True)
class ModuleAccessDecision:
    allowed: bool
    reason: AccessDenialReason | None
    module: Module | None
    entitlement: ModuleEntitlement | None
    activation: ModuleActivation | None

    @classmethod
    def allow(
        cls,
        module: Module,
        entitlement: ModuleEntitlement,
        activation: ModuleActivation,
    ) -> "ModuleAccessDecision":
        return cls(True, None, module, entitlement, activation)

    @classmethod
    def deny(
        cls,
        reason: AccessDenialReason,
        *,
        module: Module | None = None,
        entitlement: ModuleEntitlement | None = None,
        activation: ModuleActivation | None = None,
    ) -> "ModuleAccessDecision":
        return cls(False, reason, module, entitlement, activation)


class ModuleEntitlementRepository:
    def __init__(
        self, connection: psycopg.Connection, modules: ModuleRegistryRepository
    ) -> None:
        self._conn = connection
        self._modules = modules

    def grant(
        self,
        *,
        tenant_id: UUID | str,
        module_code: object,
        source: EntitlementSource | str,
        granted_by: object,
        valid_from: datetime | None = None,
        valid_until: datetime | None = None,
        feature_flags: dict[str, Any] | None = None,
        limits: dict[str, Any] | None = None,
        grant_reason: object | None = None,
    ) -> ModuleEntitlement:
        module = self._modules.get_by_code(module_code)
        try:
            entitlement_source = EntitlementSource(source)
        except ValueError as exc:
            raise ValidationError(f"unknown entitlement source: {source!r}") from exc
        validation.validate_validity_window(
            valid_from if valid_from is not None else datetime.now(timezone.utc),
            valid_until,
        )

        params = {
            "entitlement_id": uuid4(),
            "tenant_id": coerce_uuid(tenant_id, "tenant_id"),
            "module_id": module.module_id,
            "source": entitlement_source.value,
            "valid_from": valid_from,
            "valid_until": valid_until,
            "feature_flags": Jsonb(validation.validate_json_object(
                {} if feature_flags is None else feature_flags, "feature_flags"
            )),
            "limits": Jsonb(validation.validate_json_object(
                {} if limits is None else limits, "limits"
            )),
            "granted_by": validation.validate_granted_by(granted_by),
            "grant_reason": validation.validate_grant_reason(grant_reason),
        }
        try:
            with self._conn.transaction():
                row = self._conn.execute(
                    """
                    insert into module_entitlement (
                        entitlement_id, tenant_id, module_id, entitled, source,
                        valid_from, valid_until, feature_flags, limits,
                        granted_by, grant_reason
                    ) values (
                        %(entitlement_id)s, %(tenant_id)s, %(module_id)s, true,
                        %(source)s, coalesce(%(valid_from)s, now()),
                        %(valid_until)s, %(feature_flags)s, %(limits)s,
                        %(granted_by)s, %(grant_reason)s
                    )
                    returning *
                    """,
                    params,
                ).fetchone()
        except pg_errors.UniqueViolation as exc:
            raise DuplicateEntityError(
                f"tenant already has an entitlement for {module.module_code}"
            ) from exc
        except pg_errors.ForeignKeyViolation as exc:
            raise NotFoundError(f"tenant {params['tenant_id']} not found") from exc
        if row is None:  # pragma: no cover - insert always returns a row
            raise ControlDatabaseError("entitlement insert returned no row")
        return ModuleEntitlement.from_row(row)

    def revoke(
        self, tenant_id: UUID | str, module_code: object, *, at: datetime | None = None
    ) -> ModuleEntitlement:
        module = self._modules.get_by_code(module_code)
        identifier = coerce_uuid(tenant_id, "tenant_id")
        row = self._conn.execute(
            """
            update module_entitlement
               set entitled = false,
                   valid_until = greatest(coalesce(%s, now()), valid_from)
             where tenant_id = %s and module_id = %s
            returning *
            """,
            (at, identifier, module.module_id),
        ).fetchone()
        if row is None:
            raise NotFoundError(
                f"tenant {identifier} has no entitlement for {module.module_code}"
            )
        return ModuleEntitlement.from_row(row)

    def find(
        self, tenant_id: UUID | str, module_code: object
    ) -> ModuleEntitlement | None:
        module = self._modules.find_by_code(module_code)
        if module is None:
            return None
        identifier = coerce_uuid(tenant_id, "tenant_id")
        row = self._conn.execute(
            """
            select * from module_entitlement
             where tenant_id = %s and module_id = %s
            """,
            (identifier, module.module_id),
        ).fetchone()
        return ModuleEntitlement.from_row(row) if row is not None else None

    def get(self, tenant_id: UUID | str, module_code: object) -> ModuleEntitlement:
        entitlement = self.find(tenant_id, module_code)
        if entitlement is None:
            raise NotFoundError(
                f"tenant {tenant_id} has no entitlement for module '{module_code}'"
            )
        return entitlement

    def list_for_tenant(self, tenant_id: UUID | str) -> list[ModuleEntitlement]:
        identifier = coerce_uuid(tenant_id, "tenant_id")
        rows = self._conn.execute(
            """
            select * from module_entitlement
             where tenant_id = %s
             order by module_id
            """,
            (identifier,),
        ).fetchall()
        return [ModuleEntitlement.from_row(row) for row in rows]


class ModuleActivationRepository:
    def __init__(
        self, connection: psycopg.Connection, modules: ModuleRegistryRepository
    ) -> None:
        self._conn = connection
        self._modules = modules

    def upsert(
        self,
        *,
        tenant_id: UUID | str,
        module_code: object,
        activation_state: ActivationState | str,
        tryton_module_state: str | None = None,
        sync_status: SyncStatus | str = SyncStatus.SYNCED,
        drift_details: dict[str, Any] | None = None,
    ) -> ModuleActivation:
        module = self._modules.get_by_code(module_code)
        try:
            state = ActivationState(activation_state)
        except ValueError as exc:
            raise ValidationError(
                f"unknown activation state: {activation_state!r}"
            ) from exc
        try:
            sync = SyncStatus(sync_status)
        except ValueError as exc:
            raise ValidationError(f"unknown sync status: {sync_status!r}") from exc
        if tryton_module_state is not None and tryton_module_state not in _TRYTON_MODULE_STATES:
            raise ValidationError(
                f"unknown Tryton module state: {tryton_module_state!r}"
            )

        params = {
            "sync_id": uuid4(),
            "tenant_id": coerce_uuid(tenant_id, "tenant_id"),
            "module_id": module.module_id,
            "activation_state": state.value,
            "tryton_module_state": tryton_module_state,
            "sync_status": sync.value,
            "drift_details": Jsonb(drift_details) if drift_details is not None else None,
        }
        try:
            row = self._conn.execute(
                """
                insert into module_activation_sync (
                    sync_id, tenant_id, module_id, activation_state,
                    tryton_module_state, sync_status, drift_details,
                    activated_at, deactivated_at, last_synced_at
                ) values (
                    %(sync_id)s, %(tenant_id)s, %(module_id)s,
                    %(activation_state)s::varchar, %(tryton_module_state)s,
                    %(sync_status)s, %(drift_details)s,
                    case when %(activation_state)s::varchar = 'active' then now() end,
                    case when %(activation_state)s::varchar = 'inactive' then now() end,
                    now()
                )
                on conflict (tenant_id, module_id) do update
                   set activation_state = excluded.activation_state,
                       tryton_module_state = excluded.tryton_module_state,
                       sync_status = excluded.sync_status,
                       drift_details = excluded.drift_details,
                       last_synced_at = now(),
                       activated_at = case
                           when excluded.activation_state = 'active'
                               then coalesce(module_activation_sync.activated_at, now())
                           else module_activation_sync.activated_at
                       end,
                       deactivated_at = case
                           when excluded.activation_state = 'inactive'
                               then now()
                           else module_activation_sync.deactivated_at
                       end
                returning *
                """,
                params,
            ).fetchone()
        except pg_errors.ForeignKeyViolation as exc:
            raise NotFoundError(f"tenant {params['tenant_id']} not found") from exc
        if row is None:  # pragma: no cover - upsert always returns a row
            raise ControlDatabaseError("activation upsert returned no row")
        return ModuleActivation.from_row(row)

    def set_state(
        self,
        tenant_id: UUID | str,
        module_code: object,
        activation_state: ActivationState | str,
        **kwargs: Any,
    ) -> ModuleActivation:
        return self.upsert(
            tenant_id=tenant_id,
            module_code=module_code,
            activation_state=activation_state,
            **kwargs,
        )

    def find(
        self, tenant_id: UUID | str, module_code: object
    ) -> ModuleActivation | None:
        module = self._modules.find_by_code(module_code)
        if module is None:
            return None
        identifier = coerce_uuid(tenant_id, "tenant_id")
        row = self._conn.execute(
            """
            select * from module_activation_sync
             where tenant_id = %s and module_id = %s
            """,
            (identifier, module.module_id),
        ).fetchone()
        return ModuleActivation.from_row(row) if row is not None else None

    def get(self, tenant_id: UUID | str, module_code: object) -> ModuleActivation:
        activation = self.find(tenant_id, module_code)
        if activation is None:
            raise NotFoundError(
                f"tenant {tenant_id} has no activation for module '{module_code}'"
            )
        return activation


class EntitlementService:
    """Fail-closed authorization for per-tenant module access."""

    def __init__(self, connection: psycopg.Connection) -> None:
        self._conn = connection
        self._modules = ModuleRegistryRepository(connection)
        self._entitlements = ModuleEntitlementRepository(connection, self._modules)
        self._activations = ModuleActivationRepository(connection, self._modules)
        self._tenants = TenantRepository(connection)
        self._customers = CustomerRepository(connection)

    @property
    def modules(self) -> ModuleRegistryRepository:
        return self._modules

    @property
    def entitlements(self) -> ModuleEntitlementRepository:
        return self._entitlements

    @property
    def activations(self) -> ModuleActivationRepository:
        return self._activations

    def grant(self, *, tenant_id: UUID | str, module_code: object, **kwargs: Any) -> ModuleEntitlement:
        module = self._modules.get_by_code(module_code)
        self._ensure_grantable(module)
        tenant = self._tenants.get(tenant_id)
        return self._entitlements.grant(
            tenant_id=tenant.tenant_id, module_code=module.module_code, **kwargs
        )

    def revoke(
        self, tenant_id: UUID | str, module_code: object, *, at: datetime | None = None
    ) -> ModuleEntitlement:
        return self._entitlements.revoke(tenant_id, module_code, at=at)

    def record_activation(
        self,
        *,
        tenant_id: UUID | str,
        module_code: object,
        activation_state: ActivationState | str,
        tryton_module_state: str | None = None,
        sync_status: SyncStatus | str = SyncStatus.SYNCED,
        drift_details: dict[str, Any] | None = None,
    ) -> ModuleActivation:
        module = self._modules.get_by_code(module_code)
        self._ensure_not_blocked(module)
        try:
            target_state = ActivationState(activation_state)
        except ValueError as exc:
            raise ValidationError(
                f"unknown activation state: {activation_state!r}"
            ) from exc
        if (
            target_state is ActivationState.ACTIVE
            and module.status is not ModuleStatus.AVAILABLE
        ):
            raise ModuleNotAvailableError(
                f"{module.module_code} is '{module.status.value}' and cannot be activated"
            )
        return self._activations.upsert(
            tenant_id=tenant_id,
            module_code=module.module_code,
            activation_state=activation_state,
            tryton_module_state=tryton_module_state,
            sync_status=sync_status,
            drift_details=drift_details,
        )

    def evaluate(
        self,
        tenant_id: UUID | str,
        module_code: object,
        *,
        at: datetime | None = None,
    ) -> ModuleAccessDecision:
        identifier = coerce_uuid(tenant_id, "tenant_id")
        module = self._modules.find_by_code(module_code)
        if module is None:
            return ModuleAccessDecision.deny(AccessDenialReason.MODULE_NOT_FOUND)

        module_denial = self._module_denial(module)
        if module_denial is not None:
            return ModuleAccessDecision.deny(module_denial, module=module)

        try:
            tenant = self._tenants.get(identifier)
        except NotFoundError:
            return ModuleAccessDecision.deny(
                AccessDenialReason.TENANT_NOT_FOUND, module=module
            )
        if tenant.status is not TenantStatus.ACTIVE:
            return ModuleAccessDecision.deny(
                AccessDenialReason.TENANT_NOT_ACTIVE, module=module
            )

        try:
            customer = self._customers.get(tenant.customer_id)
        except NotFoundError:  # pragma: no cover - FK guarantees a customer
            return ModuleAccessDecision.deny(
                AccessDenialReason.CUSTOMER_NOT_ACTIVE, module=module
            )
        if customer.status is not CustomerStatus.ACTIVE:
            return ModuleAccessDecision.deny(
                AccessDenialReason.CUSTOMER_NOT_ACTIVE, module=module
            )

        entitlement = self._entitlements.find(identifier, module.module_code)
        if entitlement is None or not entitlement.entitled:
            return ModuleAccessDecision.deny(
                AccessDenialReason.NOT_ENTITLED, module=module
            )

        if at is not None:
            now = at if at.tzinfo is not None else at.replace(tzinfo=timezone.utc)
        else:
            row = self._conn.execute("select clock_timestamp() as db_now").fetchone()
            now = row["db_now"] if row is not None else datetime.now(timezone.utc)
        if entitlement.valid_from > now:
            return ModuleAccessDecision.deny(
                AccessDenialReason.ENTITLEMENT_NOT_YET_VALID,
                module=module,
                entitlement=entitlement,
            )
        if entitlement.valid_until is not None and entitlement.valid_until <= now:
            return ModuleAccessDecision.deny(
                AccessDenialReason.ENTITLEMENT_EXPIRED,
                module=module,
                entitlement=entitlement,
            )

        activation = self._activations.find(identifier, module.module_code)
        if activation is None or activation.activation_state is not ActivationState.ACTIVE:
            return ModuleAccessDecision.deny(
                AccessDenialReason.NOT_ACTIVE,
                module=module,
                entitlement=entitlement,
                activation=activation,
            )

        return ModuleAccessDecision.allow(module, entitlement, activation)

    def evaluate_for(
        self,
        principal: AuthenticatedPrincipal,
        requested_tenant_id: UUID | str,
        module_code: object,
    ) -> ModuleAccessDecision:
        tenant_id = coerce_uuid(requested_tenant_id, "requested_tenant_id")
        if tenant_id not in principal.tenant_ids:
            return ModuleAccessDecision.deny(AccessDenialReason.ACCESS_DENIED)
        return self.evaluate(tenant_id, module_code)

    def _module_denial(self, module: Module) -> AccessDenialReason | None:
        if module.is_healthcare_research_only:
            return AccessDenialReason.HEALTHCARE_RESEARCH_ONLY
        if (
            module.status is ModuleStatus.BLOCKED
            or module.classification is ModuleClassification.UNRESOLVED
        ):
            return AccessDenialReason.MODULE_BLOCKED
        if module.status is not ModuleStatus.AVAILABLE:
            return AccessDenialReason.MODULE_NOT_AVAILABLE
        return None

    def _ensure_not_blocked(self, module: Module) -> None:
        denial = self._module_denial(module)
        if denial is AccessDenialReason.HEALTHCARE_RESEARCH_ONLY:
            raise HealthcareResearchOnlyError(
                f"{module.module_code} is Healthcare research-only"
            )
        if denial is AccessDenialReason.MODULE_BLOCKED:
            raise ModuleBlockedError(f"{module.module_code} is blocked")

    def _ensure_grantable(self, module: Module) -> None:
        denial = self._module_denial(module)
        if denial is AccessDenialReason.HEALTHCARE_RESEARCH_ONLY:
            raise HealthcareResearchOnlyError(
                f"{module.module_code} is Healthcare research-only"
            )
        if denial is AccessDenialReason.MODULE_BLOCKED:
            raise ModuleBlockedError(
                f"{module.module_code} is blocked and cannot be entitled"
            )
        if denial is AccessDenialReason.MODULE_NOT_AVAILABLE:
            raise ModuleNotAvailableError(
                f"{module.module_code} is '{module.status.value}' and cannot be entitled"
            )
