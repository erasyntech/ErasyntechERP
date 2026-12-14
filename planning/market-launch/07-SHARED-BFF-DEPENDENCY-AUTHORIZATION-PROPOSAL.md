# Shared BFF Dependencies Review & Authorization Proposal (CMS M1)

**Date:** 2026-12-14  
**Branch:** `chore/phase7-ci-baseline` | **HEAD:** `bacb18c`  
**Mode:** Read-Only Technical Review & Proposal  
**Final Verdict:** **READY FOR PROJECT OWNER APPROVAL**

---

## 1. Dependency Mapping

`bff/erasyntech_bff/cms_routes.py` (committed in `bacb18c`) depends on the following four Shared BFF files (currently **HOLD**):

| Shared File | Imported / Used Symbols | Role in CMS M1 |
|---|---|---|
| `bff/erasyntech_bff/app.py` | `create_cms_router` (line 41), `app.include_router(create_cms_router(sessions=sessions, cms_service=resolved_cms_service))` (line 2389) | Mounts CMS router into FastAPI BFF app and injects `sessions` + `cms_service`. |
| `bff/erasyntech_bff/security.py` | `SessionRecord`, `SessionStoreProtocol`, `emit_audit_event` | Session validation, tenant context extraction, and append-only audit logging. |
| `bff/erasyntech_bff/platform_permissions.py` | `PlatformPermission` | Role/permission checks for CMS authoring, publishing, and admin actions. |
| `bff/erasyntech_bff/media_scanner.py` | ClamAV upload scanner (`CMS_CLAMD_*` env config) | Malware/size scanning for CMS media uploads (fail-closed when scanner unavailable). |

- **Circular Import Risk**: Low — `app.py` imports `create_cms_router` from `cms_routes.py`, while `cms_routes.py` imports only from `security.py` and `platform_permissions.py` (no back-import to `app.py`).
- **Runtime Wiring Gap**: Because these 4 files are unstaged (**HOLD**), `bacb18c` alone does not yet wire `create_cms_router` in a clean checkout.

---

## 2. Security Review
- **Authentication & Authorization**: Enforced via `SessionStoreProtocol` + `PlatformPermission` dependencies on admin/authoring routes.
- **Tenant Isolation**: `SessionRecord` binds requests to server-verified tenant/organization context; cross-tenant access is denied.
- **Media Upload Security**: `media_scanner.py` enforces size limits and ClamAV scanning; fail-closed behavior prevents unscanned uploads from being persisted.
- **Audit Logging**: `emit_audit_event` records CMS mutations and access events.

---

## 3. Compatibility
- **Existing BFF & ERP Routes**: `create_cms_router` is mounted under its own router prefix without altering existing ERP/Tryton routes.
- **Inqilab M2 Baseline**: Preserved untouched; no `asset_*` or Inqilab workspace files are modified by this proposal.

---

## 4. Testing Plan
- **CMS Route Integration**: `bff/tests/test_cms_m1.py`, `bff/tests/test_cms_runtime_wiring.py`
- **Media Security**: `platform/tests/test_cms_media_security.py`
- **Persistence**: `platform/tests/test_cms_persistence.py`
- **Regression**: Existing BFF auth/tenant tests (`bff/tests/`).

---

## 5. Project Owner Approval Package
- **Exact Files in Scope (4 files only)**:
  1. `bff/erasyntech_bff/app.py`
  2. `bff/erasyntech_bff/security.py`
  3. `bff/erasyntech_bff/media_scanner.py`
  4. `bff/erasyntech_bff/platform_permissions.py`
- **Explicit Exclusions**: Group B (Inqilab M2, 40 files), remaining 20 Shared Dependencies, and all 206 Excluded files.
- **Rollback Strategy**: Single-commit revert (`git revert <commit>`) on `chore/phase7-ci-baseline` if any BFF regression is detected.
- **Implementation Sequence**:
  1. PO approves staging/commit of these 4 Shared BFF files.
  2. Stage & commit the 4 files on `chore/phase7-ci-baseline`.
  3. Run `pytest` on `bff/tests/test_cms_m1.py`, `bff/tests/test_cms_runtime_wiring.py`, and `platform/tests/test_cms_*.py`.

