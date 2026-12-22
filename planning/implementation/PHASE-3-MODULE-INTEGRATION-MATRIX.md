# Erasyntech ERP — Phase 3 Module Integration Matrix

**Date:** 2026-12-04  
**Tryton Baseline:** `8.0.15` (Python `3.11.9`, PostgreSQL `18.6`)

| MOD-ID | Canonical Module Identity | Native Tryton Module(s) | Exact Version | Mapping Confidence | Dependency Evidence | Activation Status | Implemented / Verified Workflows | Test Result | Known Limitations / Blockers |
|---|---|---|---|---|---|---|---|---|---|
| **MOD-18** | User, Role & Permission Management | `ir`, `res`, `user_role` | `trytond==8.0.15`, `trytond_user_role==8.0.3` | `VERIFIED` (framework + add-on) | [TRYTON-DEPENDS-VERIFIED.md](file:///d:/Erasyntech-ERP/planning/implementation/TRYTON-DEPENDS-VERIFIED.md) | Activated in `erp_dev_tryton_core` | `res.user`, `res.role`, `ir.model.access` enforcement | `PASSED` | Tryton models without `ir.model.access` are default-open (`SEC-GAP-02`); `OQ-013` pending |
| *(Prereq)* | Country, Currency, Party, Company | `country`, `currency`, `party`, `company` | `8.0.0`, `8.0.0`, `8.0.5`, `8.0.1` | `VERIFIED` (Core Prereq) | `tryton.cfg` SHA-256 verified | Activated in `erp_dev_tryton_core` | Multi-company, party addresses, employee linkage | `PASSED` | `company` is intra-tenant only, not tenant isolation (`ADR-002`) |
| **MOD-05** | Product & Service Management | `product` | `trytond_product==8.0.2` | `VERIFIED` | `depends = company, ir, res` | Activated in `erp_dev_tryton_core` | Templates, variants, categories, UOM conversion (`kg -> g`) | `PASSED` | Advanced price lists / kits deferred to later phases |
| **MOD-01** | Accounting & Finance | `bank`, `account`, `account_product`, `account_payment`, `account_invoice`, `account_invoice_stock` | `8.0.0`, `8.0.6`, `8.0.1`, `8.0.2`, `8.0.2`, `8.0.0` | `VERIFIED` | `tryton.cfg` SHA-256 verified | Activated in `erp_dev_tryton_core` | Fiscal year, periods, `ir.sequence.strict`, CoA, journals, balanced move post, unbalanced move rejection | `PASSED` | Jurisdiction-specific tax packs deferred (`OQ-019`, `AGENTS.md` §7) |
| **MOD-04** | Inventory & Warehouse Management | `stock`, `stock_lot`, `account_stock_continental` | `8.0.6`, `8.0.3`, `8.0.0` | `VERIFIED` | `tryton.cfg` SHA-256 verified (`GAP-009` compliant) | Activated in `erp_dev_tryton_core` | Warehouses, locations, `stock.lot`, `stock.move`, `products_by_location`, `stock.inventory` adjustment | `PASSED` | Advanced WMS / forecasting deferred; `stock_account` refuted |

### Explicitly Excluded from Phase 3 (Preserved)
- **Phase 4 Operations:** `sale` (`MOD-02`), `purchase` (`MOD-03`), `production` (`MOD-13`), `project` (`MOD-11`), `timesheet` (`MOD-12`), `attendance` (`MOD-08` — remains `INFERRED`).
- **Blocked / Research Only:** `MOD-09` Payroll (`BLOCKED`), Healthcare (`RESEARCH_ONLY / BLOCKED`).
- **Custom SaaS / No Mapping:** `MOD-07`, `MOD-14`, `MOD-15`, `MOD-16`, `MOD-17`, `MOD-19`, `MOD-20`.
