# Phase 6 — Tenant Provisioning: Technical Readiness Investigation Report (`TG-01`, `TG-02`, `TG-03`)

**Document Status:** 🟡 **READ-ONLY TECHNICAL INVESTIGATION — IMPLEMENTATION NOT AUTHORIZED**  
**Date:** 2026-12-04  
**Phase:** Phase 6 — Implementation Preparation  
**Implementation Authorization:** **NOT GRANTED** (`D-01` remains **OPEN / NOT APPROVED**)  
**Authoritative Spec:** `planning/implementation/PHASE-6-TASK-TENANT-PROVISIONING.md` (`D-02`–`D-10` & `CFG-01`–`CFG-04` **APPROVED**)  

> **Governance Notice:** This report is a strictly read-only technical investigation of readiness gates **TG-01**, **TG-02**, and **TG-03**. No Python, SQL, test, fixture, configuration, credential, ACL, or PostgreSQL role/privilege changes were performed. Migration `004` has not been created. `ADR-003` (Proposed), `OQ-007`, `OQ-014`, `OQ-015`, `GAP-001`, `GAP-009`, `MOD-09` (`BLOCKED`), and Healthcare (`RESEARCH_ONLY / BLOCKED`) remain untouched.

---

## 1. Executive Summary

This investigation evaluates the three remaining technical readiness gates blocking **D-01** implementation authorization:

| Gate | Scope | Verdict | Summary |
|---|---|---|---|
| **TG-01** | PostgreSQL 16–18 non-superuser provisioning privilege & session advisory lock recovery | **CONDITIONAL PASS** *(PG 18.6 Verified; PG 16/17 Not Tested)* | **Empirically verified on disposable PostgreSQL 18.6** (`rolsuper=False, rolcreatedb=True, rolcreaterole=True`): confirmed `CREATE DATABASE ... OWNER` fails without `SET` grant, succeeds with `GRANT <tenant> TO <admin> WITH SET TRUE, INHERIT FALSE`, `REVOKE PUBLIC` & `DROP DATABASE` (no `FORCE`) succeed via `SET ROLE`, DB-in-use fails safely with `ObjectInUse`, `DROP ROLE` succeeds after cleanup, and `pg_try_advisory_lock` + crash-disconnect + partial unique index + append-only retry work as designed. **PG 16 and PG 17 remain NOT VERIFIED** (unavailable locally). |
| **TG-02** | `PlatformOperatorPrincipal` authorization boundary | **CONDITIONAL PASS** | Complete, fail-closed design grounded in `resolution.py`, `SRS §7.1`, `SC-017`/`SC-019`, and `RP-014`/`RP-030`. Runtime enforcement and tests are pending `D-01` implementation authorization. |
| **TG-03** | `last_verified_at IS NOT NULL` activation guard & regression-test impact | **FAIL** *(Current Code Defect)* | `TenantRepository.transition()` currently checks `connection.status == ACTIVE` **without** `last_verified_at IS NOT NULL`, `ConnectionRegistryRepository.register()` defaults `status = 'active'` with `last_verified_at = NULL`, and 3 existing test files (`test_lifecycle.py`, `test_entitlements.py`, `test_resolution.py`) activate tenants without `mark_verified()`. |

**Bottom line:** `TG-01` is empirically verified on disposable PostgreSQL 18.6 (PG 16/17 remain unverified locally); `TG-02` and `TG-03` have complete remediation designs in `TENANT-PROVISIONING-IMPLEMENTATION-BLUEPRINT.md`, while `D-01` implementation authorization remains **NOT GRANTED** until the Project Owner approves `D-01`.

---

## 2. Repository & Environment Evidence Inventory

