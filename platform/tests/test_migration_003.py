"""Migration 003: corrected MOD-ID mappings, upgrade safety and atomicity.

These tests use disposable databases independent of the shared session fixture so
they can exercise the 002 -> 003 upgrade path and a deliberately broken upgrade.
"""

from __future__ import annotations

import os
from collections.abc import Iterator
from uuid import uuid4

import psycopg
import pytest
from psycopg import sql
from psycopg.conninfo import make_conninfo
from psycopg.rows import dict_row

from erasyntech_control import (
    MappingStatus,
    ModuleRegistryRepository,
    apply_migrations,
)
from erasyntech_control.migrations import MIGRATIONS_DIR

ADMIN_DSN = os.environ.get(
    "ERASYNTECH_TEST_PG_DSN", "host=localhost dbname=postgres user=postgres"
).strip()

ALL_MIGRATIONS = [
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
]
PRE_003_MIGRATIONS = ALL_MIGRATIONS[:2]

# MOD-ID -> (mapping_status, primary Tryton module) after migration 003.
CORRECTED = {
    "MOD-05": ("verified", "product"),
    "MOD-07": ("inferred", None),
    "MOD-08": ("inferred", "attendance"),
    "MOD-10": ("verified", "account_asset"),
    "MOD-16": ("inferred", None),
    "MOD-17": ("unverified", None),
    "MOD-18": ("verified", None),
    "MOD-19": ("inferred", None),
    "MOD-20": ("inferred", None),
}


@pytest.fixture()
def isolated_dsn() -> Iterator[str]:
    try:
        admin = psycopg.connect(ADMIN_DSN, autocommit=True, connect_timeout=5)
    except psycopg.OperationalError as exc:  # pragma: no cover - environment dependent
        pytest.skip(f"PostgreSQL is not available: {exc}")

    database = f"erasyntech_m003_{os.urandom(5).hex()}"
    admin.execute(sql.SQL("create database {}").format(sql.Identifier(database)))
    try:
        yield make_conninfo(ADMIN_DSN, dbname=database)
    finally:
        admin.execute(
            sql.SQL("drop database {} with (force)").format(sql.Identifier(database))
        )
        admin.close()


@pytest.fixture()
def pre_003_dsn(isolated_dsn: str, tmp_path) -> str:
    """A database migrated only through 002, mimicking an existing deployment."""

    for version in PRE_003_MIGRATIONS:
        source = MIGRATIONS_DIR / f"{version}.sql"
        (tmp_path / source.name).write_bytes(source.read_bytes())

    with psycopg.connect(isolated_dsn, autocommit=True) as connection:
        assert apply_migrations(connection, tmp_path) == PRE_003_MIGRATIONS
    return isolated_dsn


def _mappings(connection: psycopg.Connection) -> dict[str, tuple[str, str | None]]:
    rows = connection.execute(
        """
        select module_code, mapping_status, tryton_module_name
          from module_registry
         where module_code between 'MOD-01' and 'MOD-20'
        """
    ).fetchall()
    return {
        row["module_code"]: (row["mapping_status"], row["tryton_module_name"])
        for row in rows
    }


def _seed_tenant_grants(connection: psycopg.Connection) -> dict[str, object]:
    """Create a tenant with one entitlement and one activation mirror row."""

    customer_id = uuid4()
    tenant_id = uuid4()
    entitlement_id = uuid4()
    sync_id = uuid4()

    connection.execute(
        """
        insert into customer (customer_id, legal_name, primary_contact_email)
        values (%s, 'Migration 003 Tenant Ltd', 'ops@migration003.example')
        """,
        (customer_id,),
    )
    connection.execute(
        """
        insert into tenant (
            tenant_id, customer_id, tenant_code, display_name, industry_id
        ) values (%s, %s, 'migration-003', 'Migration 003', 'MANU-01')
        """,
        (tenant_id, customer_id),
    )
    connection.execute(
        """
        insert into module_entitlement (
            entitlement_id, tenant_id, module_id, source, granted_by, grant_reason
        )
        select %s, %s, module_id, 'custom', 'test-operator', 'pre-003 grant'
          from module_registry where module_code = 'MOD-05'
        """,
        (entitlement_id, tenant_id),
    )
    connection.execute(
        """
        insert into module_activation_sync (
            sync_id, tenant_id, module_id, activation_state, sync_status
        )
        select %s, %s, module_id, 'active', 'synced'
          from module_registry where module_code = 'MOD-05'
        """,
        (sync_id, tenant_id),
    )
    connection.commit()

    return {
        "tenant_id": tenant_id,
        "entitlement_id": entitlement_id,
        "sync_id": sync_id,
    }


def test_fresh_install_applies_all_three_migrations(isolated_dsn: str) -> None:
    with psycopg.connect(isolated_dsn, autocommit=True) as connection:
        assert apply_migrations(connection) == ALL_MIGRATIONS

    with psycopg.connect(isolated_dsn, row_factory=dict_row) as connection:
        rows = connection.execute(
            "select module_code, module_name, classification, mapping_status"
            "  from module_registry order by module_code"
        ).fetchall()

    assert len(rows) == 21
    assert [row["module_code"] for row in rows] == [
        f"MOD-{index:02d}" for index in range(1, 22)
    ]
    for row in rows:
        if row["module_code"] in CORRECTED:
            assert row["mapping_status"] == CORRECTED[row["module_code"]][0]
        if row["module_code"] == "MOD-21":
            assert row["classification"] == "custom_saas"
            assert row["mapping_status"] == "verified"
            assert row["module_name"] == "Inqilab Physical Asset Register"


