"""Phase 4 Business Operations Integration & Cross-Module Workflow Tests (Tryton 8.0.15 + PG 18.6)."""

from __future__ import annotations

from datetime import date, datetime, timedelta
from decimal import Decimal
import os
from pathlib import Path
import sys
from uuid import uuid4

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]

from tryton_integration.dependency_gate import (  # noqa: E402
    PHASE3_AND_4_MODULES,
    discover_installed_tryton_modules,
    resolve_activation_order,
)


TRYTON_CONF = Path(
    os.environ.get("ERASYNTECH_TEST_TRYTON_CONF", str(REPO_ROOT / "tryton-dev" / "trytond.conf"))
)
TRYTON_DB = os.environ.get("ERASYNTECH_TEST_TRYTON_DB", "erp_dev_tryton_core")


def test_phase4_operations_dependency_dag_is_cycle_free() -> None:
    catalog = discover_installed_tryton_modules()
    order = resolve_activation_order(PHASE3_AND_4_MODULES, catalog)
    assert len(order) == len(PHASE3_AND_4_MODULES)
    assert set(order) == set(PHASE3_AND_4_MODULES)
    # Verify actual Tryton 8.0 DAG: timesheet precedes project
    assert order.index("company_work_time") < order.index("timesheet")
    assert order.index("timesheet") < order.index("project")
    assert order.index("stock") < order.index("sale")
    assert order.index("stock") < order.index("purchase")
    assert order.index("stock") < order.index("production")
    assert order.index("production_routing") < order.index("production_work")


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
                "account_invoice",
                "ir_sequence",
                "ir_sequence_strict",
                "stock_move",
                "stock_inventory",
                "stock_shipment_out",
                "stock_shipment_in",
                "sale_sale",
                "purchase_purchase",
                "production",
            }
        )
        try:
            yield transaction, tryton_pool
        finally:
            transaction.rollback()


