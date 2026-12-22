# Phase 6 — Security and Recovery Verification

**Date:** 2026-12-04  
**Verification Tests:** `test_01_*` through `test_07_*` in `bff/tests/test_phase6_multitenant_platform.py`

---

## 1. Security Controls Verified

| Control | Mechanism | Verification Result |
|---|---|---|
| Tenant DB isolation | Separate PG 18.6 DB + least-privilege role + `PUBLIC` revoked | `PASS` |
| Server-side `TenantResolver` | Ignores client DB/DSN; denies ungranted or non-active tenants (`403`) | `PASS` |
| BFF login tenant-status enforcement | Suspended/non-active tenants denied at `/api/v1/auth/login` (`403`) | `PASS` |
| Platform operator isolation | `PlatformOperatorPrincipal` required; tenant principals denied | `PASS` |
| Secret redaction | `ProvisioningConfig`, `DatabaseConnection`, and error sanitization redact secrets | `PASS` |
| `SEC-GAP-02` | Explicit deny-by-default `require_access(Permission)` on all BFF routes | `PASS` (Phase 5 + 6) |

## 2. Recovery & Provisioning Safety Controls Verified

- **Advisory lock contention**: Concurrent `provision()` on the same `tenant_id` raises `ProvisioningConflictError`.
- **Automatic guarded cleanup on verification failure (`D-09`)**: Failed provisioning drops the partial DB without `FORCE`, drops the role, records `cleanup_status='succeeded'`, and leaves an append-only `FAILED` row in `tenant_provisioning_attempt` (`D-10`).
- **Inert secret retention (`D-09 A1`)**: Secret files created during failed attempts remain intact on disk outside the repository.
- **Idempotent retry (`D-10`)**: Re-running `provision()` appends a new `COMPLETED` attempt without overwriting prior failed attempt history.
