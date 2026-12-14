# System and Tenant Architecture Research

**Project:** Erasyntech ERP
**Phase:** Phase 2 — Architecture Research
**Task:** Task 2.6 — System and Tenant Architecture Research
**Document type:** Architecture research (not an ADR, not a design specification)
**Snapshot date:** 2026-11-30
**Status:** Research complete — findings require review before any decision is recorded
**Author:** AI research agent (OpenCode), under `AGENTS.md` guidelines

---

## 1. Purpose, Scope and Compliance

### 1.1 Purpose

This document researches the **system-level and tenant-level architecture** of Erasyntech ERP:
how the platform is decomposed into major logical components, what the central SaaS control plane
owns, what a tenant ERP plane owns, how the two relate, and how tenant identity, isolation,
authorization, entitlements, failure handling, observability and customization behave across that
boundary.

It is an **evidence-gathering and analysis artifact**. It does not select a topology, does not
define a database schema, does not finalize security policy, and does not approve any architecture.

### 1.2 Scope of this task

The research covers sixteen areas, each treated in its own numbered section (§4–§19):

| § | Area |
|---|------|
| 4 | System boundaries and major logical components |
| 5 | Central SaaS Control Plane responsibilities |
| 6 | Tenant ERP Plane responsibilities |
| 7 | Control-plane ↔ tenant-plane relationship |
| 8 | Tenant identity and tenant-context propagation |
| 9 | Tenant discovery and request routing |
| 10 | Tenant lifecycle (provision, activate, suspend, deprovision) |
| 11 | Isolation boundaries and cross-tenant protection |
| 12 | Authentication, authorization and tenant-aware RBAC |
| 13 | Module entitlements and subscription enforcement boundaries |
| 14 | Shared services vs tenant-specific services |
| 15 | Internal and external integration boundaries |
| 16 | Failure isolation and recovery |
| 17 | Observability and audit boundaries |
| 18 | Customer customization boundaries |
| 19 | Security threats and trust boundaries |

### 1.3 Explicit exclusions (compliance statement)

This document deliberately does **not**:

- Define database schemas, tables, columns, indexes or ERDs. Control-plane and tenant-plane
  responsibilities are described as *responsibility domains*, not as data models.
- Select an application-server topology. The options A (shared), B (dedicated) and C (hybrid)
  remain open under `OQ-006` and ADR-003 (`Proposed`). Where this document discusses routing or
  failure isolation it states which conclusions hold **for all three options** and which are
  topology-dependent.
- Modify `ADR-001`, `ADR-002` or `ADR-003`. ADR-002 (Database per Customer) and ADR-001 (Hybrid
  Onboarding) are treated as **accepted constraints**; ADR-003 is treated as `Proposed`.
- Change the frozen BRD, SRS, RTM or any requirement identifier. Requirement IDs are cited exactly
  as they appear in the baseline.
- Finalize security policies, authentication mechanisms, encryption choices or credential
  management. These remain under `OQ-013`, `OQ-014`, `OQ-016`.
- Invent numeric capacity, performance, availability, SLA, RPO or RTO targets. The SRS (§10.7) and
  `NFR-015`, `NFR-025`, `NFR-044`, `NFR-045` state that no such values are approved. This document
  therefore contains **no numbers of that kind**, and flags every such gap as unresolved.
- Install Tryton, install Graphify, run Graphify, or produce executable code.
- Alter the six-phase roadmap or begin Phase 3–6 work.

### 1.4 Evidence classification

Every substantive finding carries exactly one tag:

| Tag | Meaning |
|-----|---------|
| **[Verified]** | Stated by an official Tryton source (documentation, module design page) or by a frozen project document, and read directly during this research. |
| **[Inferred]** | A reasoned conclusion drawn from verified facts plus stated project constraints. Not directly stated by any source. |
| **[Unverified]** | Plausible and commonly claimed, but **not** confirmed against an official source in this research. Must be validated before it is relied upon. |
| **[Proposed]** | A design direction or option suggested by this research. Requires a decision to become binding. |

A single sentence may carry a tag that governs the whole statement. Where a statement mixes
verified fact and inference, it is split or explicitly qualified.

### 1.5 Inputs read for this research

| Input | Use |
|-------|-----|
| `AGENTS.md` | Project constraints, restrictions, storage policy, development rules |
| `README.md` | Repository layout and document conventions |
| `planning/vision/PRODUCT-VISION-AND-SCOPE.md` | Product identity, target industries, SaaS intent |
| `planning/requirements/BUSINESS-REQUIREMENTS-DOCUMENT.md` | `BR-001`–`BR-015`, `BRule-001`–`BRule-007` |
| `planning/requirements/REQUIREMENTS-BASELINE-RECORD.md` | Frozen baseline, change control |
| `planning/requirements/SOFTWARE-REQUIREMENTS-SPECIFICATION.md` | `FR`, `NFR`, `DR`, `RP`, `AC`, `SC`, `OQ` identifiers |
| `planning/requirements/REQUIREMENTS-TRACEABILITY-MATRIX.md` | BR→FR/NFR/DR/RP/AC mapping, `GAP-001`–`GAP-008` |
| `decisions/architecture-decisions/ADR-001-customer-onboarding-model.md` | Accepted hybrid onboarding |
| `decisions/architecture-decisions/ADR-002-database-per-customer.md` | Accepted database-per-customer, control DB scope |
| `decisions/architecture-decisions/ADR-003-application-server-architecture.md` | `Proposed`; treated as unselected |
| `research/tryton/TRYTON-CAPABILITY-RESEARCH.md` | Verified Tryton 8.2 capability baseline (Task 2.1) |
| `research/architecture/ADR-003-DECISION-READINESS-REVIEW.md` | Evidence model, verified-gap list |
| `research/architecture/APPLICATION-SERVER-TOPOLOGY-RESEARCH.md` | Request flow, tenant-router analysis, shared/dedicated comparison |
| Tryton 8.2 official documentation (see §22) | Direct verification of specific claims used below |

Verified Tryton facts established in Task 2.1 are **restated with citation, not re-derived**.
No Tryton runtime was available, and none was installed, so no claim in this document rests on
runtime observation.

### 1.6 Architecture vocabulary used in this document

To keep the analysis precise and independent of implementation choice, the following terms are
used consistently:

- **Control Plane** — the central SaaS management system that owns customer, tenant, subscription
  and entitlement state, and orchestrates provisioning. One per platform.
- **Tenant ERP Plane** — the ERP runtime serving exactly one customer's business data. One per
  tenant, per ADR-002.
- **Tenant** — the unit of isolation and of commercial subscription. In this project a tenant
  corresponds to one customer database.
- **Company** — a Tryton business entity inside a tenant database. **A Tryton company is not a
  tenant.** This distinction is load-bearing throughout §11.
- **Tenant context** — the set of facts (tenant identifier, database binding, entitlement set,
  acting user) that determines which tenant's data a request may touch.
- **Trust boundary** — a line across which data or authority must be re-established rather than
  assumed.

---

## 2. Executive Summary

### 2.1 Headline findings

1. **The platform is structurally two planes, not one.** The control plane is a custom SaaS
   application; the tenant plane is Tryton. Tryton provides **no** control-plane capability
   **[Verified]** — there is no tenant registry, no central customer catalogue, no provisioning
   orchestrator, no subscription engine. The entire control plane is custom work.
2. **Tryton's multi-database support is the load-bearing primitive** that makes ADR-002 practical
   **[Verified]**: one server process family can serve many named databases, each with its own
   modules, its own `trytond-admin` initialisation, and its own cron/worker processes. This is
   *database multiplexing*, not *multi-tenancy*.
3. **Multi-tenancy must be assembled, not enabled.** Tryton has **no multi-tenant mode**
   **[Verified]**. `company` is a within-database business dimension, not a tenancy boundary, and
   multi-company records live in one shared database **[Verified]**. Any tenant isolation guarantee
   is a property of the *deployment + routing + credential* design, not of a Tryton feature.
4. **Tenant-context propagation is the single highest-risk design area.** Because Tryton identifies
   the target database per connection and then trusts the resulting session, the correctness of
   isolation depends on the control plane and router *never* allowing a session bound to tenant A
   to serve a request authorised for tenant B **[Inferred]**.
5. **Tryton's access-control model is a within-tenant control, not a tenant control.** Its five-level
   model is genuinely strong *inside* a database **[Verified]**, but model access is default-open
   unless explicitly restricted, and queued tasks bypass access checks at execution **[Verified]**.
   Neither behaviour is tenant-aware.
6. **Entitlement enforcement has no Tryton equivalent.** Module activation is per-database
   **[Verified]**, which gives a *coarse* enforcement lever, but subscription state, plan tiers and
   entitlement expiry are entirely custom **[Verified absent]**.
7. **Custom modules are fully privileged in-process code.** There is no sandbox **[Verified]**.
   Customer-specific customization therefore inherits the tenant-isolation risk profile of the
   tenant plane itself — it can read anything the tenant database holds.
8. **No verified high-availability, clustering or audit product exists in Tryton** **[Verified
   absent]**. Logging exists and supports redaction **[Verified]**, but logging is not audit.
   Failure isolation and auditability are therefore predominantly custom responsibilities.
9. **Several conclusions are topology-independent** and can be recorded now; others must wait for
   `OQ-006`/ADR-003. §7.4 and §20.2 separate them explicitly.

### 2.2 What is safe to conclude now

- The control plane is a separate custom system with its own trust boundary **[Inferred from
  verified Tryton absence + ADR-002]**.
- Tenant isolation is enforced by *database separation plus connection discipline*, not by any
  Tryton tenant feature **[Inferred]**.
- Tenant-aware RBAC must be split: **coarse authorization** at the control plane, **fine-grained
  authorization** inside each tenant database via Tryton groups and record rules **[Proposed]**.
- Entitlement enforcement must be custom, with Tryton module activation as one (insufficient)
  enforcement point **[Proposed]**.
- Audit must be custom or assembled from third-party components; Tryton logging cannot be
  presented as an audit trail **[Inferred]**.

### 2.3 What must not be concluded yet

Application-server topology, credential distribution mechanism, tenant-context transport format,
identity provider choice, secret store, retention periods, RPO/RTO, and SLA figures are all
**unresolved** and are listed in §21.

---

## 3. Method and Limitations

### 3.1 Method

1. Read the frozen baseline and accepted ADRs to fix the constraint set.
2. Restate the verified Tryton capability baseline from Task 2.1 rather than re-deriving it.
3. For each of the sixteen areas, verify specific claims against official Tryton 8.2 documentation
   where the claim is about Tryton behaviour.
4. Separate, for each area, what Tryton already provides from what must be built.
5. Map each area to frozen requirement identifiers.
6. Record risks, dependencies and unresolved questions; classify each finding.

### 3.2 Limitations

- **No runtime verification.** Tryton was not installed; Graphify was not installed or run. All
  Tryton claims are documentation-based.
- **Documentation granularity.** Tryton documentation is thorough on mechanisms (access rights,
  RPC, configuration) but silent on SaaS operation at scale. Absence of documentation is recorded
  as **absence of verified capability**, not as proof of impossibility.
- **Topology undecided.** Because ADR-003 is `Proposed`, several analyses are conditional. Where a
  conclusion depends on topology it is labelled as such rather than assumed.
- **No numeric targets exist.** Capacity, performance, availability, SLA, RPO and RTO are
  explicitly unapproved, so this research cannot size or validate anything against a target.
- **Commercial modules not assessed.** Tryton's paid/partner ecosystem was not evaluated; only
  documented core and standard modules are referenced.

---

## 4. Area 1 — System Boundaries and Major Logical Components

### 4.1 Conceptual architecture

The platform decomposes into **two planes and one shared edge**, with explicit boundaries between
them. This decomposition is **[Proposed]** as a *research frame*; it is not an approved design.

**Plane 1 — SaaS Control Plane (custom).**
Owns everything that is *platform-wide and commercial*: customer registry, tenant registry,
subscription and plan state, module entitlements, provisioning orchestration, platform-level
identity mapping, platform audit, and the operator console. It has **no business transactions**
of its own — it never holds a customer's sales orders, stock or ledger entries.

**Plane 2 — Tenant ERP Plane (Tryton).**
Owns everything that is *one customer's business operation*: master data, transactions, workflows,
reports, tenant users and tenant-level roles. One plane instance per tenant, backed by one tenant
database per ADR-002.

**Shared edge — Request and identity ingress.**
The narrow band where external traffic is authenticated, resolved to a tenant, and bound to a
tenant session. It is the only place where "which tenant is this?" is answered.

Additionally there are **cross-plane support capabilities** that are neither plane: artifact
distribution (module packages), secret/credential delivery, telemetry aggregation, and backup
orchestration. These are logically separate even if physically co-hosted.

### 4.2 Component inventory (logical, not deployable)

