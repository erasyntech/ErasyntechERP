# Phase 6 — Task Definition: Tenant Provisioning Workflow

**Status:** 🟡 **DECISIONS D-02…D-10 & CFG-01…CFG-04 APPROVED — D-01 IMPLEMENTATION NOT AUTHORIZED (NOT IMPLEMENTED)**
**Date prepared:** 2026-12-04
**Last consolidated update:** 2026-12-04
**Phase:** 6 — Implementation Preparation
**Prepared by:** AI development agent
**Approval required from:** Project Owner (see §11 Decisions; `D-01` remains OPEN)

**Implementation Authorization Status:** **NOT GRANTED.** `D-01` remains **OPEN / NOT APPROVED**. No code, SQL, Migration 004, or test implementation may begin until remaining technical readiness gates (PostgreSQL 16–18 non-superuser privilege verification, platform-operator principal design, and `last_verified_at` activation gate/fixture alignment) are reviewed, a final readiness assessment is completed, and the Project Owner separately grants `D-01` implementation authorization.

**Authority sources:**
- ADR-001 (Accepted) — hybrid onboarding model
- ADR-002 (Accepted) — database per customer; control DB owns registries, connection registry, provisioning, and lifecycle
- ADR-003 (**Proposed**) — application-server architecture (unresolved)
- `AGENTS.md` §4 (SaaS architecture), §11 (AI agent restrictions), §12 (approved scope only)
- Frozen SRS v0.2 (`planning/requirements/SOFTWARE-REQUIREMENTS-SPECIFICATION.md`): `FR-011`–`FR-015`, `DR-006`, `DR-007`, `DR-013`, `DR-025`, `DR-027`, `DR-029`, `NFR-003`, `NFR-030`, `NFR-050`, `SC-009`–`SC-011`, `SC-017`–`SC-021`, `RP-014`, `RP-030`, `AC-003`, `AC-004`
- Conceptual entitlement schema: `planning/module-planning/CENTRAL-CONTROL-DB-ENTITLEMENT-SCHEMA.md` §3.1, §3.2, §3.7, §3.8
- Existing implementation: `platform/erasyntech_control/` — Migrations `001_control_db_core.sql`, `002_module_registry_and_entitlements.sql`, and `003_correct_module_mapping_status.sql`

> **Governance note:** Decisions **D-02**, **D-03**, **D-04**, **D-05–D-10**, and **CFG-01–CFG-04** are **APPROVED** and represent authoritative operational/design contracts. Decision **D-01** remains **OPEN / NOT APPROVED**, and **PostgreSQL 16–18 non-superuser privilege verification** remains an **OPEN** technical readiness gate (§10, §11.3). Nothing in this document resolves `OQ-007`, `OQ-014`, `OQ-015`, `GAP-001`, `GAP-009`, or `ADR-003`.

---

## 1. Objective

Provision a working, isolated, empty PostgreSQL database for a registered tenant, record it in the control database after real connection verification, and only then allow the tenant to become `active`.

Business outcome: onboarding a customer stops being a manual DBA procedure. An authorized platform operator can provision a tenant through the control-plane service, and a failure leaves a fully audited, immutable attempt record and safely cleaned external state instead of a half-created tenant.

---

## 2. What Already Exists

| Capability | Location | Relevance to this task |
|---|---|---|
| `customer`, `tenant`, `database_connection` tables | `platform/erasyntech_control/sql/001_control_db_core.sql` | Tenant rows and the connection registry are already modelled; `database_connection.status` defaults to `'active'` and `encrypted_password_ref` is `NOT NULL` |
| Tenant lifecycle state machine (`provisioning → active …`) | `platform/erasyntech_control/lifecycle.py` | `provisioning` is the correct pre-provisioning state; no new tenant status is needed |
| Activation guard (current partial implementation) | `TenantRepository.transition()` in `repositories.py` | Currently refuses `provisioning → active` unless a `database_connection` row exists **and** `status == 'active'`, **but does NOT yet check `last_verified_at IS NOT NULL`** (must be tightened per approved **D-06**) |
| Connection registry (`register`, `set_status`, `mark_verified`) | `repositories.py` | Currently `register()` inserts with `status = 'active'` and `last_verified_at = NULL`; under **D-06**, provisioning inserts `database_connection` only after verification and sets `last_verified_at` |
| Server-side tenant resolution | `AuthenticatedPrincipal`, `TenantResolver` in `resolution.py` | Models tenant-scoped access (`tenant_ids`) only; does **not** yet model platform-operator authorization (`SRS §7.1`) required by `§5.5` and **D-05 / D-09** |
| Module registry / entitlements / activation mirror | Migration `002`, Migration `003`, `modules.py`, `entitlements.py` | Provisioning must **not** create entitlements or activate modules implicitly |
| Migration ledger + checksums | `migrations.py` | Migrations `001`–`003` are applied and SHA-256 checksummed; Migration `004` must be a new additive file, never an edit of an applied migration |
| Integration test fixtures | `platform/tests/conftest.py`, `test_migrations.py`, `test_migration_003.py` | Currently assert exact 3-migration, 6-trigger, and 3-table truncation baselines; will require coordinated updates when Migration `004` and the `last_verified_at` activation guard are implemented |

**Gap:** there is no code that creates a PostgreSQL database or role, no provisioning attempt ledger (Migration `004` does not exist yet), no retry/cleanup logic, no platform-operator principal model, no `last_verified_at IS NOT NULL` check in `TenantRepository.transition()`, and no verification that the recorded connection actually works.

---

## 3. Scope — In Scope

