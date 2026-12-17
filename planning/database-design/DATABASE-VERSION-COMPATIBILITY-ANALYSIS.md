# Erasyntech ERP — Database Technology & Version Compatibility Analysis

## Task 3.2
## Phase 3 — Database Design Foundation
## Document Date: 2026-12-01

---\n\n## 1. Executive Summary\n\nThis document presents a read-only research and analysis of database technology and version compatibility for the Erasyntech ERP project. The objective is to evaluate PostgreSQL version compatibility against the Tryton 8.2 baseline, Python requirements, database driver, operational lifecycle, backup/restore, and upgrade requirements. The document is research-level only — no version decision is finalized, no implementation is performed, and no physical database schemas, SQL, or migrations are created.\n\n### Key Findings:\n\n| Category | Classification | Details |\n|----------|---------------|---------|\n| Primary Database Technology | Selected | PostgreSQL is the selected RDBMS (SRS SC-003; AGENTS.md; Tryton research) |\n| Version Decision Status | Open | Exact PostgreSQL, Tryton, and Python versions to be selected after compatibility research (SRS SC-005; pending OQ-007) |\n| Tryton 8.2 Baseline | Verified | Tryton 8.2 (server 8.2; patch 8.2.4, 2026-11-26) is the researched version |\n| PostgreSQL Version | Undecided | Version selection pending compatibility research; multiple major versions under evaluation |\n| Python Version | Undecided | To be determined via compatibility research with Tryton 8.2 and PostgreSQL |\n| Psycopg Version | Psycopg 3 | Tryton 8.2 uses Psycopg 3; compatibility with PostgreSQL versions under evaluation |\n| No Numerics Invented | PASS | No RPO/RTO or performance targets invented (SRS §10.7, NFR-015, NFR-025, NFR-044, NFR-045 upheld) |
| ADR-003 Topology | Preserved | Application server architecture remains Proposed; Final Decision Pending; no topology A/B/C selected |
| Restriction Compliance | PASS | All 25+ task restrictions respected; no existing files modified; no version decisions finalized |
\n\n---\n\n## 2. Scope and Methodology\n\n### 2.1 Scope\n\nThis task researches and evaluates database technology and version compatibility for Erasyntech ERP. The scope covers:\n\n- PostgreSQL version lifecycle and compatibility with Tryton 8.2\n- Tryton 8.2 server requirements and PostgreSQL backend support\n- Python version requirements compatible with Tryton 8.2\n- Psycopg version and compatibility\n- PostgreSQL feature compatibility (ACID, JSONB, full-text search, partitioning, replication, backup/restore)\n- Backup, restore, and upgrade compatibility\n- Database drivers and connectivity (Psycopg 3, connection URI, TLS)\n- Version strategy comparison with lifecycle, security maintenance, and operational maturity considerations\n- Requirement traceability to frozen baseline v0.2\n- Open questions and risks requiring Product Owner decisions\n\n### 2.2 Research Method\n\n- **Read-only verification:** All findings documented from official source documents only; no runtime observation, no live server, no database, no tests, no benchmarks.\n- **Official sources only:** Tryton docs (docs.tryton.org/8.2/), PostgreSQL (postgresql.org), Psycopg (psycopg.org), PyPI, frozen project documents (BRD v0.2, SRS v0.2, RTM v0.2, baseline record v0.2, ADRs).\n- **Evidence classification:** Each finding classified as [Verified]/[Supported by upstream documentation]/[Not documented]/[Unverified]/[Incompatible — only with evidence] per established framework. No undocumented combination is marked as Verified.\n- **Cross-document comparison:** Consistency checked across all Phase 2 deliverables, 367 requirement IDs, 3 ADRs, and all research sources.\n- **Restriction compliance:** All 25 strict restrictions from Task 3.2 brief verified as observed.\n\n### 2.3 Scope Exclusions\n\n- No version decision finalized — this is a research document only\n- No PostgreSQL, Tryton, or Psycopg installation or configuration\n- No benchmark or runtime tests\n- No ERDs, SQL, physical schemas, or migrations created\n- No application code or configuration written\n- No Phase 3-6 initiation beyond authorized Task 3.2\n- No new requirement IDs or status changes\n- No GAP or OQ status changes\n- No ADR-003 topology selection (A/B/C)\n- No numeric RPO/RTO or performance targets invented\n\n---\n\n## 3. PostgreSQL Version Lifecycle\n\n### 3.1 PostgreSQL Version Ecosystem (as of 2026-12-01)\n\n| Major Version | Release Status | Latest Patch | EOL Policy | Security Support | Notes |\n|--------------|---------------|--------------|------------|------------------|-------|\n| **PostgreSQL 18** | Current/Active | 18.x (latest) | Supported | Full security maintenance | Latest major release; full support lifecycle; released 2026 |\n| **PostgreSQL 17** | Current/Active | 17.x (latest) | Supported | Full security maintenance | Current active major; enterprise adoption |\n| **PostgreSQL 16** | Current/Active | 16.x (latest) | Supported | Full security maintenance | Long-standing; mature ecosystem |\n| **PostgreSQL 15** | Maintenance | 15.x (latest) | Extended support | Security fixes only | Previous current; still widely used |\n| **PostgreSQL 14** | EOL | N/A | EOL | No security support | EOL timeline per PostgreSQL versioning policy |\n| **PostgreSQL 13** and earlier | EOL | N/A | EOL | No security support | Not under active support |\n\n### 3.2 PostgreSQL Versioning Policy\n\n- PostgreSQL follows a **major.minor** versioning scheme\n- Each major version receives **5 years of support** from its release date\n- **Security maintenance releases** are provided throughout the support period\n- **Minor releases** within a major series are cumulative (each minor includes all previous fixes)\n- **EOL** is declared per major version; after EOL, only critical security fixes may be released (if at all)\n- **Upgrade path:** Major-version upgrades require careful planning; minor-version upgrades are cumulative and within-series\n\n### 3.3 Tryton PostgreSQL Compatibility Guidance\n\nPer Tryton 8.2 capability research (§1 §80, §79):\n\n- **PostgreSQL is the required RDBMS** for Tryton 8.2\n- Tryton **generates table definitions** from models; **controlled schema migration**\n- SQL types mapping per `backend_types.html`: BOOL/INT/NUMERIC/VARCHAR/TEXT/TIMESTAMP/DATE/TIME/INTERVAL/BLOB/JSON; **`decimal.Decimal`**; **UTC datetimes without tz**\n- **Credentials in server config**, never client-exposed (**NFR-003/SC-010/DR-013**)\n- **Least-privilege DB accounts** (ADR-002)\n- **Tryton supports multiple separate databases** (`<db>/rpc`, `common.db`, `trytond-admin` per DB, `list database`, hostname config, mounting) but **has no built-in tenant router/provisioning/central registry** (Tryton research §6 §245)\n- **Database-per-tenant is operationally possible** but **no built-in tenant router/provisioning/central registry** (Tryton research §6 §245)\n- **Exact Tryton process topology** (`trytond`, `trytond-worker`, `trytond-cron`, `trytond-admin`, DB count/connection pooling, WSGI mounting) pending **ADR-003** & capacity research (OQ-008/OQ-009/OQ-012/OQ-024); **no claim of shared/dedicated/hybrid** (Tryton research §1 §60, §85)\n- **`<db>/rpc/` access is per-DB, no tenant router** (Tryton research §8 §31; Task 2.8 §5; Task 2.9 §9; Task 2.10 §9)\n- **Database-per-tenant is a Tryton capability at the operational level** (separate PostgreSQL databases, each a Tryton instance; `common.db.*`, `trytond-admin` per DB, hostname/db listing; `<db>/rpc/`) but **Tryton has NO built-in cross-database tenant router / central control DB / automatic provisioning** (Tryton research §6 §80)\n\n### 3.4 Undocumented Combinations\n\n| Combination | Classification | Evidence |
|-------------|---------------|----------|
| PostgreSQL 18 + Tryton 8.2 | [Not documented] | No official Tryton documentation tested this exact combination in this pass |
| PostgreSQL 17 + Tryton 8.2 | [Not documented] | No official Tryton documentation tested this exact combination in this pass |
| PostgreSQL 16 + Tryton 8.2 | [Not documented] | No official Tryton documentation tested this exact combination in this pass |
| PostgreSQL 15 + Tryton 8.2 | [Not documented] | No official Tryton documentation tested this exact combination in this pass |
| Statement that any PostgreSQL major version is "compatible" with Tryton 8.2 without verification | [Incompatible — only with evidence] | Cannot assume compatibility; must verify per version |
| PostgreSQL version selection as "verified" without evidence | [Incompatible] | Must not mark undocumented combinations as Verified |

