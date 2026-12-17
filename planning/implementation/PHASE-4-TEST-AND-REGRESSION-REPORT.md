# Erasyntech ERP — Phase 4 Test & Regression Report

**Date:** 2026-12-04  
**Phase:** Phase 4 — Business Operations Modules

---

## 1. Consolidated Verification Results

| Suite | Environment | Command | Result |
|---|---|---|---|
| **Phase 4 Business Operations Workflows** | `.venv-tryton` (`Python 3.11.9`, `trytond 8.0.15`, `PG 18.6`) | `.venv-tryton\Scripts\python.exe -m pytest tryton_integration\tests\test_phase4_operations.py -v` | **PASS** (`6 passed`) |
| **Phase 3 Core ERP Integration & Workflows** | `.venv-tryton` (`Python 3.11.9`, `trytond 8.0.15`, `PG 18.6`) | `.venv-tryton\Scripts\python.exe -m pytest tryton_integration\tests\test_phase3_core_erp.py -v` | **PASS** (`9 passed`) |
| **Phase 1 Custom Website Foundation** | `frontend/` (`Node v26.5.0`, `Vitest 3.2.7`) | `.\node_modules\.bin\vitest.cmd run` | **PASS** (`2` files, `8 passed`) |
| **Milestones A–C Platform Control Plane** | `.venv` (`Python 3.11.9`, `PG 18.6`) | `.venv\Scripts\python.exe -m pytest platform\tests` | **PASS** (`143 passed`) |

---

## 2. Phase 4 Test Cases (`6/6`)

1. `test_phase4_operations_dependency_dag_is_cycle_free` — Verified `26`-module DAG (`timesheet` before `project`).
2. `test_sales_to_cash_workflow_and_cancellation` — Verified Sale quote/confirm/process, `stock.shipment.out` delivery, `account.invoice` posting (`200.00`), and draft cancellation.
3. `test_procure_to_pay_workflow` — Verified Purchase quote/confirm/process, `stock.shipment.in` receipt (`+5.0`), and supplier `account.invoice` posting (`150.00`).
4. `test_production_to_stock_workflow` — Verified BOM + Production order (`-6.0` Raw Steel, `+3.0` Steel Frame).
5. `test_project_timesheet_and_attendance_workflows` — Verified `project.work`, `timesheet.line` (`4h`), and `attendance.line` (`in`/`out`).
6. `test_phase4_unauthorized_user_denied_sale_create` — Verified `AccessError` for unauthorized `res.user`.
