"""Exception hierarchy for the central SaaS control database."""


class ControlDatabaseError(Exception):
    """Base error for all control-database operations."""


class ValidationError(ControlDatabaseError, ValueError):
    """An input value violates a control-database rule."""


class NotFoundError(ControlDatabaseError):
    """A requested control-database record does not exist."""


class DuplicateEntityError(ControlDatabaseError):
    """A unique control-database constraint was violated."""


class InvalidTransitionError(ControlDatabaseError):
    """A tenant lifecycle transition is not permitted."""


class TenantAccessDenied(ControlDatabaseError):
    """The authenticated principal may not access the requested tenant."""


class TenantNotActive(ControlDatabaseError):
    """The tenant exists for this principal but is not active."""


class TenantUnavailable(ControlDatabaseError):
    """The tenant is active but has no usable database connection."""


class ModuleBlockedError(ControlDatabaseError):
    """The module is blocked or its classification is unresolved."""


class HealthcareResearchOnlyError(ControlDatabaseError):
    """The module is reserved for Healthcare research and cannot be granted."""


class ModuleNotAvailableError(ControlDatabaseError):
    """The module is deprecated or otherwise not available for new grants."""


class PlatformAccessDenied(ControlDatabaseError):
    """The caller is not an authorized platform operator for this action."""


class SecretStoreError(ControlDatabaseError):
    """Secret-store creation, retrieval, or rotation failed."""


class ProvisioningError(ControlDatabaseError):
    """Tenant database provisioning failed."""


class ProvisioningConflictError(ProvisioningError):
    """Another provisioning or cleanup operation is already active for this tenant."""


class ProvisioningCleanupError(ProvisioningError):
    """Compensating cleanup of external provisioning artefacts failed."""
