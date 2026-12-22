"""Tenant lifecycle state machine.

States and transitions follow ADR-002 §3 ("Tenant Status and Lifecycle") and
the lifecycle column defined in the control-database schema design
(CENTRAL-CONTROL-DB-ENTITLEMENT-SCHEMA.md §3.2).

The state machine is intentionally small and explicit. Adding a state requires
updating both this module and the ``tenant_status_valid`` database constraint.
"""

from __future__ import annotations

from enum import Enum
from typing import Final

from .errors import InvalidTransitionError


class TenantStatus(str, Enum):
    PROVISIONING = "provisioning"
    ACTIVE = "active"
    SUSPENDED = "suspended"
    DEPROVISIONING = "deprovisioning"
    DECOMMISSIONED = "decommissioned"


ALLOWED_TRANSITIONS: Final[dict[TenantStatus, frozenset[TenantStatus]]] = {
    TenantStatus.PROVISIONING: frozenset(
        {TenantStatus.ACTIVE, TenantStatus.DEPROVISIONING}
    ),
    TenantStatus.ACTIVE: frozenset(
        {TenantStatus.SUSPENDED, TenantStatus.DEPROVISIONING}
    ),
    TenantStatus.SUSPENDED: frozenset(
        {TenantStatus.ACTIVE, TenantStatus.DEPROVISIONING}
    ),
    TenantStatus.DEPROVISIONING: frozenset({TenantStatus.DECOMMISSIONED}),
    # Decommissioned is terminal: a new tenant is required to return service.
    TenantStatus.DECOMMISSIONED: frozenset(),
}


def ensure_transition(current: TenantStatus, target: TenantStatus) -> None:
    """Raise :class:`InvalidTransitionError` if the transition is not allowed."""

    if target not in ALLOWED_TRANSITIONS[current]:
        allowed = ", ".join(sorted(status.value for status in ALLOWED_TRANSITIONS[current]))
        raise InvalidTransitionError(
            f"cannot move tenant from '{current.value}' to '{target.value}'; "
            f"allowed target states: {allowed or 'none (terminal state)'}"
        )
