"""Shared fixtures for control-database integration tests.

The tests run against a real, disposable PostgreSQL database. Set
``ERASYNTECH_TEST_PG_DSN`` to point at a server where the test role may create
and drop databases. The suite is skipped when PostgreSQL is unavailable.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from collections.abc import Callable, Iterator
from typing import Any

import psycopg
import pytest
from psycopg import sql
from psycopg.conninfo import make_conninfo
from psycopg.rows import dict_row

from erasyntech_control import (
    ConnectionRegistryRepository,
    Customer,
    CustomerRepository,
    DatabaseConnection,
    EntitlementService,
    Tenant,
    TenantRepository,
    TenantResolver,
    apply_migrations,
)

DEFAULT_ADMIN_DSN = "host=localhost dbname=postgres user=postgres"


@dataclass(frozen=True)
class Repositories:
    customers: CustomerRepository
    tenants: TenantRepository
    connections: ConnectionRegistryRepository
    resolver: TenantResolver


@pytest.fixture(scope="session")
def control_dsn() -> Iterator[str]:
    admin_dsn = os.environ.get("ERASYNTECH_TEST_PG_DSN", DEFAULT_ADMIN_DSN).strip()
    try:
        admin = psycopg.connect(admin_dsn, autocommit=True, connect_timeout=5)
    except psycopg.OperationalError as exc:  # pragma: no cover - environment dependent
        pytest.skip(f"PostgreSQL is not available: {exc}")

    database = f"erasyntech_control_test_{os.urandom(5).hex()}"
    admin.execute(sql.SQL("create database {}").format(sql.Identifier(database)))
    try:
        yield make_conninfo(admin_dsn, dbname=database)
    finally:
        admin.execute(
            sql.SQL("drop database {} with (force)").format(sql.Identifier(database))
        )
        admin.close()


@pytest.fixture(scope="session")
def migrated(control_dsn: str) -> list[str]:
    with psycopg.connect(control_dsn, autocommit=True) as connection:
        applied = apply_migrations(connection)
    assert applied == [
        "001_control_db_core",
        "002_module_registry_and_entitlements",
        "003_correct_module_mapping_status",
        "004_tenant_provisioning_attempts",
        "005_seed_inqilab_asset",
        "006_bff_runtime_state",
        "007_durable_security_audit",
        "008_encrypted_mfa_secrets",
        "009_contact_enquiry",
        "010_contact_enquiry_rls",
        "011_inqilab_user_access",
    ], applied
    return applied


@pytest.fixture()
def conn(control_dsn: str, migrated: list[str]) -> Iterator[psycopg.Connection]:
    with psycopg.connect(control_dsn, row_factory=dict_row) as connection:
        yield connection


@pytest.fixture(autouse=True)
def clean_database(conn: psycopg.Connection) -> Iterator[None]:
    conn.execute(
        "truncate table tenant_provisioning_attempt, database_connection, tenant, customer cascade"
    )
    conn.commit()
    yield
    conn.rollback()


@pytest.fixture()
def repos(conn: psycopg.Connection) -> Repositories:
    customers = CustomerRepository(conn)
    connections = ConnectionRegistryRepository(conn)
    tenants = TenantRepository(conn, connections)
    resolver = TenantResolver(tenants, customers, connections)
    return Repositories(
        customers=customers,
        tenants=tenants,
        connections=connections,
        resolver=resolver,
    )


@pytest.fixture()
def entitlements(conn: psycopg.Connection) -> EntitlementService:
    return EntitlementService(conn)


@pytest.fixture()
def create_customer(repos: Repositories) -> Callable[..., Customer]:
    def factory(**overrides: Any) -> Customer:
        params: dict[str, Any] = {
            "legal_name": "Acme Manufacturing Ltd",
            "primary_contact_email": "ops@acme.example",
        }
        params.update(overrides)
        return repos.customers.create(**params)

    return factory


@pytest.fixture()
def create_tenant(
    repos: Repositories, create_customer: Callable[..., Customer]
) -> Callable[..., Tenant]:
    def factory(
        customer: Customer | None = None, **overrides: Any
    ) -> Tenant:
        owner = customer or create_customer()
        params: dict[str, Any] = {
            "customer_id": owner.customer_id,
            "tenant_code": "acme-bd",
            "display_name": "Acme Bangladesh",
            "industry_id": "MANU-01",
            "industry_package_code": "pkg-manufacturing",
        }
        params.update(overrides)
        return repos.tenants.create(**params)

    return factory


@pytest.fixture()
def register_connection(
    repos: Repositories,
) -> Callable[..., DatabaseConnection]:
    def factory(tenant: Tenant, **overrides: Any) -> DatabaseConnection:
        params: dict[str, Any] = {
            "tenant_id": tenant.tenant_id,
            "host": "tenant-db.internal",
            "database_name": f"tenant_{tenant.tenant_code.replace('-', '_')}",
            "db_user": "erp_app",
            "encrypted_password_ref": f"vault://erasyntech/tenants/{tenant.tenant_code}/db",
        }
        params.update(overrides)
        return repos.connections.register(**params)

    return factory
