# Phase 6 — Tenant Provisioning: Consolidated Implementation Blueprint

**Document Status:** 🟡 **IMPLEMENTATION BLUEPRINT — PENDING `D-01` PROJECT OWNER AUTHORIZATION**  
**Date:** 2026-12-04  
**Phase:** Phase 6 — Implementation Preparation  
**Implementation Authorization:** **NOT GRANTED** (`D-01` remains **OPEN / NOT APPROVED**)  
**Authoritative Spec:** `planning/implementation/PHASE-6-TASK-TENANT-PROVISIONING.md` (`D-02`–`D-10` & `CFG-01`–`CFG-04` **APPROVED**)  

> **Epistemic & Governance Legend (Used Throughout This Blueprint):**  
> - **[VERIFIED FACT]:** Directly observed in repository files, tool output, or official PostgreSQL documentation.  
> - **[IMPLEMENTED & TESTED]:** Currently exists and is covered in `platform/erasyntech_control/` and `platform/tests/`.  
> - **[EMPIRICALLY TESTED (PG 18.6)]:** Verified in disposable isolated PostgreSQL 18.6 execution (not yet in committed `platform/tests/`).  
> - **[PROPOSED DESIGN]:** Blueprint target for authorized `D-01` implementation; not yet implemented.  
> - **[UNVERIFIED]:** Not yet executed in this environment (e.g., PostgreSQL 16 and 17; Windows programmatic NTFS ACLs).  
> - **[REQUIRES PO APPROVAL]:** `D-01` implementation authorization only (all `D-02`–`D-10` and `CFG-01`–`CFG-04` are approved).

---

## 1. Preserved Governance & Scope Boundaries

- **Approved & Preserved:** `D-02` (admin DSN, non-superuser role, secret ref), `D-03` (`-`→`_`, `erp_prod_`, 63-byte reject, reserved/`pg_*`/control-DB checks, persisted names), `D-04` (`file://` bootstrap/dev backend, ACLs, fail closed, no unsupported claims), `D-05` (library-only `TenantProvisioningService`, no HTTP, no initial CLI), `D-06` (post-verification `database_connection` insert + `last_verified_at IS NOT NULL` activation gate), `D-07` (partial unique index + session-level `pg_try_advisory_lock`), `D-08` (empty tenant DB only), `D-09` (guarded reverse cleanup `DROP DATABASE` without `FORCE` → `DROP ROLE`, platform-operator restricted, Choice A1 retain `file://` secret inert), `D-10` (append-only failed-attempt retention without purge), and `CFG-01`–`CFG-04` (`ERASYNTECH_TENANT_DB_PREFIX`, `ERASYNTECH_TENANT_ADMIN_PASSWORD_REF`, `ERASYNTECH_SECRET_FILE_DIR`, `ERASYNTECH_TENANT_DB_HOST`/`PORT`/`SSL_MODE`).
- **Remains Open / Blocked:** `D-01` (Implementation authorization), `ADR-003` (Proposed), `OQ-007`, `OQ-014`, `OQ-015`, `GAP-001`, `GAP-009`, `MOD-09` (`BLOCKED`), Healthcare (`RESEARCH_ONLY / BLOCKED`).

---

## 2. Exact Files to Create and Modify *(Upon `D-01` Approval)*

### 2.1 New Files to Create `[PROPOSED DESIGN]`

| File | Purpose |
|---|---|
| `platform/erasyntech_control/sql/004_tenant_provisioning_attempts.sql` | Additive Migration `004`: `tenant_provisioning_attempt` table, constraints, `control_set_updated_at()` trigger, history index, and `D-07` partial unique index |
| `platform/erasyntech_control/secrets.py` | `SecretStore` protocol (`create`, `retrieve`, `rotate`) and `FileSecretStore(base_dir)` implementation with canonical containment, symlink/reparse-point rejection, UUID filenames, and permission/ACL verification |
| `platform/erasyntech_control/provisioning.py` | `ProvisioningConfig`, `DatabaseAdminAdapter` protocol, `PostgresAdminAdapter`, `ProvisioningAttemptRepository`, `TenantProvisioningService`, and `ProvisioningAttempt` / `ProvisioningResult` / `CleanupResult` models |
| `platform/tests/test_provisioning.py` | End-to-end non-superuser PG integration tests + fault-injection fake tests covering `AC-P6-01`–`AC-P6-10` and all 17 failure scenarios |
| `platform/tests/test_secrets.py` | `FileSecretStore` unit/integration tests (containment, symlink/traversal rejection, permission verification, 255-char limit, redaction) |