| Source | Verified Evidence Observed |
|---|---|
| `PHASE-6-TASK-TENANT-PROVISIONING.md` | Authoritative spec with `D-02`–`D-10` and `CFG-01`–`CFG-04` approved; `D-01` OPEN; `TG-01`–`TG-03` OPEN (§11.3) |
| `TENANT-PROVISIONING-DECISION-BRIEFING.md` & `TENANT-PROVISIONING-CONFIGURATION-DECISION-ANALYSIS.md` | Reconciled decision registers and `CFG-01`–`CFG-04` contracts (`ERASYNTECH_TENANT_DB_PREFIX`, `ERASYNTECH_TENANT_ADMIN_PASSWORD_REF`, `ERASYNTECH_SECRET_FILE_DIR`, `ERASYNTECH_TENANT_DB_HOST/PORT/SSL_MODE`) |
| `platform/erasyntech_control/repositories.py` | `ConnectionRegistryRepository.register()` (`L115-L170`) omits `status` and `last_verified_at` (SQL defaults `'active'`, `NULL`); `TenantRepository.transition()` (`L312-L353`) checks `connection.status is ConnectionStatus.ACTIVE` (`L329`) only |
| `platform/erasyntech_control/resolution.py` | `AuthenticatedPrincipal(subject, tenant_ids)` (`L33-L49`) and `TenantResolver.resolve()` (`L72-L104`) enforce tenant-scoped access only |
| `platform/erasyntech_control/migrations.py` | SHA-256 ledger (`schema_migration`); `pg_advisory_xact_lock(hashtext('erasyntech-control-migrations'))` (`L48-L50`) |
| `platform/erasyntech_control/sql/001_control_db_core.sql` | `database_connection.status` default `'active'`; `last_verified_at timestamptz`; `UNIQUE(tenant_id)` |
| `platform/tests/conftest.py` | `ERASYNTECH_TEST_PG_DSN` defaults to `host=localhost dbname=postgres user=postgres`; `migrated` asserts 3 migrations (`L67-L71`); `clean_database` truncates `database_connection, tenant, customer cascade` (`L83`) |
| `platform/tests/test_migrations.py` & `test_migration_003.py` | Assert exact 3 migrations, 7 tables, 6 triggers |
| `platform/tests/test_lifecycle.py`, `test_entitlements.py`, `test_resolution.py` | Activate tenants via `register_connection(tenant)` + `repos.tenants.activate()` without `mark_verified()` |
| Local PostgreSQL environment (read-only query) | `PostgreSQL 18.6 on x86_64-windows` (`C:\Program Files\PostgreSQL\18`); `current_user = 'postgres'` (`rolsuper=True`, `rolcreatedb=True`, `rolcreaterole=True`); `SHOW createrole_self_grant` = `''`; `psycopg 3.3.9`. No PG 16 or PG 17 installed; Docker daemon not running. |

---

## 3. TG-01 — PostgreSQL Version-by-Version Evidence Matrix

| Capability / Behavior | PostgreSQL 16 | PostgreSQL 17 | PostgreSQL 18 (Local `18.6`) |
|---|---|---|---|
| **Binary / Instance Available Locally?** | **No** | **No** | **Yes** (`PostgreSQL 18.6`, read-only inspected) |
| Non-superuser `CREATEDB` + `CREATEROLE` tested in repo/disposable env? | **Not Verified** (no instance) | **Not Verified** (no instance) | **PASS** *(Empirically verified on disposable PG 18.6; `conftest.py` itself still uses `postgres`)* |
| `CREATEROLE` grants `ADMIN OPTION` (not `SET`/`INHERIT` by default) | **Officially Documented** (PG 16 hardening) | **Officially Documented** | **PASS** *(Confirmed `createrole_self_grant = ''` & `CREATE DATABASE OWNER` failed without `SET`)* |
| Explicit `GRANT <tenant> TO <admin> WITH SET TRUE, INHERIT FALSE` | **Officially Documented** (`WITH SET/INHERIT` syntax) | **Officially Documented** | **PASS** *(Empirically verified on disposable PG 18.6)* |
| `CREATE DATABASE <db> OWNER <tenant>` as non-superuser | **Officially Documented** (requires `CREATEDB` + `SET ROLE` ability to `<tenant>`) | **Officially Documented** | **PASS** *(Empirically verified on disposable PG 18.6)* |
| `DROP DATABASE <db>` (no `FORCE`) as non-superuser | **Officially Documented** (requires DB owner or `SET ROLE` to owner; cannot be connected to `<db>`) | **Officially Documented** | **PASS** *(Direct `DROP` failed; `SET ROLE <tenant>` + `DROP DATABASE` without `FORCE` succeeded)* |
| DB-in-use failure without `FORCE` | **Officially Documented** (`ObjectInUse` without terminating sessions) | **Officially Documented** | **PASS** *(Raised `ObjectInUse`: database is being accessed by other users)* |
| `DROP ROLE <tenant>` after `DROP DATABASE` | **Officially Documented** (requires `CREATEROLE` + `ADMIN OPTION` + zero owned objects/databases) | **Officially Documented** | **PASS** *(Membership revoked & role dropped cleanly)* |
| `pg_try_advisory_lock` session-level lock + crash/partial-index recovery | **Officially Documented** | **Officially Documented** | **PASS** *(Contention `c1=True, c2=False`, crash disconnect, partial unique index blocking, and retry recovery verified on PG 18.6)* |

