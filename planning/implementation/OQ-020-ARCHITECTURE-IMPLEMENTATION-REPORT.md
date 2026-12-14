# OQ-020 — AWS Singapore Primary + Mumbai DR Architecture Report

**Date:** 2026-12-04  
**Approved Topology:** Primary = `ap-southeast-1` (Singapore), DR = `ap-south-1` (Mumbai)  
**Status:** **`ARCHITECTURE & PREPARATION COMPLETE`** *(No AWS resources provisioned; Phase 8 NOT AUTHORIZED)*

---

## 1. Regional Topology Overview

- **Primary Region (`ap-southeast-1`, Singapore):**
  - Multi-AZ VPC hosting Next.js Frontend, FastAPI BFF (`4+` workers with sticky/shared session store per `TB-06`), Tryton `8.0.15` WSGI/worker tier (`ADR-003` hybrid shared + dedicated tiers), PgBouncer (`pool_mode = session`), and PostgreSQL `18.6` (`erasyntech_control` + per-tenant databases).
  - `AwsSecretsManagerStore(region_name="ap-southeast-1")` (`OQ-014`) with regional KMS CMK.
- **Disaster Recovery Region (`ap-south-1`, Mumbai):**
  - Warm/pilot-light DR VPC with encrypted cross-region PostgreSQL `18.6` base backups + WAL archive replication, regional `AwsSecretsManagerStore(region_name="ap-south-1")` replica secrets with Mumbai KMS CMK, and IaC-ready compute/PgBouncer templates.

## 2. Tenant Isolation & Recovery Consistency

- Every tenant database (`D-02`) and `erasyntech_control` replicates encrypted WAL/snapshots consistently; `database_connection.host` and `encrypted_password_ref` in `erasyntech_control` are updated during DR promotion to point to Mumbai endpoints without breaking database-per-tenant isolation.
- Cross-region ARN mismatches in `secretsmanager://` references fail closed (`parse_secretsmanager_reference`).