### 2.2 Existing Files to Modify `[PROPOSED DESIGN]`

| File | Exact Changes Required |
|---|---|
| `platform/erasyntech_control/errors.py` | Add `PlatformAccessDenied(ControlDatabaseError)`, `SecretStoreError(ControlDatabaseError)`, `ProvisioningError(ControlDatabaseError)`, `ProvisioningConflictError(ProvisioningError)`, `ProvisioningCleanupError(ProvisioningError)` |
| `platform/erasyntech_control/validation.py` | Add `validate_prefix(value)`, `validate_dsn_no_inline_password(dsn)`, `validate_provisioning_role_name(value)` (`^[a-z_][a-z0-9_]{0,62}$` + `<= 63` UTF-8 bytes), `validate_reserved_pg_name(name, control_db_name)` |
| `platform/erasyntech_control/resolution.py` | Keep `AuthenticatedPrincipal` unchanged; add `PlatformPermission(Enum)` and `PlatformOperatorPrincipal` (`from_verified()`) |
| `platform/erasyntech_control/repositories.py` | Tighten `TenantRepository.transition()` (`last_verified_at IS NOT NULL` check for `ACTIVE`); extend `ConnectionRegistryRepository.register()` to accept optional `verified_at: datetime | None = None` |
| `platform/erasyntech_control/__init__.py` | Export `PlatformPermission`, `PlatformOperatorPrincipal`, `PlatformAccessDenied`, `ProvisioningConfig`, `SecretStore`, `FileSecretStore`, `DatabaseAdminAdapter`, `PostgresAdminAdapter`, `TenantProvisioningService`, `ProvisioningAttempt`, `ProvisioningAttemptStatus`, etc. |
| `platform/tests/conftest.py` | Update `migrated` list (`004_tenant_provisioning_attempts`); add `tenant_provisioning_attempt` to `clean_database` `TRUNCATE`; add disposable non-superuser admin fixture + `tmp_path` secret store + external DB/role teardown |
| `platform/tests/test_migrations.py` | Add `004_tenant_provisioning_attempts` to expected versions, `tenant_provisioning_attempt` to expected tables, and `tenant_provisioning_attempt_set_updated_at` to expected triggers; assert `001`–`003` checksums unchanged |
| `platform/tests/test_migration_003.py` | Update `ALL_MIGRATIONS` (or isolate `001`–`003` directory copy for 003-specific fresh-install test) |
| `platform/tests/test_lifecycle.py`, `test_entitlements.py`, `test_resolution.py` | Call `mark_verified()` before `activate()` in existing happy-path fixtures/tests; add `test_activation_is_refused_when_connection_is_unverified` |
| `platform/README.md` | Document implemented provisioning service, `CFG-01`–`CFG-04` env vars, and deliberately unimplemented scope (`AC-P6-09`) |

---

## 3. SQL Migration `004` Design `[PROPOSED DESIGN]`

File: `platform/erasyntech_control/sql/004_tenant_provisioning_attempts.sql` (Migrations `001`–`003` untouched `[VERIFIED FACT]`).

