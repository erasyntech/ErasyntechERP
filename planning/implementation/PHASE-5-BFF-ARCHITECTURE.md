# Erasyntech ERP — Phase 5 BFF Architecture

**Date:** 2026-12-04  
**Stack:** FastAPI `0.165.1`, Uvicorn `0.55.0`, Pydantic `2.14.4`, Tryton `8.0.15`, `erasyntech_control`

---

## 1. Request Lifecycle

1. **Browser (`Next.js`):** Sends same-origin requests to `/api/v1/*` (proxied by `next.config.ts` rewrites) with `credentials: "include"` and `X-CSRF-Token` on mutations.
2. **Correlation & Error Middleware (`app.py`):** Assigns `X-Request-Id`, catches `BffError` (`401`/`403`/`404`/`422`) and unhandled exceptions, and returns structured JSON without stack traces.
3. **Explicit Deny-by-Default Guard (`require_access`):**
   - Validates `erasyntech_session` cookie in `ServerSessionStore`.
   - Validates `X-CSRF-Token` on `POST`/`PUT`/`PATCH`/`DELETE`.
   - Verifies `permission in session.permissions`.
   - Resolves active tenant DB via `TenantResolver.resolve(principal, session.tenant_id)`.
   - Evaluates module entitlement via `EntitlementService.evaluate(session.tenant_id, mod_id)`.
4. **Authoritative Tryton Execution (`TrytonAdapter`):** Runs inside `Transaction().start(db_name, user_id, context={'company': company_id, '_check_access': True})` and serializes `Decimal`/`date`/`datetime`/relations to JSON DTOs.
