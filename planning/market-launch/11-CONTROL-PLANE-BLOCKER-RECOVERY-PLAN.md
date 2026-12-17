# Control Plane Blocker Recovery Plan

**Date:** 2026-12-14  
**Branch:** `chore/phase7-ci-baseline` | **HEAD:** `3eaa05b`  
**Mode:** Read-Only Investigation & Recovery Planning  

---

## 1. Tenant / Company Mapping Evidence (`ae72cf4b-9aa1-413d-a549-46dbba6945`)
- **Status:** **NOT VERIFIED** (live Control Plane and Supabase DB credentials are unavailable in this read-only session).
- **Reported Mismatch:** Local Control Plane `company_id = 98` vs. Supabase test DB `company.company.id = 1`.
- **Runtime Impact:** `platform/erasyntech_control/resolution.py` and `bff/erasyntech_bff/` consume `tenants` / `tenant_connections` to resolve `company_id` for Tryton queries; a mismatch will **BLOCK** company-scoped operations.
- **Required Read-Only Verification (Pre-Fix):** Query `tenants` and `tenant_connections` in the Control Plane DB and `company_company` in the target Supabase DB using authorized credentials to confirm which `company_id` is authoritative.

## 2. MOD-04 Entitlement Evidence (`00000000-0000-4000-8000-000000000004`)
- **Status:** **NOT VERIFIED** (live Control Plane DB credentials unavailable).
- **Consumer:** `platform/erasyntech_control/entitlements.py` and `bff/erasyntech_bff/platform_permissions.py`.
- **Required Read-Only Verification (Pre-Fix):** Confirm whether an active, non-duplicate entitlement row links `ae72cf4b-9aa1-413d-a549-46dbba6945` to `00000000-0000-4000-8000-000000000004`.

## 3. Control Plane DB & Backup Recovery Plan
- **Previous Backup (`/tmp/control_plane_pre_fix.dump`):** **BLOCKED / INVALID** (0 bytes; `pg_dump` authentication failed). Must **never** be treated as a valid backup.
- **Recovery Plan (Requires Authorized Credentials):**
  1. Identify the exact Control Plane DSN via `ERASYNTECH_CONTROL_DSN` (never log/commit).
  2. Run `pg_dump --format=custom --file=<non-empty-path>` and verify file size > 0 bytes and `pg_restore --list` succeeds.
  3. Test-restore into a **disposable** database before any data correction.

## 4. Proposed Correction & Rollback Plan (Subject to Evidence & PO Approval)
- **Proposed Correction:** Only after a verified non-empty backup and read-only confirmation of `company.company.id` in the target DB, update the Control Plane `company_id` mapping (and/or `MOD-04` entitlement) in a single transaction.
- **Rollback Plan:** Restore the verified pre-fix `pg_dump` custom archive into the Control Plane DB if any regression occurs.

## 5. Precondition Checklist & Remaining Blockers
- [ ] Authorized read-only DB credentials available.
- [ ] Non-empty, `pg_restore --list`-verified Control Plane backup obtained.
- [ ] Authoritative `company_id` and `MOD-04` status verified.
- [ ] Separate Project Owner approval granted before any `UPDATE`/`INSERT`.
