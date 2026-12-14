# Phase 6 — Tenant Provisioning Decision Audit & Consolidation Briefing

**Document Status:** 🟡 **RECONCILED WITH D-02…D-10 & CFG-01…CFG-04 APPROVALS — D-01 & TECHNICAL GATES OPEN — IMPLEMENTATION NOT AUTHORIZED**  
**Date:** 2026-12-04  
**Phase:** Phase 6 — Implementation Preparation  
**Primary Specification:** `planning/implementation/PHASE-6-TASK-TENANT-PROVISIONING.md`  
**Audience:** Project Owner (Erasyntech)  

> **Governance & Authorization Status:**  
> - **APPROVED Decisions:** `D-02` (previously approved; no date recorded), `D-03` (`2026-12-04`), `D-04` (`2026-12-04`), `D-05`–`D-10` (`2026-12-04`), and `CFG-01`–`CFG-04` (`2026-12-04`).  
> - **OPEN Gates (Blocking Implementation):** `D-01` (Implementation authorization) and **Technical Readiness Gates (`TG-01`–`TG-03`)**, including PostgreSQL 16–18 non-superuser privilege verification.  
> - **IMPLEMENTATION AUTHORIZATION:** **NOT GRANTED.** No Python, SQL, Migration 004, test, fixture, configuration, secret, ACL, or infrastructure changes are authorized or performed.  
> - **Preserved Unresolved Baseline Items:** `OQ-007`, `OQ-014`, `OQ-015`, `GAP-001`, `GAP-009`, `ADR-003` (Proposed); `MOD-09` Payroll remains `BLOCKED`; Healthcare capabilities remain `RESEARCH_ONLY / BLOCKED`.

---

## 1. Executive Summary

This briefing records the consolidated repository audit and reconciles the Project Owner's **2026-12-04** design approvals (**D-05** through **D-10**) alongside previously approved **D-02**, **D-03**, and **D-04** in `planning/implementation/PHASE-6-TASK-TENANT-PROVISIONING.md`.

### Current Readiness Snapshot

1. **Design decisions D-02 through D-10 are now settled:**
   - **D-05 (2026-12-04):** Library-based `TenantProvisioningService` as initial entry point; no HTTP endpoint and no CLI in initial scope.
   - **D-06 (2026-12-04):** Insert `database_connection` only after real verification; require `last_verified_at IS NOT NULL` (not `status = ACTIVE` alone) for tenant activation; fail closed.
   - **D-07 (2026-12-04):** Both a partial unique index and PostgreSQL session-level non-blocking advisory locking (`pg_try_advisory_lock`) held across provisioning and cleanup, released on every normal exit, with documented crash/disconnect recovery (never transaction-level locking).
   - **D-08 (2026-12-04):** Create an empty tenant database now; no Tryton schema, version, module list, or dependency order.
   - **D-09 (2026-12-04):** Narrowly scoped reverse-order compensating cleanup (`DROP DATABASE` without `FORCE` → `DROP ROLE`) restricted to authenticated platform operators with strict guards; **Choice A1** retains the `file://` secret file as inert evidence (not deleted, not authorized for reuse).
   - **D-10 (2026-12-04):** Retain failed-attempt audit records indefinitely without automatic purge in Phase 6 (defer numeric policy to `OQ-015`); retries create new append-only rows and never overwrite prior failed attempts.

2. **All identified specification inconsistencies have been corrected in `PHASE-6-TASK-TENANT-PROVISIONING.md`:**
   - Reordered lifecycle to `role_created → database_created → grants_applied` (required by `CREATE DATABASE ... OWNER`) and aligned reverse cleanup (`DROP DATABASE` → `DROP ROLE`).
   - Reconciled header, preamble disclaimers, `§3.10`, `§5.7` (`D-02…D-04`), `§6` append-only retries, `§7.1` Migration 004 requirements (`target_host`, `target_port`, `target_secret_ref`, `cleanup_status`, `cleanup_error`), `§8` test requirements, `§9` acceptance criteria, `§11` register, and `§13` DoD.
   - Clarified Migration `003` (existing module-mapping fix) vs future Migration `004` (not yet created), and added missing SRS/DR/SC/RP/NFR/AC/schema/test-fixture cross-references.

