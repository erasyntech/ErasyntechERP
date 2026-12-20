from __future__ import annotations

import psycopg
import pytest

from erasyntech_control import (
    MappingStatus,
    ModuleClassification,
    ModuleStatus,
)

CORRECTED_MOD_ID_MAPPINGS = {
    # MOD-ID: (mapping_status, primary Tryton module)
    # Mirrors MOD-ID-TRYTON-MAPPING.md (rev. 2026-12-04) Confidence column.
    "MOD-05": (MappingStatus.VERIFIED, "product"),
    "MOD-07": (MappingStatus.INFERRED, None),
    "MOD-08": (MappingStatus.INFERRED, "attendance"),
    "MOD-10": (MappingStatus.VERIFIED, "account_asset"),
    "MOD-16": (MappingStatus.INFERRED, None),
    "MOD-17": (MappingStatus.UNVERIFIED, None),
    "MOD-18": (MappingStatus.VERIFIED, None),
    "MOD-19": (MappingStatus.INFERRED, None),
    "MOD-20": (MappingStatus.INFERRED, None),
}

EXPECTED_PRIMARY_TRYTON_NAMES = {
    "MOD-01": "account",
    "MOD-02": "sale",
    "MOD-03": "purchase",
    "MOD-04": "stock",
    "MOD-05": "product",
    "MOD-06": "sale",
    "MOD-08": "attendance",
    "MOD-10": "account_asset",
    "MOD-11": "project",
    "MOD-12": "timesheet",
    "MOD-13": "production",
    "MOD-21": "inqilab_asset",
}

# Task 4.1 catalog §6.1, pinned so a registry drift is caught by tests.
EXPECTED_CATALOG = {
    "MOD-01": ("Accounting & Finance", ModuleClassification.COMMON_CORE),
    "MOD-02": ("Sales Management", ModuleClassification.COMMON_CORE),
    "MOD-03": ("Purchase & Procurement", ModuleClassification.COMMON_CORE),
    "MOD-04": (
        "Inventory & Warehouse Management",
        ModuleClassification.COMMON_CORE,
    ),
    "MOD-05": ("Product & Service Management", ModuleClassification.COMMON_CORE),
    "MOD-06": (
        "Customer Relationship Management (CRM)",
        ModuleClassification.INDUSTRY_CANDIDATE,
    ),
    "MOD-07": ("Human Resources (HR)", ModuleClassification.OPTIONAL_ADVANCED),
    "MOD-08": (
        "Employee Attendance & Leave",
        ModuleClassification.COMMON_SUPPORTING,
    ),
    "MOD-09": ("Payroll", ModuleClassification.UNRESOLVED),
    "MOD-10": ("Asset Management", ModuleClassification.INDUSTRY_CANDIDATE),
    "MOD-11": ("Project & Task Management", ModuleClassification.COMMON_CORE),
    "MOD-12": ("Timesheet Management", ModuleClassification.COMMON_CORE),
    "MOD-13": ("Manufacturing & Production", ModuleClassification.INDUSTRY_CANDIDATE),
    "MOD-14": ("Quality Management", ModuleClassification.OPTIONAL_ADVANCED),
    "MOD-15": ("Document Management", ModuleClassification.INDUSTRY_CANDIDATE),
    "MOD-16": ("Reporting & Analytics", ModuleClassification.COMMON_SUPPORTING),
    "MOD-17": (
        "Notifications & Communication",
        ModuleClassification.CUSTOM_SAAS,
    ),
    "MOD-18": (
        "User, Role & Permission Management",
        ModuleClassification.COMMON_CORE,
    ),
    "MOD-19": ("Workflow & Approval Management", ModuleClassification.OPTIONAL_ADVANCED),
    "MOD-20": (
        "Import, Export & Data Management",
        ModuleClassification.COMMON_SUPPORTING,
    ),
    "MOD-21": (
        "Inqilab Physical Asset Register",
        ModuleClassification.CUSTOM_SAAS,
    ),
}


def test_all_twenty_identities_match_canonical_catalog(entitlements) -> None:
    actual = {
        module.module_code: (module.module_name, module.classification)
        for module in entitlements.modules.list_all()
    }

    assert actual == EXPECTED_CATALOG


def test_registry_contains_twenty_one_modules(entitlements) -> None:
    modules = entitlements.modules.list_all()

    assert [module.module_code for module in modules] == [
        f"MOD-{index:02d}" for index in range(1, 22)
    ]
    assert {module.module_name for module in modules} >= {
        "Accounting & Finance",
        "Manufacturing & Production",
        "User, Role & Permission Management",
        "Inqilab Physical Asset Register",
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
        ModuleClassification.CUSTOM_SAAS: 2,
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


def test_no_mod_id_identity_conflict_remains(entitlements) -> None:
    # Migration 003 resolves all nine identity conflicts against the canonical
    # Task 4.1 catalog. 'conflict' is reserved for genuinely unresolved rows.
    conflicts = [
        module
        for module in entitlements.modules.list_all()
        if module.mapping_status is MappingStatus.CONFLICT
    ]

    assert conflicts == []


def test_corrected_mod_id_mappings_match_mapping_document(entitlements) -> None:
    for module_code, (status, tryton_name) in CORRECTED_MOD_ID_MAPPINGS.items():
        module = entitlements.modules.get_by_code(module_code)

        assert module.mapping_status is status, module_code
        assert module.tryton_module_name == tryton_name, module_code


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