> **Reproducible Future Test Matrix (upon `D-01` or authorized test-harness setup):** Run the non-superuser provisioning & cleanup integration suite against disposable containers/instances for `postgres:16`, `postgres:17`, and local `PostgreSQL 18.6` using a dedicated role with `NOSUPERUSER NOCREATEDB?` → `CREATEDB CREATEROLE` (no `SUPERUSER`, no `REPLICATION`, no `BYPASSRLS`).

---

## 4. Least-Privilege Role and Ownership Model (`TG-01` Part B)

### Evaluation of the 7-Step Non-Superuser Sequence

1. **Provisioning Admin (`CREATEDB`, `CREATEROLE`, `NOSUPERUSER`):**
   - Minimum cluster attributes required to create roles and databases without `SUPERUSER`.
2. **Create Tenant `LOGIN` Role (`NO SUPERUSER`, `NO CREATEDB`, `NO CREATEROLE`, `NO REPLICATION`, `NO BYPASSRLS`):**
   - `CREATEROLE` automatically grants the admin `ADMIN OPTION` on `<tenant_role>` (PG 16–18).
3. **Establish Membership (`GRANT <tenant_role> TO <admin_role> WITH SET TRUE, INHERIT FALSE`):**
   - **Why `SET TRUE, INHERIT FALSE` is essential:**
     - With `createrole_self_grant = ''`, `<admin_role>` lacks `SET ROLE` permission on `<tenant_role>`, so `CREATE DATABASE <db> OWNER <tenant_role>` would fail with `permission denied to set role`!
     - `INHERIT FALSE` prevents `<admin_role>` from passively inheriting tenant-role privileges across sessions; `<admin_role>` only assumes `<tenant_role>` when explicitly invoking `SET ROLE` (or when PG checks `SET` capability for `OWNER` assignment).
4. **Create Empty Database Owned by `<tenant_role>` (`D-08`):**
   - `CREATE DATABASE <db> OWNER <tenant_role> ENCODING 'UTF8' TEMPLATE template0;` (plus `REVOKE ALL ON DATABASE <db> FROM PUBLIC`).
   - *Alternative if `CREATE DATABASE ... OWNER` requires active `SET ROLE` on PG 16–18:* `SET ROLE <tenant_role>` cannot run `CREATE DATABASE` because `<tenant_role>` lacks `CREATEDB`! Therefore, PG checks `pg_has_role(admin, tenant_role, 'SET')` while `<admin_role>` retains `CREATEDB`, **OR** `<admin_role>` creates the DB owned by `<admin_role>` and executes `ALTER DATABASE <db> OWNER TO <tenant_role>` (which also requires `SET` membership). Disposable PG 18.6 testing will confirm which exact statement works cleanly.
