# Erasyntech ERP — Phase 5 Implementation Report

**Date:** 2026-12-04  
**Phase:** Phase 5 — Backend API & Website Integration  
**Verdict:** **`PASS`** *(with `OQ-013`, `OQ-014`, `OQ-015`, `OQ-017`–`OQ-021` preserved `PROPOSED`)*

---

## 1. Executive Summary

Phase 5 delivered the Python Backend-for-Frontend (`bff/erasyntech_bff/`) and integrated the custom Next.js application (`frontend/`) with live Tryton `8.0.15` + PostgreSQL `18.6` operations through `TenantResolver` and `EntitlementService`:

1. **Deny-by-Default BFF & `SEC-GAP-02` Mitigation:** Every protected route declares an explicit `Permission` and optional `MOD-ID` entitlement gate via `require_access()`. `party.party` (which has `0` `ir.model.access` records in base Tryton) is explicitly blocked (`403`) for unauthorized principals.
2. **Server-Side Session, CSRF & Rate Limiting:** `ServerSessionStore` issues opaque `HttpOnly` session cookies (`erasyntech_session`), enforces `X-CSRF-Token` on mutating requests, supports immediate revocation on `/api/v1/auth/logout`, and applies sliding-window rate limiting (`429`) on `/api/v1/auth/login`.
3. **Tenant & Company Isolation:** `PostgresControlPlaneBackend` delegates tenant resolution to `erasyntech_control.TenantResolver` and entitlement checks to `EntitlementService`, rejecting client-supplied tenant/company tampering (`403`).
4. **Frontend Integration:** `frontend/next.config.ts` proxies `/api/v1/*` to the BFF; `bff-client.ts`, `AuthContext.tsx`, `LoginForm.tsx`, `Topbar.tsx`, `DashboardWidgets.tsx`, and `ModuleFoundationView.tsx` now consume live BFF responses.

---

## 2. Implemented Artifacts

- [security.py](file:///d:/Erasyntech-ERP/bff/erasyntech_bff/security.py) — `Permission` enum, `ROLE_PERMISSIONS`, `ServerSessionStore`, `SlidingWindowRateLimiter`, `redact_dict`, `emit_audit_event`.
- [tryton_adapter.py](file:///d:/Erasyntech-ERP/bff/erasyntech_bff/tryton_adapter.py) — Centralized Tryton `8.0.15` `Pool`/`Transaction` adapter with `_check_access=True`, pagination limits, and safe error mapping.
- [control_plane_backend.py](file:///d:/Erasyntech-ERP/bff/erasyntech_bff/control_plane_backend.py) — Live PostgreSQL `TenantResolver` + `EntitlementService` integration.
- [app.py](file:///d:/Erasyntech-ERP/bff/erasyntech_bff/app.py) — FastAPI BFF application (`/api/v1/*`).
- [test_bff_security_and_tryton.py](file:///d:/Erasyntech-ERP/bff/tests/test_bff_security_and_tryton.py) — Automated BFF security, `SEC-GAP-02`, CSRF, rate-limit, entitlement, and live Tryton tests (`8 passed`).
- [bff-client.ts](file:///d:/Erasyntech-ERP/frontend/src/lib/bff-client.ts) & [AuthContext.tsx](file:///d:/Erasyntech-ERP/frontend/src/components/auth/AuthContext.tsx) — Typed Next.js BFF client and session provider.
