# OQ-019 — Bangladesh Statutory Compliance Requirements Matrix

**Date:** 2026-12-04  
**Scope:** Bangladesh (`BD`) Initial Launch Market

---

| Domain | Official Legal Reference | Effective / Enactment Date | Platform Capability & Status |
|---|---|---|---|
| **VAT & Supplementary Duty** | Value Added Tax and Supplementary Duty Act, 2012 (Act XLVII of 2012; Rules 2016) | Active (2012 Act / 2019 rollout) | Configurable effective-dated `VAT` / `SUPPLEMENTARY_DUTY` rules (`CountryTaxRuleService` + Tryton `account.tax`) |
| **VAT Tax Invoice & Return** | Rule 40(1) — **Mushak 6.3** Tax Invoice; **Mushak 9.1** Monthly Return | Active | Gap: Custom Mushak 6.3 / 9.1 report templates require NBR format verification before Phase 8 |
| **Income Tax & Withholding (TDS)** | Income Tax Act, 2023 (Act XII of 2023) & NBR TDS Rules / Finance Act SROs | **2023-07-01** | Configurable `WITHHOLDING_TAX` / `INCOME_TAX` rules (`Decimal` precision); SRO-specific rate tables configured per tenant/effective date |
| **Accounting Standards** | Financial Reporting Act, 2015 / ICAB BAS & BFRS (IFRS-converged) | Active | Tryton double-entry `account.move` (`Decimal`); statutory FS presentation requires qualified CA review |
| **Data Protection** | Personal Data Protection Act, 2026 (Act 63 of 2026, repealing Ordinance 61 of 2025) | Core retroactive **2025-11-06**; enacted **2026-04-10** | Technical controls in place; legal DPO/breach/DSAR workflows require legal review |
| **Audit Retention Reconciliation** | Approved **OQ-015** (`7 years` audit, `90 days` operational) + `D-10` | Approved 2026-12-04 | Preserved without silent change; statutory tax/audit retention reconciled with 7-year window |
