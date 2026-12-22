# Application Server Topology Research

**Erasyntech ERP — Phase 2 — Task 2.4**
**Question under research:** Shared application server vs Dedicated application server per tenant vs Hybrid application server (shared + dedicated options)
**Relationship to ADR-003:** This document is **research and comparison only**. It does **not** modify `decisions/architecture-decisions/ADR-003-application-server-architecture.md`. **ADR-003 remains `Status: Proposed`; Final Decision remains `Pending`. No architecture is selected or approved here.**
**Research snapshot date:** 2026-11-30

---

## 0. Scope, compliance statement, evidence standard, and inputs

### 0.1 Hard restrictions honored

- **Research and comparison only.** No selection, no approval, no recommendation to adopt; §15 gives a *discussion* recommendation only, **not** a decision.
- **Do not modify ADR-003.** ADR-003 content is reproduced/referenced read-only; nothing is appended to it; its `Status: Proposed`, `Final Decision: Pending`, options, evaluation criteria, and §5 "Required Research" are preserved.
- **Do not modify frozen requirements or other existing files.** No change to `AGENTS.md`, `README.md`, `planning/**` (BRD v0.2, SRS v0.2, RTM v0.2, baseline record, vision, archived backup), `research/**`, `decisions/**`, `scripts/**`, `docs/**`, `platform/**`, `tryton-modules/**`, `graphify-out/**`, `CLAUDE.md`. The requirements baseline remains **Version 0.2 Frozen Draft Baseline; Formal Product Owner Approval: Pending**; ADR-001/ADR-002 remain **Accepted**; ADR-003 **Proposed**; **no requirement, ID, priority, mapping, gap status, acceptance criterion, or ADR is added, removed, re-statused, or changed** (`SRS §11.2.4`, `SRS §13.4`, `RTM §7`, baseline §4).
- **Do not design the database.** No schema, no tables, no keys, no tenant data model. References to ADR-002/`DR-*` are *restatements*, not design. Nothing here modifies **ADR-002 Database per Customer**.
- **No new requirements or IDs.** All `BR-*`, `BO-*`, `FR-*`, `NFR-*`, `DR-*`, `RP-*`, `AC-*`, `SC-*`, `OQ-*`, `GAP-*`, `BRule-*`, `ADR-*` cited are **existing** identifiers from the frozen baseline. Nothing is a new requirement.
- **Do not start implementation or install anything.** No Tryton install, no PostgreSQL install, no package install, no scaffolding, no prototype, no environment changes. Nothing is run against a live system.
- **Do not run Graphify.** Graphify is not installed, not invoked; `graphify-out/` untouched. The read-only Task 2.2 file `research/graphify/GRAPHIFY-CAPABILITY-RESEARCH.md` is used only as context; its outputs are **not** authoritative (`AGENTS.md §8`, `SC-032`, `SC-033`, `OQ-011`).
- **Do not change the six-phase roadmap.** Current phase remains **Foundation and Architecture Planning** (`AGENTS.md §13`, `README §9`, `SRS §9.4`); nothing reorders or rescopes phases.
- **Do not start Phase 3, 4, 5, or 6.** No database design (Phase 3), no security/final architecture approval work (Phase 4), no infrastructure/deployment implementation (Phase 5), no development/roadmap execution (Phase 6). **No development started.**
- **No capacity, performance, cost, RPO, or RTO numbers are invented.** Where Tryton documents *configuration defaults* they are quoted **as documentation defaults, not as capacity planning or guarantees**; project values remain unknown (`NFR-015`, `NFR-025`, `NFR-044`, `NFR-045`, `SC-038–SC-040`, `OQ-022–OQ-024`, `OQ-017`, `SC-041`, ADR-003 §3/§5; "No numerical performance, availability, RPO, or RTO acceptance thresholds are approved yet" `SRS §10.7`, `NFR-015`, `NFR-025`).
- **No secrets.** No credentials, keys, `.env`, or production values; `AGENTS.md §4/§11`, `SC-010`, `SC-020`, `NFR-003`, `NFR-004`, `OQ-014`, `DR-013`, `DR-026`.
- **No compliance claim.** Nothing asserts legal/regulatory/security compliance (`SC-037`, `SC-034–SC-036`, `OQ-018–OQ-021`, `GAP-008`, `SC-022`); Bangladesh items are research pointers, not legal advice.

### 0.2 Evidence tiers

Every finding carries one tag; a paragraph may mix tags per clause.

| Tag | Meaning here |
|---|---|
| **[Verified]** | Traceable to (a) exact text in frozen project docs listed in §0.3, or (b) `decisions/architecture-decisions/ADR-003*`, or (c) **official Tryton source** (`tryton.org` / `docs.tryton.org` / `code.tryton.org`) **fetched in this pass**, or (d) **already verified** read-only in `research/tryton/TRYTON-CAPABILITY-RESEARCH.md` / `research/industry-research/INDUSTRY-DOMAIN-RESEARCH.md` / `research/graphify/...`, or (e) verbatim wording in ADR-003. **Verified source ≠ approved architecture; verified capability ≠ guaranteed behavior; official page presence ≠ legal force.** |
| **[Inferred]** | Reasoned from verified facts, frozen requirements, or general practice; **not** a verified Tryton capability and **not** confirmed; must be validated. |
| **[Unverified]** | Not confirmed in this pass (no runtime test, no official text fetched, blocked source, or depends on project choices not yet made). Not to be relied on as fact. |
| **[Proposed]** | A research suggestion for later governed review (e.g., custom SaaS capability to consider, validation step, discussion topic). **Not** a requirement, not scope, not an approved change, not an ADR, not a module, no new ID. |

**Verified Tryton capability ≠ verified project outcome.** Tryton verification says the *framework* can do something per official docs; **custom SaaS capabilities** (tenant router, control plane, provisioning, entitlements, tenant-aware RBAC, audit product, sandboxing, per-tenant migration orchestration, per-tenant backup scheduling, hybrid classification, etc.) are separately marked **[Proposed]/[Unverified]** and are **not** asserted as existing Tryton core (`research/tryton/... §10`, `SC-014`, `SC-033`, frozen requirements are *project requirements*, not proof of Tryton support).

### 0.3 Inputs read (read-only; required first reads + context)

- `AGENTS.md`
- `README.md`
- `planning/requirements/REQUIREMENTS-BASELINE-RECORD.md`
- `planning/requirements/SOFTWARE-REQUIREMENTS-SPECIFICATION.md` (SRS v0.2 frozen; §2, §3, §4, §5, §6, §7, §8 SC-001–SC-041, §9, §10, §11, §12, §13)
- `planning/requirements/REQUIREMENTS-TRACEABILITY-MATRIX.md` (RTM v0.2 frozen; §1–§8, BR maps, GAP-001–GAP-008, DR-GAP, AC-GAP, cross-cutting §7.1)
- `research/tryton/TRYTON-CAPABILITY-RESEARCH.md` (Task 2.1; read-only; verified Tryton 8.2/8.0 facts; **not re-run**; no install)
- `research/graphify/GRAPHIFY-CAPABILITY-RESEARCH.md` (Task 2.2; read-only; **not run**; not authoritative; `SC-032/033`; `OQ-011`)
- `research/industry-research/INDUSTRY-DOMAIN-RESEARCH.md` (Task 2.3; read-only; candidate industries; **no industry scope approved**; no app-server requirement created; **no ADR-003**; common/industry/customer findings; Bangladesh + international research)
- `decisions/architecture-decisions/ADR-003-application-server-architecture.md` (located; read-only; **not modified**; "ADR-003-application-server-architecture.md")
- Context also re-read: `decisions/architecture-decisions/ADR-001-customer-onboarding-model.md`, `ADR-002-database-per-customer.md`, `decisions/architecture-decisions/README.md`, BRD (read-only context), Product Vision (read-only context).
- Official Tryton re-fetched this pass: `https://www.tryton.org/download`, `https://docs.tryton.org/8.2/server/topics/backend_types.html`, `https://docs.tryton.org/8.2/server/topics/setup_database.html`, `https://docs.tryton.org/8.2/server/topics/start_server.html`, `https://docs.tryton.org/8.2/server/topics/configuration.html`, `https://docs.tryton.org/8.2/server/releases.html`, `https://docs.tryton.org/8.2/server/topics/rpc.html`. **Tryton not installed; no live server; no DB; no tests; documentation-level verification only** (`research/tryton §11.3`).

### 0.4 What "application server" means here; what it does not change

- **[Verified]** Tryton **three-tier architecture**: application server (`trytond`, connects to **PostgreSQL**) + web/desktop client + server modules for business logic (`https://www.tryton.org/download`; Task 2.1 §2). The **application server** layer under decision in ADR-003 is **distinct** from (a) the **database layer** and (b) the **SaaS control plane**.
- **[Verified]** ADR-002 **Database per Customer** (Accepted) + central control DB; **app-server topology does not override ADR-002**; `SC-007`,`SC-008`,`DR-008`–`DR-013`,`DR-001`–`DR-007`. Choosing shared/dedicated/hybrid **app** server does **not** relax per-tenant database isolation; it is a **separate dimension**.
- **[Verified]** ADR-003 itself frames the question exactly as the three options in §4–§6 below and lists evaluation criteria §3 + required research §5; it does **not** presume any outcome.
- **[Inferred]** "Shared application server" ≠ shared database; "dedicated application server per tenant" ≠ dedicated *database server*; only **database-per-customer** is required by ADR-002. Whether a dedicated app instance is combined with a dedicated PostgreSQL instance/host is a **separate, unresolved** question (not asserted; not designing DB; `OQ-009`; not ADR-003).

---

## 1. Ground truth from frozen requirements and accepted decisions (applies to ALL options)

### 1.1 Accepted architecture (do not re-decide; do not modify) **[Verified]**

- **ADR-001 Customer Onboarding Model — Accepted.** Hybrid onboarding; customer registration; **customer selects industry**; platform recommends an ERP package; plan; provision tenant; activate eligible additional modules; customer may request custom functionality; industry packages configurable, not separate incompatible products; customer-specific customization modular. **[Verified; `AGENTS.md §4`, `README §4`, Product Vision §6, `SC-013`,`FR-008`,`FR-031`,`FR-006`–`FR-010`,`FR-030`–`FR-040`, `BRule-003`.]**
- **ADR-002 Database per Customer — Accepted.** Each tenant a **separate PostgreSQL database**; **central SaaS Control Database** (Customer Registry; Tenant Registry; Subscription Management; Module Entitlements; Database Connection Registry; Tenant Provisioning; lifecycle; platform admin); credentials secure; never cross-tenant; server-side tenant resolution; no client-trusted tenant id. **[Verified `AGENTS.md §4`, `README §4`, `SC-007`,`SC-008`,`SC-009`,`SC-010`,`SC-011`,`SC-012`,`DR-001`–`DR-013`,`DR-018`,`FR-011`–`FR-015`,`FR-025`,`RP-009`–`RP-014`,`NFR-001`,`NFR-002`,`NFR-003`,`NFR-004`,`NFR-009`, `BR-001`,`BR-006`, `BRule-001`.]**
- **ADR-003 Application Server Architecture — Proposed; Pending.** Nothing approved; all three options under consideration; **this task does not decide it** (`SC-015`,`OQ-006`, baseline §7). 

### 1.2 ADR-003 exact current content (read-only restatement; NOT modified) **[Verified]**

- Context: multi-tenant SaaS; different customer sizes/industries/workloads/plans; infrastructure must support scalability, security, availability, performance, cost efficiency.
- **Option A Shared Application Infrastructure:** all standard customers shared; **Advantages:** lower initial infra cost; easier centralized maintenance; efficient resource utilization; **Disadvantages:** noisy-neighbor performance risks; shared infra failure may affect multiple customers; **requires strong tenant isolation.**
- **Option B Dedicated Application Infrastructure:** each customer or selected customer group dedicated; **Advantages:** greater infrastructure isolation; more control over customer-specific resources; suitable for special enterprise requirements; **Disadvantages:** higher infrastructure cost; more complex deployment/maintenance; less efficient resource utilization.
- **Option C Hybrid Application Infrastructure:** standard customers shared; enterprise customers dedicated; **Advantages:** flexible; shared resources for standard; dedicated for selected enterprise; **Disadvantages:** more complex infra management; **requires clear customer classification**; **requires automated deployment and monitoring.**
- **Evaluation criteria (§3):** infrastructure cost; scalability; security & tenant isolation; performance; high availability; disaster recovery; deployment complexity; maintenance requirements; enterprise requirements; operational team capacity. (This task additionally evaluates the 14 dimensions requested.)
- **Required research before approval (§5):** expected tenant count; expected concurrent users; typical & peak workloads; application deployment architecture; background job processing; load balancing; monitoring & logging; infrastructure cost estimates; high-availability requirements. **No numbers supplied; none invented.**
- Status `Proposed`; no application server architecture approved; `Final Decision: Pending`; "must not be treated as approved until product owner reviews technical evaluation and explicitly accepts."

### 1.3 Frozen requirement anchors **[Verified; map only; no new IDs; no re-statusing]**