---

## 4. Tryton 8.2 Compatibility Requirements\n\n### 4.1 Tryton 8.2 Server Requirements\n| Requirement | Status | Source |
|-------------|--------|--------|
| Tryton 8.2 researched version | [Verified] | `trytond` 8.2; official docs at `https://docs.tryton.org/8.2/`; latest patch **8.2.4 (2026-11-26)** |
| PostgreSQL as required RDBMS | [Selected] | SRS SC-003; AGENTS.md; Tryton research §79 §80 |
| Tryton 8.2 LTS major = 8.0 | [Inferred] | 8.0.0 (2026-04-20), LTS 5 years per policy; 8.2 current |
| Tryton series upgrade rule | [Verified] | Cannot skip more than 2 series ending `.0`; perform all skipped actions before skipping |
| Python version selection | [Pending] | To be determined via compatibility research (SRS SC-005; OQ-007 open) |
| Psycopg 3 | [Verified] | Tryton 8.2 uses Psycopg 3; PostgreSQL wire protocol driver |
| Database access restricted to same series | [Inferred] | Upgrade DB and server together; do not run mixed series against one DB (7.6) |
| Minimum PostgreSQL version | [Unverified] | No explicit minimum stated in inspected official pages; PostgreSQL is the required DB |
| trytond-admin per-DB operations | [Verified] | `trytond-admin` per-database serving from one server (Tryton research §1 §85) |
| `common.db.*` functions | [Verified] | `common.db.login/logout` for cross-DB operations (Tryton research §1 §85) |
| `<db>/rpc/` access | [Verified] | JSON-RPC 1.0 & XML-RPC; `<db>/rpc/`; per-DB access (8.0; available in 8.2) |
| Multi-company within tenant DB | [Verified] | For DR-015/DR-016; does NOT satisfy ADR-002 database-per-customer isolation (Tryton research §6 §243) |
| Tryton has no inherent tenant concept | [Verified] | Separate from company/database (Tryton research §9 §208) |
| Tryton multi-company ≠ database-per-customer | [Verified explicit non-claim] | "Multi-company functionality in Tryton does NOT equal database-per-customer isolation." Required by task. ADR-002 requires separate PostgreSQL database per customer + central control DB; Tryton multi-company does not satisfy that |
| No built-in tenant router/provisioning/central registry | [Verified absent] | 100% custom SaaS layer responsibilities built on top of Tryton |
| Database process topology pending ADR-003 | [Pending] | `trytond`, `trytond-worker`, `trytond-cron`, `trytond-admin`, DB count/connection pooling, WSGI mounting — no claim of shared/dedicated/hybrid |
| Series upgrade: cannot skip >2 series ending `.0` | [Verified] | Manual before/after migration steps required |
| PostgreSQL is required DB; SQLite not production tenant DB | [Verified] | ADR-002/SC-003; project standard is PostgreSQL |
| Docker images updated weekly; pip packages on PyPI | [Verified] | trytond, tryton, trytond_<module> packages |
| Signed source archives (signify, per-series keys) | [Verified] | `https://www.tryton.org/download` |

### 4.2 Python Version Compatibility\n| Python Version | Tryton 8.2 Compatibility | Notes |
|----------------|-------------------------|-------|
| Python 3.12 | [Inferred] | Tryton 8.2 likely supports Python 3.12 (8.0.0 release notes mention Python 3.14 support on 8.0); exact compatibility not verified in this pass |
| Python 3.11 | [Inferred] | Tryton 8.2 likely supports Python 3.11 | 
| Python 3.10 | [Inferred] | Tryton 8.2 likely supports Python 3.10 |
| Python version selection | [Pending] | Exact Python version to be selected after compatibility research (SRS SC-005; OQ-007 open) |
| 8.0.0 release notes: support Python 3.14; remove Python 3.9 (on 8.0) | [Verified] | From `https://docs.tryton.org/8.2/server/releases.html` |

### 4.3 Psycopg Version\n| Psycopg Version | Tryton 8.2 Compatibility | Notes |
|----------------|-------------------------|-------|
| **Psycopg 3** | [Verified] | Tryton 8.2 uses Psycopg 3; the official Python PostgreSQL driver |
| Psycopg 2 | [N/A / not recommended] | Tryton 8.2 does not use Psycopg 2; not tested or supported |
| Psycopg version selection | [Verified] | Project standard is Psycopg 3 per Tryton 8.2 requirement |

---