def _setup_erp_environment(transaction, pool):
    """Create company, fiscal year, CoA, payment term, and warehouse for workflow tests."""
    Currency = pool.get("currency.currency")
    Country = pool.get("country.country")
    Party = pool.get("party.party")
    Company = pool.get("company.company")
    User = pool.get("res.user")
    AccountType = pool.get("account.account.type")
    Account = pool.get("account.account")
    FiscalYear = pool.get("account.fiscalyear")
    Journal = pool.get("account.journal")
    PaymentTerm = pool.get("account.invoice.payment_term")
    Sequence = pool.get("ir.sequence")
    SequenceStrict = pool.get("ir.sequence.strict")
    SequenceType = pool.get("ir.sequence.type")
    Location = pool.get("stock.location")

    (bd,) = Country.create([{"name": "Bangladesh", "code": "BD"}])
    (usd,) = Currency.create(
        [{"name": "US Dollar", "code": "USD", "symbol": "$", "digits": 2}]
    )
    (comp_party,) = Party.create(
        [
            {
                "name": "Erasyntech Ops Co",
                "addresses": [("create", [{"city": "Dhaka", "country": bd.id}])],
            }
        ]
    )
    (company,) = Company.create([{"party": comp_party.id, "currency": usd.id}])
    User.write(
        [User(1)],
        {"companies": [("add", [company.id])], "company": company.id},
    )

    with transaction.set_context(company=company.id):
        (move_seq_type,) = SequenceType.search(
            [("name", "=", "Account Move")], limit=1
        )
        (move_seq,) = SequenceStrict.create(
            [
                {
                    "name": "Move Seq",
                    "sequence_type": move_seq_type.id,
                    "company": company.id,
                }
            ]
        )
        (inv_seq_type,) = SequenceType.search([("name", "=", "Invoice")], limit=1)
        (out_inv_seq, in_inv_seq, out_cn_seq, in_cn_seq) = SequenceStrict.create(
            [
                {
                    "name": "Out Inv Seq",
                    "sequence_type": inv_seq_type.id,
                    "company": company.id,
                },
                {
                    "name": "In Inv Seq",
                    "sequence_type": inv_seq_type.id,
                    "company": company.id,
                },
                {
                    "name": "Out CN Seq",
                    "sequence_type": inv_seq_type.id,
                    "company": company.id,
                },
                {
                    "name": "In CN Seq",
                    "sequence_type": inv_seq_type.id,
                    "company": company.id,
                },
            ]
        )
        (fy,) = FiscalYear.create(
            [
                {
                    "name": "FY 2026",
                    "start_date": date(2026, 1, 1),
                    "end_date": date(2026, 12, 31),
                    "company": company.id,
                    "move_sequence": move_seq.id,
                    "invoice_sequences": [
                        (
                            "create",
                            [
                                {
                                    "out_invoice_sequence": out_inv_seq.id,
                                    "in_invoice_sequence": in_inv_seq.id,
                                    "out_credit_note_sequence": out_cn_seq.id,
                                    "in_credit_note_sequence": in_cn_seq.id,
                                }
                            ],
                        )
                    ],
                }
            ]
        )
        FiscalYear.create_period([fy])

        (recv_t, pay_t, rev_t, exp_t) = AccountType.create(
            [
                {
                    "name": "Receivable",
                    "company": company.id,
                    "statement": "balance",
                    "assets": True,
                    "receivable": True,
                },
                {
                    "name": "Payable",
                    "company": company.id,
                    "statement": "balance",
                    "assets": False,
                    "payable": True,
                },
                {
                    "name": "Revenue",
                    "company": company.id,
                    "statement": "income",
                    "revenue": True,
                },
                {
                    "name": "Expense",
                    "company": company.id,
                    "statement": "income",
                    "expense": True,
                },
            ]
        )
        (recv_acc, pay_acc, rev_acc, exp_acc) = Account.create(
            [
                {
                    "name": "Accounts Receivable",
                    "code": "1200",
                    "type": recv_t.id,
                    "company": company.id,
                    "party_required": True,
                },
                {
                    "name": "Accounts Payable",
                    "code": "2100",
                    "type": pay_t.id,
                    "company": company.id,
                    "party_required": True,
                },
                {
                    "name": "Sales Revenue",
                    "code": "4000",
                    "type": rev_t.id,
                    "company": company.id,
                },
                {
                    "name": "COGS / Expense",
                    "code": "5000",
                    "type": exp_t.id,
                    "company": company.id,
                },
            ]
        )

        # Ensure revenue & expense journals exist
        if not Journal.search([("type", "=", "revenue")]):
            Journal.create([{"name": "Revenue", "code": "REV", "type": "revenue"}])
        if not Journal.search([("type", "=", "expense")]):
            Journal.create([{"name": "Expense", "code": "EXP", "type": "expense"}])

        (pay_term,) = PaymentTerm.create(
            [
                {
                    "name": "Immediate",
                    "lines": [("create", [{"type": "remainder"}])],
                }
            ]
        )

        (sup_loc, cust_loc, lost_loc, prod_loc, in_loc, sto_loc, out_loc) = (
            Location.create(
                [
                    {"name": "Supplier", "type": "supplier"},
                    {"name": "Customer", "type": "customer"},
                    {"name": "Lost & Found", "type": "lost_found"},
                    {"name": "Production", "type": "production"},
                    {"name": "Input", "type": "storage"},
                    {"name": "Storage", "type": "storage"},
                    {"name": "Output", "type": "storage"},
                ]
            )
        )
        (warehouse,) = Location.create(
            [
                {
                    "name": "Main Warehouse",
                    "type": "warehouse",
                    "input_location": in_loc.id,
                    "storage_location": sto_loc.id,
                    "output_location": out_loc.id,
                    "lost_found_location": lost_loc.id,
                    "production_location": prod_loc.id,
                }
            ]
        )
        Location.write([in_loc, sto_loc, out_loc], {"parent": warehouse.id})

        # Ensure sequences for sale, purchase, shipments, production exist if needed
        for seq_name in ("Sale", "Purchase", "Shipment In", "Shipment Out", "Production"):
            st = SequenceType.search([("name", "=", seq_name)], limit=1)
            if st and not Sequence.search([("sequence_type", "=", st[0].id)]):
                Sequence.create(
                    [
                        {
                            "name": f"{seq_name} Seq",
                            "sequence_type": st[0].id,
                            "company": company.id,
                        }
                    ]
                )

    return {
        "bd": bd,
        "usd": usd,
        "company": company,
        "recv_acc": recv_acc,
        "pay_acc": pay_acc,
        "rev_acc": rev_acc,
        "exp_acc": exp_acc,
        "pay_term": pay_term,
        "sup_loc": sup_loc,
        "cust_loc": cust_loc,
        "sto_loc": sto_loc,
        "prod_loc": prod_loc,
        "warehouse": warehouse,
    }