- **App-server architecture pending:** `SC-015`,`OQ-006`,`SC-016`,`SC-038`(production infra pending),`SC-039`,`SC-040`(pending),`SC-041`, `AGENTS.md §4.3`, `README §4.5`, `SRS §2.6`, `SRS §8.9`.
- **SaaS control plane + tenant:** `SC-008`/`SC-009`/`SC-010`/`SC-011`/`SC-012`/`SC-017`/`SC-018`/`SC-019`/`SC-020`/`SC-021`, `FR-001`–`FR-015`, `FR-025`, `DR-001`–`DR-013`, `DR-018`, `BR-001`,`BR-006`,`BR-008`,`BRule-001`,`BRule-002`,`BRule-004`.
- **Open questions relevant here:** `OQ-006` (app server), `OQ-008` (SaaS↔tenant integration), `OQ-009` (app/background/DB connection architecture), `OQ-012` (deploy/CI/CD/monitoring/infra), `OQ-024` (infra sizing/capacity), `OQ-022` (tenant count/concurrency/transaction volume), `OQ-023` (response-time/throughput/availability targets), `OQ-017` (backup/DR RPO/RTO), `OQ-014` (credentials/secrets rotation/access), `OQ-013` (authn/identity), `OQ-016` (support access), `OQ-015` (retention/export/deletion/privacy), `OQ-004` (customization boundaries; `GAP-005`), `OQ-002` (subscription; not in scope here), `OQ-001` (industry; not in scope; `GAP-001`), `OQ-007` (Tryton version/modules; not decided), `OQ-018–OQ-021` (localization/legal; `GAP-008`; `SC-034–037`), `OQ-021`, `OQ-025` (support/SLA; not in scope), `OQ-011` (Graphify; not run).
- **Performance/scalability/availability:** `NFR-011`,`NFR-012`,`NFR-013`,`NFR-014`,`NFR-015`,`NFR-016`–`NFR-020`,`NFR-021`–`NFR-025`, `SC-012`, `SC-038–SC-040`, `SC-041`; **no numeric targets approved** (`SRS §5.2/§5.3/§5.4`,`SRS §10.7`).
- **Monitoring/logging/audit:** `NFR-047`–`NFR-050`, `FR-065`–`FR-068`, `FR-005`, `SC-021`, `DR-023`, `DR-027`, `RP-019`–`RP-022`, `RP-025`, `RTM §7.1`, `SRS §4.4.11`, `NFR-007`; project responsibility; **not asserting Tryton full audit** (Task 2.1 §7/§10).
- **Backup/DR/migration:** `NFR-041`–`NFR-046`, `DR-029`–`DR-039`, `AC-021`–`AC-025`, `SC-011`, `OQ-017`, `SC-039`, `DR-034`–`DR-038`, `NFR-030`, `SC-005`.
- **API/integration/security boundaries:** `SRS §4.1`,`SRS §4.2`,`SRS §4.4`,`SRS §4.5`, `FR-016`–`FR-025`, `FR-072`–`FR-076`, `RP-001`–`RP-030`, `NFR-001`–`NFR-010`, `SC-010`,`SC-017`–`SC-022`, `DR-024`–`DR-028`, `SC-029`,`SC-030`,`SC-031`,`SC-032`,`SC-033`.
- **Customer-specific customization + industry:** `FR-049`–`FR-057`, `BR-002`,`BR-004`,`BR-012`, `BRule-003`,`BRule-007`, `SC-014`, `AC-036`, `GAP-001`,`GAP-005`, `OQ-004`, `SRS §3.10`,`SRS §5.3`, `SRS §4.2.4/4.2.5`. **No industry scope approved; no customization boundaries defined; no sandboxing verified.**
- **Bangladesh + international + data residency:** `BO-007`, `BR-015`, `SC-034`,`SC-035`,`SC-036`,`SC-037`, `NFR-036`–`NFR-040`, `FR-069`–`FR-071`, `FR-077`–`FR-081`, `DR-040`–`DR-042`, `AC-052`–`AC-055`, `OQ-018`–`OQ-021`, `OQ-019`, `OQ-015`, `GAP-004`,`GAP-008`, Product Vision §8, `AGENTS.md §7`. **No hosting region, data residency, or compliance claim.**

### 1.4 Non-negotiable baseline independent of topology **[Verified + Proposed custom layer]**

**[Verified requirement]** Regardless of shared/dedicated/hybrid:
1. **Database-per-customer** + separate PostgreSQL + **central control DB** (ADR-002; `SC-007/008`; `DR-008–013`; `FR-011–015`).
2. **Server-side tenant resolution + authorization**; never trust client tenant id; tenant context validated server-side (`SC-009`,`SC-018`, `FR-021`–`FR-025`,`FR-025`, `RP-009`–`RP-014`, `RP-014`, `NFR-001`,`NFR-002`, `AC-006`–`AC-010`, `AGENTS.md §4`, `SRS §4.4.4/4.4.5`, `SRS §4.2.2/4.2.7`).
3. **No cross-tenant data access**; platform-level and tenant-level admin separated; platform roles don't auto-grant tenant data (`BR-006`,`BR-007`, `SC-017`,`SC-018`,`SC-019`, `RP-010`,`RP-011`, `SRS §7.1`, `NFR-002`, `BRule-001`, `DR-011`,`DR-024`).
4. **Tenant + platform secrets protected**; no secrets to frontend; DB creds not committed; secure secret management (`SC-010`,`SC-020`, `NFR-003`,`NFR-004`, `DR-013`,`DR-026`, `SRS §4.4.9`, `SRS §4.5.10`, `AGENTS.md`, `OQ-014`, `RP-*`).
5. **Module entitlements + activation** enforced server-side; industry packages + customer customization within controlled boundaries (`FR-030`–`FR-040`, `BR-005`,`BR-008`, `BRule-002`,`BRule-004`, `RP-015`–`RP-018`, `FR-056`,`FR-057`, `SC-014`, `AC-005`,`AC-016`,`AC-017`, `AC-043`–`AC-047`, `AC-036`; not in scope to decide subscription; `OQ-002`).
6. **Auditability + protected audit; least privilege; separation of duties** (`FR-065`–`FR-068`, `NFR-007`,`NFR-009`, `RP-001`–`RP-008`, `RP-019`–`RP-022`, `RP-023`–`RP-030`, `SC-021`, `BRule-006`, `RTM §7.1`).
7. **Reliability + recoverability + per-tenant isolation; no silent corruption; controlled migrations** (`NFR-021`–`NFR-046`, `DR-017`,`DR-020`–`DR-022`, `DR-034`–`DR-039`, `SC-011`, `SC-030`, `NFR-030`, `AC-022`,`AC-024`,`AC-025`).
8. **Security review + no compliance claim** (`SC-022`, `SC-034`–`SC-037`, `NFR-001`–`NFR-010`, `SRS §5.10`, `OQ-021`, `GAP-008`, `SC-037`).

**[Proposed custom SaaS layer (not verified Tryton core; not requirements; not design)]** tenant router; central control-plane services; per-tenant DB provisioning; per-tenant credential broker; per-tenant entitlement snapshot; per-tenant RBAC mapping; per-tenant module set; per-tenant cache/bus namespacing; per-tenant quota/rate-limit; per-tenant observability labels; per-tenant backup orchestration; per-tenant migration orchestration + rollback; per-tenant customization packaging/sandboxing; hybrid classification & placement; shared↔dedicated migration tooling. (Frozen `FR-001–FR-015`, `FR-025`, `FR-030–FR-040`, `FR-053–FR-057`, `FR-056`,`FR-057`, `SC-008–SC-012`, `SC-014`, `SC-033`, Task 2.1 §6/§7/§10; **nothing built**; `OQ-008`,`OQ-009`,`OQ-006`,`OQ-014`.)

---

## 2. Tryton architecture ground truth (verified vs inferred vs custom-proposed; no invented capability)

### 2.1 Verified Tryton facts **[Verified official Tryton docs + Task 2.1 restated; no runtime test]**

- **Three-tier** app server + PostgreSQL + client + modules (`https://www.tryton.org/download`). ERP capability = **activatable modules**; server ships only `ir`,`res` (`docs.../server/topics/modules`, Task 2.1 §5); module `tryton.cfg`, `depends`, `extras_depend`, `register`, `register_mixin`, XML; **no sandboxing of custom modules; modules run in-process with full server privileges** (Task 2.1 §5; security §7; §10.5). **Not asserting custom modules are safe across tenants.**
- **Web service** `trytond`; WSGI `trytond.application.app`; default Werkzeug server **not for production**; external WSGI; `TRYTOND_CONFIG`,`TRYTOND_LOGGING_CONFIG`,`TRYTOND_LOGGING_LEVEL`,`TRYTOND_COROUTINE`,`TRYTOND_DATABASE_NAMES`,`TRYTOND_DEV`,`TRYTOND_APPNAME`; `[web] listen`,`hostname`,`root_path`,`root`,`num_proxies`,`cache_timeout`,`cors`; **SSL recommended delegated to proxy**; **static files managed by WSGI/web server**; thread concurrency; `--coroutine`/gevent for bus long-polling (`docs.../start_server`, `docs.../configuration`, Task 2.1 §3/§8). **No app-server clustering/HA guarantee verified in core.**
- **Separate processes:** **Cron service** `trytond-cron -c <cfg> -d <database>` (every minute; `--once`; `[cron] log_size`; scheduled actions `ir.cron`; **per database**; server timezone; process pool for cron in 7.4; notification) **and Worker service** `trytond-worker -c <cfg> -d <database>` (task queue; `[queue] worker` default `False`; if off tasks run at end of request; `batch_size`; `clean_days`; **transactional queue + workers**; `SKIP LOCKED`; **"Retry unfinished queued tasks"**; `[error] clean_days`) **separate from web** (`docs.../start_server`,`docs.../cron`,`docs.../task_queue`,`docs.../configuration`, releases; Task 2.1 §8). **Cron + workers are not run inside the web request process by core design verified; production scaling/topology of these is project/ADR-003, not asserted.**
- **Multi-database support (verified; NOT multi-tenant isolation):**
  - `<database name>/rpc/` per DB; **JSON-RPC 1.0 + XML-RPC**; `common.db.login`/`common.db.logout`; **Basic** + **Session**; authorization combining; `register_authentication_service`; **REST API added 8.0**; `trytond` serves multiple DB names; `<db>/rpc`; **`TRYTOND_DATABASE_NAMES`**; `[database] list`; `default_name`; `hostname` (list database per host); mounting under prefix; **"Limit access to database from the same series"** (7.6); per-DB `trytond-admin`; per-DB module activation (`-u`,`--activate-dependencies`,`--update-modules-list`); per-DB language; `trytond-cron -d`; `trytond-worker -d`; **PostgreSQL URI; DB credentials in server config, never client** (`docs.../rpc`,`docs.../setup_database`,`docs.../configuration`,`docs.../start_server`, releases; Task 2.1 §6/§8; frozen `SC-010`,`SC-020`, `SRS §4.3`, `SRS §4.4`). **Official sources:** `https://docs.tryton.org/8.2/server/topics/rpc.html`, `https://docs.tryton.org/8.2/server/topics/setup_database.html`, `https://docs.tryton.org/8.2/server/topics/configuration.html`, `https://docs.tryton.org/8.2/server/topics/start_server.html`, `https://docs.tryton.org/8.2/server/releases.html`, `https://docs.tryton.org/8.2/client-rest`, `https://docs.tryton.org/8.2/proteus`, Task 2.1 §8/§13.
  - **Multi-company ≠ tenant isolation [Verified; critical].** `company`: multiple companies **share one Tryton database**; access filtered by user's companies; **not** database-level isolation/separate schemas/connections/backups/lifecycles/server-side cross-tenant guarantee; **company ≠ tenant**; **database-per-customer ≠ Tryton multi-company** (Task 2.1 §6; `docs.../modules-company`; frozen `DR-015`,`DR-016`,`RP-012`,`SC-007/008`, `ADR-002`). **Within a tenant, multi-company ≠ across-tenant.**
  - **No verified built-in tenant router, central tenant registry, automatic per-tenant DB provisioning, tenant-level RBAC, or shared↔dedicated migration tool** in Tryton core (Task 2.1 §6/§7/§10; frozen `FR-011–FR-015`,`FR-025`,`SC-008`,`SC-009`, `SRS §4.2`, `SRS §7.2`, `SC-033`). **Project custom SaaS control plane required** (proposed; `OQ-008`,`OQ-009`,`OQ-006`,`OQ-014`,`FR-001–FR-015`, `FR-036–FR-040`, `DR-001–DR-007`, `SC-014`, `ADR-001/002`, not `ADR-003`).
- **Connection pooling + retries + request bounds [Verified doc defaults; NOT capacity; not guaranteed; `SC-012`,`NFR-019`,`OQ-009`,`OQ-024`]:**
  - `[database] minconn` (doc default 1) / `maxconn` (doc default 64) **per process**; pool per process; unused-DB connections closed `timeout` (doc default 1800s); `retry` on `DatabaseOperationalError` (doc default 5; increasing delay; also DB retry 4.8; `Retry on temporary failure`; cron retry; queue retry); `default_name`; `database.list`; `uri`; **project must size pools × process count × tenant count vs PostgreSQL limits; no invented capacity; no asserted max; `SC-012`,`NFR-019`,`OQ-024`,`SC-040`,`SC-038`.** (`docs.../configuration`; releases.)
  - `[request] timeout` (doc default 60; "timer to prevent requests from lasting longer than timeout" 8.2; param-dependent requests); `records_limit`; `max_size`; `max_size_authenticated`; `[cache]` sizes; `[queue]` knobs; `[bus]` `long_polling_timeout`,`cache_timeout`,`select_timeout`,`allow_subscribe`,`url_host`. **No throughput/latency guarantee; `NFR-011/014/015`, `SRS §4.4.9`, `SC-031`.**
- **Cache + cross-process synchronization [Verified names; not full guarantee]:** `[cache]`; "channel to synchronize cache"; `[cache] clean_timeout=0` uses channels if backend supports; "Refresh pool of other processes"; `Cache.clear_all`; cache cleaning; `Cron timezone.SERVER`. **No asserted correctness across a hybrid/shared topology without testing; `OQ-009`.**
- **Bus [Verified; `docs.../bus`; Task 2.1 §8]:** notifications/bus; `notify_user`; `notify`; `ir.message`; long-polling; `--coroutine` recommended; `bus.url_host` redirect; `allow_subscribe` default False; `long_polling_timeout`. **No asserted multi-process/multi-node bus fan-out guarantee in this pass; cross-process correctness must be validated; `OQ-009`.** (Frozen `FR-048`,`FR-062–FR-064`,`SRS §4.2`.)
- **Attachments / filestore [Verified `docs.../configuration`, releases, download page]:** `[attachment] filestore` default True; `trytond.filestore`; `store_prefix`; `retention_days`; binary file removal; **optional official packages `tryton-filestore-gs`, `tryton-filestore-cellar`** (named on `tryton.org/download`; **not asserted available/configured**); **attachments are separate from DB backup → backup implication; `NFR-041`,`DR-034`,`DR-025`,`DR-026`.** **No storage backend chosen.**
- **Logging [Verified `docs.../logs`, `TRYTOND_LOGGING_CONFIG`, `TRYTOND_LOGGING_LEVEL`, releases]:** Python logging config; `[error] clean_days`; `[cron] log_size`; `[queue] clean_days`; `ir.message`; **"Redact sensitive values from log"** (7.8); `Contextual _log` (8.0); **development-mode traceback only** in RPC; **not a full audit product**; frozen `NFR-047–NFR-050`, `FR-065–FR-068`, `SC-021`, `DR-027`, `NFR-050`, `DR-027`, `OQ-012`. **No secrets in logs.**
- **Access control relevance to app topology [Verified Task 2.1 §7; not topology proof]:** five levels; `_check_access`; `RPC.check_access`; record rules; `__access__`; company scope; **model default-open unless configured**; **least privilege project responsibility**; **queue tasks execute with NO access-right verification** ("queue tasks bypass access checks"); **no built-in cross-tenant isolation; no tenant RBAC**; **MFA not verified core**; **no full audit verified**; `SC-018/019/021/022`, frozen `RP-*`, `NFR-*`. **Topology cannot substitute for correct server-side authorization.**
- **Migration / upgrades [Verified `docs.../migration`,`docs.../setup_database`, releases; Task 2.1 §9; no migration run]:** `trytond-admin -d <db> --all`; **backup warning; migration warning**; **per-series before/after actions**; **cannot skip >2 series ending `.0`; must perform all intervening; match DB access same series**; **"Limit access to database from the same series"**; per-database update; per-database module activation; `noupdate`; `ir.model.data`; `register` order; **custom modules tested each upgrade; no automatic semantic compatibility; extending core breaks on upgrade risk**; version pinning project responsibility; `NFR-030`,`DR-037`,`SC-011`,`SC-004`,`SC-005`, `SC-033`, `OQ-007`, `OQ-012`. **Per-tenant migration orchestration + rollback + testing = project, not core verified** (Task 2.1 §9/§10; `SRS §4.3`, `NFR-030`, `DR-038`; `OQ-009`; not asserting rollback). 
- **Testing / hardening context [Verified Task 2.1 §9, `docs.../testing`, releases; not run]:** `ModuleTestCase`,`with_transaction`,`DBTestCase`,`proteus`,`unittest`,`ModuleTestCase`; test DB; extension testing; **hardening notes** (8.2.4 access enforcement incl. export/selection; no reading password hash/reset-password; forbidden prefs; limit request decompressed size; wizard restrictions; `ModelAccessProxy`; `_check_access` default; `check_access`; `NOT for root`; `trytond-admin` root; `administrator` flag; argon2 7.6/pwdlib 8.2.4; session `max_age/timeout/max_attempt`, `authentications` incl. MFA combining `password+sms`, `ip_address`,`device_cookie`, `authentication_ip_network`, `cookie_domain`, `authentication_saml`,`authentication_sms`,`ldap_authentication`; `num_proxies`/`X-Forwarded`; request limits; SSL proxy; log redaction; `queue no access check`; `noupdate`; `__access__`). **Project security review still required** (`SC-022`,`NFR-*`,`OQ-013`,`OQ-014`,`OQ-016`,`SC-037`,`GAP-...`, not claiming).

