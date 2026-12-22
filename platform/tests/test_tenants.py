from __future__ import annotations

from uuid import uuid4

import pytest

from erasyntech_control import (
    DuplicateEntityError,
    NotFoundError,
    TenantStatus,
    ValidationError,
)


def test_create_tenant_defaults(create_tenant) -> None:
    tenant = create_tenant()

    assert tenant.tenant_code == "acme-bd"
    assert tenant.status is TenantStatus.PROVISIONING
    assert tenant.timezone == "UTC"
    assert tenant.default_currency == "BDT"
    assert tenant.default_language == "en"
    assert tenant.industry_id == "MANU-01"
    assert tenant.industry_package_code == "pkg-manufacturing"
    assert tenant.activated_at is None


def test_tenant_code_is_normalised(create_tenant) -> None:
    tenant = create_tenant(tenant_code="  Acme-Dhaka  ")
    assert tenant.tenant_code == "acme-dhaka"


def test_timezone_is_validated(create_tenant) -> None:
    tenant = create_tenant(tenant_code="dhaka-tenant", timezone="Asia/Dhaka")
    assert tenant.timezone == "Asia/Dhaka"

    with pytest.raises(ValidationError):
        create_tenant(tenant_code="bad-tenant", timezone="Mars/Olympus")


@pytest.mark.parametrize(
    "code",
    ["ab", "Acme_Bd", "-acme", "acme-", "ac me", "ac--me", "acme!", "a" * 51],
)
def test_invalid_tenant_codes_are_rejected(create_tenant, code: str) -> None:
    with pytest.raises(ValidationError):
        create_tenant(tenant_code=code)


def test_duplicate_tenant_code_is_rejected(create_tenant) -> None:
    create_tenant()
    with pytest.raises(DuplicateEntityError):
        create_tenant()


def test_tenant_requires_existing_customer(repos) -> None:
    with pytest.raises(NotFoundError):
        repos.tenants.create(
            customer_id=uuid4(),
            tenant_code="orphan-tenant",
            display_name="Orphan",
            industry_id="GEN-01",
        )


def test_invalid_industry_is_rejected(create_tenant) -> None:
    with pytest.raises(ValidationError):
        create_tenant(industry_id="manufacturing")


def test_invalid_currency_and_language_are_rejected(create_tenant) -> None:
    with pytest.raises(ValidationError):
        create_tenant(default_currency="Taka")
    with pytest.raises(ValidationError):
        create_tenant(default_language="english")


def test_list_for_customer_is_sorted(repos, create_customer, create_tenant) -> None:
    customer = create_customer()
    create_tenant(customer=customer, tenant_code="zulu-tenant")
    create_tenant(customer=customer, tenant_code="alpha-tenant")
    create_tenant(customer=create_customer(legal_name="Other"), tenant_code="other-tenant")

    codes = [tenant.tenant_code for tenant in repos.tenants.list_for_customer(customer.customer_id)]
    assert codes == ["alpha-tenant", "zulu-tenant"]


def test_find_by_code_normalises_input(repos, create_tenant) -> None:
    tenant = create_tenant()
    found = repos.tenants.find_by_code("  ACME-BD ")
    assert found.tenant_id == tenant.tenant_id
