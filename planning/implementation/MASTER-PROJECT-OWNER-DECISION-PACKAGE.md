# Erasyntech ERP — Master Project Owner Decision Package (Pre-Milestone D)

**Document ID:** `MASTER-PROJECT-OWNER-DECISION-PACKAGE`  
**Phase:** Pre-Phase 2 Governance Gate (Phase 1 Website Foundation Complete: `PASS`)  
**Date:** 2026-12-04  
**Authoring Mode:** Read-Only Research & Decision Documentation (No implementation code, migrations, secrets, or infrastructure modified)  
**Implementation Authorization:** **Phase 2 NOT GRANTED** (Pending explicit Project Owner decisions below)

---

## 1. Executive Summary & Decision Overview

This consolidated decision package presents all evidence, contradictions, trade-offs, risks, and formal decision statements required for the Project Owner to resolve the seven remaining pre-Milestone D architectural and governance decisions for **Erasyntech ERP**:

| Decision ID | Topic | Status | Recommended Option |
|---|---|---|---|
| **UI-OPTION-A** | Primary End-User Interface (Custom Erasyntech Website vs `tryton-sao`) | `APPROVED` | **UI Option A: Custom Erasyntech Website** (Phase 1 complete `PASS`) |
| **OQ-007** | Production Software Version Strategy (Tryton, Python, PostgreSQL) | `PROPOSED` | **Tryton 8.0 LTS** (EOL Apr 2031) + **Python 3.11+** (`3.11.9` baseline) + **PostgreSQL 18.6** (EOL Nov 2030) |
| **ADR-003** | Application Server Topology (Topology Option A: Shared / Option B: Dedicated / Option C: Hybrid) | `PROPOSED` | **Topology Option C (Hybrid)** strategic target with **Topology Option A (Shared WSGI)** for Phase 1/MVP standard tenants |
| **GAP-001** | Verified Tryton Module Dependencies & Activation Order | `BLOCKED` | Keep `BLOCKED` until `OQ-007` is approved; then extract `tryton.cfg` from pinned packages |
| **GAP-009** | Historical `stock_account` Claim Investigation | `PROPOSED` | Formally close `GAP-009` as refuted/superseded by `account_stock` module family |
| **OQ-013** | Authentication, MFA & Session Security Strategy | `PROPOSED` | MVP: Argon2id + HttpOnly session + MFA for admins + brute-force lockout; Phase 2+: OIDC/SSO & tenant-wide MFA |
| **OQ-014** | Production `SecretStore` Backend & Credential Rotation | `PROPOSED` | **HashiCorp Vault** (cloud-agnostic) or **AWS Secrets Manager** (if AWS-hosted), preserving `D-04`/`D-09` A1/`CFG-02` |
| **OQ-015** | Retention & Purge Policy | `PROPOSED` | Tiered retention preserving `D-10` append-only attempts & `D-09` A1 inert secret evidence |
| **PG-COMPAT** | PostgreSQL 16 / 17 / 18 Support Policy | `PROPOSED` | **PostgreSQL 18.6** minimum supported version (PG 16/17 untested until CI runners added) |
| **OQ-017** | Backup, Disaster Recovery, RPO & RTO Targets | `PROPOSED` | Approve DR tiering framework; Project Owner to confirm numeric RPO/RTO & backup windows |
| **OQ-018..021** | Geographic Rollout, Jurisdiction Tax/Rules, Localization & Legal/Residency | `PROPOSED` | Configurable localization matrix (no hardcoded regional tax); Project Owner to confirm initial markets & residency |

**Disambiguation Note (`Option A`):** `UI Option A` refers to the **Custom Erasyntech Website** (`APPROVED`). `Topology Option A` refers to **Shared Application Server Infrastructure** under `ADR-003` (`PROPOSED`). They are independent decisions.

**Overall Package Verdict:** `READY_FOR_PROJECT_OWNER_DECISION` *(with `GAP-001` remaining `BLOCKED` on `OQ-007` package pinning, as expected).*

---

## 2. Verified Repository & Runtime Baseline

All facts in this section are directly observed from the repository and prior verified Milestone A–C execution:

- **Workspace:** `D:\Erasyntech-ERP` on Windows 11.
- **Python Environment:** Python `3.11.9` (`platform/pyproject.toml` specifies `requires-python = ">=3.11"`, `dependencies = ["psycopg[binary]>=3.1", "tzdata"]`, `psycopg 3.3.9` installed).
- **Database Environment:** PostgreSQL `18.6` on `x86_64-windows` (`createrole_self_grant = ''`), empirically verified under **TG-01**.
- **Automated Test Baseline:** `142 passed, 0 failed, 0 skipped` (Control DB migrations `001`–`004`, repositories, entitlements, tenant resolution, secret store, provisioning lifecycle, and PostgreSQL integration tests).
- **Implemented Control Plane (`platform/erasyntech_control/`):**
  - Migrations `001_control_db_core.sql`, `002_module_registry_and_entitlements.sql`, `003_correct_module_mapping_status.sql`, `004_tenant_provisioning_attempts.sql`.
  - `CustomerRepository`, `TenantRepository` (enforcing `last_verified_at IS NOT NULL` activation gate), `ConnectionRegistryRepository`, `ModuleRegistryRepository`, `EntitlementService`, `TenantResolver`, `PlatformOperatorPrincipal`, `PlatformPermission`, `FileSecretStore`, `ProvisioningConfig`, `PostgresAdminAdapter`, `ProvisioningAttemptRepository`, `TenantProvisioningService`.
