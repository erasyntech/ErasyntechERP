from __future__ import annotations

import pytest

from erasyntech_control import (
    CustomerStatus,
    DuplicateEntityError,
    NotFoundError,
    ValidationError,
)
from erasyntech_control.repositories import CustomerRepository


def test_create_customer_returns_active_registry_record(create_customer) -> None:
    customer = create_customer(
        legal_name="Erasyntech Manufacturing Ltd",
        trade_name="Erasyntech",
        registration_number="RJSC-12345",
        tax_id="TIN-998877",
        primary_contact_email="billing@erasyntech.example",
        primary_contact_phone="+8801700000000",
        billing_address={"city": "Dhaka", "country": "BD"},
    )

    assert customer.customer_id is not None
    assert customer.status is CustomerStatus.ACTIVE
    assert customer.billing_address == {"city": "Dhaka", "country": "BD"}
    assert customer.created_at is not None


def test_duplicate_registration_number_is_rejected_and_connection_stays_usable(
    repos, create_customer
) -> None:
    create_customer(registration_number="RJSC-777")

    with pytest.raises(DuplicateEntityError) as error:
        create_customer(registration_number="RJSC-777", legal_name="Other Ltd")

    assert "registration_number" in str(error.value)

    # The failed insert was rolled back to a savepoint, not the whole transaction.
    other = create_customer(
        legal_name="Another Ltd",
        primary_contact_email="hello@another.example",
        registration_number="RJSC-778",
    )
    assert repos.customers.get(other.customer_id).legal_name == "Another Ltd"


def test_invalid_email_is_rejected(create_customer) -> None:
    with pytest.raises(ValidationError):
        create_customer(primary_contact_email="not-an-email")


def test_blank_legal_name_is_rejected(create_customer) -> None:
    with pytest.raises(ValidationError):
        create_customer(legal_name="   ")


def test_missing_customer_raises_not_found(repos) -> None:
    from uuid import uuid4

    with pytest.raises(NotFoundError):
        repos.customers.get(uuid4())


def test_customer_id_must_be_uuid(repos) -> None:
    with pytest.raises(ValidationError):
        repos.customers.get("not-a-uuid")


def test_repository_is_parameterised(conn, create_customer) -> None:
    customer = create_customer(legal_name="Robert'); drop table customer; --")
    stored = CustomerRepository(conn).get(customer.customer_id)
    assert stored.legal_name == "Robert'); drop table customer; --"