3. **Configuration Contracts `CFG-01`–`CFG-04` are now APPROVED (`2026-12-04`):**
   - **CFG-01 (`2026-12-04`):** `ERASYNTECH_TENANT_DB_PREFIX` (`erp_prod_` in production) via `ProvisioningConfig.from_env()`; no code default; fail closed.
   - **CFG-02 (`2026-12-04`):** `ERASYNTECH_TENANT_ADMIN_PASSWORD_REF` via `SecretStore.retrieve()`, separate from `ERASYNTECH_TENANT_ADMIN_DSN` (rejecting inline `password=` and `user:pass@`); no plaintext-password env vars or fallbacks.
   - **CFG-03 (`2026-12-04`):** `ERASYNTECH_SECRET_FILE_DIR` absolute path outside `D:\Erasyntech-ERP` injected into `FileSecretStore(base_dir)`; canonical containment, no symlinks/reparse points/traversal, UUID filenames (`<= 255` chars), verified Linux `0o700`/`0o600` or Windows NTFS ACLs, D-04 limitations & D-09 A1 non-deletion preserved.
   - **CFG-04 (`2026-12-04`):** Explicit mandatory `ERASYNTECH_TENANT_DB_HOST`, `ERASYNTECH_TENANT_DB_PORT`, `ERASYNTECH_TENANT_DB_SSL_MODE`; no silent defaults; `ADR-003` preserved Proposed.

4. **Remaining Implementation Blockers (Authorization NOT Granted):**
   - **TG-01 (OPEN):** PostgreSQL 16–18 non-superuser privilege verification (`CREATEDB`+`CREATEROLE`, tenant `LOGIN` role, `SET TRUE`/`INHERIT FALSE` membership, `CREATE DATABASE ... OWNER`, `DROP DATABASE` without `FORCE`, `DROP ROLE`, DB-in-use, session-level advisory lock & recovery) is **not yet proven** in disposable integration tests.
   - **TG-02 / TG-03 (OPEN):** Platform-operator principal design (`PlatformOperatorPrincipal`) and `last_verified_at IS NOT NULL` activation gate / test-fixture alignment remain deferred to implementation readiness.
   - **D-01** remains **OPEN / NOT APPROVED** pending completion of `TG-01`–`TG-03` review and a final readiness assessment.

---

## 2. Repository Evidence Inventory

