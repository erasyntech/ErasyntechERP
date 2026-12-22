# Phase 6 — Entitlement and Subscription Report

**Date:** 2026-12-04  
**Module:** `platform/erasyntech_control/entitlements.py`, `admin.py`, `bff/erasyntech_bff/app.py`  
**Verification Test:** `test_05_entitlement_expiration_revocation_and_mod09_block`

---

## 1. Verified Entitlement Controls

- **Fail-Closed Evaluation (`EntitlementService.evaluate`)**: Evaluated against PostgreSQL `clock_timestamp()` (or explicit `at` timestamp) with tenant status, connection status, entitlement flag, and validity window checks.
- **Immediate BFF Enforcement**: Revoking `MOD-02` (`sale`) on active Tenant A via `PlatformAdminService.revoke_entitlement` caused `GET /api/v1/sales/orders` to immediately return HTTP `403` and `/api/v1/dashboard/summary` to omit `sales` (`None`).
- **Expiration (`valid_until`)**: Granting `MOD-03` (`purchase`) with a future `valid_until` allowed access before expiration (`allowed=True`) and denied access after expiration (`at = valid_until + 5s`, `allowed=False`).
- **Blocked Module Enforcement (`MOD-09`)**: Attempting to grant `MOD-09` (Payroll) raised `ModuleBlockedError`.

## 2. Out-of-Scope Confirmation

- No commercial pricing tiers, subscription billing cycles, or payment gateways were invented or implemented in Phase 6.
