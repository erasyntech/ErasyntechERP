# Erasyntech ERP — Native Tryton Modules First, Custom Website Second: Master Development Roadmap

**Document Status:** Planning Deliverable — Pre-Milestone D  
**Date:** 2026-12-04  
**Repository:** `D:\Erasyntech-ERP`  
**Approved UI Decision:** **Option A — Custom Erasyntech Website** (Approved by Project Owner; standard `tryton-sao` will NOT be the primary end-user interface)  
**Overall Readiness Verdict:** **`BLOCKED_BY_UNRESOLVED_DECISIONS`** *(Planning is complete and ready for Project Owner review; implementation of Milestones D–F cannot start until `OQ-007`, `ADR-003`, `GAP-001`, and related governance gates are approved.)*

---

## 1. Executive Summary & Supporting Documents

This master roadmap defines the end-to-end plan to:
1. Verify and activate native official Tryton ERP modules on top of the completed Control Plane & Tenant Provisioning baseline (Milestones A–C).
2. Expose verified ERP capabilities through a secure, tenant-isolated Python Backend Adapter / BFF.
3. Build the custom Erasyntech Web Application (Option A) strictly backed by real Tryton operations.

To avoid duplicating existing canonical records (`MASTER-IMPLEMENTATION-STATUS.md`, `MASTER-PROJECT-OWNER-DECISION-PACKAGE.md`), detailed domain specifications are maintained in six companion deliverables in `planning/implementation/`:

| Deliverable | Path |
|---|---|
| **Native Tryton Module Inventory & Evidence Matrix** | [NATIVE-TRYTON-MODULE-INVENTORY-AND-EVIDENCE-MATRIX.md](file:///d:/Erasyntech-ERP/planning/implementation/NATIVE-TRYTON-MODULE-INVENTORY-AND-EVIDENCE-MATRIX.md) |
| **Custom Website Information Architecture** | [CUSTOM-WEBSITE-INFORMATION-ARCHITECTURE.md](file:///d:/Erasyntech-ERP/planning/implementation/CUSTOM-WEBSITE-INFORMATION-ARCHITECTURE.md) |
| **Tryton Integration & API Architecture** | [TRYTON-INTEGRATION-AND-API-ARCHITECTURE.md](file:///d:/Erasyntech-ERP/planning/implementation/TRYTON-INTEGRATION-AND-API-ARCHITECTURE.md) |
| **Security & Tenant-Isolation Design** | [SECURITY-AND-TENANT-ISOLATION-DESIGN.md](file:///d:/Erasyntech-ERP/planning/implementation/SECURITY-AND-TENANT-ISOLATION-DESIGN.md) |
| **Testing & Acceptance Strategy** | [TESTING-AND-ACCEPTANCE-STRATEGY.md](file:///d:/Erasyntech-ERP/planning/implementation/TESTING-AND-ACCEPTANCE-STRATEGY.md) |
| **Implementation Blocker Register** | [IMPLEMENTATION-BLOCKER-REGISTER.md](file:///d:/Erasyntech-ERP/planning/implementation/IMPLEMENTATION-BLOCKER-REGISTER.md) |

---

## 2. Phase 1 — Repository & Documentation Audit Inventory

### 2.1 Environment & Baseline Verification
- **OS / Runtime:** Windows 11, Python `3.11.9` (`.venv`), PostgreSQL `18.6` (`psycopg 3.3.9`).
- **Tryton & Frontend State:** No `trytond` packages are installed in `.venv`; no frontend codebase (`package.json`, `.ts`/`.tsx`, `.vue`) exists in the repository.
- **Automated Test Baseline:** Verified `142 passed, 0 failed, 0 skipped` in `platform/tests` (`52.04s`).

### 2.2 Component Inventory

| Category | Inventory |
|---|---|
| **Completed Components** | `platform/erasyntech_control/` (Migrations `001`–`004`, `CustomerRepository`, `TenantRepository` with `last_verified_at` gate, `ConnectionRegistryRepository`, `ModuleRegistryRepository`, `EntitlementService`, `TenantResolver`, `PlatformOperatorPrincipal`, `FileSecretStore`, `PostgresAdminAdapter`, `ProvisioningAttemptRepository`, `TenantProvisioningService`); `142` passing tests; `ADR-001` & `ADR-002` accepted. |
| **Partially Implemented Components** | `module_registry` table (seeded with `MOD-01..MOD-20`, but `activation_priority = 100` for all rows pending `GAP-001`); `TRYTON-DEPENDS-EVIDENCE-LOG.md` (provisional 8.2.4 log with circular contradictions & pending SHAs); `SecretStore` abstraction (interface complete, only bootstrap `FileSecretStore` implemented). |
| **Missing Components** | Pinned `trytond` runtime & `trytond_*` modules; programmatic `tryton.cfg` dependency resolver; `trytond` tenant schema initializer; Python BFF / API Gateway (`/api/v1/*`); `TrytonRpcAdapter`; production `SecretStore` (`vault://` / `secretsmanager://`); Custom Erasyntech Website (Next.js); E2E & load-test suites. |
| **Existing Reusable Infrastructure** | `TenantResolver`, `EntitlementService`, `SecretStore` ABC, `PostgresAdminAdapter`, `ProvisioningAttemptRepository` (`D-10` append-only), `platform/pyproject.toml` & `pytest` harness. |
| **Technical Blockers** | `TB-01` (circular edges in `TRYTON-DEPENDS-EVIDENCE-LOG.md`), `TB-02` (`ir.queue` bypassing `_check_access`), `TB-03` (`GAP-005` in-process custom Python modules), `TB-04` (`FileSecretStore` dev-only), `TB-05` (no BFF/frontend), `TB-06` (no 200+ user benchmarks). |
| **Governance Blockers** | `OQ-007` (Tryton/Python/PG versions), `ADR-003` (App server topology), `GAP-001` (Verified `tryton.cfg` DAG), `GAP-009` (`stock_account` closure), `OQ-014` (Production `SecretStore`), `OQ-015` (Retention/purge), `PG-COMPAT` (PG 16/17/18 policy), `OQ-013` (MFA/Auth), `MOD-09` (Payroll `BLOCKED`), `HEALTHCARE` (`RESEARCH_ONLY / BLOCKED`). |
| **Task Dependencies** | `OQ-007` → `GAP-001` → Stage 0–11 Tryton activation → BFF API Adapter → Custom Website Modules. `ADR-003` → `OQ-014` & Load Testing → Production Deployment. |

---

## 3. Phase 3 — Candidate Module Implementation Sequence (Stages 0–11)

> **Governance Notice:** The sequence below is a **candidate planning sequence**, NOT an approved activation order. `GAP-001` remains **OPEN** until `OQ-007` is approved and `tryton.cfg` dependencies are extracted from the pinned Tryton release.

### Stage 0 — Governance & Dependency Unblocking (Prerequisite Gate)
- **Scope:** Resolve `OQ-007`, `ADR-003`, `GAP-009`, `PG-COMPAT`, `OQ-014`, `OQ-015`; extract `tryton.cfg` from pinned Tryton packages to close `GAP-001`.
- **Entry / Exit Criteria:** Entry: Project Owner review of Decision Package. Exit: Signed ADRs/OQs + cycle-free topological sort replacing `activation_priority = 100`.

### Stage 1 — Tryton Runtime, Application Foundation & BFF Shell (`MOD-18`, `MOD-20`)
- **Scope:** Install pinned `trytond` in isolated runtime; connect `TenantProvisioningService` post-DB-creation hook to `trytond-admin` (`ir`, `res` initialization); stand up Python BFF (`/api/v1/auth/*`) and Next.js global shell (`/login`, `/dashboard` skeleton).
- **Upstream Modules:** `ir`, `res`, `user_role` (optional).
- **Dependencies:** `OQ-007`, `ADR-003`, `OQ-013`, `GAP-001`.
- **Configuration & Data Model:** Tenant admin user, password hash policy (Argon2), `res.group` baseline, `ir.sequence` defaults.
- **Business Workflows & API:** Login/logout, `TenantResolver` binding, `EntitlementService` nav filtering, CSV `import_data`/`export_data` adapter.
- **Security Requirements:** Fail-closed `TenantResolver`; zero client-trusted `tenant_id`; HttpOnly session cookies; rate limiting (`429`).
- **Automated Tests & Acceptance:** 142 baseline tests pass + BFF auth/tenant-isolation tests + Next.js login/shell Playwright test.
- **Known Risks:** `trytond` Werkzeug dev server accidentally used in staging (must enforce WSGI/ASGI + reverse proxy).

### Stage 2 — Company & Party Foundation
- **Scope:** Multi-company legal entity setup, employees, customers/suppliers/contacts directory, countries/subdivisions.
- **Upstream Modules:** `country`, `currency`, `party`, `company`.
- **Dependencies:** Stage 1 (`ir`, `res`).
- **Configuration & Data Model:** Load ISO `country` data, `currency` list & scheduled rates, `company.company`, `company.employee`, `party.party` addresses/identifiers.
- **Business Workflows & API:** `/api/v1/parties`, `/api/v1/companies`, `/api/v1/context/company` switcher.
- **Security Requirements:** Company-level `ir.rule` enforcement; validate `X-Company-Id` against user's permitted companies.
- **Automated Tests & Acceptance:** Multi-company isolation tests (Company A user cannot read Company B records); party CRUD tests.
- **Known Risks:** Conflating Tryton `company` with SaaS `tenant` (`SEC-GAP-01`).

### Stage 3 — Product, Categories, Units & Currency (`MOD-05`)
- **Scope:** Product templates, variants, categories, UOMs, and multi-currency price/cost foundations.
- **Upstream Modules:** `uom`, `product` (and optional `product_price_list`).
- **Dependencies:** Stage 2 (`company`, `currency`, `party`).
- **Configuration & Data Model:** UOM categories/factors, product categories, `Decimal` precision (`TRYTOND_DECIMAL_PREC`).
- **Business Workflows & API:** `/api/v1/products`, `/api/v1/uoms`, `/api/v1/currencies`.
- **Security Requirements:** Product write restricted to catalog/inventory managers; read scoped by company/entitlement.
- **Automated Tests & Acceptance:** UOM conversion precision tests; template/variant CRUD + UI table/form tests.
- **Known Risks:** Legacy `TRYTON-DEPENDS-EVIDENCE-LOG.md` falsely claimed `product` depends on `stock` (must verify `tryton.cfg`).

### Stage 4 — Accounting Foundation (`MOD-01`, `MOD-10` optional)
- **Scope:** Chart of accounts, fiscal years/periods, journals, double-entry moves, customer/supplier invoices, payments, bank accounts, financial reports.
- **Upstream Modules:** `account`, `account_invoice`, `account_payment`, `bank`, `account_statement` (opt), `account_asset` (`MOD-10`, opt).
- **Dependencies:** Stage 3 (`product`, `company`, `currency`, `party`).
- **Configuration & Data Model:** CoA template initialization, fiscal year & periods, tax rules (configurable, not hardcoded per `AGENTS.md` §7), payment terms, invoice sequences.
- **Business Workflows & API:** `/api/v1/accounting/*` (moves, invoices, payments, reconciliation, PDF reports).
- **Security Requirements:** Strict role separation between invoice entry, posting, and payment execution; immutable posted moves.
- **Automated Tests & Acceptance:** Financial Integrity Scenario 4 ($\sum \text{debit} = \sum \text{credit}$); invoice post/cancel/credit-note/payment reconciliation tests.
- **Known Risks:** Jurisdiction-specific tax/compliance (Bangladesh & international) requires separate validation (`GAP-004`).

### Stage 5 — Inventory Foundation (`MOD-04`)
- **Scope:** Warehouses, storage/input/output locations, stock moves, internal transfers, inventory counts, lots, stock accounting valuation.
- **Upstream Modules:** `stock`, `stock_lot`, `account_stock_continental` / `account_stock_anglo_saxon` *(NOT `stock_account`)*.
- **Dependencies:** Stage 4 (`account`), Stage 3 (`product`).
- **Configuration & Data Model:** Warehouse location trees, lot sequences, stock valuation accounts on product categories.
- **Business Workflows & API:** `/api/v1/inventory/*` (balances, moves, internal shipments, physical inventory adjustments).
- **Security Requirements:** Prevent negative stock or unauthorized location adjustments via group/button rules.
- **Automated Tests & Acceptance:** Stock move state transitions, lot traceability, stock valuation move balancing.
- **Known Risks:** `GAP-009` legacy `stock_account` references must be completely purged.

### Stage 6 — Purchase & Procurement (`MOD-03`)
- **Scope:** Suppliers, purchase orders, supplier receipts, supplier invoicing, optional purchase requests/RFQs.
- **Upstream Modules:** `purchase`, `purchase_request` (opt), `purchase_request_quotation` (opt).
- **Dependencies:** Stage 5 (`stock`), Stage 4 (`account_invoice`).
- **Configuration & Data Model:** Purchase sequences, `product.supplier` lead times, default warehouse.
- **Business Workflows & API:** `/api/v1/purchases/*` (`draft` → `quotation` → `confirmed` → `processing` → `done`).
- **Security Requirements:** PO approval/confirmation button rules; supplier invoice matching controls.
- **Automated Tests & Acceptance:** Purchase-to-Stock Scenario 1 end-to-end (PO → Receipt → Stock → Supplier Invoice).
- **Known Risks:** Unmatched receipt/invoice exceptions require explicit UI exception-handling views.

### Stage 7 — Sales & Basic CRM (`MOD-02`, `MOD-06`)
- **Scope:** Customers, quotations, sales orders, customer shipments, customer invoices, returns.
- **Upstream Modules:** `sale`, `sale_price_list` (opt), `sale_discount` (opt), `sale_credit_limit` (opt).
- **Dependencies:** Stage 5 (`stock`), Stage 4 (`account_invoice`).
- **Configuration & Data Model:** Sale sequences, invoice/shipment methods, payment terms, credit limits.
- **Business Workflows & API:** `/api/v1/sales/*` (`draft` → `quotation` → `confirmed` → `processing` → `done`).
- **Security Requirements:** Credit-limit override restricted to finance/sales managers; customer data scoped by company.
- **Automated Tests & Acceptance:** Order-to-Cash Scenario 2 end-to-end (Quotation → Order → Shipment → Invoice → Payment).
- **Known Risks:** `MOD-06` CRM pipeline/leads beyond `party`+`sale` require Custom SaaS development.

### Stage 8 — Shipment & Logistics Integration (`MOD-02` / `MOD-03` / `MOD-04`)
- **Scope:** Unified outgoing/incoming/internal shipment picking, packing, partial shipments, and backorder handling across Sales, Purchase, and Inventory.
- **Upstream Modules:** `stock`, `sale`, `purchase`, `stock_split` / `stock_package` (if verified in `OQ-007` release).
- **Dependencies:** Stages 6 & 7.
- **Automated Tests & Acceptance:** Partial shipment & backorder split E2E tests; shipment exception recovery.

### Stage 9 — Manufacturing (`MOD-13`)
- **Scope:** Bills of Material, production orders, material consumption, finished-goods output, optional routings/work orders.
- **Upstream Modules:** `production`, `production_routing` (opt), `production_work` (opt), `production_work_timesheet` (opt).
- **Dependencies:** Stage 5 (`stock`), Stage 3 (`product`).
- **Configuration & Data Model:** Production locations on warehouses, BOMs, work centers.
- **Business Workflows & API:** `/api/v1/manufacturing/*` (`wait` → `assign` → `run` → `done`).
- **Automated Tests & Acceptance:** Manufacturing-to-Inventory Scenario 3 end-to-end.
- **Known Risks:** `mrp` vs `production_*` module naming must be confirmed against `OQ-007` Tryton release.

### Stage 10 — Project & Timesheet (`MOD-11`, `MOD-12`, `MOD-08` optional)
- **Scope:** Projects, tasks, effort tracking, employee timesheets, optional project invoicing/revenue and attendance.
- **Upstream Modules:** `project`, `timesheet`, `project_invoice` (opt), `project_revenue` (opt), `attendance` (opt).
- **Dependencies:** Stage 2 (`company`, `party`), Stage 4 (`account_invoice` if `project_invoice` used).
- **Automated Tests & Acceptance:** Employee-scoped timesheet entry, project effort rollup, project invoice generation.

### Stage 11 — Remaining Approved Modules & Custom SaaS Extensions (`MOD-07`, `MOD-14`–`MOD-17`, `MOD-19`)
- **Scope:** Custom SaaS modules for capabilities absent in native Tryton (HR beyond attendance/timesheet, Quality, DMS, Workflow Approvals, Notifications, Advanced BI), strictly **after** native Tryton stages 1–10 are verified.
- **Entry Criteria:** Native Tryton core verified in staging; `GAP-003` / `GAP-005` governance rules enforced.

---

## 4. Phase 8 — Performance & Scalability Strategy (Target: 200+ Concurrent Users)

> **Empirical Status:** **NOT TESTED.** Zero load-test benchmarks exist today; 200+ concurrent user capacity must not be claimed until empirical staging tests pass.

1. **Load-Test Strategy & Scenarios:** Use Locust or k6 against a staging environment matching the approved `ADR-003` topology, simulating 200+ concurrent users across realistic mixes: 40% read/search/dashboard queries, 35% order/invoice form saves & state transitions, 15% inventory/shipment postings, 10% PDF report exports & background queue jobs.
2. **Proposed API Latency Targets (For Project Owner Review):**
   - BFF Read/List endpoints (`/api/v1/*` paginated): p95 $\le 300\text{ ms}$, p99 $\le 750\text{ ms}$.
   - ERP State Transitions (Confirm/Post): p95 $\le 800\text{ ms}$.
   - PDF Report Generation: async via `ir.queue` or p95 $\le 3\text{ s}$.
   - Error Rate Target: $< 0.1\%$ non-4xx errors under 200-user sustained load.
3. **Database Connection Management:** Under `ADR-002` (DB-per-tenant), each `trytond` worker opens per-DB pools (`[database] minconn/maxconn`). Place **PgBouncer** (transaction/session pooling tuned for Tryton's two-phase/transactional semantics) in front of PostgreSQL 18.6 to prevent connection exhaustion across many tenant DBs.
4. **Worker Sizing & Queue/Backpressure:** Size WSGI `trytond` workers ($2\times\text{vCPU}+1$ baseline, tuned empirically) separately from `trytond-worker` (`ir.queue`) processes. Enforce BFF rate limiting (`429`) and queue depth alerts to prevent noisy-neighbor saturation.
5. **Caching & Query Analysis:** Ensure `trytond` distributed cache channels are configured if multi-process; use `pg_stat_statements` and `EXPLAIN ANALYZE` on high-volume `stock.move` / `account.move.line` queries; avoid N+1 RPC calls in the BFF by using `search_read` with explicit field lists.
6. **Monitoring & Horizontal Scaling Criteria:** Export OpenTelemetry traces, Prometheus metrics (BFF latency, `trytond` pool wait, `ir.queue` lag, PG active connections/locks), and scale WSGI/BFF nodes horizontally when CPU $> 70\%$ or p95 latency breaches target for $> 5\text{ min}$.

---

## 5. Implementation Gates & Task Readiness Matrix

### Ready-to-Start Now (No Code/DB Changes)
- Project Owner review & sign-off of `MASTER-PROJECT-OWNER-DECISION-PACKAGE.md` (`OQ-007`, `GAP-009`, `PG-COMPAT`, `OQ-015`, `ADR-003`, `OQ-014`, `OQ-013`).
- UI/UX wireframing and design system specification for the Custom Website (Option A is approved).

### Conditional (Ready Immediately After `OQ-007` Approval)
- Programmatic extraction of `tryton.cfg` `[tryton] depends` from pinned Tryton release packages to close `GAP-001` and update `module_registry.activation_priority`.

### Blocked (Cannot Start Until Gates Clear)
- **Milestones D & E (Tryton Runtime & Module Activation):** Blocked by `OQ-007`, `ADR-003`, `GAP-001`.
- **Milestone F (BFF API & Production Custom Website):** Blocked by `ADR-003`, `OQ-007`, `OQ-013`.
- **Milestones G–I (Load Testing, DR, Production Launch):** Blocked by Milestones D–F, `OQ-014`, `OQ-015`, `OQ-017`–`OQ-021`.
- **`MOD-09` Payroll & Healthcare Modules:** `MOD-09` Payroll is `BLOCKED` (`status = 'blocked'`, `classification = 'unresolved'`); Healthcare remains `RESEARCH_ONLY / BLOCKED` (outside `MOD-01..MOD-20` pending separate governance/regulatory decision).

---

## 6. Recommended Next Action for Project Owner

1. **Approve `OQ-007`** (recommended: Tryton `8.0 LTS` + Python `3.11+` + PostgreSQL `18.6`) and **`PG-COMPAT`** (PG `18.6` minimum) + **`GAP-009`** closure.
2. **Approve `ADR-003`** (recommended: Option C Hybrid strategic target with Option A Shared WSGI for Phase 1 MVP, subject to custom-code isolation & load-test guardrails).
3. **Authorize the `GAP-001` `tryton.cfg` verification task** on the pinned Tryton `8.0 LTS` packages so Milestone D implementation can begin cleanly.