def _create_uom_and_product(
    pool, env, name: str, code: str, price: Decimal, *, producible: bool = False
):
    UomCat = pool.get("product.uom.category")
    Uom = pool.get("product.uom")
    Category = pool.get("product.category")
    Template = pool.get("product.template")

    cats = UomCat.search([("name", "=", "Units")])
    if cats:
        ucat = cats[0]
        (u,) = Uom.search([("category", "=", ucat.id)], limit=1)
    else:
        (ucat,) = UomCat.create([{"name": "Units"}])
        (u,) = Uom.create(
            [
                {
                    "name": "Unit",
                    "symbol": "u",
                    "category": ucat.id,
                    "factor": 1.0,
                    "rate": 1.0,
                    "digits": 0,
                    "rounding": 1.0,
                }
            ]
        )
    (acc_cat,) = Category.create(
        [
            {
                "name": f"AccCat {code}",
                "accounting": True,
                "account_revenue": env["rev_acc"].id,
                "account_expense": env["exp_acc"].id,
            }
        ]
    )
    (tpl,) = Template.create(
        [
            {
                "name": name,
                "type": "goods",
                "default_uom": u.id,
                "sale_uom": u.id,
                "purchase_uom": u.id,
                "salable": True,
                "purchasable": True,
                "producible": producible,
                "account_category": acc_cat.id,
                "list_price": price,
                "products": [
                    ("create", [{"code": code, "cost_price": price * Decimal("0.6")}])
                ],
            }
        ]
    )
    return u, tpl.products[0]


def _seed_stock(pool, env, prod, qty: float, on_date: date):
    Inventory = pool.get("stock.inventory")
    (inv,) = Inventory.create(
        [
            {
                "location": env["sto_loc"].id,
                "date": on_date,
                "company": env["company"].id,
                "lines": [
                    (
                        "create",
                        [
                            {
                                "product": prod.id,
                                "quantity": qty,
                                "expected_quantity": 0.0,
                            }
                        ],
                    )
                ],
            }
        ]
    )
    Inventory.confirm([inv])


def test_sales_to_cash_workflow_and_cancellation(tx) -> None:
    transaction, pool = tx
    env = _setup_erp_environment(transaction, pool)
    Party = pool.get("party.party")
    Sale = pool.get("sale.sale")
    ShipmentOut = pool.get("stock.shipment.out")
    Invoice = pool.get("account.invoice")

    with transaction.set_context(company=env["company"].id):
        (customer,) = Party.create(
            [
                {
                    "name": "Acme Customer Ltd",
                    "account_receivable": env["recv_acc"].id,
                    "customer_payment_term": env["pay_term"].id,
                    "addresses": [
                        ("create", [{"city": "Dhaka", "country": env["bd"].id}])
                    ],
                }
            ]
        )
        u, prod = _create_uom_and_product(
            pool, env, "ERP License Box", "ERP-BOX", Decimal("100.00")
        )

        # Pre-stock 10 units via physical inventory so delivery can be assigned & shipped
        _seed_stock(pool, env, prod, 10.0, date(2026, 2, 1))

        (sale,) = Sale.create(
            [
                {
                    "company": env["company"].id,
                    "party": customer.id,
                    "invoice_address": customer.addresses[0].id,
                    "shipment_address": customer.addresses[0].id,
                    "currency": env["usd"].id,
                    "warehouse": env["warehouse"].id,
                    "payment_term": env["pay_term"].id,
                    "sale_date": date(2026, 2, 2),
                    "lines": [
                        (
                            "create",
                            [
                                {
                                    "product": prod.id,
                                    "quantity": 2.0,
                                    "unit": u.id,
                                    "unit_price": Decimal("100.00"),
                                }
                            ],
                        )
                    ],
                }
            ]
        )
        Sale.quote([sale])
        assert sale.state == "quotation"
        Sale.confirm([sale])
        Sale.process([sale])
        assert sale.state == "processing"
        assert len(sale.shipments) == 1
        assert len(sale.invoices) == 1

        shipment = sale.shipments[0]
        ShipmentOut.assign_try([shipment])
        assert shipment.state == "assigned"
        ShipmentOut.pick([shipment])
        ShipmentOut.pack([shipment])
        ShipmentOut.do([shipment])
        assert shipment.state == "done"

        inv = sale.invoices[0]
        # Pin the accounting date to the test fiscal year and suppress the
        # interactive past-payment-date prompt: the fixture is independent of
        # the date the suite runs on.
        with transaction.set_context(_skip_warnings=True):
            Invoice.write([inv], {"invoice_date": date(2026, 2, 2)})
            Invoice.post([inv])
        assert inv.state == "posted"
        assert inv.move.state == "posted"
        assert inv.total_amount == Decimal("200.00")

        # Cancellation check on a separate draft sale
        (draft_sale,) = Sale.create(
            [
                {
                    "company": env["company"].id,
                    "party": customer.id,
                    "invoice_address": customer.addresses[0].id,
                    "shipment_address": customer.addresses[0].id,
                    "currency": env["usd"].id,
                    "warehouse": env["warehouse"].id,
                    "payment_term": env["pay_term"].id,
                }
            ]
        )
        Sale.cancel([draft_sale])
        assert draft_sale.state == "cancelled"


