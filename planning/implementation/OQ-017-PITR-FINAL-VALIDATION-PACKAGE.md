# OQ-017 — PITR Restore Drill Final Validation Package

**Date:** 2026-12-05  
**Approved Recovery Objectives:** `RPO <= 15 minutes` (900s), `RTO <= 2 hours` (7200s) (`01-PHASE-7-GOVERNANCE-RECONCILIATION.md`)  
**Status:**
- **Recovery objectives approved:** YES (Project Owner approved)
- **Staging PITR configuration & script prepared:** YES (`deploy/staging/postgresql-pitr.conf`, `deploy/staging/run_pitr_drill.sh`)
- **Staging PITR drill executed & evidenced:** **NO — OPEN** (blocked by missing Linux PostgreSQL staging environment; `run_pitr_drill.sh` NOT executed)

---

## 1. Script Safety & Isolation Review

- `deploy/staging/run_pitr_drill.sh` creates an isolated temporary directory `/tmp/erasyntech_pitr_drill_<epoch>` with separate `pgdata_primary` (port `55432`) and `pgdata_restored` (port `55433`), `BASEBACKUP`, and `WAL_ARCHIVE`.
- **Non-Destructive Guarantee:** It does **not** touch port `5432`, existing PGDATA directories, or any real customer/control database, and stops both temporary clusters and removes `$DRILL_DIR` at completion.
- `deploy/staging/postgresql-pitr.conf` configures `wal_level = replica`, `archive_mode = on`, `archive_timeout = 300` (5 minutes <= 15m RPO), `full_page_writes = on`, and `wal_compression = zstd`.

---

## 2. PITR Execution & Measurement Procedure (When Authorized on Linux Staging)

1. **Pre-Flight Check:** Confirm target host is isolated Linux staging (never production) and ports `55432`/`55433` are unused.
2. **Baseline & Archive:** Initialize primary, enable WAL archiving, seed `erasyntech_drill`, and take `pg_basebackup`.
3. **Recovery Point (`T1`) & Fault (`T2`):** Record `T1 = SELECT clock_timestamp();` after committing known good row, switch WAL, then execute destructive `DELETE` (`T2`) and switch WAL.
4. **Restore & Measure RTO:** Record `START_RTO`, restore basebackup to `$PGDATA_RESTORE`, write `recovery.signal` with `recovery_target_time = '$T1'` and `recovery_target_action = 'promote'`, start restored cluster, and record `END_RTO`.
5. **Integrity & App Verification:** Verify `SELECT * FROM pitr_probe;` returns `before_t1`, run BFF `/api/v1/ready` against restored DB, and verify zero cross-tenant leakage.
6. **Cleanup / Rollback:** Stop both temporary clusters (`pg_ctl stop`) and delete `$DRILL_DIR`.

---

## 3. Mandatory PITR Drill Evidence Template

| Evidence Field | Recorded Value |
|---|---|
| Backup Identifier / `pg_basebackup` Path | `____________________` |
| Recovery Target Timestamp (`T1`) | `____________________` |
| Destructive Event Timestamp (`T2`) | `____________________` |
| Restore Start Timestamp (`START_RTO`) | `____________________` |
| Restore Completion Timestamp (`END_RTO`) | `____________________` |
| Measured RPO (Data-Loss Interval <= 15m) | `____________________` |
| Measured RTO (`END_RTO - START_RTO` <= 2h) | `____________________` |
| Database Integrity Verification Result | `____________________` |
| Application Health Check (`/api/v1/ready`) Result | `____________________` |
| Test Operator | `____________________` |
| Independent Reviewer / Approval Reference | `____________________` |
