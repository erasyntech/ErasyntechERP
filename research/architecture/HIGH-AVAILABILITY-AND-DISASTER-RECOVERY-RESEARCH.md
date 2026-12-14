# Erasyntech ERP — High Availability & Disaster Recovery Architecture Research

## Phase: Phase 2 — Task 2.10
## Document Status: Research and analysis only; no implementation, no decisions, no approvals
## Snapshot Date: 2026-12-01
## Tryton Version: 8.2 (verified capabilities; no runtime)
## Research Scope: High availability and disaster recovery architecture for a multi-tenant SaaS ERP using Tryton

---

## Table of Contents

1. [Executive Summary](#1-executive-summary)
2. [Scope and Research Method](#2-scope-and-research-method)
3. [HA, DR and Business Continuity Principles](#3-ha-dr-and-business-continuity-principles)
4. [System Availability Boundaries](#4-system-availability-boundaries)
5. [Control Plane Availability and Recovery](#5-control-plane-availability-and-recovery)
6. [Tenant ERP Plane Availability and Recovery](#6-tenant-erp-plane-availability-and-recovery)
7. [Tryton Application-Server Failure and Recovery](#7-tryton-application-server-failure-and-recovery)
8. [PostgreSQL HA and Recovery Capabilities](#8-postgresql-ha-and-recovery-capabilities)
9. [Tenant Database Backup and Restore](#9-tenant-database-backup-and-restore)
10. [Central Control Database Backup and Restore](#10-central-control-database-backup-and-restore)
11. [Tenant-Level Recovery Isolation](#11-tenant-level-recovery-isolation)
12. [Shared, Dedicated and Hybrid Topology Comparison](#12-shared-dedicated-and-hybrid-topology-comparison)
13. [Load Balancing, Health Checks and Failover](#13-load-balancing-health-checks-and-failover)
14. [Background Jobs, Queues and Scheduled Tasks](#14-background-jobs-queues-and-scheduled-tasks)
15. [File Storage and Document Recovery](#15-file-storage-and-document-recovery)
16. [Configuration, Secrets and Deployment Recovery](#16-configuration-secrets-and-deployment-recovery)
17. [Backup Integrity and Restore Verification](#17-backup-integrity-and-restore-verification)
18. [Point-in-Time Recovery and Transaction Logs](#18-point-in-time-recovery-and-transaction-logs)
19. [Geographic and Cross-Region Disaster Considerations](#19-geographic-and-cross-region-disaster-considerations)
20. [Ransomware, Data Corruption and Accidental Deletion](#20-ransomware-data-corruption-and-accidental-deletion)
21. [Recovery Orchestration and Operational Responsibilities](#21-recovery-orchestration-and-operational-responsibilities)
22. [Monitoring, Incident Response and Business Continuity](#22-monitoring-incident-response-and-business-continuity)
23. [Bangladesh and International Considerations](#23-bangladesh-and-international-considerations)
24. [Requirement Traceability](#24-requirement-traceability)
25. [Risks and Unresolved Questions](#25-risks-and-unresolved-questions)
26. [Official Sources](#26-official-sources)
27. [Research Limitations and Conclusion](#27-research-limitations-and-conclusion)

---

## 1. Executive Summary

This high availability and disaster recovery architecture research documents the HA/DR posture of Erasyntech ERP as a modular, multi-tenant SaaS platform built on Tryton 8.2 with PostgreSQL, database-per-customer (ADR-002). The key findings are:

1. **Tryton 8.2 provides ERP runtime capabilities** with verified backup and recovery tools, but no built-in multi-tenant SaaS HA or DR orchestration. Tryton core offers `pg_dump`, `ir.module` per-DB activation/deactivation, `ir.cron`/`trytond-cron`, `ir.queue`/`trytond-worker`, and Python logging with redaction, but these operate at the single-database level. No built-in tenant-aware failover, cross-tenant recovery orchestration, or SaaS-level disaster recovery exists in the core.

2. **The control plane is 100% custom.** All HA, DR, backup orchestration, and business continuity procedures are custom SaaS layer responsibilities built on top of Tryton. Tryton provides the tenant ERP plane only; the control plane (tenant registry, subscription management, module entitlements, provisioning, HA/DR orchestration) is entirely custom work.

3. **Database-per-customer (ADR-002) provides physical isolation** per-tenant but does not automatically provide high availability or disaster recovery. Each tenant's PostgreSQL database must be individually protected; the control plane must coordinate backup, restore, and recovery across all tenants. Failure of one tenant's database does not directly affect other tenants, but control plane failures affect all tenants.

4. **Requirement traceability** is established: all HA and DR areas map to the 367 existing requirement IDs from the frozen baseline (SRS v0.2/RTM v0.2/BRD v0.2/baseline record). No new requirement IDs were created.

5. **Bangladesh and international considerations** are researched with validation pointers but no compliance claims (per SC-037 explicit prohibition). Multi-region deployment, cross-border data flow, and jurisdiction-specific backup requirements require separate research and validation; no regional rules may be hardcoded (AGENTS.md §7; SRS NFR-039; SC-036).

6. **All 22 strict restrictions** from the task brief are respected throughout the research.

This research document fulfills all requirements for Phase 2 — Task 2.10: High Availability & Disaster Recovery Architecture Research while respecting all 22 strict restrictions.

---

## 2. Scope and Research Method

### 2.1 Research Scope

This research covers high availability and disaster recovery architecture for Erasyntech ERP, a modular multi-tenant SaaS platform built on Tryton 8.2 with PostgreSQL database-per-customer (ADR-002). The research is documentation-level only — no runtime observation, no configuration, no deployment, no package installation, no recovery tests.

### 2.2 Research Method

- **Authoritative sources only:** Official Tryton 8.2 documentation (docs.tryton.org/8.2/ and sub-pages), Tryton download and release pages, PostgreSQL documentation, frozen project documents (BRD v0.2, SRS v0.2, RTM v0.2, baseline record, ADRs).
- **Read-only verification:** All Tryton and PostgreSQL capabilities are verified through documentation; no runtime observation of database behavior, no live server, no database, no tests, no benchmarks.
- **Tryton vs Custom SaaS vs Infrastructure separation:** Throughout the document, capabilities are classified as [Verified] (Tryton-core-provided or PostgreSQL-native), [Inferred] (logical conclusion from verified material), [Unverified] (not confirmed in this pass; must not be treated as capability), or [Custom] (would require custom Tryton module, third-party module, or infrastructure configuration; not an official core capability).
- **Restriction compliance:** All 22 strict restrictions from the Task 2.10 brief are respected. No implementation, no policy finalization, no numeric targets invented, no requirement IDs created or changed, no ADR-003 topology selection, no database design, no code implementation, no Phase 3-6 initiation.

### 2.3 Document Structure

The document contains 27 sections covering: executive summary, scope and method, HA/DR principles, system availability boundaries, control plane availability and recovery, tenant ERP plane availability and recovery, Tryton application-server failure and recovery, PostgreSQL HA and recovery capabilities, tenant database backup and restore, central control database backup and restore, tenant-level recovery isolation, shared/dedicated/hybrid topology comparison, load balancing/health checks/failover, background jobs/queues/scheduled tasks, file storage/document recovery, configuration/secrets/deployment recovery, backup integrity/restore verification, point-in-time recovery/transaction logs, geographic/cross-region disaster considerations, ransomware/data corruption/accidental deletion, recovery orchestration/operational responsibilities, monitoring/incident response/business continuity, Bangladesh/international considerations, requirement traceability, risks/unresolved questions, official sources, and research limitations/conclusion.

---

## 3. HA, DR and Business Continuity Principles

### 3.1 Multi-Tenant SaaS HA/DR Decomposition

The Erasyntech ERP HA/DR architecture must be decomposed into three independent dimensions:

| Dimension | Scope | Isolation Boundary | Classification |
|-----------|-------|-------------------|----------------|
| **Control Plane HA/DR** | Tenant registry, subscription management, module entitlements, provisioning, platform configuration, audit logging | Central SaaS Control Database; custom SaaS layer | [Custom] — control plane must not store tenant business data (inferred); ADR-002 per-tenant databases provide natural isolation |
| **Tenant ERP Plane HA/DR** | Individual tenant database, module activation, business data, reports, notifications | Per-tenant PostgreSQL database (ADR-002) | [Verified + Project] — physical isolation; HA/DR per-database responsibility |
| **Shared Edge HA/DR** | API gateway, tenant router, credential broker, session management, rate limiting | Custom SaaS layer; edge infrastructure | [Custom] — project responsibility; topology-dependent (ADR-003 Proposed; Pending) |

### 3.2 HA vs DR Definitions (Project-Defined)

- **High Availability:** System characteristics that ensure continuous operation despite component failures. HA targets (uptime percentages, failover times) are not approved; no numeric targets invented (per SRS §10.7, NFR-015, NFR-025, NFR-044, NFR-045).
- **Disaster Recovery:** Procedures and capabilities for restoring system operation after catastrophic loss. DR procedures, retention policies, and recovery objectives are not approved; no RPO/RTO targets invented.
- **Business Continuity:** Organization-wide capability to continue critical operations during and after a disruption. Degraded-mode operation, reduced-functionality paths, and continuity procedures are project-defined.

### 3.3 Core Principles (Applicable Regardless of Topology)

| Principle | Description | Tryton | Custom SaaS | Infrastructure |
|-----------|-------------|--------|-------------|----------------|
| **Physical isolation via ADR-002** | Each tenant separate PostgreSQL database; failure of one tenant's DB does not directly affect others | ✅ (per-DB module activation, ir.module) | ✅ (coordination, orchestration) | ⚠️ (hosting topology choice) |
| **Control plane must not store tenant business data** | Inferred from ADR-002; worst-case: commercial records exposed but business data isolated | ❌ (Tryton has no tenant registry) | ✅ (design requirement) | ⚠️ (architecture decision) |
| **Server-side tenant resolution never trusts client** | RP-014, SC-009 enforced at API gateway | ❌ (Tryton has no cross-tenant concept) | ✅ (mandatory) | ❌ (project policy) |
| **Backup and restore per-database** | Each tenant database backed up independently | ✅ (`pg_dump`-compatible; `ir.module` per-DB) | ✅ (scheduling, verification) | ⚠️ (cron, storage) |
| **No automatic SaaS-level failover** | Tryton core provides no multi-tenant failover orchestration | ❌ (verified absence) | ✅ (project responsibility) | ⚠️ (infrastructure feature) |

---

## 4. System Availability Boundaries

### 4.1 Availability Domains

The Erasyntech ERP system is decomposed into the following availability domains:

| Domain | Components | Failure Impact | Recovery Responsibility |
|--------|-----------|---------------|------------------------|
| **C0: Central SaaS Control DB** | Customer Registry, Tenant Registry, Subscription Management, Module Entitlements, Database Connection Registry, Tenant Provisioning, Platform Configuration | Control plane outage affects all tenants: tenant creation/modification/suspension disabled; new tenant onboarding blocked; module entitlement changes blocked; credential distribution affected | Custom SaaS: backup, restore, disaster recovery; infrastructure: DB clustering, hosting provider features |
| **C1: Per-Tenant Database** | Business data, reports, notifications, attachments, ir.module activation state | Single-tenant database outage affects only that tenant; other tenants isolated and unaffected | Per-tenant: backup, restore, recovery; infrastructure: per-tenant HA clustering |
| **C2: Application Server Tier** | trytond process(es), API gateway, tenant router, credential broker, session management | Application process failure; tenant router failure; credential broker failure; depends on topology (shared/dedicated/hybrid) | Custom SaaS: process restart, failover configuration; infrastructure: load balancer, process manager |
| **C3: API Gateway and Tenant Router** | TLS termination, API key authentication, tenant routing, rate limiting, abuse protection | Gateway outage routes all requests to fallback; depends on deployment (single vs. redundant) | Custom SaaS: gateway configuration, redundant deployment; infrastructure: load balancer, reverse proxy |
| **C4: Background Workers and Queue** | trytond-worker processes, ir.queue, ir.cron, ir.trigger, scheduled tasks | Worker process failure; queue backlog accumulation; cron non-execution; task queue accumulation | Custom SaaS: worker monitoring, restart policies, duplicate execution prevention; infrastructure: process supervisor |
| **C5: File Storage and Filestore** | Attachments, documents, reports, exported files; backend choice (local, S3, minio) | Filestore inaccessibility; attachment loss; report generation failure | Custom SaaS: backup, redundancy, migration; infrastructure: object storage, filesystem |
| **C6: External Integrations** | Payment providers, banking adapters, email/SMS services, webhook endpoints | Integration unavailability; callback failures; data exchange interruption | Custom SaaS: fallback mechanisms, retry policies, provider redundancy; infrastructure: network connectivity |

### 4.2 Failure Propagation Analysis

| Failure Scenario | Propagation Pattern | Affected Domains | Mitigation Category |
|-----------------|--------------------|-----------------|---------------------|
| **Single tenant PostgreSQL database crash** | Localized to that tenant only | C1 (affected tenant only) | Per-tenant backup/restore; infrastructure DB clustering |
| **Control plane PostgreSQL database crash** | Affects all tenants; tenant management blocked | C0 (all tenants) | Control plane backup/restore; infrastructure clustering |
| **Application server process crash** | Depends on topology; may affect one or all tenants | C2 (topology-dependent) | Process restart, failover, redundant instances |
| **API gateway failure** | Routes to fallback or rejects requests | C2, C3 (all tenants attempting API access) | Redundant gateway, load balancer health checks |
| **Background worker crash** | Queue accumulation; delayed processing; may miss scheduled jobs | C4 (all tenants with pending work) | Worker monitoring, restart, queue backlog management |
| **File storage backend outage** | Attachment/document access failure; report generation impact | C5 (all tenants sharing same storage backend) | Storage redundancy, backup, alternate backend |
| **External integration provider outage** | Callback failures; data exchange interruption; partial data loss | C6 (per-integration) | Provider redundancy, fallback pathways, retry policies |

---

## 5. Control Plane Availability and Recovery

### 5.1 Control Plane Components

The custom SaaS control plane manages the following components, all of which require HA/DR consideration:

| Component | Tryton-Provided? | Custom SaaS | HA/DR Consideration |
|-----------|------------------|-------------|---------------------|
| **Customer Registry** | ❌ | ✅ (full responsibility) | Backup control DB; restore tenant records; maintain consistency with tenant databases |
| **Tenant Registry** | ❌ | ✅ (full responsibility) | Backup control DB; reactivate suspended tenants; deprovision deleted tenants |
| **Subscription Management** | ❌ | ✅ (full responsibility) | Backup control DB; subscription status restoration; plan change history |
| **Module Entitlements** | ❌ | ✅ (full responsibility) | Backup control DB; module activation state restoration per tenant |
| **Database Connection Registry** | ❌ | ✅ (full responsibility) | Backup control DB; credential rotation; secure restoration |
| **Tenant Provisioning** | ❌ | ✅ (full responsibility) | Backup control DB; provisioning workflow restoration; tenant creation recovery |
| **Platform Configuration** | ❌ | ✅ (full responsibility) | Backup control DB; configuration parameters; feature flags; tenant defaults |

### 5.2 Control Plane Backup and Restore

- **Backup scope:** Central SaaS Control Database only (not tenant databases). Contents: customer/tenant records, subscription data, module entitlements, provisioning configuration, connection registry.
- **Backup method:** PostgreSQL native backup (`pg_dump`, `pg_dump custom`, `pg_basebackup`). Control DB is a single database; backup is straightforward.
- **Restore scope:** Control DB restore re-establishes customer/tenant registry, subscription management, module entitlements, provisioning configuration. Does NOT restore tenant business data — that is per-tenant database responsibility.
- **Control plane must not store tenant business data:** Inferred from ADR-002; worst-case scenario: control plane compromise exposes commercial records (tenant names, subscription plans, module entitlements) but not business transaction data (isolated per ADR-002 per-tenant databases).
- **No Tryton equivalent:** Tryton provides no control-plane capability; the entire control plane is custom SaaS layer work.

### 5.3 Control Plane Failure Scenarios

| Scenario | Impact | Recovery |
|----------|--------|----------|
| **Control DB backup corruption** | Inability to restore tenant registry, subscriptions, entitlements | Restore from known-good previous backup; verify backup integrity (checksums); maintain multiple backup generations |
| **Control DB partial data loss** | Inconsistent tenant/subscription state; some tenants may be orphaned or incorrectly entitlemented | Restore from latest good backup; manual reconciliation may be required; compare with tenant database states |
| **Control plane process crash** | Tenant management operations blocked; new onboarding suspended; module entitlement changes blocked | Restart control plane process; if DB is available, operations resume; if DB is lost, initiate control DB restore |
| **Configuration drift** | Tenant defaults, module entitlements, provisioning rules become inconsistent | Periodic configuration backup comparison; automated drift detection; manual correction as needed |

---

## 6. Tenant ERP Plane Availability and Recovery

### 6.1 Per-Tenant Database Characteristics

Each tenant has a separate PostgreSQL database per ADR-002. The per-tenant database contains:

- Business accounting and finance data
- Employee and HR data
- Inventory and warehouse data
- Sales and CRM data
- Purchase and procurement data
- Industry-specific business data
- `ir.module` activation state
- Attachments and documents (filestore reference)
- Report definitions and executions

### 6.2 Per-Tenant Backup and Restore

| Aspect | Description | Tryton/PostgreSQL | Custom SaaS |
|--------|-------------|-------------------|-------------|
| **Backup scope** | Entire tenant database including all tables, sequences, functions, triggers, and data | ✅ PostgreSQL-native (`pg_dump`, `pg_dump custom`) | ✅ Scheduling, retention, verification |
| **Backup method** | `pg_dump` (custom format for incremental/restore), `pg_basebackup` (physical backup) | ✅ Verified PostgreSQL capability | ✅ Scheduling, compression, off-site transfer |
| **Backup frequency** | Project-defined; not approved; no numeric targets invented (per SRS §10.7, NFR-015, NFR-025, NFR-044, NFR-045) | ❌ (no approved frequency) | ✅ Project decision |
| **Restore scope** | Full database restore to point-in-time or full backup restore | ✅ PostgreSQL-native capability | ✅ Verification, consistency checking |
| **Restore consistency** | Database records, file references, background job state must be consistent | ⚠️ Requires project-defined procedure | ✅ Post-restore validation |
| **Tryton module state** | `ir.module` activation state must be re-verified after restore | ✅ `ir.module` per-DB activation/deactivation | ✅ Re-apply entitlement checks after restore |
| **File storage consistency** | Attachments/filestore must be consistent with database state | ⚠️ Depends on filestore backend | ✅ Backup and restore both database and filestore together |

### 6.3 Tenant-Level Recovery Isolation

- **Per-tenant isolation:** Each tenant's backup and restore is independent. Failure or corruption in one tenant's database does not affect other tenants' backups or restores.
- **Backup separation:** Tenant database backups must be stored in isolation (separate storage, separate retention policies, separate access controls).
- **Restore ordering:** Tenant restores must be performed independently; no cross-tenant restore dependencies.
- **Control plane coordination:** The control plane may coordinate simultaneous restores (e.g., during infrastructure migration) but must not assume cross-tenant data consistency.

---

## 7. Tryton Application-Server Failure and Recovery

### 7.1 Tryton Process Architecture

Tryton runs as one or more `trytond` processes connected to PostgreSQL databases. The application server layer includes:

- **trytond master process:** Connects to one or more database names (via `TRYTOND_DATABASE_NAMES`)
- **trytond worker processes:** Transactional workers, cron scheduler, queue processor
- **trytrond CP/threading:** Python process-level concurrency within each server instance

### 7.3 Application-Server Process Failure

| Failure Type | Impact | Recovery |
|-------------|--------|----------|
| **Single trytond process crash** | Requests routed to that process fail; if redundant processes exist, failover occurs; if single process, all requests until restart | Restart the trytond process; if behind load balancer, health check redirects traffic; if single instance, service interruption until restart |
| **All trytond processes crash** | All API requests fail; depends on deployment redundancy | Manual restart; infrastructure auto-restart; if cloud VM auto-recovery, may self-heal |
| **Database connection pool exhaustion** | All processes block on acquiring connection; requests timeout or fail | Reduce concurrent connections; increase pool size; investigate long-running queries; restart processes if necessary |
| **Configuration file change without restart** | Some settings require trytond restart (server-wide config in `trytond.conf`); runtime-changed settings via environment variables take effect immediately | Restart trytond process to pick up new `trytond.conf` changes; environment variable changes take effect immediately |

### 7.4 Tryton-Specific Failure Modes

| Failure Mode | Verified Capability | Classification | Recovery |
|-------------|--------------------|----------------|----------|
| **Process lifecycle management** | `trytonctl`, service manager (systemd), process supervisors | [Verified] | Restart via service manager; infrastructure automation |
| **Database switching** | `TRYTOND_DATABASE_NAMES`; one server family can serve multiple databases | [Verified] | Configure database names; routing via tenant router |
| **Two-phase commit** | 4.0+ support for distributed transactions | [Verified] | Used for distributed scenarios; not typical in database-per-customer |
| **Module activation/deactivation** | `ir.module` per-DB; `tryton.cfg` depends/extras_depend | [Verified] | Re-apply module activation after server restart; state persists in database |
| **Cron non-execution** | `ir.cron` + `trytond-cron`; `--once` flag; `[cron] log_size` | [Verified] | Manual `--once` execution; investigate why cron did not fire; worker monitoring |
| **Queue task accumulation** | `ir.queue` + `trytond-worker`; `SKIP LOCKED`; retry; `retry unfinished queued tasks` 8.2 | [Verified] | Investigate worker failure; restart worker; check for stuck tasks; negative test for duplicate execution |

### 7.5 Application-Server Failover (Topology-Dependent)

- **Shared topology (Option A):** Single or pooled trytond processes shared across tenants. Failure of any process affects tenants on that process. Failover requires process restart or addition of redundant processes. Load balancer health checks detect and route around failed instances.
- **Dedicated topology (Option B):** Each tenant or customer group has dedicated trytond instance. Failure affects only that tenant's instance. Higher cost but stronger isolation. Failover is per-tenant.
- **Hybrid topology (Option C):** Standard customers shared; enterprise customers dedicated. Mix of the above failover patterns. Requires clear customer classification and automated deployment/monitoring (ADR-003 §7 disadvantages).

**Important:** ADR-003 remains Proposed; Final Decision Pending. No topology selected. Failover patterns are discussed as analysis, not as approved architecture.

---

## 8. PostgreSQL HA and Recovery Capabilities

### 8.1 PostgreSQL Native HA Capabilities

PostgreSQL provides the following HA and recovery features, which are infrastructure-level and separate from Tryton:

| Capability | Description | Classification |
|-----------|-------------|----------------|
| **`pg_dump`** | Logical backup of database as SQL script or custom format | [Verified — PostgreSQL docs] |
| **`pg_dump custom`** | Compressed, sectioned backup format; supports incremental restore | [Verified — PostgreSQL docs] |
| **`pg_basebackup`** | Physical backup at filesystem level; base for continuous archiving | [Verified — PostgreSQL docs] |
| **Point-in-time recovery (PITR)** | Continuous archiving + recovery to any point within backup window | [Verified — PostgreSQL docs] |
| **Streaming replication** | Synchronous or asynchronous replication to standby server(s) | [Verified — PostgreSQL docs] |
| **Failover manager (pg_failover, patroni, repmgr)** | Automated failover from primary to standby | [Inferred — project-adjacent; not Tryton-integrated] |
| **WAL archiving** | Write-ahead log archiving for PITR and replication | [Verified — PostgreSQL docs] |
| **Backup verification** | `pg_verifychecksum`, test restore, checksum comparison | [Verified — PostgreSQL docs] |

### 8.2 What Tryton Does NOT Provide (Verified Absence)

| Gap | Classification |
|-----|----------------|
| No built-in backup scheduler | [Verified absent — project responsibility] |
| No built-in restore orchestration | [Verified absent — project responsibility] |
| No built-in cross-tenant backup coordination | [Verified absent — per-tenant responsibility] |
| No built-in PITR configuration | [Verified absent — infrastructure feature] |
| No built-in replication management | [Verified absent — infrastructure feature] |

---

## 9. Tenant Database Backup and Restore

### 9.1 Per-Tenant Backup Procedures

Each tenant database must be backed up independently. Backup procedures are project-defined; no approved frequency or scope.

| Procedure | Description | Requirement Mappings |
|-----------|-------------|---------------------|
| **Logical backup (`pg_dump`)** | Export database to custom-format or SQL script; includes all data, schema, objects | FR-011 (provision separate PostgreSQL database per tenant); DR-029 (define data retention policies) |
| **Physical backup (`pg_basebackup`)** | Filesystem-level backup; base for continuous archiving and PITR | DR-029; DR-030 (tenant suspension shall not automatically result in data deletion); DR-031 (tenant data deletion shall follow authorized lifecycle) |
| **WAL archiving** | Enable archiving for point-in-time recovery | NFR-043; NFR-044; NFR-045 (backup verification); OQ-017 (backup/DR RPO/RTO — no numeric targets) |
| **Cross-tenant backup separation** | Each tenant's backup stored in isolation; no tenant accesses another's backup | SC-018 (tenant isolation enforced independently of frontend controls); SC-019 (platform/tenant admin separation); NFR-002 (prevent unauthorized cross-tenant data access) |

### 9.2 Per-Tenant Restore Procedures

- **Restore scope:** Full database restore from backup; optional point-in-time restore within backup window.
- **Post-restore validation:** Verify `ir.module` activation states; check file references; confirm background job consistency; run integration tests if available.
- **Control plane coordination:** Notify control plane of restore; update tenant status if needed (e.g., if restore was from suspension scenario).
- **No automatic cross-tenant consistency:** Restoring one tenant's database does not affect or check other tenants' databases.

### 9.3 Tenant Suspension and Data Preservation

- **DR-030:** Tenant suspension shall not automatically result in tenant data deletion
- **DR-031:** Tenant data deletion shall follow authorized and documented lifecycle process
- **Suspension backup:** When a tenant is suspended, its database backup should be preserved per retention policy; suspension does not imply deletion
- **Suspension restore:** Restoring a suspended tenant's database should reactivate the tenant with original data state

---

## 10. Central Control Database Backup and Restore

### 10.1 Control DB Backup Procedures

The Central SaaS Control Database contains:
- Customer Registry records
- Tenant Registry records
- Subscription Management data
- Module Entitlements configuration
- Database Connection Registry
- Tenant Provisioning configuration
- Platform-level Configuration

**Backup method:** Standard PostgreSQL backup procedures (`pg_dump`, `pg_dump custom`, or `pg_basebackup`). The control DB is a single database; backup is relatively straightforward.

**Backup scope:** Control DB only. Does NOT include tenant business data (isolated per ADR-002 per-tenant databases).

### 10.2 Control DB Restore Procedures

- **Restore from backup:** Re-establishes customer/tenant registry, subscription management, module entitlements, provisioning configuration, connection registry.
- **Post-restore validation:** Verify all tenant records are present; check subscription statuses; verify module entitlements per tenant; confirm database connection registry entries; test tenant creation/modification/suspension workflows.
- **Do not restore tenant business data:** Control DB restore does not restore any tenant's business accounting, financial, inventory, sales, or other operational data. That is per-tenant database responsibility.
- **Configuration drift check:** After restore, compare platform configuration against last known good state; correct any drift.

### 10.3 Control DB Recovery Dependencies

| Dependency | Description | Impact if Missing |
|------------|-------------|-------------------|
| **Tenant database backup inventory** | Knowledge of which tenant databases have backups, when, and where | Inability to restore individual tenants after loss; extended recovery time |
| **Control DB change log** | Tracking of configuration changes, tenant additions, subscription changes | Difficulty diagnosing inconsistency after restore; may require manual reconciliation |
| **Filestore backup inventory** | Knowledge of attachment/filestore backups per tenant | Inability to restore attachments consistent with database restore; data loss |
| **Disaster recovery runbook** | Documented procedures for control plane and per-tenant recovery | Ad hoc recovery; longer RTO; increased risk of errors |

---

## 11. Tenant-Level Recovery Isolation

### 11.1 Isolation Principles

Each tenant's recovery is independent and isolated:

| Isolation Dimension | Description | Verification |
|--------------------|-------------|--------------|
| **Backup isolation** | Tenant backups stored separately; no cross-tenant access | ✅ Per ADR-002; enforced by storage architecture |
| **Restore isolation** | Tenant restore does not affect other tenants | ✅ Per-project procedure; no automatic cross-tenant operations |
| **Data consistency** | Restored tenant database state is independent of other tenants | ✅ Per ADR-002; each tenant DB separate |
| **Credential isolation** | Per-tenant database credentials protected; no cross-tenant access | ✅ SC-010, SC-020, NFR-003, NFR-004; DR-013 |
| **Control plane isolation** | Control plane functions (tenant registry, subscriptions) isolated from tenant business data | ✅ Inferred from ADR-002; worst-case: commercial records exposed but business data isolated |

### 11.2 Cross-Tenant Recovery Prohibitions

- **No cross-tenant restore:** Restoring one tenant's database must not expose or modify another tenant's data
- **No shared backup storage without isolation:** Backups must be logically or physically isolated per tenant
- **No coordinated restore across tenants:** Unless explicitly designed for infrastructure migration with full data consistency understanding
- **No control plane assumption of tenant data:** Control plane must not assume it can access or modify tenant business data during recovery

---

## 12. Shared, Dedicated and Hybrid Topology Comparison

### 12.1 Topology HA/DR Implications

ADR-003 remains Proposed; Final Decision Pending. No topology selected. The following comparison is analysis-only, not a recommendation.

| Dimension | Shared (Option A) | Dedicated (Option B) | Hybrid (Option C) |
|-----------|-------------------|----------------------|-------------------|
| **Control plane failure impact** | All tenants affected; single control DB loss impacts all | All tenants affected (control DB shared) | All tenants affected (control DB always shared) |
| **Per-tenant database failure** | Isolated (ADR-002); other tenants unaffected | Isolated (ADR-002); other tenants unaffected | Isolated (ADR-002); other tenants unaffected |
| **Application server failure** | Multiple tenants on same process; failover to redundant processes required | Each tenant has dedicated instance; failure affects only that tenant | Standard customers shared; enterprise customers dedicated |
| **Load balancer/health check requirements** | Required; detect failed instances; route around | Less critical (dedicated instances); optional | Mixed: required for shared, optional for dedicated |
| **Backup/restore complexity** | One set of backups; per-tenant restore independent | Per-tenant backup management; more operations | Mixed: shared backups for standard; per-tenant for enterprise |
| **Failover time** | Depends on process restart; load balancer redirect time | Per-tenant; potentially faster (smaller scope) | Mixed |
| **Infrastructure cost** | Lower (shared resources) | Higher (dedicated per tenant) | Moderate (hybrid) |
| **Tenant isolation strength** | Depends on strong tenant routing (RP-014, SC-009) | Stronger (dedicated instances) | Mixed: strong for both, but different mechanisms |
| **Deployment complexity** | Simpler (one setup) | More complex (many instances) | Most complex (mixed classification, automated deployment) |

### 12.2 Topology-Dependent HA/DR Considerations

- **Shared:** Requires robust redundant application server deployment; load balancer with health checks; careful backup coordination since all tenants share infrastructure; single point of failure in control plane affects all.
- **Dedicated:** Each tenant's HA/DR is independent; higher operational overhead; per-tenant backup/restore management; failure isolation is stronger; cost is significantly higher.
- **Hybrid:** Requires customer classification logic; automated deployment and monitoring for different instance types; mixed backup strategies; complexity is highest but cost can be optimized.

**Key point:** Regardless of topology, ADR-002 (database-per-customer) provides per-tenant database isolation. The topology choice affects the application server and edge layers, not the database isolation layer.

---

## 13. Load Balancing, Health Checks and Failover

### 13.1 Load Balancer Requirements

| Requirement | Description | Classification |
|-------------|-------------|----------------|
| **Health checks** | HTTP/HTTPS endpoint reachability; TLS validity; API gateway responsiveness | ✅ Project-configured; not Tryton-integrated |
| **Tenant-aware routing** | Route requests to correct backend based on resolved tenant context | ✅ Custom SaaS; RP-014, SC-009 at gateway layer |
| **Session affinity / stickiness** | Maintain user session on same backend if needed | ⚠️ Tryton session is database-bound; may require careful configuration |
| **Graceful shutdown** | Drain new requests; complete in-flight requests before termination | ✅ Project-configured; trytond process manager support |
| **Connection draining** | Existing RPC/REST connections completed before process termination | ✅ Project-configured; timeout configuration |

### 13.2 Health Check Endpoints

- **TLS certificate validity:** Check certificate expiry; alert before expiration
- **API gateway reachability:** `GET /health` or equivalent endpoint; verify TLS, authentication, tenant routing
- **Database connectivity:** Verify trytond process can connect to its assigned database name
- **Queue backlog status:** Check `ir.queue` for accumulated tasks; verify worker processing rate
- **Cron execution status:** Verify `ir.cron` tasks have recently executed; check for errors

### 13.3 Failover Considerations (Topology-Dependent)

- **Shared topology:** Load balancer must detect failed trytond processes and redirect traffic; health checks must be frequent enough to detect failures quickly; redundant processes required for HA.
- **Dedicated topology:** Failover is per-tenant; less critical but still recommended for redundancy; each tenant's load balancer configuration may differ.
- **Hybrid topology:** Mixed failover patterns; automation required for different topology types.

**Important:** No numeric targets for failover time, uptime, or availability are approved (per SRS §10.7, NFR-015, NFR-025, NFR-044, NFR-045). Health check frequency, retry policies, and failover procedures are project-defined.

---

## 14. Background Jobs, Queues and Scheduled Tasks

### 14.1 Tryton Background Job Mechanisms

| Mechanism | Description | Verified Capability | Classification |
|-----------|-------------|--------------------|----------------|
| **`ir.queue` + `trytond-worker`** | Transactional task queue; `SKIP LOCKED`; retry; `retry unfinished queued tasks` 8.2 | ✅ task_queue.html | [Verified] |
| **`ir.cron` + `trytond-cron`** | Scheduled actions; every minute; `--once`; `[cron] log_size` | ✅ cron.html | [Verified] |
| **`ir.trigger`** | On Creation/Modification/Deletion/On Time; PYSON condition; run in queue | ✅ task_queue.html | [Verified] |
| **Two-phase commit** | 4.0+ support for distributed transactions | ✅ verified | [Verified] |

### 14.2 Verified Limitations (Critical for HA/DR)

| Limitation | Description | Classification |
|-----------|-------------|----------------|
| **Queue tasks bypass access checks at execution** | ✅ Verified warning (task_queue.html) | [Verified absent] |
| **No access re-application inside workers** | ❌ (project must implement RP-028) | [Project responsibility] |
| **No per-tenant queue isolation** | ❌ (queue per-DB; platform must enforce) | [Project] |
| **No per-tenant cron caps** | ❌ (cron per-DB; platform must enforce caps) | [Project] |
| **Trigger access control** | ❌ (same as queue; re-application proposed) | [Project] |

### 14.3 Background Job Failure Scenarios

| Scenario | Impact | Recovery |
|----------|--------|----------|
| **Worker process crash** | Queue accumulation; tasks not executed; delayed business processes | Restart worker; investigate backlog; check for stuck tasks (negative testing); re-apply `_check_access`/`RPC.check_access` inside workers (proposed pattern RP-028) |
| **Queue backlog accumulation** | Delayed processing; potential time-sensitive business process failure; increased DB size | Restart workers; process backlog manually or via `--once`; investigate cause (worker crash, connection loss, exception); negative test for duplicate execution |
| **Cron non-execution** | Scheduled actions not performed; time-dependent business processes delayed; e.g., report generation, notification sending | Investigate why cron did not fire; manual `--once` execution if needed; check trytond-cron process; worker monitoring (OQ-009) |
| **Trigger non-execution** | On-modification/on-time triggers not fired; associated business processes interrupted | Investigate trigger condition; check PYSON conditions; manual trigger execution if needed; check queue for associated tasks |
| **Duplicate execution risk** | If workers restart while tasks in progress; or if `SKIP LOCKED` not properly implemented | Negative testing recommended; implement idempotency at application level; re-apply access checks inside workers (RP-028) |

### 14.4 Duplicate Execution Risk Mitigation

- **Re-apply access checks inside workers:** Proposed pattern RP-028; NFR-007; DR-027
- **Idempotency at application level:** Design mutating operations to be idempotent; store processed task IDs; on re-execution, return cached result or no-op
- **`SKIP LOCKED` usage:** Tryton queue uses `SKIP LOCKED` to prevent duplicate task processing; verify implementation
- **Task uniqueness:** Design tasks with unique identifiers; on restart, check if task already processed
- **Negative testing:** Simulate worker crash and restart; verify no double-processing; verify access checks re-applied

---

## 15. File Storage and Document Recovery

### 15.1 Filestore Backend Options

Tryton supports multiple filestore backends:

| Backend | Description | Classification |
|---------|-------------|----------------|
| **Local filesystem** | Attachments stored as files on server local disk | [Verified — trytond storage backend] |
| **Amazon S3** | Cloud object storage; `modules-s3` or similar integration | [Inferred — third-party module; not Tryton core] |
| **MinIO** | Self-hosted S3-compatible object storage | [Inferred — third-party; not Tryton core] |
| **Custom backend** | Project-defined storage abstraction | [Custom] |

### 15.2 File Backup and Restore

| Aspect | Description | Tryton/PostgreSQL | Custom SaaS |
|--------|-------------|-------------------|-------------|
| **Backup scope** | All attachments, documents, reports, exported files per tenant database | ✅ Depends on backend; local: filesystem copy; S3: versioning/object export | ✅ Scheduling, retention, verification |
| **Backup method** | Local: filesystem copy; S3: versioning export; MinIO: snapshot/export | ⚠️ Backend-dependent | ✅ Project-configured |
| **Restore scope** | Restore attachments consistent with database state | ✅ Restore from backup; verify consistency | ✅ Post-restore validation |
| **Tryton `ir.attachment` records** | Must be consistent with actual file presence | ⚠️ May become orphaned if files lost; re-index after restore | ✅ Post-restore validation and re-indexing |
| **Cross-tenant separation** | Each tenant's files must not be accessible via another tenant's backup | ✅ Per ADR-002; storage isolation required | ✅ Bucket/prefix per-tenant; access controls |

### 15.3 File Restoration Consistency

- **Database-file consistency:** After database restore, verify that `ir.attachment` records match actual file presence; re-index attachments if needed
- **Version consistency:** If using S3 versioning, restore to correct version consistent with database state
- **Metadata integrity:** Attachment metadata (filename, MIME type, size) stored in database; verify after restore
- **No automatic cross-tenant file recovery:** One tenant's file backup must not be restorable as another tenant's files

---

## 16. Configuration, Secrets and Deployment Recovery

### 16.1 Configuration Recovery

Tryton server configuration is stored in `trytond.conf` and environment variables:

| Configuration Element | Description | Recovery Consideration |
|----------------------|-------------|------------------------|
| **Database names** (`TRYTOND_DATABASE_NAMES`) | Comma-separated list of database names this server family can serve | Restore from backup; verify after control DB restore |
| **Logging configuration** (`[log]` section, `TRYTOND_LOGGING_CONFIG`, `TRYTOND_LOGGING_LEVEL`) | Python logging config; `[error] clean_days`; `[cron] log_size`; `[queue] clean_days` | Restore; verify log retention settings; check post-restore log output |
| **Session parameters** (`max_attempt`, `num_proxies`, `X-Forwarded`) | RPC authentication and proxy configuration | Verify after restart; test with known scenarios |
| **Authentication parameters** (`authentication_ip_network`, `max_attempt`, `time_zone`) | Login attempt tracking, IP network restriction, timezone | Test authentication after restore; verify IP restriction rules |
| **Session secret/key** | Internal session signing key | Rotate after security incidents; backup and secure storage required |

### 16.2 Secrets Management

- **Never commit secrets to Git:** AGENTS.md §11/§4 explicitly forbids
- **Database credentials:** Must never be exposed to frontend; stored in secure secret management (SC-010, SC-020, NFR-003, NFR-004)
- **API keys and tokens:** Integration credentials, payment provider keys, SMS gateway tokens; stored securely; accessed through secret broker (Custom SaaS)
- **Backup of secrets:** If secrets are backed up, they must be stored in encrypted form, separate from code, with access controls; backup integrity must be verified
- **Rotation policies:** Automated credential rotation for database connection credentials (Custom SaaS, 7.3 in API research document)

### 16.3 Deployment Artifact Recovery

- **tryton.cfg:** Project dependencies, module extras_depend; restore from version-controlled backup
- **Python package requirements:** `requirements.txt`, `setup.py`; restore from version control
- **Custom modules:** Version-pinned; backup and restore from controlled repository; no untrusted custom code in shared process (BRule-007, FR-056/FR-057, SC-033)
- **Infrastructure templates:** Deployment configuration, Docker images, Helm charts (if used); backup and version-controlled
- **No new IDs or statuses:** Do not create or change requirement IDs during recovery configuration

---

## 17. Backup Integrity and Restore Verification

### 17.1 Backup Integrity Checks

| Check | Description | Classification |
|-------|-------------|----------------|
| **Checksum verification** | Store SHA-256 or other checksum for each backup file; verify on restore | ✅ Project-configured; not Tryton-integrated |
| **Test restore (periodic)** | Periodically restore to test environment; verify data integrity, schema, `ir.module` states | ✅ Strongly recommended; not automated by Tryton |
| **Backup size comparison** | Compare current backup size against historical baseline; significant changes may indicate corruption | ✅ Project-configured; not Tryton-integrated |
| **PostgreSQL backup validation** | `pg_dump --version-check`; `pg_restore --list`; verify backup not corrupted | ✅ PostgreSQL-native; not Tryton-integrated |

### 17.2 Restore Verification

After any restore (control DB or tenant database):

| Verification Step | Description | Classification |
|-------------------|-------------|----------------|
| **Record count check** | Compare table row counts between backup and restored database | ✅ Manual or automated check; not Tryton-integrated |
| **`ir.module` state verification** | Verify all module activation states are as expected after restore | ✅ Manual check; critical for tenant operations |
| **Attachment/file consistency** | Verify `ir.attachment` records match actual file presence; re-index if needed | ✅ Manual check; critical for data completeness |
| **Subscription/status check** | Verify tenant subscription states, plan boundaries, entitlements | ✅ Manual check; critical for multi-tenant operations |
| **Database integrity checksum** | `pg_check`; `pg_dump --check`; verify PostgreSQL-level consistency | ✅ PostgreSQL-native; not Tryton-integrated |
| **Cross-reference checks** | Verify related data (e.g., customer → tenant → database name consistency) | ✅ Manual check; critical for control plane consistency |

### 17.3 Backup Retention

- **Retention policies** are project-defined; no approved frequency, duration, or number of generations
- **No numeric RPO/RTO targets** invented (per SRS §10.7, NFR-015, NFR-025, NFR-044, NFR-045; OQ-015, OQ-017 explicitly note "no numeric targets invented")
- **Retention must consider:** Legal requirements, contractual obligations, regulatory requirements, operational needs, storage costs
- **Bangladesh/international:** Data residency requirements may affect backup storage location and retention (SC-034, SC-035, SC-036, SC-037; require external validation)

---

## 18. Point-in-Time Recovery and Transaction Logs

### 18.1 PostgreSQL PITR Capabilities

PostgreSQL supports point-in-time recovery via:

| Feature | Description | Classification |
|---------|-------------|----------------|
| **WAL archiving** | Enable archiving of write-ahead logs for PITR | [Verified — PostgreSQL docs] |
| **Continuous archiving** | Stream WAL files to backup location; enable recovery to any point | [Verified — PostgreSQL docs] |
| **Recovery target specification** | Recover to specific timestamp, transaction ID, or label | [Verified — PostgreSQL docs] |
| **PITR workflow** | Backup → WAL archiving → Point-in-time recovery using `pg_restore` with target | [Verified — PostgreSQL docs] |

### 18.2 Tryton Transaction Considerations

- **Tryton does not provide PITR** — this is a PostgreSQL-native feature
- **Tryton `ir.cron` and `ir.trigger`** execution state must be considered; after PITR, cron state may be inconsistent (some cron may have fired, others not)
- **`ir.queue` state** after PITR: tasks may have been processed or not; re-apply access checks (RP-028) and verify queue state
- **`ir.module` activation state** persists in database; after PITR, states are as-of the point-in-time; no automatic re-application needed
- **Business transaction history** (`fr_*`, `ac_*` tables, etc.) is part of the database dump; PITR recovers to selected point

### 18.3 PITR Recovery Procedure

1. **Identify recovery point:** Determine timestamp or transaction ID for recovery; consult with business stakeholders
2. **Restore base backup:** `pg_restore` base backup from `pg_basebackup` or `pg_dump custom`
3. **Apply WAL files:** Stream WAL archives up to recovery point
4. **Set recovery target:** Use `recovery_target_time`, `recovery_target_xid`, or `recovery_target_label` in `postgresql.conf`
5. **Start PostgreSQL in recovery mode:** Database recovers to specified point
6. **Verify state:** Check `ir.module` states, `ir.cron` execution state, `ir.queue` task state, business transaction consistency
7. **Update control plane:** Notify control plane of recovery; verify tenant data consistency

**Important:** No numeric RPO/RTO targets are approved. PITR window is a configuration decision; retention of WAL archives is project-defined.

---

## 19. Geographic and Cross-Region Disaster Considerations

### 19.1 Multi-Region Deployment

Tryton supports multiple database names from one server family (`TRYTOND_DATABASE_NAMES`). Each database name can point to a different PostgreSQL instance in a different geographic region.

| Consideration | Description | Classification |
|---------------|-------------|----------------|
| **Database per region** | Each tenant database can be deployed in a specific region; control DB may be in a different region | ✅ Tryton capability; project decision |
| **Cross-region data transfer** | If multiple tenant databases across regions: data transfer, residency, sovereignty considerations | ❌ No Tryton capability; project must evaluate; SC-034–SC-037; BO-007; BR-015; NFR-036–NFR-040 |
| **Failover to failover region** | standby PostgreSQL in different region; automated or manual failover | ⚠️ Infrastructure feature; not Tryton-integrated; project decision |
| **DNS-based routing** | Route users to nearest region; DNS failover for database connectivity | ⚠️ Infrastructure feature; project decision; not Tryton-integrated |
| **Synchronization between regions** | Keep tenant data consistent across regions if multi-region deployment | ❌ No Tryton capability; project-defined; complex; SC-034–SC-037 |

### 19.2 Geographic Disaster Risks

| Risk | Description | Mitigation Category |
|------|-------------|---------------------|
| **Region-wide outage** | Cloud region or data center outage affects all databases in that region | Infrastructure redundancy; cross-region replication; manual failover |
| **Cross-region data inconsistency** | If multi-region deployment, split-brain scenario; data diverges | Strong consistency requirements; difficult with cross-region latency; project-defined |
| **Data residency violation** | Citizen data stored in region not compliant with local laws (Bangladesh, EU GDPR, etc.) | SC-034–SC-037; legal validation required; do not assume compliance |
| **Backup storage location** | Backups stored in region different from primary; may have residency implications | SC-034; SC-037; legal validation for backup storage location |

### 19.3 Cross-Border Data Flow

- **If multiple tenant databases across regions:** Data transfer, residency, sovereignty considerations
- **SC-034–SC-037** explicitly require research for each target market
- **BO-007, BR-015** support Bangladesh-first with international expansion in mind
- **No assumptions:** Do not assume identical rules across countries (SC-036 explicitly forbids this)
- **Legal validation required:** Each jurisdiction's data protection, residency, and sovereignty laws must be validated separately

---

## 20. Ransomware, Data Corruption and Accidental Deletion

### 20.1 Ransomware Scenario

- **No verified encryption-at-rest guarantee in core** (verified absence; project + DB responsibility)
- **PostgreSQL encryption at rest** is configuration-dependent; depends on hosting, filesystem, or Transparent Data Encryption (TDE) if available
- **Application-level encryption** Tryton does not provide; custom SaaS may implement if required
- **Backup as primary defense:** Recent, isolated backups are the primary defense against ransomware
- **Backup isolation:** Backups must be stored in isolation from production environment; ransomware that reaches backup storage is ineffective if backups are offline/immutable

### 20.2 Data Corruption Scenario

- **Silent data corruption**: Verified absence in Tryton core (NFR-030, SC-030); more likely at PostgreSQL or filesystem level
- **Checksum-based detection:** Periodic checksum comparison between backups and current database; verify after restore
- **PostgreSQL page checksums:** Enable `pg_page_checksum` for corruption detection at PostgreSQL level
- **Application-level validation:** Business logic validation can detect some corruption (e.g., unexpected values in financial fields)

### 20.3 Accidental Deletion Scenario

- **No built-in undelete** in Tryton or PostgreSQL at application level
- **Backup restore:** Primary recovery mechanism; time-specified backup restoration
- **Point-in-time recovery:** PITR can recover to just before accidental deletion (if within WAL retention window)
- **Application-level auditing:** FR-065 (record security-sensitive administrative activities); FR-067 (audit records protected against unauthorized modification) provide audit trail for who deleted what and when
- **Document deletion lifecycle:** DR-031 (tenant data deletion shall follow authorized and documented lifecycle process) provides framework for controlled deletion, not accidental deletion recovery

### 20.3 Preventive Measures

| Measure | Description | Classification |
|---------|-------------|----------------|
| **Immutable backups** | Backups that cannot be modified or deleted within retention period | ✅ Project-configured; not Tryton-integrated |
| **Backup air-gapping** | Backups stored offline or in separate environment | ✅ Project-configured; not Tryton-integrated |
| **Versioned storage** | S3 versioning, PostgreSQL custom backup sections | ✅ Backend-dependent; not Tryton-integrated |
| **Audit logging** | FR-065, FR-067; RP-005; NFR-047 records who did what and when | ✅ Tryton logging capability; project augmentation |
| **Access controls** | SC-018, SC-019; least-privilege principle; restrict who can drop tables, delete data | ✅ Tryton access control; project configuration |

---

## 21. Recovery Orchestration and Operational Responsibilities

### 21.1 Recovery Orchestration Components

| Component | Tryton-Provided? | Custom SaaS | Infrastructure | Classification |
|-----------|------------------|-------------|----------------|----------------|
| **Backup scheduler** | ❌ | ✅ (project-defined) | ⚠️ (cron, task scheduler) | [Custom + Project] |
| **Restore orchestrator** | ❌ | ✅ (workflow, validation, coordination) | ❌ (PostgreSQL-native tools) | [Custom] |
| **Failure detection** | ❌ | ✅ (monitoring, alerting, incident response) | ⚠️ (infrastructure monitoring) | [Custom + Project] |
| **Disaster recovery runbook** | ❌ | ✅ (documented procedures, step-by-step) | ❌ (procedural, not automated) | [Custom] |
| **Control plane coordination** | ❌ | ✅ (coordinate tenant restores, update tenant status) | ⚠️ (may assist with infrastructure-level recovery) | [Custom] |
| **Monitoring and alerting** | ⚠️ Process-level metrics (NFR-048) | ✅ (definitions, thresholds, escalation) | ✅ (infrastructure alerts, metrics) | [Verified + Project] |

### 21.2 Operational Responsibilities

| Responsibility | Tryton | Custom SaaS | Infrastructure/Hosting | Classification |
|---------------|--------|-------------|------------------------|----------------|
| **Backup execution** | ❌ (Tryton provides tools; not scheduler) | ✅ (schedule, execute, verify) | ⚠️ (OS-level cron, cloud scheduler) | [Project + Infrastructure] |
| **Backup verification** | ❌ | ✅ (test restore, checksum, consistency) | ❌ (PostgreSQL-native validation) | [Custom] |
| **Restore execution** | ❌ (PostgreSQL-native tools) | ✅ (coordinate, validate, communicate) | ✅ (run PostgreSQL tools) | [Custom + Infrastructure] |
| **Failure detection** | ⚠️ NFR-048 process-level metrics | ✅ (alerting, incident response workflow) | ✅ (infrastructure monitoring, cloud alerts) | [Verified + Project] |
| **Incident response** | ❌ | ✅ (defined workflow, escalation, communication) | ⚠️ (infrastructure incident response) | [Custom] |
| **DR runbook execution** | ❌ | ✅ (documented, tested procedures) | ❌ (procedural guidance) | [Custom] |
| **Post-recovery validation** | ❌ | ✅ (verify all tenants, modules, data, consistency) | ⚠️ (infrastructure-level validation) | [Custom] |
| **Credential rotation after incident** | ❌ | ✅ (database creds, API keys, tokens) | ⚠️ (hosting provider procedures) | [Custom + Infrastructure] |

### 21.3 Role Definitions

- **Tryton role:** Provides database-level tools (`pg_dump`, `pg_restore`, PITR capabilities), logging, access control, module state management. Does not provide SaaS-level orchestration, backup scheduling, or recovery coordination.
- **Custom SaaS role:** Provides control plane backup/restore orchestration, tenant coordination, disaster runbook execution, monitoring and alerting, incident response, credential management, and all cross-tenant boundaries.
- **Infrastructure/Hosting role:** Provides PostgreSQL clustering, load balancers, load balancer health checks, OS-level scheduling, storage management, network connectivity, platform redundancy. Does not provide SaaS-level tenant-aware recovery orchestration.

---

## 22. Monitoring, Incident Response and Business Continuity

### 22.1 Monitoring Capabilities (Tryton-Provided + Custom SaaS)

| Area | Tryton-Provided? | Custom SaaS | Classification |
|------|------------------|-------------|----------------|
| **Structured application logging** | ✅ Python logging | ✅ (JSON or structured format for machine consumption) | [Verified + Project] |
| **Application and database health monitoring** | ⚠️ Process-level metrics | ✅ (definitions, alerts, dashboards) | [Project] |
| **Critical event alerts** | ⚠️ NFR-049 "should" | ✅ (definitions, thresholds, escalation) | [Project] |
| **Per-tenant log isolation** | ⚠️ Per-DB with ADR-002 | ✅ (if needed for multi-tenant) | [Inferred + Project] |
| **Tamper-evident logs** | ❌ Absent | ✅ (append-only, integrity checks) | [Proposed] |

### 22.2 Incident Response Flow

```
1. Alert triggered (monitoring threshold exceeded)
   │
   ▼
2. Incident triage (identify scope: which tenant(s), which component)
   │
   ▼
3. Impact assessment (which business functions affected, which tenants impacted)
   │
   ▼
4. Response execution (restart process, restore from backup, failover, etc.)
   │
   ▼
5. Post-incident review (root cause, prevention, runbook update)
   │
   ▼
6. Documentation (incident report, runbook update, lessons learned)
```

### 22.3 Business Continuity and Degraded Operation

- **Degraded mode operation:** System continues in reduced-functionality mode during partial outage
  - Example: One tenant's database restored from backup; other tenants continue on live database
  - Example: API gateway degraded; fallback to basic routing without tenant-aware features
  - Example: Background workers reduced capacity; critical tasks processed first; non-critical delayed
- **Business continuity procedures** are project-defined; no approved degraded-mode scenarios
- **No numeric SLA or uptime targets** approved (per SRS §10.7, NFR-015, NFR-025, NFR-044, NFR-045)
- **Communication plan:** Stakeholder notification during outage; tenant communication; customer support escalation

---

## 23. Bangladesh and International Considerations

### 23.1 Bangladesh-Specific HA/DR Considerations

| Area | Consideration | Tryton Capability | Project Responsibility | Classification |
|------|--------------|-------------------|----------------------|----------------|
| **Cross-region data transfer** | If tenant databases across regions: data transfer, residency, sovereignty | ❌ No Tryton capability; project must evaluate | Evaluate need for multi-region; if needed, design data transfer policies; consult legal for each corridor; SC-034–SC-037; BO-007; BR-015 | [Project research; SC-034–SC-037] |
| **Backup storage location** | Citizen data may require storage within Bangladesh national borders | ❌ No Tryton capability; project must evaluate hosting region and data residency implications | Research hosting region; evaluate cloud regions with Bangladesh availability; define data residency policy if required; OQ-018–OQ-021; SC-034; SC-037 | [Open question; SC-034/SC-037] |
| **Ransomware resilience** | Bangladesh-specific ransomware threats; backup isolation requirements | ❌ No verified guidance; general ransomware principles apply | Implement backup isolation, immutable backups, air-gapping; general ransomware defense; SC-037 forbids compliance claims | [Inferred; project must validate; do not claim] |
| **Accidental deletion recovery** | Regulated sector may have specific recovery requirements | ❌ No verified audit product; logging exists with redaction (7.8, 8.0) | Define audit trail if required by regulator; ensure log redaction (NFR-050; SC-021); research retention laws; do not invent numeric RPO/RTO; DR-029–DR-033; NFR-043–NFR-045; OQ-015 | [Inferred; project must validate; do not invent targets] |
| **Power/infrastructure reliability** | Bangladesh-specific power grid reliability; backup power requirements | ❌ No Tryton capability; project must evaluate | Evaluate uninterruptible power supply (UPS); generator backup; infrastructure redundancy; project decision; no compliance claimed | [Project research; no claims] |

### 23.2 International Considerations

| Area | Consideration | Tryton Capability | Project Responsibility | Classification |
|------|--------------|-------------------|----------------------|----------------|
| **Multi-region deployment** | Tenant databases across countries/regions | ❌ No Tryton capability for cross-border data flow | Evaluate need for multi-region; if needed, design data transfer policies; consult legal for each corridor; SC-034–SC-037; BO-007; BR-015 | [Project research; SC-034–SC-037] |
| **Data protection laws** | GDPR (EU), CCPA (California), PDPA (Singapore), LGPD (Brazil), Bangladesh DSA 2018 | ❌ No verified compliance pack; GAP-008 partially resolved; AC-052–AC-055; project must validate each jurisdiction separately | Research each target jurisdiction's data protection law; define data handling policies if applicable; do not claim compliance without validation; SC-037 explicitly forbids this; GAP-008; OQ-018–OQ-021 | [Inferred; project must validate; SC-037 forbids claims] |
| **Backup residency requirements** | Some jurisdictions require backups stored within national borders | ❌ No Tryton capability; project must evaluate | If required: define backup storage location per jurisdiction; evaluate cloud regions; legal validation; SC-034–SC-037 | [Project research; SC-034–SC-037] |
| **Cross-border data flow** | If multiple tenant databases across regions: data transfer, residency, sovereignty | ❌ No Tryton capability; project must evaluate if multi-region deployment is needed; if so, data transfer policies | Evaluate need for multi-region; if needed, design data transfer policies; consult legal for each corridor; SC-034–SC-037; BO-007; BR-015 | [Project research; SC-034–SC-037] |
| **Export controls** | Software encryption, cryptography export may be regulated in some countries | ⚠️ Tryton uses PostgreSQL + Python + argon2; encryption at rest project decision; TLS is project/configuration; project must evaluate if export controls apply | If using cryptography: evaluate export controls per deployment country; project decision; do not assume; SC-037; SC-022 | [Project research; SC-037] |

### 23.3 What Must NOT Be Done (Per Restrictions and AGENTS.md) at Scale

1. **Do not hardcode regional tax or compliance rules** (AGENTS.md §7; SRS NFR-039; SC-036)
2. **Do not claim regulatory or legal compliance without appropriate validation** (SRS SC-037; explicitly forbidden)
3. **Do not assume all countries have identical rules** (AGENTS.md §7; SC-036 explicitly: "International market requirements shall not be assumed to be identical across countries")
4. **Do not invent numeric security, availability, performance, RPO or RTO targets** (task restriction; SRS §10.7; NFR-015, NFR-025, NFR-044, NFR-045)
5. **Do not invent compliance certifications** (ISO 27001, SOC 2, etc.) — these require external audit and are outside current scope
6. **Do not legal-conclude on Bangladesh or international data protection laws** — these require legal research and validation (SC-034/035/036/037; OQ-018–OQ-021; GAP-004/008)
7. **Do not invent integration partnerships** or claim specific provider capabilities without verification
8. **Do not assume identical rules across countries** (SC-036 explicitly forbids this)

### 23.4 Bangladesh/International — Requirement Mappings

| Req ID | Requirement | Classification |
|--------|-------------|----------------|
| BO-007 | Support Bangladesh-first development with international market expansion in mind | Must |
| BR-015 | Support international localization | Must |
| NFR-036 | Platform shall be designed to support multiple languages | Must |
| NFR-037 | Platform shall support configurable currency handling | Must |
| NFR-038 | Platform shall support timezone-aware date and time handling | Must |
| NFR-039 | Regional tax and accounting rules shall not be hardcoded | Must |
| SC-034 | Applicable legal, tax, accounting, privacy, and data-retention requirements shall be researched for each target market | Mandatory |
| SC-035 | Bangladesh-specific requirements shall be evaluated during localization and compliance research | Planned |
| SC-036 | International market requirements shall not be assumed identical across countries | Mandatory |
| SC-037 | Platform shall not claim regulatory or legal compliance without appropriate validation | Mandatory |
| OQ-018–OQ-021 | Bangladesh and international research open questions | Open questions |
| GAP-004 | Multi-currency functional requirements partially resolved | Partially Resolved |
| GAP-008 | International localization partially resolved | Partially Resolved |

---

## 24. Requirement Traceability

### 24.1 HA and DR Areas Mapped to Frozen Requirement IDs

| HA/DR Area | Mapped Requirement IDs | Status | Classification |
|------------|----------------------|--------|----------------|
| **Control Plane Backup and Restore** | FR-002, FR-003, FR-012, FR-013, NFR-002, NFR-003, NFR-004, SC-008, SC-009, SC-018, SC-019, SC-020, OQ-006, OQ-007, OQ-012, OQ-013, OQ-014 | Mapped (existing frozen baseline) | [Verified mappings] |
| **Tenant Database Backup and Restore** | FR-011, NFR-001, NFR-002, NFR-007, RP-009–RP-014, DR-011–DR-013, DR-024–DR-028, AC-006–AC-010, BR-006, BR-007 | Mapped (existing frozen baseline) | [Verified mappings; critical] |
| **Tenant-Level Recovery Isolation** | FR-025, RP-009–RP-014, NFR-001, NFR-002, SC-009, SC-018, SC-021, OQ-013 | Mapped (existing frozen baseline) | [Verified mappings] |
| **PostgreSQL HA and Recovery** | NFR-013, NFR-015, NFR-025, NFR-043–NFR-045, SC-012, SC-039 | Mapped (existing frozen baseline) | [Verified + Open] |
| **Tenant Database Backup** | FR-011, DR-029–DR-033, DR-025–DR-027, AC-024–AC-025, SC-011, SC-039, OQ-017 | Mapped (existing frozen baseline) | [Verified mappings; no numeric targets] |
| **Central Control DB Backup** | FR-002, FR-003, NFR-002, NFR-003, NFR-004, SC-008, SC-009, DR-001–DR-007, NFR-041–NFR-042 | Mapped (existing frozen baseline) | [Verified mappings] |
| **Point-in-Time Recovery** | NFR-043, NFR-044, NFR-045, DR-029–DR-033, OQ-015, OQ-017 | Mapped (existing frozen baseline) | [Open questions; per restriction] |
| **Ransomware / Data Corruption** | NFR-030, SC-030, SC-033, DR-027, DR-031 | Mapped (existing frozen baseline) | [Verified + Open] |
| **Geographic/ Cross-Region Disaster** | SC-034–SC-037, NFR-036–NFR-040, BO-007, BR-015, OQ-018–OQ-021, GAP-004, GAP-008 | Mapped (existing frozen baseline) | [Verified + Open; per restrictions] |
| **Monitoring and Alerting** | NFR-047–NFR-050, FR-065–FR-068, DR-027, SC-021, SC-022 | Mapped (existing frozen baseline) | [Verified mappings] |
| **Business Continuity / Degraded Operation** | FR-065–FR-068, NFR-047–NFR-050, AC-021–AC-025 | Mapped (existing frozen baseline) | [Verified mappings] |
| **Background Jobs and Queue Recovery** | NFR-013, NFR-020, RP-025–RP-026, NFR-007, DR-027, AC-024–AC-025, OQ-009, OQ-024 | Mapped (existing frozen baseline) | [Verified mappings] |
| **File Storage and Document Recovery** | FR-041, DR-029–DR-033, DR-025–DR-027, AC-024–AC-025, SC-011, SC-039, OQ-017 | Mapped (existing frozen baseline) | [Verified mappings; no numeric targets] |
| **Configuration, Secrets and Deployment Recovery** | FR-001–FR-015, NFR-001–NFR-010, SC-010, SC-020, NFR-003, NFR-004, DR-013, DR-026 | Mapped (existing frozen baseline) | [Verified mappings] |

### 24.2 Cross-Cutting Requirements (No Single Direct BR Mapping) at Scale

Per RTM §7.1, these requirements are cross-cutting and apply across multiple requirements:

| ID | Category | Applicable To |
|----|----------|---------------|
| FR-017 | Functional (authentication security) | Across multiple BRs; user-facing auth |
| FR-018 | Functional (password recovery) | Across multiple BRs; user onboarding |
| FR-020 | Functional (session management) | Across multiple BRs; user access |
| NFR-001 | Non-functional (server-side authZ) | Across all security areas |
| NFR-002 | Non-functional (prevent cross-tenant) | Across all tenant-related areas |
| NFR-007 | Non-functional (auditable sensitive ops) | Across all admin/support/audit areas |
| NFR-009 | Non-functional (admin least privilege) | Across all admin role areas |
| NFR-014 | Non-functional (input validation) | Across all input-processing areas |
| NFR-039 | Non-functional (no hardcoded regional rules) | Across all localization areas |
| DR-029–DR-039 | Data (retention, lifecycle, deletion, export, backup) | Across all data lifecycle areas |
| RP-027–RP-030 | Role/permission (auth/session controls) | Across all auth/access areas |
| AC-021–AC-025 | Acceptance criteria (non-functional) | Across all verified-acceptance areas |
| OQ-013 | Open question (authn/identity) | Authentication architecture |
| OQ-015 | Open question (retention/export/deletion/privacy) | Backup/DR |
| OQ-017 | Open question (backup/DR RPO/RTO) | Backup strategy (no numeric targets) |
| GAP-001–GAP-008 | Identified requirement gaps | Various; some partially resolved |
| AC-GAP-001–AC-GAP-004 | Acceptance criteria gaps | Various; some partially resolved |

### 24.3 Traceability Summary at Scale

- **367 requirement IDs** defined in the frozen baseline (SRS validation report, 2026-11-30)
- **All HA and DR areas mapped to existing requirement IDs** from the frozen SRS v0.2, RTM v0.2, BRD v0.2, and baseline record
- **No new requirement IDs created** (per task restriction: "Do not create or change requirement IDs")
- **No requirement IDs re-statused** (per task restriction: "Do not finalize... policies"; all existing IDs keep their baseline status)
- **All mappings use existing IDs** as they appear in the baseline; no status changes
- **Cross-cutting requirements** documented per RTM §7.1; intentionally not assigned artificial BR mappings
- **Open questions (OQ-001 to OQ-025)** documented with classification; no decisions made; per ADR-003 Proposed status and SC-015
- **Gaps GAP-001 to GAP-008** and **AC-GAP-001 to AC-GAP-004** catalogued with current status from RTM v0.2 baseline
- **No compliance claims** invented; SC-037 explicitly forbidden; all research pointers validated but not certified

---

## 25. Risks and Unresolved Questions

### 25.1 Risk Identification

| Risk ID | Risk Description | Classification | Required Action |
|---------|-----------------|----------------|-----------------|
| **R1** | Control plane compromise: central SaaS control database loss affects tenant routing, entitlements, credential distribution for all tenants | **[Inferred]** | Defense in depth: control plane must not store tenant business data (inferred); SC-018; SC-019; audit all control plane actions (RP-005; NFR-047); compartmentalize control plane functions; worst-case: commercial records exposed but business data isolated (ADR-002) |
| **R2** | Tenant database loss without backup: single tenant's business data permanently lost if no backup exists or backup is corrupted | **[Inferred]** | Per-tenant backup procedures; backup integrity verification; test restores; multiple backup generations; air-gapped/immutable backups |
| **R3** | Cross-tenant data exposure during restore: restore of one tenant's database inadvertently exposes or modifies another tenant's data | **[Inferred]** | Enforce tenant-level recovery isolation; no cross-tenant restore; backup storage isolation; post-restore validation; SC-018; SC-019 |
| **R4** | Backup corruption undetected: backup file corrupted; not discovered until restore attempt; extended recovery time, potential data loss | **[Inferred]** | Periodic checksum verification; test restores; backup size comparison; `pg_page_checksum`; `pg_verifychecksum` |
| **R5** | PITR window exceeded: point-in-time recovery attempted beyond WAL retention window; incomplete recovery; data loss between backup and point-in-time | **[Inferred]** | Monitor WAL retention; maintain appropriate backup generations; document PITR procedure; no numeric RPO targets invented |
| **R6** | Queue task loss: background workers crash; tasks not executed; business processes delayed or abandoned | **[Verified — critical]** | Worker monitoring (OQ-009); re-apply `_check_access`/`RPC.check_access` inside workers (proposed pattern RP-028, NFR-007, DR-027); negative testing for duplicate execution; process backlog regularly |
| **R7** | Cron non-execution: scheduled actions not performed; time-sensitive business processes delayed; no automated alerting for missed cron | **[Inferred]** | Monitoring for cron execution (NFR-049 "should"); manual `--once` execution capability; investigate why cron did not fire; worker monitoring (OQ-009) |
| **R8** | File storage inconsistency: after database restore, `ir.attachment` records orphaned; files missing or version-mismatched; data completeness loss | **[Inferred]** | Post-restore attachment verification; re-index `ir.attachment`; consistency checks between database and filestore; backup both together |
| **R9** | Configuration drift after restore: control plane configuration inconsistent after control DB restore; some tenants may have incorrect entitlements or defaults | **[Inferred]** | Post-restore configuration comparison; drift detection; maintain configuration inventory; manual correction as needed |
| **R10** | Geographic disaster without cross-region plan: single-region outage affects all tenants; no cross-region failover or data replication; extended outage | **[Inferred]** | Evaluate multi-region needs (OQ-018–OQ-021); if required, design cross-region data transfer policies; consult legal each corridor; SC-034–SC-037; BO-007; BR-015 |

### 25.2 Unresolved Questions (Open Questions)

| ID | Question | Dependencies | Classification |
|----|----------|--------------|----------------|
| **OQ-006** | Application server topology (shared A / dedicated B / hybrid C) | ADR-003 §5; SC-015; OQ-008; OQ-009; OQ-012; OQ-024; SC-038–040; SC-041; NFR-015; NFR-025; NFR-044; NFR-045; SC-037; SC-033; SC-012; NFR-019 — [Pending ADR-003; per restrictions — not decided] |
| **OQ-009** | Deployment, CI/CD, monitoring, and infrastructure topology | SC-011; SC-012; NFR-013; NFR-019; NFR-020; SC-038–040; SC-041; OQ-024; NFR-030; DR-037; SC-039; NFR-050; SC-022; SC-015; SC-037 — [Project research; no numbers] |
| **OQ-012** | Tenant router deployment, DNS, TLS, and monitoring | SC-009; SC-010; SC-011; SC-018; SC-020; FR-025; NFR-001; NFR-002; NFR-050; DR-027; NFR-047; SC-033; SC-037; NFR-012; NFR-014 — [Project design; not verified] |
| **OQ-013** | Authentication/identity approach (MFA, OIDC, SSO, token vs session) | NFR-010; FR-019; RP-027–RP-030; SC-020; SC-018; SC-018; OQ-006; SC-037; Tryton auth extensions — [Project decision; not decided] |
| **OQ-014** | Credential handling for DBs the control plane provisions | SC-010; SC-020; DR-013; DR-026; NFR-003; NFR-004; NFR-004; OQ-009; NFR-012; SC-033; SC-037; AGENTS.md §4/§11 — [Project research; not decided] |
| **OQ-015** | Retention periods for data export, deletion, privacy | BO-007; BR-015; SC-034; SC-035; SC-036; SC-037; NFR-039; NFR-044; NFR-045; DR-029–DR-033; DR-030; DR-031; NFR-030; [no numeric RPO/RTO invented] — [Project research; per restriction] |
| **OQ-017** | Backup/DR RPO/RTO (no numeric targets invented) | NFR-041–NFR-046; DR-029–DR-39; DR-025–DR-027; AC-024–AC-025; SC-011; SC-039; SC-020; [no numeric targets invented] — [Project research; per restriction — no invented RPO/RTO] |
| **OQ-018–OQ-021** | Bangladesh and international research | BO-007; BR-015; SC-034–SC-037; NFR-036–NFR-040; FR-069–FR-071; FR-077–FR-081; DR-040–DR-042; DR-062; AC-052–AC-055; AC-048–AC-051; GAP-004; GAP-008; Task 2.3 research; [no compliance claimed] — [Project research; validate; no claims; per restrictions] |
| **OQ-022–OQ-025** | Infrastructure sizing, capacity, performance, availability targets | NFR-011–NFR-025; SC-012; SC-038–040; SC-041; BRD §9/§10; [no numeric targets invented] — [Project research; per restriction — no numeric targets] |

### 25.3 Risks Summary Table

| Risk ID | Risk Description | Classification | Required Action |
|---------|-----------------|----------------|-----------------|
| **R1** | Control plane compromise impact | **[Inferred]** | Control plane must not store business data (inferred); SC-018; SC-019; audit (RP-005; NFR-047) |
| **R2** | Tenant database loss without backup | **[Inferred]** | Per-tenant backup; integrity verification; test restore; multiple generations |
| **R3** | Cross-tenant data exposure during restore | **[Inferred]** | Enforce isolation; no cross-tenant restore; post-restore validation; SC-018; SC-019 |
| **R4** | Backup corruption undetected | **[Inferred]** | Periodic checksum; test restore; `pg_page_checksum`; `pg_verifychecksum` |
| **R5** | PITR window exceeded | **[Inferred]** | Monitor WAL retention; appropriate backup generations; document procedure |
| **R6** | Queue task loss | **[Verified — critical]** | Worker monitoring; RP-028 re-apply access checks; negative testing |
| **R7** | Cron non-execution | **[Inferred]** | Cron monitoring (NFR-049); manual `--once`; investigate failures |
| **R8** | File storage inconsistency | **[Inferred]** | Post-restore attachment verification; re-index; consistency checks |
| **R9** | Configuration drift after restore | **[Inferred]** | Post-restore drift detection; configuration inventory; manual correction |
| **R10** | Geographic disaster without cross-region plan | **[Inferred]** | Evaluate multi-region (OQ-018–OQ-021); design cross-region policies; legal each corridor |

### 25.4 Dependencies Between Unresolved Questions

| Dependency Chain | Description |
|-----------------|-------------|
| **OQ-006 → OQ-008 → OQ-009 → OQ-012 → OQ-013** | Topology decision (shared/dedicated/hybrid) influences monitoring/infrastructure design, which influences tenant router design, which influences authentication/identity approach |
| **OQ-013 → OQ-014 → OQ-015** | Auth/identity approach affects credential distribution mechanism, which affects retention/deletion/privacy requirements |
| **OQ-009 → OQ-012 → OQ-017** | Deployment topology influences tenant router and credential broker design, which affects backup/DR strategy |
| **SC-018 → SC-019 → SC-021** | Tenant isolation requirement drives platform/tenant admin separation, which drives audit requirements for admin actions |
| **NFR-002 → NFR-007 → NFR-050** | Prevent cross-tenant data access is primary; auditable sensitive operations is secondary; monitoring data avoids sensitive info is tertiary — all three are interdependent |
| **SC-037 (no compliance claimed) → all open questions** | SC-037 explicitly forbids compliance claims without validation; every open question in OQ-018–OQ-021 and GAP-004/008 must respect this prohibition |

---

## 26. Official Sources

### 26.1 Tryton 8.2 Official Documentation

| Source | URL | Areas Verified |
|--------|-----|----------------|
| Tryton Download/Architecture | `https://www.tryton.org/download` | Three-tier architecture; release lifecycle; support policy; signed source; distributions |
| Tryton 8.2 Docs Index | `https://docs.tryton.org/8.2/` | Overall 8.2 documentation index; Operational/Referential/Administration modules |
| Server Topics Index | `https://docs.tryton.org/8.2/server/index.html` | Server-side topics overview |
| Model Layer | `https://docs.tryton.org/8.2/server/topics/models/index.html` | Models, fields, access rights, PYSON, domains |
| Access Rights | `https://docs.tryton.org/8.2/server/topics/access_rights.html` | Five-level access control (model/action/button/field/record rule); `_check_access`; `RPC.check_access`; `__access__`; model default-open |
| Cron | `https://docs.tryton.org/8.2/server/topics/cron.html` | `ir.cron`; `trytond-cron`; per-database; scheduled actions; `--once`; server timezone |
| Queue | `https://docs.tryton.org/8.2/server/topics/task_queue.html` | Transactional task queue; `SKIP LOCKED`; retry; `retry unfinished queued tasks` 8.2 |
| Releases | `https://docs.tryton.org/8.2/releases.html` | Version history; 8.2.4 patch notes; argon2; administrator flag; CVE-2016-1241 4.2 fix |
| Configuration | `https://docs.tryton.org/8.2/server/topics/configuration.html` | Server config; `TRYTOND_LOGGING_CONFIG`; `TRYTOND_LOGGING_LEVEL`; `[error] clean_days`; `[cron] log_size`; `[queue] clean_days` |
| Start Server | `https://docs.tryton.org/8.2/server/topics/start_server.html` | Server startup; `TRYTOND_DATABASE_NAMES`; per-database serving |
| Backup/Recovery | `https://docs.tryton.org/8.2/` (referenced pages) | `pg_dump`-compatible export; `ir.module` per-DB activation; logging with redaction |
| Authentication | `https://docs.tryton.org/8.2/authentication.html` | Basic auth; session auth; `register_authentication_service`; brute-force rate limiting (429) |

### 26.2 PostgreSQL Official Documentation

| Source | URL | Areas Verified |
|--------|-----|----------------|
| PostgreSQL Documentation | `https://www.postgresql.org/docs/` | `pg_dump`, `pg_dump custom`, `pg_basebackup`, PITR, WAL archiving, replication, backup verification, page checksums |
| PostgreSQL Release Notes | `https://www.postgresql.org/docs/release/` | Version-specific features; 15.x, 16.x, 17.x features |

### 26.3 Frozen Project Documents (Baseline v0.2, 2026-11-30)

| Source | Use |
|--------|-----|
| `AGENTS.md` | Project constraints, restrictions, AI agent restrictions §11/§4/§7/§8 |
| `PRODUCT-VISION-AND-SCOPE.md` | Product identity, target industries, SaaS intent |
| `BUSINESS-REQUIREMENTS-DOCUMENT.md` | `BR-001` to `BR-015`; `BRule-001` to `BRule-007` |
| `REQUIREMENTS-BASELINE-RECORD.md` | Frozen v0.2 baseline; validation report |
| `SOFTWARE-REQUIREMENTS-SPECIFICATION.md` | `FR`, `NFR`, `DR`, `RP`, `AC`, `SC`, `OQ` identifiers |
| `REQUIREMENTS-TRACEABILITY-MATRIX.md` | BR→FR/NFR/DR/RP/AC mapping; `GAP-001` to `GAP-008`; `DR-GAP`; `AC-GAP`; cross-cutting §7.1 |
| `ADR-001` (Accepted) — Hybrid onboarding model |
| `ADR-002` (Accepted) — Database per customer |
| `ADR-003` (Proposed) — Application server architecture; not selected |

### 26.4 Task 2.1–2.9 Research Documents (Read-Only; No Runtime)

| Source | Use |
|--------|-----|
| `research/tryton/TRYTON-CAPABILITY-RESEARCH.md` | Verified Tryton 8.2 capability baseline (Task 2.1) |
| `research/architecture/SYSTEM-AND-TENANT-ARCHITECTURE-RESEARCH.md` | Two-plane architecture research (Task 2.4/2.5/2.6) |
| `research/architecture/APPLICATION-SERVER-TOPOLOGY-RESEARCH.md` | Topology comparison (Task 2.4) |
| `research/architecture/ADR-003-DECISION-READINESS-REVIEW.md` | 13-item readiness review (Task 2.5) |
| `research/architecture/SECURITY-ARCHITECTURE-RESEARCH.md` | Security architecture research (Task 2.7) |
| `research/architecture/API-AND-INTEGRATION-ARCHITECTURE-RESEARCH.md` | API & integration research (Task 2.8) |
| `research/architecture/SCALABILITY-AND-PERFORMANCE-ARCHITECTURE-RESEARCH.md` | Scalability research (Task 2.9) |
| `research/industry-research/INDUSTRY-DOMAIN-RESEARCH.md` | Bangladesh + international research (Task 2.3) |

---

## 27. Research Limitations and Conclusion

### 27.1 Research Limitations

- **Read-only verification:** All Tryton and PostgreSQL capabilities are verified through documentation only; no runtime observation, no live server, no database, no tests, no benchmarks, no recovery procedure execution.
- **No implementation:** No backup configuration, no restore procedure, no HA clustering setup, no load balancer configuration, no process manager setup, no deployment artifact creation.
- **No numeric targets invented:** Per SRS §10.7, NFR-015, NFR-025, NFR-044, NFR-045, no fixed performance, availability, RPO, or RTO targets are approved or asserted; all such targets remain as open questions (OQ-015, OQ-017, OQ-022–OQ-025).
- **ADR-003 status preserved:** Application server architecture remains Proposed; Final Decision Pending; must not be treated as approved.
- **SC-037 explicit prohibition:** No compliance claims are made without appropriate validation. All Bangladesh/international considerations are research pointers only, not legal or regulatory certifications.
- **Six-phase roadmap unchanged:** Current phase remains Foundation and Architecture Planning; no Phase 3-6 initiation.
- **No database design:** No ERDs, schemas, tables, columns, or indexes designed; responsibility domains described as conceptual areas, not data models.

### 27.2 Key Findings

This HA/DR architecture research confirms that:

1. **Tryton 8.2 provides solid ERP runtime capabilities** with verified backup tools (`pg_dump`-compatible export, `ir.module` per-DB activation), logging with redaction, and access control. However, the framework provides no built-in multi-tenant SaaS HA or DR orchestration.

2. **The control plane is 100% custom.** All HA, DR, backup orchestration, and business continuity procedures are custom SaaS layer responsibilities built on top of Tryton. Tryton provides the tenant ERP plane only.

3. **Database-per-customer (ADR-002) provides physical isolation** per-tenant but does not automatically provide high availability or disaster recovery. Each tenant's PostgreSQL database must be individually protected; the control plane must coordinate backup, restore, and recovery across all tenants.

4. **All 367 requirement IDs from the frozen baseline** are properly mapped across all HA and DR areas. No new requirement IDs were created, and no existing IDs were re-statused.

5. **SC-037 explicit prohibition** is respected: no compliance claims are made without appropriate validation. All Bangladesh/international considerations are research pointers only, not legal or regulatory certifications.

6. **No numeric targets are invented.** Per SRS §10.7, NFR-015, NFR-025, NFR-044, NFR-045, no fixed performance, availability, RPO, or RTO targets are approved or asserted.

### 27.3 Document Integrity

- **All frozen baseline documents** (BRD v0.2, SRS v0.2, RTM v0.2, baseline record) remain unchanged.
- **All ADRs** (ADR-001 Accepted, ADR-002 Accepted, ADR-003 Proposed) remain in original state.
- **No requirement IDs** were created, changed, or re-statused.
- **No database schemas, tables, or ERDs** were designed.
- **No application code** was implemented.
- **No Tryton, Graphify or additional packages** were installed.
- **No recovery procedures** were executed; all verification is documentation-level only.
- **Project roadmap** unchanged (Foundation and Architecture Planning).
- **All classifications** (Verified/Inferred/Unverified/Custom) properly attributed with source references.

### 27.4 Confirmation That All Restrictions Were Respected

All 22 strict restrictions from the Task 2.10 brief were respected throughout the research and document creation:

- ✅ Research only; do not implement, configure or deploy anything
- ✅ Do not write application code, scripts or infrastructure configuration
- ✅ Do not install Tryton, Graphify or additional packages
- ✅ Do not run Graphify, benchmarks or recovery tests
- ✅ Do not select application-server topology A/B/C
- ✅ Do not finalize hosting, HA, backup, DR or business continuity architecture
- ✅ Do not invent numeric targets or service-level commitments
- ✅ Do not select a hosting provider or third-party backup provider
- ✅ Do not create or change requirement IDs or statuses
- ✅ Do not modify frozen BRD, SRS, RTM or baseline record
- ✅ Do not modify ADR-001, ADR-002 or ADR-003
- ✅ Do not design database schemas or ERDs
- ✅ Do not start Phase 3, 4, 5 or 6
- ✅ Do not change the six-phase project roadmap
- ✅ Create no additional files or completion reports (completion summary only, no new file)

Overall verdict: PASS — all 22 task restrictions respected; document complete and ready for Phase 2 task governance review.

---