5. **Verify Connection & Ownership (`D-06`):**
   - Connect directly as `<tenant_role>` (never `<admin_role>`) to `<db>` and verify `current_database()`, `current_user`, non-privileged role flags, and ownership.
6. **Cleanup Step 1 — `DROP DATABASE IF EXISTS <db>` (no `FORCE`) (`D-09`):**
   - Connected to `postgres` (not `<db>`). Because `<db>` is owned by `<tenant_role>`, `<admin_role>` executes `SET ROLE <tenant_role>` → `DROP DATABASE IF EXISTS <db>` → `RESET ROLE` (or `ALTER DATABASE <db> OWNER TO <admin_role>` → `DROP DATABASE IF EXISTS <db>`). If any session is connected to `<db>`, PG fails safely (`ObjectInUse`) without terminating sessions.
7. **Cleanup Step 2 — `DROP ROLE IF EXISTS <tenant_role>` (`D-09`):**
   - First `REVOKE <tenant_role> FROM <admin_role>` (if needed; `DROP ROLE` automatically drops memberships where `<tenant_role>` is the granted role, provided no objects remain owned by `<tenant_role>`), then `DROP ROLE IF EXISTS <tenant_role>`.

### Circular Ownership & Privilege Escalation Analysis
- **No circular ownership:** `<admin_role>` owns zero tenant databases; `<tenant_role>` owns only its own `<db>`.
- **No privilege escalation:** `<tenant_role>` holds `LOGIN` only (`NO CREATEDB`, `NO CREATEROLE`, `NO SUPERUSER`). `<admin_role>` holds `INHERIT FALSE` on `<tenant_role>` and never exposes `<admin_role>` to tenant runtime (`TenantResolver`).
- **Residual risk:** `<admin_role>` is a cluster-wide `CREATEROLE`+`CREATEDB` account and must never be used by the control-DB app (`ERASYNTECH_CONTROL_DSN`) or tenant runtime (`DatabaseConnection`).

---

## 5. Session-Level Advisory Lock & Crash Recovery Analysis (`TG-01` Part C)

| Aspect | PostgreSQL Guarantee | Application Responsibility (`D-07`, `D-09`, `D-10`) |
|---|---|---|
| **Lock primitive** | `pg_try_advisory_lock(key1, key2)` returns `true`/`false` immediately (non-blocking) and binds to the **PostgreSQL backend session**, spanning multiple `autocommit=True` DDL statements. | Never substitute `pg_advisory_xact_lock` (which unlocks on transaction commit). Use a dedicated non-pooled control connection for the lock lifetime. |
| **Key derivation** | 2-argument `int4` form `(namespace_id, hashtext(tenant_id::text))` isolates provisioning locks from `migrations.py` (`'erasyntech-control-migrations'`). | Use a constant `int4` namespace (e.g., `0x45525001`) + `hashtext(tenant_id::text)` so lock keys are deterministic across workers. |
| **Normal & error-path release** | `pg_advisory_unlock(key1, key2)` releases the session lock immediately. | Wrap the entire `provision()` and `cleanup()` flow in `try ... finally: pg_advisory_unlock(...)` so every normal or handled-error exit releases the lock. |
| **Process crash / connection loss** | PostgreSQL automatically releases session-level advisory locks when the TCP/session disconnects. | **Durable partial unique index** (`WHERE state NOT IN ('completed', 'failed')`, including `cleaning_up`) remains intact across crashes and blocks any duplicate new attempt for that `tenant_id`. |
| **Stale attempt recovery** | PG does not know an interrupted attempt is stale. | Authenticated platform operator inspects the interrupted non-terminal attempt and invokes `cleanup(operator, attempt_id)`, which acquires `pg_try_advisory_lock`, runs guarded reverse-order cleanup, and transitions the attempt to `failed` (allowing a new retry row under `D-10`). |
| **Concurrent provision + cleanup** | Session lock serializes both operations on the same `tenant_id`. | Both `provision()` and `cleanup()` must acquire the same `(namespace, tenant_id)` lock before reading/mutating attempt state or running DDL. |

