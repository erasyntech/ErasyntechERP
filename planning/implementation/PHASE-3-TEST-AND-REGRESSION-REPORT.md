# Erasyntech ERP — Phase 3 Test & Regression Report

**Date:** 2026-12-04  
**Phase:** Phase 3 — Core ERP Modules Integration

---

## 1. Consolidated Test Results

| Suite | Environment | Command | Result |
|---|---|---|---|
| **Phase 3 Core ERP Integration & Workflows** | `.venv-tryton` (`Python 3.11.9`, `trytond 8.0.15`, `PG 18.6`) | `.venv-tryton\Scripts\python.exe -m pytest tryton_integration\tests\test_phase3_core_erp.py -v` | **PASS** (`9 passed` in `2.78s`) |
| **Platform Control Plane & Provisioning (Milestones A–C)** | `.venv` (`Python 3.11.9`, `PG 18.6`) | `.venv\Scripts\python.exe -m pytest platform\tests` | **PASS** (`143 passed`) |
| **Phase 1 Custom Website Foundation** | `frontend/` (`Node v26.5.0`, `Vitest 3.2.7`) | `.\node_modules\.bin\vitest.cmd run` | **PASS** (`2` files, `8 passed`) |

---

## 2. Phase 3 Test Cases Verified (`9/9`)

1. `test_phase3_core_dependency_dag_is_cycle_free` — Verified topological order of `17` core modules.
2. `test_dependency_gate_fails_closed_on_missing_dependency` — Verified `DependencyGateError` on missing dependency.
3. `test_dependency_gate_fails_closed_on_incompatible_version` — Verified `DependencyGateError` on version mismatch (`8.2` vs `8.0.15`).
4. `test_entitlement_gate_fails_closed_when_denied` — Verified `DependencyGateError` when entitlement is denied.
5. `test_system_user_access_control_enforced` — Verified `res.role` creation and `AccessError` enforcement on `account.account.type`.
6. `test_company_and_party_multicompany_isolation` — Verified `country`, `currency`, `party`, multi-company, and `company.employee`.
7. `test_product_and_uom_conversion` — Verified `product.template`, `product.product`, and `Uom.compute_qty` (`2.5 kg == 2500.0 g`).
8. `test_accounting_balanced_move_and_unbalanced_rejection` — Verified `bank`, `account.fiscalyear`, balanced `account.move` posting, and unbalanced `UserError` rejection.
9. `test_inventory_warehouse_move_lot_and_adjustment` — Verified `stock.location`, `stock.lot`, `stock.move` receipt (`10.0`), and `stock.inventory` adjustment (`8.0`).