| # | Logical component | Plane | Primary responsibility | Classification |
|---|-------------------|-------|------------------------|----------------|
| C1 | Customer Registry | Control | Customer identity, contacts, contracts | **[Proposed]** |
| C2 | Tenant Registry | Control | Tenant ↔ database binding, lifecycle state | **[Proposed]** |
| C3 | Subscription & Plan Manager | Control | Plans, billing state, renewal | **[Proposed]** |
| C4 | Entitlement Manager | Control | Which modules/limits a tenant may use | **[Proposed]** |
| C5 | Provisioning Orchestrator | Control | Create/initialise/suspend/destroy tenant databases | **[Proposed]** |
| C6 | Tenant Router / Resolver | Edge | Map request → tenant → database | **[Proposed]** |
| C7 | Platform Identity Service | Edge | Authenticate platform and tenant users | **[Proposed]** |
| C8 | Operator Console | Control | Staff administration of tenants | **[Proposed]** |
| C9 | Platform Audit Store | Control | Immutable record of privileged actions | **[Proposed]** |
| C10 | Tenant Tryton Server | Tenant | ERP application runtime | Tryton **[Verified]** |
| C11 | Tenant Database | Tenant | Business data | PostgreSQL **[Verified stack]** |
| C12 | Tenant Background Processors | Tenant | `ir.cron`, `ir.queue` execution | Tryton **[Verified]** |
| C13 | Tenant Filestore | Tenant | Attachments/documents | Tryton **[Verified]** |
| C14 | Module Artifact Repository | Support | Versioned module packages | **[Proposed]** |
| C15 | Telemetry Aggregator | Support | Logs/metrics collection across tenants | **[Proposed]** |
| C16 | Backup Orchestrator | Support | Per-tenant backup coordination | **[Proposed]** |

### 4.3 Verified Tryton capabilities relevant to boundaries

- Tryton is a **three-tier architecture** (client, application server, database) **[Verified —
  Task 2.1]**. The application server (`trytond`) is the only tier that holds business logic, and
  clients speak RPC/JSON-RPC/XML-RPC to it.
- `trytond` serves **multiple named databases from one server process family** **[Verified —
  `configuration.html`, `rpc.html`, `backend.html`]**. A database is addressed by name in the RPC endpoint path
  (`<db>/rpc`) or by the client's database selection, and the server exposes `database.list` to
  enumerate the databases it serves.
- The set of databases a server will serve is controlled by configuration, including
  `TRYTOND_DATABASE_NAMES` **[Verified — `start_server.html`]**. This is a real, usable boundary
  control and the closest thing Tryton has to a tenant allow-list.
- Each database has its **own module set**, initialised per database by `trytond-admin`
  **[Verified — `setup_database.html`]**.
- Each database gets its **own cron and worker processes**, started per database
  (`trytond-cron -d <db>`, `trytond-worker -d <db>`) **[Verified — `cron.html`, `task_queue.html`,
  `start_server.html`]**.
- Tryton has **no component that resembles C1–C9** **[Verified absence]**. There is no tenant
  registry, no subscription model, no entitlement engine, no provisioning API, no operator console
  for platform staff, and no platform-level audit store.

### 4.4 Custom SaaS vs Tryton split

| Capability | Provided by Tryton? | Owner |
|---|---|---|
| Business data model, workflows, reports | Yes, extensively **[Verified]** | Tryton |
| Per-database module activation | Yes **[Verified]** | Tryton |
| Per-database access rights, groups, record rules | Yes **[Verified]** | Tryton |
| Multi-database serving from one server | Yes **[Verified]** | Tryton |
| Tenant registry / customer catalogue | **No** | Custom |
| Tenant ↔ database binding record | **No** | Custom |
| Subscription and plan management | **No** | Custom |
| Entitlement evaluation and enforcement | **No** | Custom |
| Provisioning orchestration | **No** | Custom |
| Tenant resolution / routing | **No** | Custom |
| Platform operator console | **No** | Custom |
| Platform-level audit | **No** | Custom |
| Cross-tenant telemetry aggregation | **No** | Custom |

**Conclusion.** The component boundary is unusually clean: **Tryton is the tenant plane and nothing
else.** Every platform-wide concern is custom. This is the most important structural finding of
this research, because it means the tenant-isolation guarantee cannot be inherited from the ERP
framework — it must be engineered and tested by this project.

### 4.5 Risks and dependencies

| ID | Risk / dependency | Classification |
|---|---|---|
| R4-1 | Control plane becomes a single point of failure for all tenants if it also sits in the request path | **[Inferred]** |
| R4-2 | Boundary erosion: business logic leaking into the control plane, or platform logic into tenant modules, would break isolation assumptions | **[Inferred]** |
| R4-3 | Component count is large; each custom component is code this project must build, secure and operate | **[Inferred]** |
| D4-1 | Depends on `OQ-006` / ADR-003 for how components are physically deployed | **[Unverified]** |
| D4-2 | Depends on `OQ-008` for the control↔tenant integration contract | **[Unverified]** |

### 4.6 Requirement mapping

`FR-001`–`FR-015` (SaaS management, registration, provisioning), `SC-007`–`SC-012` (database and
tenant separation), `NFR-001`–`NFR-010` (architecture and modularity), `BR-001`–`BR-005`,
`BRule-001` (customer isolation), `BRule-003` (industry packages), `GAP-001`–`GAP-008`.

---

## 5. Area 2 — Central SaaS Control Plane Responsibilities

### 5.1 Conceptual architecture

The control plane is the **authority of record for platform facts**: who the customers are, which
tenants exist, what each tenant is entitled to, and what lifecycle state each tenant is in. It is
**not** the authority for business facts.

Three properties follow from this and should be treated as architectural invariants **[Proposed]**:

1. **Authority, not participation.** The control plane decides; it does not transact. It must not
   need to read tenant business tables to do its job.
2. **Deny-by-default issuance.** A tenant capability is available only because the control plane
   issued it, never because a default permitted it.
3. **Reconstructability.** Control-plane state must be reconstructable and auditable independently
   of tenant databases, so a lost tenant database cannot erase the commercial record, and a
   corrupted control plane cannot silently orphan tenants.

### 5.2 Responsibility catalogue

| Responsibility | Description | Tryton support | Classification |
|---|---|---|---|
| Customer registration | Onboard a customer organisation per ADR-001 | None | **[Proposed]** |
| Tenant registry | Authoritative tenant list with lifecycle state | None | **[Proposed]** |
| Tenant ↔ database binding | Which database serves which tenant | None (databases are configured, not registered) | **[Proposed]** |
| Plan / subscription state | Which commercial plan is active | None | **[Proposed]** |
| Entitlement computation | Effective module and limit set | None | **[Proposed]** |
| Provisioning orchestration | Create database, initialise modules, seed data | Partial: `trytond-admin` exists **[Verified]** but orchestration does not | **[Proposed]** |
| Deprovisioning orchestration | Suspend, archive, destroy | None | **[Proposed]** |
| Platform identity | Staff accounts, tenant-owner accounts | None | **[Proposed]** |
| Tenant user mapping | Which person belongs to which tenant(s) | None | **[Proposed]** |
| Operator console | Staff workflows | None | **[Proposed]** |
| Platform audit | Privileged action trail | None | **[Proposed]** |
| Billing integration | External billing system linkage | None | **[Proposed]** |
| Notification of lifecycle events | Emails, webhooks | Tryton has bus/notifications **inside** a database **[Verified]**; not cross-tenant | **[Proposed]** |

### 5.3 Verified Tryton capabilities relevant to the control plane

**There are none.** This is the clearest verified gap in the entire research.

Specifically verified as **absent**:

- No tenant registry or customer catalogue **[Verified absence]**.
- No subscription, plan, pricing or billing model **[Verified absence]**.
- No entitlement engine **[Verified absence]**.
- No provisioning API — `trytond-admin` is a **command-line per-database tool**, not a service
  **[Verified — `setup_database.html`]**.
- No platform-level operator console distinct from the ERP client **[Verified absence]**.
- No cross-database query or reporting facility: a Tryton session is bound to one database
  **[Verified — `rpc.html`]**.

What Tryton *does* provide that the control plane can **call**:

- `trytond-admin` for database initialisation and module updates **[Verified]**.
- `database.list` on the RPC interface to confirm which databases exist **[Verified — official
  trytond source, see the `common.db.list` row in §22.1; not documented in the 8.2 docs]**.
- `TRYTOND_DATABASE_NAMES` to constrain the served database set **[Verified]**.
- Per-database module activation via `ir.module` **[Verified]**.
- A server-side authentication service registry, `register_authentication_service`, allowing custom
  authentication mechanisms to be plugged in **[Verified — Task 2.1]**.

### 5.4 Custom SaaS vs Tryton split

**All of §5.2 is custom.** The control plane is 100% project-built. Tryton contributes only
*invocable primitives* (admin CLI, database list, module activation), and even those require the
project to build the orchestration, idempotency, retry and verification around them **[Inferred]**.

The practical consequence: the control plane is where the majority of this project's *platform*
engineering effort will land, and it is where most of the platform's security surface lives
**[Inferred]**.

### 5.5 Risks and dependencies

| ID | Risk / dependency | Classification |
|---|---|---|
| R5-1 | Control-plane compromise is a **platform-wide** compromise: it can bind tenants to wrong databases or grant entitlements | **[Inferred]** |
| R5-2 | Control-plane outage may block new logins or provisioning even while existing tenants run — severity depends on topology (`OQ-006`) | **[Inferred]** |
| R5-3 | Provisioning must be idempotent and resumable; partial provisioning can leave orphan databases | **[Proposed]** |
| R5-4 | Control-plane data is commercially sensitive and cross-tenant by nature; its own access control must be at least as strong as tenant isolation | **[Inferred]** |
| D5-1 | Requires a decision on control-plane data store — not selected, not researched here | **[Unverified]** |
| D5-2 | Requires `OQ-008` integration contract | **[Unverified]** |
| D5-3 | Requires `OQ-014` credential handling for databases the control plane provisions | **[Unverified]** |

### 5.6 Requirement mapping

`FR-001`–`FR-015`, `FR-030`–`FR-040` (module/subscription), `FR-065`–`FR-068` (audit),
`SC-007`–`SC-012`, `DR-001`–`DR-013`, `RP-009`–`RP-018`, `AC-005`–`AC-010`, `OQ-008`, `OQ-012`,
`OQ-014`, `GAP-002`, `GAP-003`.

---

## 6. Area 3 — Tenant ERP Plane Responsibilities

### 6.1 Conceptual architecture

A tenant ERP plane is a **complete, self-sufficient ERP instance for exactly one customer**,
satisfying ADR-002's database-per-customer decision. Its responsibilities are the business
responsibilities of the product: master data, transactions, workflows, reporting, tenant users,
tenant roles, tenant configuration and tenant-specific customization.

Two properties matter architecturally:

1. **Sufficiency.** A tenant plane must be able to operate its business without the control plane
   being available for every transaction. The control plane governs *access to the plane*, not the
   *operation of the plane* **[Proposed]**.
2. **Opacity to other tenants.** A tenant plane must have no knowledge of, and no channel to, any
   other tenant plane **[Proposed]**.

### 6.2 Responsibility catalogue

| Responsibility | Description | Tryton support | Classification |
|---|---|---|---|
| Business master data | Parties, products, accounts, employees | Extensive **[Verified]** | Tryton |
| Transactions | Sales, purchase, stock, accounting, HR | Extensive **[Verified]** | Tryton |
| Workflows | States, wizards, validations | Extensive **[Verified]** | Tryton |
| Reporting | Reports, exports | Extensive **[Verified]** | Tryton |
| Tenant users | Users inside this tenant | `res.user` **[Verified]** | Tryton |
| Tenant roles / groups | Authorization inside the tenant | Groups, roles, record rules **[Verified]** | Tryton |
| Tenant configuration | Company, currency, tax, locale | `company`, configuration modules **[Verified]** | Tryton |
| Tenant localization | Language, timezone, regional rules | i18n support **[Verified]** | Tryton |
| Tenant attachments | Documents | Filestore **[Verified]** | Tryton |
| Tenant background jobs | Scheduled and queued work | `ir.cron`, `ir.queue`, `trytond-worker` **[Verified]** | Tryton |
| Tenant notifications | In-app messaging | Bus **[Verified]** | Tryton |
| Tenant-specific customization | Customer extensions | Module extension mechanisms **[Verified]** | Tryton + project discipline |
| Entitlement *enforcement* point | Which modules are active here | `ir.module` per database **[Verified]** | Tryton (mechanism) + custom (policy) |
| Tenant audit trail | Who changed what inside the tenant | **No verified audit product** | Custom |

### 6.3 Verified Tryton capabilities relevant to the tenant plane

The tenant plane is where Tryton is strongest. Verified capabilities include:

- **Full three-tier ERP runtime** with server-side business logic **[Verified — Task 2.1]**.
- **Five-level access control**: model access via `_check_access`/`RPC.check_access`, field-level
  restrictions, `__access__` declarations, record rules, and company scoping
  **[Verified — `access_rights.html`, `ref/models.html`, `modules-company/design.html`]**.