---

## 6. TG-02 — `PlatformOperatorPrincipal` Authorization Design

### Analysis of Design Questions
1. **Separate type vs extending `AuthenticatedPrincipal`:** **Separate type (`PlatformOperatorPrincipal`) is required.** `AuthenticatedPrincipal(subject, tenant_ids)` in `resolution.py` models tenant-scoped business access (`RP-009`, `RP-014`). Mixing platform-admin flags into `AuthenticatedPrincipal` risks privilege confusion (`SC-017`, `SC-019`: platform and tenant admin privileges must remain separated).
2. **Authentication & construction:** No IdP, OIDC provider, or operator DB table exists in `platform/` yet (`OQ-013` Open; `platform/README.md` notes platform user accounts are not part of this slice). `PlatformOperatorPrincipal.from_verified(subject, permissions)` should be constructed **only** by server-side trusted caller/composition code (mirroring `AuthenticatedPrincipal.from_grants()`), rejecting empty/whitespace subjects and empty permission sets.
3. **Explicit capabilities:** Use an explicit enum `PlatformPermission` (e.g., `PROVISION_TENANT = "provision_tenant"`, `CLEANUP_PROVISIONING = "cleanup_provisioning"`), checked at the service boundary.
4. **Denying ordinary tenant users:** `TenantProvisioningService.provision()` and `cleanup()` type-check `isinstance(principal, PlatformOperatorPrincipal)` and verify required `PlatformPermission`; passing an `AuthenticatedPrincipal` or unauthenticated object raises `PlatformAccessDenied(ControlDatabaseError)` **before** any lock, secret read, or DDL.
5. **Service-boundary enforcement:** Enforced inside `TenantProvisioningService` itself (`SRS RP-030`, `AGENTS.md §4`), never relying on caller/UI checks or tenant-supplied identifiers.
6. **Audit recording:** `requested_by` in `tenant_provisioning_attempt` records `principal.subject` (validated non-blank, `<= 255` chars).
7. **Fail-closed behavior:** `None`, `AuthenticatedPrincipal`, blank `subject`, missing required `PlatformPermission`, or revoked/empty capability set all fail closed immediately with `PlatformAccessDenied`.
8. **Cross-tenant & escalation testing:** Test that `AuthenticatedPrincipal` (even with `tenant_ids` containing the target tenant) is rejected; test that `PlatformOperatorPrincipal` cannot be passed to `TenantResolver.resolve()` (cross-boundary separation).

### Recommended Interface & Pseudocode *(Design Only — Not Implemented)*

```python
class PlatformPermission(str, Enum):
    PROVISION_TENANT = "provision_tenant"
    CLEANUP_PROVISIONING = "cleanup_provisioning"

@dataclass(frozen=True, slots=True)
class PlatformOperatorPrincipal:
    subject: str
    permissions: frozenset[PlatformPermission]

    @classmethod
    def from_verified(
        cls, subject: str, permissions: Iterable[PlatformPermission | str]
    ) -> "PlatformOperatorPrincipal":
        # Validate non-empty subject and coerce/require >= 1 PlatformPermission
        ...

# Inside TenantProvisioningService:
def _require_operator(
    principal: object, permission: PlatformPermission
) -> PlatformOperatorPrincipal:
    if not isinstance(principal, PlatformOperatorPrincipal):
        raise PlatformAccessDenied("platform operator principal is required")
    if permission not in principal.permissions:
        raise PlatformAccessDenied(f"missing required permission: {permission.value}")
    return principal
```

---

## 7. TG-03 — Activation Guard & Regression-Test Impact