- **Approved Governance Decisions (Preserved Unchanged):**
  - `ADR-001` (Accepted): Hybrid onboarding model.
  - `ADR-002` (Accepted): Database per Customer with central SaaS Control Database.
  - `D-02` through `D-10`: Non-superuser provisioning role (`ERASYNTECH_TENANT_ADMIN_DSN`), `erp_prod_` prefix & 63-byte identifier rules, `file://` bootstrap-only `SecretStore`, `D-09` A1 secret retention (never delete existing valid secrets on failed retry), `D-10` append-only failed-attempt ledger.
  - `CFG-01` through `CFG-04`: `ERASYNTECH_TENANT_DB_PREFIX`, `ERASYNTECH_TENANT_ADMIN_PASSWORD_REF`, `ERASYNTECH_SECRET_STORE_URI`, `ERASYNTECH_PLATFORM_OPERATOR_AUTH_MODE`.

---

## 3. Decision Area 1 — `OQ-007`: Production Software Version Strategy

**Status:** `READY_FOR_PROJECT_OWNER_DECISION`

### 3.1 Authoritative Release & Support Lifecycle Evidence

| Component | Candidate | Release Date | End of Life (EOL) | Key Technical Notes |
|---|---|---|---|---|
| **Tryton** | **8.0 (LTS)** | April 2026 | **April 2031** (5-year LTS) | Drops Python 3.9; supports Python 3.10–3.14; uses **Psycopg 3**; adds REST API alongside JSON-RPC/XML-RPC |
| **Tryton** | **8.2 (Standard)** | October 2026 | **October 2027** (1-year support) | Current feature series (`8.2.4` referenced in research); supports Python 3.10–3.14; short 12-month support window |
| **Python** | **3.11+** (`3.11.9` active) | Oct 2022 (`3.11`) | Oct 2027 (`3.11`), Oct 2029 (`3.13`), Oct 2030 (`3.14`) | `platform/pyproject.toml` already requires `>=3.11`; `3.11.9` is empirically verified in `.venv` |
| **PostgreSQL** | **18.6** | Sep 2025 (PG 18.0) | **November 14, 2030** | Empirically verified in repo (`142 passed`); supports PG 16+ `SET TRUE, INHERIT FALSE` role grants |

### 3.2 Options Analysis

- **Option 1 (Recommended): Tryton 8.0 LTS + Python 3.11+ (baseline 3.11.9) + PostgreSQL 18.6**
  - *Pros:* 5-year Tryton LTS window (through April 2031) eliminates forced major-series migrations every 6–12 months across multi-tenant customer databases (`SC-004`, `SC-005`, `NFR-030`). Aligns with PG 18.6 EOL (Nov 2030) and existing `psycopg>=3.1` stack.
  - *Cons:* Misses minor features introduced in Tryton 8.2 unless backported or custom-implemented.
- **Option 2: Tryton 8.2 (Latest Standard Series)**
  - *Pros:* Latest upstream features (`8.2.4`).
  - *Cons:* Reaches EOL in **October 2027** (1-year support), forcing an early fleet-wide Tryton series migration across all tenant databases shortly after launch.

### 3.3 Recommendation

Approve **Option 1: Tryton 8.0 LTS + Python 3.11+ (`3.11.9` baseline) + PostgreSQL 18.6** as the production software baseline for `OQ-007`.

---

## 4. Decision Area 2 — `ADR-003`: Application Server Topology

**Status:** `PENDING_PROJECT_OWNER_APPROVAL`

### 4.1 Repository Evidence & Hard Architectural Constraints

Per `research/architecture/APPLICATION-SERVER-TOPOLOGY-RESEARCH.md` and `research/architecture/ADR-003-DECISION-READINESS-REVIEW.md`:
1. **ADR-002 Independence:** Application server topology does **not** alter `ADR-002` (Database per Customer). Even in a shared application server, every tenant still has an isolated PostgreSQL database.
2. **Verified Tryton Capabilities & Gaps:**
   - Tryton (`trytond`) supports multi-database serving (`TRYTOND_DATABASE_NAMES`, `<db>/rpc`), per-DB module activation, and per-DB `trytond-cron -d` / `trytond-worker -d` (`[queue] worker`).
   - **Critical Gap 1 (Access Control):** Tryton `ir.queue` worker tasks **bypass access checks** (`_check_access`), requiring explicit tenant-context and authorization re-enforcement inside background jobs.
   - **Critical Gap 2 (Customization Sandboxing):** Tryton custom modules run **in-process with full server privileges** (`GAP-005`, `OQ-004`). In a shared application server, unvetted per-customer Python modules cannot be safely isolated from other tenants sharing the same `trytond` process.
   - **Critical Gap 3 (No Built-in HA/Clustering):** `trytond` ships Werkzeug (development only, not for production) and delegates TLS, WSGI pooling, and reverse-proxy routing.
3. **ADR-003 §5 Unresolved Evidence Gaps:**
   - No measured capacity benchmarks exist yet for the target **200+ concurrent users** across per-process `[database] minconn/maxconn` pools.
   - No approved numeric SLOs, RPO/RTO targets (`OQ-017`), hosting region/data-residency rulings (`OQ-018`–`OQ-021`), or infrastructure cost budgets (`SC-041`).

