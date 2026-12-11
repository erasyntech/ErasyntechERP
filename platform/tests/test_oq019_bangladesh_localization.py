"""OQ-019 Bangladesh Localization Pack & Effective-Dated Tax Rule Tests."""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from uuid import uuid4

import pytest

from erasyntech_control import (
    COUNTRY_LOCALIZATION_PACKS,
    AuthenticatedPrincipal,
    CountryTaxRuleService,
    PlatformAccessDenied,
    PlatformOperatorPrincipal,
    PlatformPermission,
    TaxCategory,
    ValidationError,
)


def test_bangladesh_pack_is_explicit_and_non_global() -> None:
    assert "BD" in COUNTRY_LOCALIZATION_PACKS
    bd = COUNTRY_LOCALIZATION_PACKS["BD"]
    assert bd.primary_currency == "BDT"
    assert set(bd.supported_currencies) == {"BDT", "USD"}
    assert set(bd.supported_locales) == {"bn-BD", "en-US"}
    assert "US" not in COUNTRY_LOCALIZATION_PACKS  # No silent global fallback


def test_effective_dated_tax_rules_decimal_rounding_audit_and_isolation() -> None:
    svc = CountryTaxRuleService()
    op = PlatformOperatorPrincipal.from_verified(
        "tax-admin@erasyntech.test", [PlatformPermission.MANAGE_ENTITLEMENTS]
    )
    tenant_bd = uuid4()
    tenant_other = uuid4()

    # Non-operator denied
    with pytest.raises(PlatformAccessDenied):
        svc.register_rule(
            AuthenticatedPrincipal.from_grants("user@bd.test", [tenant_bd]),
            tenant_id=tenant_bd,
            country_code="BD",
            tax_code="VAT-STD",
            category=TaxCategory.VAT,
            rate_percent=Decimal("15"),
            effective_from=date(2025, 1, 1),
            statutory_reference="VAT & SD Act 2012 s.15(3)",
            reason="Initial config",
        )

    # Float prohibited
    with pytest.raises(ValidationError, match="float"):
        svc.register_rule(
            op,
            tenant_id=tenant_bd,
            country_code="BD",
            tax_code="VAT-STD",
            category=TaxCategory.VAT,
            rate_percent=15.0,  # type: ignore[arg-type]
            effective_from=date(2025, 1, 1),
            statutory_reference="VAT & SD Act 2012 s.15(3)",
            reason="Float test",
        )

    # Register two non-overlapping effective-dated versions
    r1 = svc.register_rule(
        op,
        tenant_id=tenant_bd,
        country_code="BD",
        tax_code="VAT-STD",
        category=TaxCategory.VAT,
        rate_percent=Decimal("15"),
        effective_from=date(2025, 1, 1),
        effective_to=date(2025, 12, 31),
        statutory_reference="VAT & SD Act 2012 s.15(3)",
        reason="FY2025 rate",
    )
    r2 = svc.register_rule(
        op,
        tenant_id=tenant_bd,
        country_code="BD",
        tax_code="VAT-STD",
        category=TaxCategory.VAT,
        rate_percent=Decimal("7.5"),
        effective_from=date(2026, 1, 1),
        statutory_reference="Tenant reduced-rate schedule config",
        reason="FY2026 schedule update",
    )

    # Overlapping window rejected
    with pytest.raises(ValidationError, match="overlapping"):
        svc.register_rule(
            op,
            tenant_id=tenant_bd,
            country_code="BD",
            tax_code="VAT-STD",
            category=TaxCategory.VAT,
            rate_percent=Decimal("10"),
            effective_from=date(2025, 6, 1),
            statutory_reference="Duplicate",
            reason="Overlap test",
        )

    # Effective-date resolution & Decimal rounding
    assert svc.resolve_effective_rule(
        tenant_id=tenant_bd, country_code="BD", tax_code="VAT-STD", on_date=date(2025, 7, 1)
    ) == r1
    assert svc.resolve_effective_rule(
        tenant_id=tenant_bd, country_code="BD", tax_code="VAT-STD", on_date=date(2026, 12, 4)
    ) == r2

    tax_val = svc.compute_tax_amount(r2, Decimal("1000.33"))
    assert isinstance(tax_val, Decimal)
    assert tax_val == Decimal("75.02")

    # Tenant & country isolation
    assert (
        svc.resolve_effective_rule(
            tenant_id=tenant_other, country_code="BD", tax_code="VAT-STD", on_date=date(2026, 12, 4)
        )
        is None
    )
    assert (
        svc.resolve_effective_rule(
            tenant_id=tenant_bd, country_code="US", tax_code="VAT-STD", on_date=date(2026, 12, 4)
        )
        is None
    )

    # Append-only audit log
    history = svc.list_audit_history(tenant_bd)
    assert len(history) == 2
    assert [h.action for h in history] == ["CREATED", "CREATED"]
    assert svc.list_audit_history(tenant_other) == []
