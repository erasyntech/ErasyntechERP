# Read-Only Database Access & Backup Verification Procedure

**Date:** 2026-12-14  
**Branch:** `chore/phase7-ci-baseline` | **HEAD:** `3eaa05b`  
**Mode:** Preparation & Procedure Only (no DB connection, no SQL execution, no `pg_dump` executed).

---

## 1. Database Identification Evidence
- **Control Plane DSN Variable:** `ERASYNTECH_CONTROL_DSN` (from `bff/.env.example`; actual host/port/role/DB name **NOT VERIFIED** without authorized runtime env).
- **Target Operational DB Variables:** `ERASYNTECH_TENANT_DB_HOST`, `ERASYNTECH_TENANT_DB_PORT`, `ERASYNTECH_TENANT_DB_PREFIX`, `ERASYNTECH_TENANT_DB_SSL_MODE`.
- **Rule:** Do not assume local port `5433` is the authoritative Control Plane DB; verify `ERASYNTECH_CONTROL_DSN` target host/DB at execution time.

## 2. Required Read-Only Permissions
- **Control Plane DB:** `SELECT` on `tenants`, `tenant_connections`, and `tenant_entitlements` (or equivalent entitlement table).
- **Target Operational DB:** `SELECT` on `company_company` (Tryton `company.company` table).

## 3. Secure Connection Preparation
- Supply credentials via environment variables (`PGPASSWORD` / `ERASYNTECH_CONTROL_DSN` / `.pgpass` with `0600` permissions) — never pass passwords on the CLI or commit them.

## 4. Backup Procedure (For Future Authorized Execution)
- Do **not** overwrite `/tmp/control_plane_pre_fix.dump` (0 bytes, invalid).
- Use a new timestamped custom-format archive:
  ```bash
  pg_dump "$ERASYNTECH_CONTROL_DSN" --format=custom --no-owner --no-acl --file="/tmp/control_plane_backup_$(date -u +%Y%m%dT%H%M%SZ).dump"
  ```
- Record command exit status (`0`), timestamp, and `ls -lh` file size (> 0 bytes).

## 5. Backup Verification & Restore-Test Requirements
- **Archive Readability:** `pg_restore --list "/tmp/control_plane_backup_<ts>.dump" | head -n 30`
- **Why Listing Alone Is Insufficient:** `pg_restore --list` only reads the archive table of contents; it does not prove schema constraints, extensions, or data rows restore cleanly.
- **Separate Restore-Test Procedure (Future Authorization):** Create a disposable database (`createdb control_plane_restore_test_<ts>`), run `pg_restore --dbname=control_plane_restore_test_<ts> <dump>`, verify row counts, then drop the disposable database.

## 6. Read-Only Verification SQL Templates (Not Executed)

### A. Tenant / Company Mapping (`ae72cf4b-9aa1-413d-a549-46dbba6945`)
```sql
-- Control Plane DB:
SELECT id, slug, status, company_id FROM tenants WHERE id = 'ae72cf4b-9aa1-413d-a549-46dbba6945';
SELECT tenant_id, db_name, company_id, status FROM tenant_connections WHERE tenant_id = 'ae72cf4b-9aa1-413d-a549-46dbba6945';

-- Target Operational DB:
SELECT id, party, currency FROM company_company ORDER BY id;
```

### B. MOD-04 Entitlement (`00000000-0000-4000-8000-000000000004`)
```sql
-- Control Plane DB:
SELECT id, tenant_id, module_id, status, created_at
FROM tenant_entitlements
WHERE tenant_id = 'ae72cf4b-9aa1-413d-a549-46dbba6945'
  AND module_id = '00000000-0000-4000-8000-000000000004';
```

## 7. Remaining Blockers & Separate Approvals Required
- **Blockers:** Authorized `ERASYNTECH_CONTROL_DSN` and target DB credentials not available in this session.
- **Separate PO Approvals Required For:** (1) Live read-only DB access, (2) `pg_dump` backup execution, (3) Disposable restore-test execution, and (4) Any future SQL data correction.
