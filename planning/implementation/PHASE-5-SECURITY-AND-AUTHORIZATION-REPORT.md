# Erasyntech ERP — Phase 5 Security & Authorization Report

**Date:** 2026-12-04

---

## 1. `SEC-GAP-02` Mitigation Status: **MITIGATED IN BFF**

- **Root Issue:** Phase 3/4 verified that base Tryton `party.party` has `0` `ir.model.access` records (`PARTY_ACCESS: []`).
- **BFF Mitigation:** `require_access(Permission, mod_id=...)` in [app.py](file:///d:/Erasyntech-ERP/bff/erasyntech_bff/app.py) enforces explicit deny-by-default authorization on every protected route.
- **Regression Proof (`test_sec_gap_02_denies_party_access_for_viewer_despite_open_tryton_model`):** Verified `read_only_viewer` receives `403 Forbidden` on both `GET /api/v1/organization/parties` and `POST /api/v1/organization/parties` as well as `GET /api/v1/admin/users`.

## 2. Additional Security Controls Verified

- **Fail-Closed Auth & Entitlements:** Unauthenticated requests return `401`; revoking `MOD-02` in Control DB immediately returns `403` on `/api/v1/sales/orders`.
- **CSRF & Rate Limiting:** Missing `X-CSRF-Token` returns `403`; >10 rapid failed logins return `429`.
- **Audit Redaction:** `redact_dict()` masks `password`, `token`, `secret`, `dsn`, `authorization`, `cookie`, and `csrf_token`.
- **Pending Decisions Preserved:** `OQ-013`, `OQ-014`, `OQ-015`, `OQ-017`–`OQ-021` remain `PROPOSED`.
