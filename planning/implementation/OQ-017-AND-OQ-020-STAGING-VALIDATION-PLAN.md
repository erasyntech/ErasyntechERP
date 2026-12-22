# OQ-017 & OQ-020 — Staging PITR & Cross-Region DR Validation Plan

**Date:** 2026-12-05  
**Status:** **`OPEN — BLOCKED BY MISSING EXTERNAL STAGING & AWS ACCESS`**

---

## 1. Preserved Approvals
- **`OQ-017`**: Recovery objectives **`RPO <= 15 minutes`** and **`RTO <= 2 hours`** are **`APPROVED`**.
- **`OQ-020`**: Regional architecture **`ap-southeast-1` (Singapore Primary)** + **`ap-south-1` (Mumbai DR)** is **`APPROVED (Architecture Only)`**.

## 2. Environment & Access Blockers (2026-12-05)
- `aws` CLI is absent (`AWS:False`); no non-production staging AWS account, IAM role, KMS key, S3/WAL backup bucket, or Linux staging PostgreSQL host is accessible from this workstation.
- `deploy/staging/run_pitr_drill.sh` requires a Linux host with `initdb`, `pg_ctl`, `pg_basebackup`, and `psql`.

## 3. Required Staging PITR Plan (`OQ-017`)
1. Designate an isolated non-production Linux staging PostgreSQL `18.6` cluster (`postgresql-pitr.conf`, `archive_timeout = 300s`).
2. Verify `pg_basebackup` + continuous WAL archive continuity and rollback safety.
3. Execute `deploy/staging/run_pitr_drill.sh` against the disposable staging cluster, measuring actual RPO and RTO and validating restored tenant DB integrity.

## 4. Required Cross-Region DR Plan (`OQ-020`)
1. Provision authorized **non-production staging** resources in `ap-southeast-1` and `ap-south-1` (no production resources).
2. Verify cross-region WAL/snapshot replication, Secrets Manager (`ap-south-1` replica), IAM permissions, and DNS failover.
3. Obtain PDPA 2026 cross-border legal sign-off (`OQ-020-DATA-RESIDENCY-LEGAL-CHECKLIST.md`) and execute a non-production failover drill.
