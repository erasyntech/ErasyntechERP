from __future__ import annotations

import psycopg
import pytest

from erasyntech_control import (
    MappingStatus,
    ModuleClassification,
    ModuleStatus,
)

EXPECTED_CONFLICTS = {
    "MOD-05",
    "MOD-07",
    "MOD-08",
    "MOD-10",
    "MOD-16",
    "MOD-17",
    "MOD-18",
    "MOD-19",
    "MOD-20",
}

EXPECTED_PRIMARY_TRYTON_NAMES = {
    "MOD-01": "account",
    "MOD-02": "sale",
    "MOD-03": "purchase",
    "MOD-04": "stock",
    "MOD-06": "sale",
    "MOD-11": "project",
    "MOD-12": "timesheet",
    "MOD-13": "production",
}


def test_registry_contains_all_twenty_modules(entitlements) -> None:
    modules = entitlements.modules.list_all()

    assert [module.module_code for module in modules] == [
        f"MOD-{index:02d}" for index in range(1, 21)
    ]
    assert {module.module_name for module in modules} >= {
        "Accounting & Finance",
        "Manufacturing & Production",
        "User, Role & Permission Management",
    }


def test_catalog_classifications_are_preserved(entitlements) -> None:
    modules = entitlements.modules.list_all()
    counts: dict[ModuleClassification, int] = {}
    for module in modules:
        counts[module.classification] = counts.get(module.classification, 0) + 1

    assert counts == {
        ModuleClassification.COMMON_CORE: 8,
        ModuleClassification.COMMON_SUPPORTING: 3,
        ModuleClassification.INDUSTRY_CANDIDATE: 4,
        ModuleClassification.OPTIONAL_ADVANCED: 3,
        ModuleClassification.CUSTOM_SAAS: 1,
        ModuleClassification.UNRESOLVED: 1,
    }


def test_mod_09_payroll_is_blocked(entitlements) -> None:
    payroll = entitlements.modules.get_by_code("MOD-09")

    assert payroll.module_name == "Payroll"
    assert payroll.classification is ModuleClassification.UNRESOLVED
    assert payroll.status is ModuleStatus.BLOCKED
    assert payroll.mapping_status is MappingStatus.BLOCKED
    assert payroll.tryton_module_name is None
    assert payroll.is_custom_saas is True


def test_no_catalog_module_is_healthcare_specific(entitlements) -> None:
    # MODULE-ACTIVATION-RULES-V2 Rule B-03 and MOD-ID-TRYTON-MAPPING §5.3:
    # MOD-01..MOD-20 contain no Healthcare-specific capability. Healthcare
    # industry capabilities are RESEARCH_ONLY and outside this catalog.
    flagged = [
        module.module_code
        for module in entitlements.modules.list_all()
        if module.is_healthcare_research_only
    ]
    assert flagged == []


def test_conflicting_mod_id_mappings_are_not_encoded(entitlements) -> None:
    conflicts = [
        module
        for module in entitlements.modules.list_all()
        if module.mapping_status is MappingStatus.CONFLICT
    ]

    assert {module.module_code for module in conflicts} == EXPECTED_CONFLICTS
    assert all(module.tryton_module_name is None for module in conflicts)
    assert all(module.status is ModuleStatus.AVAILABLE for module in conflicts)


def test_verified_primary_tryton_mappings(entitlements) -> None:
    actual = {
        module.module_code: module.tryton_module_name
        for module in entitlements.modules.list_all()
        if module.tryton_module_name is not None
    }
    assert actual == EXPECTED_PRIMARY_TRYTON_NAMES


def test_no_activation_ordering_is_encoded(entitlements) -> None:
    # GAP-001 is OPEN: no MOD-ID dependency evidence and no approved order.
    assert {module.activation_priority for module in entitlements.modules.list_all()} == {100}


def test_no_dependency_or_plan_tables_exist(conn: psycopg.Connection) -> None:
    rows = conn.execute(
        """
        select table_name
          from information_schema.tables
         where table_schema = 'public'
        """
    ).fetchall()
    names = {row["table_name"] for row in rows}

    assert not {name for name in names if "depend" in name}
    assert not {name for name in names if "plan" in name}


def test_module_code_is_unique(conn: psycopg.Connection) -> None:
    with pytest.raises(psycopg.errors.UniqueViolation):
        conn.execute(
            """
            insert into module_registry (
                module_id, module_code, module_name, classification
            ) values (
                gen_random_uuid(), 'MOD-01', 'Duplicate Accounting', 'common_core'
            )
            """
        )
