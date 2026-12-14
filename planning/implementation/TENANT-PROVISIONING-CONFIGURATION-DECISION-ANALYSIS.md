# Phase 6 — Tenant Provisioning: `CFG-01`–`CFG-04` & Technical Readiness Evidence Analysis

**Document Status:** 🟡 **RECONCILED WITH CFG-01…CFG-04 APPROVALS (2026-12-04) — D-01 & TECHNICAL GATES OPEN — IMPLEMENTATION NOT AUTHORIZED**  
**Date:** 2026-12-04  
**Phase:** Phase 6 — Implementation Preparation  
**Implementation Authorization:** **NOT GRANTED** (`D-01` remains **OPEN / NOT APPROVED**)  
**Specification Baseline:** `planning/implementation/PHASE-6-TASK-TENANT-PROVISIONING.md` (with `D-02`–`D-10` & `CFG-01`–`CFG-04` **APPROVED**)  

> **Governance Notice:** This document records the technical and configuration evidence supporting **CFG-01** through **CFG-04**, which were **APPROVED on 2026-12-04**. Approved decisions **D-02** through **D-10** are preserved unchanged (`D-02` has no recorded approval date; `D-03`–`D-10` and `CFG-01`–`CFG-04` were approved on `2026-12-04`). **D-01** and **PostgreSQL 16–18 non-superuser privilege verification (`TG-01`)** remain **OPEN / NOT APPROVED**. No Python, SQL, test, fixture, configuration, ACL, or PostgreSQL role changes were made. `OQ-007`, `OQ-014`, `OQ-015`, `GAP-001`, `GAP-009`, `ADR-003` (Proposed), `MOD-09` (`BLOCKED`), and Healthcare (`RESEARCH_ONLY / BLOCKED`) remain untouched.

---

## 1. Executive Summary

This analysis investigates the four unresolved configuration bindings (**CFG-01**–**CFG-04**) and the remaining technical readiness blockers required before **D-01** implementation authorization can be considered:

1. **Approved Configuration Contracts (`CFG-01`–`CFG-04`, APPROVED `2026-12-04`):**
   - Existing `platform/erasyntech_control/config.py` and `platform/README.md` use `ERASYNTECH_*` environment variables (`ERASYNTECH_CONTROL_DSN`, `ERASYNTECH_TEST_PG_DSN`) and `from_env()` fail-closed dataclass loaders with `__repr__` redaction.
   - Approved configuration keys (`2026-12-04`):
     - **CFG-01:** `ERASYNTECH_TENANT_DB_PREFIX` (production value: `erp_prod_`; loaded via `ProvisioningConfig.from_env()`; no code default).
     - **CFG-02:** `ERASYNTECH_TENANT_ADMIN_PASSWORD_REF` (resolved via `SecretStore.retrieve()`, separate from password-free `ERASYNTECH_TENANT_ADMIN_DSN`).
     - **CFG-03:** `ERASYNTECH_SECRET_FILE_DIR` (absolute external directory outside `D:\Erasyntech-ERP`, injected into `FileSecretStore(base_dir)` with canonical containment, symlink/reparse-point/traversal rejection, UUID filenames `<= 255` chars, and verified POSIX `0o700`/`0o600` or Windows NTFS ACLs).
     - **CFG-04:** Explicit mandatory `ERASYNTECH_TENANT_DB_HOST`, `ERASYNTECH_TENANT_DB_PORT`, and `ERASYNTECH_TENANT_DB_SSL_MODE` with zero silent defaults.

2. **PostgreSQL 16–18 Non-Superuser Privilege Finding (`D-02` + `D-09`):**
   - Local database verified read-only as **PostgreSQL 18.6** (`x86_64-windows`), while existing `platform/tests/` only exercises superuser `postgres` (`conftest.py`).
   - Official PostgreSQL 16–18 documentation confirms a critical security hardening change: `CREATEROLE` grants the creator **`ADMIN OPTION`** on newly created roles, **not** `SET` or `INHERIT`. Executing `CREATE DATABASE ... OWNER <tenant_role>` or `DROP DATABASE` on a tenant-owned database as a non-superuser requires `SET ROLE` capability (or creating owned by admin, then `ALTER DATABASE ... OWNER TO` with `SET` option, and reversing/using `SET ROLE` for `DROP DATABASE`). This exact non-superuser flow is **not yet verified in repository tests** and must be validated in an integration test upon authorization.