def test_procure_to_pay_workflow(tx) -> None:
    transaction, pool = tx
    env = _setup_erp_environment(transaction, pool)
    Party = pool.get("party.party")
    Purchase = pool.get("purchase.purchase")
    ShipmentIn = pool.get("stock.shipment.in")
    Invoice = pool.get("account.invoice")
    Product = pool.get("product.product")

    with transaction.set_context(company=env["company"].id):
        (supplier,) = Party.create(
            [
                {
                    "name": "Global Raw Supplier",
                    "account_payable": env["pay_acc"].id,
                    "supplier_payment_term": env["pay_term"].id,
                    "addresses": [
                        ("create", [{"city": "Chattogram", "country": env["bd"].id}])
                    ],
                }
            ]
        )
        u, prod = _create_uom_and_product(
            pool, env, "Copper Coil", "COP-001", Decimal("50.00")
        )

        (po,) = Purchase.create(
            [
                {
                    "company": env["company"].id,
                    "party": supplier.id,
                    "invoice_address": supplier.addresses[0].id,
                    "currency": env["usd"].id,
                    "warehouse": env["warehouse"].id,
                    "payment_term": env["pay_term"].id,
                    "purchase_date": date(2026, 2, 3),
                    "lines": [
                        (
                            "create",
                            [
                                {
                                    "product": prod.id,
                                    "quantity": 5.0,
                                    "unit": u.id,
                                    "unit_price": Decimal("30.00"),
                                }
                            ],
                        )
                    ],
                }
            ]
        )
        Purchase.quote([po])
        assert po.state == "quotation"
        Purchase.confirm([po])
        Purchase.process([po])
        assert po.state == "processing"
        assert len(po.invoices) == 1

        # Create & receive incoming shipment linked to PO moves
        (ship_in,) = ShipmentIn.create(
            [
                {
                    "company": env["company"].id,
                    "supplier": supplier.id,
                    "warehouse": env["warehouse"].id,
                    "warehouse_input": env["warehouse"].input_location.id,
                    "warehouse_storage": env["warehouse"].storage_location.id,
                    "incoming_moves": [("add", [m.id for m in po.moves])],
                }
            ]
        )
        ShipmentIn.receive([ship_in])
        ShipmentIn.do([ship_in])
        assert ship_in.state == "done"

        by_loc = Product.products_by_location(
            [env["sto_loc"].id], grouping_filter=([prod.id],)
        )
        assert by_loc[(env["sto_loc"].id, prod.id)] == 5.0

        sup_inv = po.invoices[0]
        Invoice.write([sup_inv], {"invoice_date": date(2026, 2, 3)})
        Invoice.post([sup_inv])
        assert sup_inv.state == "posted"
        assert sup_inv.move.state == "posted"
        assert sup_inv.total_amount == Decimal("150.00")


