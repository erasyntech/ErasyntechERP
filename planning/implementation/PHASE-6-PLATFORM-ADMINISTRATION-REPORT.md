# Phase 6 — Platform Administration Report

**Date:** 2026-12-04  
**Module:** `platform/erasyntech_control/admin.py`, `resolution.py`  
**Verification Test:** `test_06_platform_operator_separation_and_d05_no_http_provisioning`

---

## 1. Platform Operator vs Tenant Admin Separation

- `PlatformAdminService` strictly requires `PlatformOperatorPrincipal` with explicit `PlatformPermission` grants:
  - `VIEW_CONTROL_PLANE` (`list_tenants`, `list_provisioning_attempts`, `get_tenant_detail`)
  - `MANAGE_TENANT_LIFECYCLE` (`transition_tenant_status`)
  - `MANAGE_ENTITLEMENTS` (`grant_entitlement`, `revoke_entitlement`, `record_module_activation`)
- Passing an `AuthenticatedPrincipal` (tenant user or tenant admin) to any `PlatformAdminService` method raises `PlatformAccessDenied`.
- `TenantOverview` and `TenantDetail` return sanitized metadata (`database_name`, `status`, `last_verified_at`, `encrypted_password_ref` reference only, provisioning attempt history, entitlements, and activation sync state) and never expose plaintext credentials.

## 2. D-05 Compliance (No HTTP/CLI Provisioning)

- Verified via FastAPI route inspection (`app.routes`) that no HTTP provisioning or cleanup endpoints exist on the BFF.
