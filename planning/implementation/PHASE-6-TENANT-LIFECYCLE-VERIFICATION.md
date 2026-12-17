# Phase 6 — Tenant Lifecycle Verification

**Date:** 2026-12-04  
**Module:** `platform/erasyntech_control/lifecycle.py`, `repositories.py`, `admin.py`  
**Verification Test:** `bff/tests/test_phase6_multitenant_platform.py::test_04_tenant_lifecycle_transitions_and_unverified_rejection`

---

## 1. Verified State Machine

States defined in `TenantStatus`:
- `provisioning` -> allowed targets: `active`, `deprovisioning`
- `active` -> allowed targets: `suspended`, `deprovisioning`
- `suspended` -> allowed targets: `active`, `deprovisioning`
- `deprovisioning` -> allowed targets: `decommissioned`
- `decommissioned` -> terminal (`InvalidTransitionError` on any further transition)

## 2. Verified Invariants

| Check | Expected Behavior | Observed Result |
|---|---|---|
| Activate tenant without verified `database_connection` | Rejected (`TenantUnavailable`) | `PASS` |
| Activate verified & provisioned tenant | Transitions to `active`, sets `activated_at` | `PASS` |
| Suspend `active` tenant via `PlatformAdminService` | Transitions to `suspended`; BFF `/api/v1/auth/login` immediately denies with `403` | `PASS` |
| Reactivate `suspended` tenant | Transitions to `active`; BFF login restored (`200`) | `PASS` |
| Deactivate lifecycle (`provisioning` -> `deprovisioning` -> `decommissioned`) | Succeeds; subsequent `decommissioned` -> `active` raises `InvalidTransitionError` | `PASS` |