3. **Platform-Operator Authorization & Existing Activation Guard Impact:**
   - `AuthenticatedPrincipal` (`resolution.py`) models tenant-user grants (`tenant_ids`) only. A separate `PlatformOperatorPrincipal` (or explicit platform-operator type) is recommended so ordinary tenant principals are structurally rejected by `TenantProvisioningService`.
   - Enforcing `last_verified_at IS NOT NULL` (`D-06`) in `TenantRepository.transition()` and registering `database_connection` post-verification affects **three** existing test files (`test_lifecycle.py`, `test_entitlements.py`, `test_resolution.py`) plus `conftest.py`, `test_migrations.py`, and `test_migration_003.py` (for Migration `004`).

---

## 2. `CFG-01` through `CFG-04` Decision Tables *(APPROVED `2026-12-04`)*

### 2.1 `CFG-01` — Environment Prefix Configuration Key (`D-03` Approved Value: `erp_prod_`)

| Dimension | Evidence & Analysis |
|---|---|
| **Exact Question** | What configuration key supplies the `D-03` database and role naming prefix (`erp_prod_` in production)? |
| **Repo Evidence** | `config.py` defines `DEFAULT_DSN_VARIABLE = "ERASYNTECH_CONTROL_DSN"`; `platform/README.md` defines `ERASYNTECH_CONTROL_DSN`, `ERASYNTECH_TEST_PG_DSN`; `PHASE-6` §7.5 defines `ERASYNTECH_TENANT_ADMIN_DSN`. Prefix rule (`^[a-z_][a-z0-9_]*$`, non-empty, no default fallback) is in `§7.3`. |
| **Option A (APPROVED `2026-12-04`)** | **Dedicated env var `ERASYNTECH_TENANT_DB_PREFIX`** loaded via `ProvisioningConfig.from_env()` in `config.py`. |
| **Option B** | **Caller-supplied `prefix: str` parameter only** (no env var name defined in `erasyntech_control`). |
| **Option C** | **Hardcoded default `"erp_prod_"`** in Python. *(Invalid — violates `D-03` & `§5.7`.)* |
| **Validation & Persistence** | Validate non-empty, `^[a-z_][a-z0-9_]*$`, and resulting `len(name.encode("utf-8")) <= 63` before any DDL. Persist exact `target_database_name` and `target_role_name` on `tenant_provisioning_attempt`; retries/cleanup never re-read or re-derive from `prefix` or `tenant_code`. |
| **Staging vs Production** | Shared clusters are possible (`§7.3`). Distinct env values (e.g., `erp_prod_` vs `erp_stg_`, or `erp_test_` in `pytest`) prevent cluster-global DB/role name collisions. |
| **Dependencies & Gaps** | Depends on `D-03` (Approved), `CFG-04`. Gap: `config.py` has no `ProvisioningConfig` yet. |
| **Recommendation** | **Option A (`ERASYNTECH_TENANT_DB_PREFIX`)**, failing closed if unset, blank, or invalid. |

### 2.2 `CFG-02` — Admin Credential Secret Reference (`D-02`: `ERASYNTECH_TENANT_ADMIN_DSN`)

