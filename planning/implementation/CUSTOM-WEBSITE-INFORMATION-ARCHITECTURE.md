# Erasyntech ERP — Custom Website Information Architecture

**Document Status:** Planning Deliverable — Phase 4 (Option A Approved)  
**Date:** 2026-12-04  
**UI Decision:** **Option A — Custom Erasyntech Website** (Approved by Project Owner; standard Tryton web client `tryton-sao` will NOT be the primary end-user interface).

---

## 1. Existing Frontend Assessment & Stack Recommendation

### 1.1 Repository Inspection Finding
- **No frontend codebase exists** in `D:\Erasyntech-ERP` (no `package.json`, `.ts`/`.tsx`, `.vue`, `.svelte`, or UI build pipeline).
- There is no existing frontend to extend; a clean, single frontend stack should be selected.

### 1.2 Framework Comparison & Recommendation

| Criterion | **Next.js (React + TypeScript)** *(Recommended)* | React + Vite (SPA) | Vue 3 / Nuxt |
|---|---|---|---|
| **Type Safety** | End-to-end TypeScript + OpenAPI/Zod schema generation from Python backend | End-to-end TypeScript + OpenAPI/Zod | TypeScript supported, smaller enterprise UI ecosystem |
| **API & BFF Integration** | Built-in BFF / Route Handlers for HttpOnly cookie sessions & SSR shell; pairs cleanly with FastAPI backend | Client-only SPA; requires separate reverse proxy for HttpOnly cookies | Good SSR/API support; smaller talent pool |
| **Accessibility & UI Kit** | Mature accessible primitives (Radix UI / shadcn/ui, WCAG 2.1 AA) | Same React/Radix ecosystem | PrimeVue / Headless UI |
| **Performance** | Server Components, streaming, code splitting per ERP module | Fast client HMR, manual code splitting | Fast HMR, Nitro SSR |
| **Maintainability & Hiring** | Largest industry ecosystem for enterprise ERP tables, forms, and dashboards | Very high, slightly less structured for large multi-module routing | Moderate |

**Recommendation:** **Next.js (App Router, TypeScript) + Tailwind CSS + Radix/shadcn/ui + TanStack Table + React Hook Form + Zod**, communicating **exclusively** with the Erasyntech Python Backend API (never directly with Tryton RPC/REST or PostgreSQL).

---

## 2. Global Application Shell

All authenticated routes live under a tenant-and-company-aware shell. **Tenant context is resolved server-side from the authenticated session (`TenantResolver`), never from client-editable query params or headers.**

- **Authentication & Onboarding:**
  - `/login` — Email/username + password, MFA challenge (`OQ-013` pending), brute-force feedback (`429`).
  - `/forgot-password` — Verified password reset flow (`reset_password`).
  - `/select-tenant` — Shown only if user belongs to multiple authorized tenants (validated server-side).
