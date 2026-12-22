# OQ-019 — VAT/SD and Income-Tax Verification Report

**Date:** 2026-12-04

---

## 1. Verified Statutory Structure

1. **VAT & Supplementary Duty Act, 2012:**
   - Standard VAT rate is **15%** under **Section 15(3)**; First Schedule covers exemptions and Second Schedule covers reduced/truncated rates (e.g., 5%, 7.5%, 10% for specific sectors) and Supplementary Duty (SD).
   - **Mushak 6.3** (Rule 40(1)) is the mandatory Tax Invoice requiring supplier/buyer BIN, sequential numbering, taxable value, SD, and VAT for Input Tax Credit and VDS compliance.
2. **Income Tax Act, 2023 (effective July 1, 2023):**
   - Governs corporate income tax and Tax Deducted at Source (TDS / Withholding Tax), with sector rates updated via NBR TDS Rules and annual Finance Act SROs.

## 2. Platform Implementation

- Native Tryton `account.tax` (`Decimal` rates, invoice tax calculation) is preserved without duplicating accounting logic.
- `CountryTaxRuleService` enforces effective-dated, non-overlapping rules with `Decimal` arithmetic (`ROUND_HALF_UP`), rejecting `float` inputs and recording append-only `TaxRuleChangeEvent` history.
- **Unresolved Blocker:** Exact tenant-specific reduced VAT/SD schedules, VDS withholding certificates, and Mushak 6.3 / 9.1 NBR XML/PDF formats require qualified Bangladesh tax-advisor verification before commercial launch.
