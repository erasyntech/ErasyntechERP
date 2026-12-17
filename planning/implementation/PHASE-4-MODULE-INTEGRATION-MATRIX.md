# Erasyntech ERP — Phase 4 Module Integration Matrix

**Date:** 2026-12-04  
**Tryton Baseline:** `8.0.15` (Python `3.11.9`, PostgreSQL `18.6`)

| MOD-ID | Canonical Identity | Native Tryton Module | Exact Version | Mapping Confidence | Dependency Evidence | Activation Status | Verified Workflows | Accounting / Stock Integration | Security & Regression | Known Limitations / Blockers |
|---|---|---|---|---|---|---|---|---|---|---|
| **MOD-02** | Sales Management | `sale` | `trytond_sale==8.0.5` | `VERIFIED` | `tryton.cfg` SHA-256 `294d2ca6...` | Activated in `erp_dev_tryton_core` | Quotation, confirm, process, cancel | `stock.shipment.out` + `account.invoice` (`200.00` posted) | `AccessError` verified for non-sales user (`PASSED`) | CRM pipeline beyond `party`+`sale` is Custom SaaS |
| **MOD-03** | Purchase & Procurement | `purchase` | `trytond_purchase==8.0.3` | `VERIFIED` | `tryton.cfg` SHA-256 `b47a4aec...` | Activated in `erp_dev_tryton_core` | Quotation, confirm, process, receipt | `stock.shipment.in` (`+5.0` stock) + supplier `account.invoice` (`150.00` posted) | `PASSED` | `purchase_request` not activated in Phase 4 |
| **MOD-13** | Manufacturing & Production | `production`, `production_routing`, `production_work` | `8.0.4`, `8.0.0`, `8.0.0` | `VERIFIED` | `tryton.cfg` SHA-256 verified | Activated in `erp_dev_tryton_core` | BOM, production order (`wait/assign/run/do`) | Raw Steel `10.0 → 4.0`; Steel Frame `0.0 → 3.0` | `PASSED` | Costing/workcenter routing UI deferred to Phase 5 |
| **MOD-12** | Timesheet Management | `timesheet` (+ `company_work_time`) | `8.0.0`, `8.0.0` | `VERIFIED` | `tryton.cfg` SHA-256 `a0aaa297...` | Activated before `project` per DAG | `timesheet.work` + `timesheet.line` (`4h`) | Links to `company.employee` & `project.work` | `PASSED` | No payroll calculations (`MOD-09` `BLOCKED`) |
| **MOD-11** | Project & Task Management | `project` | `trytond_project==8.0.4` | `VERIFIED` | `tryton.cfg` SHA-256 `da1ee342...` | Activated after `timesheet` per DAG | `project.work` (`project` + `task`) | Auto-creates `timesheet.work` for tasks | `PASSED` | Portfolio/resource planning not claimed |
| **MOD-08** | Employee Attendance & Leave | `attendance` | `trytond_attendance==8.0.0` | **`INFERRED`** *(Preserved)* | `tryton.cfg` SHA-256 `2d072956...` | Activated in `erp_dev_tryton_core` | `attendance.line` (`in` / `out` timestamps) | Employee-scoped (`company.employee`) | `PASSED` | Native module covers arrive/leave only; Leave Management is Custom SaaS |

### Exclusions Preserved
- **MOD-09 Payroll:** `BLOCKED`.
- **Healthcare:** `RESEARCH_ONLY / BLOCKED`.