### 2.2 Verified Tryton ≠ verified SaaS topology **[Verified distinction; task instruction]**

- Tryton **can** serve multiple separate DBs per process + per-DB admin + per-DB cron/worker; shared OR dedicated app instances are **operational choices on top**, **not** a Tryton "multi-tenant SaaS mode." **[Verified.]**
- Tryton does **not** verify: app-server clustering; load balancer; tenant router; control plane; provisioning; entitlements; hybrid classification; per-tenant isolation hardening; cross-tenant negative testing; secrets broker; per-tenant quota; per-tenant backup; per-tenant migration; rollback; hybrid↔shared migration; HA/DR; RPO/RTO; capacity; cost; production sizing; custom sandboxing; noisy-neighbor prevention; **not asserted.** **[Unverified/Proposed.]**
- **No app-server choice changes frozen requirements;** `ADR-003` is exactly the pending place to decide; **not deciding here.**

### 2.3 Custom SaaS capabilities that would need to be added on top (PROPOSED; not verified Tryton core; not requirements; not design) **[Proposed]**

Central control plane; tenant registry/lifecycle; **server-side tenant router** + URL/host/header/subdomain mapping (then **server-side authZ**; client tenant id not trusted; `SRS §4.4.4/4.4.5`); per-tenant DB connection registry + **credential broker** + secure rotation + least-privilege DB roles + pool sizing + connection caps + timeouts + retry + drain + **same-series matching**; per-tenant module set + entitlement snapshot + dependency checks (`FR-030–FR-035`); industry package + customer customization packaging + **controlled extension** + **sandboxing/isolation** + version pinning + per-tenant upgrade policy; per-tenant **quota/rate-limit**; per-tenant **cache/bus namespacing**; per-tenant **observability + audit**; per-tenant **backup + restore + retention**; per-tenant **migration orchestration + rollback + testing**; **hybrid placement + classification + migration shared↔dedicated**; shared **artifact** distribution + **staged rollout** + canary + rollback; **HA/DR** + failover + **numeric SLOs/SLAs/RPO/RTO** (none set). (Not requirements; `OQ-006/008/009/012/014/017/024`, `FR-*`, `SC-*`, `DR-*`, `RP-*`, `NFR-*`, `ADR-002`, `ADR-003`.)

---

## 3. Request flow shared by all options (verified Tryton + proposed custom layer; no DB design)

**[Verified Tryton core flow]** Client (web/desktop/REST/JSON-RPC/XML-RPC/Proteus) → **HTTP(S)** → (optional proxy/TLS/static; `num_proxies`, SSL-delegated) → **trytond WSGI app** → `common.db.login` / Basic/Session authz (`common.db.login/logout`; `authentications`; `_check_access`; session; `NOT root` access; `trytond-admin` admin separate; `RP-*`,`NFR-*`,`SC-*`) → **resolve database name** (`<db>/rpc`, `TRYTOND_DATABASE_NAMES`, `database.list`, hostname) → **server-side tenant/authorization + module-entitlement layer** **[proposed custom on top; NOT verified Tryton; not trusting client tenant id; `SC-009/018`, `RP-009–014`, `FR-025`, `FR-030–035`]** → **connect to that tenant's separate PostgreSQL DB** using server-side creds (`SC-010/020`; pool; `retry`; `timeout`; `request` timeout; `records_limit`; `_check_access`; company scope; `__access__`; record rules; transaction; **two-phase commit support verified**; `SC-030`,`NFR-022`,`DR-020`) → **Tryton modules / PoolMeta business logic** (+ customer-specific controlled extensions **[proposed sandboxing; not verified]**; industry modules; `PoolMeta`/XML; **not sandboxed; in-process**) → response; **bus** notify; **cron** per-DB scheduled; **worker** per-DB async task queue (**no access check at execution** verified! re-apply `_check_access`/server-side inside task proposed); **attachments/filestore** separate; **logging**; **audit** **[proposed full product; not verified Tryton]**. **[Verified core + Proposed custom + Inferred production deployment; no topology assumption; `ADR-003` pending.]**

**Central control DB** is a separate database **not** exposed to tenant users; tenant business data only in own tenant DB; platform vs tenant authz separate; control-plane requests use platform roles, not tenant roles; `SC-008/017/019`, `DR-018`, `SRS §4.3`, `SRS §7`, `RP-*`, `SC-018`. **No cross-tenant.** **[Verified requirement + Proposed impl.]**

---

## 4. Option A — Shared application server

### 4.1 Architecture + request flow **[Inferred deployment on verified Tryton + Proposed custom + Verified criteria in ADR-003 A]**

**[Verified basis]** Tryton shared WSGI app can serve **multiple DB names**; `<db>/rpc`; `TRYTOND_DATABASE_NAMES`; `database.list`; hostname; proxy; per-DB pools in same process; per-DB cron/worker targeting; **not** Tryton multi-tenant mode; `docs.../start_server`,`docs.../configuration`,`docs.../rpc`,`docs.../modules-company`; Task 2.1 §6. **[Inferred/Proposed deployment]** 

```
Clients → LB/Proxy → shared trytond app pool (WSGI, version X; shared artifacts; per-process per-DB pools)
            → custom server-side TENANT ROUTER [Proposed; NOT verified Tryton]
                 → Central SaaS Control DB (registry/entitlements/creds refs) [ADR-002; Proposed impl; not design]
                 → tenant N PostgreSQL DB (per-customer; ADR-002) [Verified requirement; not shared DB]
            → shared modules (core + industry + customer-controlled) [SC-014; no sandbox verified]
shared cron (per-DB targets; scheduling policy [Proposed]) + shared worker pool (per-DB queues; no-access-check verified) + shared cache/bus (tenant-keyed [Proposed]) + shared filestore [Verified separate; backend choice not made]
```

**[Verified ADR-003 wording]** "All standard customers use a shared application server infrastructure." **[Inferred]** load balancing/scaling shared pool; shared cache/bus need correctness testing; shared artifact version; **per-tenant DB still separate.** **Nothing asserts shared app is safe without §1.4.**

### 4.2 Verified Tryton capabilities vs proposed custom SaaS **[split]**

- **[Verified]** multi-DB names; `<db>/rpc`; `TRYTOND_DATABASE_NAMES`; per-DB admin; per-DB modules; per-DB cron/worker; shared process; `database.list`; same-series matching; WSGI app; per-process pools; cache channels names; bus; proxy; sessions; `_check_access`; `register_authentication_service`; REST/RPC; **no tenant router/RBAC/isolation; multi-company≠tenant; no sandbox; queue no-access-check; no HA verified.**
- **[Proposed]** tenant router; server-side tenant→DB mapping; **strong tenant isolation hardening** (ADR-003 explicitly "requires strong tenant isolation"); per-tenant cache/bus keying; per-tenant quota; shared pool sizing; per-tenant scheduling/worker isolation; artifact versioning; centralized **customer-specific customization** controls; per-tenant entitlement enforcement; per-tenant observability; per-tenant backup of app? (app stateless inference); **noisy-neighbor mitigation**; **migration to dedicated**; **nothing verified.**

### 4.3 Benefits **[Verified in ADR-003 + Inferred; no numbers]**

- **[Verified A]** lower initial infrastructure cost; easier centralized maintenance; efficient resource utilization. (No numbers; `SC-041`,`SC-016`, `OQ-024`, ADR-003.)
- **[Inferred]** one artifact/version to patch; uniform config; simpler operations at small scale; straightforward centralized monitoring; shared capacity smoothing; fewer processes; fits limited team (`BR-009` constraints: limited team `BRD §9`; `SC-038`); simpler hybrid-onboarding start (`ADR-001`; `SC-013`).
- **[Proposed]** can later extract dedicated tenants (§7; `ADR-003 C`; not proven).

### 4.4 Drawbacks + risks **[Verified in ADR-003 + Inferred + Unverified]**

- **[Verified A]** noisy-neighbor performance risks; shared infrastructure failure may affect multiple customers; **requires strong tenant isolation.** 
- **[Inferred]** shared version/module set limits customer-specific customization per tenant; **custom modules in-process not sandboxed** (Task 2.1); shared cache/bus correctness; shared pool × many tenants DB connections (`SC-012`,`NFR-019`,`OQ-024`); shared app process memory/CPU shared; shared incident blast radius; shared upgrade cadence; shared app artifact; per-tenant quota hard; monitoring per-tenant harder; audit must include tenant context; **DB noise can still cross tenants at DB layer even if app is shared** (DB-per-customer ≠ DB infra isolation; not asserting DB shared); noisy neighbor not eliminated by ADR-002 alone. **[Unverified]** actual noisy-neighbor behavior not measured. **No numbers.**
- **Tryton `_check_access` model-default-open + queue-no-access-check + no cross-tenant** verified → **project hardening required; not safe by default.**

### 4.5 Prerequisites **[Verified requirement + Proposed]**

- §1.4 baseline; **strong server-side tenant isolation + negative tests** (`AC-006–AC-010`, `SC-018`, `NFR-002`, `SRS §10.1.4`); **custom tenant router + control plane + per-tenant DB registry + secure creds** (Proposed; `FR-001–FR-015`,`FR-025`,`SC-008/009/010/011`, `OQ-008/009/014`, not Tryton); same Tryton **series** across tenants sharing app + DB (`SC-004`,`OQ-007`,"same series", not asserted version; not choosing version); **capacity + connection budgeting** (unknown; `SC-012`,`NFR-019`,`OQ-024`,`SC-038/040`,ADR-003 §5; no numbers); **noisy-neighbor + quota + rate-limit** (Proposed; `NFR-014`,`SRS §4.4.9`,`SC-031`); **shared cache/bus correctness + tenant keying** (Proposed; `OQ-009`); **per-tenant migration + backup + restore + testing** (Proposed; `NFR-041–046`,`DR-034–039`,`OQ-017`,`SC-011`,`SC-039`); **customer customization controls + no sandbox verified → don't run untrusted custom code in shared process without controls** (`FR-053–057`,`FR-056/057`,`BRule-007`,`GAP-005`,`OQ-004`,`SC-033`, Task 2.1; Proposed); **monitoring/audit + no secrets in logs** (`NFR-047–050`,`FR-065–068`,`SC-021`,`OQ-012`,`OQ-014`,`NFR-050`,`DR-027`,`SC-037`); **HA/DR + no numeric RPO/RTO** (`NFR-021–025`,`NFR-041–046`,`OQ-017`,`SC-038/039`,ADR-003 §5; no numbers); **production WSGI + proxy + TLS + static** (verified docs; not Werkzeug; `SC-028`,`SC-038`; `docs.../start_server`,`docs.../configuration`); **Bangladesh/international considerations** (§9; no hosting/residency decision).

### 4.6 Evaluation against the 14 required dimensions **[Verified/Inferred/Unverified; no numbers]**