| Dimension | Evidence & Analysis |
|---|---|
| **Exact Question** | How is the provisioning administrator's password secret-store reference supplied alongside `ERASYNTECH_TENANT_ADMIN_DSN` without placing passwords in DSNs, source, CLI args, or logs? |
| **Repo Evidence** | `ControlDatabaseConfig` (`config.py`) reads a single DSN from `ERASYNTECH_CONTROL_DSN`. `validation.validate_secret_reference()` accepts `^(vault\|secretsmanager\|env\|file)://\S+$` (`<= 255` chars) and rejects `password=` / `passwd=`. `conftest.py` uses `ERASYNTECH_TEST_PG_DSN` (default `host=localhost dbname=postgres user=postgres`). |
| **Option A (APPROVED `2026-12-04`)** | **Separate env var `ERASYNTECH_TENANT_ADMIN_PASSWORD_REF`** containing only a `validate_secret_reference()`-valid URI, resolved via `SecretStore.retrieve()`. `ERASYNTECH_TENANT_ADMIN_DSN` is parsed (`psycopg.conninfo.conninfo_to_dict`) and **rejected** if it contains `password` or `user:pass@`. |
| **Option B** | **Structured JSON/YAML config file** or **derived store key convention** (e.g. `SecretStore.retrieve("admin")`). *(Adds unapproved config format or couples to `§7.6`-unresolved key layout.)* |
| **Option C** | **Optional password ref when DSN uses peer/trust auth.** *(Risky if silently allowed in prod; if needed for local CI, must be explicit test-only fixture rather than silent fallback.)* |
| **Secret Resolution & DSN Assembly** | `ProvisioningConfig.from_env()` validates `ERASYNTECH_TENANT_ADMIN_DSN` (no inline password) and `ERASYNTECH_TENANT_ADMIN_PASSWORD_REF`. At connect time only, `DatabaseAdminAdapter` calls `secret = secret_store.retrieve(ref)` and connects via `psycopg.connect(dsn, password=secret, ...)` (password never persisted into a DSN string, `__repr__`, logs, or `psycopg` error messages). |
| **3-Identity Separation** | (1) Control DB app role (`ERASYNTECH_CONTROL_DSN`) — control tables only; (2) Provisioning admin (`ERASYNTECH_TENANT_ADMIN_DSN` + `ERASYNTECH_TENANT_ADMIN_PASSWORD_REF`) — non-superuser `CREATEDB`+`CREATEROLE` only; (3) Tenant role (`target_role_name` + `target_secret_ref`) — `LOGIN` only on its own DB. |
| **Test Auth Strategy** | Integration tests create a disposable non-superuser PG role with a temporary password stored in `tmp_path` via `FileSecretStore`, exercising the real `SecretStore.retrieve()` path rather than superuser `postgres`. |
| **Dependencies & Gaps** | Depends on `D-02`, `D-04`, `SecretStore`. Gap: `config.py` lacks DSN inline-password detection. |
| **Recommendation** | **Option A (`ERASYNTECH_TENANT_ADMIN_PASSWORD_REF`)**; fail closed if missing, malformed, or if `ERASYNTECH_TENANT_ADMIN_DSN` contains an inline password. |

### 2.3 `CFG-03` — `file://` Secret Directory & Path Policy (`D-04`)