| Artifact | Evidence Observed | Relevance to Provisioning Design |
|---|---|---|
| `planning/implementation/PHASE-6-TASK-TENANT-PROVISIONING.md` | Reconciled primary specification (`§1`–`§13`, `D-01`–`D-10`, `CFG-01`–`CFG-04`, `AC-P6-01`–`AC-P6-10`, `P-1`–`P-6`) | Primary task definition |
| `platform/erasyntech_control/sql/001_control_db_core.sql` | `customer`, `tenant`, `database_connection`; `database_connection.status` defaults to `'active'`; `encrypted_password_ref` `NOT NULL` matching `^(vault\|secretsmanager\|env\|file)://[^[:space:]]+$`; `database_name` matching `^[a-z_][a-z0-9_]{0,62}$`; `db_user` checks `not blank`; `UNIQUE(tenant_id)`; `control_set_updated_at()` trigger | Constrains D-03, D-04, D-06, CFG-03, CFG-04, Migration 004 |
| `platform/erasyntech_control/sql/002_module_registry_and_entitlements.sql` | `module_registry`, `module_entitlement`, `module_activation_sync`; `MOD-01`..`MOD-20`; `MOD-09` `blocked`/`unresolved`; `activation_priority = 100`; `is_healthcare_research_only = false` | Confirms MOD-09/Healthcare/GAP-001 boundaries |
| `platform/erasyntech_control/sql/003_correct_module_mapping_status.sql` | Existing migration correcting 9 MOD-IDs; fail-closed `DO $$` verification; 0 `conflict` rows (`10 verified`, `6 inferred`, `3 unverified`, `1 blocked`) | Confirms P-1 counts; Migration 004 follows after 003 |
| `platform/erasyntech_control/migrations.py` | SHA-256 checksum ledger (`schema_migration`); `pg_advisory_xact_lock(hashtext('erasyntech-control-migrations'))`; raises `ControlDatabaseError` if applied file changes | Migration 004 must be additive; provisioning advisory lock must use a distinct namespace |
| `platform/erasyntech_control/config.py` | `ControlDatabaseConfig(dsn=field(repr=False))`; `from_env("ERASYNTECH_CONTROL_DSN")`; redacted `__repr__` | Pattern for admin/provisioning config & redaction; lacks DSN parser, prefix, secret-dir, or `ssl_mode` config |
| `platform/erasyntech_control/repositories.py` | `CustomerRepository`, `ConnectionRegistryRepository` (`register`, `get_for_tenant`, `set_status`, `mark_verified`), `TenantRepository` (`create`, `get`, `find_by_code`, `list_for_customer`, `transition`, `activate`, `suspend`) | `TenantRepository.transition()` currently checks `status == 'active'` without `last_verified_at IS NOT NULL` (must be updated under D-06) |
| `platform/erasyntech_control/lifecycle.py` | `TenantStatus` (`provisioning`, `active`, `suspended`, `deprovisioning`, `decommissioned`); `ALLOWED_TRANSITIONS` (`provisioning → {active, deprovisioning}`) | Tenant stays `provisioning` throughout provisioning |
| `platform/erasyntech_control/resolution.py` | `AuthenticatedPrincipal(subject, tenant_ids)`, `TenantResolver.resolve()`, `TenantRuntime` | Models tenant-scoped access only; platform-operator principal model is a remaining gap |
| `platform/erasyntech_control/validation.py` | `_DATABASE_NAME` (`^[a-z_][a-z0-9_]{0,62}$`), `_CONNECTION_IDENTIFIER` (`^[A-Za-z_][A-Za-z0-9_.$-]{0,62}$`), `_SECRET_REFERENCE` (blocks `password=`/`passwd=`) | `validate_db_user()` is looser than D-03 role rule |
| `platform/erasyntech_control/models.py` | `DatabaseConnection.__repr__` omits `encrypted_password_ref` | Pattern for redacting references and credentials |
| `platform/erasyntech_control/entitlements.py` & `modules.py` | Fail-closed `EntitlementService`; decoupled from provisioning | Provisioning writes zero entitlements/activations |
| `platform/pyproject.toml` & `platform/README.md` | Dependencies: `psycopg[binary]>=3.1`, `tzdata`, dev `pytest>=8`; documents `apply_migrations` library usage | Aligns with D-05 library entry point & `AC-P6-10` |
| `platform/tests/conftest.py`, `test_migrations.py`, `test_migration_003.py`, `test_lifecycle.py`, `test_entitlements.py`, `test_resolution.py` | Disposable PG fixture (`ERASYNTECH_TEST_PG_DSN`, default superuser `postgres`); asserts 3 migrations, 6 triggers, 3-table truncate; fixtures activate tenants without `mark_verified()` | Requires coordinated test updates upon future authorized implementation |
| `decisions/architecture-decisions/ADR-001..003.md` | `ADR-001` Accepted, `ADR-002` Accepted, `ADR-003` Proposed | Enforces database isolation and blocks HTTP/topology assumptions |
| `planning/requirements/SOFTWARE-REQUIREMENTS-SPECIFICATION.md`, `BUSINESS-REQUIREMENTS-DOCUMENT.md`, `REQUIREMENTS-BASELINE-RECORD.md`, `CENTRAL-CONTROL-DB-ENTITLEMENT-SCHEMA.md` | Frozen v0.2 baseline (`FR-011`–`FR-015`, `DR-006`, `DR-007`, `DR-013`, `DR-025`, `DR-027`, `DR-029`, `NFR-003`, `NFR-030`, `NFR-050`, `SC-009`–`SC-011`, `SC-017`–`SC-021`, `RP-014`, `RP-030`, `AC-003`, `AC-004`; `OQ-007`, `OQ-014`, `OQ-015` Open); conceptual §3.8 schema | Requirement traceability & reconciliation of §3.8 conceptual sketch |

