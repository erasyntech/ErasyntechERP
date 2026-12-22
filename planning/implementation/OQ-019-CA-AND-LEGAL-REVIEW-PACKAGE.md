# OQ-019 — Bangladesh Statutory CA & Legal Review Package

**Date:** 2026-12-05  
**Status:** **`OPEN — AWAITING QUALIFIED BANGLADESH CA & LEGAL SIGN-OFF`**

---

## 1. Technical Baseline Audited
- Technical Bangladesh localization pack exists (`COUNTRY_LOCALIZATION_PACKS["BD"]`, `CountryTaxRuleService`, Tryton `BD` country/`account.tax`, and `OQ-019-PDPA-2026-DATA-PROTECTION-ASSESSMENT.md`).
- Automated tests pass for `en-US`/`bn-BD` and `BDT`/`USD` `Decimal` precision (`localization.test.tsx`, `test_oq018_localization_and_currency.py`, `test_oq019_tryton_bd_tax.py`).

## 2. Structured CA Review Package (External Chartered Accountant Required)
| Area | Technical Readiness | Statutory Verification Required from Bangladesh CA |
|---|---|---|
| **Mushak 6.3 (Tax Invoice)** | Bilingual layout designed; not certified by CA | Verify mandatory NBR fields, BIN/TIN formatting, sequential numbering (`ir.sequence.strict`), and credit/debit note linkage (`Mushak 6.7`/`6.8`). |
| **Mushak 9.1 (VAT Return)** | Account/tax aggregation foundation | Verify NBR VAT return schedule mapping, standard vs reduced/exempt rates, and Supplementary Duty (SD) handling. |
| **VDS & TDS Withholding** | Tax rule foundation | Verify statutory VAT Deduction at Source (VDS) and Tax Deduction at Source (TDS) withholding certificates and treasury challan reconciliation. |
| **BAS / BFRS Accounting** | Tryton `account` Chart of Accounts | Verify Bangladesh Accounting Standards / BFRS financial statement presentation, fiscal year (`July–June` option), and audit trail compliance. |

## 3. Structured Legal Review Checklist (Bangladesh Counsel Required)
- [ ] **PDPA 2026 Personal Data Obligations**: Confirm lawful basis, consent/notice (`bn-BD` + `en-US`), Data Subject Access/Deletion Requests (DSAR), and Data Protection Officer (DPO) designation.
- [ ] **Data Retention (`OQ-015`)**: Confirm 7-year (`2555-day`) financial/audit retention and 90-day operational retention align with Bangladesh NBR and PDPA 2026 rules.
- [ ] **Cross-Border Transfer (`OQ-020`)**: Confirm legal adequacy/safeguards for hosting primary data in `ap-southeast-1` (Singapore) and DR in `ap-south-1` (Mumbai).

## 4. Unresolved Statutory Interpretations
- Exact NBR electronic invoice/Mushak-6.3 archival retention period vs PDPA 2026 erasure rights.
- Cross-border transfer mechanism under PDPA 2026 for multi-tenant SaaS backups.
- **Final Rule**: `OQ-019` remains **`OPEN`** until signed CA and legal compliance records are filed.
