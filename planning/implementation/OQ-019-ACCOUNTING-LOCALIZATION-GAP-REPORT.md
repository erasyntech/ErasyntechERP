# OQ-019 — Accounting & Localization Gap Report

**Date:** 2026-12-04

---

## 1. Identified Gaps Requiring Qualified Accounting / Legal Review

1. **Mushak 6.3 & Mushak 9.1 Reporting Templates:** Native Tryton `account.invoice` computes taxes accurately in `Decimal`, but NBR-prescribed Mushak 6.3 Tax Invoice and Mushak 9.1 monthly VAT return layouts are not yet implemented.
2. **VDS (VAT Deducted at Source) & TDS Certificate (Challan) Workflows:** Requires qualified Bangladesh CA/NBR review of withholding trigger points (invoice vs payment) before automating Mushak 6.6 / TDS challan outputs.
3. **BAS / BFRS Statutory Financial Statements:** Tryton `account.move` enforces double-entry balance and `BDT`/`USD` `Decimal` precision, while Bangladesh Schedule XI / Financial Reporting Act 2015 statement mappings require CA sign-off.
4. **PDPA 2026 Cross-Border & DSAR Procedures:** Dependent on `OQ-020` (residency) and legal review of DSAR erasure vs `D-10` immutable audit retention.
