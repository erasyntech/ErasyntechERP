# Erasyntech ERP — Tryton Integration & API Architecture

**Document Status:** Planning Deliverable — Phase 5  
**Date:** 2026-12-04  
**Version Baseline:** Provisional (`OQ-007` and `ADR-003` pending)

---

## 1. Integration Strategy Overview

The **Erasyntech Application Backend (Layer B)** acts as a strict **Backend-for-Frontend (BFF) & API Gateway** between the Custom Website (Layer A) and the Tryton ERP Engine (Layer C).

- **Tryton is the authoritative ERP engine:** All accounting rules, stock move state machines, sequences, tax calculations, and 5-level access controls execute inside `trytond`. The backend **must not** duplicate Tryton business logic.
- **No direct browser-to-Tryton or browser-to-PostgreSQL access:** The browser only communicates with `/api/v1/*` on the Erasyntech Backend.

---

## 2. Tryton Communication Mechanisms Evaluated

| Mechanism | Availability | Capabilities | Limitations / SaaS Gaps | Recommended Role |
|---|---|---|---|---|
| **Tryton JSON-RPC (`<db>/rpc/`)** | All Tryton versions (8.0 LTS & 8.2) | Full `Model` CRUD (`search`, `search_read`, `read`, `create`, `write`, `delete`), `@RPC` methods, `Wizard` execution, `ir.action.report` generation, `common.db.login/logout`, `ModelAccessProxy` (8.2) | No multi-tenant routing, no entitlement check, no REST pagination conventions | **Primary adapter protocol** for full ERP model, wizard, and workflow parity |
| **Tryton REST API + `tryton-naiad`** | Tryton 8.0+ | `client.store/search/action/report`, `NAIAD_KEY` API keys, HTTP semantics | Exact exhaustive REST schema not guaranteed for all custom/wizard flows; no tenant routing | **Secondary / selective** for standard CRUD or external API-key integrations once `OQ-007` is pinned |
| **Direct `trytond` Python Pool (`Transaction`)** | In-process only | Highest performance, direct ORM | Requires embedding `trytond` in the same Python process; couples BFF lifecycle to `trytond` | **Not recommended for BFF**; use only inside `trytond` modules or `trytond-worker` tasks |

**Recommendation:** Build a typed **`TrytonRpcAdapter`** in the Erasyntech Python Backend (using JSON-RPC over internal TLS/localhost to `trytond` `<db>/rpc/`), with an abstraction interface so REST (`tryton-naiad`) can be used where appropriate in Tryton 8.0+.

---

## 3. Backend Adapter Responsibilities

1. **7-Step Request Validation Chain (Fail-Closed):**
   1. Validate authenticated user session / JWT.
   2. Resolve **active tenant** server-side via `TenantResolver` (Control DB; never trust client-provided `tenant_id`).
   3. Validate **active company** (`company.company`) against the user's allowed companies in that tenant DB.
   4. Verify **module entitlement** via `EntitlementService.evaluate()` (Control DB).
   5. Verify **user permissions** (Erasyntech role + Tryton `res.user` session).
   6. Validate request payload schema (Pydantic v2).
   7. Execute Tryton RPC/REST call using the **user's scoped Tryton session** (so Tryton's 5-level AC + record rules also enforce least privilege).
2. **Data Serialization:** Convert Tryton `Decimal` (monetary/quantities), `datetime` (UTC), `date`, `Many2One` `(id, rec_name)`, and `Reference` fields into clean JSON DTOs.
3. **Workflow & Wizard Orchestration:** Expose explicit domain action endpoints (e.g., `POST /api/v1/sales/orders/{id}/confirm`) that invoke Tryton `@ModelView.button` methods or `Wizard` state transitions atomically.
4. **Error Handling:** Map Tryton `UserError`, `UserWarning`, `AccessError`, `ConcurrencyException`, and `LoginException` into structured RFC 7807 / standard JSON error envelopes (`400`, `403`, `409`, `422`, `429`) without leaking stack traces or DB details.
5. **Pagination & Search:** Translate REST query params (`page`, `page_size`, `sort`, `q`, `filters`) into Tryton `domain` lists, `offset`, `limit`, `order`, and `search_count`.
6. **Transactions & Idempotency:** Rely on Tryton's per-RPC-call PostgreSQL transaction; enforce `Idempotency-Key` headers on mutating endpoints (`POST` create/confirm/post).
7. **File & Document Operations:** Stream `ir.action.report` PDFs and `ir.attachment` binaries through the backend with content-type validation and size limits.
8. **Background Tasks (`ir.queue` / `ir.cron`):** Enforce **TB-02 mitigation** — any task enqueued to `ir.queue` must carry signed `tenant_id`, `company_id`, and `user_id` context and re-apply `_check_access` before executing.