### 4.2 Topology Options Comparison

| Criterion | Option A: Shared App Server | Option B: Dedicated App Server per Tenant | Option C: Hybrid (Shared Standard + Dedicated Enterprise) |
|---|---|---|---|
| **Initial Infrastructure Cost** | Lowest | Highest | Balanced (low for standard, pass-through for enterprise) |
| **Noisy-Neighbor Risk** | High (CPU/memory/pool contention) | Low (OS/container isolation) | Low for dedicated; managed via quotas for shared |
| **Custom Module Safety** | **Unsafe** for arbitrary customer code (`GAP-005`) | Safe at process/container boundary | Safe if custom-code tenants are routed to Dedicated tier |
| **Operational Complexity** | Lowest | Highest (N deployments, N upgrades) | High (requires automated routing, provisioning & tiering) |
| **200+ Concurrent User Readiness** | Requires horizontal WSGI workers + PgBouncer/pool budgeting | Scales per tenant, high idle overhead | Scales shared pool horizontally; isolates heavy tenants |

### 4.3 Recommendation

Adopt **Option C (Hybrid Application Infrastructure)** as the target strategic architecture in `ADR-003`, with **Option A (Shared WSGI pool behind reverse proxy)** as the Phase 1/MVP runtime tier **strictly subject to three mandatory guardrails**:
1. **No unvetted per-tenant custom Python modules** in the shared tier (`GAP-005`); tenants requiring custom code must use Dedicated workers/containers.
2. **Mandatory load testing** against a 200+ concurrent-user profile before production launch to size WSGI workers, `trytond-worker` pools, and PostgreSQL connection limits.
3. **Explicit Project Owner inputs** for RPO/RTO (`OQ-017`), hosting region/residency (`OQ-018`–`OQ-021`), and enterprise tier classification criteria.

---

## 5. Decision Area 3 — `GAP-001`: Verified Tryton Module Dependencies & Activation Order

**Status:** `BLOCKED_BY_MISSING_EVIDENCE`

### 5.1 Critical Audit Finding: Contradictions in Existing Repository Documentation

During read-only inspection of `planning/module-planning/TRYTON-DEPENDS-EVIDENCE-LOG.md` (lines 1–212) and `planning/module-planning/MOD-ID-TRYTON-MAPPING.md`, the following **unverified and contradictory entries** were identified:

1. **Pending Upstream Commit SHAs:** Entries `EVD-001` through `EVD-023` in `TRYTON-DEPENDS-EVIDENCE-LOG.md` list `commit SHA pending` because `code.tryton.org` was blocked by bot protection during Task 2.1.
2. **Impossible Circular Dependency Claims in `TRYTON-DEPENDS-EVIDENCE-LOG.md`:**
   - `product` is recorded as depending on `stock`, while `stock` depends on `product` (a cycle). Official Tryton documentation confirms `product` depends only on `ir` and `res`.
   - `timesheet` is recorded as depending on `project`, while `project` depends on `timesheet` (a cycle). Official Tryton documentation confirms `timesheet` does **not** depend on `project` (`project_invoice`/`project_plan`/`project_revenue` depend on `timesheet`).
   - `currency` is recorded as depending on `company`, whereas `company` depends on `currency` and `party`.
3. **Unverified & Blocked `MOD-ID` Mappings (`MOD-ID-TRYTON-MAPPING.md`):**
   - Out of `MOD-01`..`MOD-20`: **10** are mapped to verified Tryton module families, **6** are inferred, **3** are unverified (`MOD-08` Payroll — no official `hr_payroll` module in core Tryton; `MOD-15` LMS; `MOD-16` Donor/Grant), and **1** is `RESEARCH_ONLY / BLOCKED` (`MOD-09` Healthcare).
   - `MOD-18` maps to base framework (`ir`, `res`), not a separate addon.

### 5.2 Functional Dependency Tiers (Verified at `docs.tryton.org` Documentation Level Only)

- **Layer 0 (Built-in Core):** `ir`, `res`
- **Layer 1 (Foundational Master Data):** `country`, `currency`, `party`, `product`
- **Layer 2 (Organization & Core Accounting/Stock):** `company` (`party`, `currency`), `account` (`company`, `currency`, `party`), `stock` (`company`, `party`, `product`, `currency`), `project`, `timesheet`
- **Layer 3 (Operational & Valuation Extensions):** `account_invoice`, `account_payment`, `account_asset`, `stock_lot`, `account_stock_continental` / `account_stock_anglo_saxon` (`account_stock` family), `sale`, `purchase`, `production`

### 5.3 Unblocking Action Required

`GAP-001` **cannot** be resolved by documentation alone. Exact `tryton.cfg` `[tryton] depends` lists and a cycle-free topological activation order must be extracted programmatically from the pinned **Tryton 8.0 LTS** Python packages (`trytond_*` wheels/sdists from PyPI) once `OQ-007` is approved. Do **not** treat the circular edges in `TRYTON-DEPENDS-EVIDENCE-LOG.md` as valid activation order.

---

## 6. Decision Area 4 — `GAP-009`: Historical `stock_account` Claim Investigation

**Status:** `READY_FOR_PROJECT_OWNER_DECISION`

### 6.1 Investigation Findings

