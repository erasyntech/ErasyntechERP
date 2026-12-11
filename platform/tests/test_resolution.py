from __future__ import annotations

from uuid import uuid4

import pytest

from erasyntech_control import (
    AuthenticatedPrincipal,
    TenantAccessDenied,
    TenantNotActive,
    TenantUnavailable,
)


def _active_tenant(repos, create_customer, create_tenant, register_connection, code: str):
    customer = create_customer(
        legal_name=f"{code.title()} Ltd",
        primary_contact_email=f"ops@{code}.example",
    )
    tenant = create_tenant(
        customer=customer, tenant_code=code, display_name=f"{code.title()} Tenant"
    )
    register_connection(tenant)
    repos.connections.mark_verified(tenant.tenant_id)
    return repos.tenants.activate(tenant.tenant_id), customer


def test_resolve_active_tenant(
    repos, create_customer, create_tenant, register_connection
) -> None:
    tenant, customer = _active_tenant(
        repos, create_customer, create_tenant, register_connection, "tenant-a"
    )
    principal = AuthenticatedPrincipal.from_grants("user-1", [tenant.tenant_id])

    runtime = repos.resolver.resolve(principal, tenant.tenant_id)

    assert runtime.tenant.tenant_id == tenant.tenant_id
    assert runtime.customer.customer_id == customer.customer_id
    assert runtime.connection.database_name == "tenant_tenant_a"
    assert not hasattr(runtime.connection, "password")
    assert "vault://" not in repr(runtime.connection)


def test_cross_tenant_access_is_denied(
    repos, create_customer, create_tenant, register_connection
) -> None:
    tenant_a, _ = _active_tenant(
        repos, create_customer, create_tenant, register_connection, "tenant-a"
    )
    tenant_b, _ = _active_tenant(
        repos, create_customer, create_tenant, register_connection, "tenant-b"
    )
    principal = AuthenticatedPrincipal.from_grants("user-1", [tenant_a.tenant_id])

    with pytest.raises(TenantAccessDenied):
        repos.resolver.resolve(principal, tenant_b.tenant_id)


def test_unknown_tenant_is_indistinguishable_from_denied(repos) -> None:
    principal = AuthenticatedPrincipal.from_grants("user-1", [uuid4()])
    with pytest.raises(TenantAccessDenied):
        repos.resolver.resolve(principal, uuid4())


def test_principal_without_grants_is_denied(repos) -> None:
    principal = AuthenticatedPrincipal.from_grants("user-1", [])
    with pytest.raises(TenantAccessDenied):
        repos.resolver.resolve(principal, uuid4())


def test_suspended_tenant_is_not_resolved(
    repos, create_customer, create_tenant, register_connection
) -> None:
    tenant, _ = _active_tenant(
        repos, create_customer, create_tenant, register_connection, "tenant-a"
    )
    repos.tenants.suspend(tenant.tenant_id)
    principal = AuthenticatedPrincipal.from_grants("user-1", [tenant.tenant_id])

    with pytest.raises(TenantNotActive):
        repos.resolver.resolve(principal, tenant.tenant_id)


def test_suspended_customer_blocks_tenant(
    conn, repos, create_customer, create_tenant, register_connection
) -> None:
    tenant, customer = _active_tenant(
        repos, create_customer, create_tenant, register_connection, "tenant-a"
    )
    conn.execute(
        "update customer set status = 'suspended' where customer_id = %s",
        (customer.customer_id,),
    )
    principal = AuthenticatedPrincipal.from_grants("user-1", [tenant.tenant_id])

    with pytest.raises(TenantNotActive):
        repos.resolver.resolve(principal, tenant.tenant_id)


def test_failed_database_connection_blocks_runtime(
    repos, create_customer, create_tenant, register_connection
) -> None:
    tenant, _ = _active_tenant(
        repos, create_customer, create_tenant, register_connection, "tenant-a"
    )
    repos.connections.set_status(tenant.tenant_id, "failed")
    principal = AuthenticatedPrincipal.from_grants("user-1", [tenant.tenant_id])

    with pytest.raises(TenantUnavailable):
        repos.resolver.resolve(principal, tenant.tenant_id)


def test_principal_requires_subject() -> None:
    with pytest.raises(ValueError):
        AuthenticatedPrincipal.from_grants("   ", [])


def test_client_supplied_identifier_must_be_a_uuid(repos) -> None:
    from erasyntech_control import ValidationError

    principal = AuthenticatedPrincipal.from_grants("user-1", [])
    with pytest.raises(ValidationError):
        repos.resolver.resolve(principal, "' or 1=1 --")
