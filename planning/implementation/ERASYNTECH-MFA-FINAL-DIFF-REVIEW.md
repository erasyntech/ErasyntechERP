# ERASYNTECH-MFA-FINAL-DIFF-REVIEW

**Task:** `ERASYNTECH-MFA-FINAL-CLOSURE-03` (Task D)  
**Date:** 2026-12-27  
**Scope:** Task-scoped working-tree diff across MFA, session, CSRF, reset governance, CI, and test files.

---

## 1. Actual Files Reviewed

| File | Diff Scope |
|---|---|
| [bff/erasyntech_bff/mfa.py](file:///d:/Erasyntech-ERP/bff/erasyntech_bff/mfa.py) | `PRIVILEGED_MFA_ROLES` (+4 CMS roles), `.strip().lower()` normalization, `KNOWN_MFA_RESET_ROLES`, explicit `_TENANT_ADMIN_ALLOWED_TARGETS` allowlist, `authorize_mfa_reset(...)` |
| [bff/erasyntech_bff/control_plane_backend.py](file:///d:/Erasyntech-ERP/bff/erasyntech_bff/control_plane_backend.py) | Added `get_account_metadata(email)` (non-secret lookup; excludes `tryton_login`) |
| [bff/erasyntech_bff/app.py](file:///d:/Erasyntech-ERP/bff/erasyntech_bff/app.py) | `hmac` import, `require_mfa_self_service_session`, `_set_session_cookies`, `_rotate_verified_session`, hardened `POST /api/v1/auth/mfa/reset` |
| [bff/erasyntech_bff/security.py](file:///d:/Erasyntech-ERP/bff/erasyntech_bff/security.py) | Fail-closed defaults (`mfa_required=True, mfa_verified=False`) and strict `bool` validation on `SessionRecord`, `SessionStoreProtocol`, `ServerSessionStore` |
| [bff/erasyntech_bff/postgres_runtime_state.py](file:///d:/Erasyntech-ERP/bff/erasyntech_bff/postgres_runtime_state.py) | Fail-closed defaults on `PostgresSessionStore.create()`; strict `isinstance(..., bool)` validation in `get()` |
| [frontend/src/lib/bff-client.ts](file:///d:/Erasyntech-ERP/frontend/src/lib/bff-client.ts) | `captureCsrfToken` extended to `/api/v1/auth/mfa/enroll/confirm`, `/verify`, `/recover`; optional `csrf_token` in return types |
| [frontend/src/__tests__/bff-client-csrf.test.ts](file:///d:/Erasyntech-ERP/frontend/src/__tests__/bff-client-csrf.test.ts) | Added CSRF rotation test across all 3 MFA step-up endpoints |
| [bff/tests/test_oq013_totp_mfa.py](file:///d:/Erasyntech-ERP/bff/tests/test_oq013_totp_mfa.py) | CMS MFA, self-service, reset governance matrix, rotation/fixation, fail-closed session/deserialization, and AES-256-GCM SecretStore tests |
| [bff/tests/test_tb06_multiworker_shared_state.py](file:///d:/Erasyntech-ERP/bff/tests/test_tb06_multiworker_shared_state.py) | Fail-closed stub defaults, `_Tb06ControlPlane` with separate `super_admin`, cross-worker step-up rotation & revocation checks |
| [bff/tests/test_auth_me_and_inqilab_access.py](file:///d:/Erasyntech-ERP/bff/tests/test_auth_me_and_inqilab_access.py) | Explicit MFA flags in `_create_session`; CWD-independent paths |
| [bff/tests/test_inqilab_launch_01.py](file:///d:/Erasyntech-ERP/bff/tests/test_inqilab_launch_01.py) | Explicit MFA flags in `_make_client` |
| [bff/tests/test_inqilab_asset_entitlement.py](file:///d:/Erasyntech-ERP/bff/tests/test_inqilab_asset_entitlement.py) | Replaced all 8 placeholder skips with real disposable PostgreSQL + FastAPI BFF `TestClient` tests (`17/17 passed, 0 skipped`) |
| [bff/tests/test_phase7_closure_security.py](file:///d:/Erasyntech-ERP/bff/tests/test_phase7_closure_security.py) | Updated `_login_verified_admin` to return rotated `confirm.json()["csrf_token"]` (`3/3 passed`) |
| [bff/tests/test_cms_runtime_wiring.py](file:///d:/Erasyntech-ERP/bff/tests/test_cms_runtime_wiring.py) | `ERASYNTECH_TEST_PG_DSN` disposable DB support + `--no-sync`, `initdb.log` redirection fallback (`4/4 passed`) |
| [.github/workflows/ci.yml](file:///d:/Erasyntech-ERP/.github/workflows/ci.yml) | Added `BFF CMS runtime wiring tests (isolated process)` step in `proteus-tier` |
| [planning/implementation/OQ-013-TOTP-MFA-IMPLEMENTATION-REPORT.md](file:///d:/Erasyntech-ERP/planning/implementation/OQ-013-TOTP-MFA-IMPLEMENTATION-REPORT.md) | Updated documentation for CMS roles, self-service fix, and reset governance |

---

## 2. Security Checklist Results

1. **MFA authorization weakening:** None found. All 8 privileged roles require MFA with `.strip().lower()` normalization.
2. **Session fixation / rotation regressions:** Fixed. `_rotate_verified_session` issues a fresh 256-bit `session_id` + 192-bit `csrf_token`, revokes the old pre-MFA session immediately, and sets updated cookies on `/enroll/confirm`, `/verify`, and `/recover`.
3. **CSRF validation bypass:** None found. `require_mfa_self_service_session` uses `hmac.compare_digest` and rejects missing/wrong tokens with `403` (`csrf_denied`).
4. **Missing tenant isolation:** None found. `authorize_mfa_reset` rejects `cross_tenant_forbidden` whenever `actor_tenant_id not in target_tenant_ids` for non-`super_admin` actors.
5. **Insecure MFA reset authorization:** Fixed. Target directory lookup + role hierarchy + self-reset ban + fail-closed `403`/`404` enforced.
6. **Secret leakage:** None found. `get_account_metadata` omits `tryton_login` and credentials; audit logs redact sensitive keys; test fixtures use synthetic ephemeral keys/secrets only.
7. **Accidental production configuration changes:** None found. Only `.github/workflows/ci.yml` received an isolated `proteus-tier` test step targeting the disposable CI `postgres:18.6` service container.
8. **Unrelated edits in working tree:** Pre-existing uncommitted/untracked files from earlier sessions (`PRODUCT_CONSUMABLE_CREATE` in `security.py`, `frontend/src/app/*`, report files) were **not** modified by this closure task and remain separate.
9. **Weakened assertions / broad skips:** None introduced. Rather, `test_inqilab_production_04r.py` went from 1 skipped to 0 skipped in `.venv`, and `test_inqilab_asset_entitlement.py` ran 9 real PostgreSQL tests on a disposable DB (8 unconditional placeholders remain explicitly marked skipped).
10. **Dependency & CI regressions:** None. `cryptography>=42.0.0` is already declared in `bff/pyproject.toml` and installed by `.github/workflows/ci.yml`.

---

## 3. Security Findings by Severity

| Severity | Finding | Status |
|---|---|---|
| Critical / High | None remaining in task-scoped code | Closed |
| Medium | `C1`/`C2` & dual `super_admin` policy decisions | **APPROVED & ENFORCED** ([ERASYNTECH-MFA-OWNER-POLICY-DECISIONS.md](file:///d:/Erasyntech-ERP/planning/implementation/ERASYNTECH-MFA-OWNER-POLICY-DECISIONS.md)) |
| Low | All 8 placeholder tests in `bff/tests/test_inqilab_asset_entitlement.py` | **CLOSED** (`17/17 passed, 0 skipped`) |
| Info | Pre-existing uncommitted `PRODUCT_CONSUMABLE_CREATE` addition in `bff/erasyntech_bff/security.py` is outside MFA scope and should be committed in its own PR | Informational |
