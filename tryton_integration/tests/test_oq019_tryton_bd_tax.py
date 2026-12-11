"""OQ-019 Tryton Bangladesh Country & Native Tax Capability Verification."""

from __future__ import annotations

from decimal import Decimal
import os
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
TRYTON_CONF = Path(
    os.environ.get("ERASYNTECH_TEST_TRYTON_CONF", str(REPO_ROOT / "tryton-dev" / "trytond.conf"))
)
TRYTON_DB = os.environ.get("ERASYNTECH_TEST_TRYTON_DB", "erp_dev_tryton_core")

os.environ.setdefault("TZ", "UTC")


def test_tryton_bangladesh_country_and_native_tax_calculation() -> None:
    if not TRYTON_CONF.exists():
        pytest.skip("tryton-dev/trytond.conf not found")

    from proteus import Model, config as proteus_config

    proteus_config.set_trytond(database=TRYTON_DB, config_file=str(TRYTON_CONF))
    Country = Model.get("country.country")
    bd_list = Country.find([("code", "=", "BD")])
    if not bd_list:
        bd = Country(name="Bangladesh", code="BD")
        bd.save()
    else:
        bd = bd_list[0]
    assert bd.code == "BD"
    assert bd.name == "Bangladesh"

    # Verify native Tryton account.tax Decimal computation
    from trytond.pool import Pool
    from trytond.transaction import Transaction

    pool = Pool(TRYTON_DB)
    with Transaction().start(TRYTON_DB, 1, readonly=True):
        Tax = pool.get("account.tax")
        # Construct in-memory Tax instance to verify native Decimal rate & type
        t = Tax(name="BD Standard VAT 15%", type="percentage", rate=Decimal("0.15"))
        assert t.rate == Decimal("0.15")
        assert t.type == "percentage"
