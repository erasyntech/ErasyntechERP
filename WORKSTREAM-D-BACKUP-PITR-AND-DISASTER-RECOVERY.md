# Workstream D — Backup, PITR and Disaster Recovery

## Status: BLOCKED — AWAITING EXTERNAL PREREQUISITES AND AUTHORIZATION

### 1. Executive Summary
Approved targets: RPO ≤ 15 minutes, RTO ≤ 2 hours. Architecture direction: Singapore primary (ap-southeast-1), Mumbai DR (ap-south-1). These are design targets, not proof of working recovery. No PITR drills executed. No AWS resources accessed.

### 2. Design Targets ( documented, not validated )

| Target | Value | Status |
|---|---|---|
| **RPO** | ≤ 15 minutes | Design target only |
| **RTO** | ≤ 2 hours | Design target only |
| **Primary Region** | ap-southeast-1 (Singapore) | Design target |
| **DR Region** | ap-south-1 (Mumbai) | Design target |

### 3. Backup Architecture (documented, not implemented)

| Component | Design | Status |
|---|---|---|
| Backup frequency | Not specified in design | NOT IMPLEMENTED |
| WAL archiving | `deploy/staging/postgresql-pitr.conf` referenced | HEADERS ONLY; not executed |
| Retention | Not specified | NOT IMPLEMENTED |
| Encryption | Not specified | NOT IMPLEMENTED |
| Backup integrity | Not verified | NOT VERIFIED |
| Point-in-time recovery | Design targets only (RPO ≤ 15m, RTO ≤ 2h) | NOT TESTED |
| Replication assumptions | Singapore primary → Mumbai DR | Design direction only |
| DNS and endpoint switching | Not designed | NOT DESIGNED |
| Application recovery | Not designed | NOT DESIGNED |
| Tenant-level recovery | Not designed | NOT DESIGNED |
| Data consistency | Not addressed | NOT ADDRESSED |
| Recovery authorization | Not defined | NOT DEFINED |
| Monitoring and alerting | Not designed | NOT DESIGNED |

### 4. Authorized Work (within existing authorization)
I may:
- Review existing backup configuration headers (`deploy/staging/postgresql-pitr.conf`)
- Document the PITR drill script (`scripts/oq017_pitr_drill.py` — exists, not executed)
- Document the DR design direction (ap-southeast-1 → ap-south-1)
- Prepare PITR runbook (documentation only, no execution)
- Prepare regional DR runbook (documentation only)
- Prepare backup verification checklist (for future authorization)
- Prepare recovery dependency map (design-level only)
- Prepare RPO/RTO measurement procedure (procedural, not executed)
- Prepare tenant recovery procedure (design-level only)
- Prepare failure scenario matrix (design-level only)
- Prepare recovery evidence template (template only)
- Prepare rollback and failback procedure (design-level only)
- Prepare recovery ownership matrix (design-level only)

I may NOT:
- Run PITR drills
- Access AWS resources
- Change replication
- Provision regional infrastructure
- Perform failover
- Modify production backups
- Claim RPO/RTO compliance without measured evidence

### 5. PITR Drill Script (read-only inspection)
`scripts/oq017_pitr_drill.py` exists, **not executed here**:
- Design: Linux staging host with PostgreSQL 18.6 binaries (initdb/pg_basebackup/psql)
- WAL archiving + base-backup retention per `deploy/staging/postgresql-pitr.conf`
- Isolated restore target cluster (separate data dir/host — never-touch-dev-cluster pattern)
- Procedure: initialise disposable primary → apply control migrations (001–004) → baseline backup → timed transaction T1 (marker tenant row) → WAL advances past T1 → destructive event T2 (simulated) → restore to T1 via PITR → integrity checks (marker present, post-T1 absent, migration ledger checksums intact, counts/hash totals) → measure RPO (data-loss window vs T1) and RTO (restore-start→verified-ready wall time)
- **Local evidence**: Previously drilled RTO 7.392s (local, not staging)

### 6. Regional DR Design Direction (read-only)
- **Primary**: ap-southeast-1 (Singapore)
- **DR**: ap-south-1 (Mumbai)
- **Legal constraint**: Singapore→Mumbai cross-border transfer requires PDPA 2026 cross-border sign-off (H2) before any real data path validated
- **Staging drill may precede only if counsel confirms synthetic-data drills need no transfer approval**

### 6. Required Deliverables (documentation only, for future authorization)
1. PITR runbook — steps, dependencies, evidence collection
2. Regional DR runbook — failover/failback procedure, DNS switching
3. Recovery dependency map — what depends on what across regions
4. Backup verification checklist — how to verify backup integrity
5. RPO/RTO measurement procedure — how to measure RPO/RTO in practice
6. Tenant recovery procedure — per-tenant recovery steps
7. Failure scenario matrix — identified failure modes + recovery steps
8. Recovery evidence template — standardized evidence capture format
9. Rollback and failback procedure — how to reverse a DR drill
10. Recovery ownership matrix — who owns each recovery step

### 7. Authorization Gate
**BLOCKED** — PITR drill and DR validation require:
- Linux staging host with PostgreSQL 18.6 binaries
- Separate external-operations authorization (host, window, credentials, data classification = synthetic only)
- PDPA 2026 cross-border legal sign-off (H2) before real-data validation
- Measured RPO/RTO evidence (not design targets alone)

### 8. Status Summary
**Workstream D**: BLOCKED — PITR drill and DR validation AWAITING external environment + staging authorization + PDPA legal sign-off. No Linux staging host accessed. No AWS resources accessed. No PITR drills executed. No regional DR drills performed. No RPO/RTO measurements taken. Design targets documented but not validated.

---
*End of WORKSTREAM-D-BACKUP-PITR-AND-DISASTER-RECOVERY.md*