1. **ADR-002 DB per customer:** satisfied *at data layer* **[Verified req]**; shared app does **not** reduce per-tenant DB; needs per-tenant routing + no cross-tenant **[Proposed]**; not DB design. 
2. **Tenant isolation/security:** **not automatic**; Tryton no cross-tenant + multi-company≠tenant + no tenant RBAC + queue-no-check + no sandbox **[Verified]**; **ADR-003 "requires strong tenant isolation"**; §1.4; **highest shared-app risk**; **Unverified actual hardening.**
3. **Tryton server architecture + multi-database:** compatible **[Verified]**; shared trytond multi-DB; no multi-tenant mode; no router; no asserted shared safety.
4. **Tenant routing + connection management:** per-DB `<db>/rpc` **[Verified]**; **custom tenant router** **[Proposed]**; pools per process × processes × tenants; `minconn/maxconn` doc; `timeout`; `retry`; `default_name`; same series; `SC-012`,`NFR-019`,`OQ-009`,`OQ-024`,`SC-010/020`; **no invented limits; capacity unknown.**
5. **Resource utilization + scalability:** **[Verified A]** efficient utilization; scale shared pool; **[Inferred]** per-tenant caps needed; shared app + per-tenant DB; **no numeric scale; `NFR-016–NFR-020`,`SC-012`,`SC-038/040`,`OQ-022–OQ-024`,ADR-003 §5.**
6. **Performance + noisy neighbor:** **[Verified A] noisy-neighbor risk**; no verified mitigation; shared cache; shared pool; DB noise caveat; **no numbers; `NFR-011–NFR-015`,`NFR-014`, `OQ-023`, `SRS §4.4.9`,`SC-031`.**
7. **Availability + fault isolation:** **[Verified A] shared infra failure may affect multiple customers**; shared app single point unless HA **[Inferred]**; per-tenant DB failure scope **[Inferred]**; **HA not verified; no numbers; `NFR-021–NFR-025`,`SC-038/039`,`OQ-017`,ADR-003.**
8. **Deployment + upgrades + maintenance:** **[Verified A] easier centralized maintenance**; shared version; **Tryton per-series + per-DB + custom module upgrade + no sandbox + no rollback verified**; staged rollout/canary **[Proposed]**; per-tenant exceptions harder; **no numbers; `SC-004/005`,`SC-011`,`NFR-030`,`DR-037`,`OQ-007/012`, Task 2.1 §9.**
9. **Monitoring + logging + auditability:** **[Verified]** Tryton logging + `TRYTOND_LOGGING_*` + `[error]`+`[cron]`+`[queue]` + redaction + `ir.message`; **not full audit**; per-tenant tagging + full audit **[Proposed]**; shared app centralized collection **[Inferred]** + per-tenant isolation of logs **[Proposed]**; no secrets; `NFR-047–NFR-050`,`FR-065–FR-068`,`SC-021`,`DR-023/027`,`RP-025`,`OQ-012`,`NFR-050`,`SC-037`. **Unknown runtime.**
10. **Backup + disaster recovery:** shared app typically stateless **[Inferred]**; **per-tenant DB backup + control DB + filestore + config + custom modules + shared artifacts** **[Verified req + Proposed impl]**; shared app blast radius; restore testing; **no RPO/RTO numbers; `NFR-041–NFR-046`,`DR-034–DR-039`,`DR-029–DR-033`,`SC-011`,`SC-039`,`OQ-017`,AC-024/025, `docs.../setup_database` backup warning; attachments `docs.../configuration`; not asserting shared app backup need (stateless inference).**
11. **Customer-specific customization:** shared app + **not sandboxed in-process** **[Verified]**; shared version conflicts; controlled extension + per-tenant packaging + no cross-tenant effect **[Proposed]**; `FR-053–FR-057`,`FR-056`,`FR-057`,`FR-049–FR-052`,`BR-012`,`BR-004`,`BRule-007`,`BRule-003`,`SC-014`,`SC-033`,`GAP-005`,`AC-036`,`OQ-004`, `SC-018`, `SRS §11.3.4`. **Not designing modules.**
12. **Operational complexity + cost drivers:** **[Verified A] lower initial cost + simpler maintenance + efficient utilization** vs **noisy-neighbor + isolation + fleet-independent**; cost drivers (not numbers): shared pool sizing, per-tenant connections, shared artifact, monitoring, security hardening, quotas, incident blast radius, ops team, per-tenant vs shared support; **no numbers; `SC-016`,`SC-041`,`OQ-024`,`OQ-025`,`SC-038–040`,ADR-003 §3/§5`, `BRD §9`.**
13. **Bangladesh-first + international expansion:** no app-server requirement from Bangladesh sources **[Verified no claim]**; shared app + per-tenant DB + **localization independent of topology**; data residency **unknown**; no compliance; no hosting region; `SC-034–SC-036`,`OQ-018–OQ-021`,`GAP-008`,`NFR-036–NFR-040`,`FR-077–FR-081`, `BO-007`,`BR-015`, Product Vision §8, `AGENTS.md §7`, Task 2.3. **§9.**
14. **Migration shared↔dedicated:** shared→dedicated feasible **[Inferred on verified multi-DB + per-tenant DB + per-tenant config]**; **no verified tooling; no runbook; no rollback; no numbers;** need per-tenant DB already separate (ADR-002) + router + config + module version + cache/bus + cron/worker + backup/restore + cutover + testing + monitoring; **not designing; not starting; `OQ-006/009`,`SC-011`,`NFR-030`,`DR-037/038`, `SC-015`.** **§7.**

---

## 5. Option B — Dedicated application server per tenant

### 5.1 Architecture + request flow **[Verified basis + Proposed custom + ADR-003 B]**

**[Verified ADR-003]** "Each customer or selected customer group uses dedicated application infrastructure." **[Verified Tryton]** one `trytond` WSGI + its own `trytond-cron` + `trytond-worker` **can** target a per-tenant DB; per-DB `trytond-admin`; per-DB modules; separate DB; same-series matching; nothing forces one app per DB; **no auto provisioning**; multi-DB shared app also exists. **[Inferred/Proposed]** 

```
Clients → LB/Proxy → ROUTE to tenant N app instance [Proposed router; not verified Tryton]
   → dedicated trytond app N (+ dedicated cron N + dedicated worker N; per-tenant config; per-tenant artifacts/version) [Proposed deployment on verified per-DB Tryton]
   → Central SaaS Control DB [ADR-002; Proposed impl; not design]  (control plane routes; not tenant data; `SC-008/017/019`)
   → tenant N PostgreSQL DB (per-customer; ADR-002) [Verified requirement; dedicated app ≠ automatically dedicated DB *server/host*; not asserted]
per-tenant cache/bus [Proposed] + per-tenant filestore namespace/backend [Verified separate filestore; backend not chosen] + per-tenant custom modules [not sandboxed; not asserted safe]
```

**[Inferred]** "dedicated application server" ≠ dedicated database *server*; **ADR-002 only mandates separate database**, not separate PostgreSQL instance/host; not asserting; `OQ-009`. **[Verified] no multi-tenant shared app requirement; app topology separate.**

### 5.2 Verified Tryton capabilities vs proposed custom SaaS **[split]**

- **[Verified]** separate DB per tenant possible; per-DB everything; separate `trytond` instance possible; per-instance config; same-series matching; per-DB cron/worker; **not** verified "dedicated per tenant" auto mode; no provisioning; no router; no sandbox; no HA; no isolation guarantee beyond what you deploy; **multi-company≠tenant still**; queue-no-check; no full audit.
- **[Proposed]** per-tenant provisioning + credentials + version + customization + scaling + backup + migration + monitoring + quota + HA + DR + placement + routing + **shared↔dedicated migration**; per-tenant DB infra optional separate dimension; **nothing verified; nothing built.**

### 5.3 Benefits **[Verified in ADR-003 + Inferred; no numbers]**

- **[Verified B]** greater infrastructure isolation; more control over customer-specific resources; suitable for special enterprise requirements. 
- **[Inferred]** app-level noisy-neighbor reduced (**not** DB-layer noise unless DB infra also isolated; not asserted); per-tenant scaling; per-tenant version/customization; per-tenant blast radius; per-tenant upgrade cadence; per-tenant backup/DR scope; easier enterprise/data-residency **[no decision]**; per-tenant resource limits **[Proposed]**; **no numbers.**
- **[Verified]** still **requires §1.4; ADR-002 still applies;** dedicated app doesn't remove need for server-side tenant authz + secure creds + no cross-tenant + per-tenant DB + control plane.

### 5.4 Drawbacks + risks **[Verified in ADR-003 + Inferred + Unverified]**

- **[Verified B]** higher infrastructure cost; more complex deployment and maintenance; resource utilization may be less efficient. 
- **[Inferred]** fleet sprawl; per-tenant patching/testing; version skew (**same-series matching**); per-tenant cron/worker fleet; per-tenant secrets; per-tenant backup/DR burden; per-tenant monitoring; more surface; **still not sandboxed custom code**; **no verified migration**; per-tenant DB connections simpler per instance but total infra higher; **shared artifact distribution + rollout + rollback** still needed; **HA per tenant**; no numbers. **[Unverified]** actual cost/scale not measured; `SC-016`,`SC-041`,`OQ-024`,`SC-038–040`,ADR-003.
- **DB noise caveat:** dedicated app removes app-layer noisy neighbor; **does not by itself isolate PostgreSQL CPU/IO** unless DB infra also separate (not asserted; `OQ-009`; ADR-002 separate DB ≠ separate server).

### 5.5 Prerequisites **[Verified requirement + Proposed]**

- §1.4; per-tenant provisioning + router + registry + **secure per-tenant creds** + **server-side authz + no cross-tenant + negative tests** (`SC-008–SC-011`,`SC-018/019`, `FR-011–FR-015`,`FR-025`, `RP-*`, `NFR-*`, `AC-006–AC-010`, `SC-037`, `OQ-014`, `AGENTS.md`; Proposed impl); **automated deployment + monitoring** **[ADR-003 C says hybrid; B also needs; Proposed; `OQ-012`, `NFR-047/048/049`, `SC-039`]**; **clear customer classification** **[ADR-003 C; not defined; `OQ-001`,`OQ-002`,`OQ-025`, not deciding]**; same Tryton series + version pinning + per-tenant migration + backup + restore + rollback testing + custom module testing (`SC-004/005`,`SC-011`,`NFR-030/041–046`,`DR-034–039`,`OQ-007/012/017`, Task 2.1; **no rollback verified**); per-tenant **cache/bus** + **quota** + **no sandbox** controls + **no secrets in logs** + **audit** + **production WSGI + proxy + TLS + static** + **capacity unknown; no numbers**; **Bangladesh/international + data residency unknown** (§9; `OQ-018–021`; `SC-034–037`; no claim); **no Cost/RPO/RTO numbers.**

### 5.6 Evaluation against the 14 required dimensions **[Verified/Inferred/Unverified; no numbers]**

1. **ADR-002 DB per customer:** satisfied at data layer **[Verified req]**; dedicated app + separate DB; **dedicated app ≠ dedicated DB server**; not DB design. 
2. **Tenant isolation/security:** stronger infra isolation **[Verified B]**; **still not sufficient**; §1.4; **no cross-tenant verified; no sandbox; queue-no-check; no tenant RBAC; no HA verified; hardening Proposed.**
3. **Tryton multi-DB + architecture:** compatible **[Verified]**; per-DB admin/cron/worker; no auto dedicated-per-tenant mode; no router; no provisioning; **no multi-tenant shared app requirement.**
4. **Tenant routing + connections:** route to per-tenant instance **[Proposed]** + per-DB pool **[Verified knobs]**; per-tenant creds **[Proposed]**; per-instance simpler but fleet larger; same series; `SC-012`,`NFR-019`,`OQ-009`,`OQ-024`,`SC-010/020`,`SC-011`; **no invented limits.**
5. **Resource utilization + scalability:** **[Verified B] less efficient utilization**; per-tenant scaling **[Inferred]**; isolation vs efficiency tradeoff; **no numbers; `NFR-016–NFR-020`,`SC-012`,`SC-038/040`,`OQ-022–OQ-024`,`SC-041`,ADR-003.**
6. **Performance + noisy neighbor:** app noisy neighbor reduced **[Inferred from verified B isolation; not measured]**; **DB noise caveat**; no verified guarantee; **no numbers; `NFR-011–NFR-015`,`OQ-023`,`SC-031`.**
7. **Availability + fault isolation:** **[Verified B greater infrastructure isolation]**; per-tenant blast radius **[Inferred]**; per-tenant HA + DR **[Proposed]**; shared control-plane still shared **[Inferred]**; **no numbers; `NFR-021–NFR-025`,`SC-038/039`,`OQ-017`,ADR-003.**
8. **Deployment + upgrades + maintenance:** **[Verified B more complex; B advantage control]**; per-tenant cadence + version skew + custom module testing + per-tenant migration **[Inferred + Verified Tryton rules + Proposed orchestration]**; automated deployment **[Proposed; `OQ-012`,`SC-039`]; no rollback verified; no numbers; `SC-004/005/011`,`NFR-030`,`DR-037`,`OQ-007/012`, `SC-015`.**
9. **Monitoring + logging + audit:** per-tenant **[Proposed]** + Tryton logging **[Verified]**; **not full audit**; no secrets; per-tenant isolation of logs **[Proposed]**; `NFR-047–NFR-050`,`FR-065–FR-068`,`SC-021`,`OQ-012`,`NFR-050`,`DR-027`,`SC-037`. **Unknown runtime.**
10. **Backup + disaster recovery:** per-tenant app + per-tenant DB + filestore + per-tenant config + artifacts + control DB **[Verified req + Proposed impl]**; restore testing; isolation **[Inferred]; no numbers; `NFR-041–NFR-046`,`DR-034–DR-039`,`SC-011`,`OQ-017`,`SC-039`,AC-024/025, attachments verified.**
11. **Customer-specific customization:** per-tenant controlled extensions easier **[Inferred + Verified extension mechanisms]**; **not sandboxed; in-process; no verified tenant-safe sandbox**; no cross-tenant effect **[Proposed]**; per-tenant version risk; `FR-053–FR-057`,`FR-056/057`,`FR-049–FR-052`,`BR-012`,`BR-004`,`BRule-007`,`BRule-003`,`SC-014`,`SC-033`,`GAP-005`,`AC-036`,`OQ-004`,`SC-018`, Task 2.1. **Not designing.**
12. **Operational complexity + cost drivers:** **[Verified B higher cost + more complex + less efficient]**; fleet + provisioning + per-tenant ops + monitoring + security; per-tenant isolation value; no numbers; `SC-016`,`SC-041`,`OQ-024`,`OQ-025`,`SC-038–040`,ADR-003 §3/§5`, `BRD §9`, ADR-003 B verbatim.
13. **Bangladesh-first + international:** no app-server requirement **[Verified no claim]**; per-tenant **data residency** option **[not decided]**; localization independent; **no compliance; no hosting region; `OQ-018–021`,`SC-034–037`,`GAP-008`,`BO-007`,`BR-015`,`NFR-036–040`,`FR-077–FR-081`,`AGENTS.md §7`,Task 2.3. §9.**
14. **Migration shared↔dedicated:** shared→dedicated extract per tenant **[Inferred on verified multi-DB + per-tenant config + per-tenant DB]**; dedicated→shared reverse **[Inferred]**; **no verified tooling/runbook/rollback; no numbers; `OQ-006/009`,`SC-011`,`NFR-030`,`DR-037/038`,`SC-015`. §7.**

---

## 6. Option C — Hybrid application server (shared + dedicated options)

### 6.1 Architecture + request flow **[Verified ADR-003 C + Proposed custom + verified Tryton basis]**

**[Verified ADR-003 verbatim]** "Standard customers use shared application infrastructure. Enterprise customers can use dedicated application infrastructure." **[Verified ADR-003 disadvantages]** more complex infrastructure management; **requires clear customer classification**; **requires automated deployment and monitoring.** **[Proposed]** classification + routing + migration; **nothing defined; `OQ-001`,`OQ-002`,`OQ-025`,`OQ-024`,`OQ-006`,`OQ-009`, not deciding; no industry scope; `GAP-001`,`SC-015`.**

```
Clients → LB/Proxy → TENANT ROUTER [Proposed]
   ├─ classify tenant [Proposed; NOT defined; not trusting client; `SC-009`,`RP-*`, `SRS §4.4`]
   ├─ STANDARD pool (shared trytond) [Option A baseline; verified multi-DB] 
   └─ DEDICATED instance(s) for selected tenants [Option B baseline; verified per-DB Tryton]
         → Central SaaS Control DB [ADR-002; Proposed impl; not design] 
         → tenant N PostgreSQL DB (per-customer; ADR-002) [Verified requirement; not shared DB]
unified: common artifact/version policy + controlled per-tenant exceptions [Proposed]; shared + per-tenant observability + audit [Proposed + Verified logging]; shared + per-tenant backup/DR + migration [Proposed]; per-tenant secure creds [Proposed + `SC-010/020`,`OQ-014`]; **no sandbox verified**; **same-series matching** `SC-004`,"same series".
```