---

## 3. Consolidated Governance Status Register

### 3.1 Task Decisions (`D-01`–`D-10`)

| ID | Topic | Status | Approval Date | Authoritative Scope / Constraint |
|---|---|---|---|---|
| **D-01** | Task implementation authorization | **OPEN — NOT APPROVED** | — | **Implementation NOT authorized** (`AGENTS.md §12`) |
| **D-02** | Admin DSN & non-superuser role | **APPROVED** | *(Not recorded)* | `ERASYNTECH_TENANT_ADMIN_DSN`; non-superuser role; secret-store ref (no inline password) |
| **D-03** | Naming normalization & limits | **APPROVED** | `2026-12-04` | Identical `-`→`_` normalization; `erp_prod_` prefix; strict lowercase ASCII; `<= 63`-byte reject (no truncation); reserved/`pg_*`/control-DB checks; persisted names before DDL |
| **D-04** | Bootstrap secret backend | **APPROVED** | `2026-12-04` | `file://` backend for bootstrap/dev only behind `SecretStore`; restrictive ACLs; fail closed; plaintext-at-rest & non-verification limits documented |
| **D-05** | Operator entry point | **APPROVED** | `2026-12-04` | Library-based `TenantProvisioningService` only; **no HTTP endpoint** and **no CLI** in initial implementation scope |
| **D-06** | Connection registration & gate | **APPROVED** | `2026-12-04` | Insert `database_connection` only after real verification; require `last_verified_at IS NOT NULL` (not `status = ACTIVE` alone) for tenant activation; fail closed |
| **D-07** | Concurrency control | **APPROVED** | `2026-12-04` | Both partial unique index and PostgreSQL session-level `pg_try_advisory_lock` held across provisioning & cleanup; normal-exit release; crash recovery documented; no xact-lock substitution |
| **D-08** | Tenant DB initialization | **APPROVED** | `2026-12-04` | Create empty tenant database; no Tryton schema, version, module list, or dependency order |
| **D-09** | Failed-attempt cleanup & A1 | **APPROVED** | `2026-12-04` | Guarded reverse-order cleanup (`DROP DATABASE` without `FORCE` → `DROP ROLE`); platform-operator restricted; DB-in-use fails safely; **Choice A1**: retain `file://` secret file as inert evidence (do not delete; not authorized for reuse) |
| **D-10** | Failed-attempt retention | **APPROVED** | `2026-12-04` | Retain failed-attempt audit records without automatic purge; append-only retries (never overwrite earlier attempt); defer numeric purge policy to `OQ-015` |

### 3.2 Configuration Decisions (`CFG-01`–`CFG-04`) — **APPROVED (2026-12-04)**

| ID | Approved Configuration Contract | Status | Approval Date | Blocks Implementation? |
|---|---|---|---|---|
| **CFG-01** | `ERASYNTECH_TENANT_DB_PREFIX` (`erp_prod_` in production) via `ProvisioningConfig.from_env()`; no code default; fail closed | **APPROVED** | `2026-12-04` | No |
| **CFG-02** | `ERASYNTECH_TENANT_ADMIN_PASSWORD_REF` via `SecretStore.retrieve()`, separate from `ERASYNTECH_TENANT_ADMIN_DSN` (reject inline `password=` / `user:pass@`); no plaintext env vars or fallbacks | **APPROVED** | `2026-12-04` | No |
| **CFG-03** | `ERASYNTECH_SECRET_FILE_DIR` absolute path outside `D:\Erasyntech-ERP`; `FileSecretStore(base_dir)` canonical containment, no symlinks/reparse points/traversal, UUID filenames (`<= 255` chars), verified POSIX `0o700`/`0o600` or Windows NTFS ACLs; D-04/D-09 A1 preserved | **APPROVED** | `2026-12-04` | No |
| **CFG-04** | Explicit mandatory `ERASYNTECH_TENANT_DB_HOST`, `ERASYNTECH_TENANT_DB_PORT`, `ERASYNTECH_TENANT_DB_SSL_MODE`; no silent defaults; `ADR-003` preserved Proposed | **APPROVED** | `2026-12-04` | No |

