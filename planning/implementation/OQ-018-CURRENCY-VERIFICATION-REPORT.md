# OQ-018 — Currency Configuration and Verification Report

**Date:** 2026-12-04  
**Tryton Database:** `erp_dev_tryton_core` (`Tryton 8.0.15`, `PostgreSQL 18.6`)  
**Verification Test:** [`tryton_integration/tests/test_oq018_localization_and_currency.py`](file:///d:/Erasyntech-ERP/tryton_integration/tests/test_oq018_localization_and_currency.py)

---

## 1. Configured Currencies

| Code | Name | Symbol | Digits | Rounding (`Decimal`) | Numeric Code |
|---|---|---|---:|---:|---|
| `BDT` | Bangladeshi Taka | `৳` | `2` | `0.01` | `050` |
| `USD` | US Dollar | `$` | `2` | `0.01` | `840` |

## 2. Multi-Currency & Precision Verification

- **No Float Arithmetic:** All Tryton monetary calculations use `decimal.Decimal` (`Decimal('0.01')` rounding).
- **Exchange-Rate Conversion:** Verified native `currency.currency.compute(USD, Decimal("100.00"), BDT)` at `1 USD = 120.000000 BDT` returns exact `Decimal("12000.00")`.
- **Multi-Currency Accounting Retention:** Verified `account.move` lines retain `second_currency` (`USD`), `amount_second_currency` (`Decimal("100.00")`), transaction `date`, and company base-currency `debit`/`credit` (`Decimal("12000.00")`). Changing UI language (`en-US` ↔ `bn-BD`) is purely presentation-layer and never alters stored Tryton financial values.
- **Unresolved Policy Note:** Automated external FX rate feed ingestion and Bangladesh statutory tax/VAT rules (`OQ-019`) remain outside OQ-018 scope.
