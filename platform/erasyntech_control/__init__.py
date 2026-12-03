"""Erasyntech ERP central SaaS control database foundation.

Public surface for the first Phase 6 vertical slice:

* controlled SQL migrations (``apply_migrations``)
* customer / tenant / database-connection repositories
* tenant lifecycle state machine
* server-side tenant authorization and resolution

See ADR-002 (Accepted) and ``sql/001_control_db_core.sql`` for scope notes.
"""

from .config import ControlDatabaseConfig
from .entitlements import (
    AccessDenialReason,
    EntitlementService,
    ModuleAccessDecision,
    ModuleActivationRepository,
    ModuleEntitlementRepository,
)
from .errors import (
    ControlDatabaseError,
    DuplicateEntityError,
    HealthcareResearchOnlyError,
    InvalidTransitionError,
    ModuleBlockedError,
    ModuleNotAvailableError,
    NotFoundError,
    TenantAccessDenied,
    TenantNotActive,
    TenantUnavailable,
    ValidationError,
)
from .lifecycle import ALLOWED_TRANSITIONS, TenantStatus, ensure_transition
from .migrations import apply_migrations
from .models import (
    ActivationState,
    ConnectionStatus,
    Customer,
    CustomerStatus,
    DatabaseConnection,
    EntitlementSource,
    MappingStatus,
    Module,
    ModuleActivation,
    ModuleClassification,
    ModuleEntitlement,
    ModuleStatus,
    SyncStatus,
    Tenant,
)
from .modules import ModuleRegistryRepository
from .repositories import (
    ConnectionRegistryRepository,
    CustomerRepository,
    TenantRepository,
)
from .resolution import AuthenticatedPrincipal, TenantResolver, TenantRuntime

__all__ = [
    "ALLOWED_TRANSITIONS",
    "AccessDenialReason",
    "ActivationState",
    "AuthenticatedPrincipal",
    "ConnectionRegistryRepository",
    "ConnectionStatus",
    "ControlDatabaseConfig",
    "ControlDatabaseError",
    "Customer",
    "CustomerRepository",
    "CustomerStatus",
    "DatabaseConnection",
    "DuplicateEntityError",
    "EntitlementService",
    "EntitlementSource",
    "HealthcareResearchOnlyError",
    "InvalidTransitionError",
    "MappingStatus",
    "Module",
    "ModuleAccessDecision",
    "ModuleActivation",
    "ModuleActivationRepository",
    "ModuleBlockedError",
    "ModuleClassification",
    "ModuleEntitlement",
    "ModuleEntitlementRepository",
    "ModuleNotAvailableError",
    "ModuleRegistryRepository",
    "ModuleStatus",
    "NotFoundError",
    "SyncStatus",
    "Tenant",
    "TenantAccessDenied",
    "TenantNotActive",
    "TenantRepository",
    "TenantResolver",
    "TenantRuntime",
    "TenantStatus",
    "TenantUnavailable",
    "ValidationError",
    "apply_migrations",
    "ensure_transition",
]