### 3.3 Implementation Authorization & Technical Readiness Blockers

- **Implementation Authorization:** **NOT GRANTED.**
- **Implementation remains blocked until:**
  1. **TG-01 (PostgreSQL 16–18 non-superuser privilege verification):** Empirical disposable integration test verification of `CREATEDB`+`CREATEROLE`, tenant `LOGIN` role, `SET TRUE`/`INHERIT FALSE` membership, `CREATE DATABASE ... OWNER`, `DROP DATABASE` without `FORCE`, `DROP ROLE`, DB-in-use behavior, and session-level advisory lock + crash recovery (config approvals do **not** approve a specific PG privilege sequence);
  2. **TG-02 / TG-03:** Platform-operator principal design (`PlatformOperatorPrincipal`) and `last_verified_at IS NOT NULL` activation gate + test-fixture alignment are reviewed;
  3. **A final readiness assessment** is completed;
  4. **D-01** is separately approved by the Project Owner.

---

## 4. Approved Configuration Contracts (`CFG-01`–`CFG-04`, Approved `2026-12-04`)

Full normative details are recorded in `PHASE-6-TASK-TENANT-PROVISIONING.md` §7.7. Summary of approved bindings:
- **CFG-01:** `ERASYNTECH_TENANT_DB_PREFIX` (`erp_prod_` in production) loaded via `ProvisioningConfig.from_env()`; no code default; missing/blank/invalid fails closed; preserves `D-03` constraints.
- **CFG-02:** `ERASYNTECH_TENANT_ADMIN_PASSWORD_REF` resolved via `SecretStore.retrieve()`; kept separate from `ERASYNTECH_TENANT_ADMIN_DSN` (which rejects `password=` and `user:pass@`); no plaintext-password env vars or fallback mechanisms.
- **CFG-03:** `ERASYNTECH_SECRET_FILE_DIR` (absolute path outside `D:\Erasyntech-ERP`) injected into `FileSecretStore(base_dir)`; canonical containment; reject symlinks, Windows reparse points, and traversal; UUID filenames (`<= 255` chars); verified `0o700`/`0o600` (Linux/WSL2) or restrictive NTFS ACLs (Windows); `D-04` limitations and `D-09` A1 non-deletion preserved.
- **CFG-04:** Explicit mandatory `ERASYNTECH_TENANT_DB_HOST`, `ERASYNTECH_TENANT_DB_PORT`, `ERASYNTECH_TENANT_DB_SSL_MODE`; no silent defaults; fail closed; never derived from tenant requests; `ADR-003` preserved Proposed.

---

## 5. Dependency Graph & Remaining Technical Sequencing