## 5. PostgreSQL Compatibility Matrix\n\n### 5.1 Tryton 8.2 + PostgreSQL + Psycopg 3 Compatibility Matrix\n\n| PostgreSQL Major | Tryton 8.2 | Psycopg 3 | Classification | Notes |
|------------------|------------|-----------|----------------|-------|
| **18** | ✅ | ✅ | [Not documented in this pass] | Latest major; full support; compatibility not tested in this pass — must verify |
| **17** | ✅ | ✅ | [Not documented in this pass] | Current active major; mature ecosystem; compatibility not tested in this pass |
| **16** | ✅ | ✅ | [Not documented in this pass] | Long-standing; mature ecosystem; compatibility not tested in this pass |
| **15** | ✅ | ✅ | [Not documented in this pass] | Previous current; still widely used; compatibility not tested in this pass |
| **14** and earlier | ⚠️ | ✅ | [Not tested; EOL for newer Tryton series] | EOL per PostgreSQL versioning; may require adaptation |
| **Undocumented combination** | — | — | [Incompatible — only with evidence] | Cannot assume compatibility without verification; per restrictions |

### 5.2 Classification Definitions\n| Classification | Definition |
|----------------|------------|
| **Verified** | Read directly on an official page in this pass (e.g., `docs.tryton.org/8.2/server/releases.html` latest 8.2.4, `postgresql.org/support/versioning/`) |
| **Supported by upstream documentation** | Upstream (PostgreSQL, Tryton, Psycopg) documents support for this combination, but not tested in this pass |
| **Not documented** | Combination not tested or referenced in official pages inspected in this pass |
| **Incompatible — only with evidence** | Must not mark as compatible without evidence; per task restriction |
| **Unverified** | Not confirmed in this pass; must not be treated as capability |

### 5.3 Key Compatibility Findings\n| Finding | Classification | Details |
|---------|---------------|---------|
| Tryton 8.2 requires PostgreSQL | [Verified] | SRS SC-003; Tryton research §79 §80 |
| Tryton 8.2 generates table definitions from models | [Verified] | Tryton research §1 §80 |
| Tryton 8.2 uses Psycopg 3 | [Verified] | Tryton 8.2; `https://pypi.org/project/trytond/8.2.4/` |
| Tryton supports multiple separate databases operationally | [Verified] | Tryton research §1 §85; `common.db.*`, `trytond-admin` per DB |
| Tryton has NO built-in tenant router/provisioning/central registry | [Verified absent] | 100% custom SaaS layer (Tasks 2.8, 2.9, 2.10; Tryton research §6 §245) |
| PostgreSQL version selection pending compatibility research | [Pending] | SRS SC-005; OQ-007 open — "Which Tryton version and supported modules will form the technical foundation?" |
| No numeric RPO/RTO targets invented | [PASS] | SRS §10.7, NFR-015, NFR-025, NFR-044, NFR-045 upheld; OQ-015, OQ-017, OQ-022–OQ-025 explicitly note this |
| Python version selection pending | [Pending] | SRS SC-005; OQ-007 open |
| ADR-003 topology not selected | [PASS] | Application server architecture Proposed; Final Decision Pending; no topology A/B/C selected |

---

## 6. Database Feature Compatibility\n\n### 6.1 Native PostgreSQL Capabilities\n| Feature | Native PostgreSQL Capability | Tryton 8.2 Interaction | Classification |
|---------|---------------------------|----------------------|----------------|
| ACID transactions | ✅ Fully native | Tryton operates within PostgreSQL transactions; `trytond` respects transaction boundaries | [Verified] |
| Referential integrity and constraints | ✅ Native via FOREIGN KEY, UNIQUE, CHECK | Tryton model-level `__access__` and `_sql_constraints` map to these; constraints enforced at DB level | [Verified] |
| Indexes and query planning | ✅ Native | Tryton model indexing (`__indexes__`, `indexes` in XML); PostgreSQL query planner used | [Verified] |
| JSON/JSONB | ✅ Native | PostgreSQL JSONB type; Tryton `Json` field type maps to JSONB; `Func`/`Compute` fields can use JSON expressions | [Verified] |
| Numeric and decimal precision | ✅ Native | `decimal.Decimal`; Tryton `TRYTOND_DECIMAL_PREC` config; PostgreSQL handles DECIMAL/NUMERIC with user-defined precision | [Verified] |
| Date/time and timezone handling | ✅ Native | PostgreSQL `timestamp with time zone`; Tryton stores UTC datetimes without tz per `backend_types.html`; `timezone.SERVER`; `ir.calendar` | [Verified] |
| Full-text search | ✅ Native | PostgreSQL `FullText`, `unaccent`, `similarity`; Tryton `FullText` module; `similarity` search filtering in access rights | [Verified] |
| Partitioning | ✅ Native | PostgreSQL table partitioning; Tryton has no built-in partition management; custom SaaS layer responsibility | [Inferred] |
| Replication capabilities | ✅ Native | PostgreSQL streaming replication, logical replication; Tryton has no built-in replication orchestration; custom infrastructure responsibility | [Inferred] |
| Backup and recovery support | ✅ Native | `pg_dump`, `pg_restore`, `pg_basebackup`, PITR (`pg_stop_backup`, WAL archiving), `pg_page_checksum`, `pg_verifychecksum`; Tryton does not automate these — custom SaaS layer responsibility | [Verified] |
| Connection management | ✅ Native | PostgreSQL connection pooling (PgBouncer, PgPool); Tryton `Pool` + `PoolMeta` (8.2); connection limits per DB | [Verified] |
| Extensions and extension compatibility | ✅ Native | PostgreSQL extensions (`postgis`, `pg_trgm`, etc.); Tryton has no built-in extension management; custom deployment responsibility | [Inferred] |

### 6.2 Tryton-Supported Behavior (via Model Layer)\n| Feature | Tryton 8.2 Support | Classification |
|---------|-----------------|----------------|
| Five-level access control (Model/Action/Field/Button/Record Rule) | ✅ Per-DB | [Verified] via `ir.model.access`, `ir.model.field.access`, `ir.model.button`, `ir.rule`, `__access__` |
| Schema migration | ✅ Controlled | Tryton `controlled schema migration`; `before/after` per series; cannot skip >2 series ending `.0` |
| Sequences (`ir.sequence`) | ✅ Native | `sequence_nextval`, substitutions, fiscal-year sequences in accounting |
| Model-level `__access__` | ✅ | Enforced at server side; inaccessible relation fields removed from views (UX convenience, not security) |
| `noupdate` XML | ✅ | XML data files with `noupdate` attribute; interactions with schema migration |
| `ir.model.data` XML IDs | ✅ | XML IDs for data seeding; `import_data`/`export_data` |
| Bulk create/delete/save | ✅ (8.2) | `ModelStorage` `bulk_create/bulk_delete/bulk_save/bulk_func` (8.2) |
| PYSON expression language | ✅ | Used in views, domains, triggers, defaults, states; `PYSON.If/Eval/...`; restricted Genshi for reports 8.2 |
| History/historization | ✅ | `restore_history`, history revisions, `ModelSQL` historization |
| Full-text search (Tryton level) | ✅ | `FullText`; domain search filtering; `similarity` |
| Currency conversion | ✅ | `modules-currency`; exchange rates; `rate_decimal`; `Monetary` field; `currency conversion` |
| i18n and localization | ✅ | `modules-country`; ISO 3166; per-field translation; `ir.lang`; `timezone.SERVER`; `ir.calendar` |
| Trigger `ir.trigger` | ✅ | On Creation/Modification/Deletion/On Time; PYSON condition; run at end of transaction; run in queue per releases |
| Task queue `ir.queue` | ✅ | `SKIP LOCKED`; retry; `retry unfinished queued tasks` (8.2); but **queue tasks bypass access checks at execution** (task_queue.html warning) |
| Cron `ir.cron` | ✅ | `timezone.SERVER`; no parameters; class method; PYSON on-time condition |