| Dimension | Evidence & Analysis |
|---|---|
| **Exact Question** | What configuration key supplies the external `file://` secret directory (outside `D:\Erasyntech-ERP`), and what path, filename, permission/ACL, and safety rules govern it? |
| **Repo Evidence** | `AGENTS.md §10` places repo at `D:\Erasyntech-ERP` (WSL `/mnt/d/Erasyntech-ERP`). `SRS SC-023` notes Windows 11 + WSL2 Ubuntu. `§7.6` mandates storing secret files outside the Git repo, restrictive platform ACLs, fail-closed reads/writes, and no encryption/secure-delete/audit claims. `001` restricts `encrypted_password_ref` to `<= 255` chars, no whitespace. |
| **Option A (APPROVED `2026-12-04`)** | **Dedicated env var `ERASYNTECH_SECRET_FILE_DIR`** (must be an **absolute** path resolving strictly outside `D:\Erasyntech-ERP`) wiring an injected canonical `FileSecretStore(base_dir)`. |
| **Option B** | **Constructor-only `base_dir: Path`** with no standardized env var. *(Leaves production/dev operator config undefined per `§5.7`.)* |
| **Path, Symlink & Traversal Rules** | (1) Reject relative paths (`Path.is_absolute()` required); (2) Reject if `os.path.realpath(base_dir)` or any parent/target is a symlink/Windows junction/reparse point (`Path.is_symlink()`) or resolves inside the repository root; (3) On `retrieve()`/`rotate()`, parse `file://` URI, verify resolved path is strictly inside `realpath(base_dir)` (`Path.is_relative_to`), rejecting `..` traversal or external files; (4) Use UUIDv4 filenames (e.g., `<uuid>.secret`, no whitespace, total `file://...` URI `<= 255` chars), never derived from `tenant_code` or `§7.3`. |
| **OS Permissions & ACLs** | **Linux/WSL2:** Create dir with `0o700`, write temp file with `os.open(..., 0o600)` and atomic `os.replace`, and verify effective mode/ownership. **Windows NTFS:** `os.chmod` only sets `FILE_ATTRIBUTE_READONLY` and does **not** block other local users; require restrictive NTFS ACLs (inheritance disabled, owner/service account only) and **verify effective permissions rather than assuming they were applied**. |
| **Backup, Retention & Test Isolation** | Under `D-04`, no backup encryption or secure deletion is claimed; host backup of `ERASYNTECH_SECRET_FILE_DIR` must be restricted (`DR-026`). Under `D-09` A1, failed-attempt cleanup retains the file inert (never deleted, never reused). Tests use `pytest` `tmp_path` (always outside repo). |
| **Dependencies & Gaps** | Depends on `D-04`, `D-06`, `D-09` A1, `001`. Gap: No `FileSecretStore` or Windows NTFS ACL check exists yet. |
| **Recommendation** | **Option A (`ERASYNTECH_SECRET_FILE_DIR` + injected `FileSecretStore(base_dir)`)** with absolute path, symlink/repo-containment rejection, UUID filenames, and platform ACL checks. |

### 2.4 `CFG-04` — Authoritative Source for Tenant Connection Endpoint (`host`, `port`, `ssl_mode`)

| Dimension | Evidence & Analysis |
|---|---|
| **Exact Question** | From what authoritative configuration source are `host`, `port`, and `ssl_mode` obtained for tenant verification and `database_connection` / `tenant_provisioning_attempt` persistence? |
| **Repo Evidence** | `001_control_db_core.sql` defines `host varchar(255) not null` (no `://`), `port integer not null default 5432`, `ssl_mode varchar(20) not null default 'require'` (`'require'`, `'verify-full'`, `'verify-ca'`, `'disable'`). `validation.py` has `validate_host`, `validate_port`, `validate_ssl_mode`. `ADR-003` is Proposed. |
| **Option A (APPROVED `2026-12-04`)** | **Dedicated explicit env vars: `ERASYNTECH_TENANT_DB_HOST`, `ERASYNTECH_TENANT_DB_PORT`, `ERASYNTECH_TENANT_DB_SSL_MODE`** (all mandatory; fail closed if missing/invalid; never silently default `localhost`, `5432`, or `disable`). |
| **Option B** | **Parse `host` and `port` from `ERASYNTECH_TENANT_ADMIN_DSN` + explicit `ERASYNTECH_TENANT_DB_SSL_MODE`.** *(Couples admin DDL endpoint to runtime tenant endpoint; fails if admin DSN uses Unix socket / omits `host`.)* |
| **Option C** | **Multi-cluster endpoint registry table in Control DB.** *(Premature — `ADR-003` and hosting topology `OQ-009` are unresolved; would require another schema migration.)* |
| **Multi-Tenant & ADR-003 Compatibility** | Storing `target_host`/`target_port` per attempt and `host`/`port`/`ssl_mode` per `database_connection` row supports multiple tenants on one or multiple PostgreSQL servers and allows future pooler/dedicated-host routing (`ADR-003`) without schema rework or tenant-request trust (`RP-014`). |
| **Dependencies & Gaps** | Depends on `D-02`, `D-06`, `001`, `ADR-003`. Gap: `config.py` has no tenant-endpoint config loader. |
| **Recommendation** | **Option A (`ERASYNTECH_TENANT_DB_HOST`, `ERASYNTECH_TENANT_DB_PORT`, `ERASYNTECH_TENANT_DB_SSL_MODE`)** validated via `validation.py` at startup. |