```sql
create table tenant_provisioning_attempt (
    attempt_id uuid primary key,
    tenant_id uuid not null
        references tenant (tenant_id) on update restrict on delete restrict,
    state varchar(30) not null,
    current_step varchar(30) not null,
    requested_by varchar(255) not null,
    target_host varchar(255) not null,
    target_port integer not null,
    target_database_name varchar(63) not null,
    target_role_name varchar(63) not null,
    target_secret_ref varchar(255),
    failure_reason text,
    cleanup_status varchar(20) not null default 'not_needed',
    cleanup_error text,
    requested_at timestamptz not null default now(),
    updated_at timestamptz not null default now(),
    completed_at timestamptz,
    constraint tenant_provisioning_attempt_state_valid check (state in (
        'requested', 'secret_stored', 'role_created', 'database_created',
        'grants_applied', 'verified', 'cleaning_up', 'completed', 'failed'
    )),
    constraint tenant_provisioning_attempt_step_valid check (current_step in (
        'requested', 'secret_stored', 'role_created', 'database_created',
        'grants_applied', 'verified', 'cleaning_up', 'completed'
    )),
    constraint tenant_provisioning_attempt_requested_by_not_blank
        check (length(btrim(requested_by)) > 0),
    constraint tenant_provisioning_attempt_host_valid
        check (length(btrim(target_host)) > 0 and position('://' in target_host) = 0),
    constraint tenant_provisioning_attempt_port_range
        check (target_port between 1 and 65535),
    constraint tenant_provisioning_attempt_db_name_shape
        check (target_database_name ~ '^[a-z_][a-z0-9_]{0,62}$'),
    constraint tenant_provisioning_attempt_role_name_shape
        check (target_role_name ~ '^[a-z_][a-z0-9_]{0,62}$'),
    constraint tenant_provisioning_attempt_secret_ref_shape
        check (target_secret_ref is null or target_secret_ref ~ '^(vault|secretsmanager|env|file)://[^[:space:]]+$'),
    constraint tenant_provisioning_attempt_cleanup_status_valid
        check (cleanup_status in ('not_needed', 'pending', 'succeeded', 'failed'))
);

create index tenant_provisioning_attempt_tenant_history_idx
    on tenant_provisioning_attempt (tenant_id, requested_at desc);

create unique index tenant_provisioning_attempt_active_uidx
    on tenant_provisioning_attempt (tenant_id)
    where state not in ('completed', 'failed');

create trigger tenant_provisioning_attempt_set_updated_at
    before update on tenant_provisioning_attempt
    for each row execute function control_set_updated_at();
```

---

## 4. Classes, Methods, Responsibilities & Transaction Boundaries `[PROPOSED DESIGN]`

1. **`ProvisioningConfig` (`provisioning.py`):**
   - Fields: `admin_dsn: str = field(repr=False)`, `admin_password_ref: str`, `db_prefix: str`, `secret_file_dir: Path`, `tenant_host: str`, `tenant_port: int`, `tenant_ssl_mode: str`.
   - `from_env()` loads `ERASYNTECH_TENANT_ADMIN_DSN`, `ERASYNTECH_TENANT_ADMIN_PASSWORD_REF`, `ERASYNTECH_TENANT_DB_PREFIX`, `ERASYNTECH_SECRET_FILE_DIR`, `ERASYNTECH_TENANT_DB_HOST`, `ERASYNTECH_TENANT_DB_PORT`, `ERASYNTECH_TENANT_DB_SSL_MODE` — zero defaults, fail closed on missing/blank/invalid, rejects inline passwords (`password=`, `user:pass@`) in `admin_dsn`.
   - Custom `__repr__()` redacts `admin_dsn` and `admin_password_ref`.
2. **`PlatformOperatorPrincipal` & `PlatformPermission` (`resolution.py`):**
   - Separate from `AuthenticatedPrincipal` `[IMPLEMENTED & TESTED]`.
   - `PlatformPermission.PROVISION_TENANT` and `PlatformPermission.CLEANUP_PROVISIONING`.
   - Enforced at the very first line of `TenantProvisioningService.provision()` and `TenantProvisioningService.cleanup()` (`PlatformAccessDenied` on any non-operator, missing permission, or `AuthenticatedPrincipal`).