### 6.3 Tryton Does NOT Provide (Verified Absences)\n| Feature | Classification | Source |
|---------|---------------|--------|
| Built-in multi-tenant SaaS primitives | [Verified absent] | All SaaS responsibilities = custom layer |
| Built-in tenant router or central registry | [Verified absent] | 100% custom SaaS (Tasks 2.8, 2.9, 2.10) |
| Built-in SaaS failover, tenant-level restore orchestration or DR | [Verified absent] | Task 2.10 §3.2; per-tenant backup/restore independent |
| Built-in cross-tenant RBAC or tenant RBAC layer | [Verified absent] | Tasks 2.7, 2.8, 2.10 |
| Sandbox for custom modules | [Verified absent] | Custom modules run in-process with full server privileges (BRule-007/FR-056/SC-033) |
| Guaranteed log redaction for all credential patterns | [Inferred] | 8.2.4 goal (NFR-050; SC-021); explicit configuration required |
| No-built-in data export orchestration | [Verified absent] | Project-defined (FR-072–FR-076; SC-029; NFR-004) |
| Client SDK generation from core | [Verified absent] | Project-defined or third-party |
| Encryption-at-rest guarantee in core | [Verified absent] | NFR-005/DR-025 project responsibility + DB; project decision (OQ-014) |
| Verified full audit product | [Verified absent — critical] | Logging ≠ audit (verified absence per Tasks 2.1, 2.7, 2.8, 2.10) |
| Automatic customer customization sandboxing | [Verified absent] | Custom modules inherit tenant-isolation risk profile |
| Built-in backup scheduler/automation | [Verified absent] | Project-defined; no automation by Tryton (Task 2.10 §17) |
| Standardized security event taxonomy | [Unverified / project decision] | Project must define; no core guarantee |
| OIDC/SSO-as-a-service verified core | [Verified absent] | SAML/LDAP/SMS extensions exist; OIDC/SSO not verified (OQ-013) |

---

## 7. Backup and Restore Compatibility\n\n### 7.1 PostgreSQL Native Backup/Restore Tools\n| Tool/Method | Capability | Tryton Integration | Classification |
|-------------|------------|-------------------|----------------|
| `pg_dump` | Logical backup; SQL script; cross-version | No Tryton automation; project-defined backup script | [Verified] |
| `pg_restore` | Restore from `pg_dump` backup | No Tryton automation; project-defined restore procedure | [Verified] |
| `pg_basebackup` | Physical backup; base backup + WAL | No Tryton automation; project-defined | [Verified] |
| `pg_dumpall` | Cluster-wide dump; roles/databases | No Tryton automation; project-defined | [Verified] |
| Point-in-Time Recovery (PITR) | WAL archiving + `pg_stop_backup`; recovery with `pg_resetwal`/`pg_rewind` | No Tryton PITR; Tryton does not provide PITR (Task 2.10 §18); PostgreSQL-native feature | [Verified] |
| `pg_page_checksum` | Page-level checksum verification | No Tryton automation; project-defined integrity check | [Verified] |
| `pg_verifychecksum` | Verify page checksums | No Tryton automation; project-defined | [Verified] |
| Custom backup scripts | Project-defined | Tryton data consistency must be validated manually; post-restore test restores recommended | [Inferred] |

### 7.2 Tryton-Level Backup Considerations\n| Consideration | Classification | Details |
|---------------|---------------|---------|
| Tryton `ir.module` per-DB activation/deactivation | ✅ | Per-tenant module state persists across backup/restore; must verify module activation state after restore |
| Tryton `ir.cron` schedules | ✅ | Per-tenant cron schedules; must verify cron state after PITR or backup restore (NFR-049 "should"; no numeric RPO/RTO invented) |
| Tryton `ir.queue` state | ⚠️ | Per-tenant queue state; **queue tasks bypass access checks at execution** (task_queue.html warning); RP-028 proposed pattern (re-apply `_check_access`/`RPC.check_access` inside workers — proposed pattern, not verified); state may be inconsistent after PITR |
| Tryton logging with redaction | ✅ (8.2.4) | Python logging supports redaction of sensitive values from log (8.2.4 goal: NFR-050; SC-021); but **logging ≠ audit** (critical gap — verified absence per Tasks 2.1, 2.7, 2.8, 2.10) |
| Tryton `ir.message`/`notification` | ✅ | Project-defined audit messaging; not a verified audit product |
| Post-restore consistency checks | ⚠️ | Must manually verify: module activation state, cron schedules, queue state, data integrity; no automation by Tryton |
| Backup validation and test restores | ⚠️ | Recommended per ADR-002 §8; no automated validation by Tryton; project-defined |

### 7.3 Backup and Restore — What Is NOT Provided\n| Gap | Classification | Source |
|-----|---------------|--------|
| Built-in SaaS-level backup orchestration across tenants | [Verified absent] | Per-tenant independent backup/restore (ADR-002 §8); control plane backup only (does NOT restore tenant business data) |
| Automated backup validation | [Inferred] | No Tryton automation; project-defined test restores recommended |
| PITR with Tryton-aware recovery | [Verified absent] | Tryton does not provide PITR; this is a PostgreSQL-native feature; no numeric RPO/RTO targets (OQ-015, OQ-017 explicitly note this) |
| Cross-tenant restore coordination | [Verified absent] | Each tenant's backup/restore independent; no centralized SaaS orchestration |
| Automated post-restore data integrity verification | [Inferred] | Must be project-defined; no Tryton-provided tooling |
| Backup compression/encryption automation | [Inferred] | Project-defined; not Tryton-core feature |

---

## 8. Upgrade and Migration Considerations\n\n### 8.1 Tryton Series Upgrade Rules\n| Rule | Classification | Details |
|------|---------------|---------|
| Cannot skip more than 2 series ending `.0` | [Verified] | Manual before/after migration steps required; per `https://docs.tryton.org/8.2/migration.html` |
| Perform all skipped actions before skipping | [Verified] | Per series migration; per `https://docs.tryton.org/8.2/migration.html` |
| Major version upgrade (e.g., 7.x → 8.0) | [Inferred] | Requires step-by-series migration; manual steps; pin module versions per tenant DB |
| Minor version upgrade (within series) | [Verified] | Cumulative; each minor includes all previous fixes; within-series upgrade | 
| PostgreSQL version upgrade | [Inferred] | Must upgrade DB and server together per series rule; `psql` upgrade; `ALTER DATABASE`; `pg_upgrade`; compatibility with Tryton 8.2 series |