**[Verified]** hybrid does **not** change Tryton three-tier or ADR-002; both pools still **server-side tenant authZ + separate per-tenant DB + control DB + secure creds + no cross-tenant**; shared pool retains Option A risks; dedicated retains Option B costs; **not asserted safe; no app choice relaxes `SC-018`/`SC-019`.** **[Inferred/Proposed.]**

### 6.2 Verified Tryton capabilities vs proposed custom SaaS **[split]**

- **[Verified]** shared multi-DB app + separate per-tenant app both technically possible on same Tryton; per-DB admin/cron/worker; same-series matching; no multi-tenant mode; no router; no classification; no auto provisioning; no sandbox; no HA; no cross-tenant; no full audit; no verified migration. (ADR-003 C is an **infrastructure** option, **not** a verified Tryton feature.)
- **[Proposed]** classification + placement + router + unified control plane + artifact + rollout + per-tenant exceptions + cache/bus isolation + quota + backup/DR + monitoring + audit + **migration shared↔dedicated** + **no sandbox**; **nothing verified; nothing built.**

### 6.3 Benefits **[Verified in ADR-003 + Inferred; no numbers]**

- **[Verified C]** flexible infrastructure options; shared resources for standard customers; dedicated resources for selected enterprise customers. 
- **[Inferred]** efficiency for standard + isolation for high-need; matches frozen **hybrid onboarding** (`ADR-001`,`SC-013`,`BR-003/004/005/012`, `SC-014`) **without conflating app topology with onboarding**; can put customer-specific-customized tenants on dedicated **[Proposed]**; can start shared and later extract (§7; `ADR-003 C`, not proven); **no numbers.**
- **[Verified] §1.4 still applies to both pools; `SC-014` common+industry+customer layers independent of app topology.**

### 6.4 Drawbacks + risks **[Verified in ADR-003 + Inferred + Unverified]**

- **[Verified C]** more complex infrastructure management; **requires clear customer classification**; **requires automated deployment and monitoring.**
- **[Inferred]** two operational paths; **classification not defined; no classification criteria; `OQ-001/002/024/025`, not deciding; no industry scope; `GAP-001`.** shared pool retains Option A noisy-neighbor + isolation risk; dedicated adds cost; version skew across pools; routing complexity; **consistent policy/security across both; no cross-tenant; no sandbox; no verified migration; per-tenant backup/DR + monitoring split; `SC-018/019`, `SC-022`, `NFR-*`, `OQ-012`.** no numbers. **[Unverified]** actual complexity/cost not measured; `SC-016`,`SC-041`,`OQ-024`,`SC-038–040`,ADR-003.
- **No silent benefit:** hybrid is not automatically more secure or cheaper; depends on hardening + classification + automation + operational capacity (`SC-016`,`SC-022`, `BRD §9`; ADR-003 C disadvantages verbatim).

### 6.5 Prerequisites **[Verified requirement + Proposed]**

- **Everything in §4.5 + §5.5** plus **clear customer classification** (ADR-003 C; **not defined; `OQ-001/002/024/025`, not in scope; no industry approval; `GAP-001`,`SC-015`.**); **automated deployment + monitoring** (ADR-003 C; `OQ-012`,`NFR-047/048/049`,`SC-039`,`SC-022`,`SC-016`; Proposed); **unified router + placement + migration shared↔dedicated** (Proposed; `OQ-006/009`,`SC-011`, not verified); **consistent security + `SC-018/019` + no cross-tenant across both pools**; **same-series + version policy + controlled per-tenant exceptions** (`SC-004/005`,`SC-033`,`OQ-007`,Task 2.1; no sandbox); **no numbers; `SC-038–040`,`SC-041`,`OQ-024`,ADR-003 §5`.** **§1.4; `SC-037`.**

### 6.6 Evaluation against the 14 required dimensions **[Verified/Inferred/Unverified; no numbers]**

1. **ADR-002:** both pools per-tenant DB + control DB **[Verified req]**; not DB design. 
2. **Tenant isolation/security:** shared-pool risk + dedicated benefit **[Verified A+B]**; **consistent §1.4 both sides; no automatic; no sandbox; `SC-018/019`,`AC-006–010`,`SC-037`.**
3. **Tryton multi-DB + architecture:** compatible **[Verified]**; **hybrid ≠ Tryton mode; no classification/router; `SC-015`,`OQ-006/009`.**
4. **Tenant routing + connections:** **classification + unified router** **[Proposed; ADR-003 C requires classification]**; two pools' connection budgets **[Verified knobs]**; `SC-012`,`NFR-019`,`OQ-009/024`,`SC-010/020`,`SC-011`; **no invented limits.**
5. **Resource utilization + scalability:** shared efficiency + dedicated isolation **[Verified A+B]**; classification; **no numbers; `NFR-016–020`,`SC-038/040`,`OQ-022–024`,`SC-041`,ADR-003.**
6. **Performance + noisy neighbor:** shared-pool residual risk **[Verified A]** + dedicated reduction **[Inferred]**; classification; **no verified mitigation; no numbers; `NFR-011–015`,`OQ-023`,`SC-031`.**
7. **Availability + fault isolation:** mixed; shared-pool shared failure **[Verified A]** + dedicated isolation **[Verified B]**; control-plane shared; **no numbers; `NFR-021–025`,`SC-038/039`,`OQ-017`,ADR-003.**
8. **Deployment + upgrades + maintenance:** **[Verified C more complex; needs automated deployment + monitoring]**; two paths; per-tenant exceptions; Tryton rules; no rollback; **no numbers; `SC-004/005/011`,`NFR-030`,`OQ-007/012`,`SC-015`.**
9. **Monitoring + logging + audit:** **must cover both pools consistently** **[Proposed + Verified logging + not-full-audit]**; `OQ-012`,`NFR-047–050`,`FR-065–068`,`SC-021`,`NFR-050`,`DR-027`,`SC-037`. **Unknown.**
10. **Backup + DR:** per-tenant + control + filestore + config + artifacts both pools **[Verified req + Proposed]**; restore testing; **no numbers; `NFR-041–046`,`DR-034–039`,`OQ-017`,`SC-011/039`,AC-024/025`.**
11. **Customer-specific customization:** place customized tenants on dedicated **[Proposed + ADR-003 B/C enterprise]**; controlled extension; **not sandboxed; no verified tenant-safe sandbox; no cross-tenant; `FR-053–057`,`FR-056/057`,`FR-049–052`,`BR-012`,`BR-004`,`BRule-003/007`,`SC-014`,`SC-033`,`GAP-005`,`AC-036`,`OQ-004`,`SC-018`.**
12. **Operational complexity + cost drivers:** **[Verified C more complex + needs classification + automated deploy/monitor]**; both-pool cost; no numbers; `SC-016`,`SC-041`,`OQ-024`,`OQ-025`,`SC-038–040`,ADR-003 §3/§5`, `BRD §9`.
13. **Bangladesh-first + international:** no app-server requirement **[Verified no claim]**; can place residency-sensitive tenants on dedicated **[Proposed; not decided; `OQ-018–021`,`SC-034–036`,`GAP-008`,`BO-007`,`BR-015`,`NFR-036–040`,`FR-077–FR-081`,`AGENTS.md §7`,`SC-037`. §9.**
14. **Migration shared↔dedicated:** **core hybrid value** **[Inferred + ADR-003 C + verified per-tenant DB + multi-DB]**; move tenant shared→dedicated / reverse; **no verified tooling/runbook/rollback; no numbers; `OQ-006/009`,`SC-011`,`NFR-030`,`DR-037/038`,`SC-015`. §7.**

---

## 7. Migration between shared and dedicated environments **[Inferred on verified capabilities + Proposed; no runbook; no numbers; not designing; not starting]**

**[Verified basis]** per-tenant **separate DB** (ADR-002); Tryton per-DB admin/modules/cron/worker + per-DB config + same-series matching + `trytond-admin` + controlled migration + backup warning + **no verified automatic shared↔dedicated migration + no verified rollback**; `SC-007`,`SC-008`,`SC-011`,`SC-004`,`OQ-009`,`OQ-006`,`OQ-012`,`OQ-017`,`SC-015`,`NFR-030`,`DR-037/038`,`DR-034/035`,`NFR-041–046`,`SC-039`, Task 2.1 §9. **[Inferred/Proposed]** Because tenant business data is already in a separate DB, moving **app-server topology** does not require merging tenant databases; typical move = re-point router + replicate/restore tenant DB + move per-tenant config + module version + customization + **artifacts + secrets reference** + cache/bus + cron/worker + backups + attachments/filestore + **re-test + re-authorize + no cross-tenant + audit + no downtime/DR commitment**. **No tooling verified; no cutover runbook; no rollback verified; no migration numbers; no capacity; no RPO/RTO; `SC-037`.**

**Shared → dedicated (extract tenant):** verified multi-DB + per-tenant config + per-tenant DB already separate make it **plausible**; not verified; must preserve `SC-018/019`, entitlements, customization, version, **same-series**, backups, secrets, logs, no cross-tenant, `ADR-002`. **Dedicated → shared (consolidate):** reverse; additional noisy-neighbor + isolation + customization + version + quota testing; **not asserting safe.** **Hybrid ↔ pure:** reclassify + re-route + policy parity; `ADR-003 C`, not deciding classification. **No migration is started; `OQ-006`,`OQ-009`,`SC-015`,`SC-011`, `SC-037`.** **[Unverified; no runbook; no numbers.]**

---

## 8. Cross-cutting evaluation matrix (14 dimensions × 3 options; verified/inferred/unverified; no numbers; no selection)

Legend: **V**=Verified (frozen req / ADR-003 verbatim / verified Tryton docs / read-only verified research); **I**=Inferred; **U**=Unverified; **P**=Proposed custom; **no numbers anywhere.** `SC-015`,`OQ-006`, **no selection.**

| Dimension | A. Shared app server | B. Dedicated app server per tenant | C. Hybrid (shared + dedicated) |
|---|---|---|---|
| **ADR-002 DB per customer** | V satisfied at data layer; shared app ≠ shared DB; per-tenant routing P; no DB design | V satisfied; dedicated app ≠ dedicated DB *server*; not asserted | V both pools; no DB design |
| **Tenant isolation + security boundaries** | V **requires strong tenant isolation**; V no cross-tenant/multi-company≠tenant/no tenant RBAC/no sandbox/queue-no-check; highest shared risk; §1.4 P hardening; U actual | V **greater infrastructure isolation**; still §1.4; no automatic; no sandbox; `SC-018/019`,`SC-022`,`SC-037` | V mixed; **consistent §1.4 both pools**; shared-pool risk + dedicated benefit; no sandbox |
| **Tryton server architecture + multi-database** | V three-tier + multi-DB + shared app possible; no multi-tenant mode; no router; no asserted shared safety | V three-tier + per-DB + per-instance possible; no auto dedicated-per-tenant; no provisioning | V compatible both; **C not a Tryton mode**; `SC-015` |
| **Tenant routing + connection management** | V per-DB `<db>/rpc`; P custom router; V pools per process; `minconn/maxconn` doc; `timeout`;`retry`; same-series; `SC-012`,`NFR-019`,`OQ-009/024`,`SC-010/020`; no invented limits | V per-DB; P route-to-instance + per-tenant creds; per-instance pool; fleet; same-series; no invented limits | V both; P **classification + unified router** (ADR-003 C); two budgets; no invented limits |
| **Resource utilization + scalability** | V **efficient utilization**; scale shared; P per-tenant caps; `NFR-016–020`,`SC-012`,`SC-038/040`,`OQ-022–024`,`SC-041`; no numbers | V **less efficient utilization**; per-tenant scaling I; isolation vs efficiency; no numbers | V shared efficiency + dedicated isolation; classification; no numbers |
| **Performance + noisy neighbor** | V **noisy-neighbor risk**; no verified mitigation; shared cache; DB noise caveat; `NFR-011–015`,`OQ-023`,`SC-031`; no numbers; U measured | I app noisy-neighbor reduced; DB noise caveat; no verified guarantee; no numbers | V shared-pool residual + I dedicated reduction; no verified mitigation; no numbers |
| **Availability + fault isolation** | V **shared infrastructure failure may affect multiple customers**; shared app single point unless HA I; HA not verified; `NFR-021–025`,`SC-038/039`,`OQ-017`,ADR-003; no numbers | V **greater infrastructure isolation**; per-tenant blast radius I; per-tenant HA/DR P; shared control-plane I; no numbers | mixed V A+B; control-plane shared; no numbers |
| **Deployment + upgrades + maintenance** | V **easier centralized maintenance**; shared version; V Tryton per-series+per-DB+custom+no rollback+no sandbox; staged rollout P; `SC-004/005/011`,`NFR-030`,`DR-037`,`OQ-007/012`,`SC-015`; no numbers | V **more complex deployment and maintenance**; per-tenant cadence/version-skew + per-tenant migration I/V + automated deployment P; no rollback verified; no numbers | V **more complex infrastructure management** + needs automated deployment + monitoring (ADR-003 C); two paths; no numbers |
| **Monitoring + logging + auditability** | V Tryton logging + `TRYTOND_LOGGING_*` + `[error]/[cron]/[queue]` + redaction + `ir.message`; **not full audit**; centralized I; per-tenant tag/isolation P; `NFR-047–050`,`FR-065–068`,`SC-021`,`DR-023/027`,`RP-025`,`OQ-012`,`NFR-050`,`SC-037`; U runtime | V Tryton logging; per-tenant P; **not full audit**; no secrets; same refs | V Tryton logging; **consistent across both pools** P; **not full audit**; same refs |
| **Backup + disaster recovery** | V req per-tenant DB + control + filestore + config + artifacts; app stateless I; restore testing; V backup warning + attachments separate; no RPO/RTO; `NFR-041–046`,`DR-029–039`,`SC-011/039`,`OQ-017`,AC-024/025,`DR-025/026`,`SC-037`; no numbers | V per-tenant app + DB + filestore + config + artifacts + control; isolation I; restore testing; no numbers | V both pools; restore testing; no numbers |
| **Customer-specific customization** | V `FR-053–057`,`FR-056/057`,`FR-049–052`,`BR-012`,`BR-004`,`BRule-003/007`,`SC-014`,`SC-033`,`GAP-005`,`AC-036`,`OQ-004`,`SC-018`,`SRS §11.3.4`; **not sandboxed in-process**; shared version conflicts I; controlled P | V extension mechanisms; per-tenant controlled P; **not sandboxed; no verified tenant-safe sandbox**; per-tenant version risk I; no cross-tenant P | V controlled both; can place customized tenants on dedicated P; **not sandboxed**; `ADR-003 B/C`,`SC-014`,`SC-033`,`OQ-004` |
| **Operational complexity + cost drivers** | V **lower initial cost + simpler maintenance + efficient utilization** vs noisy-neighbor + isolation; no numbers; `SC-016`,`SC-041`,`OQ-024/025`,`SC-038–040`,ADR-003 §3/§5`,`BRD §9` | V **higher cost + more complex + less efficient**; fleet + per-tenant ops + monitoring + security; isolation value; no numbers | V **more complex + needs classification + automated deployment + monitoring**; both-pool cost; no numbers |
| **Bangladesh-first + international expansion** | no app-server requirement V no claim; localization independent; **no hosting/residency; no compliance; `OQ-018–021`,`SC-034–036`,`GAP-008`,`BO-007`,`BR-015`,`NFR-036–040`,`FR-077–FR-081`,`AGENTS.md §7`,Task 2.3,`SC-037`. §9.** | no app-server requirement V no claim; per-tenant residency option P not decided; no compliance; same refs | no app-server requirement V no claim; can place residency-sensitive tenants on dedicated P not decided; no compliance; same refs |
| **Migration shared↔dedicated** | shared→dedicated I on verified multi-DB + per-tenant DB + per-tenant config; no verified tooling/runbook/rollback; no numbers; `OQ-006/009`,`SC-011`,`NFR-030`,`DR-037/038`,`SC-015`. §7. | dedicated→shared reverse I; no verified tooling/rollback; no numbers; same refs | reclassify + re-route + policy parity P; **core hybrid value I + ADR-003 C**; no verified tooling/rollback; no numbers; §7 |

