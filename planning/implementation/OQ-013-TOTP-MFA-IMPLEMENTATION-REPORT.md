# OQ-013 — Admin/Operator TOTP MFA Implementation Report

**Date:** 2026-12-04 (updated 2026-12-27 for CMS role scope)  
**Decision:** `OQ-013` Option A (Approved by Project Owner)  
**Status:** **`IMPLEMENTED & VERIFIED`**

---

## 1. Scope Implemented

1. **TOTP MFA Engine ([`bff/erasyntech_bff/mfa.py`](file:///d:/Erasyntech-ERP/bff/erasyntech_bff/mfa.py))**:
   - RFC 6238 TOTP (`HMAC-SHA1`, 6 digits, 30s period, ±1 step clock-skew tolerance) using Python stdlib only.
   - 160-bit Base32 TOTP secret generation (`generate_totp_secret`) and `otpauth://totp/...` URI generation (`build_otpauth_uri`).
   - TOTP secrets stored exclusively through the existing approved `SecretStore` abstraction (`FileSecretStore` in bootstrap/dev per `D-04`; `OQ-014` production `SecretStore` remains unapproved).
   - 8 single-use recovery codes (`XXXX-XXXX`) stored as salted SHA-256 hashes and verified with `hmac.compare_digest`.
   - Strict OTP replay defense: `matched_step <= rec.last_used_step` is rejected (`MfaVerificationError`).

2. **Fail-Closed BFF Enforcement & Endpoints ([`bff/erasyntech_bff/app.py`](file:///d:/Erasyntech-ERP/bff/erasyntech_bff/app.py), [`security.py`](file:///d:/Erasyntech-ERP/bff/erasyntech_bff/security.py))**:
   - Privileged roles in `PRIVILEGED_MFA_ROLES` receive `mfa_required=True, mfa_verified=False` on `/api/v1/auth/login` when `mfa_service` is configured, and all protected ERP/admin/CMS routes fail closed with `403` (`"MFA verification required"`) until verified:
     - `tenant_admin`, `platform_operator` (original `OQ-013` Option A scope)
     - `super_admin`, `inqilab_manager` (included in `PRIVILEGED_MFA_ROLES`)
     - `cms_author`, `cms_editor`, `cms_reviewer`, `cms_publisher` (owner-approved CMS role scope added under `ERASYNTECH-CMS-MFA-ENFORCEMENT-01`)
   - Role matching in `MfaService.requires_mfa` normalizes with `.strip().lower()` to prevent mixed-case or whitespace bypass.
   - Non-privileged roles (`read_only_viewer`, `erp_operator`, `inqilab_read_only`, `customer_user`) remain password-only compatible (`mfa_required=False, mfa_verified=True`).
   - Added CSRF-protected, rate-limited endpoints:
     - `POST /api/v1/auth/mfa/enroll`
     - `POST /api/v1/auth/mfa/enroll/confirm`
     - `POST /api/v1/auth/mfa/verify`
     - `POST /api/v1/auth/mfa/recover`
     - `POST /api/v1/auth/mfa/reset` (requires `Permission.ADMIN_USERS_READ` AND `mfa_verified=True`; immediately revokes target user's active sessions via `ServerSessionStore.revoke_subject`).

## 2. Unresolved Policy & Implementation Decisions

- **Production SecretStore (`OQ-014` / `TB-04`)**: Remains `PROPOSED` / unapproved; TOTP secrets use `FileSecretStore` (`file://`) for bootstrap/dev only.
- **Multi-Worker Shared MFA State (`TB-06`)**: `MfaService._records` and `ServerSessionStore` are currently in-memory per BFF process; multi-worker horizontal scaling without sticky sessions requires a shared PostgreSQL/Redis store in a future step.
- **MFA Reset Governance (Hardened 2026-12-27)**: `POST /api/v1/auth/mfa/reset` enforces strict target lookup (`get_account_metadata`), role hierarchy, tenant isolation, and self-reset prohibition via `authorize_mfa_reset`: `super_admin` may reset eligible non-self accounts across tenants; `tenant_admin` may reset only non-peer/lower tenant-scoped accounts within their own tenant (never `super_admin`, `tenant_admin`, `platform_operator`, or `cms_*`); `platform_operator` may not reset `super_admin`, peer `platform_operator`, `cms_*`, or cross-tenant accounts; `inqilab_manager` and CMS-only roles have no reset privileges. Fails closed (`403`/`404`) when target identity, role, or tenant cannot be verified.
- **CMS-Only Role MFA Self-Service (Fixed 2026-12-27)**: `/api/v1/auth/mfa/enroll`, `/enroll/confirm`, `/verify`, and `/recover` now use `require_mfa_self_service_session` (valid authenticated session + `hmac.compare_digest` CSRF + existing per-subject rate limiting, bound strictly to `session.subject`) instead of `Permission.DASHBOARD_READ`, allowing CMS-only roles to complete mandatory MFA while remaining denied on protected CMS routes until verified.
