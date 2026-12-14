# Erasyntech ERP — Phase 5 Tenant Isolation Verification

**Date:** 2026-12-04

---

## 1. Verified Tenant & Company Isolation

1. **Server-Side `TenantResolver`:** Every authenticated request resolves `db_name` via `erasyntech_control.TenantResolver.resolve(principal, session.tenant_id)`. Client-supplied tenant IDs, database names, or DSNs are never accepted.
2. **Fail-Closed Entitlements:** Revoking `MOD-02` in Control DB (`EntitlementService.revoke`) immediately causes `GET /api/v1/sales/orders` to fail closed with `403` (`test_entitlement_denial_fails_closed`).
3. **Company Boundary Enforcement:** `POST /api/v1/context/company` rejects any `company_id` outside `session.allowed_company_ids` with `403` (`test_csrf_and_company_boundary_enforcement`).
4. **Concurrent Request Isolation:** `test_concurrent_requests_and_audit_redaction` verified concurrent `viewer` (`403`) and `admin` (`200`) sessions execute without cross-session state leakage.