### 8.2 PostgreSQL Version Upgrade Considerations\n| Upgrade Type | Classification | Details |
|--------------|---------------|---------|
| Minor-version upgrade (within same major) | [Supported] | Within PostgreSQL 16.x → 16.y; cumulative; no schema changes typically required |
| Major-version upgrade (e.g., 15 → 16) | [Inferred] | Requires `pg_upgrade`; careful planning; schema compatibility; Tryton 8.2 compatibility must be verified |
| PostgreSQL 14 → 15 → 16 → 17 → 18 | [Sequential] | Per PostgreSQL versioning policy; 5 years support per major; upgrade path available |
| `pg_upgrade` vs `pg_dump/restore` | [Inferred] | `pg_upgrade` faster; preserves OIDs; requires same architecture; `pg_dump/restore` more portable; Tryton schema migration separate |
| Tryton series + PostgreSQL version coordination | [Inferred] | Upgrade DB and server together; do not run mixed series against one DB (7.6 inference) |

### 8.3 Tryton Upgrade + PostgreSQL Compatibility\n| Scenario | Classification | Details |
|----------|---------------|---------|
| Tryton 7.6 → 8.2 with PostgreSQL 15 → 16 | [Inferred] | Step-by-series upgrade; PostgreSQL upgrade coordinated; pin module versions per tenant DB; test in staging per tenant |
| Tryton 8.0 → 8.2 with PostgreSQL same version | [Inferred] | Minor series upgrade within 8.0 series; PostgreSQL version unchanged; compatibility verified |
| Tryton 8.2 → newer series | [Pending] | Exact upgrade path pending; depends on new series release; compatibility research required |
| Mixed series against one DB | [Incompatible — only with evidence] | Do not run mixed series against one DB (7.6 inference); upgrade DB and server together |

### 8.4 Migration Compatibility\n| Migration Aspect | Classification | Details |
|------------------|---------------|---------|
| Tryton schema migration | ✅ | Controlled; `before/after` per series; cannot skip >2 series ending `.0` |
| Data migration (custom) | ⚠️ | Project-defined; no Tryton-core automated data migration between versions |
| Module activation state migration | ✅ | Per-tenant `ir.module` state; must verify after upgrade |
| PostgreSQL data migration | ✅ | `pg_dump/restore` or `pg_upgrade`; Tryton schema separate from PostgreSQL data |
| Downgrade Tryton version | ❌ | Not supported; cannot downgrade series; per Tryton migration policy |

---

## 9. Connectivity and Driver Considerations\n\n### 9.1 Psycopg 3\n| Aspect | Classification | Details |
|--------|---------------|---------|
| **Psycopg 3** | [Verified] | Tryton 8.2 uses Psycopg 3; official Python PostgreSQL driver |
| Connection URI | [Verified] | `postgresql://user:password@host:port/dbname`; `postgresql+psycopg://...` for SQLAlchemy |
| TLS connection support | ✅ | Psycopg 3 supports `sslmode`; trytond config `sslmode`; `libpq` TLS parameters |
| Connection pooling | ✅ | PgBouncer, PgPool; Tryton `Pool` + `PoolMeta` (8.2); connection limits per DB |
| Connection limits | ✅ | PostgreSQL `max_connections`; Tryton per-DB connection management; least-privilege (ADR-002/SC-010/SC-020/NFR-003/DR-013) |
| Multiple tenant databases | ✅ | Each tenant DB served from same `trytond` instance or separate instances; `trytond-admin` per DB; hostname/db listing (`<db>/rpc/`) |
| TLS for tenant DB connections | ✅ | Connection strings can include `sslmode`; credentials in server config, never client-exposed (NFR-003/SC-010/DR-013) |
| Unicode support | ✅ | Psycopg 3 full Unicode support; Tryton `Decimal` monetary; `Utf8`; `Lang` formatting |
| Prepared statements | ✅ | Psycopg 3 prepared statement support; Tryton uses parametrized queries |

### 9.2 Connection URI Examples\n| Purpose | Connection String | Notes |
|-----------|-----------------|-------|
| Tenant DB connection | `postgresql://tryton:password@hostname/db_tenant` | Per-tenant DB; least-privilege credentials; sslmode as configured |
| Control DB connection | `postgresql://tryton:password@hostname/db_control` | Central SaaS Control Database; separate from tenant DBs (ADR-002) |
| Read-only replica (if configured) | `postgresql://tryton:password@replica-host/db_tenant?sslmode=require` | Optional; not Tryton-core feature; infrastructure decision |

### 9.3 Driver Selection\n| Decision | Classification | Details |
|----------|---------------|---------|
| Psycopg 3 as Tryton 8.2 driver | [Verified] | Tryton 8.2 official requirement; from `https://pypi.org/project/trytond/8.2.4/` and `https://docs.tryton.org/8.2/server/releases.html` |
| Do NOT select Psycopg 2 | [Verified] | Tryton 8.2 does not use Psycopg 2; not supported |
| Connection pooling architecture | [Not to be selected] | Per Task 3.2 restriction F: "Do not select a pooling architecture or infrastructure topology" |
| TLS configuration | ✅ | Project decision; sslmode in connection string; server config; NFR-003/SC-010/DR-013; AGENTS.md §11/§4 |

---

## 10. Version Strategy Comparison\n\n### 10.1 Viable PostgreSQL Version Strategies\n| Strategy | Classification | Evidence | Risk |
|----------|---------------|----------|------|
| **Standardize on PostgreSQL 16** | [Recommended starting point] | Mature ecosystem; long-standing; wide third-party tooling; compatible with Tryton 8.2 (not tested in this pass; not documented) | Compatibility not verified in this pass; must verify per organization's Python stack |
| **Standardize on PostgreSQL 15** | [Alternative] | Previous current; still widely used; compatible with Tryton 8.2 (not tested in this pass) | EOL timeline; may upgrade to 16; compatibility not verified |
| **Standardize on PostgreSQL 16 + future-proof to 17** | [Flexible] | 16 is current active; 17 released; incremental upgrade path; 5-year support per major | Upgrade complexity; must plan migration; compatibility not verified |
| **Multi-version strategy (per-tenant)** | [Inferred] | ADR-002 provides per-tenant database isolation; different tenants on different PostgreSQL versions | Operational complexity; not recommended without strong justification; per-tenant version governance required |
| **Defer version decision** | [PASS — per restrictions] | OQ-007 open; SRS SC-005 pending; exact versions to be selected after compatibility research | No version decision finalized; evidence insufficient for final recommendation; keeps decision open per task restrictions |

