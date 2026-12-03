"""Erasyntech ERP central SaaS control database foundation.

Public surface for the first Phase 6 vertical slice:

* controlled SQL migrations (``apply_migrations``)
* customer / tenant / database-connection repositories
* tenant lifecycle state machine
* server-side tenant authorization and resolution

See ADR-002 (Accepted) and ``sql/001_control_db_core.sql`` for scope notes.
"""

from .config import ControlDatabaseConfig
from .errors import (
    ControlDatabaseError,
    DuplicateEntityError,
    InvalidTransitionError,
    NotFoundError,
    TenantAccessDenied,
    TenantNotActive,
    TenantUnavailable,
    ValidationError,
)
from .lifecycle import ALLOWED_TRANSITIONS, TenantStatus, ensure_transition
from .migrations import apply_migrations
from .models import (
    ConnectionStatus,
    Customer,
    CustomerStatus,
    DatabaseConnection,
    Tenant,
)
from .repositories import (
    ConnectionRegistryRepository,
    CustomerRepository,
    TenantRepository,
)
from .resolution import AuthenticatedPrincipal, TenantResolver, TenantRuntime

__all__ = [
    "ALLOWED_TRANSITIONS",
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
    "InvalidTransitionError",
    "NotFoundError",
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
