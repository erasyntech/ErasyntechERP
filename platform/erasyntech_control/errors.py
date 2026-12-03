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