- **Origin in Repository:** `stock_account` was first flagged as `GAP-009 [Task 4.3]` in `planning/module-planning/ACTIVATION-DEPENDENCY-GRAPH.md` (line 230) as a suspected missing dependency.
- **Verification Result:**
  - `planning/module-planning/TRYTON-DEPENDS-EVIDENCE-LOG.md` (§5.1 line 119, §9.3 line 204) explicitly records `stock_account` as **confirmed absent** from official Tryton modules.
  - Official Tryton 8.0/8.2 documentation confirms Tryton uses the **`account_stock`** module family (`account_stock_continental`, `account_stock_anglo_saxon`, `account_stock_landed_cost`, `account_invoice_stock`), not `stock_account` (which is an Odoo/OpenERP naming convention).
  - `planning/module-planning/MOD-ID-TRYTON-MAPPING.md` already maps `MOD-04` (Inventory & Warehouse) to `stock, stock_lot, account_stock` (`EVD-004`).

### 6.2 Recommendation

Formally **close `GAP-009` as refuted/superseded by `account_stock`** and prohibit any reference to `stock_account` in Control DB module seeding or Tryton activation lists.

---

## 7. Decision Area 5 — `OQ-014`: Production `SecretStore` Backend & Credential Rotation

**Status:** `RECOMMENDATION_ONLY` (Final cloud-native selection depends on hosting choice under `ADR-003`)

### 7.1 Mandatory Constraints (Preserved from Phase 6)

- Must implement the existing `SecretStore` interface (`platform/erasyntech_control/secrets.py`), replacing `FileSecretStore` (`file://` is strictly restricted to bootstrap/development per `D-04`).
- Must preserve **`D-09` A1 non-deletion**: failed provisioning retries must **never** delete or overwrite an existing valid tenant database credential secret.
- Must fail closed on missing/unresolvable `ERASYNTECH_TENANT_ADMIN_PASSWORD_REF` (`CFG-02`) and reject inline DSN passwords.
- Must never log or expose plaintext credentials.

### 7.2 Backend Comparison

| Criterion | HashiCorp Vault (`postgresql-database-plugin`) | AWS Secrets Manager |
|---|---|---|
| **Deployment / Portability** | Cloud-agnostic (self-hosted, HCP Vault, any VPS/cloud) | AWS-managed only (vendor lock-in) |
| **PostgreSQL Rotation** | Native `database/roles` & `database/static-roles` (`postgresql-database-plugin`); supports dynamic leases and static-role rotation | Lambda-based rotation (single-user or alternating-users for RDS/Aurora PostgreSQL) |
| **Pricing / Licensing** | Open-source/BSL v1.1 (self-hosted infra cost); OpenBao available as Linux Foundation fork if pure OSS license required | `$0.40` per secret/month + `$0.05` per 10,000 API calls |
| **A1 Non-Deletion Alignment** | Versioned KV v2 / explicit lease revocation control | Versioned `AWSCURRENT`/`AWSPREVIOUS` staging labels |

### 7.3 Recommendation

- Implement a **HashiCorp Vault `SecretStore` adapter** as the primary cloud-agnostic production backend (compatible with Vault or OpenBao), **or** select **AWS Secrets Manager** only if `ADR-003` commits to AWS/RDS hosting.
- Adopt **dual-user / alternating-credential rotation** (90-day cadence for tenant DB roles, 30-day cadence or dynamic short-lived credentials for `ERASYNTECH_TENANT_ADMIN_PASSWORD_REF`) so rotation never breaks active `trytond` connection pools.

---

## 8. Decision Area 6 — `OQ-015`: Failed Provisioning Attempt Retention & Purge Policy

**Status:** `READY_FOR_PROJECT_OWNER_DECISION`

### 8.1 Mandatory Separation of Artifact Classes (`D-09` & `D-10`)

Retention and purge rules must distinguish five separate data classes:
1. **Control DB Attempt Ledger (`tenant_provisioning_attempt`):** Append-only (`D-10`) operational & audit record of provisioning attempts, normalized DB/role names, and non-secret error summaries.
2. **Application & Provisioning Logs:** Structured runtime logs (redacted; zero plaintext secrets).
3. **Security & Admin Audit Events:** Operator identity (`PlatformOperatorPrincipal`), authorization decisions, and privilege-bearing actions.
4. **Database Backups & Point-in-Time Recovery (PITR) Archives:** Tenant and Control DB backups (`OQ-017`).
5. **Inert Secret Artifacts (`D-09` A1):** Valid secret-store entries left intact when a provisioning attempt fails partway through.

### 8.2 Recommended Retention & Purge Policy

| Artifact Class | Recommended Active Retention | Archive / Purge Policy | Governance & Legal Hold |
|---|---|---|---|
| **Attempt Ledger (`tenant_provisioning_attempt`)** | **180 days** active in Control DB (succeeded); **365 days** (failed/abandoned) | After retention window, export to immutable audit archive or purge **only via authorized, audited batch job**; **never** mutate historical rows (`D-10`) | Blocked if tenant/customer is under legal hold or active incident investigation |
| **Security Audit Events** | **1–7 years** (minimum 1 year active, 6 years cold archive, subject to `OQ-018`–`OQ-021`) | Append-only WORM storage; automated expiry after statutory period | Legal hold overrides all expiry |
| **Application Logs** | **30–90 days** hot | Automated TTL rolloff | Redaction verified; no secrets |
| **Orphaned A1 Secret Entries** | Until explicit operator cleanup or tenant decommission | **Never** auto-deleted during retry (`D-09` A1); purged only after confirming no corresponding PostgreSQL role/DB exists and operator signs off decommission | Audited operator action (`PlatformPermission`) |