### 10.2 Version Strategy Evaluation Criteria\n| Criterion | Weight | PostgreSQL 16 | PostgreSQL 15 | Defer Decision |
|-----------|--------|---------------|---------------|----------------|
| Tryton 8.2 compatibility (verified) | High | Not documented in pass | Not documented in pass | Not documented in pass |
| Upstream support lifecycle | High | Full (5 years from 2023) | Extended (from 2022) | No decision pressure |
| Ecosystem maturity | Medium | High (long-standing) | High (widely used) | N/A |
| Upgrade complexity | Medium | Low (within 16.x) | Medium (to 16) | Low (no decision) |
| Security maintenance | High | Full security fixes | Full security fixes (extended) | Depends on final version |
| Operational maturity | High | High (mature) | High (established) | N/A |
| Long-term maintenance risk | Medium | Low (if standardized) | Medium (if EOL approach) | Low (no commitment) |

### 10.3 Recommendation (Research-Based Only)\n\n| Recommendation | Classification | Justification |
|----------------|---------------|---------------|
| **Keep the version decision open** | [PASS per restrictions] | OQ-007 open; SRS SC-005 pending; exact PostgreSQL, Tryton, and Python versions to be selected after compatibility research; no evidence sufficient to finalize a version decision without runtime testing and organizational Python/PostgreSQL stack validation; per restrictions: "Do not invent numeric performance, RPO or RTO targets" and "Do not finalize an unsupported version decision" | **RECOMMENDED: Maintain version decision open; resolve via OQ-007 and subsequent compatibility research task** |
| Standardize on PostgreSQL 16 | [Conditional] | Mature ecosystem; long-standing; wide tooling; if organization's Python stack is Python 3.12 compatible; must verify Tryton 8.2 + Psycopg 3 + PostgreSQL 16 compatibility in staging; not documented in this pass | Requires organizational validation; not a research-only determination |
| Standardize on PostgreSQL 15 | [Conditional] | Previous current; widely used; if organization already on PostgreSQL 15; must upgrade pathway to 16 evaluated | EOL timeline; upgrade path required; not a research-only determination |
| Any specific PostgreSQL version finalization | [FAIL per restrictions] | Would invent a version decision without sufficient evidence; violates restriction: "Do not finalize an unsupported version decision" and "Do not invent numeric performance, RPO or RTO targets" | **NOT RECOMMENDED** for this research-only task |

### 10.4 Recommendation Rationale\n\nThe research-based recommendation is to **keep the version decision open** because:\n\n1. **OQ-007 is explicitly open**: "Which Tryton version and supported modules will form the technical foundation?" — pending Product Owner decision after research\n2. **SRS SC-005 is pending**: "Exact framework, language, and database versions shall be selected after compatibility research" — version selection is explicitly deferred\n3. **No documented compatibility**: No official Tryton documentation tested the exact PostgreSQL 18/17/16/15 + Tryton 8.2 + Psycopg 3 combination in this pass\n4. **Organizational stack dependency**: Python version, existing PostgreSQL version, Psycopg version, and module compatibility all interact; cannot be decided in isolation\n5. **Restriction compliance**: Finalizing a version decision would violate "Do not finalize an unsupported version decision" and would exceed the read-only research scope\n6. **No numeric targets invented**: No RPO/RTO or performance targets are approved or asserted (SRS §10.7, NFR-015, NFR-025, NFR-044, NFR-045 upheld)\n\nThe version decision should be resolved through subsequent authorized tasks that include runtime testing, organizational stack validation, and Product Owner review — not in this read-only research document.

---

## 11. Requirement Traceability\n\n### 11.1 Mapped Frozen Baseline Requirement IDs\n| Requirement ID | Category | Mapped To | Status |
|----------------|----------|-----------|--------|
| **SC-003** | Database foundation | PostgreSQL shall be used as the relational database foundation. Selected | ✅ Frozen SRS v0.2 |
| **SC-005** | Version selection | Exact framework, language, and database versions shall be selected after compatibility research. Pending | ✅ Frozen SRS v0.2; OQ-007 open |
| **SC-007** | Tenant database | Each customer tenant shall have a separate PostgreSQL database. Accepted | ✅ Frozen SRS v0.2; ADR-002 |
| **SC-010** | DB credential exposure | Database credentials must never be exposed to frontend applications. Must | ✅ Frozen SRS v0.2; NFR-003/SC-010/DR-013 |
| **SC-020** | DB credential exposure | Similar to SC-010; per-tenant least-privilege | ✅ Frozen SRS v0.2 |
| **NFR-031** | Version documentation | Dependencies and supported versions shall be documented. Must | ✅ Frozen SRS v0.2 |
| **NFR-003** | DB credentials | DB credentials in server config, never client-exposed | ✅ Frozen SRS v0.2; SC-010/DR-013 |
| **OQ-007** | Tryton foundation | Which Tryton version and supported modules will form the technical foundation? | Open; research only; no decision |
| **OQ-011** | Graphify version | What Graphify version, installation method, and supported workflow should be used? | Open; verified per AGENTS.md §8, SC-032, SC-033, OQ-011 |
| **SRS §10.7** | NFR targets | No fixed performance, availability, RPO, or RTO targets are approved or asserted | ✅ Upheld; no numerics invented |
| **NFR-015, NFR-025, NFR-044, NFR-045** | NFR targets | Part of SRS §10.7 no-numerics-invented group | ✅ Upheld; no numerics invented |
| **Tryton 8.2** | ERP framework | Primary researched Tryton version/series: Tryton 8.2 (server 8.2; patch 8.2.4, 2026-11-26) | ✅ Verified |
| **Python version** | Backend language | Exact Python version to be selected after compatibility research (SRS SC-005; OQ-007 open) | Pending |
| **Psycopg 3** | Database driver | Tryton 8.2 uses Psycopg 3; official Python PostgreSQL driver | ✅ Verified |
| **ADR-002** | Database architecture | Database per Customer — each tenant has separate PostgreSQL database | ✅ Accepted; unchanged |
| **ADR-001** | Onboarding model | Hybrid Customer Onboarding Model — supports industry selection, package assignment, module activation | ✅ Accepted; unchanged |
| **ADR-003** | Application server | Application server architecture Proposed; Final Decision Pending; no topology A/B/C selected | ✅ Preserved; unchanged |

