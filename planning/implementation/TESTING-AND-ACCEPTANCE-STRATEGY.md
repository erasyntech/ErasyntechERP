# Erasyntech ERP — Testing & Acceptance Strategy

**Document Status:** Planning Deliverable — Phase 7  
**Date:** 2026-12-04  
**Baseline Preserved:** `142 passed, 0 failed, 0 skipped` in `platform/tests` (Control Plane & Provisioning on PostgreSQL 18.6).

---

## 1. Multi-Layer Test Pyramid

| Test Layer | Scope & Tooling | Target |
|---|---|---|
| **1. Control Plane & Provisioning** *(Existing)* | `pytest` + PostgreSQL 18.6 (`platform/tests/`) | Preserved `142+` tests for migrations, repositories, entitlements, `SecretStore`, provisioning |
| **2. Tryton Module Unit & Workflow Tests** | `trytond.tests.test_tryton` / `proteus` | Model constraints, `_sql_constraints`, `on_change`, state machines (`draft` → `done`), `ir.model.access` |
| **3. Database & Schema Integrity Tests** | PostgreSQL integration tests | Foreign keys, `UNIQUE` constraints, `Decimal` precision, UTC timestamps, migration idempotency |
| **4. Backend API Contract Tests** | `pytest` + `httpx` / `TestClient` + OpenAPI schema validation | DTO serialization, RFC 7807 error mapping, pagination, `Idempotency-Key` behavior |
| **5. Authorization & Tenant Isolation Tests** | Adversarial `pytest` security suite | Cross-tenant ID tampering (`403`/invisible), unentitled module access (`403`), company-A vs company-B isolation, `ir.queue` user-context enforcement |
| **6. Frontend Component & Integration Tests** | Vitest + React Testing Library + MSW | Form validation (Zod), table filtering/pagination, role-based nav hiding, accessibility (axe-core) |
| **7. End-to-End (E2E) Browser Tests** | Playwright against full BFF + `trytond` + PG stack | Full user journeys from login → ERP workflow → PDF report verification |
| **8. Regression & Upgrade Tests** | Automated CI suite on every PR and Tryton patch | Zero regressions across Milestones A–C and all activated ERP stages |

---

## 2. Cross-Module End-to-End Business Scenarios

> **Rule:** Scenarios below are gated on activating the corresponding verified native Tryton modules.

### Scenario 1: Purchase-to-Stock (`MOD-03` + `MOD-04` + `MOD-01`)
1. Create/select Supplier (`party.party`) and Product (`product.product`).
2. Create Purchase Order (`purchase.purchase`), quote, and confirm.
3. Verify incoming shipment (`stock.shipment.in`) is generated; receive goods (`done`).
4. Verify warehouse stock balance increases (`stock.move` state = `done`).
5. Verify Supplier Invoice (`account.invoice` `type='in'`) is generated, posted, and creates balanced `account.move` (Payable credit / Expense or Stock Interim debit).

### Scenario 2: Order-to-Cash (`MOD-02` + `MOD-04` + `MOD-01`)
1. Create/select Customer (`party.party`) with receivable account and payment term.
2. Create Quotation (`sale.sale`), confirm Sale Order.
3. Verify outgoing shipment (`stock.shipment.out`) is generated; assign and mark `done`.
4. Verify stock balance decreases.
5. Verify Customer Invoice (`account.invoice` `type='out'`) is posted, Payment (`account.payment`) is recorded, and Receivable line is reconciled.

### Scenario 3: Manufacturing-to-Inventory (`MOD-13` + `MOD-04` + `MOD-05`)
1. Define BOM (`production.bom`) with raw material inputs and finished product output.
2. Create Production Order (`production`), `wait` → `assign` raw materials → `run` → `done`.
3. Verify raw material `stock.move`s are consumed from storage to production location and finished product `stock.move` is added to warehouse storage.

### Scenario 4: Financial Integrity (`MOD-01`)
1. Post customer and supplier invoices and manual journal entries (`account.move`).
2. Verify every posted `account.move` satisfies $\sum \text{debit} = \sum \text{credit}$ in company currency.
3. Execute partial and full payments, reconcile move lines, and verify General Ledger, Trial Balance, Balance Sheet, and Income Statement totals match underlying move lines.

---

## 3. Data Integrity & Accounting Correctness Acceptance Criteria

- **Zero Unbalanced Moves:** No posted `account.move` may have non-zero net debit/credit imbalance.
- **Strict Decimal Arithmetic:** All monetary and quantity calculations use `decimal.Decimal` (no binary floating-point rounding drift).
- **Idempotent State Transitions:** Re-submitting a confirm/post/receive action with the same `Idempotency-Key` or on an already-transitioned record must not duplicate stock moves or accounting entries.
- **Tenant & Company Isolation:** 0 cross-tenant or cross-company data leaks under adversarial API tests.
