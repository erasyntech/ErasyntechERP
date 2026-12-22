# Erasyntech ERP — Phase 5 API Route & Permission Matrix

**Date:** 2026-12-04  
**Policy:** Explicit Deny-by-Default (`require_access(Permission, mod_id=...)`)

| Method & Route | Required Permission | Entitlement `MOD-ID` | Backing Tryton Model / Action |
|---|---|---|---|
| `GET /api/v1/health`, `/api/v1/ready` | *(Public Probe)* | — | Control DB `select 1` + `TrytonAdapter.ensure_started()` |
| `POST /api/v1/auth/login`, `POST /api/v1/auth/logout` | *(Auth Lifecycle)* | — | `res.user.get_login` + `ServerSessionStore` |
| `GET /api/v1/auth/me` | `dashboard:read` | — | Active `SessionRecord` |
| `POST /api/v1/context/company` | `company:read` | — | Validates `company_id in allowed_company_ids` |
| `GET /api/v1/dashboard/summary` | `dashboard:read` | Per-card `MOD-ID` | Live `search_count` across permitted/entitled models |
| `GET /api/v1/organization/companies` | `company:read` | — | `company.company` (scoped to `allowed_company_ids`) |
| `GET /api/v1/organization/parties` | `party:read` | — | `party.party` (`SEC-GAP-02` BFF guard) |
| `POST /api/v1/organization/parties` | `party:write` | — | `party.party.create` (`SEC-GAP-02` BFF guard + CSRF) |
| `GET /api/v1/products`, `/api/v1/uoms` | `product:read` | `MOD-05` | `product.product`, `product.uom` |
| `GET /api/v1/accounting/accounts`, `/invoices` | `accounting:read` | `MOD-01` | `account.account`, `account.invoice` |
| `GET /api/v1/inventory/locations`, `/moves` | `inventory:read` | `MOD-04` | `stock.location`, `stock.move` |
| `GET /api/v1/sales/orders` | `sale:read` | `MOD-02` | `sale.sale` |
| `POST /api/v1/sales/orders`, `/{id}/{action}` | `sale:write` | `MOD-02` | `sale.sale.create` / `quote` / `confirm` / `cancel` |
| `GET /api/v1/purchases/orders` | `purchase:read` | `MOD-03` | `purchase.purchase` |
| `GET /api/v1/manufacturing/orders` | `production:read` | `MOD-13` | `production` |
| `GET /api/v1/projects` | `project:read` | `MOD-11` | `project.work` |
| `GET /api/v1/timesheets` | `timesheet:read` | `MOD-12` | `timesheet.line` |
| `GET /api/v1/attendance` | `attendance:read` | `MOD-08` | `attendance.line` |
| `GET /api/v1/admin/users` | `admin:users:read` | — | `res.user` (admin-only) |
