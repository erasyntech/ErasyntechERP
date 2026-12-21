"""Phase 3 Core ERP Integration & Workflow Verification Tests (Tryton 8.0 LTS + PG 18.6)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from decimal import Decimal
import os
from pathlib import Path
import sys
from uuid import uuid4

import pytest

# Ensure repo root is on sys.path when invoked from any working directory
REPO_ROOT = Path(__file__).resolve().parents[2]

from tryton_integration.dependency_gate import (  # noqa: E402
    PHASE3_CORE_MODULES,
    DependencyGateError,
    discover_installed_tryton_modules,
    resolve_activation_order,
    verify_tenant_entitlements_fail_closed,
)


TRYTON_CONF = Path(
    os.environ.get("ERASYNTECH_TEST_TRYTON_CONF", str(REPO_ROOT / "tryton-dev" / "trytond.conf"))
)
TRYTON_DB = os.environ.get("ERASYNTECH_TEST_TRYTON_DB", "erp_dev_tryton_core")


# ---------------------------------------------------------------------------
# 1. Fail-closed Dependency, Version & Entitlement Gate Tests
# ---------------------------------------------------------------------------


def test_phase3_core_dependency_dag_is_cycle_free() -> None:
    catalog = discover_installed_tryton_modules()
    order = resolve_activation_order(PHASE3_CORE_MODULES, catalog)
    assert len(order) == len(PHASE3_CORE_MODULES)
    assert set(order) == set(PHASE3_CORE_MODULES)
    assert order.index("ir") < order.index("res")
    assert order.index("currency") < order.index("company")
    assert order.index("company") < order.index("product")
    assert order.index("account") < order.index("account_invoice")
    assert order.index("stock") < order.index("account_stock_continental")


def test_dependency_gate_fails_closed_on_missing_dependency() -> None:
    catalog = discover_installed_tryton_modules()
    with pytest.raises(DependencyGateError, match="Missing mandatory dependency"):
        resolve_activation_order(["account"], catalog)


def test_dependency_gate_fails_closed_on_incompatible_version() -> None:
    catalog = discover_installed_tryton_modules()
    with pytest.raises(DependencyGateError, match="Incompatible Tryton version"):
        resolve_activation_order(["ir"], catalog, required_series="8.2")


def test_entitlement_gate_fails_closed_when_denied() -> None:
    @dataclass
    class FakeDecision:
        allowed: bool
        reason: str | None

    class DenyAllEvaluator:
        def evaluate(self, tenant_id, module_code):
            return FakeDecision(allowed=False, reason="not_entitled")

    with pytest.raises(DependencyGateError, match="Activation denied"):
        verify_tenant_entitlements_fail_closed(
            uuid4(), ["account", "stock"], DenyAllEvaluator()
        )


def test_verify_tenant_entitlements_includes_inqilab_asset() -> None:
    """verify_tenant_entitlements_fail_closed includes inqilab_asset -> MOD-21 mapping."""
    from tryton_integration.dependency_gate import MODULE_TO_MOD_ID

    assert MODULE_TO_MOD_ID.get("inqilab_asset") == "MOD-21"

    @dataclass
    class FakeDecision:
        allowed: bool
        reason: str | None

    class AllowMod21Evaluator:
        def evaluate(self, tenant_id, module_code):
            return FakeDecision(allowed=(module_code == "MOD-21"), reason="allowed" if module_code == "MOD-21" else "not_entitled")

    # Should pass when MOD-21 is allowed
    verify_tenant_entitlements_fail_closed(
        uuid4(), ["inqilab_asset"], AllowMod21Evaluator()
    )

    # Should fail when MOD-21 is denied
    class DenyMod21Evaluator:
        def evaluate(self, tenant_id, module_code):
            return FakeDecision(allowed=False, reason="not_entitled")

    with pytest.raises(DependencyGateError, match="Activation denied"):
        verify_tenant_entitlements_fail_closed(
            uuid4(), ["inqilab_asset"], DenyMod21Evaluator()
        )


def test_activation_order_includes_inqilab_asset() -> None:
    """resolve_activation_order includes inqilab_asset with its dependencies."""
    catalog = discover_installed_tryton_modules()
    # inqilab_asset depends on: ir, res, company, product, stock
    # Note: inqilab_asset is not installed in local test environment (only in Docker)
    # This test verifies the mapping exists and would work if module were installed
    if "inqilab_asset" not in catalog:
        pytest.skip("inqilab_asset not installed in local test environment (expected)")

    target = ["inqilab_asset", "ir", "res", "company", "currency", "party", "product", "stock", "country"]
    order = resolve_activation_order(target, catalog)
    assert "inqilab_asset" in order
    # Dependencies should come before inqilab_asset
    assert order.index("ir") < order.index("inqilab_asset")
    assert order.index("res") < order.index("inqilab_asset")
    assert order.index("company") < order.index("inqilab_asset")
    assert order.index("product") < order.index("inqilab_asset")
    assert order.index("stock") < order.index("inqilab_asset")


# ---------------------------------------------------------------------------
# 2. Live Tryton 8.0.15 + PostgreSQL 18.6 Core ERP Workflow Tests
# ---------------------------------------------------------------------------


@pytest.fixture(scope="module")
def tryton_pool():
    if not TRYTON_CONF.exists():
        pytest.skip("tryton-dev/trytond.conf not found")
    os.environ["TZ"] = "UTC"
    from trytond import config

    config.update_etc(str(TRYTON_CONF))
    from trytond.pool import Pool

    Pool.start()
    pool = Pool(TRYTON_DB)
    pool.init()
    return pool


@pytest.fixture()
def tx(tryton_pool):
    from trytond.transaction import Transaction

    with Transaction().start(TRYTON_DB, 1, readonly=False) as transaction:
        transaction._locked_tables.update(
            {
                "account_fiscalyear",
                "account_period",
                "account_journal_period",
                "account_move",
                "account_move_line",
                "ir_sequence_strict",
                "stock_move",
                "stock_inventory",
            }
        )
        try:
            yield transaction, tryton_pool
        finally:
            transaction.rollback()


def _create_base_company(pool):
    Currency = pool.get("currency.currency")
    Party = pool.get("party.party")
    Company = pool.get("company.company")
    User = pool.get("res.user")

    (usd,) = Currency.create(
        [{"name": "US Dollar", "code": "USD", "symbol": "$", "digits": 2}]
    )
    (party_a,) = Party.create([{"name": "Erasyntech Core Test Co"}])
    (company_a,) = Company.create([{"party": party_a.id, "currency": usd.id}])
    User.write(
        [User(1)],
        {"companies": [("add", [company_a.id])], "company": company_a.id},
    )
    return usd, party_a, company_a


def test_system_user_access_control_enforced(tx) -> None:
    transaction, pool = tx
    User = pool.get("res.user")
    Role = pool.get("res.role")
    AccountType = pool.get("account.account.type")
    from trytond.model.modelstorage import AccessError

    (role,) = Role.create([{"name": "Read-Only Auditor Role"}])
    assert role.id is not None

    (limited_user,) = User.create(
        [{"name": "Limited User", "login": f"limited_{uuid4().hex[:6]}"}]
    )

    with transaction.set_user(limited_user.id), transaction.set_context(
        _check_access=True
    ):
        with pytest.raises(AccessError):
            AccountType.create([{"name": "Unauthorized Account Type"}])


def test_company_and_party_multicompany_isolation(tx) -> None:
    transaction, pool = tx
    Currency = pool.get("currency.currency")
    Country = pool.get("country.country")
    Party = pool.get("party.party")
    Company = pool.get("company.company")
    Employee = pool.get("company.employee")

    (bd,) = Country.create([{"name": "Bangladesh Test", "code": "BD"}])
    (usd,) = Currency.create(
        [{"name": "US Dollar", "code": "USD", "symbol": "$", "digits": 2}]
    )
    (p1, p2, emp_party) = Party.create(
        [
            {
                "name": "Alpha Corp",
                "addresses": [("create", [{"city": "Dhaka", "country": bd.id}])],
            },
            {"name": "Beta Corp"},
            {"name": "Jane Doe"},
        ]
    )
    (comp_a, comp_b) = Company.create(
        [
            {"party": p1.id, "currency": usd.id},
            {"party": p2.id, "currency": usd.id},
        ]
    )
    (emp,) = Employee.create([{"party": emp_party.id, "company": comp_a.id}])

    assert comp_a.id != comp_b.id
    assert emp.company.id == comp_a.id

    with transaction.set_context(company=comp_a.id):
        assert transaction.context.get("company") == comp_a.id


def test_product_and_uom_conversion(tx) -> None:
    _, pool = tx
    UomCategory = pool.get("product.uom.category")
    Uom = pool.get("product.uom")
    Category = pool.get("product.category")
    Template = pool.get("product.template")

    (weight_cat,) = UomCategory.create([{"name": "Weight Test"}])
    (kg, gram) = Uom.create(
        [
            {
                "name": "Kilogram Test",
                "symbol": "kg",
                "category": weight_cat.id,
                "factor": 1.0,
                "rate": 1.0,
                "digits": 3,
                "rounding": 0.001,
            },
            {
                "name": "Gram Test",
                "symbol": "g",
                "category": weight_cat.id,
                "factor": 0.001,
                "rate": 1000.0,
                "digits": 3,
                "rounding": 0.001,
            },
        ]
    )
    (prod_cat,) = Category.create([{"name": "Raw Materials"}])
    (template,) = Template.create(
        [
            {
                "name": "Steel Rod",
                "type": "goods",
                "default_uom": kg.id,
                "categories": [("add", [prod_cat.id])],
                "products": [("create", [{"code": "STEEL-001"}])],
            }
        ]
    )

    assert len(template.products) == 1
    converted = Uom.compute_qty(kg, 2.5, gram)
    assert converted == pytest.approx(2500.0)


def test_accounting_balanced_move_and_unbalanced_rejection(tx) -> None:
    transaction, pool = tx
    _, _, company_a = _create_base_company(pool)
    AccountType = pool.get("account.account.type")
    Account = pool.get("account.account")
    FiscalYear = pool.get("account.fiscalyear")
    Journal = pool.get("account.journal")
    Move = pool.get("account.move")
    Bank = pool.get("bank")
    Party = pool.get("party.party")
    Sequence = pool.get("ir.sequence.strict")
    SequenceType = pool.get("ir.sequence.type")
    from trytond.exceptions import UserError

    with transaction.set_context(company=company_a.id):
        (bank_party,) = Party.create([{"name": "Standard Bank"}])
        (bank,) = Bank.create([{"party": bank_party.id}])
        assert bank.id is not None

        (seq_type,) = SequenceType.search([("name", "=", "Account Move")], limit=1)
        (move_seq,) = Sequence.create(
            [
                {
                    "name": "Account Move Seq",
                    "sequence_type": seq_type.id,
                    "company": company_a.id,
                }
            ]
        )
        (fy,) = FiscalYear.create(
            [
                {
                    "name": "FY 2026",
                    "start_date": date(2026, 1, 1),
                    "end_date": date(2026, 12, 31),
                    "company": company_a.id,
                    "move_sequence": move_seq.id,
                }
            ]
        )
        FiscalYear.create_period([fy])
        period = fy.periods[0]

        (asset_type, rev_type) = AccountType.create(
            [
                {"name": "Cash Asset", "company": company_a.id, "statement": "balance"},
                {"name": "Revenue", "company": company_a.id, "statement": "income"},
            ]
        )
        (cash_acc, rev_acc) = Account.create(
            [
                {
                    "name": "Cash",
                    "code": "1000",
                    "type": asset_type.id,
                    "company": company_a.id,
                },
                {
                    "name": "Sales Revenue",
                    "code": "4000",
                    "type": rev_type.id,
                    "company": company_a.id,
                },
            ]
        )
        (journal,) = Journal.create(
            [{"name": "General Journal", "code": "GEN", "type": "general"}]
        )

        # Balanced move posts cleanly
        (balanced_move,) = Move.create(
            [
                {
                    "company": company_a.id,
                    "period": period.id,
                    "journal": journal.id,
                    "date": date(2026, 1, 15),
                    "lines": [
                        (
                            "create",
                            [
                                {
                                    "account": cash_acc.id,
                                    "debit": Decimal("100.00"),
                                    "credit": Decimal("0.00"),
                                },
                                {
                                    "account": rev_acc.id,
                                    "debit": Decimal("0.00"),
                                    "credit": Decimal("100.00"),
                                },
                            ],
                        )
                    ],
                }
            ]
        )
        Move.post([balanced_move])
        assert balanced_move.state == "posted"

        # Unbalanced move must be rejected
        (unbalanced_move,) = Move.create(
            [
                {
                    "company": company_a.id,
                    "period": period.id,
                    "journal": journal.id,
                    "date": date(2026, 1, 16),
                    "lines": [
                        (
                            "create",
                            [
                                {
                                    "account": cash_acc.id,
                                    "debit": Decimal("100.00"),
                                    "credit": Decimal("0.00"),
                                },
                                {
                                    "account": rev_acc.id,
                                    "debit": Decimal("0.00"),
                                    "credit": Decimal("50.00"),
                                },
                            ],
                        )
                    ],
                }
            ]
        )
        with pytest.raises(UserError):
            Move.post([unbalanced_move])


def test_inventory_warehouse_move_lot_and_adjustment(tx) -> None:
    transaction, pool = tx
    usd, _, company_a = _create_base_company(pool)
    Location = pool.get("stock.location")
    UomCategory = pool.get("product.uom.category")
    Uom = pool.get("product.uom")
    Template = pool.get("product.template")
    Lot = pool.get("stock.lot")
    Move = pool.get("stock.move")
    Inventory = pool.get("stock.inventory")
    Product = pool.get("product.product")

    with transaction.set_context(company=company_a.id):
        (unit_cat,) = UomCategory.create([{"name": "Units Test"}])
        (unit,) = Uom.create(
            [
                {
                    "name": "Unit Test",
                    "symbol": "u",
                    "category": unit_cat.id,
                    "factor": 1.0,
                    "rate": 1.0,
                    "digits": 0,
                    "rounding": 1.0,
                }
            ]
        )
        (template,) = Template.create(
            [
                {
                    "name": "Widget A",
                    "type": "goods",
                    "default_uom": unit.id,
                    "products": [
                        (
                            "create",
                            [{"code": "WID-001", "cost_price": Decimal("25.00")}],
                        )
                    ],
                }
            ]
        )
        product = template.products[0]
        (lot,) = Lot.create([{"number": "LOT-2026-01", "product": product.id}])

        (sup_loc, cust_loc, lost_loc, prod_loc, input_loc, storage_loc, output_loc) = (
            Location.create(
                [
                    {"name": "Supplier Loc", "type": "supplier"},
                    {"name": "Customer Loc", "type": "customer"},
                    {"name": "Lost and Found", "type": "lost_found"},
                    {"name": "Production Loc", "type": "production"},
                    {"name": "Input Loc", "type": "storage"},
                    {"name": "Storage Loc", "type": "storage"},
                    {"name": "Output Loc", "type": "storage"},
                ]
            )
        )
        (warehouse,) = Location.create(
            [
                {
                    "name": "Main Warehouse",
                    "type": "warehouse",
                    "input_location": input_loc.id,
                    "storage_location": storage_loc.id,
                    "output_location": output_loc.id,
                    "lost_found_location": lost_loc.id,
                    "production_location": prod_loc.id,
                }
            ]
        )
        assert warehouse.id is not None
        Location.write(
            [input_loc, storage_loc, output_loc], {"parent": warehouse.id}
        )

        # Receive 10 units into storage via internal/inventory move
        (in_move,) = Move.create(
            [
                {
                    "product": product.id,
                    "unit": unit.id,
                    "quantity": 10.0,
                    "from_location": input_loc.id,
                    "to_location": storage_loc.id,
                    "planned_date": date(2026, 1, 20),
                    "effective_date": date(2026, 1, 20),
                    "company": company_a.id,
                    "lot": lot.id,
                }
            ]
        )
        Move.do([in_move])
        assert in_move.state == "done"

        with transaction.set_context(locations=[storage_loc.id]):
            by_loc = Product.products_by_location(
                [storage_loc.id], grouping_filter=([product.id],)
            )
            assert by_loc[(storage_loc.id, product.id)] == 10.0

        # Inventory adjustment down to 8 units
        (inv,) = Inventory.create(
            [
                {
                    "location": storage_loc.id,
                    "date": date(2026, 1, 21),
                    "company": company_a.id,
                    "lines": [
                        (
                            "create",
                            [
                                {
                                    "product": product.id,
                                    "lot": lot.id,
                                    "quantity": 8.0,
                                    "expected_quantity": 10.0,
                                }
                            ],
                        )
                    ],
                }
            ]
        )
        Inventory.confirm([inv])
        assert inv.state == "done"

        with transaction.set_context(locations=[storage_loc.id]):
            by_loc_after = Product.products_by_location(
                [storage_loc.id], grouping_filter=([product.id],)
            )
            assert by_loc_after[(storage_loc.id, product.id)] == 8.0