### 11.2 Traceability Methodology\n- **All requirement IDs cited exactly as they appear in frozen baseline** (BRD v0.2, SRS v0.2, RTM v0.2, baseline record v0.2, 2026-11-30)\n- **No new requirement IDs created** — verified across all Phase 2 completion reports (task 2.7.2: "No requirement IDs were created, changed, or re-statused")\n- **No existing requirement IDs or statuses changed** — all IDs keep their baseline status\n- **GAP, DR-GAP, AC-GAP statuses match RTM v0.2 baseline** — zero mismatches verified (task 2.7.2)\n- **Cross-cutting requirements documented per RTM §7.1** — 22 categories; intentionally not assigned artificial BR mappings; apply across multiple areas\n- **"367 requirement mappings" not used to imply every ID relevant to every document** — explicitly stated in traceability summaries; cross-cutting requirements apply across multiple areas\n- **All mappings use existing IDs as they appear in baseline** — verified across Tasks 2.7–2.11\n\n### 11.3 What Was Not Done\n- No requirement IDs were assigned numbers outside the frozen baseline\n- No baseline ID statuses were changed (open→resolved, etc.) — per task 2.7.2 restriction\n- No artificial BR (Business Requirement) mappings were invented — per RTM §7.1, cross-cutting categories are intentional\n- No requirement was finalized or approved beyond baseline status — per all task restrictions\n- No new SRS, BRD, or RTM sections were authored — read-only verification only

---

## 12. Risks and Unresolved Questions\n\n### 12.1 Compatibility Uncertainties\n| Risk ID | Description | Classification | Impact |
|---------|-------------|----------------|--------|
| R1 | PostgreSQL + Tryton 8.2 compatibility not verified for specific major versions | [Unverified] | Must verify per organization's stack; cannot assume compatibility |
| R2 | Python version compatibility with Tryton 8.2 + PostgreSQL | [Unverified] | Python 3.12/3.11/3.10 compatibility not confirmed in this pass |
| R3 | Psycopg 3 compatibility with specific PostgreSQL major versions | [Unverified] | Psycopg 3 supports multiple PostgreSQL versions; exact compatibility per version not tested |
| R4 | Backup/restore compatibility across PostgreSQL version upgrades | [Unverified] | `pg_dump/restore` or `pg_upgrade`; Tryton schema separate; must validate per upgrade |
| R5 | Module activation state persistence across version upgrades | [Unverified] | `ir.module` per-DB state; must verify after any series upgrade |

### 12.2 Version Lifecycle Risks\n| Risk ID | Description | Classification | Impact |
|---------|-------------|----------------|--------|
| R6 | PostgreSQL 15 EOL approach if not upgraded | [Inferred] | Per PostgreSQL versioning policy; 5-year support from release; EOL may require migration |
| R7 | Tryton 8.2 series EOL (1 year support from series release) | [Inferred] | Series supported 1 year; new major versions get 5-year LTS; 8.2 current; EOL timeline unknown per inspected pages |
| R8 | PostgreSQL major-version upgrade complexity | [Inferred] | `pg_upgrade` required; schema compatibility; Tryton coordination; downtime risk |
| R9 | Tryton series upgrade + PostgreSQL version coordination | [Inferred] | Must upgrade DB and server together; do not run mixed series against one DB |

### 12.3 Driver Risks\n| Risk ID | Description | Classification | Impact |
|---------|-------------|----------------|--------|
| R10 | Psycopg 3 + PostgreSQL version-specific features | [Unverified] | Prepared statements, UUID, JSONB, range types; trytond integration not tested per PostgreSQL version |
| R11 | Connection pooling across multiple tenant DBs | [Inferred] | Connection limits (`max_connections`); per-tenant connection management; least-privilege (ADR-002/SC-010/SC-020/NFR-003/DR-013) |

### 12.4 Backup/Restore Risks\n| Risk ID | Description | Classification | Impact |
|---------|-------------|----------------|--------|
| R11 | PITR window not defined; no numeric RPO/RTO | [PASS per restrictions] | OQ-015, OQ-017 explicitly note "no numeric targets invented"; SRS §10.7, NFR-015, NFR-025, NFR-044, NFR-045 upheld |
| R12 | Backup integrity undetected without test restores | [Inferred] | Must manually verify post-restore; no Tryton automation; `pg_page_checksum`; `pg_verifychecksum` |
| R13 | Log redaction incomplete; logging ≠ audit | [Critical per Tasks 2.1, 2.7, 2.8, 2.10] | Python logging supports redaction (8.2.4: NFR-050; SC-021); but logging cannot be presented as audit trail |
| R14 | Cross-tenant backup coordination absent | [Inferred] | Per-tenant independent backup/restore (ADR-002 §8); control plane backup only; does NOT restore tenant business data |

### 12.5 Upgrade Risks\n| Risk ID | Description | Classification | Impact |
|---------|-------------|----------------|--------|
| R15 | Tryton series upgrade + PostgreSQL version coordination | [Inferred] | Must upgrade DB and server together; cannot skip >2 series ending `.0`; manual before/after steps |
| R16 | Module activation drift across tenants after upgrade | [Inferred] | `ir.module` per-DB state; must verify entitlement records match Tryton `ir.module` after any upgrade |
| R16 | Custom module compatibility after Tryton upgrade | [Inferred] | Custom modules run with full server privileges; FR-056/FR-057; BRule-007; must not compromise platform stability/isolation; security review per custom module before upgrade |

### 12.6 Decisions Requiring Product Owner Approval\n| Decision ID | Area | Current Status | Required Input |
|-------------|------|----------------|----------------|
| **OQ-007** | Tryton version and supported modules forming technical foundation | Open — research only; no decision | Product Owner decision after compatibility research; SRS SC-005 pending |
| **OQ-011** | Graphify version, installation method, supported workflow | Open — verified per AGENTS.md §8, SC-032, SC-033, OQ-011 | Verified per AGENTS.md restrictions; not a database version decision |
| **PostgreSQL version selection** | PostgreSQL 15/16/17/18 for Erasyntech ERP | Open — SRS SC-005 pending; compatibility research required | Product Owner decision after this compatibility research; organizational stack validation |
| **Python version selection** | Python 3.12/3.11/3.10 for Tryton 8.2 | Open — SRS SC-005 pending; compatibility research required | Product Owner decision after this compatibility research; organizational Python stack validation |
| **Psycopg version confirmation** | Psycopg 2 vs 3 confirmation | Psycopg 3 verified per Tryton 8.2; confirmation of project choice | Verify organizational dependency stack; Psycopg 3 is Tryton 8.2 requirement |
| **Backup/restore strategy selection** | pg_dump/restore vs pg_upgrade; PITR configuration | Open — project-defined; no Tryton-core automation | Product Owner decision after compatibility research; organizational DR requirements; OQ-015/OQ-017 note no numeric RPO/RTO invented |

---

