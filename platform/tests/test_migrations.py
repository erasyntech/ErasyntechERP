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
    ]


def test_apply_migrations_is_idempotent(conn: psycopg.Connection) -> None:
    assert apply_migrations(conn) == []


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