3. **`SecretStore` & `FileSecretStore` (`secrets.py`):**
   - `create(secret_value: str) -> str`: validates `base_dir` is absolute, outside repo root, non-symlink/non-reparse-point; writes `<uuid4>.secret` atomically (`os.open(..., 0o600)` + `os.replace` on POSIX; restrictive NTFS ACL verification on Windows); returns `file://...` URI (`<= 255` chars).
   - `retrieve(reference: str) -> str`: validates `validate_secret_reference()`, parses `file://`, verifies canonical containment inside `base_dir` (`Path.resolve().is_relative_to(base_dir)`), verifies effective permissions/ownership, returns secret or raises `SecretStoreError` (fail closed).
   - `rotate(reference: str, new_secret_value: str) -> str`: updates/writes new secret file behind `SecretStore` interface (full rotation procedure deferred to `OQ-014`).
   - **No `delete()` used in failed-attempt cleanup** (`D-09` Choice A1).
4. **`DatabaseAdminAdapter` & `PostgresAdminAdapter` (`provisioning.py`):**
   - Connects using `admin_dsn` + `password=secret_store.retrieve(admin_password_ref)` (`autocommit=True` for cluster DDL). Never logs DSN/password/SQL literals; wraps `psycopg.Error` with sanitised messages.
   - `ensure_role(role_name, password)`: checks `pg_roles`; creates `NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS LOGIN PASSWORD <literal>`; grants `GRANT <role_name> TO <admin_role> WITH SET TRUE, INHERIT FALSE` `[EMPIRICALLY TESTED (PG 18.6)]`.
   - `ensure_empty_database(database_name, role_name)`: checks `pg_database`; executes `CREATE DATABASE <database_name> OWNER <role_name> ENCODING 'UTF8' TEMPLATE template0`; executes `SET ROLE <role_name>`, `REVOKE ALL ON DATABASE <database_name> FROM PUBLIC`, `RESET ROLE` `[EMPIRICALLY TESTED (PG 18.6)]`.
   - `verify_tenant_connection(host, port, ssl_mode, database_name, role_name, password)`: connects directly as `role_name` to `database_name`, verifies `current_database()`, `current_user`, `rolsuper = false`, and `CREATE TEMP TABLE _probe(id int)` `[EMPIRICALLY TESTED (PG 18.6)]`.
   - `drop_database_no_force(database_name, owner_role_name)`: `SET ROLE <owner_role_name>` → `DROP DATABASE IF EXISTS <database_name>` (NO `FORCE`) → `RESET ROLE` `[EMPIRICALLY TESTED (PG 18.6)]`. On `ObjectInUse`, raises `ProvisioningCleanupError` safely without terminating sessions.
   - `drop_role(role_name)`: revokes membership from `<admin_role>` and executes `DROP ROLE IF EXISTS <role_name>` `[EMPIRICALLY TESTED (PG 18.6)]`.
5. **`TenantProvisioningService` (`provisioning.py`):**
   - **Transaction boundaries:**
     - Control-DB ledger writes (`requested`, `secret_stored`, `role_created`, `database_created`, `grants_applied`, `verified`, `cleaning_up`, `failed`) run in short committed control-DB transactions.
     - External PG DDL (`ensure_role`, `ensure_empty_database`, `drop_database_no_force`, `drop_role`) runs on a separate `autocommit=True` admin connection.
     - Final registration (`verified → completed`) runs in **one atomic control-DB transaction**: `ConnectionRegistryRepository.register(..., verified_at=now)` + `ProvisioningAttemptRepository.mark_completed(...)`.
   - **Session advisory lock (`D-07`):** Dedicated non-pooled control connection acquires `pg_try_advisory_lock(0x45525001, hashtext(str(tenant_id)))` before attempt creation or cleanup and releases via `pg_advisory_unlock(...)` in `finally:` `[EMPIRICALLY TESTED (PG 18.6)]`.
   - **Idempotent retry (`D-10`):** `provision()` checks for existing `completed` attempt + active verified `database_connection` (returns existing connection idempotently); checks for active non-terminal attempt (raises `ProvisioningConflictError` if lock held or uncleaned interrupted attempt exists); on retry after `failed` (with `cleanup_status in ('not_needed', 'succeeded')`), inserts a **new** `attempt_id` row reusing persisted `target_database_name` and `target_role_name` and generating a fresh password/secret file (never reusing A1 inert secret files).
   - **TG-03 Activation Gate (`D-06`):** `TenantRepository.transition()` enforces `connection.status is ConnectionStatus.ACTIVE and connection.last_verified_at is not None`.