---

## 9. Decision Area 7 — PostgreSQL 16 / 17 / 18 Compatibility Policy

**Status:** `READY_FOR_PROJECT_OWNER_DECISION`

### 9.1 Authoritative Support & Empirical Verification Status

| PostgreSQL Major Version | Official EOL Date | Repo Empirical Status | Technical Compatibility Notes |
|---|---|---|---|
| **PostgreSQL 16** | November 9, 2028 | **Not tested** | Introduced `createrole_self_grant` and `SET TRUE, INHERIT FALSE` role options used by `PostgresAdminAdapter` |
| **PostgreSQL 17** | November 8, 2029 | **Not tested** | Documented compatible; not executed in CI/local suite |
| **PostgreSQL 18 (18.6)** | **November 14, 2030** | **Empirically verified (`142 passed`)** | Tested on Windows 11 with `psycopg 3.3.9` and non-superuser provisioning role (`TG-01`) |

### 9.2 Recommendation

Approve **PostgreSQL 18.6 as the minimum supported production version** (matching the empirically verified environment and longest 5-year support window through Nov 2030). Do **not** claim PostgreSQL 16 or 17 support in production documentation unless dedicated PG 16/17 CI integration runners are provisioned and pass all tests.

---

## 9A. Decision Area 8 — `OQ-013`: Authentication, MFA & Session Security Strategy

- **Decision ID:** `OQ-013`
- **Exact Question:** What authentication and identity management strategy will be adopted (covering secure login, MFA, OIDC/SSO, password policy, session lifetime, revocation, refresh tokens, brute-force protection, account recovery, admin security, and tenant/company authorization)? *(SRS §10 / `SOFTWARE-REQUIREMENTS-SPECIFICATION.md` line 1489)*
- **Available Alternatives:**
  1. **Staged BFF Session + Tryton Identity (`Recommended`):** Custom BFF issues HttpOnly/Secure/SameSite session cookies backed by Argon2id + server-side `TenantResolver` + scoped Tryton `common.db.login` sessions; TOTP MFA mandatory for `PlatformOperatorPrincipal` and tenant admins in MVP, optional for standard users; OIDC/SSO added in Phase 5/6.
  2. **External IdP Only (OIDC/SAML from Day 1):** Delegate all user/password/MFA management to an external IdP (e.g., Keycloak/Auth0) before Phase 2.
- **Recommended Option:** **Alternative 1 (Staged BFF Session + Tryton Identity)** — separates MVP controls from later enterprise SSO.
  - **MVP Requirements:** Argon2id password hashing; minimum 12-char password policy; HttpOnly/Secure/SameSite=Lax cookies; server-side session store with immediate revocation; short-lived access + rotating refresh tokens (if token-based API clients are enabled); brute-force protection (`429` lockout via `LoginAttempt`); verified email-based account recovery; mandatory MFA for `PlatformOperatorPrincipal` & tenant admins; fail-closed server-side `TenantResolver` + `X-Company-Id` validation.
  - **Post-MVP Enhancements (Phase 5/6+):** Enterprise OIDC/SAML SSO per tenant, SCIM provisioning, tenant-wide mandatory MFA policy toggle.
- **Technical Evidence:** `API-AND-INTEGRATION-ARCHITECTURE-RESEARCH.md` §10.1–10.4; `SECURITY-ARCHITECTURE-RESEARCH.md`; Tryton 8.0+ Argon2id & `LoginAttempt` rate-limiting.
- **Advantages & Disadvantages:** Alt 1 avoids blocking Phase 2 on external IdP provisioning while keeping all credentials out of browser JS; Alt 2 adds early operational overhead.
- **Security Implications:** Prevents client-side token theft (XSS), enforces fail-closed tenant/company binding, and protects privileged operator accounts with MFA.
- **Dependencies:** `ADR-003` (session store placement), Phase 5 BFF implementation.
- **Acceptance Criteria:** Auth integration tests verify HttpOnly cookie issuance, session revocation, `429` brute-force throttling, admin MFA enforcement, and zero cross-tenant session reuse.
- **Project Owner Approval Status:** **`PROPOSED`**

---

## 9B. Decision Area 9 — `OQ-017` & `OQ-018`–`OQ-021`: DR Targets, Rollout, Localization, Residency & Tier Criteria

### `OQ-017` — Backup, Disaster Recovery, RPO & RTO Targets
- **Decision ID:** `OQ-017`
- **Exact Question:** What backup, disaster recovery, RPO, and RTO targets are required? *(SRS line 1493)*
- **Available Alternatives:**
  1. **Tiered DR Baseline (`Recommended`):** Automated daily PostgreSQL base backups + continuous WAL archiving (PITR) for Control DB and Tenant DBs, with Project Owner confirming exact numeric RPO/RTO per tier before production launch.
  2. **Single Uniform DR SLA:** Identical RPO/RTO for all tenants regardless of subscription tier.