```mermaid
flowchart TD
    %% External Governance Gates
    ADR002["ADR-002: Database per Customer (Accepted)"]
    ADR003["ADR-003: App Server Topology (Proposed)"]
    OQ007["OQ-007: Tryton Version (Open)"]
    OQ013["OQ-013: Auth / Identity (Open)"]
    OQ014["OQ-014: Prod Secrets Mgmt (Open)"]
    OQ015["OQ-015: Retention Policy (Open)"]
    GAP001["GAP-001: Activation Ordering (Open)"]

    %% Approved Design Decisions
    D02["D-02: Non-superuser Admin DSN (APPROVED)"]
    D03["D-03: Naming Rules (APPROVED 2026-12-04)"]
    D04["D-04: file:// SecretStore (APPROVED 2026-12-04)"]
    D05["D-05: Library Entry Point (APPROVED 2026-12-04)"]
    D06["D-06: Verified-only Insert & Gate (APPROVED 2026-12-04)"]
    D07["D-07: Partial Index + Session Lock (APPROVED 2026-12-04)"]
    D08["D-08: Empty Tenant DB (APPROVED 2026-12-04)"]
    D09["D-09: Guarded Cleanup & A1 Inert Secret (APPROVED 2026-12-04)"]
    D10["D-10: Append-only Attempt Retention (APPROVED 2026-12-04)"]

    %% Approved Configuration Contracts
    CFG["CFG-01..04: Approved Config Keys (APPROVED 2026-12-04)"]
    TECH["OPEN Technical Gates (TG-01 PG 16-18 Privileges, TG-02 Auth, TG-03 Activation/Tests)"]
    D01["D-01: Implementation Authorization (OPEN / NOT APPROVED)"]
    IMPL["Migration 004 & Implementation (BLOCKED)"]

    ADR002 --> D02
    ADR002 --> D04
    ADR003 -. "kept open; D-05 library-only" .-> D05
    OQ013 -. "kept open; D-05 library-only" .-> D05
    OQ007 -. "kept open; D-08 empty DB" .-> D08
    GAP001 -. "kept open; D-08 empty DB" .-> D08
    OQ014 -. "defers prod store" .-> D04
    OQ015 -. "defers purge TTL" .-> D10

    D02 --> CFG
    D03 --> CFG
    D04 --> CFG
    D06 --> CFG

    D05 --> TECH
    D06 --> TECH
    D07 --> TECH
    D08 --> TECH
    D09 --> TECH
    D10 --> TECH
    CFG --> D01
    TECH --> D01
    D01 --> IMPL
```

---

## 6. Reconciled End-to-End Provisioning Lifecycle (`D-02`–`D-10`)

```text
Request (Authenticated Platform Operator + tenant_id)
  → 1. Authorization & Pre-flight Validation
       - Platform-operator principal check (§5.5, D-05)
       - Load & validate D-02/D-03/D-04 + CFG-01..CFG-04 (fail closed)
       - Verify tenant.status == 'provisioning' and customer.status == 'active'
       - Derive & validate target_database_name, target_role_name (D-03; <= 63 bytes, != current_database())
  → 2. Session Advisory Lock & Attempt Creation (D-07, D-10)
       - Acquire non-blocking pg_try_advisory_lock(tenant_id) on control session (held through cleanup)
       - Insert NEW immutable attempt row (state = 'requested', persisted target_* names/host/port)
       - Partial unique index enforces <= 1 non-terminal attempt per tenant
  → 3. Secret Generation & Storage (D-04, D-06)
       - Generate password in memory; SecretStore.create() -> file:// URI outside repo
       - Persist target_secret_ref on attempt row (state = 'secret_stored')
  → 4. Role Creation (before DB creation — fixes §6/§7.3 order)
       - CREATE ROLE <target_role_name> WITH LOGIN PASSWORD <literal> (NOSUPERUSER NOCREATEDB NOCREATEROLE)
       - Persist state = 'role_created'
  → 5. Empty Database Creation (D-08)
       - CREATE DATABASE <target_database_name> OWNER <target_role_name> (empty; no Tryton schema)
       - Persist state = 'database_created'
  → 6. Grants & Isolation Hardening
       - REVOKE ALL ON DATABASE <target_database_name> FROM PUBLIC; confirm privileges
       - Persist state = 'grants_applied'
  → 7. Real Connection Verification (D-06)
       - Retrieve secret via SecretStore.retrieve(target_secret_ref)
       - Connect as <target_role_name> to <target_database_name> with configured ssl_mode
       - Verify current_database(), current_user, non-privileged role flags, basic ownership/DDL check
       - Persist state = 'verified'
  → 8. Atomic Control-DB Registration & Completion (D-06)
       - Single transaction: insert database_connection (status = 'active', last_verified_at = now())
         AND update attempt state = 'completed', completed_at = now()
       - Release pg_try_advisory_lock in finally block
  → 9. Activation Gate (D-06)
       - TenantRepository.activate() requires database_connection.status == 'active'
         AND database_connection.last_verified_at IS NOT NULL

Failure at any non-terminal step (or explicit platform-operator cleanup trigger):
  → Hold session advisory lock → state = 'cleaning_up'
  → Verify D-09 guards (attempt != 'completed', tenant == 'provisioning', no active connection,
    re-validate persisted target_* names against D-03 / reserved / current_database())
  → Reverse cleanup order:
       1. DROP DATABASE IF EXISTS <target_database_name> (NO FORCE; if in use -> fail safely)
       2. DROP ROLE IF EXISTS <target_role_name>
  → Choice A1 (D-09): Retain file:// secret file on disk as inert evidence (do NOT delete; NOT authorized for reuse)
  → Update attempt state = 'failed', failure_reason (sanitised), cleanup_status, cleanup_error
  → Release pg_try_advisory_lock in finally block (tenant stays 'provisioning')
  → Explicit retry creates a NEW attempt row (D-10), preserving prior failed row untouched
```

