# Erasyntech ERP — Phase 3 Security & Access Verification

**Date:** 2026-12-04  
**Scope:** System/User access controls, multi-company boundaries, and SaaS tenant isolation preservation.

---

## 1. Verified Access Controls

1. **Tryton `ir.model.access` Enforcement:** Verified that a newly created `res.user` without `Accounting Administration` group membership is denied `account.account.type` creation (`AccessError`) when `_check_access=True` is active.
2. **Default-Open Model Finding (`SEC-GAP-02`):** Empirically confirmed that `party.party` has `0` `ir.model.access` records (`PARTY_ACCESS: []`) in base Tryton `8.0.5`. Therefore, Phase 5 BFF API endpoints and group policies must enforce explicit deny-by-default authorization rather than relying solely on Tryton defaults.
3. **Company Scoping (`company.company`):** Verified multi-company creation (`Company A`, `Company B`), `company.employee` linkage, and `user.companies` / `user.company` requirement for `stock.move` `products_by_location` queries.
4. **Tenant Isolation Preserved (`ADR-002`):**
   - `platform/` Control DB (`TenantResolver`, `EntitlementService`, `PostgresAdminAdapter`) and `FileSecretStore` (`D-04`, `D-09` A1) remain untouched.
   - `erp_dev_tryton_core` runs under least-privilege PostgreSQL role `erasyntech_tryton_dev` (`NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT`) with credentials stored only in gitignored `tryton-dev/trytond.conf`.
   - `verify_tenant_entitlements_fail_closed()` enforces explicit entitlement denial before module activation.