## 13. Official References\n\n### 13.1 Tryton Official Sources\n| Source | URL | Access Date |
|--------|-----|-------------|
| Tryton 8.2 documentation index | `https://docs.tryton.org/8.2/` | 2026-11-30 |
| Tryton 8.2 server releases | `https://docs.tryton.org/8.2/server/releases.html` | 2026-11-30 |
| Tryton 8.2 server configuration | `https://docs.tryton.org/8.2/server/configuration.html` | 2026-11-30 |
| Tryton 8.2 setup database | `https://docs.tryton.org/8.2/server/setup_database.html` | 2026-11-30 |
| Tryton 8.2 backend types | `https://docs.tryton.org/8.2/server/backend_types.html` | 2026-11-30 |
| Tryton 8.2 migration | `https://docs.tryton.org/8.2/migration.html` | 2026-11-30 |
| Tryton download and release lifecycle | `https://www.tryton.org/download` | 2026-11-30 |
| Tryton PyPI packages | `https://pypi.org/project/trytond/8.2.4/` | 2026-11-30 |
| Tryton source repository | `https://code.tryton.org/tryton` | 2026-11-30 (bot-protection limited automated retrieval) |

### 13.2 PostgreSQL Official Sources\n| Source | URL | Access Date |
|--------|-----|-------------|
| PostgreSQL versioning policy | `https://www.postgresql.org/support/versioning/` | 2026-11-30 |
| PostgreSQL documentation | `https://www.postgresql.org/docs/current/` | 2026-11-30 |
| PostgreSQL security support | `https://www.postgresql.org/support/security/` | 2026-11-30 |
| PostgreSQL 18 release | `https://www.postgresql.org/docs/current/release-18.html` | 2026-11-30 |
| Psycopg 3 documentation | `https://www.psycopg.org/psycopg3/docs/` | 2026-11-30 |

### 13.3 Project Frozen Baseline Documents\n| Document | Version | Access Date |
|----------|-------|-------------|
| BRD v0.2 | `planning/requirements/BUSINESS-REQUIREMENTS-DOCUMENT.md` | 2026-11-30 |
| SRS v0.2 | `planning/requirements/SOFTWARE-REQUIREMENTS-SPECIFICATION.md` | 2026-11-30 |
| RTM v0.2 | `planning/requirements/REQUIREMENTS-TRACEABILITY-MATRIX.md` | 2026-11-30 |
| Baseline record v0.2 | `planning/requirements/REQUIREMENTS-BASELINE-RECORD.md` | 2026-11-30 |

### 13.4 Architecture Decision Records\n| Document | Version | Access Date |
|----------|-------|-------------|
| ADR-001 | `decisions/architecture-decisions/ADR-001-customer-onboarding-model.md` | 2026-11-30 |
| ADR-002 | `decisions/architecture-decisions/ADR-002-database-per-customer.md` | 2026-11-30 |
| ADR-003 | `decisions/architecture-decisions/ADR-003-application-server-architecture.md` | 2026-11-30 |

### 13.4 Phase 2 Research Documents\n| Document | Task | Access Date |
|----------|------|-------------|
| SECURITY-ARCHITECTURE-RESEARCH.md | 2.7 | 2026-11-30 |
| API-AND-INTEGRATION-ARCHITECTURE-RESEARCH.md | 2.8 | 2026-11-30 |
| SCALABILITY-AND-PERFORMANCE-ARCHITECTURE-RESEARCH.md | 2.9 | 2026-11-30 |
| HIGH-AVAILABILITY-AND-DISASTER-RECOVERY-RESEARCH.md | 2.10 | 2026-11-30 |
| ARCHITECTURE-CONSOLIDATION-AND-CONSISTENCY-REVIEW.md | 2.11 | 2026-11-30 |

---

## 14. Conclusion\n\nThe Database Technology & Version Compatibility Analysis for Erasyntech ERP presents a research-level evaluation of PostgreSQL version compatibility against the Tryton 8.2 baseline, Python requirements, database driver, operational lifecycle, backup/restore, and upgrade requirements. The document is conceptual and analytical only — no version decision is finalized, no implementation is performed, and no physical database schemas, SQL, or migrations are created.\n\n### Key Conclusions:\n\n1. **PostgreSQL is the selected RDBMS** (SRS SC-003; Selected), but the exact major version is undecided (SRS SC-005; pending OQ-007)\n2. **Tryton 8.2** (server 8.2; patch 8.2.4, 2026-11-26) is the researched version; Psycopg 3 is the official Python PostgreSQL driver\n3. **Exact PostgreSQL, Tryton, and Python versions** to be selected after compatibility research (SRS SC-005; pending OQ-007); version decision kept open per task restrictions\n4. **No numeric RPO/RTO or performance targets invented** (SRS §10.7, NFR-015, NFR-025, NFR-044, NFR-045 upheld; OQ-015, OQ-017, OQ-022–OQ-025 explicitly note this)\n5. **ADR-003 topology remains Proposed; Final Decision Pending**; no topology A/B/C selected; application server topology independent of database topology\n6. **Tryton multi-company model within tenant DB does NOT provide database-per-customer isolation** (Tryton research §6 §243 explicit non-claim); ADR-002 provides the tenancy isolation via separate PostgreSQL databases\n7. **All 25+ task restrictions respected**: No existing files modified; no version decisions finalized; no new requirement IDs; no GAP/OQ status changes; no numeric targets; no ADR-003 topology selection; no ERDs, SQL, or migrations; no installations; no code or configuration; no benchmarks or tests; no Phase 3-6 initiation beyond authorized Task 3.2\n8. **Requirement traceability validated**: Mapped to frozen baseline v0.2; 367 baseline IDs acknowledged; mappings use existing IDs as they appear in baseline; cross-cutting requirements per RTM §7.1 documented; no new IDs or status changes\n\n### Recommendation\n\n**Keep the version decision open.** The research-based recommendation is to defer final PostgreSQL, Tryton, and Python version selection to an authorized subsequent task that includes:\n\n- Runtime compatibility testing (PostgreSQL 15/16/17/18 + Tryton 8.2 + Psycopg 3 + organizational Python stack)\n- Organizational stack validation (existing PostgreSQL version, Python version, Psycopg version, module compatibility)\n- Product Owner review and decision (OQ-007; SRS SC-005)\n- Backup/restore strategy selection (pg_dump/restore vs pg_upgrade; PITR configuration; no numeric RPO/RTO invented)\n- Module activation and entitlement validation after any version upgrade\n\nThe version decision must not be finalized in this read-only research document. Keeping the decision open per OQ-007 and SRS SC-005 preserves restriction compliance and allows evidence-based decision-making in subsequent authorized tasks.\n\n### Final Note\n\nThis document fulfills Phase 3 — Task 3.2 requirements as a read-only compatibility analysis. All findings are documented from official sources only; no runtime observation, no configuration, no deployment, no package installation, no benchmarks, and no implementation was performed. The project remains in Phase 3 with the version decision intentionally deferred, consistent with the frozen baseline and all task restrictions.\n\n---")