- **Recommended Option:** **Alternative 1 (Tiered DR Baseline)** — do **not** invent numeric RPO/RTO commitments without business impact sign-off; Project Owner to confirm numeric targets (e.g., Control DB vs Standard vs Enterprise tenant tiers) prior to Phase 7/8 DR drills.
- **Technical Evidence:** `HIGH-AVAILABILITY-AND-DISASTER-RECOVERY-RESEARCH.md`; `ADR-003-DECISION-READINESS-REVIEW.md` §17; `ADR-002` per-tenant DB isolation enables per-tenant PITR restore.
- **Advantages & Disadvantages:** Matches cost to customer tier; requires automated backup orchestration per tenant DB.
- **Security Implications:** Backups must be encrypted at rest and never expose plaintext `SecretStore` contents.
- **Dependencies:** `ADR-003`, `OQ-015` (backup retention), Phase 7 DR drill.
- **Acceptance Criteria:** Automated backup + restore drill passes in staging within Project Owner-approved RPO/RTO windows.
- **Project Owner Approval Status:** **`PROPOSED`** *(Numeric RPO/RTO inputs pending Project Owner confirmation)*

### `OQ-018`–`OQ-021` — Geographic Rollout, Jurisdiction Rules, Localization & Legal/Residency
- **Decision IDs:** `OQ-018`, `OQ-019`, `OQ-020`, `OQ-021`
- **Exact Questions (Canonical SRS lines 1499–1502):**
  - `OQ-018`: Which countries and regional markets will be supported initially?
  - `OQ-019`: Which country-specific tax, accounting, payroll, and reporting rules are required?
  - `OQ-020`: Which languages, currencies, calendars, and timezone configurations are required?
  - `OQ-021`: Which legal, privacy, security, and industry obligations apply in each target market (including hosting/data residency and deployment regions)?
- **Available Alternatives:**
  1. **Configurable Multi-Region / Multi-Currency Architecture (`Recommended`):** No hardcoded regional tax/compliance rules (`AGENTS.md` §7); initial launch targets **Bangladesh + International baseline** (multi-currency, UTC storage + per-company/user timezone, configurable tax rules), with Project Owner confirming initial launch countries, hosting region(s), data-residency constraints, and enterprise dedicated-tier criteria before Phase 7/8.
  2. **Single-Country Hardcoded Launch:** Violates `AGENTS.md` §7 and `SC-036`.
- **Recommended Option:** **Alternative 1** — keep all tax/compliance rules configurable and obtain explicit Project Owner sign-off on initial launch countries, cloud deployment region(s), data-residency rules, and `ADR-003` enterprise dedicated-tier eligibility criteria.
- **Technical Evidence:** `AGENTS.md` §7; `INDUSTRY-DOMAIN-RESEARCH.md`; `TRYTON-CAPABILITY-RESEARCH.md` §4.8; `ADR-003-DECISION-READINESS-REVIEW.md` §200–202.
- **Advantages & Disadvantages:** Preserves international SaaS portability; defers country-specific statutory tax packs until legal/domain validation is completed.
- **Security Implications:** Data residency (`OQ-021`) directly constrains `ADR-003` hosting region selection and `OQ-014` SecretStore/KMS region placement.
- **Dependencies:** `ADR-003`, `OQ-014`, `OQ-017`.
- **Acceptance Criteria:** Documented localization matrix (`OQ-020`), approved launch region(s), and legal/tax sign-off before enabling regional statutory packs in production.
- **Project Owner Approval Status:** **`PROPOSED`** *(Initial market list, residency/region, and tier criteria pending Project Owner confirmation)*

---

## 10. Cross-Decision Dependency Map

```mermaid
flowchart TD
    OQ007["OQ-007: Tryton 8.0 LTS + Python 3.11+ + PG 18.6"] --> GAP001["GAP-001: Extract & Verify tryton.cfg Depends"]
    OQ007 --> PGCOMPAT["PG-COMPAT: PG 18.6 Minimum Policy"]
    GAP009["GAP-009: Close stock_account -> account_stock"] --> GAP001
    ADR003["ADR-003: App Server Topology (A / B / C)"] --> OQ014["OQ-014: SecretStore Backend (Vault vs AWS SM)"]
    ADR003 --> CAPACITY["200+ Concurrent User Load Test & Pool Sizing"]
    OQ014 --> OQ015["OQ-015: Retention & A1 Secret Decommission Policy"]
    GAP001 --> MILESTONED["Milestone D: Provisioning + Tryton Activation"]
    PGCOMPAT --> MILESTONED
    OQ014 --> MILESTONED
    OQ015 --> MILESTONED
    CAPACITY --> MILESTONED
```

---

## 11. Consolidated Governance & Security Constraints

All decisions in this package must preserve:
- **ADR-001 & ADR-002:** Modular hybrid onboarding; strict Database-per-Customer isolation; server-side tenant resolution (`TenantResolver`); zero cross-tenant data exposure.
- **D-02 – D-10:** Non-superuser `PostgresAdminAdapter`, `erp_prod_` naming with strict 63-byte limit, `file://` dev-only restriction, `D-09` A1 non-deletion of valid secrets on retry, `D-10` append-only attempt ledger.
- **CFG-01 – CFG-04:** Fail-closed environment configuration without hardcoded defaults or inline DSN passwords.
- **TG-02 & TG-03:** `PlatformOperatorPrincipal` RBAC enforcement and `last_verified_at IS NOT NULL` tenant activation verification guard.

---

## 12. Consolidated Risk Register

