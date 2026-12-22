# Control Plane Verification Approval Checklist

**Date:** 2026-12-14  
**Branch:** `chore/phase7-ci-baseline` | **HEAD:** `3eaa05b`  
**Status:** **DOCUMENTATION ONLY — AWAITING PROJECT OWNER AUTHORIZATION**

---

## 1. Pre-Execution Checks (Before Any Connection)
- [ ] `ERASYNTECH_CONTROL_DSN` is available in the authorized execution environment (value never logged or printed).
- [ ] Exact Control Plane DB host, port, database name, and role are confirmed.
- [ ] Role has read-only (`SELECT`) permissions for verification.
- [ ] Sufficient disk space is available for a custom-format `pg_dump` archive.
- [ ] PostgreSQL client tools (`pg_dump`, `pg_restore`, `psql`) match or are compatible with the server version.

## 2. Backup Approval Gate
- [ ] Timestamped custom-format filename: `/tmp/control_plane_backup_<YYYYMMDDTHHMMSSZ>.dump` (`/tmp/control_plane_pre_fix.dump` preserved untouched).
- [ ] Credential-safe execution (env var / `.pgpass`, no CLI password).
- [ ] Non-empty file size verified (`> 0 bytes`) + SHA-256 checksum recorded.
- [ ] `pg_restore --list` succeeds.
- [ ] Separate disposable restore-test approved and executed before any future data correction.

## 3. Read-Only Verification Approval Gate
- [ ] Inspect tenant `ae72cf4b-9aa1-413d-a549-46dbba6945` in `tenants` and `tenant_connections` (`company_id` `98` vs `1`).
- [ ] Inspect `company.company` (`company_company`) in target operational DB.
- [ ] Inspect `MOD-04` (`00000000-0000-4000-8000-000000000004`) entitlement and check for duplicates/conflicts.

## 4. Separate Future Correction Gate (Explicitly Excluded Here)
- SQL `UPDATE`, `INSERT`, and `DELETE` are **NOT AUTHORIZED** by this checklist.
- Any `company_id` mapping or `MOD-04` entitlement correction requires **separate Project Owner approval** after backup & read-only evidence are reviewed.

## 5. Stop Conditions & Risk Assessment
- **Stop Immediately If:** `ERASYNTECH_CONTROL_DSN` points to an unexpected/production DB, `pg_dump` produces 0 bytes, or `pg_restore --list` fails.
- **Risk:** Low (read-only `SELECT` + `pg_dump` only).

## 6. Project Owner Sign-Off
- **Authorize Read-Only Verification & Backup:** `[ ] Approve  [ ] Defer` | **Date:** `__________`
- **Authorize Disposable Restore-Test:** `[ ] Approve  [ ] Defer` | **Date:** `__________`