- **Persistent Shell:**
  - **Header:** Erasyntech brand mark, **Company Switcher** (scoped to user's allowed `company.company` records inside active tenant), **Global Search** (module-entitlement-filtered), **Notifications Bell** (`bus` / `ir.message` feed), **User Profile & Preferences** (language, timezone, theme).
  - **Left Sidebar Navigation:** Dynamically rendered from `EntitlementService` + user's Tryton group/role permissions (fail-closed: unentitled or unauthorized modules are hidden and blocked at the API).
  - **Breadcrumbs & Action Bar:** Consistent breadcrumb trail, primary workflow action buttons (e.g., Confirm, Post, Cancel), and export/report triggers.

---

## 3. Domain Information Architecture (Mapped to Verified Native Modules)

> **Rule:** Every metric, table, and workflow action below must be backed by real Tryton data via the Erasyntech Backend API. No static or mocked dashboard numbers are permitted.

### 3.1 Executive Dashboard (`/dashboard`)
- **Business Overview:** Period selector, active company currency display.
- **Financial Summaries (`account`, `account_invoice`):** Cash/bank balances, Accounts Receivable (open/overdue), Accounts Payable (open/overdue), Revenue vs. Expense summary.
- **Sales Indicators (`sale`):** Open quotations, confirmed orders awaiting shipment/invoice, period sales total.
- **Purchase Indicators (`purchase`):** Draft/confirmed POs, pending supplier receipts.
- **Stock Indicators (`stock`):** Total stock valuation (`account_stock*` if enabled), low-stock alerts, pending internal/outgoing shipments.
- **Production Indicators (`production`):** Active production orders (`running` / `assigned`), pending material consumption.
- **Recent Activities & Pending Approvals:** Recent `ir.model` state transitions, pending workflow approvals (`MOD-19` / button rules).

### 3.2 Accounting UI (`/accounting/*` — `MOD-01`, `MOD-10`)
- **Chart of Accounts (`/accounting/accounts`):** Tree/list view of `account.account`, balances, account types.
- **Journals & Entries (`/accounting/journals`, `/accounting/moves`):** `account.journal`, `account.move`, double-entry line validation (debit == credit), post/draft states.
- **Fiscal Years & Periods (`/accounting/fiscal-years`):** `account.fiscalyear`, `account.period`, open/close actions.
- **Customer Invoices (`/accounting/invoices/customer`):** `account.invoice` (`type='out'`), draft → validated → posted → paid, credit notes, PDF report download (`ir.action.report`).
- **Supplier Invoices (`/accounting/invoices/supplier`):** `account.invoice` (`type='in'`), PO matching, post/pay.
- **Payments & Bank (`/accounting/payments`, `/accounting/bank-accounts`):** `account.payment`, `account.payment.journal`, `bank.account`, `account.statement` (if enabled).
- **Receivables, Payables & Reconciliation (`/accounting/reconciliation`):** Aged balances, move-line reconciliation.
- **Financial Reports (`/accounting/reports`):** General Ledger, Trial Balance, Balance Sheet, Income Statement (rendered from Tryton `account` reports).
- **Fixed Assets (`/accounting/assets` — `MOD-10`, if entitled):** `account.asset`, depreciation schedule.

### 3.3 Sales UI (`/sales/*` — `MOD-02`, `MOD-06`)
- **Customers (`/sales/customers`):** `party.party` (customer filter), addresses, contact mechanisms, VAT/tax IDs, credit status.
- **Quotations (`/sales/quotations`):** `sale.sale` (`state='quotation'`), line items, UOM, taxes, convert to order.
- **Sales Orders (`/sales/orders`):** `sale.sale` (`draft` → `quotation` → `confirmed` → `processing` → `done`), shipment/invoice status indicators.
- **Sales Shipments (`/sales/shipments`):** Linked `stock.shipment.out` status & tracking.
- **Sales Invoices (`/sales/invoices`):** Linked `account.invoice` (`type='out'`).
- **Returns (`/sales/returns`):** Credit/return order workflow supported by `sale`.

### 3.4 Purchase UI (`/purchases/*` — `MOD-03`)
- **Suppliers (`/purchases/suppliers`):** `party.party` (supplier filter), `product.supplier` lead times & prices.
- **Purchase Requests (`/purchases/requests` — if `purchase_request` enabled):** Internal requests & RFQ (`purchase_request_quotation`).
- **Purchase Quotations & Orders (`/purchases/orders`):** `purchase.purchase` (`draft` → `quotation` → `confirmed` → `processing` → `done`).
- **Receipts (`/purchases/receipts`):** Linked `stock.shipment.in` receiving workflow.
- **Supplier Invoices (`/purchases/invoices`):** Linked `account.invoice` (`type='in'`).

### 3.5 Inventory UI (`/inventory/*` — `MOD-04`, `MOD-05`)
- **Products & Categories (`/inventory/products`):** `product.template`, `product.product`, `product.category`, `product.uom`.
- **Warehouses & Locations (`/inventory/warehouses`, `/inventory/locations`):** `stock.location` hierarchy (warehouse, storage, input, output, supplier, customer).
- **Stock Balances (`/inventory/balances`):** Real-time quantities by warehouse/location (`stock` quantities API).
- **Stock Movements (`/inventory/moves`):** `stock.move` ledger with state, product, lot, from/to location.
- **Transfers & Shipments (`/inventory/shipments`):** `stock.shipment.in`, `stock.shipment.out`, `stock.shipment.internal` (wait → assigned → packed → done).
- **Inventory Adjustments (`/inventory/adjustments`):** `stock.inventory` physical count & confirmation.
- **Lots (`/inventory/lots` — `stock_lot`):** `stock.lot` traceability.

### 3.6 Manufacturing UI (`/manufacturing/*` — `MOD-13`)
- **Bills of Material (`/manufacturing/boms`):** `production.bom`, inputs/outputs, UOMs.
- **Production Orders (`/manufacturing/orders`):** `production` (`draft` → `waiting` → `assigned` → `running` → `done`).
- **Production Operations & Work Orders (`/manufacturing/work` — if `production_work` / `production_routing` enabled):** Work centers, operations, time tracking (`production_work_timesheet`).
- **Material Consumption & Finished Goods:** Input moves vs. output moves, cost summary.

### 3.7 Project UI (`/projects/*` — `MOD-11`, `MOD-12`)
- **Projects & Tasks (`/projects/list`, `/projects/tasks`):** `project.work` hierarchy, effort, status.
- **Timesheets (`/projects/timesheets`):** `timesheet.line` weekly/daily entry scoped to `company.employee`.
- **Project Costs & Reports (`/projects/reports`):** Effort vs. actual hours, `project_revenue` / `project_invoice` (if enabled).

### 3.8 Administration & Settings (`/settings/*` — `MOD-18`, `MOD-20`)
- **Users, Roles & Company Access:** `res.user`, `res.group`, `user_role`, `company.company` assignments.
- **Import / Export (`/settings/data-exchange`):** CSV/data import & export backed by `import_data` / `export_data`.
- **Company & Localization Settings:** Base currency, fiscal/tax configuration, language, timezone.