### Minimal Safe Changes Required (`D-06`: `connection.status == ACTIVE AND connection.last_verified_at IS NOT NULL`)
1. **`TenantRepository.transition()` (`repositories.py` L322–L333):**
   - Currently checks `connection.status is not ConnectionStatus.ACTIVE`.
   - Must additionally check `if connection.last_verified_at is None: raise TenantUnavailable(f"tenant database connection has not been verified")`.
   - **Answers to evaluation criteria:** Activation is blocked if no connection exists (already `TenantUnavailable`), if `status != ACTIVE`, or if `last_verified_at IS NULL` (unverified or stale/revoked). `mark_verified()` (setting `last_verified_at = now()`) must only be called after real target-DB verification succeeds (`D-06`).
2. **`ConnectionRegistryRepository.register()` (`repositories.py` L115–L170):**
   - Under `D-06`, provisioning inserts `database_connection` **only after** real verification succeeds. `register()` should accept `verified_at: datetime | None = None` (or `verified: bool = False`, setting `last_verified_at = now()` atomically in the insert, or `register()` + `mark_verified()` in one transaction). SQL `001` does **not** need modification.
3. **Test-by-Test Impact Inventory:**

| Test File | Affected Tests / Fixtures | Required Update (Without Weakening Assertions) |
|---|---|---|
| `tests/test_lifecycle.py` | `test_activation_records_activated_at` (`L59`), `test_suspend_and_reactivate_keeps_first_activation_time` (`L71`), `test_decommission_flow` (`L97`) | Call `repos.connections.mark_verified(tenant.tenant_id)` before `repos.tenants.activate(tenant.tenant_id)`, **and add** `test_activation_is_refused_when_connection_is_unverified` (`status='active'`, `last_verified_at=None` → raises `TenantUnavailable`). |
| `tests/test_entitlements.py` | `_active_tenant()` helper (`L22-L32`) | Call `repos.connections.mark_verified(tenant.tenant_id)` after `register_connection(tenant)` before `repos.tenants.activate(...)`. |
| `tests/test_resolution.py` | `_active_tenant()` helper (`L15-L24`) | Call `repos.connections.mark_verified(tenant.tenant_id)` after `register_connection(tenant)` before `repos.tenants.activate(...)`. |
| `tests/conftest.py` | `migrated` (`L64-L72`), `clean_database` (`L82-L86`), `control_dsn` (`L45-L60`) | Add `"004_..."` to `migrated`; add `tenant_provisioning_attempt` to `TRUNCATE`; add non-superuser admin role fixture + `tmp_path` `FileSecretStore` + external DB/role cleanup. |
| `tests/test_migrations.py` | `test_core_migration_is_recorded` (`L9-L17`), `test_expected_tables_exist` (`L24-L41`), `test_updated_at_trigger_is_installed` (`L57-L89`) | Add Migration `004` version, `tenant_provisioning_attempt` table, and `tenant_provisioning_attempt_set_updated_at` trigger; assert `001`–`003` checksums unchanged. |
| `tests/test_migration_003.py` | `ALL_MIGRATIONS` (`L30-L35`), `test_fresh_install_applies_all_three_migrations` (`L148-L165`) | Update `ALL_MIGRATIONS` or isolate `001`–`003` subset via `tmp_path` so Migration `003` upgrade tests remain exact. |

---

## 8. Consolidated Security and Failure Matrix