---

## 3. Approved Configuration Keys & Placeholder Example *(APPROVED `2026-12-04`)*

> **Status:** `CFG-01`–`CFG-04` keys below are **APPROVED (`2026-12-04`)**. Values in the example block are placeholders only.

| Key | Purpose | Decision Ref |
|---|---|---|
| `ERASYNTECH_CONTROL_DSN` | Existing control DB DSN (`config.py`) | Existing |
| `ERASYNTECH_TENANT_ADMIN_DSN` | Password-free admin DDL DSN (`D-02`) | **D-02 (Approved)** |
| `ERASYNTECH_TENANT_DB_PREFIX` | Naming prefix (`erp_prod_` in prod) | **CFG-01 (Approved 2026-12-04)** |
| `ERASYNTECH_TENANT_ADMIN_PASSWORD_REF` | Secret-store ref for admin role | **CFG-02 (Approved 2026-12-04)** |
| `ERASYNTECH_SECRET_FILE_DIR` | External absolute dir for `file://` secrets | **CFG-03 (Approved 2026-12-04)** |
| `ERASYNTECH_TENANT_DB_HOST` | Tenant DB connection host | **CFG-04 (Approved 2026-12-04)** |
| `ERASYNTECH_TENANT_DB_PORT` | Tenant DB connection port | **CFG-04 (Approved 2026-12-04)** |
| `ERASYNTECH_TENANT_DB_SSL_MODE` | Tenant DB SSL mode (`require`/`verify-full`/`verify-ca`/`disable`) | **CFG-04 (Approved 2026-12-04)** |

```ini
# Placeholder-only example (NOT committed to Git; values illustrative)
ERASYNTECH_CONTROL_DSN=host=control-db.internal port=5432 dbname=erasyntech_control user=erasyntech_control_app sslmode=require
ERASYNTECH_TENANT_ADMIN_DSN=host=tenant-db.internal port=5432 dbname=postgres user=erasyntech_provisioner sslmode=require
ERASYNTECH_TENANT_ADMIN_PASSWORD_REF=file:///etc/erasyntech/secrets/admin_provisioner.secret
ERASYNTECH_TENANT_DB_PREFIX=erp_prod_
ERASYNTECH_SECRET_FILE_DIR=/etc/erasyntech/secrets
ERASYNTECH_TENANT_DB_HOST=tenant-db.internal
ERASYNTECH_TENANT_DB_PORT=5432
ERASYNTECH_TENANT_DB_SSL_MODE=require
```

---

## 4. Security & Operational Implications Summary

- **3-Identity Isolation:** Control DB identity cannot run cluster DDL; admin provisioner (`CREATEDB` + `CREATEROLE`, `NOSUPERUSER`) runs only inside `DatabaseAdminAdapter`; tenant `LOGIN` role owns only its empty DB with `REVOKE ALL ON DATABASE ... FROM PUBLIC`.
- **Fail-Closed Startup:** Missing/blank any of `CFG-01`–`CFG-04`, inline password in `ERASYNTECH_TENANT_ADMIN_DSN`, symlinked/in-repo `CFG-03` directory, or unreadable secret aborts before any DDL.
- **Redaction:** `ProvisioningConfig.__repr__()` and `DatabaseAdminAdapter` error wrappers must redact DSNs, secret refs, and `CREATE ROLE ... PASSWORD` SQL literals.
- **A1 Inert Secret Retention (`D-09`):** Retained `file://` files after failed cleanup are forensic evidence only and are never re-authorized; retries generate fresh credentials.

---

## 5. PostgreSQL 16–18 Non-Superuser Privilege Feasibility Matrix