### 8.1 ADR-003 evaluation criteria (§3) quick view **[Verified criteria; no scoring; no selection; no numbers]**

- **Infrastructure cost:** A V lower initial; B V higher; C V shared+dedicated tradeoff; no numbers; `SC-041`,`OQ-024`,`SC-016`.
- **Scalability:** A V efficient + scale shared; B V per-tenant less efficient; C mixed; no numbers; `NFR-016–020`,`SC-038/040`,`OQ-022–024`.
- **Security + tenant isolation:** A V requires strong isolation; B V greater isolation; C consistent both; §1.4; no automatic; `SC-018/019/022`,`SC-037`.
- **Performance:** A V noisy-neighbor risk; B I reduced app noisy-neighbor (DB caveat); C residual shared-pool + dedicated; no numbers; `NFR-011–015`,`OQ-023`.
- **High availability:** A V shared failure multi-tenant; B V greater isolation; C mixed; HA not verified; no numbers; `NFR-021–025`,`SC-038/039`.
- **Disaster recovery:** per-tenant + control + filestore + restore testing all; no RPO/RTO; `NFR-041–046`,`DR-034–039`,`OQ-017`,`SC-039`; no numbers.
- **Deployment complexity:** A V simpler centralized; B V more complex; C V more complex; `SC-015`,`OQ-012`,`SC-039`.
- **Maintenance requirements:** A V easier centralized; B V more complex; C V more complex; Tryton per-series + per-DB + custom + no rollback verified; `SC-004/005/011`,`NFR-030`,`DR-037`.
- **Enterprise requirements:** B V suitable special enterprise; C V dedicated for selected enterprise; A shared baseline; `FR-053–057`,`FR-049–052`,`BR-012`,`SC-014`,`SC-018`,`OQ-004`,`GAP-005`.
- **Operational team capacity:** limited team `BRD §9`; A simpler vs B/C more complex; needs automated deployment + monitoring `ADR-003 C`,`OQ-012`,`SC-016`,`SC-022`,`SC-039`; no numbers.

### 8.2 Net research reading (NOT a decision; nothing approved; no score; `SC-015`,`OQ-006`,`SC-037`)

- **A** maximizes simplicity/efficiency but **requires strongest custom tenant isolation + noisy-neighbor + per-tenant quota + hardened shared app + safe customization story**; not automatic. **[Verified A + Inferred + Proposed.]**
- **B** maximizes infra isolation + per-tenant control at **cost + complexity + fleet ops**; still needs §1.4 + no sandbox + no verified HA/DR/migration. **[Verified B + Inferred + Proposed.]**
- **C** blends both but adds **classification + automation + two-path ops + policy parity + migration**; matches frozen **hybrid onboarding** *separately*, **not** proof; nothing defined. **[Verified C + Inferred + Proposed.]**
- **No option verified end-to-end; no numbers; no selection; `SC-015`,`OQ-006`,`SC-037`,`SC-038–040`,`OQ-022–024`,`OQ-017`,`SC-041`,ADR-003 §3/§5.**

---

## 9. Bangladesh-first and international expansion **[Verified frozen + Task 2.3 + no claim; no hosting decision; no numbers]**

- **[Verified]** Initial business focus **Bangladesh**, architecture for **international expansion** (Product Vision §8; `README §6`,`AGENTS.md §7`, `BO-007`,`BR-015`, `SC-035`,`SC-034`,`SC-036`,`OQ-018`,`OQ-020`,`GAP-008`,`SC-037`, `NFR-036–NFR-040`, `FR-069–FR-071`, `FR-077–FR-081`, `DR-040–DR-042`,`DR-062`, `AC-052–AC-055`,`AC-048–AC-051`, `OQ-019`,`OQ-015`,`OQ-021`, `GAP-004`). **No regional hardcoding** (`NFR-039`,`SC-036`,`SC-034`). **Not deciding app server; `ADR-003`.**
- **[Verified Task 2.3 restated; no app-server requirement found; no ADR-003; no scope]** Bangladesh-specific regulatory research is **cross-cutting**, not an app-server model; no Bangladesh source (NBR `https://nbr.gov.bd`, Customs `https://bangladeshcustoms.gov.bd`, Bangladesh Bank `https://www.bb.org.bd`, BFIU `https://www.bfiu.org.bd`, MOLE `https://mole.gov.bd`, MOHFW/DGHS `https://mohfw.gov.bd`/`https://dghs.gov.bd`, BGMEA `https://bgmea.com.bd`, myGov `https://www.mygov.bd`, UGC `https://www.ugc.gov.bd`, etc.) imposes a shared/dedicated/hybrid app-server choice; **not claiming compliance; `SC-034/037`,`OQ-018–021`,`GAP-008`.** Bangladesh digital-health/education/NGO/tax/fiscal systems (names verified in Task 2.3) are **integrations** (`FR-072–FR-076`,`SRS §4.5`,`SC-029–033`,`DR-058–061`,`OQ-005`; **no connector chosen; no app-server implication asserted**). 
- **[Inferred; not verified; no decision]** Bangladesh-first deployment *might* consider hosting region/connectivity/data-residency; **not a requirement; no hosting region chosen; data residency unknown; `OQ-018`,`OQ-021`,`OQ-015`,`SC-034`,`SC-036`, `SC-038`, not asserting; `OQ-012`,`OQ-009`,`SC-038`, no app-server effect.** International expansion keeps **no country-specific hardcoding** + per-tenant localization + per-tenant tax config + **not assuming identical rules** (`SC-036`,`NFR-039`,`OQ-018–021`,`GAP-008`,`SC-034`,`FR-077–FR-081`, `SC-037`,`OQ-019`); **multi-currency independent of app topology; `FR-077–FR-081`,`GAP-004`.**
- **[Inferred; no claim]** Any of the three app topologies can serve Bangladesh-first + international **as long as §1.4 + localization + no hardcoding + no cross-tenant + (unknown) residency requirements hold; no compliance claim; no app-server requirement derived; `SC-034–037`,`OQ-018–021`,`SC-018/019`, `ADR-002`, `SC-015`.**
- **Reliability considerations in Bangladesh [Inferred; no numbers; not a requirement; no measurement]:** connectivity variability; latency; local support; backup/DR; reliability `NFR-021–025`,`NFR-041–046`,`SC-038/039`,`OQ-017`,`OQ-024`,`SC-037`; **no app-server choice asserted; no compliance.** 

---

## 10. Security boundaries and tenant isolation (topology cannot substitute; no claim) **[Verified + Proposed + Unverified]**

- **[Verified requirement]** §1.4 full list; `SC-009`,`SC-018`,`SC-019`,`SC-017`,`SC-010`,`SC-020`,`SC-021`,`SC-022`, `BR-006`,`BR-007`, `BRule-001`,`BRule-005`, `FR-016–FR-025`, `FR-059`, `RP-001–RP-030`, `NFR-001–NFR-010`, `DR-024–DR-028`, `DR-044–DR-049`, `FR-056`,`FR-057`, `SRS §4.4`, `SRS §4.5`, `SRS §7`, `AC-006–AC-015`,`AC-028`, `AC-056–AC-060`, `RTM §7.1`, `SC-033`, `OQ-013–OQ-016`, `RP-023–RP-030`, `SRS §10.1.4`, `SC-037`.
- **[Verified Tryton]** `_check_access`; `RPC.check_access`; `NOT root`; `ModelAccessProxy`; model **default-open** unless configured; record rules; company scope; **no built-in cross-tenant; no tenant RBAC; multi-company≠tenant**; `__access__`; `noupdate`; **queue tasks bypass access checks**; `register_authentication_service`; `authentication_saml/sms/ldap`; **MFA not verified core**; `session`; `num_proxies`/`X-Forwarded`; request limits; SSL proxy; **no full audit**; **no sandbox**; **`trytond-admin` separate**; **no compliance claim.** Task 2.1 §7/§10. **Topology does not verify any of this; `SC-037`.**
- **[Proposed; not verified; no design]** per-tenant hardened server-side authz; negative cross-tenant tests (`AC-006–AC-010`); per-tenant cache/bus keying; per-tenant secure creds + rotation + least-privilege DB roles (`OQ-014`); per-tenant audit + no secrets in logs (`NFR-050`,`DR-027`,`SC-021`,`RP-025`); re-apply `_check_access`/server-side inside **worker** tasks (verified queue no-access-check); per-tenant sandboxing for custom modules (**not verified Tryton; `FR-056/057`,`BRule-007`,`SC-033`,`GAP-005`,`OQ-004`; do not run untrusted custom code in shared process without controls**); platform vs tenant separation (`SC-019`, `SRS §7.2`, `RP-011`); support access scoped+auditable+revocable (`RP-023–RP-026`, `OQ-016`); session/auth hardening (`FR-016–020`,`RP-027–RP-030`,`NFR-006`,`OQ-013`); **no secrets in git** (`AGENTS.md`,`SC-010`,`SC-020`,`NFR-003/004`,`OQ-014`,`DR-013`,`DR-026`); **no compliance claim; `SC-022`,`SC-034`,`SC-037`,`SRS §5.10`,`OQ-021`, `SC-014`.**
- **[Inferred]** Shared app increases blast radius **at app layer** unless hardened; dedicated app reduces app-layer noise but **not** DB-layer or control-plane sharing; **ADR-002 reduces DB blast radius** but **not app/custom-code**; **no app topology verifies tenant isolation; `SC-018`,`SC-022`,`SC-037`,`NFR-002`,`NFR-009`, `OQ-009`.** **[Unverified actual hardening.]**

---

## 11. Performance, scalability, availability, reliability **[Verified facts + doc-defaults-not-capacity + Unverified + Proposed; NO NUMBERS; `NFR-*`,`SC-*`,`OQ-022–024`,`OQ-023`,`OQ-017`,`SC-038–040`,ADR-003 §5,`SRS §5.2–5.4`,`SRS §10.7`,`SC-037`]**

- **[Verified]** Tryton pool knobs `[database] minconn/maxconn/timeout/retry`; **per process**; `TRYTOND_*`; **no capacity guarantee**; `request.timeout`; `request.records_limit`; `max_size`; `[cache]`; `[queue]`; `[bus]`; **cache sync channels names**; **transactional queue + `SKIP LOCKED` + retry + two-phase commit**; **`queue no access check`**; `trytond-cron` separate; `trytond-worker` separate; **no app-server clustering/HA verified**; **no throughput/latency guarantee**; `docs...`; Task 2.1. 
- **[Verified]** Frozen: no numeric performance/availability targets; `NFR-015`,`NFR-025`, `SC-040`, `SC-038`, `OQ-023`, `SRS §10.7`; `NFR-011/012/013/014`,`NFR-016–020`,`NFR-021–025`, `SC-012`, `SC-039`, `SC-041`, `OQ-022`,`OQ-024`, `OQ-025`. **No numbers.**
- **[Inferred]** Shared scales pool; dedicated isolates; hybrid blends; noisy-neighbor differs; **not measured; `OQ-023`,`NFR-014`,`SC-031`.**
- **[Proposed]** capacity testing under representative workloads (`NFR-012`,`NFR-015`,`SC-040`,`OQ-022`,`OQ-023`,`OQ-024`,ADR-003 §5); connection budgeting across **processes × tenants**; pool draining; per-tenant quota + rate-limit (`SRS §4.4.9`,`NFR-014`,`SC-031`,`SC-012`,`NFR-019`,`OQ-009`); separate web/cron/worker scaling (`docs.../start_server`,`NFR-020`,`NFR-013`, `OQ-009`, `SC-038`); **numeric SLO/SLA/RPO/RTO none; `OQ-023`,`OQ-017`,`NFR-025`,`NFR-044`,`NFR-045`,`OQ-025`,`SC-037`.**
- **[Unverified]** real noisy-neighbor; HA; failover; DB noise; cache correctness across topology; not measured; `OQ-009`,`OQ-023`,`OQ-024`,`SC-038`,`SC-022`,`SC-037`.

---

## 12. Deployment, upgrades, maintenance, migration **[Verified Tryton + ADR + frozen + Proposed; no implementation; no rollback verified; no numbers; `OQ-006/007/009/012`,`OQ-017`,`SC-004/005/011`,`SC-015`,`SC-022`,`SC-037`,`NFR-021–030`,`NFR-041–046`,`DR-034–039`,`SC-033`,`OQ-004`,`GAP-005`.]**