---

## 5. Security & Failure Handling Matrix (`17` Scenarios) `[PROPOSED DESIGN]`

| # | Scenario | Detection | Fail-Closed Action & State |
|---|---|---|---|
| 1 | Unauthorized operator | `_require_operator()` | Raise `PlatformAccessDenied` before lock/DDL; no row created |
| 2 | Ordinary tenant user (`AuthenticatedPrincipal`) | `isinstance(..., PlatformOperatorPrincipal)` | Raise `PlatformAccessDenied`; no row created |
| 3 | Missing config (`CFG-01`–`CFG-04`) | `ProvisioningConfig.from_env()` | Raise `ControlDatabaseError` before lock/DDL |
| 4 | Invalid / inline-password DSN | `validate_dsn_no_inline_password()` | Raise `ValidationError` before lock/DDL |
| 5 | Missing secret reference (`CFG-02`) | `ProvisioningConfig.from_env()` | Raise `ControlDatabaseError` before lock/DDL |
| 6 | Unreadable / out-of-bounds secret store | `FileSecretStore` | Raise `SecretStoreError`; attempt `failed` if post-create |
| 7 | Insufficient PG privilege | `PostgresAdminAdapter` | Catch `InsufficientPrivilege`, sanitise, run cleanup, mark `failed` |
| 8 | Duplicate DB/role collision | `pg_roles` / `pg_database` check | Fail closed (`failed`) without dropping pre-existing external objects |
| 9 | Concurrent provisioning | `pg_try_advisory_lock` + partial unique index | Raise `ProvisioningConflictError` immediately |
| 10 | Crash after `role_created` | Next operator `cleanup()` | Session lock auto-released; partial index blocks new attempt until `cleanup()` drops role → `failed` |
| 11 | Crash after `database_created` | Next operator `cleanup()` | Partial index blocks new attempt until `cleanup()` drops DB → drops role → `failed` |
| 12 | Verification failure | `verify_tenant_connection()` | Reverse cleanup; no `database_connection` row; `failed`; A1 secret inert |
| 13 | DB in use during cleanup | `drop_database_no_force()` (`ObjectInUse`) | Fail safely (no `FORCE`); `cleanup_status = 'failed'`, `cleanup_error` recorded; tenant `provisioning` |
| 14 | Failed cleanup then retry | `provision()` pre-check | Refuses new attempt while uncleaned; after `cleanup()` succeeds, new attempt row created |
| 15 | Session advisory lock loss | Partial unique index | Blocks concurrent duplicate attempt; operator recovers via `cleanup()` |
| 16 | Activation before verification | `TenantRepository.transition()` | Raises `TenantUnavailable` if `last_verified_at IS NULL` |
| 17 | Cross-tenant access | `TenantResolver.resolve()` | Raises `TenantAccessDenied` `[IMPLEMENTED & TESTED]` |

---

## 6. Epistemic Status Summary

- **Verified Facts & Implemented Behavior:** Control DB schema `001`–`003`, `migrations.py` SHA-256 ledger, `ControlDatabaseConfig`, `TenantResolver`, `EntitlementService`, `TenantRepository.transition()` current `last_verified_at` gap, and `tests/` baselines.
- **Empirically Tested (Disposable PG 18.6):** All 12 non-superuser `CREATEDB`+`CREATEROLE` + `SET TRUE, INHERIT FALSE` + `CREATE DATABASE ... OWNER` + `DROP DATABASE` (no `FORCE`) + `DROP ROLE` + `pg_try_advisory_lock` + crash-recovery + partial unique index steps passed.
- **Unverified Assumptions:** PostgreSQL 16 and 17 empirical execution (unavailable locally); programmatic Windows NTFS ACL verification helper.
- **Decisions Requiring PO Approval:** **`D-01` implementation authorization only.**

---

**End of Implementation Blueprint**
