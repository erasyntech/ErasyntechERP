# OQ-020 — Regional Disaster Recovery Final Validation Package

**Date:** 2026-12-05  
**Approved Architecture (Architecture-Only):** AWS Singapore Primary (`ap-southeast-1`) -> AWS Mumbai DR (`ap-south-1`)  
**Status:**
- **Regional architecture approved:** YES (architecture-only)
- **Staging DR failover drill:** **OPEN** (AWS CLI / staging environment unavailable; no AWS resources created)
- **Bangladesh cross-border legal sign-off:** **OPEN** (no legal authorization claimed for cross-border personal data transfer)

---

## 1. Regional Topology & Dependency Map

```mermaid
flowchart LR
  subgraph Primary["Primary Region: AWS Singapore (ap-southeast-1)"]
    BFF1["BFF / Tryton App Tier"]
    PG1["PostgreSQL Control + Tenant DBs"]
    SM1["AWS Secrets Manager + KMS CMK (ap-southeast-1)"]
    WAL1["Automated Backups & WAL Archive"]
    BFF1 --> PG1
    BFF1 --> SM1
    PG1 --> WAL1
  end

  subgraph DR["DR Region: AWS Mumbai (ap-south-1)"]
    WAL2["Cross-Region Snapshot / Backup Copy"]
    PG2["Restored PostgreSQL Control + Tenant DBs"]
    SM2["AWS Secrets Manager + KMS CMK (ap-south-1)"]
    BFF2["Standby BFF / Tryton App Tier"]
    WAL1 -. "Cross-Region Replication" .-> WAL2
    WAL2 --> PG2
    BFF2 --> PG2
    BFF2 --> SM2
  end
```

---

## 2. Failure Scenarios & Recovery Sequence

- **Scenario 1 (Primary AZ / Single-DB Failure):** Recover within `ap-southeast-1` via `OQ-017` PITR / Multi-AZ failover.
- **Scenario 2 (Full `ap-southeast-1` Regional Outage):**
  1. Declare regional DR incident (Project Owner + SRE Lead).
  2. Promote/restore Control DB and active Tenant DBs in `ap-south-1` from latest replicated snapshot + WAL.
  3. Verify `ap-south-1` `AwsSecretsManagerStore` (`ERASYNTECH_AWS_REGION=ap-south-1`) and KMS key access (note: cross-region ARN references are rejected by `parse_secretsmanager_reference` — DR secrets must use `ap-south-1` ARNs/names).
  4. Invalidate all prior session tokens (`TB-06` shared store) and rotate compromised credentials if needed.
  5. Update `database_connection_registry` endpoints in DR Control DB (within authorized DR runbook), start BFF/Tryton in `ap-south-1`, verify `/api/v1/ready`, and switch DNS/endpoint routing.
- **RPO / RTO Measurement:** Measure `T_last_replicated_tx` vs outage time (`RPO <= 15m`) and total cutover time (`RTO <= 2h`).
- **Failback & Rollback:** Re-establish replication from `ap-south-1` back to `ap-southeast-1`, drain writes during maintenance window, verify row counts/checksums, and switch DNS back.

---

## 3. Prerequisites & Unresolved Assumptions

- **Secrets & IAM:** Separate KMS CMK and Secrets Manager secrets in `ap-south-1`; IAM workload role least-privilege policy (`deploy/aws/iam-secretsmanager-policy-template.json` parameterized for `ap-south-1`).
- **Cross-Border Legal Questions for Qualified BD Counsel:**
  1. Does replicating tenant ERP + PII data from Singapore (`ap-southeast-1`) to Mumbai (`ap-south-1`) satisfy Bangladesh cross-border data-transfer rules and PDPA 2026 requirements?
  2. Are customer contractual disclosures/consents required before enabling cross-region DR replication?

---

## 4. DR Drill Evidence Checklist (All Items OPEN)

- [ ] Staging `ap-southeast-1` -> `ap-south-1` snapshot/WAL copy verified
- [ ] DR Control DB + sample Tenant DB restored in `ap-south-1`
- [ ] `ap-south-1` `AwsSecretsManagerStore` retrieval verified (no cross-region ARN mismatch)
- [ ] BFF `/api/v1/ready` & tenant isolation verified in `ap-south-1`
- [ ] Measured RPO <= 15m and RTO <= 2h recorded
- [ ] Qualified Bangladesh legal cross-border sign-off obtained