| # | Scenario | Detection Point | Fail-Closed Behavior | Persisted Attempt State (`D-09`/`D-10`) | Safe Retry / Recovery | Required Test Evidence |
|---|---|---|---|---|---|---|
| 1 | Unauthorized platform operator | Service entry (`_require_operator`) | Raise `PlatformAccessDenied` before lock/DDL | No attempt row created | Authorized operator retries | Negative principal test |
| 2 | Ordinary tenant user (`AuthenticatedPrincipal`) | Service entry (`isinstance` check) | Raise `PlatformAccessDenied` | No attempt row created | Authorized operator retries | `AuthenticatedPrincipal` rejection test |
| 3 | Missing admin DSN | `ProvisioningConfig.from_env()` | Raise `ControlDatabaseError` before DDL | No attempt row created | Fix env var; retry | Missing `ERASYNTECH_TENANT_ADMIN_DSN` test |
| 4 | Invalid or inline-password DSN | `ProvisioningConfig.from_env()` | Reject `password=` / `user:pass@` | No attempt row created | Remove inline password; use `CFG-02` | Inline-password DSN test |
| 5 | Missing secret reference (`CFG-02`) | `ProvisioningConfig.from_env()` / `validate_secret_reference()` | Raise `ControlDatabaseError` / `ValidationError` | No attempt row created | Supply valid `ERASYNTECH_TENANT_ADMIN_PASSWORD_REF` | Missing/malformed ref test |
| 6 | Unreadable secret store (`CFG-03`) | `FileSecretStore.retrieve()` / startup check | Fail closed; no fallback | `failed` (if post-attempt) or pre-attempt error | Fix ACLs/dir; new attempt on retry | Unreadable/symlink/traversal secret test |
| 7 | Insufficient PG privileges | `DatabaseAdminAdapter` (`InsufficientPrivilege`) | Catch, sanitise error, run cleanup if needed | `failed`, `current_step`, sanitised `failure_reason` | Fix PG role attributes; new attempt | Non-superuser negative privilege test |
| 8 | Existing DB or role name collision | `pg_roles` / `pg_database` pre-check or `DuplicateObject` | Fail closed if owned externally; do not drop unowned DB | `failed`, `cleanup_status = 'not_needed'` (if pre-existing) | Investigate collision; resolve before retry | Pre-existing DB/role collision test |
| 9 | Concurrent provisioning | `pg_try_advisory_lock` / partial unique index | Reject 2nd caller immediately | Existing active attempt untouched | Wait or recover active attempt | Concurrent thread/connection test |
| 10 | Process crash after `role_created` | Next operator `cleanup()` / inspect | Session lock released; partial unique index blocks new attempt | Interrupted `role_created` row | Operator runs `cleanup()` → `DROP ROLE` + `failed`; A1 keeps secret inert; new retry row | Crash-simulation recovery test |
| 11 | Process crash after `database_created` | Next operator `cleanup()` / inspect | Session lock released; partial unique index blocks new attempt | Interrupted `database_created` row | Operator runs `cleanup()` → `DROP DB` → `DROP ROLE` + `failed`; new retry row | Crash-simulation recovery test |
| 12 | Verification failure | Tenant-role probe in `verify_connection()` | Reverse cleanup; no `database_connection` inserted | `failed`, `cleanup_status = 'succeeded'`, A1 secret inert | Fix SSL/connectivity; new retry row | Verification failure + no connection row test |
| 13 | Database in use during cleanup | `DROP DATABASE` (no `FORCE`) `ObjectInUse` | Fail safely; do not terminate sessions | `failed`, `cleanup_status = 'failed'`, `cleanup_error` | Close external session; re-run `cleanup()` | Active-session blocking `DROP DATABASE` test |
| 14 | Failed cleanup then retry | `provision()` checks active/uncleaned state | Refuse new attempt until cleanup succeeds (`cleanup_status != 'failed'` or explicit cleanup) | Prior `failed` row preserved immutable (`D-10`) | Complete `cleanup()`, then new attempt row | Cleanup-fail → cleanup-succeed → retry test |
| 15 | Session advisory lock loss | Control session disconnect mid-flow | Partial unique index prevents concurrent duplicate | Non-terminal row remains in ledger | Operator runs `cleanup()` to transition to `failed` | Simulated disconnect + partial index block test |
| 16 | Tenant activation before verification | `TenantRepository.transition()` | Raise `TenantUnavailable` (`last_verified_at IS NULL`) | Tenant remains `provisioning` | Complete verification + `mark_verified()` | Unverified `status='active'` activation test |
| 17 | Cross-tenant connection resolution | `TenantResolver.resolve()` | Raise `TenantAccessDenied` (indistinguishable from missing) | Unchanged | N/A | Existing `test_resolution.py` + cross-tenant tests |

---

## 9. Proposed Acceptance Tests *(For Future `D-01` Implementation)*

