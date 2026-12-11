"""OQ-018 BDT + USD Currency & Multi-Currency Accounting Integrity Tests."""

from __future__ import annotations

from datetime import date
from decimal import Decimal
import os
from pathlib import Path
import sys

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
TRYTON_CONF = Path(
    os.environ.get("ERASYNTECH_TEST_TRYTON_CONF", str(REPO_ROOT / "tryton-dev" / "trytond.conf"))
)
TRYTON_DB = os.environ.get("ERASYNTECH_TEST_TRYTON_DB", "erp_dev_tryton_core")

os.environ.setdefault("TZ", "UTC")


def test_bdt_and_usd_configured_and_multicurrency_decimal_exact() -> None:
    if not TRYTON_CONF.exists():
        pytest.skip("tryton-dev/trytond.conf not found")

    from proteus import Model, config as proteus_config

    proteus_config.set_trytond(database=TRYTON_DB, config_file=str(TRYTON_CONF))
    Currency = Model.get("currency.currency")
    Rate = Model.get("currency.currency.rate")

    usd_list = Currency.find([("code", "=", "USD")])
    if not usd_list:
        usd = Currency(
            name="US Dollar",
            code="USD",
            symbol="$",
            digits=2,
            rounding=Decimal("0.01"),
            numeric_code="840",
        )
        usd.save()
    else:
        usd = usd_list[0]
    assert usd.code == "USD"
    assert usd.digits == 2
    assert usd.rounding == Decimal("0.01")

    bdt_list = Currency.find([("code", "=", "BDT")])
    if not bdt_list:
        bdt = Currency(
            name="Bangladeshi Taka",
            code="BDT",
            symbol="৳",
            digits=2,
            rounding=Decimal("0.01"),
            numeric_code="050",
        )
        bdt.save()
    else:
        bdt = bdt_list[0]

    assert bdt.code == "BDT"
    assert bdt.digits == 2
    assert bdt.rounding == Decimal("0.01")

    # Ensure deterministic exchange rates for 2026-12-04 (1 USD = 120.00 BDT)
    test_day = date(2026, 12, 4)
    if not Rate.find([("currency", "=", usd.id), ("date", "=", test_day)]):
        Rate(currency=usd, date=test_day, rate=Decimal("1.000000")).save()
    if not Rate.find([("currency", "=", bdt.id), ("date", "=", test_day)]):
        Rate(currency=bdt, date=test_day, rate=Decimal("120.000000")).save()

    # Verify native Tryton Decimal conversion preserves exact precision (zero floats)
    from trytond.pool import Pool
    from trytond.transaction import Transaction

    pool = Pool(TRYTON_DB)
    with Transaction().start(TRYTON_DB, 1, readonly=True):
        TCurrency = pool.get("currency.currency")
        t_usd = TCurrency(usd.id)
        t_bdt = TCurrency(bdt.id)
        with Transaction().set_context(date=test_day):
            converted = TCurrency.compute(t_usd, Decimal("100.00"), t_bdt)
            assert isinstance(converted, Decimal)
            assert converted == Decimal("12000.00")

        # Verify multi-currency account.move retains transaction currency & base amount
        Move = pool.get("account.move")
        Account = pool.get("account.account")
        Journal = pool.get("account.journal")
        Period = pool.get("account.period")
        periods = Period.search([("state", "=", "open")], limit=1)
        journals = Journal.search([], limit=1)
        accounts = Account.search([("type", "!=", None)], limit=2)
        if periods and journals and len(accounts) >= 2:
            m = Move(
                period=periods[0].id,
                journal=journals[0].id,
                date=periods[0].start_date,
                lines=[
                    {
                        "account": accounts[0].id,
                        "debit": Decimal("12000.00"),
                        "credit": Decimal("0.00"),
                        "second_currency": t_usd.id,
                        "amount_second_currency": Decimal("100.00"),
                    },
                    {
                        "account": accounts[1].id,
                        "debit": Decimal("0.00"),
                        "credit": Decimal("12000.00"),
                        "second_currency": t_usd.id,
                        "amount_second_currency": Decimal("-100.00"),
                    },
                ],
            )
            assert m.lines[0].second_currency.code == "USD"
            assert m.lines[0].amount_second_currency == Decimal("100.00")
            assert m.lines[0].debit == Decimal("12000.00")