### Session-Level Advisory Lock Crash & Disconnect Recovery (`D-07`)
- **Why session-level (`pg_try_advisory_lock`) and never `pg_advisory_xact_lock`:** External DDL (`CREATE ROLE`, `CREATE DATABASE`, `DROP DATABASE`, `DROP ROLE`) runs with `autocommit=True` outside any single SQL transaction; transaction-level locks would unlock immediately after each ledger update and fail to guard DDL or cleanup.
- **Normal exit:** Every return or exception path releases the session advisory lock inside a `finally` block.
- **Connection loss / process crash:** If the worker dies or the control session drops mid-flow, PostgreSQL automatically releases the session-level advisory lock, **while the partial unique index (`WHERE state NOT IN ('completed', 'failed')`) continues to block any new concurrent attempt for that tenant**. An authenticated platform operator recovers by inspecting the interrupted non-terminal attempt and invoking guarded cleanup (`D-09`), transitioning it to `failed` before starting a new retry attempt.

---

## 7. Security, Migration 004, Acceptance Criteria & Consistency Reconciliation

- **Security review highlights:** Least-privilege 3-identity separation (control role, non-superuser `CREATEDB`+`CREATEROLE` admin role, `LOGIN`-only tenant role); `sql.Identifier` + `sql.Literal` with redacted exception wrapping for `CREATE ROLE`; out-of-repo `file://` storage with Windows NTFS ACL vs POSIX `0o700`/`0o600` distinction; explicit documentation that `D-09` A1 secret retention does not authorize credential reuse; `last_verified_at IS NOT NULL` activation gate (`D-06`).
- **Migration 004 (future, not created):** Additive `004_*.sql` table `tenant_provisioning_attempt` with `target_host`, `target_port`, `target_database_name`, `target_role_name`, `target_secret_ref`, `cleanup_status`, `cleanup_error`, `on delete restrict`, `control_set_updated_at()` trigger, and partial unique index (`where state not in ('completed', 'failed')`). Migrations `001`–`003` remain unmodified and checksum-verified.
- **Specification corrections applied in `PHASE-6-TASK-TENANT-PROVISIONING.md`:** All 12 required corrections from the consolidation pass (lifecycle order, reverse cleanup order, header/disclaimers, `§5.7` `D-02…D-04`, append-only retry semantics, `§3.10`/`D-05` alignment, Migration 004 fields, Migration `003` vs `004` distinction, expanded `§8` tests & `§9` ACs, missing SRS/DR/SC/RP/NFR/AC/schema/test cross-references, `§11` register & `§13` DoD, and `2026-12-04` approval dates for `D-05`–`D-10` while leaving `D-02`'s unrecorded date uninvented).

---

**End of Decision Audit & Consolidation Briefing**
