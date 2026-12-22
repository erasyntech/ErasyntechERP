# Erasyntech ERP — Security & Tenant-Isolation Design

**Document Status:** Planning Deliverable — Phase 6  
**Date:** 2026-12-04  
**Preserved Baseline:** `ADR-002` (Database per Customer), `D-02`–`D-10`, Milestone A–C Control Plane (`TenantResolver`, `EntitlementService`, `PlatformOperatorPrincipal`, `SecretStore`).

---

## 1. Preserved Security Boundaries (Non-Negotiable)

1. **Identity Separation:** Control-plane `PlatformOperatorPrincipal` (platform admins/operators) is strictly separate from tenant ERP `res.user` identities.
2. **Physical Tenant Isolation (`ADR-002`):** Every tenant has its own PostgreSQL database (`erp_prod_<slug>`) and dedicated least-privilege database role.
3. **Fail-Closed Authorization:** Every request must pass `TenantResolver` + `EntitlementService.evaluate()` + Tryton 5-level AC. Missing, inactive, unverified (`last_verified_at IS NULL`), or unentitled states deny access.
4. **Never Trust Client-Supplied Tenant IDs:** Tenant context is bound server-side to the authenticated session; client-supplied `tenant_id` headers/params are ignored or rejected on mismatch.
5. **No Direct Browser Access:** The browser never connects to PostgreSQL, `SecretStore`, or Tryton RPC/REST directly, and never receives provisioning admin or tenant DB credentials.
6. **Secret Hygiene:** Zero plaintext secrets in Git, logs, or API responses. `FileSecretStore` (`file://`) is bootstrap/dev only (`D-04`); production requires `OQ-014` (`vault://` or `secretsmanager://`).

---

## 2. Mapping Tryton Authorization to Erasyntech's Security Model

| Security Layer | Erasyntech Control Plane / BFF | Tryton ERP Engine (Per-Tenant DB) |
|---|---|---|
| **Tenant Boundary** | `TenantResolver` resolves `tenant_id` → `database_connection` from Control DB | **None.** Tryton has no cross-DB tenant concept (`<db>/rpc/` targets one DB). |
| **Module Entitlement** | `EntitlementService.evaluate()` checks `(tenant, module_id)` entitlement + `activation_state = 'active'` | `ir.module` tracks per-DB installed modules, but has no SaaS subscription/entitlement awareness. |
| **Company Boundary** | Backend validates `X-Company-Id` against user's permitted `company.company` IDs | `company.company` + `ir.rule` record rules filter records by user's current `company` context. |
| **User & Role RBAC** | Erasyntech BFF enforces role/permission gates on API routes | `res.user`, `res.group`, `user_role` (optional) + 5-level AC (`ir.model.access`, `ir.model.field.access`, `ir.action`, `ir.model.button`, `ir.rule`). |

---

## 3. Documented Security Gaps & Mandatory Mitigations

| Gap ID | Finding | Risk | Mandatory Mitigation |
|---|---|---|---|
| **SEC-GAP-01** | **Tryton `company` ≠ Tenant** | Conflating Tryton multi-company with multi-tenancy violates `ADR-002` | Use `ADR-002` DB-per-tenant for customer isolation; use Tryton `company` *only* for legal entities/branches *within* one customer's DB. |
| **SEC-GAP-02** | **Tryton Models are Default-Open** | If a model has no `ir.model.access` record, Tryton grants access to all authenticated users | Audit `ir.model.access` for every activated module; enforce explicit deny-by-default group rules and BFF route guards. |
| **SEC-GAP-03** | **`ir.queue` Workers Bypass `_check_access`** (`TB-02`) | Background tasks execute with server privileges exceeding the submitting user | Wrap all queued tasks with a signed `{tenant_id, company_id, user_id}` envelope and re-run `_check_access` / `Transaction().set_user()` inside the worker. |
| **SEC-GAP-04** | **In-Process Custom Python Modules** (`GAP-005` / `TB-03`) | Custom Python modules execute with full `trytond` OS/memory privileges | **Prohibit** unvetted per-tenant custom Python modules in any shared `trytond` worker pool under `ADR-003`; isolate custom-code tenants to Dedicated containers/workers. |
| **SEC-GAP-05** | **Shared `trytond` App Server Isolation** | A shared `trytond` process holds DB connections for multiple tenants | Even under `ADR-003` Option A/C, never share in-memory caches (`Cache` must be DB-keyed) or filestore paths across tenants; enforce per-tenant DB credentials. |

---

## 4. Auditability of Privileged Operations

- **Control Plane:** Retain `D-10` append-only `tenant_provisioning_attempt` ledger, entitlement grant/revocation logs, and `PlatformOperatorPrincipal` audit events.
- **BFF / ERP Layer:** Emit structured, secret-redacted audit events for authentication, failed authorization (`403`), company switches, accounting posts, payment executions, and role/permission changes.
