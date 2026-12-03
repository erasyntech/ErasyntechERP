from __future__ import annotations

from uuid import uuid4

import pytest

from erasyntech_control import (
    ConnectionStatus,
    DuplicateEntityError,
    NotFoundError,
    ValidationError,
)


def test_register_connection_stores_reference_only(
    create_tenant, register_connection
) -> None:
    tenant = create_tenant()
    connection = register_connection(tenant)

    assert connection.tenant_id == tenant.tenant_id
    assert connection.port == 5432
    assert connection.ssl_mode == "require"
    assert connection.status is ConnectionStatus.ACTIVE
    assert connection.encrypted_password_ref.startswith("vault://")
    assert not hasattr(connection, "password")
    assert "vault://" not in repr(connection)


@pytest.mark.parametrize(
    "reference",
    [
        "vault://erasyntech/tenants/acme/db",
        "secretsmanager://erasyntech/tenant/acme",
        "env://ERASYNTECH_TENANT_ACME_DB_PASSWORD",
        "file:///run/secrets/tenant_acme_db",
    ],
)
def test_valid_secret_references_are_accepted(
    create_tenant, register_connection, reference: str
) -> None:
    tenant = create_tenant()
    connection = register_connection(tenant, encrypted_password_ref=reference)
    assert connection.encrypted_password_ref == reference


@pytest.mark.parametrize(
    "reference",
    [
        "hunter2",
        "postgresql://erp_app:hunter2@db.internal/tenant",
        "env://",
        "env://MY SECRET",
        "vault://tenant/db?password=hunter2",
    ],
)
def test_plaintext_or_invalid_secret_references_are_rejected(
    create_tenant, register_connection, reference: str
) -> None:
    tenant = create_tenant()
    with pytest.raises(ValidationError):
        register_connection(tenant, encrypted_password_ref=reference)


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("port", 0),
        ("port", 70000),
        ("ssl_mode", "prefer"),
        ("database_name", "Tenant DB"),
        ("host", "postgresql://user:pass@host/db"),
        ("db_user", "app user"),
        ("pool_size", 0),
        ("pool_timeout", 0),
    ],
)
def test_invalid_connection_fields_are_rejected(
    create_tenant, register_connection, field: str, value: object
) -> None:
    tenant = create_tenant()
    with pytest.raises(ValidationError):
        register_connection(tenant, **{field: value})


def test_only_one_connection_per_tenant(create_tenant, register_connection) -> None:
    tenant = create_tenant()
    register_connection(tenant)
    with pytest.raises(DuplicateEntityError):
        register_connection(tenant)


def test_connection_requires_existing_tenant(repos) -> None:
    with pytest.raises(NotFoundError):
        repos.connections.register(
            tenant_id=uuid4(),
            host="db.internal",
            database_name="tenant_missing",
            db_user="erp_app",
            encrypted_password_ref="vault://erasyntech/missing/db",
        )


def test_mark_verified_and_status_change(
    repos, create_tenant, register_connection
) -> None:
    tenant = create_tenant()
    register_connection(tenant)

    verified = repos.connections.mark_verified(tenant.tenant_id)
    assert verified.last_verified_at is not None

    rotating = repos.connections.set_status(
        tenant.tenant_id, ConnectionStatus.ROTATING
    )
    assert rotating.status is ConnectionStatus.ROTATING

    with pytest.raises(ValidationError):
        repos.connections.set_status(tenant.tenant_id, "offline")