1. **Future Migration 004** — additive provisioning attempt ledger (`tenant_provisioning_attempt`, applied after existing Migrations `001`–`003`; `001_control_db_core.sql`, `002_module_registry_and_entitlements.sql`, and `003_correct_module_mapping_status.sql` must not be edited). *Not yet created.*
2. **Naming rules** — deterministic, validated derivation of tenant database and role names from `tenant.tenant_code`, accepted by existing `database_connection` check constraints (`D-03` **APPROVED 2026-12-04**, §7.3; `ERASYNTECH_TENANT_DB_PREFIX` via `CFG-01` **APPROVED 2026-12-04**).
3. **Admin adapter** — a thin, injected interface (`DatabaseAdminAdapter`) for privileged non-superuser DDL operations (`create role`, `create database`, `grant`, `drop …`, connectivity probe) using `ERASYNTECH_TENANT_ADMIN_DSN` (`D-02` **APPROVED**, §7.5) and `ERASYNTECH_TENANT_ADMIN_PASSWORD_REF` (`CFG-02` **APPROVED 2026-12-04**). No business logic inside the adapter.
4. **Provisioning service & concurrency control** — `TenantProvisioningService` orchestrating steps, persisting immutable attempt records, enforcing single-flight concurrency via **both** a partial unique index and PostgreSQL session-level non-blocking advisory locking (`D-07` **APPROVED 2026-12-04**, §7.1).
5. **Secret handling** — generate/store the tenant role password through an injected `SecretStore` interface; persist only the secret reference; `file://` is the approved bootstrap/development backend (`D-04` **APPROVED 2026-12-04**, §7.6; `ERASYNTECH_SECRET_FILE_DIR` and path/ACL policy via `CFG-03` **APPROVED 2026-12-04**).
6. **Empty database & real verification** — create an empty PostgreSQL database (`D-08` **APPROVED 2026-12-04**); connect as the tenant role to the new database and confirm ownership/privileges before inserting `database_connection` as `active` with `last_verified_at` set (`D-06` **APPROVED 2026-12-04**).
7. **Failure path, cleanup, and retention** — immutable append-only attempt records retained without automatic purge (`D-10` **APPROVED 2026-12-04**); narrowly scoped reverse-order compensating cleanup (`DROP DATABASE` without `FORCE` → `DROP ROLE`) retaining the `file://` secret file as inert evidence (`D-09` **APPROVED 2026-12-04**); retries create a new attempt row without modifying control-database history.
8. **Activation gate** — tenant may transition from `provisioning` to `active` only when a `database_connection` row exists with `status = 'active'` **and** `last_verified_at IS NOT NULL` (`D-06` **APPROVED 2026-12-04**), enforced in `TenantRepository.transition()` and covered by tests.
9. **Tests** — against a real disposable PostgreSQL instance using a real non-superuser provisioning role (`CREATEDB` + `CREATEROLE`), alongside fault-injection fakes (`§8`).
10. **Operator entry point** — library-based `TenantProvisioningService` as the initial operator entry point (`D-05` **APPROVED 2026-12-04**). No HTTP endpoint and no CLI in initial implementation scope.

---

## 4. Scope — Explicitly Out of Scope

| Excluded | Reason |
|---|---|
| HTTP API endpoint for provisioning | Excluded from initial scope by **D-05**; depends on **ADR-003** (Proposed) and **OQ-013** (Open) |
| CLI command / wrapper for provisioning | Excluded from initial implementation scope by **D-05** (a future thin CLI may be separately considered) |
| Tryton server deployment, process supervision, reverse proxy, container orchestration | **ADR-003 is Proposed**; topology is not approved |
| Installing or seeding a Tryton version, schema, or template database | **D-08 APPROVED** (empty database only); **OQ-007 OPEN** |
| Module activation ordering, dependency resolution, `tryton.cfg` execution | **GAP-001 OPEN**; every module keeps `activation_priority = 100` |
| Creating entitlements or activating modules as part of provisioning | Entitlements are explicit grants (no plan derivation); provisioning only prepares the empty database |
| Subscription plans, pricing, tiers, trial logic | BRD §13 / SRS §9.3 not approved |
| Row-level security policies | Enforcement location undecided (ADR-003); isolation stays in `TenantResolver` / `EntitlementService` |
| Deleting `file://` secret files during failed-attempt cleanup | **D-09 Choice A1 APPROVED** (secret file retained as inert evidence) |
| Automatic purge / TTL deletion of failed-attempt records | **D-10 APPROVED** (retained without automatic purge; numeric policy deferred to **OQ-015**) |
| Full tenant deprovisioning / decommissioning implementation | Separate task; this task only must not make it harder |
| Backup, PITR, monitoring, HA configuration | Separate research/decision track |
| Storing any plaintext password, inline-password DSN, or key in Git, logs, or the control DB | ADR-002 §5, DR-013, NFR-003, NFR-050 |
| Healthcare capability activation | RESEARCH_ONLY / BLOCKED |
| MOD-09 Payroll | BLOCKED |

---

## 5. Hard Constraints

These are non-negotiable and must be reflected in the implementation and tests.

1. **No plaintext credentials.** The control DB stores only a secret-store reference matching `^(vault|secretsmanager|env|file)://[^[:space:]]+$` in SQL (`001_control_db_core.sql`) and `^(vault|secretsmanager|env|file)://\S+$` (plus rejection of `password=` / `passwd=`) in Python (`validation.py`), at most 255 characters. Passwords and inline-password DSNs must not appear in exception messages, logs, `__repr__()`, test fixtures, or migration files. All four schemes stay schema-valid; `file://` is the approved bootstrap/development backend (**D-04**, §7.6).
2. **Fail closed.** If the secret store, admin connection, configuration (`CFG-01`–`CFG-04`), naming validation, platform-operator authorization, customer status (`customer.status == 'active'`), or verification fails or is unavailable, provisioning stops and the tenant stays `provisioning`. No partial `active` state.
3. **`CREATE ROLE` / `CREATE DATABASE` / `DROP DATABASE` / `DROP ROLE` are non-transactional.** Provisioning cannot be one atomic SQL transaction. Correctness therefore comes from a persisted step ledger + session-level advisory locking (`D-07`) + idempotent retries + reverse-order compensating cleanup (`D-09`) — not from a single `BEGIN … COMMIT`.
4. **Never fabricate a successful verification.** `database_connection` is inserted **only after** a real connection attempt as the tenant role succeeds (`D-06`), and tenant activation requires **both** `database_connection.status == 'active'` **and** `database_connection.last_verified_at IS NOT NULL`.
5. **Server-side platform-operator authorization.** Provisioning and failed-attempt cleanup are platform operations (`SRS §7.1`, `SC-017`, `SC-019`, `RP-014`, `RP-030`, `AGENTS.md §4`). They must require an authenticated platform operator and must never be reachable through a tenant-supplied identifier or tenant-user principal.
6. **Additive migrations only (`NFR-030`).** Existing Migrations `001`–`003` are applied and SHA-256 checksummed (`migrations.py`). The provisioning attempt ledger is future Migration `004`, a new `.sql` file applied after `001`–`003`. Editing an applied migration raises `ControlDatabaseError` by design.
7. **No invented configuration values.** Hosts (`ERASYNTECH_TENANT_DB_HOST`), ports (`ERASYNTECH_TENANT_DB_PORT`), SSL modes (`ERASYNTECH_TENANT_DB_SSL_MODE`), role/database prefixes (`ERASYNTECH_TENANT_DB_PREFIX`), external secret-store directory (`ERASYNTECH_SECRET_FILE_DIR`), admin DSN (`ERASYNTECH_TENANT_ADMIN_DSN`), admin secret reference (`ERASYNTECH_TENANT_ADMIN_PASSWORD_REF`), and timeouts must come from approved configuration (**§11 D-02…D-04** and **§7.7 CFG-01…CFG-04**), never hardcoded defaults or silent fallbacks. Missing, blank, or invalid configuration fails closed before any DDL.
8. **Immutable append-only audit evidence (`D-10`, `D-09 A1`).** Failed attempt rows are never deleted or overwritten during retries (`DR-029`, `SC-021`). Cleanup applies only to external PostgreSQL artefacts (`DROP DATABASE` without `FORCE` → `DROP ROLE`), while retaining the `file://` secret file as inert evidence (`D-09` Choice A1). Retaining that inert secret file does **not** authorize reuse of the failed credential.