Local environment verified read-only: **`PostgreSQL 18.6 on x86_64-windows`** (with `psycopg 3.3.9`).

| Operation | Officially Documented Behavior (PG 16 / 17 / 18) | Tested in Repository? | Verification Status |
|---|---|---|---|
| **Non-superuser `CREATEDB` + `CREATEROLE`** | Permitted; `CREATEROLE` creates non-superuser roles and automatically grants **`ADMIN OPTION`** on the created role to the creator. | **No** (`conftest.py` uses `user=postgres` superuser) | **Not yet verified** in repo tests |
| **`CREATE ROLE <tenant> WITH LOGIN PASSWORD ...`** | Permitted with `CREATEROLE`; utility DDL rejects `$1` bind params (requires `sql.Identifier` + `sql.Literal`). | **No** | **Not yet verified** in repo tests |
| **`CREATE DATABASE <db> OWNER <tenant>`** | Requires `CREATEDB` **AND** ability to **`SET ROLE`** to `<tenant>`. In PG 16+, `CREATEROLE` gives `ADMIN OPTION`, **not** `SET`/`INHERIT`! The non-superuser admin must either hold `SET` membership (`GRANT <tenant> TO <admin> WITH SET TRUE, INHERIT FALSE` via its `ADMIN OPTION`) OR create the DB owned by `<admin>` first and run `ALTER DATABASE <db> OWNER TO <tenant>` after `SET` grant. | **No** | **CRITICAL — Not yet verified** in repo tests |
| **`REVOKE ALL ON DATABASE <db> FROM PUBLIC`** | Permitted to DB owner (or member with `SET ROLE` to owner). | **No** | **Not yet verified** in repo tests |
| **`DROP DATABASE IF EXISTS <db>` (no `FORCE`)** | Only the **database owner** (or superuser) can `DROP DATABASE`. If `<db>` is owned by `<tenant>`, non-superuser `<admin>` must `SET ROLE <tenant>` (or `ALTER DATABASE` owner back to `<admin>` while holding `SET`) before `DROP DATABASE` (and must connect to `postgres`/another DB, not `<db>`). | **No** (`conftest.py` runs `DROP DATABASE ... WITH (FORCE)` as `postgres`) | **CRITICAL — Not yet verified** in repo tests |
| **`DROP DATABASE` when DB is in use (no `FORCE`)** | Fails cleanly with `ObjectInUse` / `"database ... is being accessed by other users"` without terminating sessions. | **No** | **Not yet verified** in repo tests |
| **`DROP ROLE IF EXISTS <tenant>` after `DROP DATABASE`** | Requires `CREATEROLE` + `ADMIN OPTION` on `<tenant>` + zero remaining owned objects/databases/grants. | **No** | **Not yet verified** in repo tests |

> **Actionable Readiness Note:** Before `D-01` implementation sign-off or as the first step of test harness setup, the exact PG 16–18 non-superuser `SET` membership / `OWNER` sequence (`GRANT <tenant> TO <admin> WITH SET TRUE, INHERIT FALSE` vs `ALTER DATABASE ... OWNER TO`) must be exercised against the local PostgreSQL 18.6 instance.

---

## 6. Platform-Operator Authorization Recommendation *(NOT Implemented)*

- **Principal Representation:** Introduce a distinct frozen dataclass **`PlatformOperatorPrincipal`** (e.g., in `resolution.py` or `provisioning.py`) with `subject: str` (non-empty, validated) and explicit `permissions` / `role` (e.g., `Super Admin` / `SaaS Administrator` per `SRS §7.1`), **separate** from tenant-scoped `AuthenticatedPrincipal(subject, tenant_ids)`.
- **Authorization Boundary:** `TenantProvisioningService.provision(...)` and `TenantProvisioningService.cleanup(...)` accept `PlatformOperatorPrincipal` **only** (never `AuthenticatedPrincipal`, never a raw `requested_by: str` without a principal object).
- **Denial Behavior for Ordinary Tenant Users:** Passing an `AuthenticatedPrincipal` or an unauthorized/non-operator principal raises an authorization error (`TenantAccessDenied` or a dedicated `PlatformAccessDenied(ControlDatabaseError)`) **before** any DB lock, secret read/write, or DDL.
- **Test Requirements:** Positive test with valid `PlatformOperatorPrincipal` persisting `requested_by = principal.subject`; negative tests rejecting `AuthenticatedPrincipal`, blank `subject`, `None`, and unauthorized platform roles for both `provision()` and `cleanup()`.