- **Groups and roles**: `res.group` for group-based rights, and the `user_role` module to assign
  roles (sets of groups) to users, optionally time-bounded **[Verified — `modules-user-role/`,
  `server/modules/res/design.html`]**.
- **Multi-company inside one database**: the `company` module makes Company a Party and scopes
  records by company **[Verified — `modules-company/design.html`]**. **Critically, multi-company is
  a within-database partition, not a tenancy boundary** — all companies in a multi-company setup
  share one database and one server **[Verified]**.
- **Per-database module set**, activated and updated per database **[Verified —
  `setup_database.html`, `modules/index.html`]**.
- **Per-database scheduled and queued execution** with dedicated processes
  **[Verified — `start_server.html`, `cron.html`, `task_queue.html`]**.
- **Attachments/filestore** held outside the database **[Verified — Task 2.1]**.
- **Logging with redaction support** **[Verified — `ref/tools/logging.html`]**.
- **REST support in 8.0+** alongside JSON-RPC/XML-RPC **[Verified — Task 2.1, `releases.html`]**.

Verified **limitations** of the tenant plane:

- **Model access is default-open unless configured** **[Verified — `access_rights.html`]**. A new
  model with no explicit rules is broadly accessible; security is opt-in per model.
- **Queued tasks bypass access checks at execution** **[Verified — `task_queue.html`]**. Work that
  runs in a worker does not re-evaluate the submitting user's rights.
- **Custom modules execute in-process with full server privileges; there is no sandbox**
  **[Verified absence]**.
- **No verified application-server clustering or HA** **[Verified absence — Task 2.1]**.
- **No verified full audit product**; logging is not an audit trail **[Verified absence]**.
- **Migration is per-series with no verified rollback** **[Verified — Task 2.1]**.
- **Filestore is separate from the database backup** **[Verified — Task 2.1]**.

### 6.4 Custom SaaS vs Tryton split

| Tenant-plane responsibility | Tryton | Custom |
|---|---|---|
| Business functionality | ✅ | — |
| Within-tenant authorization | ✅ mechanism | Policy design |
| Module activation mechanism | ✅ | Entitlement policy |
| Tenant user administration UI | ✅ | Provisioning of initial admin |
| Tenant audit trail | ❌ | ✅ |
| Tenant backup/restore orchestration | ❌ (DB tooling only) | ✅ |
| Tenant health reporting to platform | ❌ | ✅ |
| Tenant onboarding data seeding | ❌ | ✅ |
| Tenant-specific module distribution | ❌ | ✅ |

### 6.5 Risks and dependencies

| ID | Risk / dependency | Classification |
|---|---|---|
| R6-1 | Default-open model access means a missing rule is a silent hole, not an error | **[Verified]** |
| R6-2 | Background workers bypass access checks, so queued work can exceed the submitter's rights | **[Verified]** |
| R6-3 | Custom modules are unsandboxed and can read the entire tenant database | **[Verified]** |
| R6-4 | Filestore and database can drift out of sync across backup/restore | **[Verified]** |
| R6-5 | No verified rollback path for a failed upgrade within a tenant | **[Verified]** |
| D6-1 | Depends on module artifact distribution design (`OQ-012`) | **[Unverified]** |
| D6-2 | Depends on backup/DR decisions (`OQ-017`) | **[Unverified]** |

### 6.6 Requirement mapping

`FR-016`–`FR-029` (user and access management), `FR-041`–`FR-057` (ERP functionality and
customization), `FR-065`–`FR-068` (audit), `SC-017`–`SC-022` (security boundaries),
`DR-018`, `DR-024`–`DR-028`, `DR-044`–`DR-049`, `RP-023`–`RP-030`, `AC-016`–`AC-017`,
`NFR-041`–`NFR-050`, `BRule-005` (authorization), `BRule-007` (customization safety).

---

## 7. Area 4 — Control-Plane ↔ Tenant-Plane Relationship

### 7.1 Conceptual architecture

The relationship is best described as **governance, not federation**. The control plane governs
the tenant plane's *existence, entitlement and accessibility*; it does not participate in the
tenant plane's *transactions*.

Four interaction classes exist **[Proposed]**:

| Class | Direction | Purpose | Timing |
|---|---|---|---|
| **Command** | Control → Tenant | Provision, activate, suspend, upgrade, deprovision | Discrete, orchestrated |
| **Assertion** | Control → Edge | "Tenant T may be served; user U may enter T" | Per request/session |
| **Report** | Tenant → Control | Health, version, usage, error signals | Periodic |
| **Query** | Control → Tenant (read-only, privileged) | Support diagnostics under authorisation | Exceptional, audited |

Crucially, **assertion is not a query.** The edge must be able to decide whether to admit a request
without asking the tenant database to describe itself **[Proposed]**. Otherwise the tenant database
becomes part of the authentication path and its availability becomes a login dependency.

### 7.2 The authority chain

The relationship can be expressed as a strict chain, where each link may only narrow the previous
one **[Proposed]**:

```
Customer (commercial identity)
   └── Tenant (isolation unit, ADR-002 database)
         └── Subscription / Plan
               └── Entitlements (which modules, which limits)
                     └── Tenant users (who may act inside the tenant)
                           └── Tryton groups / record rules (what they may do)
```

The chain's key property: **authority only flows downward and only narrows.** No tenant user can
widen their own entitlement; no tenant administrator can grant a module the subscription does not
include; no control-plane operator can silently widen a tenant's data scope without an audit
record **[Proposed]**.

### 7.3 Coupling analysis

| Coupling dimension | Tight coupling (undesirable) | Loose coupling (preferred) | Classification |
|---|---|---|---|
| Runtime | Tenant login requires live control-plane call per request | Tenant login validated against a cached/signed assertion with bounded lifetime | **[Proposed]** |
| Data | Control plane reads tenant business tables | Control plane holds only platform facts | **[Proposed]** |
| Schema | Shared schema across planes | No shared schema; separate stores | **[Proposed]** |
| Version | Control plane and tenant must deploy together | Independent versioning with a compatibility contract | **[Proposed]** |
| Failure | Control-plane outage stops all tenant work | Tenant work continues; only new entry/provisioning affected | **[Proposed]** |

### 7.4 Topology-independent vs topology-dependent conclusions

Because ADR-003 is `Proposed`, this distinction is essential.

**Topology-independent (safe to record now):**

- The control plane must never store tenant business data **[Inferred]**.
- The authority chain must narrow downward only **[Proposed]**.
- Tenant context must be established before any tenant data access **[Inferred]**.
- Cross-plane calls must be authenticated and auditable in both directions **[Proposed]**.
- Tenant-plane unavailability must not corrupt control-plane state **[Proposed]**.

**Topology-dependent (defer to ADR-003 / `OQ-006`):**

- Whether the control plane shares a process/host with tenant planes.
- Whether the control plane is in the request path for every login or only for session issuance.
- How credentials for tenant databases are delivered to the serving process.
- Whether a control-plane failure can take tenant planes down with it.
- Whether network segmentation between planes is available.

### 7.5 Risks and dependencies

| ID | Risk / dependency | Classification |
|---|---|---|
| R7-1 | If the control plane sits in the per-request path, it becomes a shared fate domain for all tenants | **[Inferred]** |
| R7-2 | If assertions are cached, revocation latency becomes a security parameter that must be defined | **[Proposed]** |
| R7-3 | Bidirectional trust without mutual authentication invites spoofed "reports" and spoofed "commands" | **[Inferred]** |
| R7-4 | A "query" channel for support access is a privileged backdoor and must be audited and time-bounded | **[Proposed]** |
| D7-1 | `OQ-008` — control↔tenant integration contract | **[Unverified]** |
| D7-2 | `OQ-016` — support access policy | **[Unverified]** |

### 7.6 Requirement mapping

`FR-001`–`FR-015`, `SC-007`–`SC-012`, `SC-017`–`SC-022`, `DR-001`–`DR-013`, `DR-044`–`DR-049`,
`RP-009`–`RP-018`, `AC-043`–`AC-047`, `OQ-008`, `OQ-016`.

---

## 8. Area 5 — Tenant Identity and Tenant-Context Propagation

### 8.1 Conceptual architecture

This is the **most security-critical area** in the document. Everything else in tenant isolation
reduces to one question: *can the system ever serve a request with the wrong tenant context?*

Tenant context has four parts **[Proposed]**:

| Part | Meaning | Source of truth |
|---|---|---|
| `tenant_id` | Which tenant the request belongs to | Control plane |
| `database` | Which physical database serves that tenant | Control plane (tenant registry) |
| `principal` | Who is acting (platform user, tenant user, service) | Identity service |
| `entitlements` | What that tenant may use | Entitlement manager |

