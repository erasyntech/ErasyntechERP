# Phase 7 — Security Assessment Report

**Date:** 2026-12-04  
**Scope:** Authentication, Authorization, Multi-Tenancy, Secrets, Dependencies, Database Security

---

## 1. Findings Register

| ID | Severity | Component | Finding & Evidence | Remediation / Status |
|---|---|---|---|---|
| **SEC-P7-01** | **Medium** | `frontend/` | `npm audit` exited with code `1` (`ENOLOCK`: no `package-lock.json` present), preventing automated npm vulnerability scanning in CI | **Open (Pre-Phase 8)**: Generate and commit `frontend/package-lock.json`, then enforce `npm audit` in CI |
| **SEC-P7-02** | **Medium** | `bff/erasyntech_bff/app.py` | BFF responses lacked explicit `X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`, and `Cache-Control: no-store` headers | **Remediated & Verified**: Added all four headers in `correlation_and_error_middleware`; verified by `test_security_headers_and_cookie_flags` |
| **SEC-P7-03** | **Medium** | `platform/erasyntech_control/secrets.py` (`TB-04`) | Bootstrap `FileSecretStore` (`file://`) is for dev/bootstrap only (`OQ-014` is `PROPOSED`) | **Open Governance (`OQ-014`)**: Replace with Vault or AWS Secrets Manager `SecretStore` adapter before staging/production |
| **SEC-P7-04** | **Low / Gov** | Auth (`OQ-013`) | Password-only BFF login; MFA and OIDC/SSO are not yet implemented (`OQ-013` is `PROPOSED`) | **Open Governance (`OQ-013`)**: Do not claim MFA compliance until `OQ-013` is approved and implemented |
| **SEC-P7-05** | **Info** | Tryton `ir.model.access` (`SEC-GAP-02`) | Native Tryton `party.party` has `0` `ir.model.access` records | **Mitigated**: Enforced explicit deny-by-default `require_access(Permission)` on all BFF routes; verified by `test_sec_gap_02_denies_party_access_for_viewer_despite_open_tryton_model` |

No unresolved **Critical** or **High** application security vulnerabilities were identified in the implemented Phase 1–6 codebase.

## 2. Secret Management Verification (`D-04`, `CFG-01`–`CFG-04`)

- Path traversal (`file:///../../etc/passwd`) and missing secret files fail closed (`SecretStoreError` / `ValidationError`).
- `ProvisioningConfig` and `DatabaseConnection` `repr()` redact DSNs and credentials.
- `test_concurrent_requests_and_audit_redaction` verifies audit log redaction of sensitive fields.