---

## 7. Activation Guard & Test Impact Inventory *(Read-Only Inspection)*

| File & Symbol | Current Behavior Observed | Required Change Upon Future `D-01` Authorization |
|---|---|---|
| `repositories.py` — `TenantRepository.transition()` (`L312-L353`) | Checks `connection.status is ConnectionStatus.ACTIVE` (`L329`), **does NOT check `connection.last_verified_at is not None`**. | Enforce `connection.status is ConnectionStatus.ACTIVE and connection.last_verified_at is not None`, raising `TenantUnavailable` if unverified (`D-06`). |
| `repositories.py` — `ConnectionRegistryRepository.register()` (`L115-L170`) | Inserts `database_connection` with SQL default `status = 'active'` and `last_verified_at = NULL`; no `verified` / `last_verified_at` param. | Keep `register()` post-verification (`D-06`), optionally accepting `verified: bool = False` (or calling `register()` + `mark_verified()` in one transaction). |
| `resolution.py` — `AuthenticatedPrincipal` (`L33-L49`) | Models `subject` + `tenant_ids: frozenset[UUID]` only. | Preserve unchanged for tenant resolution; add separate `PlatformOperatorPrincipal` for platform operations. |
| `tests/test_lifecycle.py` (`L59-L108`) | `test_activation_records_activated_at`, `test_suspend_and_reactivate_keeps_first_activation_time`, `test_decommission_flow` call `register_connection(tenant)` then `repos.tenants.activate(...)` **without** `mark_verified()`. | Update those tests (or `register_connection` fixture / explicit `mark_verified()` calls) and add test confirming `last_verified_at = NULL` blocks activation. |
| `tests/test_entitlements.py` (`L22-L32`) | `_active_tenant()` calls `register_connection(tenant)` then `repos.tenants.activate(...)` without `mark_verified()`. | Call `repos.connections.mark_verified(tenant.tenant_id)` inside `_active_tenant()` (or verified fixture). |
| `tests/test_resolution.py` (`L15-L24`) | `_active_tenant()` calls `register_connection(tenant)` then `repos.tenants.activate(...)` without `mark_verified()`. | Call `repos.connections.mark_verified(tenant.tenant_id)` inside `_active_tenant()`. |
| `tests/conftest.py` (`L44-L86`, `L142-L157`) | `control_dsn` uses superuser `postgres`; `migrated` asserts exact 3 migrations (`L67-L71`); `clean_database` truncates `database_connection, tenant, customer cascade` (`L83`). | Update `migrated` list for Migration `004`; add `tenant_provisioning_attempt` to `TRUNCATE`; add non-superuser admin fixture + `tmp_path` `FileSecretStore` + external DB/role teardown. |
| `tests/test_migrations.py` (`L9-L17`, `L24-L41`, `L57-L89`) | Asserts exact 3 versions in `schema_migration` and exact 6 triggers (`tgname`). | Add `004_...` version, `tenant_provisioning_attempt` table, and `tenant_provisioning_attempt_set_updated_at` trigger. |
| `tests/test_migration_003.py` (`L30-L35`, `L148-L165`) | `ALL_MIGRATIONS` and `test_fresh_install_applies_all_three_migrations` assert 3 migrations. | Update `ALL_MIGRATIONS` (or test 003-specific prefix via `tmp_path` subset) when Migration `004` is added. |

---

## 8. Dependency Graph