A request is safe only if all four are **derived server-side** and are mutually consistent. Any
part supplied by the client and trusted without server-side validation is a vulnerability
**[Inferred — directly reflects `AGENTS.md` §4: "Never trust a client-provided tenant identifier
without server-side authorization"]**.

### 8.2 Propagation model

Three candidate propagation models exist **[Proposed]**:

| Model | How context travels | Strength | Weakness |
|---|---|---|---|
| **A. Path/authority-derived** | Tenant encoded in hostname or path; server resolves to tenant | Simple, cacheable, visible in logs | Requires strict hostname/path validation; shared hostnames are risky |
| **B. Token-derived** | Signed token carries tenant; server verifies signature | Tamper-evident, works across services | Requires key management and short lifetimes; revocation complexity |
| **C. Session-bound** | Context fixed at authentication and held server-side | Strongest against client tampering | Requires sticky sessions or shared session store; conflicts with stateless scaling |

None is selected. The choice interacts directly with `OQ-006` and `OQ-013` and must not be made in
this document.

### 8.3 Verified Tryton behaviour

- A Tryton session is **bound to one database for its lifetime** **[Verified — `rpc.html`]**. The
  database is selected at connection/authentication time, and subsequent RPC calls execute against
  that database.
- The server serves **only the databases listed in its configuration**
  (`TRYTOND_DATABASE_NAMES`) **[Verified — `start_server.html`]**. This is a genuine server-side
  allow-list and should be treated as a defence-in-depth control, not as the primary isolation
  mechanism.
- `database.list` exposes the served database names **[Verified — `backend.html`,
  `configuration.html`]**. This is an
  information-disclosure consideration: the existence of tenant databases may be enumerable
  **[Inferred]**.
- Tryton has **no concept of a tenant identifier** distinct from a database name **[Verified
  absence]**. There is no tenant claim in the session, no tenant header, no tenant-aware context
  object.
- Authentication services are pluggable via `register_authentication_service`, and SAML, SMS and
  LDAP authentication modules exist **[Verified — `authentication.html`, Task 2.1]**. These
  authenticate a *user within a database*; they do not carry tenancy.

### 8.4 The propagation contract that must be built

Because Tryton provides no tenant context, the project must define and enforce a contract
**[Proposed]**:

1. **Single resolution point.** Exactly one component (C6) maps an inbound request to a tenant.
   No other component may infer a tenant independently.
2. **Server-side derivation.** The tenant is derived from a server-validated fact (hostname,
   token signature, or session), never from a client-supplied field alone.
3. **Binding, not parameter passing.** Once resolved, the tenant is *bound* to the session. Downstream
   code receives a bound session, not a `tenant_id` argument it could get wrong.
4. **Fail closed.** If tenant resolution is ambiguous, missing, or inconsistent, the request is
   rejected. There is no "default tenant".
5. **No context switching mid-request.** A request may not change tenants. Any operation that must
   touch two tenants is a control-plane operation, not a tenant request.
6. **Auditability.** Every resolution decision is logged with the resolved tenant, the evidence
   used, and the outcome.

Point 5 deserves emphasis: **the absence of a legitimate cross-tenant request path is itself a
security control** **[Proposed]**. If no code path can address two tenants, many classes of
confused-deputy bugs cannot occur.

### 8.5 Risks and dependencies

| ID | Risk / dependency | Classification |
|---|---|---|
| R8-1 | Tenant ID taken from a client parameter (header, body, cookie) without validation — direct cross-tenant read/write | **[Inferred]** |
| R8-2 | Session reuse across tenants (e.g. pooled connections, cached sessions keyed incorrectly) | **[Inferred]** |
| R8-3 | Connection pooling that reuses a database connection without resetting session state | **[Inferred — Tryton pooling knobs are per-process, `configuration.html`]** |
| R8-4 | `database.list` enumeration reveals tenant existence | **[Inferred]** |
| R8-5 | Multi-tenant users (one person, several tenants) create context-confusion opportunities | **[Proposed]** |
| R8-6 | Background jobs have no user session, so tenant context must be carried explicitly into the worker | **[Inferred from verified access-check bypass]** |
| D8-1 | `OQ-013` — authentication/identity approach | **[Unverified]** |
| D8-2 | `OQ-006` — topology determines whether session affinity is available | **[Unverified]** |

### 8.6 Requirement mapping

`SC-007`–`SC-012`, `SC-017`–`SC-022`, `FR-016`–`FR-025`, `DR-024`–`DR-028`, `RP-023`–`RP-030`,
`AC-016`–`AC-017`, `NFR-041`–`NFR-046`, `BRule-001`, `OQ-013`.

---

## 9. Area 6 — Tenant Discovery and Request Routing

### 9.1 Conceptual architecture

Tenant discovery answers *"which tenant does this request belong to?"*; routing answers *"which
database/process serves it?"*. They are separable and should be separated **[Proposed]**.

| Step | Question | Output | Must be |
|---|---|---|---|
| 1. Identify | Which tenant is addressed? | Candidate tenant | Deterministic |
| 2. Validate | Is that tenant active and entitled? | Admitted / rejected | Fail-closed |
| 3. Resolve | Which database serves it? | Database binding | Authoritative |
| 4. Bind | Open/bind a session to that database | Bound session | Isolated |
| 5. Record | Log the decision | Audit entry | Complete |

### 9.2 Discovery mechanisms compared

| Mechanism | Example | Pros | Cons | Classification |
|---|---|---|---|---|
| Subdomain per tenant | `acme.erp.example` | Clean isolation, TLS per tenant, cache-friendly | Wildcard DNS/TLS management; enumeration | **[Proposed]** |
| Path prefix | `/t/acme/...` | Simple, single cert | Path rewriting risk; easy to spoof if unvalidated | **[Proposed]** |
| Signed token claim | JWT `tenant` claim | Works for APIs, tamper-evident | Key management; revocation | **[Proposed]** |
| Session-bound | Server-side session | Strongest | Statefulness; affinity | **[Proposed]** |

Combinations are normal: a browser session may use subdomain + session, while API clients use a
signed token **[Proposed]**.

### 9.3 Verified Tryton behaviour relevant to routing

- Tryton's own addressing is **database-name based**, via the RPC endpoint path `<db>/rpc` or the
  client's database selector **[Verified — `rpc.html`]**.
- There is **no hostname-based routing, no virtual-host handling, and no URL routing by tenant**
  in `trytond` **[Verified absence]**. Tryton's `url_routing` documentation concerns mapping web
  routes to wizards/actions *within* a database, not tenant routing **[Verified —
  `url_routing.html`]**.
- The served database set is configuration-controlled **[Verified — `start_server.html`]**.
- Therefore **a tenant router (C6) must be built in front of Tryton** **[Inferred]**. This is
  consistent with the conclusion in `APPLICATION-SERVER-TOPOLOGY-RESEARCH.md`.

### 9.4 Routing and the topology question

| Topology | Routing implication | Status |
|---|---|---|
| A — shared server | Router maps tenant → database name; one server serves many databases; risk concentrates in one process | **[Proposed option, unselected]** |
| B — dedicated server | Router maps tenant → server endpoint; isolation strengthened at network level | **[Proposed option, unselected]** |
| C — hybrid | Router must handle both, adding complexity | **[Proposed option, unselected]** |

**This document does not select among them.** It records only that **in all three cases a custom
router is required**, and that in all three cases the router becomes a high-value target
**[Inferred]**.

### 9.5 Risks and dependencies

| ID | Risk / dependency | Classification |
|---|---|---|
| R9-1 | Router is a single point of failure for all tenant access | **[Inferred]** |
| R9-2 | Router is the highest-value attack target: one flaw yields cross-tenant access | **[Inferred]** |
| R9-3 | Unvalidated `Host` header enables tenant confusion / cache poisoning | **[Inferred]** |
| R9-4 | DNS/TLS wildcard mismanagement can route one tenant's traffic to another | **[Proposed]** |
| R9-5 | Router must know tenant lifecycle state; a suspended tenant must be refused at the edge, not only inside Tryton | **[Proposed]** |
| D9-1 | `OQ-006` — topology selection | **[Unverified]** |
| D9-2 | `OQ-012` — deployment, DNS, TLS and monitoring | **[Unverified]** |

### 9.6 Requirement mapping

`SC-007`–`SC-012`, `FR-001`–`FR-010`, `DR-001`–`DR-013`, `RP-009`–`RP-018`, `AC-005`–`AC-010`,
`NFR-041`–`NFR-046`, `OQ-006`, `OQ-012`.

---

## 10. Area 7 — Tenant Lifecycle

### 10.1 Conceptual architecture

The tenant lifecycle is the control plane's most consequential set of operations, because each
transition changes **who can reach which data**. A state machine is proposed, with explicit
guards **[Proposed]**:

```
 Requested ──approve──> Provisioning ──complete──> Active
                            │                      │  ▲
                            │ fail                 │  │ reinstate
                            ▼                      ▼  │
                         Failed ──────────────> Suspended
                                                   │
                                              ┌────┴────┐
                                        Archived     Deleting
                                                         │
                                                         ▼
                                                     Deleted
```

| State | Meaning | Data present | Access |
|---|---|---|---|
| Requested | Customer registered, tenant not built | No | None |
| Provisioning | Database being created/initialised | Partial | None |
| Active | Normal operation | Yes | Permitted users |
| Suspended | Temporarily blocked (commercial or security) | Yes, intact | Refused at edge |
| Archived | Read-only retention | Yes | None by default |
| Deleting | Destruction in progress | Yes, being removed | None |
| Deleted | Gone | No | None |
| Failed | Provisioning or transition failed | Partial | None; requires operator action |

### 10.2 Transition guards

| Transition | Guards that must hold | Classification |
|---|---|---|
| Requested → Provisioning | Customer record valid; plan selected; no duplicate tenant | **[Proposed]** |
| Provisioning → Active | Database initialised; modules activated; admin user seeded; health check passes | **[Proposed]** |
| Active → Suspended | Authorised actor; reason recorded; audit entry | **[Proposed]** |
| Suspended → Active | Entitlement restored; audit entry | **[Proposed]** |
| Active/Suspended → Archived | Retention policy satisfied | **[Proposed]** |
| Archived → Deleting | Explicit authorisation; retention satisfied; backup confirmed | **[Proposed]** |
| Deleting → Deleted | Destruction verified; audit entry retained | **[Proposed]** |

**Every transition must be idempotent and audited** **[Proposed]**. A transition attempted twice
must not produce two tenants or two databases.

### 10.3 Verified Tryton capabilities

| Lifecycle need | Tryton support | Verified? |
|---|---|---|
| Create a database | `trytond-admin` initialisation per database | **[Verified — `setup_database.html`]** |
| Activate modules | `trytond-admin` / `ir.module` per database | **[Verified]** |
| Update modules | `trytond-admin -u` per database | **[Verified]** |
| Start/stop per-tenant cron | `trytond-cron -d <db>` | **[Verified — `start_server.html`]** |
| Start/stop per-tenant workers | `trytond-worker -d <db>` | **[Verified — `start_server.html`]** |
| Remove a database | Not a Tryton feature; database-level operation | **[Verified absence]** |
| Suspend a tenant | No tenant concept; would require blocking at router or revoking DB access | **[Verified absence]** |
| Lifecycle state tracking | No | **[Verified absence]** |
| Provisioning API | No | **[Verified absence]** |

**Key insight:** Tryton gives per-database *mechanics* for creation and initialisation, but **no
lifecycle semantics**. Suspension in particular has no Tryton-native form — it must be enforced at
the router, at the credential layer, or both **[Inferred]**.

### 10.4 Suspension: the hardest transition

Suspension deserves separate treatment because it is where commercial and security concerns meet.

Candidate enforcement points **[Proposed]**:

| Point | Mechanism | Strength | Weakness |
|---|---|---|---|
| Router | Refuse to resolve tenant | Immediate, central | Bypassed if another path exists |
| Credential | Revoke/rotate DB credentials | Strong | Slow, operationally heavy |
| Application | Disable tenant users | Within Tryton semantics | Users may be re-enabled by mistake; background jobs continue |
| Database | Revoke connection rights / stop instance | Strongest | Heavy; affects backups |

**A single enforcement point is insufficient** **[Proposed]**. Defence in depth requires at least
router-level refusal plus a credential or application-level block, because background processors
run independently of user requests **[Inferred from verified worker model]**.

### 10.5 Deprovisioning and destruction

- Destruction must be **deliberate, verified and audited** **[Proposed]**.
- Because backups and filestore are separate from the database **[Verified]**, "deleted" must be
  defined across **all** copies: database, filestore, backups, exports, logs **[Proposed]**.
- Retention periods are **unapproved** (`OQ-015`) and must not be invented here.
- A tenant's commercial record in the control plane should outlive the tenant's business data,
  subject to legal review **[Proposed]**.

### 10.6 Risks and dependencies

| ID | Risk / dependency | Classification |
|---|---|---|
| R10-1 | Partial provisioning leaves orphan databases that consume resources and may be reachable | **[Inferred]** |
| R10-2 | Suspension that only blocks the UI leaves background jobs and API paths open | **[Inferred]** |
| R10-3 | Deprovisioning that misses backups/filestore is a data-retention failure | **[Inferred]** |
| R10-4 | No verified rollback for failed module upgrades during provisioning | **[Verified]** |
| R10-5 | Reusing a tenant identifier after deletion could resurrect stale references | **[Proposed]** |
| D10-1 | `OQ-015` — retention, export, privacy | **[Unverified]** |
| D10-2 | `OQ-017` — backup/DR | **[Unverified]** |
| D10-3 | Legal/regulatory review (Bangladesh and international) | **[Unverified]** |

### 10.7 Requirement mapping

`FR-001`–`FR-015`, `SC-007`–`SC-012`, `DR-001`–`DR-013`, `DR-034`–`DR-039`, `RP-009`–`RP-018`,
`AC-005`–`AC-010`, `NFR-041`–`NFR-046`, `OQ-015`, `OQ-017`, `GAP-002`.

---

## 11. Area 8 — Isolation Boundaries and Cross-Tenant Protection

### 11.1 Conceptual architecture

Isolation is not one control; it is **layered**, and each layer must be independently sufficient to
prevent the most damaging outcome **[Proposed]**:

| Layer | Boundary | What it prevents |
|---|---|---|
| L1 Network | Separate network reachability per tenant (topology-dependent) | Direct database access across tenants |
| L2 Process | Separate process/database binding | In-memory context bleed |
| L3 Credential | Distinct DB credentials per tenant | Authenticated access to the wrong database |
| L4 Application | Tenant-bound session | Application-level cross-tenant access |
| L5 Data | Separate database per tenant (ADR-002) | Query-level leakage |
| L6 Authorization | Tryton groups/record rules | Over-broad access *within* a tenant |
| L7 Audit | Independent logging per tenant | Undetected misuse |

**Layer L5 is the strongest and is already decided** (ADR-002). Everything else must be designed to
not undermine it **[Inferred]**.

### 11.2 Why database separation alone is insufficient

Database-per-customer gives excellent *data* isolation, but it does not by itself guarantee
*access* isolation **[Inferred]**:

- If all tenants share one server process serving many databases **[Verified capability]**, then a
  routing flaw maps a request to the wrong database.
- If database credentials are shared across tenants, a compromised tenant could connect to another
  database directly **[Inferred]**.
- If the control plane's tenant registry can be altered, bindings can be repointed
  **[Inferred]**.
- If custom modules run in-process **[Verified]**, a malicious module in tenant A cannot reach
  tenant B *through the database connection*, but it could reach it through any shared resource the
  process has (filesystem, environment, network, credentials) **[Inferred]**.

**This last point is important and often missed:** database separation protects *data queries*, not
*process capabilities*. A shared server process serving multiple tenant databases is a shared
capability domain **[Inferred]**.

### 11.3 Verified Tryton isolation-relevant behaviour

| Behaviour | Implication | Verified? |
|---|---|---|
| Session bound to one database | Application-level isolation depends on binding correctness | **[Verified — `rpc.html`]** |
| Served database set from configuration | Allow-list reduces accidental exposure | **[Verified — `start_server.html`]** |
| `database.list` enumerable | Tenant existence may be disclosed | **[Verified — `backend.html`, `configuration.html`]** |
| Model access default-open | Missing rule = silent exposure *within* a tenant | **[Verified — `access_rights.html`]** |
| Queue bypasses access checks | Background work not constrained by submitter rights | **[Verified — `task_queue.html`]** |
| Multi-company shares one database | Company ≠ tenant; cannot be used as tenancy | **[Verified — `modules-company/design.html`]** |
| No sandbox for custom modules | Module code has full server privileges | **[Verified absence]** |
| Pooling knobs are per process | Connection reuse behaviour must be understood per deployment | **[Verified — `configuration.html`]** |

### 11.4 Cross-tenant attack surface

| Vector | Description | Layer that must stop it | Classification |
|---|---|---|---|
| Tenant confusion | Request for A served from B | L4 | **[Inferred]** |
| IDOR via client-supplied tenant | Client sends `tenant_id` and it is trusted | L4 | **[Inferred]** |
| Credential reuse | Same DB credentials across tenants | L3 | **[Inferred]** |
| Registry tampering | Control-plane binding altered | Control-plane authz + audit | **[Proposed]** |
| Shared cache key collision | Cached data keyed without tenant | L4 | **[Inferred]** |
| Shared filesystem | Filestore paths collide or are traversable | L2/L3 | **[Inferred]** |
| Cross-tenant reporting | Platform analytics querying tenant DBs | Governance | **[Proposed]** |
| Support access | Staff tooling with broad reach | Governance + audit | **[Proposed]** |
| Backup restore error | Restoring A's backup into B | Operational control | **[Inferred]** |

### 11.5 Risks and dependencies

| ID | Risk / dependency | Classification |
|---|---|---|
| R11-1 | Isolation is only as strong as the weakest layer; L4 (session binding) is the most likely weak point | **[Inferred]** |
| R11-2 | Shared process capability domain undermines database separation in topologies A/C | **[Inferred]** |
| R11-3 | Support tooling is a legitimate cross-tenant channel and must be the most tightly controlled | **[Proposed]** |
| R11-4 | No verified mechanism to prove isolation holds; requires project-built tests | **[Inferred]** |
| D11-1 | `OQ-006` determines whether L1/L2 separation is available | **[Unverified]** |
| D11-2 | `OQ-014` determines credential separation feasibility | **[Unverified]** |

### 11.6 Requirement mapping

`SC-007`–`SC-012`, `SC-017`–`SC-022`, `DR-024`–`DR-028`, `RP-023`–`RP-030`, `AC-016`–`AC-017`,
`NFR-041`–`NFR-046`, `BRule-001`, `BRule-005`.

---

## 12. Area 9 — Authentication, Authorization and Tenant-Aware RBAC

### 12.1 Conceptual architecture

Authentication and authorization must be **split across the two planes** with a clear division
**[Proposed]**:

| Concern | Control plane | Tenant plane |
|---|---|---|
| Platform staff identity | ✅ Owner | — |
| Tenant user identity | Maps identity → tenant(s) | ✅ Authenticates within tenant |
| Tenant membership | ✅ Owner | Consumes |
| Coarse authorization ("may enter tenant T") | ✅ Owner | — |
| Fine-grained authorization ("may post a journal entry") | — | ✅ Owner (Tryton) |
| Role definition | — | ✅ Tryton groups/roles |
| Entitlement-based authorization | ✅ Owner | Enforces |

**The rule:** *the control plane decides whether you may enter; Tryton decides what you may do once
inside* **[Proposed]**. Trying to implement fine-grained ERP permissions in the control plane would
duplicate Tryton's model badly; trying to implement tenant membership in Tryton would require
cross-database state it cannot hold.

### 12.2 Verified Tryton authentication capabilities

- **Pluggable authentication services** via `register_authentication_service`
  **[Verified — Task 2.1]**.
- **Basic and session authentication** over RPC **[Verified — Task 2.1, `rpc.html`]**.
- **SAML, SMS and LDAP** authentication modules **[Verified — `authentication.html`]**.
- **Password hashing with argon2** **[Verified — Task 2.1]**.
- **Login attempt tracking** (`res.user.login.attempt`) **[Verified — `server/modules/res/design.html`, official trytond source]**.
- **User application passwords** (`res.user.application`) **[Verified — `server/modules/res/design.html`, official trytond source]**.
- **Password reset by email** **[Verified — `server/modules/res/design.html`]**.

### 12.3 Verified Tryton authorization capabilities

- **Model-level access** through `_check_access`, `RPC.check_access` and `__access__` declarations
  **[Verified — `access_rights.html`, `ref/models.html`]**.
- **Field-level access** restrictions **[Verified — `access_rights.html`]**.
- **Record rules** restricting which records a group may read/write
  **[Verified — `access_rights.html`]**.
- **Company scoping** as an additional record filter **[Verified — `modules-company/design.html`]**.
- **Groups** (`res.group`) as the unit of rights **[Verified — `server/modules/res/design.html`]**.
- **Roles** (`user_role` module) as named sets of groups assignable to users, optionally for a
  period **[Verified — `modules-user-role/`]**.

### 12.4 The tenant-aware RBAC gap

Tryton's model is **excellent within a database and silent about tenancy**. Specifically
**[Verified absence]**:

- No tenant-level role concept — roles are per database, which happens to align with per-tenant
  databases, but there is no cross-tenant role administration.
- No notion of "this user belongs to tenants X and Y" — a user exists per database.
- No entitlement-aware authorization — Tryton does not know what the subscription permits.
- No central role catalogue across tenants.

Consequences **[Proposed]**:

1. **Per-tenant user duplication.** A person with access to three tenants will have three user
   records (one per database). Identity correlation must live in the control plane.
2. **Role template propagation.** If the platform offers standard roles (e.g. "Accountant"),
   the control plane must *push* role definitions into each tenant database rather than define
   them centrally at runtime.
3. **Entitlement gates are external.** Whether a user may use a module is decided by entitlement,
   not by Tryton rights; the two must be kept consistent, and entitlement must win.

### 12.5 Consistency between entitlement and authorization

Two independent systems decide "may this user do this": the entitlement engine (does the tenant
have the module?) and Tryton (does the user have the right?). They can disagree **[Inferred]**.

Proposed resolution **[Proposed]**:

- Entitlement is **necessary but not sufficient**: a module must be entitled *and* the user must
  have the right.
- When entitlement is withdrawn, the module should be deactivated in the tenant database so
  Tryton's own checks also fail — belt and braces.
- Deactivation must be reversible without data loss, which Tryton's per-database module model
  supports **[Verified — `modules/index.html`]** but which requires care because module
  deactivation may not be fully supported for all modules **[Unverified]**.

### 12.6 Risks and dependencies

| ID | Risk / dependency | Classification |
|---|---|---|
| R12-1 | Default-open model access means new models are insecure until explicitly restricted | **[Verified]** |
| R12-2 | Cross-tenant users create identity-correlation and context-confusion risk | **[Proposed]** |
| R12-3 | Entitlement and authorization can drift out of sync | **[Inferred]** |
| R12-4 | Role templates pushed to tenants can diverge silently | **[Proposed]** |
| R12-5 | Queued tasks bypass access checks, so authorization decisions are not re-evaluated | **[Verified]** |
| R12-6 | Multi-company scoping may be mistaken for tenancy | **[Verified]** |
| D12-1 | `OQ-013` — identity provider and authentication approach | **[Unverified]** |
| D12-2 | `OQ-016` — support/impersonation access | **[Unverified]** |

### 12.7 Requirement mapping

`FR-016`–`FR-029`, `SC-017`–`SC-022`, `DR-018`, `DR-024`–`DR-028`, `RP-023`–`RP-030`,
`AC-016`–`AC-017`, `NFR-041`–`NFR-046`, `BRule-005`, `OQ-013`, `OQ-016`.

---

## 13. Area 10 — Module Entitlements and Subscription Enforcement

### 13.1 Conceptual architecture

Entitlement is the bridge between commerce and capability. Three layers must be distinguished
**[Proposed]**:

| Layer | Question | Owner |
|---|---|---|
| **Commercial** | What did the customer buy? | Subscription/plan (control plane) |
| **Entitlement** | What is this tenant therefore allowed to use? | Entitlement engine (control plane) |
| **Enforcement** | Is the capability actually unavailable when not entitled? | Tenant plane + edge |

A subscription is a *commercial* fact; an entitlement is a *derived technical* fact; enforcement is
a *runtime* fact. Conflating them produces systems that either leak capability or block paying
customers **[Inferred]**.

### 13.2 The entitlement model

Minimum viable entitlement concepts **[Proposed]**:

- **Module entitlement** — a named capability (maps to a Tryton module set).
- **Quantitative limits** — e.g. number of users or companies. Values are **not** defined here;
  no numeric targets are approved.
- **Temporal validity** — start/end of entitlement (trial, term, renewal).
- **Source** — plan, add-on, or manual grant, with an audit record.
- **Effective set** — the resolved union after applying dependencies and exclusions.

Module dependency resolution matters: `BRule-004` requires module dependencies to be respected, and
Tryton modules declare dependencies **[Verified — `modules/index.html`]** **[Proposed]**.

### 13.3 Verified Tryton capabilities and gaps

| Need | Tryton | Verified? |
|---|---|---|
| Module dependency declaration | Yes, per module | **[Verified — `modules/index.html`]** |
| Per-database module activation | Yes | **[Verified — `setup_database.html`]** |
| Module list per database | Yes (`ir.module`) | **[Verified]** |
| Subscription / plan model | **No** | **[Verified absence]** |
| Entitlement evaluation | **No** | **[Verified absence]** |
| Quantitative limits (users, records) | **No** | **[Verified absence]** |
| Time-bounded entitlements | **No** (though `user_role` supports time-bounded *roles*, not entitlements) | **[Verified absence]** |
| Enforcement on expiry | **No** | **[Verified absence]** |

**Conclusion:** entitlement is **entirely custom**. Tryton contributes only the *mechanism* of
per-database module activation, which is a coarse enforcement lever **[Inferred]**.

### 13.4 Enforcement points and their strength

| Enforcement point | Mechanism | Strength | Gap |
|---|---|---|---|
| Edge/router | Refuse tenant if subscription inactive | Strong, immediate | Does not restrict *which modules* within an active tenant |
| Module activation | Deactivate non-entitled modules in tenant DB | Strong, structural | Requires DB operation; may not be reversible for all modules **[Unverified]** |
| UI/menu | Hide non-entitled menus | Weak (cosmetic) | Trivially bypassed via RPC |
| API check | Reject RPC calls to non-entitled models | Medium | Requires per-call policy; Tryton has no entitlement hook |
| Authorization | Map entitlement to Tryton groups | Medium | Entitlement ≠ permission; groups are coarser |

**Recommended posture [Proposed]:** treat module activation as the primary structural control and
edge refusal as the commercial control; treat UI hiding as *never* a control.

### 13.5 Why module activation is not sufficient alone

- Deactivating a module does not necessarily remove its data, and reactivation must restore
  consistent state **[Unverified]**.
- Some modules are dependencies of others; deactivating one may require deactivating dependants
  **[Inferred from verified dependency model]**.
- If a tenant shares a server process with others (topology A/C), module activation is per database
  so isolation holds **[Verified]**, but the *operational* act of changing module state is a
  privileged cross-tenant operation **[Inferred]**.
- Entitlement withdrawal must also stop **background jobs** belonging to that module
  **[Inferred from verified per-database worker model]**.

### 13.6 Risks and dependencies

| ID | Risk / dependency | Classification |
|---|---|---|
| R13-1 | UI-only enforcement is bypassable via RPC — a real revenue and security risk | **[Inferred]** |
| R13-2 | Module deactivation reversibility is unverified | **[Unverified]** |
| R13-3 | Entitlement drift between control plane and tenant module state | **[Inferred]** |
| R13-4 | Dependency chains make partial deactivation unsafe | **[Inferred]** |
| R13-5 | Expiry handling (grace periods, data access after expiry) is a policy gap | **[Proposed]** |
| D13-1 | `OQ-008` integration contract for entitlement push | **[Unverified]** |
| D13-2 | Commercial plan catalogue not yet defined | **[Unverified]** |

### 13.7 Requirement mapping

`FR-030`–`FR-040`, `SC-007`–`SC-012`, `DR-001`–`DR-013`, `RP-009`–`RP-018`, `AC-043`–`AC-047`,
`BRule-002` (subscription entitlement), `BRule-003` (industry packages), `BRule-004` (module
dependencies), `GAP-003`.

---

## 14. Area 11 — Shared Services vs Tenant-Specific Services

### 14.1 Conceptual architecture

The distinction is a **decision rule**, not a list **[Proposed]**:

> A service is *shared* only if it holds no tenant business data and its failure cannot expose one
> tenant's data to another. Everything else is tenant-specific.

Applying the rule yields three classes:

| Class | Definition | Examples |
|---|---|---|
| **Platform-shared** | No tenant business data; platform-wide state | Tenant registry, entitlement engine, identity mapping, operator console |
| **Tenant-specific** | Serves one tenant; holds that tenant's data | Tryton server, tenant database, tenant workers, tenant filestore |
| **Shared-infrastructure** | Stateless or tenant-partitioned utility | Reverse proxy, artifact repository, telemetry collector, secret store |

### 14.2 Service classification

| Service | Class | Rationale | Classification |
|---|---|---|---|
| Tenant registry | Platform-shared | Platform facts only | **[Proposed]** |
| Entitlement engine | Platform-shared | Platform facts only | **[Proposed]** |
| Subscription manager | Platform-shared | Commercial facts | **[Proposed]** |
| Tenant router | Shared-infrastructure | Stateless resolver; **must not cache tenant data** | **[Proposed]** |
| Identity service | Shared-infrastructure | Holds identities, not business data | **[Proposed]** |
| Artifact repository | Shared-infrastructure | Code, not data | **[Proposed]** |
| Telemetry collector | Shared-infrastructure | Must be tenant-tagged and access-controlled | **[Proposed]** |
| Secret store | Shared-infrastructure | Per-tenant credentials, isolated | **[Proposed]** |
| Tryton server | Tenant-specific | Business runtime | **[Verified capability]** |
| Tenant database | Tenant-specific | Business data | **[Verified stack]** |
| Tenant cron/worker | Tenant-specific | Business processing | **[Verified]** |
| Tenant filestore | Tenant-specific | Business documents | **[Verified]** |
| Platform audit store | Platform-shared | Privileged action record | **[Proposed]** |

### 14.3 The dangerous middle ground

Some services are temptingly "shared" but are not **[Proposed]**:

- **A shared report/analytics service** that queries tenant databases is a cross-tenant read path
  and must be treated as a privileged, audited capability, not a utility.
- **A shared cache** keyed only by object ID is a cross-tenant leak; keys must include tenant.
- **A shared file store** with per-tenant directories is acceptable only if path traversal and
  cross-directory access are prevented **[Inferred]**.
- **A shared search index** containing multiple tenants' documents is a cross-tenant exposure
  unless partitioned and access-controlled **[Proposed]**.

### 14.4 Verified Tryton capabilities

Tryton provides **no shared services**; it is intrinsically a per-database runtime
**[Verified]**. Its pooling configuration (`[database] minconn`, `maxconn`, `timeout`, `retry`)
is **per process** **[Verified — `configuration.html`]**, which matters because a shared process
pool is a shared resource even when databases are separate.

Tryton's bus/notification mechanism operates **within** a database **[Verified — `bus.html`]**;
there is no cross-tenant notification channel.

### 14.5 Risks and dependencies

| ID | Risk / dependency | Classification |
|---|---|---|
| R14-1 | A shared cache or index silently becomes a cross-tenant data path | **[Inferred]** |
| R14-2 | Shared process pools mean resource exhaustion in one tenant can affect others | **[Inferred]** |
| R14-3 | Shared-infrastructure failure affects all tenants simultaneously | **[Inferred]** |
| R14-4 | Telemetry aggregation collects cross-tenant data and needs its own access control | **[Proposed]** |
| D14-1 | `OQ-009` — application/background/DB connection architecture | **[Unverified]** |
| D14-2 | `OQ-014` — secret management | **[Unverified]** |

### 14.6 Requirement mapping

`NFR-001`–`NFR-010`, `SC-007`–`SC-012`, `SC-017`–`SC-022`, `DR-018`, `DR-044`–`DR-049`,
`RP-023`–`RP-030`, `OQ-009`, `OQ-014`.

---

## 15. Area 12 — Internal and External Integration Boundaries

### 15.1 Conceptual architecture

Integrations must be classified by **who initiates** and **whose data crosses** **[Proposed]**:

| Class | Initiator | Data crosses | Trust posture |
|---|---|---|---|
| Internal platform | Control plane | Platform facts | Mutual authentication |
| Tenant-internal | Tenant user | Tenant data | Tryton session |
| Tenant-outbound | Tenant system | Tenant data → external | Egress control, secret management |
| Tenant-inbound | External system | External → tenant | Ingress authentication, tenant resolution |
| Platform-outbound | Control plane | Platform facts → external (billing) | Contractual + technical auth |

### 15.2 Integration surface inventory

| Integration | Class | Notes | Classification |
|---|---|---|---|
| Control → tenant provisioning | Internal | Command channel | **[Proposed]** |
| Tenant → control health/usage | Internal | Report channel | **[Proposed]** |
| Control → billing provider | Platform-outbound | Commercial | **[Proposed]** |
| Tenant → payment gateway | Tenant-outbound | Business | **[Proposed]** |
| Tenant → email/SMS | Tenant-outbound | Business | **[Proposed]** |
| Tenant → tax/e-invoicing authority | Tenant-outbound | Regulatory (Bangladesh and others) | **[Unverified]** |
| External → tenant API | Tenant-inbound | Business | **[Proposed]** |
| Tenant → bank | Tenant-outbound | Business | **[Proposed]** |

**Regulatory integrations must not be designed here.** `AGENTS.md` §7 requires that legal and
regulatory requirements be validated before implementation; this document only records that the
boundary exists **[Unverified]**.

### 15.3 Verified Tryton integration capabilities

- **JSON-RPC and XML-RPC** endpoints per database **[Verified — `rpc.html`]**.
- **REST support** in 8.0+ **[Verified — Task 2.1, `releases.html`]**.
- **Authentication service plug-in point** for external identity **[Verified]**.
- **Scheduled actions (`ir.cron`) and task queue (`ir.queue`)** for asynchronous outbound work
  **[Verified — `cron.html`, `task_queue.html`, official trytond source for `ir.queue`]**.
- **Triggers** for event-driven reactions **[Verified — `triggers.html`]**.
- **No built-in API gateway, rate limiting, or tenant-aware ingress** **[Verified absence]**.

### 15.4 Boundary rules

Proposed rules for every integration **[Proposed]**:

1. **Every inbound request is resolved to exactly one tenant before business logic runs.**
2. **Every outbound request carries exactly one tenant's data.** No batch across tenants.
3. **Credentials are per tenant**, never shared across tenants.
4. **External callbacks must be authenticated** — an unauthenticated webhook is an injection point.
5. **Retries must be idempotent** — integrations duplicate on retry.
6. **Integration failures must not corrupt tenant state** — queue and retry rather than partial
   commit.
7. **Integration logs must not contain secrets**, and Tryton's log redaction should be used where
   applicable **[Verified — `logs.html`]**.

### 15.5 Risks and dependencies

| ID | Risk / dependency | Classification |
|---|---|---|
| R15-1 | Inbound integrations that accept a tenant identifier from the caller | **[Inferred]** |
| R15-2 | Outbound credentials shared across tenants | **[Inferred]** |
| R15-3 | Non-idempotent retries causing duplicate financial postings | **[Inferred]** |
| R15-4 | Regulatory integrations implemented before validation | **[Unverified]** |
| R15-5 | Webhook endpoints become unauthenticated ingress | **[Inferred]** |
| D15-1 | `OQ-012` — deployment and network exposure | **[Unverified]** |
| D15-2 | `OQ-014` — secrets | **[Unverified]** |

### 15.6 Requirement mapping

`FR-072`–`FR-076` (external integrations), `SC-017`–`SC-022`, `SC-029`–`SC-031`, `DR-044`–`DR-049`, `RP-023`–`RP-030`,
`NFR-041`–`NFR-046`, `OQ-012`, `OQ-014`, `BRule-006` (financial integrity).

---

## 16. Area 13 — Failure Isolation and Recovery

### 16.1 Conceptual architecture

Failure isolation asks: *when something breaks, how much breaks with it?* The goal is to ensure a
single tenant's failure does not become a platform failure, and a platform failure does not become
a data-loss event **[Proposed]**.

| Failure domain | Blast radius | Containment strategy |
|---|---|---|
| One tenant's database | That tenant | Per-tenant DB (ADR-002) |
| One tenant's application process | That tenant (topology B) or **all** (topology A) | Topology choice |
| Control plane | Platform-wide entry and provisioning | Cache assertions; independent tenant runtime |
| Shared router | **All tenants** | Redundancy |
| Shared identity service | **All logins** | Redundancy |
| Shared telemetry | Observability loss only | Buffer locally |
| Shared secret store | Provisioning and rotation | Availability design |

### 16.2 Verified Tryton failure-relevant behaviour

| Behaviour | Implication | Verified? |
|---|---|---|
| Per-database cron/worker processes | A worker crash affects one database | **[Verified — `start_server.html`]** |
| No verified clustering/HA | Application-tier redundancy is a project responsibility | **[Verified absence]** |
| Database is PostgreSQL | Standard DB HA options exist but are not designed here | **[Verified stack]** |
| Filestore separate from DB | Restore must coordinate two artifacts | **[Verified]** |
| Migration per series, no verified rollback | Failed upgrade may require restore | **[Verified]** |
| Queue tasks bypass access checks | Replay/retry must be safe without user context | **[Verified — `task_queue.html`]** |

### 16.3 Recovery considerations

- **Recovery scope must match isolation scope**: restoring one tenant should not require restoring
  all **[Proposed]**.
- **Point-in-time recovery** depends on database capabilities and is **not** specified here; RPO is
  unapproved (`OQ-017`) **[Unverified]**.
- **Partial failure states must be detectable.** A tenant in `Provisioning` that never completes
  must be visible to operators, not silently orphaned **[Proposed]**.
- **Control-plane restore must not resurrect deleted tenants or invalidate active ones** — this
  requires care about identifiers and tombstones **[Proposed]**.
- **Recovery must be tested**; an untested backup is an assumption, not a control **[Proposed]**.

### 16.4 Failure-mode table

| Failure | Expected behaviour | Classification |
|---|---|---|
| Tenant DB unavailable | Only that tenant affected; edge returns clear error | **[Proposed]** |
| Tenant worker crashes | Jobs retry; no data corruption | **[Proposed]** |
| Control plane unavailable | Existing tenants keep working if assertions are cached | **[Proposed]** |
| Router unavailable | All tenants unreachable — highest impact | **[Inferred]** |
| Identity service unavailable | New logins fail; existing sessions continue | **[Proposed]** |
| Provisioning interrupted | Tenant remains `Failed`; retry is idempotent | **[Proposed]** |
| Module upgrade fails mid-way | Tenant restored from pre-upgrade state | **[Unverified — no verified rollback]** |

### 16.5 Risks and dependencies

| ID | Risk / dependency | Classification |
|---|---|---|
| R16-1 | Topology A concentrates failure: one process crash can affect many tenants | **[Inferred]** |
| R16-2 | Shared router/identity are platform-wide single points of failure | **[Inferred]** |
| R16-3 | No verified rollback makes upgrades risky | **[Verified]** |
| R16-4 | Untested restores create false confidence | **[Proposed]** |
| R16-5 | Filestore/DB restore skew causes inconsistent attachments | **[Verified]** |
| D16-1 | `OQ-017` — backup/DR, RPO/RTO | **[Unverified]** |
| D16-2 | `OQ-006` — topology | **[Unverified]** |
| D16-3 | `OQ-022`–`OQ-025` — capacity/SLA (values unapproved) | **[Unverified]** |

### 16.6 Requirement mapping

`NFR-041`–`NFR-050`, `DR-034`–`DR-039`, `SC-011`, `SC-039`, `AC-024`–`AC-025`, `RP-023`–`RP-030`,
`OQ-017`, `OQ-022`–`OQ-025`.

---

## 17. Area 14 — Observability and Audit Boundaries

### 17.1 Conceptual architecture

Three distinct capabilities are often conflated and must not be **[Proposed]**:

| Capability | Question | Retention driver |
|---|---|---|
| **Logging** | What did the software do? | Operational debugging |
| **Metrics** | How is the system behaving? | Capacity and health |
| **Audit** | Who did what, and was it authorised? | Legal, contractual, security |

**Logging is not audit** **[Verified — Task 2.1; restated here as the core finding]**. Logs are
voluminous, mutable, and optimised for debugging; audit records must be complete for a defined set
of events, tamper-evident, and retained for a defined period.

### 17.2 Boundary model

| Scope | Owner | Contains | Access |
|---|---|---|---|
| Tenant operational logs | Tenant plane | That tenant's errors and events | Tenant support + platform ops |
| Tenant audit trail | Tenant plane (custom) | Business-critical actions inside the tenant | Tenant admin + auditors |
| Platform audit trail | Control plane | Privileged platform actions | Platform security |
| Cross-tenant telemetry | Shared infrastructure | Aggregated metrics/logs, tenant-tagged | Platform ops only |

The critical rule: **cross-tenant telemetry must never be usable to read another tenant's business
data** **[Proposed]**. Aggregated metrics are acceptable; raw tenant payloads are not.

### 17.3 Verified Tryton capabilities and gaps

| Need | Tryton | Verified? |
|---|---|---|
| Structured logging | Yes, configurable handlers | **[Verified — `logs.html`]** |
| Log redaction | Yes, supports redaction of sensitive values | **[Verified — Task 2.1, `logs.html`]** |
| Login attempt records | Yes (`res.user.login.attempt`) | **[Verified — `server/modules/res/design.html`, official trytond source]** |
| Record change history | **No verified generic audit product** | **[Verified absence]** |
| Tamper-evident audit store | **No** | **[Verified absence]** |
| Cross-tenant log aggregation | **No** | **[Verified absence]** |
| Metrics/health endpoints | Not a documented first-class feature | **[Unverified]** |
| Distributed tracing | **No** | **[Verified absence]** |

**Therefore audit is custom work** **[Inferred]** — either a custom audit module inside each
tenant, a control-plane audit store for platform actions, or a third-party audit product. All three
require design and none is selected here.

### 17.4 What must be audited

Minimum auditable event classes **[Proposed]**:

- Tenant lifecycle transitions (create, suspend, archive, delete).
- Entitlement changes (grant, revoke, expire).
- Privileged platform access (operator actions, support access to a tenant).
- Authentication events (success, failure, lockout).
- Authorization changes (role/group membership changes).
- Data export and bulk access.
- Configuration changes affecting security.

Retention periods are **unapproved** (`OQ-015`) and are not stated here.

### 17.5 Risks and dependencies

| ID | Risk / dependency | Classification |
|---|---|---|
| R17-1 | Presenting Tryton logs as an audit trail would fail audit requirements | **[Inferred]** |
| R17-2 | Cross-tenant log aggregation can leak business data into a shared store | **[Inferred]** |
| R17-3 | No tamper-evidence means audit records can be altered by an attacker with DB access | **[Inferred]** |
| R17-4 | Audit volume may be large; retention is undecided | **[Unverified]** |
| R17-5 | Support access without audit is an invisible backdoor | **[Proposed]** |
| D17-1 | `OQ-012` — monitoring stack | **[Unverified]** |
| D17-2 | `OQ-015` — retention | **[Unverified]** |
| D17-3 | `OQ-016` — support access | **[Unverified]** |

### 17.6 Requirement mapping

`FR-065`–`FR-068`, `NFR-047`–`NFR-050`, `SC-021`, `SC-039`, `DR-027`, `RP-023`–`RP-030`,
`AC-043`–`AC-047`, `OQ-012`, `OQ-015`, `OQ-016`.

---

## 18. Area 15 — Customer Customization Boundaries

### 18.1 Conceptual architecture

Customization must be **modular, versioned and tenant-scoped** **[Proposed]**, consistent with
`AGENTS.md` §5 and `BRule-007`.

Three legitimate customization channels exist **[Proposed]**:

| Channel | Mechanism | Scope | Risk |
|---|---|---|---|
| Configuration | Settings, tax rules, workflows via UI | Data | Low |
| Extension module | Tryton module extending models/views | Code | Medium–high |
| Customer-specific module | Bespoke module for one tenant | Code | High |

There is no fourth channel. **Direct database modification is not a customization channel**
**[Proposed]** — it breaks upgrades and auditability.

### 18.2 Verified Tryton extension capabilities

- **Module extension mechanisms**: modules can extend models, views and actions of other modules
  **[Verified — `models/index.html`, `views/extension.html`, `modules/index.html`]**.
- **Per-database module sets**: a customer-specific module can be installed in exactly one tenant
  database **[Verified — `setup_database.html`]**.
- **Inheritance-based extension** rather than forking **[Verified — Tryton convention]**.
- **No sandbox**: modules run in-process with full server privileges **[Verified absence]**.
- **No verified per-module permission model**: a module can access any model the process can
  **[Inferred from verified absence of sandbox]**.

### 18.3 The customization isolation problem

Per-tenant module installation gives **deployment** isolation but not **capability** isolation
**[Inferred]**:

- A customer-specific module in tenant A's database cannot query tenant B's database *through the
  ORM*, because the session is bound to one database **[Verified — `rpc.html`]**.
- However, it runs in a process that may have filesystem, network and credential access beyond that
  database **[Inferred]**. In topology A/C, that process may serve several tenants
  **[Inferred]**.
- Therefore **custom module code must be treated as trusted code with the same trust level as the
  platform itself** **[Proposed]**.

This has a direct consequence for the business model: **accepting customer-written code is a
materially different risk posture from accepting customer configuration** **[Inferred]**. That
choice is a commercial and security decision, not a technical one, and is not made here.

### 18.4 Boundary rules

Proposed rules **[Proposed]**:

1. **Customization never modifies core modules in place** — extend, do not fork.
2. **Customization is packaged as a module** with a version and a dependency declaration.
3. **Customization is installed per tenant**, never platform-wide.
4. **Customization must be removable** without leaving schema residue (requires verification).
5. **Customization must be reviewed** before deployment — code review is the only sandbox available.
6. **Customization must be tracked** in the control plane as part of the tenant's configuration
   inventory.
7. **Customization must not bypass entitlement** — a custom module cannot grant an unentitled
   capability.

Rule 7 is subtle: if a customer-specific module implements functionality equivalent to an
unentitled module, entitlement enforcement is defeated **[Inferred]**.

### 18.5 Risks and dependencies

| ID | Risk / dependency | Classification |
|---|---|---|
| R18-1 | No sandbox — custom code has full privileges | **[Verified]** |
| R18-2 | In shared topologies, custom code runs in a process serving other tenants | **[Inferred]** |
| R18-3 | Custom modules can defeat entitlement if not reviewed | **[Inferred]** |
| R18-4 | Upgrade coupling: custom modules must track core version | **[Verified — per-series migration]** |
| R18-5 | Removal may leave schema residue | **[Unverified]** |
| R18-6 | Customization increases per-tenant operational variance | **[Inferred]** |
| D18-1 | `OQ-004` — customization policy | **[Unverified]** |
| D18-2 | `GAP-005` — customization governance gap | **[Unverified]** |

### 18.6 Requirement mapping

`FR-053`–`FR-057`, `SC-014`, `SC-018`, `SC-022`, `BR-004`, `BR-012`, `BRule-003`,
`BRule-007`, `AC-036`, `GAP-005`, `OQ-004`.

---

## 19. Area 16 — Security Threats and Trust Boundaries

### 19.1 Trust boundary map

```
   Internet
      │  (TB1: untrusted → edge)
      ▼
 ┌─────────────┐
 │  Edge/Router│  ← tenant resolution happens here
 └──────┬──────┘
        │ (TB2: edge → platform services)
        ▼
 ┌──────────────────────┐        ┌──────────────────┐
 │  Control Plane       │◄──────►│  Shared Infra    │
 │  (registry, entitle- │  (TB4) │  (identity,      │
 │   ment, audit)       │        │   secrets,       │
 └──────────┬───────────┘        │   telemetry)     │
            │ (TB3: control → tenant command)        
            ▼                     └──────────────────┘
 ┌──────────────────────┐
 │  Tenant Plane        │  ← tenant DB + Tryton + filestore
 └──────────┬───────────┘
            │ (TB5: tenant → external systems)
            ▼
      External services
```

### 19.2 Trust boundary table

| ID | Boundary | Crossing rule | Classification |
|---|---|---|---|
| TB1 | Internet → Edge | Authenticate; never trust tenant identifier | **[Proposed]** |
| TB2 | Edge → Platform services | Mutual authentication; least privilege | **[Proposed]** |
| TB3 | Control → Tenant | Authenticated command; audited | **[Proposed]** |
| TB4 | Control ↔ Shared infra | Authenticated; least privilege | **[Proposed]** |
| TB5 | Tenant → External | Egress-controlled; per-tenant credentials | **[Proposed]** |
| TB6 | Platform staff → any tenant | Explicit authorisation; audited; time-bounded | **[Proposed]** |
| TB7 | Tenant custom code → platform | **Not a boundary — code is trusted** | **[Verified]** |

**TB7 is the most uncomfortable finding in this document.** Because custom modules run in-process
with full privileges **[Verified]**, there is no technical trust boundary between a tenant's custom
code and the platform's process. The only control is *review before deployment* **[Inferred]**.

### 19.3 Threat catalogue (STRIDE-oriented)

| Threat | Scenario | Primary control | Classification |
|---|---|---|---|
| **Spoofing** | Forged tenant token or host header | Server-side derivation; signed assertions | **[Proposed]** |
| **Tampering** | Client alters tenant ID or entitlement | Bind server-side; never accept client claims | **[Proposed]** |
| **Repudiation** | Operator denies suspending/deleting a tenant | Tamper-evident platform audit | **[Proposed]** |
| **Information disclosure** | Cross-tenant read via router, cache, or support tool | Layered isolation; tenant-keyed caches | **[Inferred]** |
| **Denial of service** | One tenant exhausts shared process pool | Per-tenant resource limits; topology choice | **[Inferred]** |
| **Elevation of privilege** | Tenant user gains platform role; custom module bypasses entitlement | Separate identity domains; review | **[Proposed]** |
| **Tenant confusion** | Request for A served from B | Single resolution point; fail closed | **[Proposed]** |
| **Credential theft** | DB credentials leaked from config or logs | Secret store; redaction; rotation | **[Proposed]** |
| **Supply chain** | Malicious module in artifact repository | Signed artifacts; review | **[Proposed]** |
| **Insider abuse** | Support staff reads tenant data without cause | Audited, time-bounded, approved access | **[Proposed]** |
| **Data remanence** | Deleted tenant data persists in backups | Deprovisioning covers all copies | **[Inferred]** |

### 19.4 Security posture statements

These are **postures**, not policies, and must not be read as approved controls **[Proposed]**:

1. **Zero implicit trust between planes.** Every cross-plane call is authenticated.
2. **No client-supplied authority.** Tenant, role and entitlement are always server-derived.
3. **Least privilege for platform services.** The control plane does not need read access to tenant
   business data to do its job.
4. **Fail closed.** Ambiguity results in refusal.
5. **Audit privileged action.** Anything a normal tenant user cannot do must be recorded.
6. **Treat code as trusted or don't run it.** There is no middle ground in Tryton.

### 19.5 Risks and dependencies

| ID | Risk / dependency | Classification |
|---|---|---|
| R19-1 | No technical boundary around custom code (TB7) | **[Verified]** |
| R19-2 | Support access is a designed-in cross-tenant channel | **[Proposed]** |
| R19-3 | Threat model must be revisited once topology is chosen | **[Inferred]** |
| R19-4 | No approved security policy means controls are unbaselined | **[Unverified]** |
| D19-1 | `OQ-013`, `OQ-014`, `OQ-016` — identity, secrets, support access | **[Unverified]** |
| D19-2 | Legal/regulatory review for data residency and privacy | **[Unverified]** |

### 19.6 Requirement mapping

`SC-017`–`SC-022`, `FR-016`–`FR-029`, `FR-065`–`FR-068`, `DR-024`–`DR-028`, `DR-044`–`DR-049`,
`RP-023`–`RP-030`, `AC-016`–`AC-017`, `AC-043`–`AC-047`, `NFR-041`–`NFR-050`, `BRule-001`,
`BRule-005`, `BRule-006`, `BRule-007`.

---

## 20. Consolidated Findings

### 20.1 Verified Tryton vs custom SaaS responsibility matrix

| # | Capability | Tryton | Custom SaaS | Evidence |
|---|---|---|---|---|
| 1 | ERP business functionality | ✅ Complete | — | **[Verified]** |
| 2 | Three-tier runtime | ✅ | — | **[Verified]** |
| 3 | Multi-database serving | ✅ (multiplexing, not tenancy) | — | **[Verified]** |
| 4 | Database allow-list (`TRYTOND_DATABASE_NAMES`) | ✅ | — | **[Verified]** |
| 5 | Per-database module activation | ✅ | — | **[Verified]** |
| 6 | Per-database cron/worker processes | ✅ | — | **[Verified]** |
| 7 | Within-tenant access control (5 levels) | ✅ | — | **[Verified]** |
| 8 | Groups / roles / record rules | ✅ | — | **[Verified]** |
| 9 | Pluggable authentication | ✅ | — | **[Verified]** |
| 10 | Multi-company | ✅ (not tenancy) | — | **[Verified]** |
| 11 | Logging + redaction | ✅ | — | **[Verified]** |
| 12 | Bus / notifications (within DB) | ✅ | — | **[Verified]** |
| 13 | **Multi-tenant mode** | ❌ | ✅ Required | **[Verified absence]** |
| 14 | **Tenant registry / customer catalogue** | ❌ | ✅ Required | **[Verified absence]** |
| 15 | **Tenant ↔ database binding** | ❌ | ✅ Required | **[Verified absence]** |
| 16 | **Tenant router / discovery** | ❌ | ✅ Required | **[Verified absence]** |
| 17 | **Tenant context propagation** | ❌ | ✅ Required | **[Verified absence]** |
| 18 | **Subscription / plan management** | ❌ | ✅ Required | **[Verified absence]** |
| 19 | **Entitlement engine** | ❌ | ✅ Required | **[Verified absence]** |
| 20 | **Provisioning orchestration** | ❌ (only `trytond-admin`) | ✅ Required | **[Verified absence]** |
| 21 | **Deprovisioning / destruction** | ❌ | ✅ Required | **[Verified absence]** |
| 22 | **Tenant suspension** | ❌ | ✅ Required | **[Verified absence]** |
| 23 | **Platform operator console** | ❌ | ✅ Required | **[Verified absence]** |
| 24 | **Platform audit store** | ❌ | ✅ Required | **[Verified absence]** |
| 25 | **Tenant audit trail** | ❌ | ✅ Required | **[Verified absence]** |
| 26 | **Cross-tenant telemetry** | ❌ | ✅ Required | **[Verified absence]** |
| 27 | **Tenant-aware identity mapping** | ❌ | ✅ Required | **[Verified absence]** |
| 28 | **Secret / credential management** | ❌ | ✅ Required | **[Verified absence]** |
| 29 | **Backup/restore orchestration** | ❌ (DB tooling only) | ✅ Required | **[Verified absence]** |
| 30 | **HA / clustering** | ❌ | ✅ Required (topology-dependent) | **[Verified absence]** |
| 31 | **Module artifact distribution** | ❌ | ✅ Required | **[Verified absence]** |
| 32 | **Custom code sandboxing** | ❌ | ❌ Not achievable in-process | **[Verified absence]** |

**Score:** of 32 capabilities examined, **12 are Tryton-provided** and **19 are wholly custom**,
with 1 (sandboxing) unavailable in either. This ratio is the clearest quantitative statement this
research can make about where effort lies — and it is a *count of capabilities*, not of effort,
cost or risk.

### 20.2 Topology-independent conclusions (restated)

These hold under options A, B and C and may be recorded now:

1. A custom tenant router is required in all three topologies.
2. Tenant context must be server-derived and bound, never client-supplied.
3. The control plane must hold no tenant business data.
4. Audit must be custom; Tryton logging cannot substitute.
5. Entitlement must be custom; module activation is a coarse lever only.
6. Custom code is trusted code in all topologies.
7. Suspension requires at least two enforcement points.

Topology-dependent conclusions are deferred to ADR-003 and `OQ-006` (§7.4).

### 20.3 Findings that constrain future decisions

| Constraint | Consequence | Classification |
|---|---|---|
| No Tryton tenancy feature | Tenant isolation is a project engineering responsibility | **[Verified]** |
| Default-open model access | Every new model needs an explicit access decision | **[Verified]** |
| Queue bypasses access checks | Asynchronous work needs its own authorization review | **[Verified]** |
| No sandbox | Customer code acceptance is a trust decision, not a config option | **[Verified]** |
| No audit product | Audit is a build item, not a purchase item | **[Verified absence]** |
| No verified rollback | Upgrade strategy must include restore, not just revert | **[Verified]** |
| Company ≠ tenant | Multi-company must never be offered as a tenancy substitute | **[Verified]** |

---

## 21. Unresolved Questions Register

| ID | Question | Blocks | Status |
|---|---|---|---|
| `OQ-006` | Which application-server topology (A/B/C)? | Routing, failure isolation, credential distribution | Open |
| `OQ-008` | What is the control↔tenant integration contract? | Provisioning, entitlement push, health reporting | Open |
| `OQ-009` | Application/background/DB connection architecture? | Pooling, isolation, resource limits | Open |
| `OQ-012` | Deployment, CI/CD, DNS/TLS, monitoring? | Edge, observability, artifact distribution | Open |
| `OQ-013` | Authentication and identity approach? | Tenant context model, SSO, MFA | Open |
| `OQ-014` | Secret and database credential management? | Per-tenant credential isolation | Open |
| `OQ-015` | Retention, export and privacy policy? | Deprovisioning completeness, audit retention | Open |
| `OQ-016` | Support access policy? | Privileged cross-tenant channel | Open |
| `OQ-017` | Backup and DR approach (RPO/RTO)? | Recovery guarantees | Open |
| `OQ-022`–`OQ-025` | Capacity, performance, SLA targets? | Sizing, isolation thresholds | Open (no values approved) |
| `OQ-004` | Customer customization policy? | Customization channel and trust posture | Open |

### 21.1 Additional questions raised by this research

| ID | Question | Why it matters |
|---|---|---|
| NQ-01 | Is a person allowed to belong to multiple tenants, and how is that identity correlated? | Determines whether context switching is a supported operation |
| NQ-02 | Must a suspended tenant's data remain readable by the tenant (read-only mode)? | Determines suspension semantics |
| NQ-03 | Is customer-written code accepted, or only platform-written customization? | Determines the trust model (TB7) |
| NQ-04 | Does entitlement withdrawal deactivate modules or merely block access? | Determines reversibility requirements |
| NQ-05 | Is a single tenant ever split across multiple databases (e.g. by year)? | Would break the one-tenant-one-database invariant |
| NQ-06 | What is the authoritative source for a tenant's module inventory? | Determines reconciliation direction |
| NQ-07 | Are tenant databases ever co-located on one PostgreSQL instance? | Affects blast radius and credential design |
| NQ-08 | How is tenant data handled in platform analytics? | Determines whether a cross-tenant read path is permitted |

---

## 22. Official Sources Consulted

### 22.1 Tryton 8.2 documentation (read during this research)

Topic labels below were re-checked against the opened page content during citation verification
(Task 2.6); labels that overstated a page's content were corrected, and additional official pages
opened as authoritative replacements were added.

| Topic | URL |
|---|---|
| Remote Procedure Call (database addressing via `<database name>/rpc/`, `common.db.login`/`logout`, Basic/Session authorization) | https://docs.tryton.org/8.2/server/topics/rpc.html |
| Configuration file (sections, connection pooling `minconn`/`maxconn`, `database.list` listing gate, `TRYTOND_<SECTION>__<NAME>` environment overrides) | https://docs.tryton.org/8.2/server/topics/configuration.html |
| How to setup a database (`trytond-admin`) | https://docs.tryton.org/8.2/server/topics/setup_database.html |
| How to start the server (`TRYTOND_DATABASE_NAMES`, `trytond-cron -d <db>`, `trytond-worker -d <db>`) | https://docs.tryton.org/8.2/server/topics/start_server.html |
| Access Rights (model, field, button, record rules; `_check_access`/`RPC.check_access`) | https://docs.tryton.org/8.2/server/topics/access_rights.html |
| Task Queue (no access-right verification during task execution) | https://docs.tryton.org/8.2/server/topics/task_queue.html |
| Scheduled Actions (`ir.cron` Cron records) | https://docs.tryton.org/8.2/server/topics/cron.html |
| Triggers | https://docs.tryton.org/8.2/server/topics/triggers.html |
| Sending notifications (bus) | https://docs.tryton.org/8.2/server/topics/bus.html |
| Logging configuration | https://docs.tryton.org/8.2/server/topics/logs.html |
| URL routing (within-database routing only) | https://docs.tryton.org/8.2/server/topics/url_routing.html |
| Backend types supported (SQL types expected per database backend) | https://docs.tryton.org/8.2/server/topics/backend_types.html |
| Models | https://docs.tryton.org/8.2/server/topics/models/index.html |
| Modules | https://docs.tryton.org/8.2/server/topics/modules/index.html |
| Extending views | https://docs.tryton.org/8.2/server/topics/views/extension.html |
| Authentication (SAML, SMS, LDAP) | https://docs.tryton.org/8.2/authentication.html |
| Company module design | https://docs.tryton.org/8.2/modules-company/design.html |
| User Role module | https://docs.tryton.org/8.2/modules-user-role/ |
| `res` module design (users, groups, login attempts) | https://docs.tryton.org/8.2/server/modules/res/design.html |
| Release notes (`8.0.0` — "Add REST API") | https://docs.tryton.org/8.2/server/releases.html |
| Logging redaction (`trytond.tools.logging.format_args` redacts `password`/`token`/`secret`) | https://docs.tryton.org/8.2/server/ref/tools/logging.html |
| Models API reference (`Model.__access__`, `Model.__rpc__`) | https://docs.tryton.org/8.2/server/ref/models.html |
| Backend API reference (`Database.list()` returns the list of Tryton database names) | https://docs.tryton.org/8.2/server/ref/backend.html |
| Database enumeration on the RPC interface (`common.db.list`; exposed by the official source, **not documented** in the 8.2 documentation) | https://code.tryton.org/tryton/-/blob/branch/8.2/trytond/trytond/protocols/dispatcher.py?plain=1 |

### 22.2 Project documents

| Document | Path |
|---|---|
| Project guidelines | `AGENTS.md` |
| Product vision | `planning/vision/PRODUCT-VISION-AND-SCOPE.md` |
| Business requirements | `planning/requirements/BUSINESS-REQUIREMENTS-DOCUMENT.md` |
| Requirements baseline | `planning/requirements/REQUIREMENTS-BASELINE-RECORD.md` |
| Software requirements specification | `planning/requirements/SOFTWARE-REQUIREMENTS-SPECIFICATION.md` |
| Requirements traceability matrix | `planning/requirements/REQUIREMENTS-TRACEABILITY-MATRIX.md` |
| ADR-001 — Onboarding model | `decisions/architecture-decisions/ADR-001-customer-onboarding-model.md` |
| ADR-002 — Database per customer | `decisions/architecture-decisions/ADR-002-database-per-customer.md` |
| ADR-003 — Application server architecture | `decisions/architecture-decisions/ADR-003-application-server-architecture.md` |
| Tryton capability research (Task 2.1) | `research/tryton/TRYTON-CAPABILITY-RESEARCH.md` |
| ADR-003 decision readiness review | `research/architecture/ADR-003-DECISION-READINESS-REVIEW.md` |
| Application server topology research | `research/architecture/APPLICATION-SERVER-TOPOLOGY-RESEARCH.md` |

### 22.3 Citation discipline

Every Tryton claim in this document is either (a) cited above, or (b) explicitly marked as an
absence **[Verified absence]** where no documentation describes the capability, or (c) tagged
**[Inferred]**, **[Unverified]** or **[Proposed]**. No claim is presented as verified without a
source.

During Task 2.6 citation verification, each URL in §22.1 was opened and checked for resolution and
claim support. Two mismatches were found and corrected: the `database.list` claim was re-cited to
the authoritative backend API reference and official source (the 8.2 `rpc.html` topic page does not
document `common.db.list`), and `TRYTOND_DATABASE_NAMES` was re-cited to `start_server.html`.
Additional official pages were added to §22.1 only where required to authoritatively support claims
already present in the text (REST 8.0 release note, logging redaction API, `Model.__access__` API,
backend `Database.list()`, and the official dispatcher source). No architecture conclusions,
requirement mappings, or ADR selections were changed.

---

## 23. Conclusions

### 23.1 What this research establishes

1. **The platform has a clean two-plane structure**, and the boundary is unusually well defined
   because Tryton provides *none* of the control-plane capabilities. There is no ambiguity about
   what must be built.
2. **Tenant isolation is engineered, not inherited.** Database-per-customer (ADR-002) supplies the
   strongest layer, but the guarantee depends on routing discipline, credential separation and
   session binding that the project must build and test.
3. **Tenant-context propagation is the critical path.** If it is correct, most isolation risks are
   contained. If it is wrong, nothing else compensates.
4. **Entitlement, audit, provisioning and observability are wholly custom** and represent the bulk
   of platform engineering.
5. **Custom code is trusted code**, and that is a business-model decision as much as a technical
   one.
6. **Several conclusions are topology-independent** and can inform ADR-003 without pre-empting it.

### 23.2 What this research does not establish

- No topology is selected.
- No schema, table or data model is proposed.
- No security policy, authentication mechanism or encryption standard is approved.
- No capacity, performance, availability, SLA, RPO or RTO figure is proposed.
- No ADR is created or modified.

### 23.3 Recommended next steps (not executed here)

1. Use §20.2 and §20.3 as input to the ADR-003 decision.
2. Resolve `OQ-008`, `OQ-013`, `OQ-014`, `OQ-016` before any control-plane design begins.
3. Treat `NQ-01`–`NQ-08` as candidate additions to the open-questions register, subject to the
   project's change-control process for frozen requirements.
4. Commission a dedicated threat-model exercise once topology is fixed.

---

## 24. File Change Record

### 24.1 Files created

| Path | Purpose |
|---|---|
| `research/architecture/SYSTEM-AND-TENANT-ARCHITECTURE-RESEARCH.md` | This document — Phase 2, Task 2.6 system and tenant architecture research |

### 24.2 Files modified

**None.**

### 24.3 Files explicitly not touched

- `decisions/architecture-decisions/ADR-001-customer-onboarding-model.md`
- `decisions/architecture-decisions/ADR-002-database-per-customer.md`
- `decisions/architecture-decisions/ADR-003-application-server-architecture.md`
- `planning/requirements/BUSINESS-REQUIREMENTS-DOCUMENT.md`
- `planning/requirements/REQUIREMENTS-BASELINE-RECORD.md`
- `planning/requirements/SOFTWARE-REQUIREMENTS-SPECIFICATION.md`
- `planning/requirements/REQUIREMENTS-TRACEABILITY-MATRIX.md`
- `research/tryton/TRYTON-CAPABILITY-RESEARCH.md`
- `research/architecture/ADR-003-DECISION-READINESS-REVIEW.md`
- `research/architecture/APPLICATION-SERVER-TOPOLOGY-RESEARCH.md`

### 24.4 Compliance confirmation

| Constraint | Status |
|---|---|
| Only the Task 2.6 document created | ✅ |
| No schema / tables / columns / ERD | ✅ |
| No application-server topology selected | ✅ |
| ADR-001/002/003 unmodified | ✅ |
| Frozen BRD/SRS/RTM unmodified | ✅ |
| Requirement IDs unchanged | ✅ |
| No security policy or auth mechanism finalized | ✅ |
| No numeric capacity/performance/SLA/RPO/RTO invented | ✅ |
| Tryton not installed | ✅ |
| Graphify not installed or run | ✅ |
| No code produced | ✅ |
| Six-phase roadmap unchanged | ✅ |
| Phase 3–6 not started | ✅ |

---

**End of document.**