1. **TG-01 Non-Superuser Suite:** Disposable PG 18.6 (and PG 16/17 CI) tests running as a dedicated `NOSUPERUSER CREATEDB CREATEROLE` role: happy-path `CREATE ROLE` → `SET TRUE, INHERIT FALSE` → `CREATE DATABASE ... OWNER` → `REVOKE PUBLIC` → tenant-role verification → `DROP DATABASE` (no `FORCE`) → `DROP ROLE`; DB-in-use safe failure; `pg_try_advisory_lock` contention, normal release, and simulated disconnect + partial unique index recovery.
2. **TG-02 Authorization Suite:** `PlatformOperatorPrincipal` happy path; rejection of `AuthenticatedPrincipal`, missing permissions, blank subject, and `None` for both `provision()` and `cleanup()`.
3. **TG-03 Activation Guard & Migration 004 Suite:** `TenantRepository.activate()` rejects `last_verified_at IS NULL` even when `status == 'active'`; `test_lifecycle.py` / `test_entitlements.py` / `test_resolution.py` pass with verified connections; Migration `004` applies cleanly atop `001`–`003` with `001`–`003` SHA-256 checksums unchanged.
4. **Failure & Secret-Safety Suite:** Every scenario `#1`–`#17` in §8 covered with zero password leakage in logs, `__repr__()`, exceptions, or control-DB columns, and `D-09` Choice A1 inert secret retention verified.

---

## 10. Remaining Risks and Evidence Gaps

1. **PG 16 and PG 17 empirical execution (`TG-01`):** Officially documented behavior matches PG 18.6, which is now **empirically verified**, but PG 16 and PG 17 remain **untested** locally (unavailable).
2. **Windows NTFS ACL verification (`CFG-03`):** Programmatic effective-permission verification on Windows NTFS vs POSIX `0o700`/`0o600` requires implementation design at `D-01` readiness.
3. **Upstream open governance items:** `ADR-003` (Proposed), `OQ-007`, `OQ-014`, `OQ-015`, `GAP-001`, `GAP-009` remain unresolved.

---

## 11. Gate Verdicts

| Gate | Verdict | Basis |
|---|---|---|
| **TG-01** | **CONDITIONAL PASS** *(PG 18.6 Verified; PG 16/17 Not Tested)* | All 12 non-superuser provisioning, cleanup, `SET TRUE, INHERIT FALSE`, DB-in-use, `pg_try_advisory_lock`, and crash-recovery checks **passed** on disposable local PostgreSQL 18.6; PG 16 and PG 17 remain **NOT VERIFIED** (unavailable locally). |
| **TG-02** | **CONDITIONAL PASS** | Complete fail-closed `PlatformOperatorPrincipal` design grounded in `resolution.py` and SRS/security requirements; runtime code and tests await `D-01` authorization. |
| **TG-03** | **FAIL** *(Current Code Defect)* | `TenantRepository.transition()` does not check `last_verified_at IS NOT NULL`, `ConnectionRegistryRepository.register()` defaults `status='active'` with `last_verified_at=NULL`, and 3 existing test files omit `mark_verified()`. Remediation plan is fully mapped. |

---

## 12. Exact Requirements for Final `D-01` Readiness Assessment

Before requesting Project Owner **D-01** implementation authorization:
1. **Review `TENANT-PROVISIONING-IMPLEMENTATION-BLUEPRINT.md`** covering `TG-02` (`PlatformOperatorPrincipal`), `TG-03` (`last_verified_at IS NOT NULL` + test-fixture updates), and Migration `004`.
2. **Decide whether PG 16 / PG 17 CI verification** is required alongside the verified PostgreSQL 18.6 baseline (`TG-01`).
3. **Confirm Windows NTFS effective-ACL verification approach** for `CFG-03` (`ERASYNTECH_SECRET_FILE_DIR`).
4. **Grant explicit Project Owner `D-01` sign-off** to authorize implementation.

---

**End of Technical Readiness Investigation Report**
