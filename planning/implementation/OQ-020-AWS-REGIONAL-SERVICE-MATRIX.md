# OQ-020 — AWS Regional Service Availability Matrix

**Date:** 2026-12-04  
**Regions:** `ap-southeast-1` (Singapore Primary) vs `ap-south-1` (Mumbai DR)

---

| Capability | AWS Service | `ap-southeast-1` (Singapore) | `ap-south-1` (Mumbai) | Notes |
|---|---|---|---|---|
| **Compute (BFF / Tryton / Next.js)** | EC2 / ECS Fargate | Available (Multi-AZ) | Available (Multi-AZ) | Pilot-light / standby scaling in DR |
| **PostgreSQL 18.6 & PgBouncer** | Self-managed EC2/EBS or RDS (when PG 18.6 supported) | Available | Available | Preserves `PG-COMPAT` (`18.6` baseline) & `pool_mode=session` |
| **Secret Management (`OQ-014`)** | AWS Secrets Manager | Available | Available | Cross-region secret replication with region-local KMS CMK |
| **Encryption Keys** | AWS KMS | Available | Available | Separate regional CMKs (KMS keys are region-scoped) |
| **WAL & Base Backup Storage** | Amazon S3 + Cross-Region Replication (CRR) | Available | Available | SSE-KMS encrypted WAL + daily base backups |
| **DNS & Failover Routing** | Amazon Route 53 | Global | Global | Health-checked failover routing (only on approved DR event) |
| **Audit & Monitoring** | CloudTrail / CloudWatch | Available | Available | Retains 7-year audit logs (`OQ-015`) |