| Risk ID | Risk Description | Severity | Linked Decision | Mitigation |
|---|---|---|---|---|
| **R-01** | Activating Tryton modules using unverified/circular edges from `TRYTON-DEPENDS-EVIDENCE-LOG.md` | **High** | `GAP-001`, `OQ-007` | Block static seeding; extract exact `tryton.cfg` `depends` from pinned Tryton `8.0` LTS PyPI packages |
| **R-02** | Custom per-tenant Python modules execute in-process with full server privileges in Shared App Server | **Critical** | `ADR-003` | Prohibit unvetted custom modules on shared workers (`GAP-005`); route custom-code tenants to Dedicated tier |
| **R-03** | Tryton `ir.queue` background workers bypass `_check_access` | **High** | `ADR-003` | Enforce explicit tenant DB routing and programmatic permission checks inside all queued jobs |
| **R-04** | Claiming PG 16/17 compatibility without empirical test coverage | **Medium** | `PG-COMPAT` | Pin minimum version to empirically verified **PG 18.6** until PG 16/17 CI runners pass |
| **R-05** | Connection pool exhaustion at 200+ concurrent users (`minconn`/`maxconn` × WSGI workers × tenant DBs) | **High** | `ADR-003` | Complete ADR-003 §5 load testing & connection budgeting before Milestone D production deployment |
| **R-06** | Accidental deletion of active/valid tenant DB credentials during retry or purge | **High** | `OQ-014`, `OQ-015` | Preserve `D-09` A1 non-deletion; require audited decommission workflow for orphaned secrets |

---

## 13. Evidence & Contradiction Audit Log

1. **Contradiction Logged (`TRYTON-DEPENDS-EVIDENCE-LOG.md`):** Existing repo log contains cycles (`product ↔ stock`, `timesheet ↔ project`, `currency ↔ company`) and `commit SHA pending` placeholders for `EVD-001`–`EVD-023`. This package explicitly flags these as unverified and blocks Milestone D module activation ordering until `tryton.cfg` files are inspected from the pinned `8.0` LTS distribution.
2. **External Source Access Constraint:** `code.tryton.org` was bot-protected during Task 2.1; official `docs.tryton.org/8.0`, `tryton.org`, `postgresql.org`, `developer.hashicorp.com`, and `aws.amazon.com` were verified via web search on `2026-12-04`.
3. **No Invented Numbers:** No unverified RPO, RTO, latency, or cloud billing totals are asserted.

---

## 14. Readiness & Decision Status Matrix

| Area | Evidence Tier | Current Status | Blocking Phase 2? |
|---|---|---|---|
| `UI-OPTION-A` Custom Website | Verified (Phase 1 `PASS`) | `APPROVED` | No (Complete) |
| `OQ-007` Version Strategy | Verified (Official EOLs + local runtime) | `PROPOSED` | **Yes** (pins Tryton `8.0 LTS` for `GAP-001`) |
| `ADR-003` App Server Topology (`Topology Option A/B/C`) | Partial (Tryton gaps verified; §5 metrics missing) | `PROPOSED` | **Yes** (for server topology & `OQ-014` cloud fit) |
| `GAP-001` Module Dependencies | Blocked (Repo log has cycles & pending SHAs) | `BLOCKED` | **Yes** (must verify `tryton.cfg` post-`OQ-007`) |
| `GAP-009` `stock_account` Claim | Verified (Confirmed absent; `account_stock` used) | `PROPOSED` | No (ready to close) |
| `OQ-013` Auth & MFA Strategy | Verified (Tryton + BFF research) | `PROPOSED` | No (blocks Phase 5/6 Auth, not Phase 2 install) |
| `OQ-014` SecretStore & Rotation | Verified (Vault/AWS SM specs + D-04/D-09) | `PROPOSED` | No (blocks staging/prod, not local Phase 2) |
| `OQ-015` Retention & Purge | Verified (D-09/D-10 + SRS anchors) | `PROPOSED` | No (policy approval before purge implementation) |
| `PG-COMPAT` PG 16/17/18 Policy | Verified for 18.6; Untested for 16/17 | `PROPOSED` | **Yes** (confirms PG 18.6 baseline) |
| `OQ-017` DR / RPO / RTO | Verified (DR research; numeric targets pending PO) | `PROPOSED` | No (blocks Phase 7/8 DR & Prod) |
| `OQ-018..021` Rollout, Tax, Localization, Residency | Verified (SRS §10 + `AGENTS.md` §7; PO inputs pending) | `PROPOSED` | No (blocks Phase 7/8 Prod launch) |

---

## 15. Milestone D Entry Gate & Pre-Implementation Checklist

Before Milestone D implementation begins, all of the following gates must be satisfied:
- [ ] Project Owner signs **OQ-007** (Tryton `8.0` LTS, Python `3.11+`, PG `18.6`).
- [ ] Project Owner signs **ADR-003** topology choice (Option A/B/C) and defines enterprise tier / residency constraints.
- [ ] Project Owner signs **GAP-009** closure (`stock_account` refuted; `account_stock` confirmed).
- [ ] Project Owner signs **OQ-014** (`SecretStore` backend & rotation cadence) and **OQ-015** (retention windows).
- [ ] Project Owner signs **PG-COMPAT** (`PostgreSQL 18.6` minimum policy).
- [ ] Engineering executes **read-only `tryton.cfg` extraction** from pinned Tryton `8.0` LTS packages to resolve **GAP-001** and produce a verified DAG.
- [ ] Engineering executes **200+ concurrent-user load & pool-sizing benchmark** to satisfy ADR-003 §5.

---

## 16. Exact Project Owner Decision Statements