---

## 6. Approved State Model & Lifecycle Order

Provisioning has its own attempt state in `tenant_provisioning_attempt`, separate from `tenant.status`:

```text
requested → secret_stored → role_created → database_created → grants_applied → verified → completed

any non-terminal step (or cleanup trigger) → cleaning_up → failed
```

Rules:
- **Creation order (corrected):** Role creation (`role_created`) **must precede** database creation (`database_created`) so `CREATE DATABASE <database_name> OWNER <role_name>` can execute validly in PostgreSQL (§7.3).
- **Reverse cleanup order (`D-09`):** Cleanup executes `DROP DATABASE IF EXISTS <database_name>` (without `FORCE`) **before** `DROP ROLE IF EXISTS <role_name>`.
- **`tenant.status`:** Remains `provisioning` throughout the entire provisioning flow. Transition to `active` occurs via the activation gate (`TenantRepository.activate()`) only after `database_connection` is registered with `status = 'active'` and `last_verified_at IS NOT NULL` (**D-06**).
- **`database_connection` timing (`D-06`):** No `database_connection` row is inserted up-front. It is inserted **only after** real verification passes, in the same control-DB transaction that sets `last_verified_at` and marks the attempt `completed`.
- **Append-only retries (`D-10`):** `completed` and `failed` are terminal states for a specific `attempt_id`. An explicit retry after `failed` **must insert a new attempt row** inheriting the persisted `target_database_name` and `target_role_name` (and never overwriting the earlier failed attempt's `current_step`, `failure_reason`, `cleanup_status`, or timestamps).
- **Concurrency lock (`D-07`):** A non-blocking PostgreSQL session-level advisory lock (`pg_try_advisory_lock`) is held across both provisioning and cleanup, paired with a partial unique index allowing at most one active non-terminal attempt (`state NOT IN ('completed', 'failed')`, including `cleaning_up`) per `tenant_id`.

---

## 7. Implementation Architecture & Approved Contracts

> **Status distinction:** Subsections `§7.3`, `§7.5`, `§7.6`, `§7.7` (`CFG-01`–`CFG-04`), and the design rules explicitly tied to `D-05`–`D-10` reflect **Project Owner-approved decisions**. Exact SQL DDL for future Migration `004`, Python symbol names not yet implemented, and the open technical readiness gates (§11.3, including PostgreSQL 16–18 non-superuser privilege verification) remain pending `D-01` implementation authorization.

### 7.1 Future Migration 004 — `tenant_provisioning_attempt`

Migrations `001_control_db_core.sql`, `002_module_registry_and_entitlements.sql`, and `003_correct_module_mapping_status.sql` are already applied and checksummed.
**Migration 004 does not exist yet**; it must be a new additive `.sql` file and must never modify `001`–`003`.

*Reconciliation with Phase 4 conceptual schema (`CENTRAL-CONTROL-DB-ENTITLEMENT-SCHEMA.md §3.8`):* The earlier conceptual §3.8 sketch listed `provisioning_id`, `phase` (including `db_migrate`, `modules_activate`, `config_apply`), `status`, and `retry_count` on one mutable row. That conceptual sketch assumed Tryton schema/module activation (`OQ-007`/`GAP-001` open) and mutable retry counting. For Phase 6 (`D-08` empty DB, `D-10` append-only history), `tenant_provisioning_attempt` replaces that sketch with an append-only per-attempt ledger.

Required columns for `tenant_provisioning_attempt`:

| Column | Purpose |
|---|---|
| `attempt_id` (`uuid primary key`) | Idempotency and audit anchor |
| `tenant_id` (`uuid not null references tenant(tenant_id) on update restrict on delete restrict`) | One tenant, many append-only attempts over time; `on delete restrict` preserves audit evidence |
| `state` (`varchar(30) not null`) + check constraint | State model in §6 (`requested`, `secret_stored`, `role_created`, `database_created`, `grants_applied`, `verified`, `cleaning_up`, `completed`, `failed`) |
| `current_step` (`varchar(30) not null`) | Last attempted or completed step |
| `requested_by` (`varchar(255) not null`, non-blank check) | Authenticated platform-operator principal subject |
| `target_host` (`varchar(255) not null`, non-blank & no `://` check) | Exact host targeted by this attempt (`CFG-04`), enabling deterministic verification and retry/cleanup |
| `target_port` (`integer not null`, `between 1 and 65535`) | Exact PostgreSQL port targeted by this attempt (`CFG-04`) |
| `target_database_name` (`varchar(63) not null`, `^[a-z_][a-z0-9_]{0,62}$`) | Persisted target DB name (`D-03`); reused on retry/cleanup without re-deriving from `tenant` |
| `target_role_name` (`varchar(63) not null`, `^[a-z_][a-z0-9_]{0,62}$`) | Persisted target role name (`D-03`); reused on retry/cleanup without re-deriving from `tenant` |
| `target_secret_ref` (`varchar(255)`, nullable before `secret_stored`, `validate_secret_reference` regex) | External secret reference created for this attempt (`D-04`, `D-06`), retained as audit evidence (`D-09 A1`) without storing plaintext |
| `failure_reason` (`text`) | Sanitised failure reason (never a password or inline-password DSN) |
| `cleanup_status` (`varchar(20)`) | `'not_needed'`, `'pending'`, `'succeeded'`, or `'failed'` (with `cleanup_error text` for sanitised blocking reason such as `"database in use"`) |
| `requested_at`, `updated_at`, `completed_at` (`timestamptz`) | Audit timeline; attach existing `control_set_updated_at()` `BEFORE UPDATE` trigger |

**Concurrency controls (`D-07 APPROVED 2026-12-04`):**

1. **Partial unique index:**
   `CREATE UNIQUE INDEX tenant_provisioning_attempt_active_uidx ON tenant_provisioning_attempt (tenant_id) WHERE state NOT IN ('completed', 'failed');`
   This guarantees at most one active non-terminal attempt per tenant (including `cleaning_up`) at the storage level across crashes and connection drops, while allowing append-only historical `failed` rows.
2. **PostgreSQL session-level advisory locking:**
   - Must use `pg_try_advisory_lock` (or an equivalently safe non-blocking session-level advisory lock) keyed deterministically by `tenant_id` in a dedicated lock namespace (distinct from `migrations.py`'s `'erasyntech-control-migrations'` lock).
   - **Must NOT substitute transaction-level advisory locking (`pg_advisory_xact_lock`):** `CREATE ROLE`, `CREATE DATABASE`, `DROP DATABASE`, and `DROP ROLE` are non-transactional (`autocommit=True`), so a transaction-scoped lock would release prematurely between steps and fail to protect external DDL and cleanup.
   - **Lock lifetime:** Acquired before starting provisioning or cleanup and **held continuously across provisioning and compensating cleanup**; released explicitly in a `finally` block on every normal exit path (success, handled failure, or validation abort).
   - **Connection-loss / process-crash behavior & recovery:** If the worker process crashes or the control-DB session disconnects unexpectedly, PostgreSQL automatically releases the session-level advisory lock, **but the partial unique index keeps the interrupted attempt (`state NOT IN ('completed', 'failed')`) locked against duplicate new attempts**. Recovery requires an authenticated platform operator to inspect the non-terminal attempt and trigger explicit guarded cleanup (`D-09`) or recovery, transitioning that attempt to `failed` (or `completed` if already verifiable) before a new retry attempt can start.

*Test-suite impact note:* Adding Migration `004` will require updating existing baseline assertions in `platform/tests/conftest.py` (`migrated` list and `clean_database` `TRUNCATE`), `platform/tests/test_migrations.py` (`schema_migration` list and 6-trigger set), and `platform/tests/test_migration_003.py` (`ALL_MIGRATIONS`).

### 7.2 Components and Operator Entry Point — **D-05 APPROVED (2026-12-04)**

| Component | Responsibility | Must not |
|---|---|---|
| `DatabaseAdminAdapter` (protocol + PostgreSQL implementation) | Privileged non-superuser DDL (`CREATE ROLE`, `CREATE DATABASE`, `GRANT`/`REVOKE`, `DROP DATABASE` without `FORCE`, `DROP ROLE`, existence checks) and real tenant connectivity probe | Decide business flow, persist state, log secrets or SQL literals |
| `SecretStore` (protocol + `FileSecretStore` bootstrap implementation) | `create`, `retrieve`, `rotate` tenant role secret; return validated reference | Write plaintext to control DB, store inside repo, delete secret files on cleanup (`D-09 A1`) |
| `TenantProvisioningService` | **Approved initial operator entry point (`D-05`)**: principal auth check, pre-flight validation, session advisory lock + ledger writes, step orchestration, compensating cleanup, verification, `database_connection` registration | Bypass `TenantRepository` / `ConnectionRegistryRepository`, expose HTTP/CLI in initial scope, touch entitlements/modules |
| Repository additions | Create/advance/fail/cleanup-mark `tenant_provisioning_attempt` rows; tighten `TenantRepository.transition()` to require `database_connection.last_verified_at IS NOT NULL` (`D-06`) | Contain DDL or leak secret references in `__repr__` |

- **D-05 scope:** Library-based `TenantProvisioningService` is the approved initial operator entry point. **No HTTP endpoint and no CLI** are included in initial Phase 6 scope (a future thin CLI may be separately considered).
- **Platform-operator authorization:** Provisioning and cleanup require an authenticated platform-operator principal (`§5.5`, `SRS §7.1`), separate from `AuthenticatedPrincipal` tenant-user grants in `resolution.py`.
- Dependencies are constructor-injected so tests can substitute fault-injecting fakes without reading global admin DSNs deep in the call stack.

### 7.3 Naming, Initialization, and Configuration — **D-03 & D-08 APPROVED (2026-12-04)**

The Project Owner approved the following naming convention (**D-03**) and empty-database initialization (**D-08**). Implementations must follow them exactly and must not fall back to defaults.

**Derivation — the same rule for both artefacts:**

```text
normalized_tenant_code = tenant_code with every '-' replaced by '_'
database_name          = prefix + normalized_tenant_code
role_name              = prefix + normalized_tenant_code
```

- `prefix` comes from environment configuration via `ERASYNTECH_TENANT_DB_PREFIX` loaded through `ProvisioningConfig.from_env()` (**CFG-01 APPROVED 2026-12-04**, §7.7). Approved production value: **`erp_prod_`** (9 bytes, lowercase ASCII).
- The prefix is validated before use against `^[a-z_][a-z0-9_]*$`, must be non-empty, and must contain no uppercase or non-ASCII characters. A missing, empty, or invalid prefix is a configuration error: provisioning fails closed before any DDL. No default prefix may be substituted.
- Input is the stored, validated `tenant_code` (3–50 characters of `[a-z0-9-]`, no consecutive hyphens, lower-cased by `validate_tenant_code()`).

**Verified limits and rejection rules — all checked before any `CREATE`:**

| Check | Rule |
|---|---|
| Byte length | `len(name.encode("utf-8")) <= 63` for both names; on overflow **reject, never truncate** |
| Character set | database `^[a-z_][a-z0-9_]{0,62}$`; role `^[a-z_][a-z0-9_]{0,62}$` (stricter than existing `validate_db_user()`) |
| Reserved names | reject `postgres`, `template0`, `template1` |
| Reserved prefix | reject any name beginning with `pg_` (reserved by PostgreSQL) |
| Control database | reject a name equal to the configured control database name, read from the live control connection (`select current_database()`) |

**Database initialization (`D-08 APPROVED 2026-12-04`):**
- Create an **empty** PostgreSQL tenant database (`CREATE DATABASE <database_name> OWNER <role_name> ...`).
- Do **not** install or seed a Tryton schema, and do **not** infer a Tryton version, module list, or dependency order (`OQ-007`, `GAP-001`, `AC-P6-07`).

**Persistence, identifier safety, and role privileges:**
- Exact `target_database_name` and `target_role_name` are persisted on `tenant_provisioning_attempt` before any DDL and reused verbatim on verification, retry, and cleanup — never re-derived from mutable `tenant` rows.
- DDL identifiers are composed with `psycopg.sql.Identifier` (never string interpolation). Password literals in `CREATE ROLE` / `ALTER ROLE` use `psycopg.sql.Literal` (since PostgreSQL utility DDL rejects `$1` bind parameters) with strict exception/log redaction.
- The tenant role is created **before** `CREATE DATABASE ... OWNER`, with `LOGIN` only (`NO SUPERUSER`, `NO CREATEDB`, `NO CREATEROLE`, `NO REPLICATION`, `NO BYPASSRLS`), and `REVOKE ALL ON DATABASE <database_name> FROM PUBLIC` is enforced.

**Verified implementation constraints:**
- `database_connection.database_name` already enforces `^[a-z_][a-z0-9_]{0,62}$`.
- `database_connection.db_user` only enforces `not blank` in SQL, and `validate_db_user()` accepts `A-Z`, `.`, `$`, `-`; the stricter `D-03` role rule must be enforced by a dedicated validator before any DDL.
- `tenant_code` is guaranteed lowercase `[a-z0-9-]` with no `--` by `validate_tenant_code()` and `001` constraints.
- The control database name is read via `select current_database()` on the live control connection (`ERASYNTECH_CONTROL_DSN` alone may omit `dbname`).

**Shared-cluster warning:** Staging and production are **not** assumed to run on separate PostgreSQL clusters. Only `erp_prod_` is approved here; any other environment sharing a cluster must use a distinct configured prefix.

### 7.4 Failure, Compensating Cleanup, and Retention — **D-09 & D-10 APPROVED (2026-12-04)**

- **Step durability:** Each step is persisted to `tenant_provisioning_attempt` **before** the next external DDL operation starts, while holding the session-level advisory lock (`D-07`).
- **Compensating cleanup (`D-09 APPROVED 2026-12-04`):**
  - Narrowly scoped compensating cleanup is approved for failed or incomplete provisioning attempts (`state != 'completed'`), triggered automatically on mid-flow failure or explicitly by an **authenticated platform operator**.
  - **Strict cleanup order:**
    1. `DROP DATABASE IF EXISTS <target_database_name>` **without `FORCE`** (never terminate active sessions or force-drop).
    2. `DROP ROLE IF EXISTS <target_role_name>`.
  - **Mandatory cleanup guards (all must hold before any `DROP`):**
    1. Attempt `state` is **not** `'completed'` (`completed` attempts are never dropped automatically or by failed-attempt cleanup).
    2. `tenant.status` remains `'provisioning'` (and no active `database_connection` row exists for `tenant_id`).
    3. `target_database_name` and `target_role_name` are read strictly from the persisted attempt record — **never** re-derived from mutable `tenant` rows.
    4. Persisted names are **re-validated** against `D-03` rules before any `DROP`, ensuring cleanup cannot target control databases (`current_database()`), `postgres`, `template0`, `template1`, or `pg_*` identifiers.
  - **Database-in-use / partial cleanup failure:** If `DROP DATABASE` fails because the database is in use (or PostgreSQL is unreachable), cleanup **fails safely** without terminating sessions or using `FORCE`, records `cleanup_status = 'failed'` and a sanitised `cleanup_error` blocking reason on the attempt row, preserves the original `failure_reason`, and leaves `tenant.status = 'provisioning'`.
  - **Secret deletion choice A1 (`D-09 APPROVED 2026-12-04`):** Retain the `file://` secret file as inert audit/forensic evidence during failed-attempt cleanup. **Do not delete secret files as part of failed-attempt cleanup.** Retaining the secret file does **not** mean the failed credential remains authorized for use (the PostgreSQL role is dropped and no `database_connection` row is registered; retries must generate a fresh credential/attempt).
- **Failed-attempt record retention (`D-10 APPROVED 2026-12-04`):**
  - Retain failed-attempt audit records indefinitely without automatic purge in this initial Phase 6 scope.
  - Numeric retention windows and purge policies are deferred to **OQ-015**.
  - Audit evidence is **append-only**: retries must insert a **new** attempt row and must never overwrite or delete prior failed-attempt history (`§5.8`).

### 7.5 Admin Connection Configuration — **D-02 APPROVED**

The Project Owner approved **D-02** (approval date not recorded in original spec; preserved unchanged). Implementations must follow it exactly and must not substitute a default.

| Element | Approved configuration |
|---|---|
| Configuration variable | `ERASYNTECH_TENANT_ADMIN_DSN` |
| Account | A dedicated PostgreSQL provisioning role that is **not** a superuser, distinct from the control-database identity and from every tenant role |
| Credential form | A secret-store reference, never an inline password in the DSN, in source, or in the control database |

Requirements:
- **No fallback.** If `ERASYNTECH_TENANT_ADMIN_DSN` is missing, empty, malformed, or contains an inline password, provisioning fails closed before any DDL (§5.2). No default DSN, host, user, or database may be assumed.
- **No inline password.** All four reference schemes remain schema-valid (§5.1); `file://` is the only backend approved for the first implementation (§7.6).
- **No leakage.** The DSN and resolved admin password must never be logged, included in `__repr__()` or exception text, or passed as process arguments (§5.1, §7.6).
- **Technical verification gate (OPEN — NOT YET PROVEN):** `CREATE DATABASE` requires `CREATEDB` and `CREATE ROLE` requires `CREATEROLE`, so the non-superuser provisioner necessarily holds both cluster-level attributes. Officially documented PostgreSQL 16–18 behavior grants `CREATEROLE` creators `ADMIN OPTION` on newly created roles, **not** `SET` or `INHERIT`; creating/dropping a database owned by the tenant role as a non-superuser requires `SET` membership (e.g., `SET TRUE`, `INHERIT FALSE`). **The exact PostgreSQL 16–18 non-superuser privilege sequence (`CREATEDB` + `CREATEROLE`, tenant `LOGIN` role, `SET TRUE` / `INHERIT FALSE` membership, `CREATE DATABASE ... OWNER`, `DROP DATABASE` without `FORCE`, `DROP ROLE`, DB-in-use behavior, and session-level advisory lock recovery) is NOT approved as proven and remains an OPEN technical readiness gate (§11.3) until established by disposable integration tests.**
- **Approved configuration bindings (`CFG-02` & `CFG-04` APPROVED 2026-12-04):** The admin password secret-store reference is supplied via `ERASYNTECH_TENANT_ADMIN_PASSWORD_REF` (`CFG-02`) and resolved via `SecretStore.retrieve()`, separate from `ERASYNTECH_TENANT_ADMIN_DSN` (which must reject inline `password=` or `user:pass@`). Tenant `host`, `port`, and `ssl_mode` are supplied via `ERASYNTECH_TENANT_DB_HOST`, `ERASYNTECH_TENANT_DB_PORT`, and `ERASYNTECH_TENANT_DB_SSL_MODE` (`CFG-04`). See §7.7.

### 7.6 Secret Storage and Credential Resolution — **D-04 APPROVED (2026-12-04)**

**Approved backend: `file://`** (first implementation only; limited bootstrap/development backend; **explicitly NOT approved as the production-ready secret-management solution**).

**Lifecycle for the first implementation (reconciled with D-06, D-09 A1, D-10):**
1. `TenantProvisioningService` generates the tenant role password in memory.
2. `SecretStore.create(…)` writes it to a secret file outside the Git repository and returns a validated `file://…` reference (matching §5.1 constraints, `<= 255` characters).
3. `target_secret_ref` is persisted on `tenant_provisioning_attempt` (`state = 'secret_stored'`) **before** `CREATE ROLE`.
4. `SecretStore.retrieve(target_secret_ref)` provides the password for `CREATE ROLE` and for the real verification connection (§5.4).
5. **Only after** verification succeeds (`D-06`), `database_connection` is inserted with `encrypted_password_ref = target_secret_ref`, `status = 'active'`, and `last_verified_at = now()`.
6. On failed-attempt cleanup (`D-09` Choice A1), `DROP ROLE` renders the credential unusable against PostgreSQL while the `file://` secret file is **retained as inert evidence** (never deleted by cleanup, and **never authorized for reuse**).
7. `SecretStore.rotate(…)` exists on the interface; rotation interval and full two-system (`SecretStore` + `ALTER ROLE`) procedure remain undecided (`OQ-014`).

**Mandatory security requirements (first implementation):**
1. Secret files are stored **outside the Git repository** — never inside the working tree, not even in a git-ignored directory within it.
2. Restrictive, platform-appropriate filesystem permissions: restrictive NTFS ACLs on Windows (noting `os.chmod` does not restrict NTFS access from other local Windows users); restrictive ownership and `0o700` directory / `0o600` file permissions on Linux/WSL2 where supported. Effective permissions must be **verified** rather than assumed applied (`CFG-03` **APPROVED 2026-12-04**, §7.7).
3. Never store plaintext secrets in Git/source files, control-DB columns, logs, exceptions, tracebacks, or test fixtures.
4. Control database stores only the secret reference.
5. Secret-store read/write failure **fails closed**: record sanitised reason, leave tenant in `provisioning`, and never silently fall back to environment variables, defaults, or cached credentials.
6. Secrets must not be exposed through process arguments or connection-string logging.
7. No claim of filesystem encryption, backup encryption, secure deletion, or secret-read auditing may be made unless independently verified. **None of those is verified here.**
8. **Plaintext-at-rest limitation:** A `file://` secret is plaintext on disk; protection depends entirely on host filesystem ACLs. Until `OQ-007` and `ADR-003` are resolved, the tenant role is `LOGIN`-only on an *empty* database (`D-08`), bounding present exposure without making `file://` production-ready (`OQ-014`).

**Unresolved by D-04 (`OQ-014`):** Production secret-management backend (`OQ-014`), rotation interval/procedure, and production backup/DR strategy remain open. (`ERASYNTECH_SECRET_FILE_DIR` and the bootstrap `file://` path/ACL policy are approved under `CFG-03`, §7.7.)

### 7.7 Approved Configuration Contracts (`CFG-01`–`CFG-04`) — **APPROVED (2026-12-04)**

| ID | Approved Key(s) | Mandatory Approved Rules |
|---|---|---|
| **CFG-01** | `ERASYNTECH_TENANT_DB_PREFIX` | Production value: `erp_prod_`. Load through `ProvisioningConfig.from_env()`. **No code default.** Missing, blank, or invalid configuration fails closed before any DDL. Validate against strict lowercase ASCII prefix policy (`^[a-z_][a-z0-9_]*$`). Preserves `D-03` normalization, persistence, and 63-byte identifier constraints. |
| **CFG-02** | `ERASYNTECH_TENANT_ADMIN_PASSWORD_REF` | Resolve reference through `SecretStore.retrieve()`. Keep strictly separate from `ERASYNTECH_TENANT_ADMIN_DSN`. Reject DSNs containing inline passwords, including `password=` and `user:pass@` forms. Do not introduce plaintext-password environment variables or fallback mechanisms. Preserves redaction, fail-closed behavior, and separation of control DB, provisioning administrator, and tenant DB identities. |
| **CFG-03** | `ERASYNTECH_SECRET_FILE_DIR` | Must be an absolute path strictly outside `D:\Erasyntech-ERP`. Inject canonical directory into `FileSecretStore(base_dir)`. Enforce canonical path containment. Reject symlinks, Windows reparse-point traversal, and path traversal. Use UUID-based secret filenames respecting the 255-character secret-reference limit. Linux/WSL2: restrictive ownership and `0o700` directory / `0o600` file permissions where supported. Windows: restrictive NTFS ACLs. **Verify effective permissions rather than assuming they were applied.** Preserves `D-04` limitations (no unsupported encryption-at-rest, backup encryption, secure deletion, or read-auditing claims). Secret deletion remains prohibited under `D-09` Choice A1. |
| **CFG-04** | `ERASYNTECH_TENANT_DB_HOST`, `ERASYNTECH_TENANT_DB_PORT`, `ERASYNTECH_TENANT_DB_SSL_MODE` | All three are **mandatory** and must be validated (`validation.py`). **No silent defaults.** Do not derive endpoints from tenant-supplied requests. Missing or invalid configuration fails closed. Preserves `ADR-003` as Proposed; does not assume final deployment topology. |

---

## 8. Test Requirements

Against a real disposable PostgreSQL instance (and fault-injecting fakes where noted):

1. **Happy path (`D-05`, `D-06`, `D-08`):** Create customer → tenant (`provisioning`) → `TenantProvisioningService` provisions empty DB using real **non-superuser** provisioning role (`CREATEDB` + `CREATEROLE`) → `database_connection` inserted as `active` with `last_verified_at IS NOT NULL` → `TenantRepository.activate()` transitions tenant to `active` → verify no Tryton schema/tables exist (`D-08`).
2. **Verification failure:** Wrong role privileges / unreachable DB / SSL mismatch → compensating cleanup runs, attempt is `failed`, **no** `database_connection` row is created (`D-06`), tenant stays `provisioning`.
3. **Activation gate (`D-06`):** `TenantRepository.activate()` refuses `provisioning → active` when attempt is `failed`, when no `database_connection` exists, or when `database_connection.status == 'active'` but `last_verified_at IS NULL`.
4. **Mid-flow DDL failure & reverse cleanup (`D-09` A1):** Simulated failure at `role_created`, `database_created`, or `grants_applied` → session lock held across reverse-order cleanup (`DROP DATABASE IF EXISTS` without `FORCE` → `DROP ROLE IF EXISTS`) → `cleanup_status = 'succeeded'`, `failure_reason` recorded, no `active` connection, `file://` secret file **retained inert on disk** and confirmed unusable/unreused.
5. **Database-in-use cleanup failure (`D-09`):** Active connection holding the target database prevents `DROP DATABASE` → cleanup fails safely without `FORCE` or `pg_terminate_backend`, records `cleanup_status = 'failed'` and sanitised `cleanup_error`, preserves original `failure_reason`, tenant stays `provisioning`.
6. **Append-only retries (`D-10`):** Retry after `failed` inserts a **new** `attempt_id` row (prior `failed` row remains byte-for-byte intact as audit history), reuses persisted target names, generates a fresh credential (never reusing the failed A1 secret file), and succeeds without duplicating DB/role objects.
7. **Concurrency control & crash recovery (`D-07`):**
   - Second concurrent provisioning or cleanup request for the same tenant is rejected immediately by `pg_try_advisory_lock` / partial unique index.
   - Normal exit paths (success and failure) release the session-level advisory lock.
   - Simulated crash/connection drop leaving an interrupted non-terminal attempt releases the session lock on disconnect while the partial unique index blocks duplicate new attempts until explicit operator cleanup/recovery transitions it to `failed`.
8. **Platform-operator authorization & suspended customer (`§5.5`, `D-05`, `D-09`):** Unauthenticated/blank principal or non-platform tenant principal is rejected for both provisioning and cleanup; provisioning a tenant whose `customer.status != 'active'` fails closed before DDL.
9. **Admin DSN / credential failure (`D-02`):** Missing, empty, malformed, or inline-password `ERASYNTECH_TENANT_ADMIN_DSN` (or unreadable admin secret reference) fails closed before any DDL.
10. **Secret leakage & redaction (`§5.1`, `D-04`):** No plaintext password appears in control DB columns (`target_secret_ref`, `encrypted_password_ref`, `failure_reason`, `cleanup_error`), `__repr__()` output, exception text, tracebacks, or logs captured during tests (including `CREATE ROLE ... PASSWORD` failure injection).
11. **Naming boundary & rejection rules (`D-03`, §7.3):** Boundary `> 63`-byte names are rejected (never truncated) **before** any DDL; reserved names (`postgres`, `template0`, `template1`), `pg_*` names, control DB name (`current_database()`), invalid role characters, and missing/invalid prefix fail closed.
12. **Module governance invariants:** Provisioning creates zero `module_entitlement` or `module_activation_sync` rows, leaves `MOD-09` `blocked` and Healthcare `RESEARCH_ONLY / BLOCKED`, and encodes no Tryton version or dependency order (`AC-P6-07`).
13. **Additive Migration 004 & checksum preservation (`NFR-030`):** Future Migration `004` applies cleanly on top of `001`–`003`, and SHA-256 checksums of `001`–`003` are unchanged.
14. **Secret-store failure (`D-04`):** Missing, unreadable, or out-of-bounds `file://` secret fails closed, leaves tenant in `provisioning`, and never falls back to env defaults or caches.

---

## 9. Acceptance Criteria

| ID | Criterion |
|---|---|
| **AC-P6-01** | Once `D-01` implementation authorization is granted and technical readiness gates (§11.3) pass, an authenticated platform operator can provision an empty tenant DB end to end via `TenantProvisioningService` (`D-05`, `D-08`) with no manual DBA step beyond supplying approved configuration (`CFG-01`–`CFG-04`). |
| **AC-P6-02** | Every provisioning attempt is persisted as an append-only row (`D-10`) with state, `current_step`, platform principal (`requested_by`), `target_host`, `target_port`, `target_database_name`, `target_role_name`, `target_secret_ref`, `cleanup_status`, timestamps, and sanitised `failure_reason`/`cleanup_error`. |
| **AC-P6-03** | Provisioning is safe under concurrency and retry: concurrent in-flight attempts are rejected (`D-07`); retries after `failed` create a new attempt row without duplicating DB/role objects or overwriting failed history (`D-10`); repeated calls for an already `completed` tenant behave idempotently. |
| **AC-P6-04** | The tenant can transition to `active` only when a `database_connection` row exists with `status = 'active'` **and** `last_verified_at IS NOT NULL` (`D-06`), inserted only after real verification passes. |
| **AC-P6-05** | No plaintext secret exists in the repository, control DB, logs, `__repr__()`, exceptions, tracebacks, or test fixtures; `file://` secret files live outside the repository with restrictive platform ACLs and without unsupported encryption/audit claims (`D-04`). |
| **AC-P6-06** | Failure at any non-terminal step leaves the tenant in `provisioning`, records the step/reason, runs guarded reverse-order cleanup (`DROP DATABASE` without `FORCE` → `DROP ROLE`), retains the `file://` secret file inert (`D-09` A1) without authorizing reuse, and never deletes control rows. |
| **AC-P6-07** | No Tryton version, schema, dependency order, entitlement, plan, or tier is encoded anywhere (`D-08`, `OQ-007`, `GAP-001`, `BRD §13`). |
| **AC-P6-08** | The full suite passes against real PostgreSQL using a non-superuser provisioning role; checksums of Migrations `001`–`003` are unchanged; Migration `004` is additive. |
| **AC-P6-09** | `platform/README.md` documents implemented behaviour, approved configuration variables (`CFG-01`–`CFG-04`), and deliberately unimplemented items. |
| **AC-P6-10** | Every AI-agent restriction in `AGENTS.md` §11 is respected: no unapproved scope implemented (`D-01`), no production DB touched, no major dependency added. |

---

## 10. Prerequisites and Governance Boundaries

| ID | Prerequisite / Boundary | Impact |
|---|---|---|
| **P-1** | **Module-identity conflicts resolved by `003_correct_module_mapping_status.sql`** — zero MOD-01…MOD-20 rows remain in `conflict` (`10 verified`, `6 inferred`, `3 unverified`, `1 blocked` for `MOD-09`). | No stale-identity conflict blocks provisioning; provisioning still must not create module entitlements or activation rows (`AC-P6-07`). |
| **P-2** | **ADR-003 still Proposed** | Provisioning remains database-level only; no HTTP endpoint (`D-05`) or server topology may be assumed. |
| **P-3** | **OQ-007 OPEN** | Empty database only (`D-08`); no Tryton version or schema may be installed. |
| **P-4** | **GAP-001 & GAP-009 OPEN** | No activation ordering (`activation_priority = 100`) and no `stock_account` assumptions. |
| **P-5** | **OQ-014 & OQ-015 OPEN** | `D-04` `file://` remains bootstrap/dev only (`OQ-014`); `D-10` retains failed attempts indefinitely (`OQ-015`). |
| **P-6** | **D-01 & Technical Readiness Gates OPEN (§11.3)** | **Hard blocker:** Implementation cannot start until PostgreSQL 16–18 non-superuser privilege verification, platform-operator principal design, `last_verified_at` gate/fixture alignment, final readiness review, and `D-01` approval are completed. |

---

## 11. Decisions Register

### 11.1 Task Decisions (`D-01`–`D-10`)

| ID | Decision Summary | Status | Approval Date | Implementation Blocker? |
|---|---|---|---|---|
| **D-01** | Approve Tenant Provisioning Workflow implementation to start | **OPEN — NOT APPROVED** | — | **YES (Hard Blocker)** |
| **D-02** | `ERASYNTECH_TENANT_ADMIN_DSN`; dedicated non-superuser provisioning role; secret-store reference instead of inline password (§7.5) | **APPROVED** | *(Date not recorded)* | No (`CFG-02` & `CFG-04` approved; PG privilege gate in §11.3) |
| **D-03** | Identical `-` → `_` normalization; `erp_prod_` prefix from env; strict lowercase ASCII & `<= 63`-byte reject; reserved/`pg_*`/control-DB checks; persisted names (§7.3) | **APPROVED** | `2026-12-04` | No (`CFG-01` approved) |
| **D-04** | `file://` secret-store backend for bootstrap/dev only behind `SecretStore`; restrictive ACLs; fail closed; plaintext-at-rest acknowledged (§7.6) | **APPROVED** | `2026-12-04` | No (`CFG-03` approved) |
| **D-05** | Library-based `TenantProvisioningService` as initial operator entry point; no HTTP endpoint and no CLI in initial scope (§7.2) | **APPROVED** | `2026-12-04` | No |
| **D-06** | Insert `database_connection` only after verification; require `last_verified_at IS NOT NULL` for tenant activation; fail closed (§6, §7.2) | **APPROVED** | `2026-12-04` | No |
| **D-07** | Both partial unique index and PostgreSQL session-level `pg_try_advisory_lock` held across provisioning & cleanup; no xact-lock substitution (§7.1) | **APPROVED** | `2026-12-04` | No |
| **D-08** | Create empty tenant database now; no Tryton schema, version, module list, or dependency order (§7.3) | **APPROVED** | `2026-12-04` | No |
| **D-09** | Narrowly scoped compensating cleanup (`DROP DATABASE` without `FORCE` → `DROP ROLE`); platform-operator restricted; strict guards; **Choice A1** retain `file://` secret file as inert evidence (§7.4) | **APPROVED** | `2026-12-04` | No |
| **D-10** | Retain failed-attempt audit records without automatic purge; append-only retries; defer numeric retention/purge to `OQ-015` (§7.4) | **APPROVED** | `2026-12-04` | No |

### 11.2 Configuration Decisions (`CFG-01`–`CFG-04`)

| ID | Approved Configuration Summary | Status | Approval Date | Implementation Blocker? |
|---|---|---|---|---|
| **CFG-01** | `ERASYNTECH_TENANT_DB_PREFIX` (`erp_prod_` in production) via `ProvisioningConfig.from_env()`; no code default; fail closed (§7.7) | **APPROVED** | `2026-12-04` | No |
| **CFG-02** | `ERASYNTECH_TENANT_ADMIN_PASSWORD_REF` via `SecretStore.retrieve()`; separate from `ERASYNTECH_TENANT_ADMIN_DSN`; reject inline passwords (§7.7) | **APPROVED** | `2026-12-04` | No |
| **CFG-03** | `ERASYNTECH_SECRET_FILE_DIR` absolute path outside `D:\Erasyntech-ERP`; `FileSecretStore(base_dir)` canonical containment, no symlinks/reparse points, UUID filenames (`<= 255` chars), verified OS permissions/NTFS ACLs (§7.7) | **APPROVED** | `2026-12-04` | No |
| **CFG-04** | Explicit mandatory `ERASYNTECH_TENANT_DB_HOST`, `ERASYNTECH_TENANT_DB_PORT`, `ERASYNTECH_TENANT_DB_SSL_MODE`; no silent defaults (§7.7) | **APPROVED** | `2026-12-04` | No |

### 11.3 Technical Readiness Gates — **OPEN (BLOCKING `D-01`)**

Configuration approvals (`CFG-01`–`CFG-04`) do **not** approve a specific PostgreSQL privilege sequence or grant `D-01` implementation authorization. The following technical gates remain **OPEN**:

| Gate | Description | Status |
|---|---|---|
| **TG-01** | **PostgreSQL 16–18 non-superuser privilege verification:** Empirically establish via disposable integration tests: `CREATEDB` + `CREATEROLE`, creating tenant `LOGIN` role, granting `SET TRUE` / `INHERIT FALSE` membership, creating DB owned by tenant role, `DROP DATABASE` without `FORCE`, `DROP ROLE` after cleanup, DB-in-use failure behavior, and session-level advisory lock (`pg_try_advisory_lock`) + crash recovery behavior. *(Official PG docs distinguish `ADMIN OPTION` from `SET`/`INHERIT`; repository tests currently use superuser `postgres` only, so this sequence is **not yet verified**.)* | **OPEN — Not Yet Verified** |
| **TG-02** | **Platform-operator principal design:** Separate `PlatformOperatorPrincipal` contract (`§5.5`) without modifying `AuthenticatedPrincipal` tenant-scoped semantics. | **OPEN — Deferred to Readiness** |
| **TG-03** | **Activation gate & test-fixture alignment:** `TenantRepository.transition()` `last_verified_at IS NOT NULL` check (`D-06`) and Migration `004` impact on `conftest.py`, `test_migrations.py`, `test_migration_003.py`, `test_lifecycle.py`, `test_entitlements.py`, `test_resolution.py`. | **OPEN — Deferred to Readiness** |

---

## 12. Risks

| Risk | Mitigation |
|---|---|
| Non-transactional DDL leaves orphan database/role | Session-level advisory lock (`D-07`) + step ledger (`role_created → database_created`) + reverse-order cleanup (`DROP DATABASE` without `FORCE` → `DROP ROLE`) (`D-09`) + persisted target names (`D-03`) |
| Non-superuser `CREATEDB`+`CREATEROLE` permission edge cases on PostgreSQL 16–18 | **OPEN gate (`TG-01`):** Verify `SET TRUE`/`INHERIT FALSE` membership, `CREATE DATABASE ... OWNER`, `DROP DATABASE` without `FORCE`, DB-in-use, and `DROP ROLE` against a real non-superuser role in disposable integration tests (`§8.1`, `§8.4`, `§8.5`); do not assume proven |
| Connection loss / worker crash leaves session lock released while attempt is mid-flight | Partial unique index blocks duplicate new attempts (`D-07`); operator recovery/cleanup transitions interrupted attempt to `failed` before retry (`TG-01`) |
| Admin or tenant credentials leak into logs/errors (`CREATE ROLE` DDL) | `psycopg.sql.Literal` + sanitised exception wrapping + `__repr__()` redaction + automated assertions (`§8.10`) |
| Plaintext tenant secret at rest (`file://` bootstrap) & Windows NTFS ACLs | Out-of-repo storage (`ERASYNTECH_SECRET_FILE_DIR`, `CFG-03`) with verified restrictive NTFS ACLs / POSIX `0o700`/`0o600`, symlink/traversal rejection; `LOGIN`-only role on empty DB (`D-08`); A1 retained file never authorized for reuse; backend replaceable behind `SecretStore` (`OQ-014`) |
| Unverified connection row activates a tenant | `database_connection` inserted only after verification + `last_verified_at IS NOT NULL` enforced in `TenantRepository.transition()` (`D-06`) |
| Provisioning silently becomes module activation or leaks server topology | Explicit exclusions (`§4`), `AC-P6-07`, `ADR-003` gate, `P-1` |

---

## 13. Definition of Done *(Applies Only After D-01 Implementation Authorization)*

1. Technical readiness gates (`§11.3`: PostgreSQL 16–18 non-superuser privilege verification, platform-operator principal design, and `last_verified_at` gate/fixture alignment) reviewed, final readiness assessment completed, and **D-01** explicitly approved by the Project Owner.
2. All ten acceptance criteria (`AC-P6-01`–`AC-P6-10`) pass and are demonstrated by automated tests (`§8`).
3. Full test suite green against real PostgreSQL using a non-superuser provisioning role; checksums of Migrations `001`–`003` unchanged; Migration `004` applied additively.
4. `platform/README.md` updated: implemented behaviour, approved config keys, and deliberately unimplemented scope.
5. Changed files listed, with Migration `004` filename and test names.
6. Decision status of `D-01`–`D-10` and `CFG-01`–`CFG-04` accurately recorded; no secrets, no production database access, no unapproved dependency.

---

**End of Task Definition — Tenant Provisioning Workflow**
