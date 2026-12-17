from __future__ import annotations

import pytest

from erasyntech_control import (
    InvalidTransitionError,
    TenantStatus,
    TenantUnavailable,
    ensure_transition,
)
from erasyntech_control.lifecycle import ALLOWED_TRANSITIONS

S = TenantStatus


@pytest.mark.parametrize(
    ("current", "target"),
    [
        (S.PROVISIONING, S.ACTIVE),
        (S.PROVISIONING, S.DEPROVISIONING),
        (S.ACTIVE, S.SUSPENDED),
        (S.ACTIVE, S.DEPROVISIONING),
        (S.SUSPENDED, S.ACTIVE),
        (S.SUSPENDED, S.DEPROVISIONING),
        (S.DEPROVISIONING, S.DECOMMISSIONED),
    ],
)
def test_allowed_transitions(current: TenantStatus, target: TenantStatus) -> None:
    ensure_transition(current, target)


@pytest.mark.parametrize(
    ("current", "target"),
    [
        (S.PROVISIONING, S.SUSPENDED),
        (S.PROVISIONING, S.DECOMMISSIONED),
        (S.ACTIVE, S.PROVISIONING),
        (S.ACTIVE, S.DECOMMISSIONED),
        (S.DECOMMISSIONED, S.ACTIVE),
        (S.DECOMMISSIONED, S.PROVISIONING),
    ],
)
def test_illegal_transitions(current: TenantStatus, target: TenantStatus) -> None:
    with pytest.raises(InvalidTransitionError):
        ensure_transition(current, target)


def test_decommissioned_is_terminal() -> None:
    assert ALLOWED_TRANSITIONS[S.DECOMMISSIONED] == frozenset()


def test_activation_requires_a_registered_connection(repos, create_tenant) -> None:
    tenant = create_tenant()
    with pytest.raises(TenantUnavailable):
        repos.tenants.activate(tenant.tenant_id)
    assert repos.tenants.get(tenant.tenant_id).status is S.PROVISIONING


def test_activation_records_activated_at(
    repos, create_tenant, register_connection
) -> None:
    tenant = create_tenant()
    register_connection(tenant)
    repos.connections.mark_verified(tenant.tenant_id)

    active = repos.tenants.activate(tenant.tenant_id)

    assert active.status is S.ACTIVE
    assert active.activated_at is not None


def test_activation_is_refused_when_connection_is_unverified(
    repos, create_customer, create_tenant, register_connection
) -> None:
    tenant = create_tenant()
    register_connection(tenant)

    with pytest.raises(TenantUnavailable, match="not been verified"):
        repos.tenants.activate(tenant.tenant_id)
    assert repos.tenants.get(tenant.tenant_id).status is S.PROVISIONING


def test_suspend_and_reactivate_keeps_first_activation_time(
    repos, create_tenant, register_connection
) -> None:
    tenant = create_tenant()
    register_connection(tenant)
    repos.connections.mark_verified(tenant.tenant_id)
    active = repos.tenants.activate(tenant.tenant_id)

    suspended = repos.tenants.suspend(tenant.tenant_id)
    assert suspended.status is S.SUSPENDED

    reactivated = repos.tenants.activate(tenant.tenant_id)
    assert reactivated.status is S.ACTIVE
    assert reactivated.activated_at == active.activated_at


def test_activation_is_refused_when_connection_is_not_active(
    repos, create_tenant, register_connection
) -> None:
    tenant = create_tenant()
    register_connection(tenant)
    repos.connections.set_status(tenant.tenant_id, "failed")

    with pytest.raises(TenantUnavailable):
        repos.tenants.activate(tenant.tenant_id)


def test_decommission_flow(repos, create_tenant, register_connection) -> None:
    tenant = create_tenant()
    register_connection(tenant)
    repos.connections.mark_verified(tenant.tenant_id)
    repos.tenants.activate(tenant.tenant_id)

    repos.tenants.transition(tenant.tenant_id, S.DEPROVISIONING)
    decommissioned = repos.tenants.transition(tenant.tenant_id, S.DECOMMISSIONED)

    assert decommissioned.status is S.DECOMMISSIONED
    with pytest.raises(InvalidTransitionError):
        repos.tenants.activate(tenant.tenant_id)


def test_unknown_target_status_is_rejected(repos, create_tenant) -> None:
    from erasyntech_control import ValidationError

    tenant = create_tenant()
    with pytest.raises(ValidationError):
        repos.tenants.transition(tenant.tenant_id, "archived")