The Project Owner may approve each decision independently by recording `[APPROVED]` or `[MODIFIED]` next to each statement:

1. **Decision OQ-007:** *"Approve **Tryton 8.0 LTS** (EOL April 2031), **Python 3.11+** (baseline `3.11.9`), and **PostgreSQL 18.6** (EOL Nov 2030) as the official production software baseline."* — **Status:** `PENDING_PROJECT_OWNER_APPROVAL`
2. **Decision ADR-003:** *"Approve **Option C (Hybrid Application Infrastructure)** — starting with a shared WSGI tier for standard tenants without custom Python modules, and dedicated workers/containers for enterprise or custom-module tenants — subject to 200+ user load testing prior to production launch."* — **Status:** `PENDING_PROJECT_OWNER_APPROVAL`
3. **Decision GAP-001:** *"Acknowledge that `TRYTON-DEPENDS-EVIDENCE-LOG.md` contains unverified circular entries; prohibit static dependency seeding from it; authorize `tryton.cfg` dependency extraction from pinned Tryton `8.0` LTS packages immediately following `OQ-007` approval."* — **Status:** `BLOCKED_BY_MISSING_EVIDENCE`
4. **Decision GAP-009:** *"Formally close `GAP-009` as **refuted/superseded**: `stock_account` is not a Tryton module; `MOD-04` uses the official `account_stock` module family."* — **Status:** `PENDING_PROJECT_OWNER_APPROVAL`
5. **Decision OQ-014:** *"Approve **[HashiCorp Vault / AWS Secrets Manager — PO to select one]** as the production `SecretStore` backend with dual-user/alternating rotation, preserving `D-04` (dev-only `file://`), `D-09` A1 non-deletion, and fail-closed `CFG-02` resolution."* — **Status:** `PENDING_PROJECT_OWNER_APPROVAL`
6. **Decision OQ-015:** *"Approve the tiered retention policy separating `tenant_provisioning_attempt` (append-only `D-10`, 180/365-day active window), security audit events, redacted app logs, DB backups, and orphaned A1 secret cleanup (operator-authorized decommission only)."* — **Status:** `PENDING_PROJECT_OWNER_APPROVAL`
7. **Decision PG-COMPAT:** *"Approve **PostgreSQL 18.6 as the minimum supported production database version**, with PG 16/17 excluded from supported claims unless dedicated CI test coverage is added."* — **Status:** `PENDING_PROJECT_OWNER_APPROVAL`

---

## 17. Explicit Non-Claims & Scope Boundaries

- This document is **read-only research and decision preparation**; it does **not** authorize Milestone D implementation.
- No source code, SQL migrations, tests, configuration files, `.venv`, or existing Markdown documents were modified.
- Tryton `trytond` was **not** installed or executed; all Tryton `8.0`/`8.2` facts are documentation-level except where explicitly verified in `platform/` (`142 passed` on PG `18.6`, Python `3.11.9`, `psycopg 3.3.9`).
- PostgreSQL `16` and `17` were **not** runtime-tested in this repository.

---

## 18. Authoritative References & Citations

### Repository Artifacts
- `AGENTS.md`
- `decisions/architecture-decisions/ADR-001-customer-onboarding-model.md`
- `decisions/architecture-decisions/ADR-002-database-per-customer.md`
- `decisions/architecture-decisions/ADR-003-application-server-architecture.md`
- `planning/requirements/SOFTWARE-REQUIREMENTS-SPECIFICATION.md` (v0.2 Frozen)
- `planning/module-planning/MOD-ID-TRYTON-MAPPING.md`
- `planning/module-planning/TRYTON-DEPENDS-EVIDENCE-LOG.md`
- `planning/module-planning/ACTIVATION-DEPENDENCY-GRAPH.md`
- `planning/implementation/MASTER-IMPLEMENTATION-STATUS.md`
- `planning/implementation/PHASE-6-TASK-TENANT-PROVISIONING.md`
- `research/tryton/TRYTON-CAPABILITY-RESEARCH.md`
- `research/architecture/APPLICATION-SERVER-TOPOLOGY-RESEARCH.md`
- `research/architecture/ADR-003-DECISION-READINESS-REVIEW.md`
- `platform/pyproject.toml`

### External Authoritative Sources (Verified 2026-12-04)
- Tryton Releases & Support Lifecycle: `https://www.tryton.org/download` and `https://docs.tryton.org/8.0/server/releases.html` (8.0 LTS April 2026–April 2031; 8.2 Oct 2026–Oct 2027; Python 3.10–3.14; Psycopg 3)
- Tryton Module Documentation (`8.0`): `https://docs.tryton.org/8.0/` (`modules-company`, `modules-product`, `modules-stock`, `modules-account`, `modules-account-stock-continental`, `modules-account-stock-anglo-saxon`, `modules-timesheet`, `modules-project`)
- PostgreSQL Versioning & EOL Policy: `https://www.postgresql.org/support/versioning/` (PG 16: Nov 2028; PG 17: Nov 2029; PG 18: Nov 2030)
- HashiCorp Vault PostgreSQL Secrets Engine: `https://developer.hashicorp.com/vault/docs/secrets/databases/postgresql`
- AWS Secrets Manager Pricing & PostgreSQL Rotation: `https://aws.amazon.com/secrets-manager/pricing/` and `https://docs.aws.amazon.com/secretsmanager/latest/userguide/rotating-secrets.html`
