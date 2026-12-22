# Erasyntech ERP — Phase 4 Security & Access Verification

**Date:** 2026-12-04

---

## 1. Security & Isolation Verification

1. **Sales Access Control (`test_phase4_unauthorized_user_denied_sale_create`):** Verified that a `res.user` without Sales group membership is denied `sale.sale` creation (`AccessError`) under `_check_access=True`.
2. **`SEC-GAP-02` Preserved for Phase 5:** Base Tryton models without `ir.model.access` records (such as `party.party`, observed in Phase 3) remain default-open in Tryton. Phase 5 BFF API routes **must** enforce explicit deny-by-default authorization guards before exposing operations to the Custom Website.
3. **Tenant Isolation (`ADR-002`):** Control DB (`TenantResolver`, `EntitlementService`, `PostgresAdminAdapter`) and `.venv` remain untouched; `erp_dev_tryton_core` remains isolated under `erasyntech_tryton_dev`.
4. **Governance Exclusions:** `MOD-09` Payroll and Healthcare remain `BLOCKED` / `RESEARCH_ONLY`.
