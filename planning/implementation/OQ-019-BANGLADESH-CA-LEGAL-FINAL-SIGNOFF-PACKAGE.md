# OQ-019 — Bangladesh CA & Legal Final Sign-Off Package

**Date:** 2026-12-05  
**Canonical Prior Reference:** `planning/implementation/OQ-019-CA-AND-LEGAL-REVIEW-PACKAGE.md`  
**Status:**
- **Technical localization/tax/retention code implemented & locally tested:** YES (`platform/tests/test_oq019_bangladesh_localization.py`, `platform/tests/test_retention_policy.py`)
- **External Bangladesh CA sign-off:** **OPEN** (not obtained)
- **External Bangladesh Legal Counsel sign-off:** **OPEN** (not obtained)
- **Governance Rule:** No statutory, tax, accounting, or privacy compliance is claimed without qualified external sign-off.

---

## 1. Chartered Accountant (CA) Review Scope

| Topic | Verified Technical Behavior | Legal / Statutory Question | Required ERP Evidence | Config Dependency |
|---|---|---|---|---|
| **Bangladesh VAT & Mushak 6.3** | `localization.py` models Bangladesh tax/currency rules (`BDT`) without hardcoding tenant rates | Does Mushak 6.3 tax invoice format, BIN/TIN fields, and sequential numbering satisfy current NBR VAT & SD Act rules? | Sample Mushak 6.3 invoice output + `ir.sequence` gapless numbering | Tenant-level NBR BIN/TIN & tax configuration |
| **Mushak 9.1 Return Data** | Accounting/invoice models track tax lines by rate and period | Do aggregated VAT input/output/credit schedules match NBR Mushak 9.1 return categories? | Trial balance + VAT ledger export per tax period | Chart of Accounts + tax code mapping |
| **VDS / TDS Withholding** | Configurable tax/withholding rule hooks | Are VDS (VAT Deduction at Source) and TDS (Income Tax) rates, certificates, and deposit timelines legally accurate? | Withholding ledger + certificate export | Statutory rate tables (non-hardcoded) |
| **BAS / BFRS & Corporate Controls** | Tryton double-entry `account.move` enforces balanced moves (`test_accounting_balanced_move_and_unbalanced_rejection`) | Do fiscal year lock, period close, and immutable posted moves satisfy BAS/BFRS and Companies Act audit controls? | Period lock + `ir.model.log` audit trail | Fiscal year & journal configuration |
| **Record Retention** | `platform/erasyntech_control/retention.py` (`test_retention_policy.py`) models statutory retention schedules | Do retention durations (e.g., 6–10 years for tax/financial records) satisfy NBR VAT/Income Tax record-keeping mandates? | Retention policy table & legal hold behavior | Tenant retention policy config |

---

## 2. Legal Counsel Review Scope (Data Protection, PDPA 2026 & Cross-Border)

| Topic | Verified Technical Behavior | Unresolved Legal Interpretation | Required Evidence |
|---|---|---|---|
| **PDPA 2026 Legal Status** | Project governance docs reference "PDPA 2026" | Confirm current enacted/gazetted statutory status in Bangladesh, effective dates, and applicability to B2B SaaS ERP | Legal opinion memo citing operative statute/rules |
| **Cross-Border Transfer & Residency** | Primary AWS Singapore (`ap-southeast-1`), DR AWS Mumbai (`ap-south-1`) (`OQ-020`) | Is storing/replicating Bangladesh customer/employee PII in Singapore & India legally permitted, and under what transfer mechanism/consent? | Cross-border transfer legal sign-off |
| **Data-Subject Rights & Legal Preservation** | Database-per-customer isolation (`ADR-001`), audit logging (`emit_audit_event`) | Define lawful retention vs erasure precedence (statutory tax retention vs data-subject deletion) and breach notification timelines | Legal SLA & incident response schedule |

---

## 3. External Professional Sign-Off Block (Must Remain Blank Until Executed)

- **Bangladesh Chartered Accountant Name / Firm / ICAB Reg:** `____________________`
- **CA Review Verdict & Date:** `____________________`
- **Bangladesh Legal Counsel Name / Firm / Bar Reg:** `____________________`
- **Legal Review Verdict & Date:** `____________________`
