from __future__ import annotations

import psycopg
import pytest

from erasyntech_control import ControlDatabaseConfig, ControlDatabaseError, apply_migrations


def test_core_migration_is_recorded(conn: psycopg.Connection) -> None:
    rows = conn.execute(
        "select version from schema_migration order by version"
    ).fetchall()
    assert [row["version"] for row in rows] == [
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


def test_apply_migrations_is_idempotent(conn: psycopg.Connection) -> None:
    assert apply_migrations(conn) == []


def test_migration_005_applies_cleanly(conn: psycopg.Connection) -> None:
    """Migration 005 has been applied and MOD-21 exists in module_registry."""
    # Migration already applied via fixture; verify MOD-21 exists
    row = conn.execute(
        "select module_code, module_name, classification, tryton_module_name, "
        "is_custom_saas, status, mapping_status, activation_priority, "
        "is_healthcare_research_only "
        "from module_registry where module_code = 'MOD-21'"
    ).fetchone()
    assert row is not None
    assert row["module_code"] == "MOD-21"
    assert row["module_name"] == "Inqilab Physical Asset Register"
    assert row["classification"] == "custom_saas"
    assert row["tryton_module_name"] == "inqilab_asset"
    assert row["is_custom_saas"] is True
    assert row["status"] == "available"
    assert row["mapping_status"] == "verified"
    assert row["activation_priority"] == 100
    assert row["is_healthcare_research_only"] is False


def test_migration_005_is_idempotent(conn: psycopg.Connection) -> None:
    """Re-applying migration 005 is a no-op."""
    assert apply_migrations(conn) == []


def test_migration_005_checksum_enforcement(conn: psycopg.Connection, monkeypatch: pytest.MonkeyPatch) -> None:
    """Modifying migration 005 after apply raises ControlDatabaseError."""
    import hashlib
    from pathlib import Path
    from erasyntech_control.migrations import MIGRATIONS_DIR, _checksum, _LEDGER_TABLE

    # Get the migration file
    migration_file = MIGRATIONS_DIR / "005_seed_inqilab_asset.sql"
    assert migration_file.exists()

    # Read original content and checksum
    original_content = migration_file.read_bytes()
    original_checksum = _checksum(migration_file)

    # Temporarily modify the file
    modified_content = original_content + b"\n-- modified\n"
    migration_file.write_bytes(modified_content)

    try:
        with pytest.raises(ControlDatabaseError, match="migration '005_seed_inqilab_asset' was modified after it was applied"):
            apply_migrations(conn)
    finally:
        # Restore original content
        migration_file.write_bytes(original_content)


def test_migration_005_preserves_mod09_invariant(conn: psycopg.Connection) -> None:
    """MOD-09 Payroll invariant remains intact after migration 005."""
    row = conn.execute(
        "select module_code, module_name, classification, tryton_module_name, "
        "is_custom_saas, status, mapping_status "
        "from module_registry where module_code = 'MOD-09'"
    ).fetchone()
    assert row is not None
    assert row["module_code"] == "MOD-09"
    assert row["module_name"] == "Payroll"
    assert row["classification"] == "unresolved"
    assert row["tryton_module_name"] is None
    assert row["is_custom_saas"] is True
    assert row["status"] == "blocked"
    assert row["mapping_status"] == "blocked"


def test_expected_tables_exist(conn: psycopg.Connection) -> None:
    rows = conn.execute(
        """
        select table_name
          from information_schema.tables
         where table_schema = 'public'
        """
    ).fetchall()
    tables = {row["table_name"] for row in rows}
    assert {
        "customer",
        "tenant",
        "database_connection",
        "tenant_provisioning_attempt",
        "schema_migration",
        "module_registry",
        "module_entitlement",
        "module_activation_sync",
    } <= tables


def test_connection_registry_has_no_password_column(conn: psycopg.Connection) -> None:
    rows = conn.execute(
        """
        select column_name
          from information_schema.columns
         where table_schema = 'public' and table_name = 'database_connection'
        """
    ).fetchall()
    columns = {row["column_name"] for row in rows}
    assert "encrypted_password_ref" in columns
    assert not {column for column in columns if "password" in column and column != "encrypted_password_ref"}


def test_updated_at_trigger_is_installed(conn: psycopg.Connection, create_tenant) -> None:
    triggers = conn.execute(
        """
        select tgname
          from pg_trigger
         where tgrelid in ('customer'::regclass, 'tenant'::regclass,
                           'database_connection'::regclass,
                           'tenant_provisioning_attempt'::regclass,
                           'module_registry'::regclass,
                           'module_entitlement'::regclass,
                           'module_activation_sync'::regclass)
           and not tgisinternal
        """
    ).fetchall()
    names = {row["tgname"] for row in triggers}
    assert names == {
        "customer_set_updated_at",
        "tenant_set_updated_at",
        "database_connection_set_updated_at",
        "tenant_provisioning_attempt_set_updated_at",
        "module_registry_set_updated_at",
        "module_entitlement_set_updated_at",
        "module_activation_sync_set_updated_at",
    }

    tenant = create_tenant()
    row = conn.execute(
        """
        update tenant set display_name = 'Renamed'
         where tenant_id = %s
        returning created_at, updated_at
        """,
        (tenant.tenant_id,),
    ).fetchone()
    assert row["updated_at"] >= row["created_at"]


def test_config_requires_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("ERASYNTECH_CONTROL_DSN", raising=False)
    with pytest.raises(ControlDatabaseError):
        ControlDatabaseConfig.from_env()


def test_config_repr_redacts_dsn() -> None:
    config = ControlDatabaseConfig(dsn="host=db user=secret password=secret")
    assert "secret" not in repr(config)
    assert "redacted" in repr(config)