---

## 4. Domain API Contracts (`/api/v1`)

All endpoints require HTTPS, valid session/token, server-resolved tenant context, and `X-Company-Id` (validated against user's permitted companies).

| Domain | Endpoints (Representative Contract) | Tryton Backing Models / Actions |
|---|---|---|
| **Auth & Context** | `POST /api/v1/auth/login`, `POST /api/v1/auth/logout`, `GET /api/v1/auth/me`, `POST /api/v1/context/company` | Control DB `TenantResolver` + Tryton `common.db.login/logout` + `res.user` |
| **Dashboard** | `GET /api/v1/dashboard/summary` | Aggregated `search_count` / `read` across `account`, `sale`, `purchase`, `stock`, `production` (entitlement-filtered) |
| **Foundation** | `GET/POST /api/v1/parties`, `GET/POST/PATCH /api/v1/products`, `GET /api/v1/uoms`, `GET /api/v1/currencies` | `party.party`, `product.template`, `product.product`, `product.uom`, `currency.currency` |
| **Accounting (`MOD-01`, `MOD-10`)** | `GET /api/v1/accounting/accounts`, `GET/POST /api/v1/accounting/moves`, `POST /api/v1/accounting/moves/{id}/post`, `GET/POST /api/v1/accounting/invoices`, `POST /api/v1/accounting/invoices/{id}/post`, `GET /api/v1/accounting/invoices/{id}/pdf`, `GET/POST /api/v1/accounting/payments`, `GET /api/v1/accounting/reports/{type}`, `GET/POST /api/v1/accounting/assets` | `account.account`, `account.move`, `account.invoice`, `account.payment`, `ir.action.report`, `account.asset` |
| **Sales (`MOD-02`, `MOD-06`)** | `GET/POST/PATCH /api/v1/sales/orders`, `POST /api/v1/sales/orders/{id}/quote`, `POST /api/v1/sales/orders/{id}/confirm`, `POST /api/v1/sales/orders/{id}/cancel`, `GET /api/v1/sales/orders/{id}/shipments` | `sale.sale` (`quote`, `confirm`, `process`, `cancel`), `stock.shipment.out` |
| **Purchase (`MOD-03`)** | `GET/POST/PATCH /api/v1/purchases/orders`, `POST /api/v1/purchases/orders/{id}/quote`, `POST /api/v1/purchases/orders/{id}/confirm`, `GET /api/v1/purchases/orders/{id}/receipts` | `purchase.purchase` (`quote`, `confirm`, `process`, `cancel`), `stock.shipment.in` |
| **Inventory (`MOD-04`)** | `GET /api/v1/inventory/locations`, `GET /api/v1/inventory/balances`, `GET /api/v1/inventory/moves`, `GET/POST /api/v1/inventory/shipments/{type}`, `POST /api/v1/inventory/shipments/{id}/assign`, `POST /api/v1/inventory/shipments/{id}/done`, `GET/POST /api/v1/inventory/adjustments` | `stock.location`, `stock.move`, `stock.shipment.in/out/internal`, `stock.inventory`, `stock.lot` |
| **Manufacturing (`MOD-13`)** | `GET/POST /api/v1/manufacturing/boms`, `GET/POST /api/v1/manufacturing/orders`, `POST /api/v1/manufacturing/orders/{id}/assign`, `POST /api/v1/manufacturing/orders/{id}/run`, `POST /api/v1/manufacturing/orders/{id}/done` | `production.bom`, `production` (`wait`, `assign`, `run`, `done`, `cancel`) |
| **Projects (`MOD-11`, `MOD-12`)** | `GET/POST /api/v1/projects`, `GET/POST /api/v1/projects/{id}/tasks`, `GET/POST /api/v1/timesheets/lines` | `project.work`, `timesheet.line` |
