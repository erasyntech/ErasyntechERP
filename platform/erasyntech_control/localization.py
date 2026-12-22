"""OQ-019 Multi-Country Localization Pack & Effective-Dated Tax Rule Engine.

Preserves multi-country architecture: Bangladesh (BD) is registered as an
explicit country localization pack without making Bangladesh-specific rules
global defaults. Statutory tax rates are never hardcoded as unverified defaults;
tenants/operators configure effective-dated rules with Decimal precision and an
append-only audit trail.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, timezone
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from enum import Enum
from uuid import UUID, uuid4

from .errors import PlatformAccessDenied, ValidationError
from .resolution import PlatformOperatorPrincipal, PlatformPermission


class TaxCategory(str, Enum):
    VAT = "vat"
    SUPPLEMENTARY_DUTY = "supplementary_duty"
    WITHHOLDING_TAX = "withholding_tax"
    INCOME_TAX = "income_tax"


@dataclass(frozen=True, slots=True)
class CountryLocalizationPack:
    country_code: str
    country_name: str
    primary_currency: str
    supported_currencies: tuple[str, ...]
    supported_locales: tuple[str, ...]
    statutory_frameworks: tuple[str, ...]


COUNTRY_LOCALIZATION_PACKS: dict[str, CountryLocalizationPack] = {
    "BD": CountryLocalizationPack(
        country_code="BD",
        country_name="Bangladesh",
        primary_currency="BDT",
        supported_currencies=("BDT", "USD"),
        supported_locales=("bn-BD", "en-US"),
        statutory_frameworks=(
            "Value Added Tax and Supplementary Duty Act, 2012 (Act XLVII of 2012)",
            "Income Tax Act, 2023 (Act XII of 2023, effective 2023-07-01)",
            "Personal Data Protection Act, 2026 (Act 63 of 2026)",
            "Financial Reporting Act, 2015 / ICAB BAS & BFRS",
        ),
    ),
}


@dataclass(frozen=True, slots=True)
class TaxRule:
    rule_id: UUID
    tenant_id: UUID
    country_code: str
    tax_code: str
    category: TaxCategory
    rate_percent: Decimal
    effective_from: date
    effective_to: date | None
    statutory_reference: str
    active: bool = True


@dataclass(frozen=True, slots=True)
class TaxRuleChangeEvent:
    event_id: UUID
    rule_id: UUID
    tenant_id: UUID
    country_code: str
    tax_code: str
    action: str
    changed_by: str
    changed_at: datetime
    reason: str
    rate_percent: Decimal


def _coerce_decimal(value: object, field: str) -> Decimal:
    if isinstance(value, float):
        raise ValidationError(
            f"{field} must be Decimal or string (float is prohibited for monetary/tax math)"
        )
    if isinstance(value, Decimal):
        return value
    if isinstance(value, (int, str)) and not isinstance(value, bool):
        try:
            return Decimal(str(value))
        except InvalidOperation as exc:
            raise ValidationError(f"{field} must be a valid decimal") from exc
    raise ValidationError(f"{field} must be Decimal or string")


class CountryTaxRuleService:
    """Tenant- and country-scoped effective-dated tax rule registry (zero floats)."""

    def __init__(self) -> None:
        self._rules: list[TaxRule] = []
        self._audit_log: list[TaxRuleChangeEvent] = []

    @staticmethod
    def _require_operator(principal: object) -> PlatformOperatorPrincipal:
        if not isinstance(principal, PlatformOperatorPrincipal):
            raise PlatformAccessDenied("authenticated platform operator is required")
        if PlatformPermission.MANAGE_ENTITLEMENTS not in principal.permissions:
            raise PlatformAccessDenied(
                "platform operator lacks 'manage_entitlements' permission"
            )
        return principal

    def register_rule(
        self,
        principal: object,
        *,
        tenant_id: UUID,
        country_code: str,
        tax_code: str,
        category: TaxCategory | str,
        rate_percent: Decimal | str,
        effective_from: date,
        effective_to: date | None = None,
        statutory_reference: str,
        reason: str,
    ) -> TaxRule:
        operator = self._require_operator(principal)
        code = country_code.strip().upper()
        if len(code) != 2 or not code.isalpha():
            raise ValidationError("country_code must be a 2-letter ISO code")
        clean_tax_code = tax_code.strip().upper()
        if not clean_tax_code:
            raise ValidationError("tax_code is required")
        cat = TaxCategory(category)
        rate = _coerce_decimal(rate_percent, "rate_percent")
        if rate < Decimal("0") or rate > Decimal("100"):
            raise ValidationError("rate_percent must be between 0 and 100")
        if effective_to is not None and effective_to < effective_from:
            raise ValidationError("effective_to cannot precede effective_from")
        if not statutory_reference.strip() or not reason.strip():
            raise ValidationError("statutory_reference and reason are required")

        # Prevent overlapping active windows for same (tenant_id, country_code, tax_code)
        for existing in self._rules:
            if (
                existing.active
                and existing.tenant_id == tenant_id
                and existing.country_code == code
                and existing.tax_code == clean_tax_code
            ):
                ex_end = existing.effective_to or date.max
                new_end = effective_to or date.max
                if existing.effective_from <= new_end and effective_from <= ex_end:
                    raise ValidationError(
                        f"overlapping effective date window for {code}/{clean_tax_code}"
                    )

        rule = TaxRule(
            rule_id=uuid4(),
            tenant_id=tenant_id,
            country_code=code,
            tax_code=clean_tax_code,
            category=cat,
            rate_percent=rate.quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP),
            effective_from=effective_from,
            effective_to=effective_to,
            statutory_reference=statutory_reference.strip(),
            active=True,
        )
        self._rules.append(rule)
        self._audit_log.append(
            TaxRuleChangeEvent(
                event_id=uuid4(),
                rule_id=rule.rule_id,
                tenant_id=tenant_id,
                country_code=code,
                tax_code=clean_tax_code,
                action="CREATED",
                changed_by=operator.subject,
                changed_at=datetime.now(timezone.utc),
                reason=reason.strip(),
                rate_percent=rule.rate_percent,
            )
        )
        return rule

    def resolve_effective_rule(
        self,
        *,
        tenant_id: UUID,
        country_code: str,
        tax_code: str,
        on_date: date,
    ) -> TaxRule | None:
        code = country_code.strip().upper()
        clean_tax_code = tax_code.strip().upper()
        for rule in self._rules:
            if (
                rule.active
                and rule.tenant_id == tenant_id
                and rule.country_code == code
                and rule.tax_code == clean_tax_code
                and rule.effective_from <= on_date
                and (rule.effective_to is None or on_date <= rule.effective_to)
            ):
                return rule
        return None

    @staticmethod
    def compute_tax_amount(rule: TaxRule, taxable_amount: Decimal | str) -> Decimal:
        amt = _coerce_decimal(taxable_amount, "taxable_amount")
        return (amt * rule.rate_percent / Decimal("100")).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP
        )

    def list_audit_history(self, tenant_id: UUID) -> list[TaxRuleChangeEvent]:
        return [e for e in self._audit_log if e.tenant_id == tenant_id]
