# OQ-020 — Cross-Region Disaster Recovery Design

**Date:** 2026-12-04  
**Reconciliation with `OQ-017`:** RPO `<= 15 minutes`, RTO `<= 2 hours`

---

## 1. Cross-Region Backup, WAL Archiving & PITR Strategy

- **Primary (`ap-southeast-1`):** PostgreSQL `18.6` runs with `wal_level = replica`, `archive_mode = on`, `archive_timeout = 300` (5 minutes), archiving compressed WAL segments (`wal_compression = zstd`) to an encrypted Singapore S3 bucket.
- **Cross-Region Replication (`ap-southeast-1` -> `ap-south-1`):** S3 Cross-Region Replication (CRR) with Replication Time Control (RTC, 15-minute SLA) replicates WAL segments and daily `pg_basebackup` snapshots to the Mumbai S3 DR bucket encrypted with Mumbai's KMS CMK.
- **RPO Reconciliation (`<= 15 minutes`):** `archive_timeout = 300s` (5m) + S3 RTC (`<= 15m`) or streaming async standby in `ap-south-1` satisfies `RPO <= 15 minutes`.
- **RTO Reconciliation (`<= 2 hours`):** Pre-provisioned DR VPC + IaC compute launch + `pg_basebackup` restore/WAL replay + PgBouncer start + Route 53 DNS cutover targets `< 60–90 minutes` (within 2-hour RTO), subject to live staging DR drill verification.

## 2. Reproducible Cross-Region DR Test Plan (Pre-Phase 8 Staging)

1. Provision staging primary in `ap-southeast-1` and DR target in `ap-south-1` (only after explicit staging/Phase 8 authorization).
2. Seed `erasyntech_control` + two test tenant DBs (`Tenant A`, `Tenant B`) and write marker `T1`.
3. Confirm WAL segment replication to `ap-south-1` S3 bucket and SecretStore replication in `ap-south-1`.
4. Execute PITR restore to `T1` in `ap-south-1` using `deploy/staging/run_pitr_drill.sh`, switch BFF/PgBouncer to restored `ap-south-1` endpoint, verify zero cross-tenant leakage, and record measured cross-region RPO and RTO.
5. Verify failback procedure (re-sync `ap-south-1` -> `ap-southeast-1` before returning primary traffic).
