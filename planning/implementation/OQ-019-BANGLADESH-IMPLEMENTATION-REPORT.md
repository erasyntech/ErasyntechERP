# OQ-019 — Bangladesh (`BD`) Initial Launch Market Implementation Report

**Date:** 2026-12-04  
**Decision:** `OQ-019` Option A (Approved by Project Owner)  
**Status:** **`IMPLEMENTED & VERIFIED (TECHNICAL FOUNDATION); STATUTORY SIGN-OFF PENDING`**  
**Phase 8:** **NOT AUTHORIZED**

---

## 1. Multi-Country & Localization Architecture

- Implemented [`platform/erasyntech_control/localization.py`](file:///d:/Erasyntech-ERP/platform/erasyntech_control/localization.py):
  - `COUNTRY_LOCALIZATION_PACKS["BD"]`: Country `BD` (`Bangladesh`), primary currency `BDT`, additional currency `USD`, locales `("bn-BD", "en-US")`.
  - **No Global Bangladesh Default:** `CountryTaxRuleService` scopes every tax rule by `(tenant_id, country_code, tax_code)` so non-BD tenants never inherit Bangladesh rules.
  - **Effective-Dated Rules & Append-Only Audit:** Supports `effective_from`/`effective_to` non-overlapping windows, strict `Decimal` math (rejecting `float`), `ROUND_HALF_UP` quantization, and `TaxRuleChangeEvent` audit history.
- Verified Tryton `8.0.15` `country.country` (`BD` — `Bangladesh`) and native `account.tax` (`Decimal` percentage rates) in [`test_oq019_tryton_bd_tax.py`](file:///d:/Erasyntech-ERP/tryton_integration/tests/test_oq019_tryton_bd_tax.py).

## 2. Explicit Scope & Compliance Boundaries

- No unverified statutory tax rates are hardcoded as global defaults.
- Legal/tax compliance and BAS/BFRS financial-statement certification require qualified Bangladesh CA/legal sign-off prior to commercial launch.
- Hosting/data residency remains reserved for `OQ-020`.