def test_upgrade_corrects_nine_rows_and_preserves_grants(pre_003_dsn: str) -> None:
    with psycopg.connect(pre_003_dsn, row_factory=dict_row) as connection:
        before = _mappings(connection)
        assert {
            code for code, (status, _name) in before.items() if status == "conflict"
        } == set(CORRECTED)
        seeded = _seed_tenant_grants(connection)
        module_ids_before = {
            row["module_code"]: row["module_id"]
            for row in connection.execute(
                "select module_code, module_id from module_registry"
            ).fetchall()
        }
        entitlement_before = connection.execute(
            "select * from module_entitlement where entitlement_id = %s",
            (seeded["entitlement_id"],),
        ).fetchone()
        activation_before = connection.execute(
            "select * from module_activation_sync where sync_id = %s",
            (seeded["sync_id"],),
        ).fetchone()

    with psycopg.connect(pre_003_dsn, autocommit=True) as connection:
        assert apply_migrations(connection) == [
            "003_correct_module_mapping_status",
            "004_tenant_provisioning_attempts",
            "005_seed_inqilab_asset",
            "006_bff_runtime_state",
            "007_durable_security_audit",
            "008_encrypted_mfa_secrets",
            "009_contact_enquiry",
            "010_contact_enquiry_rls",
    "011_inqilab_user_access",
        ]

    with psycopg.connect(pre_003_dsn, row_factory=dict_row) as connection:
        after = _mappings(connection)
        entitlement_after = connection.execute(
            "select * from module_entitlement where entitlement_id = %s",
            (seeded["entitlement_id"],),
        ).fetchone()
        activation_after = connection.execute(
            "select * from module_activation_sync where sync_id = %s",
            (seeded["sync_id"],),
        ).fetchone()
        module_ids_after = {
            row["module_code"]: row["module_id"]
            for row in connection.execute(
                "select module_code, module_id from module_registry"
            ).fetchall()
        }
        versions = [
            row["version"]
            for row in connection.execute(
                "select version from schema_migration order by version"
            )
        ]

    assert versions == ALL_MIGRATIONS
    assert {code: after[code] for code in CORRECTED} == CORRECTED
    assert not [code for code, (status, _name) in after.items() if status == "conflict"]

    # Existing module IDs (pre-003) must be unchanged; MOD-21 is new from migration 005
    for code in module_ids_before:
        assert module_ids_after[code] == module_ids_before[code], f"Module ID changed for {code}"

    # Existing tenant data is byte-for-byte unchanged.
    assert entitlement_after == entitlement_before
    assert activation_after == activation_before
    assert entitlement_after["module_id"] == module_ids_after["MOD-05"]


def test_registry_read_model_exposes_corrected_values(pre_003_dsn: str) -> None:
    with psycopg.connect(pre_003_dsn, autocommit=True) as connection:
        apply_migrations(connection)

    with psycopg.connect(pre_003_dsn, row_factory=dict_row) as connection:
        registry = ModuleRegistryRepository(connection)
        for module_code, (status, tryton_name) in CORRECTED.items():
            module = registry.get_by_code(module_code)
            assert module.mapping_status is MappingStatus(status), module_code
            assert module.tryton_module_name == tryton_name, module_code

        payroll = registry.get_by_code("MOD-09")
        assert payroll.status.value == "blocked"
        assert payroll.mapping_status.value == "blocked"
        assert payroll.classification.value == "unresolved"
        assert payroll.tryton_module_name is None

        assert not [
            module
            for module in registry.list_all()
            if module.is_healthcare_research_only
        ]


def test_rerunning_migrations_changes_nothing(pre_003_dsn: str) -> None:
    with psycopg.connect(pre_003_dsn, autocommit=True) as connection:
        assert apply_migrations(connection) == [
            "003_correct_module_mapping_status",
            "004_tenant_provisioning_attempts",
            "005_seed_inqilab_asset",
            "006_bff_runtime_state",
            "007_durable_security_audit",
            "008_encrypted_mfa_secrets",
            "009_contact_enquiry",
            "010_contact_enquiry_rls",
    "011_inqilab_user_access",
        ]

    with psycopg.connect(pre_003_dsn, row_factory=dict_row) as connection:
        snapshot = connection.execute(
            "select * from module_registry order by module_code"
        ).fetchall()
        versions = connection.execute(
            "select version, checksum from schema_migration order by version"
        ).fetchall()
        connection.commit()

        assert apply_migrations(connection) == []

        assert (
            connection.execute(
                "select * from module_registry order by module_code"
            ).fetchall()
            == snapshot
        )
        assert (
            connection.execute(
                "select version, checksum from schema_migration order by version"
            ).fetchall()
            == versions
        )


def test_migration_003_fails_closed_without_partial_writes(pre_003_dsn: str) -> None:
    # Tamper with a preserved invariant: MOD-09 must still be blocked.
    with psycopg.connect(pre_003_dsn, autocommit=True) as connection:
        connection.execute(
            """
            update module_registry
               set status = 'available', mapping_status = 'verified'
             where module_code = 'MOD-09'
            """
        )

    with pytest.raises(psycopg.errors.RaiseException) as raised:
        with psycopg.connect(pre_003_dsn, autocommit=True) as connection:
            apply_migrations(connection)

    assert "MOD-09" in str(raised.value)

    with psycopg.connect(pre_003_dsn, row_factory=dict_row) as connection:
        versions = [
            row["version"]
            for row in connection.execute(
                "select version from schema_migration order by version"
            )
        ]
        mappings = _mappings(connection)

    # The whole migration rolled back: no ledger row, no corrected mappings.
    assert versions == PRE_003_MIGRATIONS
    assert {
        code for code, (status, _name) in mappings.items() if status == "conflict"
    } == set(CORRECTED)
    assert mappings["MOD-05"] == ("conflict", None)
