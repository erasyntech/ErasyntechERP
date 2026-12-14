# CMS M1 Acceptance Closure & Final Status

**Date:** 2026-12-14  
**Branch:** `chore/phase7-ci-baseline` | **HEAD:** `3eaa05b` (Parent: `bacb18c`)  
**Verdict:** **CONDITIONALLY ACCEPTED** *(Core CMS M1 scope is verified; live browser E2E against a hosted BFF is deferred pending Render/BFF hosting. CMS M1 is not yet production-deployed.)*

---

## 1. Scope & Baseline Commits
- `bacb18c` — CMS M1 repository, SQL schema/rollback (`001_cms_core.sql`), `cms_routes.py`, and frontend CMS admin/preview components (23 files).
- `3eaa05b` — CMS M1 Shared BFF dependencies (`app.py`, `security.py`, `platform_permissions.py`, `media_scanner.py`, `test_cms_runtime_wiring.py`; 5 files).
- **Explicit Separation**: The remaining 20 Shared Dependencies, Group B (Inqilab M2, 40 files), and 206 Excluded files remain untouched and separate.

---

## 2. Acceptance Matrix

| # | Criterion | Status | Evidence Reference |
|---|---|---|---|
| 1 | CMS BFF imports & router mounting (`create_cms_router` in `app.py`) | **PASS** | `bff/tests/test_cms_runtime_wiring.py` (Task 21) |
| 2 | Session validation & invalid/expired/revoked session rejection | **PASS** | `bff/tests/test_cms_m1.py` (Task 21) |
| 3 | Tenant isolation & cross-tenant read/write denial | **PASS** | `bff/tests/test_cms_m1.py` (Task 21) |
| 4 | Author, Publisher & Admin RBAC separation (`PlatformPermission`) | **PASS** | `bff/tests/test_cms_m1.py` (Task 21) |
| 5 | CMS mutation audit events & fail-closed behavior | **PASS** | `bff/tests/test_cms_m1.py` (Task 21) |
| 6 | Media scanning & upload security (ClamAV unavailable/timeout/infected/oversized) | **PASS** | `platform/tests/test_cms_media_security.py` (Task 21) |
| 7 | CMS persistence across disposable PostgreSQL 18.7 restart | **PASS** | `test_bff_cms_persists_across_app_restart` in WSL (Tasks 17, 21) |
| 8 | Existing BFF authentication & Inqilab access regression | **PASS** | `bff/tests/test_auth_me_and_inqilab_access.py` (Task 21) |
| 9 | CMS frontend Vitest results (`cms-m1.test.tsx`, `cms-preview-ui.test.tsx`) | **PASS** | `vitest run` in `frontend/` (Tasks 1, 2B) |
| 10 | Live browser E2E against a hosted BFF | **DEFERRED** | No BFF is hosted on Render yet (`03-PLATFORM-CONNECTIVITY-AND-DEPLOYMENT-READINESS.md`) |

---

## 3. Exact Backend Verification Command & Result
```bash
wsl -d Ubuntu-ERP bash -lc "cd /mnt/d/Erasyntech-ERP && git rev-parse --short HEAD && git rev-parse --short HEAD^ && PYTHONPATH=platform:bff .venv-tryton-linux/bin/pytest bff/tests/test_cms_runtime_wiring.py bff/tests/test_cms_m1.py platform/tests/test_cms_media_security.py bff/tests/test_auth_me_and_inqilab_access.py"
```
- **Result**: **26 passed, 0 failed, 0 skipped, 0 errors** (23.26s).

---

## 4. Known Limitations & Deferred Items
- **Deferred Live Hosted-BFF Browser E2E**: Render BFF hosting is not configured yet, so live browser E2E against a hosted BFF is deferred and does not block local CMS M1 acceptance closure.
- **Production Readiness**: CMS M1 is **not** production-ready until Phase 7 external/governance gates (`08-PROJECT-OWNER-DECISION-REGISTER.md`), Render BFF hosting, and live staging verification are completed.

---

## 5. Project Owner Decision Required for Future Work
- Authorize push of `chore/phase7-ci-baseline` (`3eaa05b`) when ready, and separately authorize Render BFF staging setup before running live hosted-BFF E2E.
