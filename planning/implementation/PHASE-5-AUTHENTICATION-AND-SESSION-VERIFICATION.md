# Erasyntech ERP — Phase 5 Authentication & Session Verification

**Date:** 2026-12-04  
**Governance Note:** `OQ-013` (enterprise MFA/OIDC/SSO policy) remains `PROPOSED` and is NOT silently approved.

---

## 1. Verified Session & Auth Controls

1. **Server-Side Session Cookie:** `/api/v1/auth/login` verifies credentials via Tryton `res.user.get_login` and sets an opaque `HttpOnly`, `SameSite=Lax` cookie (`erasyntech_session`) backed by `ServerSessionStore` (`ttl=3600s`).
2. **CSRF Protection:** Sets `erasyntech_csrf` and requires matching `X-CSRF-Token` header on all state-changing requests (`POST`, `PUT`, `PATCH`, `DELETE`); verified `403` when missing.
3. **Session Revocation:** `/api/v1/auth/logout` marks the session revoked and deletes cookies; subsequent `/api/v1/auth/me` returns `401`.
4. **Brute-Force Rate Limiting:** `SlidingWindowRateLimiter` (`10` req / `60s` per IP+email) verified returning `429 Too Many Requests` on rapid failed login attempts.
5. **No Secret Leakage:** `redact_dict` masks `password`, `token`, `secret`, `dsn`, `authorization`, `cookie`, and `csrf_token` in structured audit logs.