- **[Verified Tryton]** per-series; **cannot skip >2 series ending `.0`; all intervening actions; before/after; match DB same series**; **"Limit access to database from the same series"**; per-database `trytond-admin`; per-database module activation; `noupdate`; `ir.model.data`; `register` order; **custom modules tested each upgrade; no automatic semantic compatibility; extending core breaks on upgrade; not sandboxed; version pinning project responsibility; no verified rollback**; **backup before update; migration warning**; signed source + pinned version project responsibility; `SC-004/005`,`SC-033`,`OQ-007`, Task 2.1 §5/§9, `docs.../migration`,`docs.../setup_database`, releases. **Current Tryton 8.2.4 / LTS 8.0 verified names; NOT choosing a version; `OQ-007`,`SC-005`.**
- **[Verified requirement]** `SC-011`,`SC-039`,`NFR-030`,`DR-037`,`NFR-041–046`,`DR-034–039`, `SC-005`, `SC-033`, `OQ-012`, `OQ-014`, `AGENTS.md §9/§11`, `SC-028`. 
- **[Inferred + Proposed per-option]** Shared = one artifact + shared rollout + shared version + per-tenant exception handling; Dedicated = per-tenant artifact + per-tenant rollout + version skew risk; Hybrid = two-path + policy parity + classification; **staged rollout + canary + rollback + per-tenant backup + per-tenant migration + testing + monitoring P; not verified; no runbook; no numbers.** **§7.**
- **[Proposed; not Tryton verified; not requirements]** automated provisioning + staged deploy + rollback + per-tenant migration orchestration + **per-tenant backup scheduling** + same-series fleet pinning + custom-module CI + no-sandbox policy + secrets rotation; `OQ-009`,`OQ-012`,`OQ-014`,`OQ-017`,`SC-011`, `SC-033`, `SC-039`, `SC-015`, `OQ-006`. **Not starting Phase 4/5; `SC-015`; no implementation.**

---

## 13. Backup and disaster recovery implications **[Verified requirement + Verified Tryton + Proposed; NO RPO/RTO numbers; `NFR-041–NFR-046`,`DR-029–DR-039`,`SC-011`,`SC-039`,`OQ-017`,`SC-038`,`SC-037`,`AC-024`,`AC-025`,`DR-025`,`DR-026`,`DR-030`,`DR-031`,`DR-032`,`DR-033`,`SC-020`.]**

- **[Verified requirement]** per-tenant DB backup + restoration + integrity verification + tested restoration + protected backups; central control DB backup; export; retention + authorized deletion; `DR-029–DR-039`,`DR-034–DR-038`,`NFR-041–NFR-046`, `SC-011`, `SC-039`, `DR-030` (suspension no delete; note `AC-045` suspension no data deletion; `DR-030`; `FR-004`; not asserting unrelated), `DR-031`,`DR-032`,`DR-033`, `OQ-015`,`OQ-017`, `SC-037`. **No RPO/RTO; `NFR-044`,`NFR-045`,`OQ-017`,`SRS §5.8`,`SRS §10.7`.**
- **[Verified Tryton]** per-DB backup before update; `trytond-admin` per-DB; **no built-in per-tenant backup scheduler verified**; **attachments/filestore separate from DB**; `[attachment] filestore`,`store_prefix`,`retention_days`; optional `tryton-filestore-gs`,`tryton-filestore-cellar` names; **no backend chosen**; `docs.../setup_database`,`docs.../configuration`,`https://www.tryton.org/download`, releases; Task 2.1 §9. **Backup app artifacts + per-tenant config + custom modules + secrets reference (not secrets in backup repo) + control DB + per-tenant DB + filestore; `SC-010/020`,`NFR-004`,`DR-026`,`OQ-014`,`AGENTS.md`.**
- **[Inferred per-option + Proposed]** Shared app likely **stateless app** (still back up artifacts/config; not asserting nothing to back up app-side); shared pool blast radius vs per-tenant DB restore; **dedicated app per tenant adds per-tenant app restore + version + config + filestore + cron/worker + secrets**; hybrid = both; **no verified migration/DR; no numbers; `OQ-009`,`OQ-017`,`SC-015`,`SC-037`.** 
- **[Proposed; not verified; no runbook; no numbers]** per-tenant backup orchestration + restore testing + integrity + PITR **[not asserted Tryton]** + retention + protected backup + DR drills + failover + **numeric RPO/RTO none; `NFR-043`,`AC-024`,`DR-036`,`OQ-017`,`SC-039`,`SC-037`.**

---

## 14. Monitoring, logging, auditability **[Verified Tryton + frozen + Proposed; not full audit; no secrets; `NFR-047–NFR-050`,`FR-005`,`FR-065–FR-068`,`SC-021`,`DR-023`,`DR-027`,`RP-019–RP-022`,`RP-025`,`NFR-007`,`RTM §7.1`,`SRS §4.4.11`,`OQ-012`,`SC-037`,`NFR-004`,`NFR-050`,`DR-026`,`OQ-014`,`SC-010`,`SC-020`.]**

- **[Verified Tryton]** logging config `docs.../logs`; `TRYTOND_LOGGING_CONFIG`,`TRYTOND_LOGGING_LEVEL`; `[error] clean_days`; `[cron] log_size`; `[queue] clean_days`; `ir.message`; `notify_user`; `notify`; **contextual `_log`**; **"Redact sensitive values from log"**; **dev-mode traceback only**; `[web]`; `hostname`; **not a full audit product**; `docs.../start_server`,`docs.../bus`,`docs.../cron`,`docs.../task_queue`,`docs.../configuration`, releases; Task 2.1 §8. **`SC-021` + `FR-065–FR-068` + `NFR-047–NFR-050` + `DR-*` + `RP-*` = project responsibility; no claim; `SC-033`,`SC-037`.**
- **[Verified requirement]** audit protected against modification; security-sensitive admin; business history "should"; authorized review; no unnecessary sensitive exposure; no secrets in logs; `FR-065–FR-068`,`NFR-007`,`NFR-050`,`DR-023`,`DR-027`,`SC-021`,`SC-022`, `OQ-012`, `OQ-014`, `SRS §4.4.11`,`SRS §4.5`, `NFR-047–NFR-050`. 
- **[Inferred + Proposed per-option + Unverified runtime]** shared centralized collection + per-tenant tagging + per-tenant log isolation; per-tenant pipelines; hybrid both; per-tenant audit + no cross-tenant leakage + platform vs tenant + no secrets + integrity + retention; **no full audit verified; no claim; `OQ-009`,`OQ-012`,`SC-022`,`SC-037`,`RP-*`,`SC-018/019`.** Graphify not used for security/audit proof (`SC-032/033`,`OQ-011`, Task 2.2; not run).

---

## 15. Recommendation for the next decision discussion (NOT an approved decision; no selection; no ADR-003 edit; no numbers; `SC-015`,`OQ-006`,`SC-037`)

This is **not** a recommendation to choose shared, dedicated, or hybrid. ADR-003 is **Proposed/Pending**; nothing here is approved; **no architecture is selected**; `SC-015`,`OQ-006`, baseline §7, ADR-003 §4/§6, **not modifying ADR-003.** **No numbers.** 