```mermaid
flowchart TD
    D02["D-02: Admin DSN (APPROVED)"] --> CFG02["CFG-02: Admin Password Ref (APPROVED 2026-12-04)"]
    D03["D-03: Naming & erp_prod_ (APPROVED 2026-12-04)"] --> CFG01["CFG-01: Prefix Env Key (APPROVED 2026-12-04)"]
    D04["D-04: file:// SecretStore (APPROVED 2026-12-04)"] --> CFG03["CFG-03: Secret Dir & ACL Policy (APPROVED 2026-12-04)"]
    D02 --> CFG04["CFG-04: Tenant Host/Port/SSL (APPROVED 2026-12-04)"]
    D06["D-06: Verified Insert & Gate (APPROVED 2026-12-04)"] --> CFG04
    D06 --> ACT["TG-03: Activation Guard & Test Fixture Updates (OPEN)"]
    D05["D-05: Library Entry Point (APPROVED 2026-12-04)"] --> AUTH["TG-02: PlatformOperatorPrincipal Design (OPEN)"]
    D09["D-09: Guarded Cleanup & A1 (APPROVED 2026-12-04)"] --> AUTH
    D02 --> PG18["TG-01: PG 16-18 Non-Superuser Privilege Verification (OPEN)"]
    D09 --> PG18
    CFG01 --> D01["D-01: Implementation Authorization (OPEN / NOT APPROVED)"]
    CFG02 --> D01
    CFG03 --> D01
    CFG04 --> D01
    ACT --> D01
    AUTH --> D01
    PG18 --> D01
```

---

## 9. Unresolved Evidence Gaps

1. **PG 16–18 non-superuser `SET ROLE` / `DROP DATABASE` sequence** not yet executed against local PostgreSQL 18.6 (`conftest.py` uses superuser `postgres`).
2. **Windows NTFS ACL mechanism** in Python (whether host-managed ACLs verified at startup vs programmatic `icacls`/Win32 descriptor enforcement) not yet verified.
3. **Production secrets backend (`OQ-014`), retention TTL (`OQ-015`), Tryton version (`OQ-007`), module dependencies (`GAP-001`), `stock_account` (`GAP-009`), and app-server topology (`ADR-003`)** remain open by governance.

---

## 10. Remaining Readiness Sequence *(Implementation NOT Authorized)*

1. **Completed (`2026-12-04`):** `CFG-01`, `CFG-02`, `CFG-03`, and `CFG-04` approved and recorded in all three Phase 6 provisioning documents.
2. **Open Technical Gate `TG-01`:** Verify PostgreSQL 16–18 non-superuser privilege sequence (`CREATEDB`+`CREATEROLE`, tenant `LOGIN` role, `SET TRUE`/`INHERIT FALSE` membership, `CREATE DATABASE ... OWNER`, `DROP DATABASE` without `FORCE`, `DROP ROLE`, DB-in-use, and session-level `pg_try_advisory_lock` + crash recovery) in disposable integration tests (not approved as proven until tested).
3. **Open Technical Gates `TG-02` & `TG-03`:** Review `PlatformOperatorPrincipal` separation (`TG-02`) and `last_verified_at IS NOT NULL` activation gate / test-fixture update scope (`TG-03`).
4. **Final Gate (`D-01`):** Complete final readiness assessment and await explicit Project Owner `D-01` implementation authorization.

---

## 11. Remaining Open Approvals Required Before Implementation

1. **TG-01 (PostgreSQL 16–18 Non-Superuser Privilege Verification):** Disposable integration test verification of the non-superuser `CREATEDB`+`CREATEROLE` + `SET TRUE`/`INHERIT FALSE` + `DROP DATABASE` (no `FORCE`) + `DROP ROLE` + session-level advisory lock recovery flow.
2. **D-01 (Implementation Authorization):** Explicit Project Owner approval to begin implementing Migration `004`, `ProvisioningConfig`, `FileSecretStore`, `DatabaseAdminAdapter`, `TenantProvisioningService`, `PlatformOperatorPrincipal`, and tests.

---

**End of `CFG-01`–`CFG-04` Evidence-Based Decision Analysis**