---

## 6. Executable Acceptance-Test Matrix

| Test ID / Name | Preconditions | Expected Result | Security Invariant Protected | Test File Location |
|---|---|---|---|---|
| `test_cms_router_mounted_clean_checkout` | BFF app initialized via `create_app()` | `create_cms_router` imported and mounted; `/api/v1/cms/*` routes registered | Clean-checkout runtime wiring | `bff/tests/test_cms_runtime_wiring.py` |
| `test_cms_invalid_expired_revoked_session` | Missing, expired, or revoked session cookie/token | HTTP `401 Unauthorized`; no CMS data returned | Fail-closed authentication | `bff/tests/test_cms_m1.py` |
| `test_cms_missing_tenant_context_denied` | Authenticated session without resolved `tenant_id` | HTTP `403 Forbidden` | Mandatory tenant context | `bff/tests/test_cms_m1.py` |
| `test_cms_cross_tenant_read_write_denied` | Authenticated Tenant A user requests/mutates Tenant B CMS resource | HTTP `403 Forbidden` or `404`; zero cross-tenant leakage | Tenant isolation | `bff/tests/test_cms_m1.py` |
| `test_cms_author_publisher_admin_rbac` | Author attempts publish/admin; Publisher attempts admin | HTTP `403 Forbidden` for unauthorized role transitions | Least-privilege RBAC (`PlatformPermission`) | `bff/tests/test_cms_m1.py` |
| `test_cms_audit_event_emitted_and_fail_closed` | CMS mutation executed; audit sink raises error in failure case | Audit event emitted on success; mutation fails closed if audit fails | Immutable auditability (`emit_audit_event`) | `bff/tests/test_cms_m1.py` |
| `test_media_clamav_unavailable_timeout_fail_closed` | ClamAV daemon unreachable or times out | Upload rejected (`503` / `422`); file not stored | Fail-closed malware scanning | `platform/tests/test_cms_media_security.py` |
| `test_media_infected_and_oversized_rejected` | EICAR/infected payload or file > `CMS_CLAMD_MAX_BYTES` | Upload rejected (`422` / `413`); zero persistence | Malware & resource-exhaustion protection | `platform/tests/test_cms_media_security.py` |
| `test_bff_erp_and_inqilab_m2_regression` | Existing BFF + Inqilab M2 test suites | All existing tests pass with 0 regressions | Backward compatibility & M2 freeze | `bff/tests/test_m2_1_*.py`, `bff/tests/test_auth_me_and_inqilab_access.py` |

## 7. Execution Order, Pass Criteria & Governance Boundaries
- **Exact 4-File Change Boundary**: Only `app.py`, `security.py`, `media_scanner.py`, and `platform_permissions.py` in `bff/erasyntech_bff/`.
- **Explicit Exclusions**: The remaining 20 Shared Dependencies, Group B (Inqilab M2), and all 206 Excluded files remain untouched. No production deployment, DB migration, or infrastructure work.
- **Execution Order & Pass Criteria**:
  1. `pytest bff/tests/test_cms_runtime_wiring.py bff/tests/test_cms_m1.py` — **100% pass, 0 skipped**.
  2. `pytest platform/tests/test_cms_media_security.py platform/tests/test_cms_persistence.py` — **100% pass, 0 skipped**.
  3. `pytest bff/tests/test_auth_me_and_inqilab_access.py bff/tests/test_m2_1_*.py` — **100% pass, 0 regressions**.
- **Rollback Safeguards**: If any test fails, revert the single 4-file commit (`git revert <commit>`) on `chore/phase7-ci-baseline` without touching `bacb18c` or Inqilab M2.