**[Proposed next decision discussion]** 
1. **Re-confirm scope separation** before deciding: ADR-002 (Database per Customer) **already Accepted**; app-server topology **separate**; `SC-007/008/015`; no re-deciding `ADR-001/002`. 
2. **Review this research + Task 2.1 Tryton verified facts + Task 2.2 Graphify (not authoritative) + Task 2.3 industry research** (no industry scope approved; no app-server requirement created; `GAP-001`,`OQ-001`,`SC-014`,`SC-033`,`SC-015`). 
3. **Complete ADR-003 §5 "Required Research" with *measured* data; no invented numbers:** expected **tenant count**; **concurrent users**; **typical & peak workloads**; **application deployment architecture**; **background job processing**; **load balancing**; **monitoring & logging**; **infrastructure cost estimates**; **high-availability requirements**; plus **fault isolation**, **noisy-neighbor**, **per-tenant connection budgeting**, **per-tenant quota**, **customer classification** (`OQ-001/002/024/025`, not asserting), **customization** (`OQ-004`,`GAP-005`), **backup/DR + numeric RPO/RTO** (`OQ-017`,`NFR-044/045`,`SC-039`,`SC-037`; not set), **migration shared↔dedicated**, **operational team capacity**, **Bangladesh + international + data residency + legal** (`OQ-018–021`,`SC-034–037`,`GAP-008`,`OQ-015`,`SC-022`,`SC-037`, no claim), **security/threat model + negative tenant tests** (`SC-018/022`,`NFR-*`,`AC-006–AC-010`,`OQ-013–016`,`OQ-014`,`OQ-021`,`SC-037`,`OQ-009`,`OQ-006`; `OQ-012`; `OQ-024`,`SC-038/040`,`SC-041`, `NFR-025`,`NFR-044/045`,`OQ-023`,`OQ-017`,`OQ-022`,`OQ-009`,`OQ-024`,`SC-012`,`NFR-019`,`SC-015`,`OQ-006`,`SC-037`. **No values supplied.** 
4. **Decide explicitly in ADR-003 (later, separately; not here; not modifying it now):** shared vs dedicated vs hybrid **app** server; whether hybrid classification (if C) is defined; whether dedicated app implies dedicated DB infra (separate from ADR-002; not asserted); app-server HA/DR + migration + customization sandboxing policy (Proposed; `SC-018/019/022`,`OQ-004`,`GAP-005`,`SC-033`,`FR-056/057`,`BRule-007`,`SC-014`); production WSGI + proxy + TLS + static + secrets (`docs.../start_server`,`docs.../configuration`,`SC-010/020`,`OQ-014`,`SC-028`,`NFR-004/005`,`SC-038`); **same Tryton series version pinning** (`SC-004/005`,`OQ-007`, not choosing version); per-tenant migration/backup **orchestration** (`OQ-009/012/017`,`SC-011`, not Tryton core); **numeric capacity/SLO/SLA/RPO/RTO none invented**; **no compliance claim** (`SC-037`,`OQ-021`,`SC-034–036`,`GAP-008`). 
5. **Only after Product Owner reviews technical evaluation + explicitly accepts** should `ADR-003` be changed (separate task; **not done**; `SC-015`,`OQ-006`,ADR-003 §6, `SRS §11.3`, `SRS §13.4`, `RTM §7`, baseline §4,`AGENTS.md §11`; no requirement change; no ID; no roadmap change; **no Phase 3/4/5/6**; `SC-037`). 

**[Not proposed as a decision]** This document does **not** say hybrid is best; **frozen hybrid onboarding (ADR-001) ≠ app-server hybrid (ADR-003 C)**; **ADR-003 C mirrors `AGENTS.md §4.3` wording but remains unapproved.** 

---

## 16. Unknowns and validation requirements **[Unverified/Proposed; no numbers; no invention; `SC-037`,`OQ-*`,`GAP-*`,`SC-015`,`SC-038–040`,`SC-012`,`NFR-015`,`NFR-025`,`NFR-044`,`NFR-045`,`SC-041`,ADR-003 §3/§5.]**

**Unknown in this pass (must validate; not asserting):**
- **Production Tryton version** + supported Python/PostgreSQL + exact compatibility (`OQ-007`,`SC-004`,`SC-005`,`SC-028`,`docs.../releases`,Task 2.1; **not choosing**; current verified names 8.2.4/8.0 not a project choice). 
- **ADR-003 specifics:** app-server count/sizing; **production WSGI**; load balancer; **shared vs dedicated vs hybrid classification**; **customer classification**; **hybrid policy parity**; **per-tenant quota**; **rate limiting**; **noisy-neighbor mitigation measured**; **fault isolation measured**; **HA/failover**; **DR runbook**; **numeric RPO/RTO**; **numeric SLO/SLA**; **capacity**; **cost estimates**; **operational team capacity**; **migration shared↔dedicated runbook + rollback**; **per-tenant migration orchestration**; **per-tenant backup orchestration**; **no verified rollback**; `OQ-006`,`OQ-008`,`OQ-009`,`OQ-012`,`OQ-017`,`OQ-022–OQ-025`,`OQ-024`,`SC-012`,`SC-016`,`SC-038–SC-040`,`SC-041`,`SC-015`,`NFR-015`,`NFR-025`,`NFR-044`,`NFR-045`,`SC-039`,`SC-037`,ADR-003 §3/§5,`OQ-025`. 
- **Tenant router + control plane + provisioning + entitlement snapshot + per-tenant RBAC + secure creds + credential rotation + secrets broker + no secrets in logs + cross-tenant negative testing + platform/tenant separation + support access** (P; `FR-*`,`RP-*`,`SC-*`,`DR-*`,`OQ-008`,`OQ-009`,`OQ-013–OQ-016`,`OQ-014`,`OQ-021`,`SC-018/019/021/022`,`SC-033`,`SC-037`, not verified Tryton; **not building**). 
- **Customer-specific customization boundaries + tenant-safe sandboxing + no in-process risk mitigation verified + version pinning + no cross-tenant + stability isolation + controlled extension + security review + `FR-053–FR-057`,`FR-056`,`FR-057`,`BR-012`,`BR-004`,`BRule-007`,`BRule-003`,`SC-014`,`SC-033`,`GAP-005`,`AC-036`,`OQ-004`,`SC-018`,`SC-022`,`SC-037`,Task 2.1 §5/§10. 
- **Background processing topology:** cron/worker per DB vs shared; scheduling fairness; per-tenant queue isolation; **queue no access check verified**; `NFR-013`,`NFR-020`,`OQ-009`,`docs.../cron`,`docs.../task_queue`,`docs.../start_server`, `SC-031`,`SC-030`, `SC-037`. 
- **Cache + bus correctness** across processes/topology; tenant keying; `OQ-009`,`docs.../configuration`,`docs.../bus`,Task 2.1; not verified. 
- **Filestore/attachments backend** + backup; separate verified; backend not chosen; `tryton-filestore-*` names not asserted configured; `NFR-041`,`DR-034`,`DR-025/026`, `SC-020`, `OQ-017`. 
- **Audit completeness** beyond verified Tryton + project requirements; `FR-065–068`,`SC-021`,`NFR-047–050`,`DR-*`,`OQ-012`,`SC-022`,`SC-037`,`SC-033`. 
- **Bangladesh + international + localization + data residency + legal + tax + payment + industry-specific + compliance** (no app-server requirement; no hosting region; no claim; `SC-034–036`,`SC-037`,`OQ-018–021`,`OQ-019`,`OQ-015`,`GAP-004`,`GAP-008`,`NFR-036–040`,`FR-077–FR-081`,`BO-007`,`BR-015`,`AGENTS.md §7`,Task 2.3,`OQ-005`,`OQ-021`,`SC-014`,`FR-072–076`,`SC-029–033`,`DR-058–061`,`OQ-020`,`SC-036`,`NFR-039`,`SC-034`,`SC-037`). 
- **Multi-currency + timezone + language** unaffected by topology; `FR-077–FR-081`,`DR-062`,`NFR-037/038/039`,`DR-040–DR-042`,`NFR-036`,`FR-069–FR-071`,`GAP-004`,`OQ-019/020`,`AC-048–AC-055`,`SC-034–036`,`SC-037`. 
- **Security/compliance review** not done; **no compliance claim; `SC-022`,`SC-034–SC-037`,`SRS §5.10`,`OQ-021`,`SC-037`.**
- **No Graphify** informs this; `SC-032/033`,`OQ-011`,Task 2.2; not run. **No industry scope; `GAP-001`,`OQ-001`,`SC-014`.**
- **No frozen requirement validation re-run as gate; nothing modified; no migration run; no install; no test; `SC-033`,`SC-037`,`SC-011`.**

---

## 17. Sources and official URLs

**Evidence tiers per finding; verified vs inferred vs unverified vs proposed. No third-party reliance for Tryton facts (official only); no secrets; no invented URLs; PDFs not required; no current-law claim.**

### 17.1 Frozen project sources (read-only; verified text) **[Verified]**
- `AGENTS.md`; `README.md`; `CLAUDE.md` (context); `planning/vision/PRODUCT-VISION-AND-SCOPE.md`; `planning/requirements/REQUIREMENTS-BASELINE-RECORD.md`; `planning/requirements/BUSINESS-REQUIREMENTS-DOCUMENT.md`; `planning/requirements/SOFTWARE-REQUIREMENTS-SPECIFICATION.md`; `planning/requirements/REQUIREMENTS-TRACEABILITY-MATRIX.md`; `planning/archive/...` not modified; `research/tryton/TRYTON-CAPABILITY-RESEARCH.md`; `research/graphify/GRAPHIFY-CAPABILITY-RESEARCH.md`; `research/industry-research/INDUSTRY-DOMAIN-RESEARCH.md`; `decisions/architecture-decisions/ADR-001-customer-onboarding-model.md`; `decisions/architecture-decisions/ADR-002-database-per-customer.md`; **`decisions/architecture-decisions/ADR-003-application-server-architecture.md` (not modified; Proposed/Pending)**; `decisions/architecture-decisions/README.md`; `scripts/validate_requirements.py`,`scripts/validation-report.txt` (not modified; **not re-run as a gate here**; baseline 367/0/0 restated only). 

### 17.2 Official Tryton sources (official domains only; verified in pass + read-only verified; no invented capability) **[Verified; no runtime]**
- `https://www.tryton.org/download` — three-tier; PostgreSQL; releases/series; LTS; Docker; WSGI; production-ready image; packages `trytond`,`trytond_<module>`,`tryton`,`tryton-sao`,`tryton_naiad`,`tryton-chronos`,`proteus`; **`tryton-filestore-gs`,`tryton-filestore-cellar` names**; third-party not relied; SSL/proxy note in docs. 
- `https://docs.tryton.org/8.2/` ; `https://docs.tryton.org/8.2/server/index.html` ; `https://docs.tryton.org/8.2/server/topics/index.html`
- `https://docs.tryton.org/8.2/server/topics/backend_types.html`
- `https://docs.tryton.org/8.2/server/topics/setup_database.html` — create/init/update; `trytond-admin -d`; **backup + migration warnings**; per-DB module activation; per-DB language; `--activate-dependencies`; `--update-modules-list`; `--all`; admin user vs DB user.
- `https://docs.tryton.org/8.2/server/topics/start_server.html` — web WSGI `trytond.application.app`; **not Werkzeug in prod**; env `TRYTOND_*`; `TRYTOND_DATABASE_NAMES`; coroutine/gevent bus; **cron `trytond-cron -d`**; **worker `trytond-worker -d`**; `[queue] worker`; `[cron]`; static; `hostname`. (Confirmed page URL pattern.)
- `https://docs.tryton.org/8.2/server/topics/configuration.html` — `[web]`,`[database] uri/path/list/retry/timeout/minconn/maxconn/default_name`,`TRYTOND_DATABASE_URI`,`TRYTOND_APPNAME`,`TRYTOND_<SECTION>__<NAME>`,`[request]`,`[cache]`,`[cron]`,`[queue]`,`[error]`,`[ssl]`,`[session]`,`[password]`,`[attachment] filestore/store_prefix/retention_days`,`[bus]`,`[wsgi middleware]`,`num_proxies`,`X-Forwarded`,`hostname`, SSL-delegated, `database_mixins`,`table_handler_mixins`. (Doc defaults quoted **not** as capacity.)
- `https://docs.tryton.org/8.2/server/topics/logs.html` — logging configuration (`TRYTOND_LOGGING_CONFIG`,`TRYTOND_LOGGING_LEVEL`). 
- `https://docs.tryton.org/8.2/server/topics/cron.html` ; `https://docs.tryton.org/8.2/server/topics/task_queue.html` ; `https://docs.tryton.org/8.2/server/topics/bus.html` ; `https://docs.tryton.org/8.2/server/topics/triggers.html`
- `https://docs.tryton.org/8.2/server/topics/rpc.html` — JSON-RPC 1.0 + XML-RPC; `<db>/rpc/`; `common.db.login/logout`; Basic; Session; **REST added 8.0**; `rpc` suffix; no exhaustive REST; project responsibility `SRS §4.4`,`SC-029`,`OQ-005`. 
- `https://docs.tryton.org/8.2/server/topics/access_rights.html` ; `https://docs.tryton.org/8.2/server/topics/modules/index.html` ; `https://docs.tryton.org/8.2/server/topics/modules.html` ; `https://docs.tryton.org/8.2/server/modules/res/` ; `https://docs.tryton.org/8.2/modules-user-role/` ; `https://docs.tryton.org/8.2/authentication.html` ; `https://docs.tryton.org/8.2/modules-authentication-saml/` ; `https://docs.tryton.org/8.2/modules-authentication-sms` ; `https://docs.tryton.org/8.2/modules-ldap-authentication`
- `https://docs.tryton.org/8.2/modules-company/` + `https://docs.tryton.org/8.2/modules-company/design.html` — **multi-company ≠ DB-per-customer**; shared DB; not asserted tenant. 
- `https://docs.tryton.org/8.2/migration.html` ; `https://docs.tryton.org/8.2/server/releases.html` — **current 8.2.4** + **LTS 8.0** verified names (not a project version choice); per-series; **"Limit access to database from the same series"**; **no verified rollback**; no app-server clustering; log redaction; queue; security hardening; `OQ-007`,`SC-004/005`,not deciding. 
- `https://docs.tryton.org/8.2/server/topics/testing.html` ; `https://docs.tryton.org/8.2/client-rest` ; `https://docs.tryton.org/8.2/proteus` ; `https://docs.tryton.org/8.2/tryton-naiad` (name; not asserted full) ; `https://code.tryton.org/tryton` (official source; **bot-protected in Task 2.1; not re-relied**) ; `https://code.tryton.org/` ; `https://discuss.tryton.org/c/third-party-modules` (not relied as fact). 
- **No Tryton install; no live server; no DB; no tests; no runtime verification; no invented capability; `SC-033`,`SC-037`.** Full source list also in `research/tryton/... §13`. **ADR-003 unchanged; `SC-015`.**

### 17.3 Bangladesh + international references carried from read-only research (not re-fetched here; no app-server claim; no compliance) **[Verified in Task 2.3 read-only / Unverified where noted; no new source claim]**
- Bangladesh: `https://nbr.gov.bd`,`https://bangladeshcustoms.gov.bd`,`https://www.bb.org.bd`,`https://www.bfiu.org.bd`,`https://mole.gov.bd`,`https://mohfw.gov.bd`,`https://dghs.gov.bd`,`https://bgmea.com.bd`,`https://www.mygov.bd`,`https://www.ugc.gov.bd`, plus verified sub-links in Task 2.3; **no app-server requirement; no compliance claim; `SC-034–SC-037`,`OQ-018–OQ-021`,`OQ-019`,`OQ-015`,`GAP-008`,`GAP-004`,`BO-007`,`BR-015`,`AGENTS.md §7`.** International: IFRS `https://www.ifrs.org`, PCI `https://www.pcisecuritystandards.org`, HL7 `https://www.hl7.org`, FHIR `http://hl7.org/fhir/`, 1EdTech `https://www.1edtech.org`, GS1 `https://www.gs1.org` **[blocked; name]**, etc. **No app-server implication asserted; no claim.**

### 17.4 What is verified vs inferred vs unverified vs proposed here **[honesty]**
- **[Verified]** frozen text + IDs; ADR-003 verbatim + status; ADR-001/002 Accepted; **official Tryton facts fetched + read-only verified; no runtime**; Task 2.1/2.2/2.3 read-only restated. 
- **[Inferred]** deployment diagrams; operational tradeoffs; noisy-neighbor direction; isolation direction; migration plausibility; stateless-app inference; Bangladesh/international inference. 
- **[Unverified]** no capacity/perf/cost/RPO/RTO; no HA/DR measured; no hybrid classification; no verified migration/rollback; no sandbox; **no app-server security verification; no compliance; `SC-037`,`SC-022`,`SC-015`,`OQ-*`,`NFR-015`,`NFR-025`,`NFR-044`,`NFR-045`,`SC-038–040`,`SC-041`.** 
- **[Proposed]** custom SaaS capabilities §2.3; discussion §15; validation §16; classification suggestions; **no requirement; no ID; no ADR; no module; no scope.**

---

## 18. Research limitations

- **Research-only; no runtime verification; no live Tryton/PostgreSQL; no tests; no install; no DB design; no capacity test; no load test; no security audit; no legal review; no Bangladesh/international regulatory re-verification; no clinical review; no industry validation; `SC-033`,`SC-034`,`SC-037`,`SC-022`,`OQ-021`,`OQ-007`,`OQ-009`,`OQ-024`,`SC-040`,`SC-038`.** 
- **ADR-003 itself is `Proposed/Pending`; this research does not close `OQ-006`,`OQ-008`,`OQ-009`,`OQ-012`,`OQ-017`,`OQ-022–OQ-025`,`OQ-024`,`OQ-014`,`OQ-013`,`OQ-016`,`OQ-015`,`OQ-004`,`OQ-001`,`OQ-002`,`OQ-007`,`OQ-018–OQ-021`,`OQ-011`,`OQ-025`,`GAP-*`,`SC-015`,`SC-037`.** 
- **No numeric capacity/performance/cost/RPO/RTO invented;** Tryton doc *defaults* quoted as doc defaults, **not** capacity; `NFR-015`,`NFR-025`,`NFR-044`,`NFR-045`,`SC-038–SC-040`,`SC-041`,`SC-012`,`NFR-019`,`OQ-022–024`,`OQ-017`,`SRS §10.7`,ADR-003. 
- **Tryton verified at documentation level** (official pages; current 8.2.4/8.0 names; **not installed; not run; exact version not chosen `OQ-007`; `SC-004/005`; `code.tryton.org` bot-protected in Task 2.1; full module inventory not retrieved; no invented modules; `SC-033`.** 
- **"Verified Tryton capability" ≠ "project implemented" ≠ "secure by default" ≠ "compliant";** custom SaaS marked Proposed; `SC-014`,`SC-018`,`SC-022`,`SC-033`,`SC-037`,`FR-*`,`NFR-*`,`DR-*`,`RP-*`,`SC-*`,`OQ-*`,`GAP-*`. 
- **Multi-company≠tenant verified; database-per-customer verified requirement but not DB design; `ADR-002`,`SC-007/008`,`DR-*`,`SC-018`,`SC-037`.** 
- **Queue no-access-check verified; no sandbox verified; no full audit verified; no tenant RBAC verified; no HA verified; no rollback verified; `SC-018/019/021`,`SC-033`,`SC-037`,Task 2.1.** 
- **Graphify read-only; not run; not authoritative; `SC-032/033`,`OQ-011`,Task 2.2.** 
- **Task 2.3 industry research read-only; no scope approved; no app-server requirement; `GAP-001`,`OQ-001`,`SC-014`,`SC-015`,`SC-037`,`SC-034–036`,`OQ-018–021`,`GAP-008`.** 
- **No third-party claims relied for Tryton; official Tryton domains; no secrets; no compliance; `SC-010`,`SC-020`,`SC-033`,`SC-037`,`AGENTS.md`.** 
- **Single research pass; not exhaustive; no product-owner validation; `SRS §13.2`,`BRD §3`,`RTM §7`, baseline §4, `SC-037`.**

---

## 19. Exact files created or modified + explicit non-actions

### 19.1 Created (exactly one)
- **`research/architecture/APPLICATION-SERVER-TOPOLOGY-RESEARCH.md`** (this document; `D:\Erasyntech-ERP\research\architecture\APPLICATION-SERVER-TOPOLOGY-RESEARCH.md`; workspace also `/mnt/d/Erasyntech-ERP`). New `research/architecture/` directory created to hold it. Nothing else.

### 19.2 Modified (none)
- **No existing file modified.** `AGENTS.md`, `README.md`, `CLAUDE.md`, `planning/**`, `decisions/**`, `research/**` (incl. `TRYTON-...`, `GRAPHIFY-...`, `INDUSTRY-DOMAIN-RESEARCH.md`), `scripts/**`, `docs/**`, `platform/**`, `tryton-modules/**`, `graphify-out/**`, `research/architecture/` others — **untouched.** **ADR-003 not modified.** Frozen baseline not modified. `scripts/validation-report.txt` not rewritten; validator not run as a gate. 

### 19.3 Explicit non-actions
- Research + comparison only; **no architecture selected or approved**; **ADR-003 not modified; remains Proposed/Pending**; `SC-015`,`OQ-006`,`SC-037`. 
- No frozen requirement/SRS/BRD/RTM/baseline change; no new requirement or ID; no re-prioritization; no re-statusing; no acceptance change; `SRS §11.2.4`,`SRS §13.4`,`RTM §7`,`AGENTS.md §11`. 
- **No database design**; ADR-002 not modified; `SC-007`,`SC-008`,`DR-*`,`SRS §6.15`; no schema. 
- No implementation; no prototype; **no install**; no Tryton/PostgreSQL install; no `graphify`; no Graphify run; no `graphify-out/` output; no package; no secrets; no production change; `AGENTS.md §9/§11`,`SC-032/033`,`SC-010`,`SC-020`,`OQ-011`,`OQ-014`. 
- **No invented capacity/performance/cost/RPO/RTO**; no numbers; `NFR-015`,`NFR-025`,`NFR-044`,`NFR-045`,`SC-038–040`,`SC-041`,`OQ-022–024`,`OQ-017`,`SRS §10.7`,ADR-003. 
- **No compliance claim; no new industry scope; no app-server requirement created; `SC-034–037`,`OQ-018–021`,`GAP-001`,`GAP-008`,`OQ-001`,`SC-014`,`SC-037`.** 
- **Six-phase roadmap unchanged**; no Phase 3/4/5/6; no development; current phase Foundation and Architecture Planning; `AGENTS.md §13`,`README §9`,`SRS §9.4`,`SC-015`,**not starting Phase 3+**. 

---

**End of research. Not an approved decision. ADR-003 remains Proposed/Pending; next step is the decision discussion in §15 with measured evidence from §16 + ADR-003 §5 — not implementation.**