def test_production_to_stock_workflow(tx) -> None:
    transaction, pool = tx
    env = _setup_erp_environment(transaction, pool)
    BOM = pool.get("production.bom")
    Production = pool.get("production")
    Product = pool.get("product.product")

    with transaction.set_context(company=env["company"].id):
        u, raw_prod = _create_uom_and_product(
            pool, env, "Raw Steel", "RAW-STL", Decimal("20.00")
        )
        _, fg_prod = _create_uom_and_product(
            pool, env, "Steel Frame", "FG-FRM", Decimal("80.00"), producible=True
        )

        # Stock 10 units of Raw Steel via physical inventory
        _seed_stock(pool, env, raw_prod, 10.0, date(2026, 2, 4))

        (bom,) = BOM.create(
            [
                {
                    "name": "Steel Frame BOM",
                    "inputs": [
                        (
                            "create",
                            [
                                {
                                    "product": raw_prod.id,
                                    "unit": u.id,
                                    "quantity": 2.0,
                                }
                            ],
                        )
                    ],
                    "outputs": [
                        (
                            "create",
                            [
                                {
                                    "product": fg_prod.id,
                                    "unit": u.id,
                                    "quantity": 1.0,
                                }
                            ],
                        )
                    ],
                }
            ]
        )
        (prod_order,) = Production.create(
            [
                {
                    "company": env["company"].id,
                    "warehouse": env["warehouse"].id,
                    "location": env["prod_loc"].id,
                    "product": fg_prod.id,
                    "unit": u.id,
                    "quantity": 3.0,
                    "bom": bom.id,
                    "planned_date": date(2026, 2, 5),
                    "planned_start_date": date(2026, 2, 5),
                }
            ]
        )
        Production.set_moves([prod_order])
        Production.wait([prod_order])
        Production.assign_try([prod_order])
        assert prod_order.state == "assigned"
        Production.run([prod_order])
        Production.do([prod_order])
        assert prod_order.state == "done"

        qty = Product.products_by_location(
            [env["sto_loc"].id], grouping_filter=([raw_prod.id, fg_prod.id],)
        )
        assert qty[(env["sto_loc"].id, raw_prod.id)] == 4.0
        assert qty[(env["sto_loc"].id, fg_prod.id)] == 3.0


def test_project_timesheet_and_attendance_workflows(tx) -> None:
    transaction, pool = tx
    env = _setup_erp_environment(transaction, pool)
    Party = pool.get("party.party")
    Employee = pool.get("company.employee")
    ProjectWork = pool.get("project.work")
    TimesheetWork = pool.get("timesheet.work")
    TimesheetLine = pool.get("timesheet.line")
    Attendance = pool.get("attendance.line")

    with transaction.set_context(company=env["company"].id):
        (emp_party,) = Party.create([{"name": "Tariq Engineer"}])
        (employee,) = Employee.create(
            [{"party": emp_party.id, "company": env["company"].id}]
        )

        (project,) = ProjectWork.create(
            [
                {
                    "name": "ERP Rollout",
                    "type": "project",
                    "company": env["company"].id,
                }
            ]
        )
        (task,) = ProjectWork.create(
            [
                {
                    "name": "Configure Chart of Accounts",
                    "type": "task",
                    "parent": project.id,
                    "company": env["company"].id,
                    "timesheet_available": True,
                }
            ]
        )
        t_works = TimesheetWork.search([("origin", "=", str(task))])
        assert len(t_works) == 1

        (ts_line,) = TimesheetLine.create(
            [
                {
                    "company": env["company"].id,
                    "employee": employee.id,
                    "work": t_works[0].id,
                    "date": date(2026, 2, 6),
                    "duration": timedelta(hours=4),
                    "description": "Initial CoA setup",
                }
            ]
        )
        assert ts_line.duration == timedelta(hours=4)

        # Native trytond_attendance arrive/leave verification (Leave remains Custom SaaS)
        (att_in, att_out) = Attendance.create(
            [
                {
                    "employee": employee.id,
                    "date": date(2026, 2, 6),
                    "type": "in",
                    "at": datetime(2026, 2, 6, 9, 0, 0),
                },
                {
                    "employee": employee.id,
                    "date": date(2026, 2, 6),
                    "type": "out",
                    "at": datetime(2026, 2, 6, 17, 0, 0),
                },
            ]
        )
        assert att_in.type == "in" and att_out.type == "out"


def test_phase4_unauthorized_user_denied_sale_create(tx) -> None:
    transaction, pool = tx
    env = _setup_erp_environment(transaction, pool)
    User = pool.get("res.user")
    Party = pool.get("party.party")
    Sale = pool.get("sale.sale")
    from trytond.model.modelstorage import AccessError

    (cust,) = Party.create([{"name": "Denied Cust"}])
    (limited_user,) = User.create(
        [
            {
                "name": "No Sales User",
                "login": f"nosale_{uuid4().hex[:6]}",
                "companies": [("add", [env["company"].id])],
                "company": env["company"].id,
            }
        ]
    )

    with transaction.set_user(limited_user.id), transaction.set_context(
        _check_access=True, company=env["company"].id
    ):
        with pytest.raises(AccessError):
            Sale.create(
                [{"company": env["company"].id, "party": cust.id, "currency": env["usd"].id}]
            )
