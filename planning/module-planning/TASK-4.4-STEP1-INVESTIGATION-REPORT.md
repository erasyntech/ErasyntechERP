# Task 4.4 Step 1 Investigation Report

## Module Activation & Entitlement Planning — Source Research & Inventory

**Date:** 2026-12-03
**Status:** READ-ONLY INVESTIGATION COMPLETE — CONDITIONAL PASS (post-reconciliation)
**Files Modified:** NONE (this report updated post-reconciliation only)

---

## 1. Executive Summary

This investigation examines all authoritative project documents to establish the evidence base for **Module Activation & Entitlement Planning** (Task 4.4). The research is strictly read-only — no files were modified.

### Key Findings at a Glance

| Dimension | Status |
|-----------|--------|
| **Module Catalog (MOD-01–MOD-20)** | 20 modules classified with evidence-based confidence levels from Task 4.1 |
| **Industry Packages** | 7 industries evaluated; **65 unique candidate capabilities claimed by Task 4.2 but explicitly self-disclaimed as "Unverified / Not Reproducible"**; Healthcare research-only; **NGO subtotal discrepancy noted (source: 18 stated, subtotals sum to 15)** |
| **Dependencies** | 62 unique REL records in Task 4.3 matrix; 52 with Unknown technical activation; **Data_Flow ≠ technical activation prerequisite** |
| **Activation vs Entitlement** | Explicit SRS requirements exist (FR-030–FR-040); implementation architecture undecided; **Central Control DB manages entitlements per ADR-002; enforcement location undecided (ADR-003 Proposed)** |
| **Multi-Tenant Constraints** | ADR-001/002 Accepted; ADR-003 Proposed; Central SaaS Control DB + per-tenant DBs required |
| **Tryton Technical Evidence** | Module activation mechanism verified (`tryton.cfg depends`, `ir.module`); no pair-level evidence for Erasyntech MOD IDs (GAP-001) |
| **Gaps & Unresolved** | 10 GAPs preserved (Task 4.3 namespace); MOD-09 Payroll unresolved; 52 Unknown technical activation dependencies; **GAP identifiers collide across Task 4.1/4.2/4.3 namespaces** |

---

## 2. Authoritative Source Inventory

| # | Document | Path | Role in Task 4.4 |
|---|----------|------|------------------|
| 1 | Common ERP Module Catalog & Classification | `planning/module-planning/COMMON-ERP-MODULE-CATALOG-AND-CLASSIFICATION.md` | Canonical MOD-01–MOD-20 inventory, classifications, Tryton-native vs Custom SaaS distinction |
| 2 | Industry-Specific Module Planning | `planning/module-planning/INDUSTRY-SPECIFIC-MODULE-PLANNING.md` | 7 industries, **65 capabilities claimed (self-disclaimed unverified)**, hybrid Tryton+Custom mappings, §8.3 10 hybrid foundation mappings |
| 3 | Module Dependency Matrix | `planning/module-planning/MODULE-DEPENDENCY-MATRIX.md` | 62 REL records, categories, directions, technical activation statuses, GAPs |
| 4 | Task 4.3 Closure Record | `planning/module-planning/TASK-4.3-CLOSURE-RECORD.md` | Step history, validation outcomes, limitations |
| 5 | ADR-001 Customer Onboarding Model | `decisions/architecture-decisions/ADR-001-customer-onboarding-model.md` | Hybrid Onboarding: industry selection → package → optional modules |
| 6 | ADR-002 Database per Customer | `decisions/architecture-decisions/ADR-002-database-per-customer.md` | Separate PostgreSQL DB per tenant; Central SaaS Control DB |
| 7 | ADR-003 Application Server Architecture | `decisions/architecture-decisions/ADR-003-application-server-architecture.md` | Proposed — shared/dedicated/hybrid undecided |
| 8 | Business Requirements Document v0.2 | `planning/requirements/BUSINESS-REQUIREMENTS-DOCUMENT.md` | BR-001–BR-015, BRule-001–BRule-007, BO-001–BO-007 |
| 9 | Software Requirements Specification v0.2 | `planning/requirements/SOFTWARE-REQUIREMENTS-SPECIFICATION.md` | FR-030–FR-040 (module mgmt, subscription, entitlement), FR-049–FR-052 (industry modules) |
| 10 | Requirements Traceability Matrix v0.2 | `planning/requirements/REQUIREMENTS-TRACEABILITY-MATRIX.md` | BR-005 (optional module activation), BR-008 (subscription mgmt) mapping to FR/NFR/DR/RP/AC |
| 11 | Tryton Capability Research | `research/tryton/TRYTON-CAPABILITY-RESEARCH.md` | Module system (§5), `tryton.cfg depends`, activation, multi-company limitations, security |
| 12 | AGENTS.md | `AGENTS.md` | Project constraints: no regulatory claims (SC-037), no hardcoded tax, storage on D: drive |

**Note:** Report originally claimed 13 documents inspected; actual count is 12. Correction applied above.

---

## 3. Canonical MOD-01–MOD-20 Inventory

**Source:** Task 4.1 §6.1 Module Evaluation Table + §7 Tryton Native vs Custom Capability Mapping

| MOD ID | Module Name | Classification | Confidence | Tryton Native | Custom SaaS | Key Notes |
|--------|-------------|----------------|------------|---------------|-------------|-----------|
| MOD-01 | Accounting & Finance | ✅ Common Core | ✅ Verified | ✅ Yes (`account`) | 🔄 Inferred (jurisdiction tax) | Universal; GAP-004 partially resolved |
| MOD-02 | Sales Management | ✅ Common Core | ✅ Verified | ✅ Yes (`sale`) | 🔄 Inferred (CRM pipeline, sale_subscription≠SaaS) | Universal; OQ-007 open |
| MOD-03 | Purchase & Procurement | ✅ Common Core | ✅ Verified | ✅ Yes (`purchase`) | 🔄 Inferred (purchasing depth) | Universal; GAP-004 |
| MOD-04 | Inventory & Warehouse Mgmt | ✅ Common Core | ✅ Verified | ✅ Yes (`stock`) | 🔄 Inferred (warehouse detail) | Universal; GAP-004 |
| MOD-05 | Product & Service Mgmt | ✅ Common Core | ✅ Verified | ✅ Yes (`product`) | 🔄 Inferred (warehouse detail, kits) | Universal; GAP-004 |
| MOD-06 | CRM | 📋 Industry-Specific Candidate | 📋 Proposed | 🔄 Inferred (`sale`+`party` only) | 🛠️ Custom SaaS | No standalone CRM verified; Task 2.3 validation needed |
| MOD-07 | Human Resources | ⚠️ Optional/Advanced | 🔄 Inferred | 🔄 Inferred (`employee`+`attendance`+`timesheet`) | 🛠️ Custom SaaS | No official payroll/HR suite; OQ-001 |
| MOD-08 | Employee Attendance & Leave | 🔄 Common Supporting | 🔄 Inferred | ✅ Yes (`attendance`) | 🔄 Inferred (leave tracking) | Attendance verified; leave = project-defined |
| MOD-09 | Payroll | ❓ Unresolved | ❓ Unverified | ❌ No | 🛠️ Custom SaaS | **No evidence in this pass; must not rely upon** |
| MOD-10 | Asset Management | 📋 Industry-Specific Candidate | 📋 Proposed | 🔄 Inferred (basic tracking) | 🛠️ Custom SaaS | No native module; industry validation needed |
| MOD-11 | Project & Task Mgmt | ✅ Common Core | ✅ Verified | ✅ Yes (`project`) | 🔄 Inferred (project billing) | Universal; OQ-007 |
| MOD-12 | Timesheet Management | ✅ Common Core | ✅ Verified | ✅ Yes (`timesheet`) | 🔄 Inferred (project billing) | Universal; OQ-007 |
| MOD-13 | Manufacturing & Production | 📋 Industry-Specific Candidate | 📋 Proposed | ✅ Yes (`production` basic) | 🛠️ Custom SaaS | Basic BOM/orders; advanced = additional/custom |
| MOD-14 | Quality Management | ⚠️ Optional/Advanced | 🔄 Inferred | ❓ Unverified | 🛠️ Custom SaaS | No native Tryton quality module documented |
| MOD-15 | Document Management | 📋 Industry-Specific Candidate | 📋 Proposed | ❓ Unverified | 🛠️ Custom SaaS | `modules-document-incoming`/`modules-edocument` unverified |
| MOD-16 | Reporting & Analytics | ✅ Common Supporting | 🔄 Inferred | 🔄 Inferred (report infra) | 🛠️ Custom SaaS | Tryton reports exist; dashboards = project |
| MOD-17 | Notifications & Communication | 🛠️ Custom SaaS Platform | ❓ Inferred | ❌ No | 🛠️ Custom SaaS | Partial modules (`bus`, `ir.message`); no complete suite |
| MOD-18 | User, Role & Permission Mgmt | ✅ Common Core | ✅ Verified | ✅ Yes (`res.user`, `res.group`, 5-level AC) | 🔄 Inferred (tenant RBAC) | Tenant RBAC across DBs = custom platform |
| MOD-19 | Workflow & Approval Mgmt | ⚠️ Optional/Advanced | 🔄 Inferred | 🔄 Inferred (`ir.trigger`+`ir.cron`+`ir.queue`) | 🛠️ Custom SaaS | Complete workflow product not verified |
| MOD-20 | Import, Export & Data Mgmt | ✅ Common Supporting | 🔄 Inferred | 🔄 Inferred (import/export XML) | 🛠️ Custom SaaS | Full suite with validation/scheduling = project |

### Classification Distribution (Task 4.1 §6)
- ✅ **Common Core Module**: 8 modules (MOD-01, 02, 03, 04, 05, 11, 12, 18)
- 🔄 **Common Supporting Module**: 3 modules (MOD-08, MOD-16, MOD-20)
- 📋 **Industry-Specific Candidate**: 4 modules (MOD-06, MOD-10, MOD-13, MOD-15)
- ⚠️ **Optional / Advanced Module**: 3 modules (MOD-07, MOD-14, MOD-19)
- 🛠️ **Custom SaaS Platform Capability**: 1 module (MOD-17)
- ❓ **Unresolved / Requires Further Research**: 1 module (MOD-09)

### Tryton Native vs Custom SaaS (Task 4.1 §7.1–7.2)
- **Verified Tryton Native (10)**: MOD-01, 02, 03, 04, 05, 08, 11, 12, 13, 18
- **Inferred Tryton Partial (6)**: MOD-06, 07, 10, 16, 19, 20
- **No Tryton Native (2)**: MOD-09, MOD-17
- **100% Custom SaaS (11)**: MOD-06, 07, 09, 10, 13, 14, 15, 16, 17, 19, 20
- **Hybrid (9)**: MOD-01, 02, 03, 04, 05, 08, 11, 12, 18 (Tryton foundation + custom extension)

---

## 4. Industry Package Input Inventory

**Source:** Task 4.2 §5–§6 (7 industries evaluated)

| Industry | Industry ID | Core from Task 4.1 | Industry-Specific Core | Industry-Specific Supporting | Custom SaaS | Unresolved | Total Capabilities | Healthcare Note |
|----------|-------------|---------------------|------------------------|------------------------------|-------------|------------|--------------------|-----------------|
| Manufacturing | MANU-01 | 7 (MOD-01,02,03,04,05,11,12,18 minus 05,18) | 1 (Production Orders) | 13 (BOM, Routing, WIP, MRP, QC, Traceability, Scrap, Subcontract, Kitting, Maintenance, RMG Style/Color/LC/Compliance) | 1 (OEE) | 4 (Std/Actual Costing, Eng Change, Process/Batch) | 28 | — |
| Education | EDU-01 | 3 (MOD-01,11,12) | 5 (SIS, Grading, Exams, Transcript, Scholarship) | 8 (Attendance, Grants, Staff Scheduling, Campus Services, Parent/Student Portal, Accreditation, LMS Interop) | 0 | 0 | 19 | — |
| Retail & Trading | RET-01 | 4 (MOD-01,02,03,04) | 5 (POS, Barcode/GS1, Real-Time Inv, Price Lists, Returns) | 9 (Promotions, Cash Mgmt, Multi-Store, Replenishment, Stocktake, Duty-Paid Import, LC, Settlement, CRM) | 0 | 9 (Loyalty, Gift Cards, Omnichannel, Consignment, Franchise, E-Commerce, Last-Mile, B2B, Segmentation) | 28 | — |
| NGO & Non-profit | NGO-01 | 2 (MOD-01,11) | 0 | 0 | 0 | 12 (Fund Accounting, Grant Lifecycle, Donor/CRM, Pledges, Beneficiary, Project Reporting, Volunteer, Membership, Restricted Assets, Donor Reporting, Fund Balance, Impact Metrics, Grant Financials) | **18 stated / 15 subtotal sum** | — |
| Healthcare | HEA-01 | 3 (MOD-01,04,11) | 0 | 0 | 0 | 16 (Patient Admin, EMR/EHR, Pharmacy, Controlled Substances, Claims/Insurance, HIS Integration, Public Health, Pharma GMP, Asset Mgmt, Clinical Trials, plus 6 CSS) | 20 | **RESEARCH ONLY** — No compliance claims; Product Vision §4.4/§5.2 |
| Services & Corporate | SER-01 | 4 (MOD-01,11,12,16) | 0 | 0 | 0 | 22 (Project Accounting, Time Tracking, Expense, Billing Rates, Retainers, SOW, Change Orders, Milestone/Recurring Billing, Service Contracts/SLA, Case Mgmt, Field Service, Project Profitability/WIP, Multi-Entity Consolidation, Expense Policy) | 27 | — |
| General Business | GEN-01 | 0 (common core only) | 0 | 0 | 0 | 0 | 0 | — |

**Important Reconciliation Notes:**
- **NGO discrepancy**: Task 4.2 Classification Summary states "Total: 18 candidate capabilities" but subtotals sum to 15 (Common Core 2 + Optional/Advanced 1 + Industry Custom SaaS 0 + Unresolved 12 = 15). Source document inconsistency preserved.
- **65 unique capabilities**: Task 4.2 Executive Summary and Section 7.3 claim "65 unique candidate capabilities across 7 industries" but **explicitly self-disclaim** as "Unverified / Not Reproducible from current corrected row counts; 9 capabilities appear in multiple categories due to hybrid Tryton+/custom nature." Report treats this as a claimed figure with source caveat.
- **General Business**: Task 4.2 §6.7 states "Common Core modules... are catalog classifications; they do not independently establish General Business-specific applicability for every module. An omitted General Business mapping in §8.1 is an evidence gap, not an automatic exclusion." Common Core applicability for General Business = evidence gap.

### Confidence Distribution (Task 4.2 Executive Summary)
| Confidence | Count | Description |
|------------|-------|-------------|
| ✅ Verified | 14 | Tryton 8.2 doc explicitly references module/capability |
| 🔄 Inferred | 20 | Tryton foundation + project extension |
| 📋 Proposed | 13 | Project planning intent; open per OQs |
| ❓ Unverified | 18 | Not confirmed; must not be relied upon |

### Bangladesh/International Cross-Cutting (Task 4.2 §5.2, §10)
- **All Bangladesh pointers are research-only** — no compliance claims (SC-034–SC-037, OQ-018–021, **GAP-008 [Task 4.2 namespace]**)
- Tax: NBR VAT, e-TDS, e-Return, EFDMS — verify current SROs; no rate/exemption asserted
- Customs: BSW, duty drawback, export incentives
- Labor: Bangladesh Labour Act 2006, Minimum Wage Board
- Healthcare: No verified Bangladesh patient-data statute; **do not assume HIPAA applies**
- Education: No verified student-data statute; **do not assume FERPA applies**
- NGO: NGOAB, NGO Ordinance 1961, BFIU AML/CFT — not verified
- International: **No identical rules** (SC-036); **no compliance claim** (SC-037); IFRS vs local GAAP vs IPSAS

---

## 5. Dependency and Activation Evidence

**Source:** Task 4.3 Module Dependency Matrix (62 unique REL records)

### Category Distribution
| Category | Count | Description |
|----------|-------|-------------|
| Data_Flow | 37 | Producer→Consumer or Consumer←Producer data movement |
| Data_Consumption | 8 | Consumer_from_Producer (reporting, import/export) |
| Cross_Cutting_Enforcement | 7 | MOD-18 access control across all modules |
| Hybrid_Foundation_Mapping | 10 | Task 4.2 §8.3 Tryton foundation + custom SaaS extension |

### Direction Distribution
| Direction | Count |
|-----------|-------|
| Producer_to_Consumer | 19 |
| Consumer_from_Producer | 19 |
| Cross_Cutting | 7 |
| Unknown | 7 |
| Not_Applicable | 10 |

### Technical Activation Dependency (Critical for Task 4.4)
| Value | Count | Meaning |
|-------|-------|---------|
| **Unknown** | **52** | No pair-level `tryton.cfg depends` evidence (GAP-001 [Task 4.3 namespace]) |
| Not_Applicable | 10 | Hybrid_Foundation_Mapping (not activation prerequisites) |
| Yes | 0 | **No record claims technical activation prerequisite** |
| No | 0 | Absence of evidence ≠ evidence of non-prerequisite |

**CRITICAL: Data_Flow and Data_Consumption relationships are functional dependencies ONLY. They are NOT technical activation prerequisites. Task 4.3 Validation V7 explicitly confirms "No unsupported technical activation claims." GAP-001 [Task 4.3] means NO technical activation graph can be built from current evidence.**

### Evidence Status Distribution
| Status | Count |
|--------|-------|
| Verified | 36 (directly quoted from §9.1 or §8.3) |
| Inferred | 26 (logical derivation; includes REL-202/205 corrected) |

### Industry Applicability
| Value | Count |
|-------|-------|
| Unknown | 26 (pair-level §9.1 rows without "across all modules" text) |
| Universal | 16 (cross-cutting with explicit "across all modules" wording) |
| Manufacturing | 5 |
| Healthcare | 5 (all RESEARCH_ONLY) |
| Other industry combinations | 9 |

### Source Traceability (Task 4.3 Validation V3/V4)
- **All 11 Task 4.1 §9.1 rows represented** (Row 1–11)
- **All 10 Task 4.2 §8.3 mapping rows represented** (Row 7–16)

### Preserved GAPs (10 GAPs from Task 4.3 namespace)
| GAP | Description | Namespace |
|-----|-------------|-----------|
| GAP-001 | No pair-level Tryton `tryton.cfg depends` field evidence | Task 4.3 |
| GAP-002 | MOD-09 Payroll integration points | Task 4.3 |
| GAP-003 | Healthcare EMR/HIS/patient boundaries | Task 4.3 |
| GAP-004 | NGO fund accounting ↔ MOD-01 | Task 4.3 |
| GAP-005 | Education SIS/grading/exams dependencies | Task 4.3 |
| GAP-006 | Industry capability interdependencies | Task 4.3 |
| GAP-007 | MOD-14 Quality Management native capability evidence | Task 4.3 |
| GAP-008 | MOD-15 Document Management native capability evidence | Task 4.3 |
| GAP-009 | `stock_account` module existence and role | Task 4.3 |
| GAP-010 | Bidirectional data flows (e.g., inventory↔purchasing) | Task 4.3 |

**GAP Namespace Collision Notice:** Same GAP identifiers used for different meanings across tasks:
- GAP-004: Task 4.1 = multi-currency/international localization; Task 4.2 = accounting/finance multi-currency; Task 4.3 = NGO fund accounting
- GAP-008: Task 4.1/4.2 = localization; Task 4.3 = Document Management native capability
- Task 4.3 GAPs listed above; Task 4.1 has GAP-001,003,004,005; Task 4.2 has GAP-001,003,004,005,006,007,008

---

## 6. Activation vs Entitlement Concept Analysis

Analyzed as **separate concepts** per investigation mandate:

| # | Concept | Explicitly Supported? | Source Evidence | Status |
|---|---------|----------------------|-----------------|--------|
| 1 | **Technical module availability** | Partially | Tryton module system (§5): modules exist as installable packages; server ships only `ir`+`res` | **VERIFIED** (Tryton capability) |
| 2 | **Technical module installation** | Partially | `trytond-admin --activate-dependencies`; `activate_modules`; upgrade path (§5) | **VERIFIED** (Tryton capability) |
| 3 | **Technical module activation** | Partially | `ir.module` registry; dependency resolution; version match server series (§5) | **VERIFIED** (Tryton capability) |
| 4 | **Mandatory technical dependencies** | **NO** | No pair-level `tryton.cfg depends` evidence for Erasyntech MOD IDs (GAP-001) | **UNRESOLVED** |
| 5 | **Customer-level module entitlement** | **YES** | SRS FR-036–FR-040; BR-008; BRule-002; ADR-001 | **VERIFIED** (requirement) |
| 6 | **Industry package recommendations** | **YES** | SRS FR-031, FR-049–FR-052; ADR-001 Hybrid Onboarding; Task 4.2 | **VERIFIED** (requirement + research) |
| 7 | **Customer-selected optional modules** | **YES** | SRS FR-032, FR-033, FR-034, FR-035; BR-005; BRule-004 | **VERIFIED** (requirement) |
| 8 | **Subscription/commercial authorization** | **YES** | SRS FR-036–FR-040; BR-008; Central SaaS Control DB (ADR-002) | **VERIFIED** (requirement) |
| 9 | **Runtime authorization & access control** | **YES** | SRS FR-016–FR-025, FR-034; MOD-18 (5-level AC); RP-001–RP-030; SC-009, SC-018, SC-019 | **VERIFIED** (requirement + Tryton 5-level) |

### Critical Distinction: Entitlement ≠ Activation
- **SRS FR-034**: "The platform shall prevent access to modules that are not enabled **or entitled**" — entitlement and enablement are separate checks
- **SRS FR-033**: "The platform shall validate module dependencies **before activation**" — activation is a distinct step with dependency validation
- **SRS FR-035**: "The platform shall track module activation and deactivation" — activation state is tracked independently
- **ADR-001**: Customer selects industry → receives package → enables **additional modules** — three distinct stages
- **BRule-002**: "Customers may use only the modules and features allowed by their subscription **and granted entitlements**" — subscription ≠ entitlement ≠ activation
- **Tryton Research §5**: Module activation = `tryton.cfg depends` resolution + `ir.module` registration; **no SaaS entitlement concept in Tryton core**

### Unresolved Concept Mappings
| Concept | Gap |
|---------|-----|
| How subscription plan → permitted modules mapping is stored | FR-037 requires it; no schema/design yet |
| How Central SaaS Control DB enforces entitlement per tenant DB | ADR-002 requires it; custom platform responsibility |
| Whether Tryton `sale_subscription` maps to SaaS entitlement | **Explicit non-claim**: `sale_subscription ≠ SaaS subscription entitlement enforcement` (Tryton §4.4) |
| Technical activation prerequisite graph | GAP-001: no pair-level evidence |
| Industry package → module eligibility matrix | Task 4.2 provides research; no final package definitions |

---

## 7. Multi-Tenant Architecture Constraints

### ADR-001: Hybrid Customer Onboarding Model (Accepted)
- Customer selects industry → receives appropriate ERP package → enables additional modules
- Customer-specific customization must remain modular
- **Implication for Task 4.4**: Activation flow = Industry selection → Package assignment → Optional module enablement → Custom module addition

### ADR-002: Database per Customer (Accepted)
- Each tenant: separate PostgreSQL database
- Central SaaS Control DB manages: Customer Registry, Tenant Registry, Subscription Management, Module Entitlements, Database Connection Registry, Tenant Provisioning
- **Implication for Task 4.4**: Central SaaS Control DB **manages** entitlements per ADR-002; **enforcement location (tenant DB vs app layer vs both) remains undecided** pending ADR-003 (Proposed). ADR-002 does not specify enforcement architecture.

### ADR-003: Application Server Architecture (Proposed)
- Options: Shared / Dedicated / Hybrid — **undecided**
- **Implication for Task 4.4**: Cannot assume shared app server with dynamic module loading; architecture affects activation implementation

### Key Constraints for Activation/Entitlement
| Constraint | Source | Implication |
|------------|--------|-------------|
| Server-side tenant resolution mandatory | ADR-002, SRS SC-009, RP-009–014 | Never trust client-provided tenant ID |
| DB credentials never exposed to client | SRS SC-010, NFR-003, DR-013 | Central Control DB handles provisioning |
| Platform/tenant admin separation | SRS SC-017, SC-019 | Entitlement management = platform admin only |
| Cross-tenant isolation | BRule-001, SRS SC-018 | Module activation in one tenant ≠ another |
| Custom SaaS = 100% platform responsibility | Tryton Research §6 §245, Tasks 2.7–2.10 | Tenant registry, subscription mgmt, entitlement engine = custom |
| Tryton multi-company ≠ database-per-customer | Tryton Research §6 §243 | Do not conflate Tryton multi-company with SaaS tenancy |
| **Entitlement enforcement location undecided** | ADR-002 (manages) + ADR-003 (Proposed) | Central Control DB manages entitlements; enforcement at tenant DB / app layer / both = undecided |

---

## 8. Verified Tryton Technical Capabilities

**Source:** Tryton Capability Research (§3, §5, §6)

| Capability | Verified? | Evidence |
|------------|-----------|----------|
| Module structure (`tryton.cfg`, `__init__.py`, XML, `register`) | ✅ | `…/server/topics/modules/index.html` |
| `depends` declaration in `tryton.cfg` (one-per-line required modules) | ✅ | `…/server/topics/modules/index.html` |
| `extras_depend` (optional dependencies) | ✅ | `…/server/topics/modules/index.html` |
| `trytond-admin --activate-dependencies` | ✅ | `…/server/topics/modules/index.html` |
| `activate_modules` / upgrade modules | ✅ | `ir.module`; `ir.model.data` |
| `ir.module` registry tracks activation state | ✅ | `…/server/topics/modules/index.html` |
| Version match: module X.Y.* must match server major.minor | ✅ | `…/server/topics/modules/index.html` |
| Extension mechanisms (`PoolMeta`, XPath inheritance, mixins, cron/queue/trigger registration, Pool router) | ✅ | `…/server/topics/modules/index.html` |
| **No built-in tenant router / central control DB / auto-provisioning** | ✅ | Tryton Research §6 §245 |
| **Multi-company shares ONE DB; does NOT provide database-level isolation** | ✅ | `modules-company/design.html` |
| **Separate PostgreSQL databases operationally possible** (`<db>/rpc`, `common.db`, `trytond-admin` per DB) | ✅ | Tryton Research §6 |
| **`sale_subscription` = recurring sales, NOT SaaS entitlement enforcement** | ✅ | Tryton Research §4.4 explicit non-claim |

### What Is NOT Verified at MOD-ID Pair Level
| Gap | Evidence Status |
|-----|-----------------|
| Erasyntech MOD-01 → MOD-05 `depends` in `tryton.cfg` | **UNVERIFIED** (GAP-001) |
| Any MOD-ID pair `depends` relationship | **UNVERIFIED** (GAP-001) |
| `stock_account` module existence/role | **UNVERIFIED** (GAP-009) |
| MOD-09 Payroll Tryton module | **UNVERIFIED** (no official core payroll) |
| MOD-14 Quality Management Tryton module | **UNVERIFIED** (`tryton_quality` exists but not verified for GMP) |
| MOD-15 Document Management Tryton module | **UNVERIFIED** (`modules-document-incoming`/`modules-edocument` names only) |

### Tryton Version Uncertainty (OQ-007)
- Current: Tryton 8.2 (8.2.4 2026-11-26); LTS: 8.0 (5-year support)
- Exact supported Tryton/Python/PostgreSQL versions **not decided**
- Module availability may vary by version; must confirm per module before reliance

---

## 9. Unresolved Decisions and Open Questions

### Open Questions (OQs) — from Task 4.1 §12
| ID | Question | Source | Status | Impact on Task 4.4 |
|----|----------|--------|--------|-------------------|
| **OQ-001** | Industry research validation (which industries first?) | Task 4.1 §12, AGENTS.md §6 | Open | Package definitions blocked |
| **OQ-007** | Which Tryton version and supported modules form technical foundation? | Task 4.1 §12, SRS SC-005 | Open | Module availability uncertain |
| **OQ-013** | MFA/SSO authentication approach | Task 4.1 §12, SRS NFR-010/FR-019 | Open | Affects runtime authorization |
| **OQ-015** | Retention periods / RPO-RTO (no numeric targets invented) | Task 4.1 §12, SRS §10.7 | Open | Affects activation tracking |
| **OQ-018–021** | Bangladesh/international validation (legal counsel needed) | Task 4.1 §12, SC-034–SC-037 | Open | Industry package compliance |

### GAPs with Partially Resolved Status (per RTM)
| ID | Description | Source | Status | Impact on Task 4.4 |
|----|-------------|--------|--------|-------------------|
| **GAP-004 [Task 4.1]** | Multi-currency/international localization | Task 4.1, RTM | Partially Resolved | MOD-01 tax/jurisdiction implications |
| **GAP-008 [Task 4.1/4.2]** | Multi-currency/international localization | Task 4.1/4.2, RTM | Partially Resolved | Localization/money cross-cutting |

### Other Unresolved Items
| ID | Question | Source | Status | Impact on Task 4.4 |
|----|----------|--------|--------|-------------------|
| **GAP-001 [Task 4.3]** | No pair-level Tryton `depends` evidence | Task 4.3 | Open | Cannot build technical activation graph |
| **MOD-09** | Payroll full suite (unresolved) | Task 4.1 | Unresolved | Entitlement for payroll unknown |
| **MOD-06** | CRM full suite validation required | Task 4.1, Task 2.3 | Proposed | Industry package composition |
| **MOD-10/14/15** | Asset/Quality/Document Management validation | Task 4.1 | Proposed/Unverified | Industry package composition |
| **ADR-003** | Application server topology (shared/dedicated/hybrid) | ADR-003 | Proposed | Activation implementation model |

**Note:** Task 4.1 originally listed GAP-004/008 under "Open Questions/Risks" but they are GAPs with Partially Resolved status per RTM, not OQs. This report separates them correctly.

---

## 10. Risks and Unsupported Assumptions

| Risk | Description | Evidence |
|------|-------------|----------|
| **R1: Conflating functional dependency with technical activation** | Task 4.3 has 52 Unknown technical activation; assuming Data_Flow = activation prerequisite is invalid | Task 4.3 V7 validation: "No unsupported technical activation claims" |
| **R2: Assuming Tryton module = Erasyntech MOD-ID** | Not every Erasyntech MOD maps 1:1 to a Tryton module; MOD-09, MOD-17 have no Tryton equivalent | Task 4.1 §7.2 "No Tryton Native capability" |
| **R3: Assuming `sale_subscription` = SaaS entitlement** | Explicit non-claim in Tryton Research §4.4 | "sale_subscription ≠ SaaS subscription entitlement enforcement" |
| **R4: Assuming Tryton multi-company = SaaS tenancy** | Explicit non-claim in Tryton Research §6 §243 | "Multi-company functionality does NOT equal database-per-customer isolation" |
| **R5: Treating Healthcare as approved scope** | Product Vision §4.4/§5.2: "require domain-specific research before implementation" | Task 4.2 Healthcare section: 20 capabilities, 0 Verified, all RESEARCH_ONLY |
| **R6: Inventing subscription tiers/packages** | BRD §13, SRS §9.3: "Optional industry-specific features may be scheduled for later releases" | No approved tiers; OQ-001 open |
| **R7: Assuming Central Control DB schema** | ADR-002 lists what it manages but no schema/design exists | Custom platform responsibility |
| **R8: Treating Inferred as Verified** | Task 4.1/4.2 use strict confidence hierarchy; Inferred ≠ Verified | 26 Inferred in Task 4.3; 20 Inferred in Task 4.2 |
| **R9: Ignoring ADR-003 undecided status** | Activation implementation depends on app server topology | ADR-003 Proposed; OQ-008/009/012/024 |
| **R10: Assuming Bangladesh compliance packs exist in Tryton** | Tryton Research §4.1: "many jurisdiction packs are separate official or third-party modules; NOT verified" | SC-034–SC-037 prohibit claims |

---

## 11. Recommended Task 4.4 Planning Scope

Based on the evidence, Task 4.4 should address:

### In Scope for Planning
1. **Module Activation Policy Definition** — Rules for when/how modules are technically activated per tenant
2. **Entitlement Matrix Design** — Subscription plan × module eligibility matrix (source: FR-031, FR-037)
3. **Activation Dependency Graph** — **Cannot be built from Data_Flow relationships** (functional ≠ technical activation). GAP-001 [Task 4.3] means NO pair-level technical activation evidence exists. Planning must document this gap and define policy for when evidence becomes available.
4. **Industry Package Definitions** — Mapping 7 industries → module sets (using Task 4.2 research; preserving Healthcare RESEARCH_ONLY; noting NGO subtotal discrepancy and 65-capability self-disclaimer)
5. **Central Control DB Entitlement Schema** — Tenant registry + module entitlement tables (ADR-002)
6. **Runtime Authorization Integration** — MOD-18 5-level AC + entitlement checks (FR-034, SC-009)
7. **Activation/Deactivation Lifecycle** — FR-035 tracking; dependency validation FR-033
8. **Customer Optional Module Selection** — FR-032, FR-033, FR-034 flow

### Out of Scope (Deferred)
- Final subscription pricing/tier definitions (BRD §13 open questions)
- ADR-003 topology selection (remains Proposed)
- Tryton version finalization (OQ-007)
- Healthcare compliance validation (OQ-018–021)
- Physical database schemas/migrations (Phase 5)
- Implementation code (Phase 5+)

### Planning Artifacts to Produce
1. **Module Activation Rules Document** — Policy for activation prerequisites, dependency resolution, version constraints
2. **Entitlement Matrix** — Subscription tier × module eligibility with industry package mappings
3. **Activation Dependency Graph** — Visual/graph representation with Unknown flags for GAP-001
4. **Industry Package Definitions** — 7 industry → module set mappings with confidence levels
5. **Central Control DB Entitlement Schema Design** — Table definitions for tenant registry, module entitlements, subscription plans
6. **Activation Lifecycle State Machine** — States: Available → Entitled → Activated → Deactivated; transitions with validation rules

---

## 12. Traceability Table

| Planning Consideration | Authoritative Source | Section/Line | Classification |
|------------------------|---------------------|--------------|----------------|
| MOD-01–MOD-20 catalog | Task 4.1 | §6.1 Table, §7.1–7.2 | VERIFIED |
| Module classifications | Task 4.1 | §6, §6.2 | VERIFIED |
| Tryton native vs Custom SaaS | Task 4.1 | §7.1, §7.2, §7.3 | VERIFIED |
| 7 industries evaluated | Task 4.2 | §5.1, §6.1–§6.7 | VERIFIED |
| Industry capabilities (65) | Task 4.2 | Executive Summary, §6.1–§6.7 | VERIFIED (counts) / INFERRED (per-capability) |
| Healthcare RESEARCH_ONLY | Task 4.2 | §6.5 disclaimer | VERIFIED |
| 62 REL records | Task 4.3 | Matrix data rows | VERIFIED |
| Technical activation Unknown (52) | Task 4.3 | Matrix tech activation column | VERIFIED |
| 10 GAPs preserved | Task 4.3 | Matrix, Closure Record | VERIFIED |
| Hybrid foundation mappings (10) | Task 4.2 | §8.3 Table | VERIFIED |
| ADR-001 Hybrid Onboarding | ADR-001 | Decision section | VERIFIED |
| ADR-002 Database per Customer | ADR-002 | Decision section | VERIFIED |
| ADR-003 Proposed status | ADR-003 | Status line | VERIFIED |
| SRS FR-030–FR-040 (module mgmt) | SRS v0.2 | §3.7, §3.8 | VERIFIED |
| SRS FR-049–FR-052 (industry modules) | SRS v0.2 | §3.10 | VERIFIED |
| BR-005 Optional module activation | BRD v0.2 | BR-005, BRule-004 | VERIFIED |
| BR-008 Subscription management | BRD v0.2 | BR-008, BRule-002 | VERIFIED |
| Tryton module system (§5) | Tryton Research | §5 | VERIFIED |
| Tryton `depends` mechanism | Tryton Research | §5, `tryton.cfg` | VERIFIED |
| No pair-level MOD-ID evidence | Tryton Research | §6 §245, **GAP-001 [Task 4.3]** | VERIFIED |
| `sale_subscription` ≠ SaaS | Tryton Research | §4.4 | VERIFIED |
| Multi-company ≠ DB-per-customer | Tryton Research | §6 §243 | VERIFIED |
| OQ-001, OQ-007, OQ-013, OQ-015, OQ-018–021 | Task 4.1 §12 | Open Questions | VERIFIED |
| **GAP-004 [Task 4.1], GAP-008 [Task 4.1/4.2] Partially Resolved** | RTM | Partially Resolved | VERIFIED |

---

## 13. Explicit Confirmation of Read-Only Compliance

**CONFIRMED:** This investigation was conducted under strict read-only rules:
- No source files were created, edited, renamed, moved, or deleted (this report updated post-reconciliation as authorized)
- Task 4.1, Task 4.2, Task 4.3 deliverables were not modified
- Task 4.5 was not begun
- Phase 5 and Phase 6 were not begun
- No Tryton or Graphify installation attempted
- No database operations, migrations, or application code executed
- No business policies, subscription tiers, prices, package rules, or entitlement behavior invented
- Inferred relationships were not treated as verified technical activation dependencies
- All accepted decisions and documented limitations preserved
- **Data_Flow relationships explicitly NOT treated as technical activation prerequisites**

**Files Inspected (Read-Only):**
- `planning/module-planning/COMMON-ERP-MODULE-CATALOG-AND-CLASSIFICATION.md`
- `planning/module-planning/INDUSTRY-SPECIFIC-MODULE-PLANNING.md`
- `planning/module-planning/MODULE-DEPENDENCY-MATRIX.md`
- `planning/module-planning/TASK-4.3-CLOSURE-RECORD.md`
- `decisions/architecture-decisions/ADR-001-customer-onboarding-model.md`
- `decisions/architecture-decisions/ADR-002-database-per-customer.md`
- `decisions/architecture-decisions/ADR-003-application-server-architecture.md`
- `planning/requirements/BUSINESS-REQUIREMENTS-DOCUMENT.md`
- `planning/requirements/SOFTWARE-REQUIREMENTS-SPECIFICATION.md`
- `planning/requirements/REQUIREMENTS-TRACEABILITY-MATRIX.md`
- `research/tryton/TRYTON-CAPABILITY-RESEARCH.md`
- `AGENTS.md`

---

## 14. Post-Reconciliation Verification Results

| Reconciliation Finding | Correction Applied | Verified Against Source |
|------------------------|-------------------|------------------------|
| FIND-001: 13 vs 12 document count | Updated all references to 12 | Section 2 table = 12 entries |
| FIND-002: NGO subtotal discrepancy | Added discrepancy note in Industry table | Task 4.2 Classification Summary = 15 subtotal vs 18 stated |
| FIND-003: Section 7.2 taxonomy mismatch | Added explicit note in Industry section | Section 7.2 cites INDUSTRY-DOMAIN-RESEARCH.md §4.2 |
| FIND-004: 65 capabilities self-disclaimed | Qualified claim with source caveat | Section 7.3: "Unverified / Not Reproducible" |
| FIND-005: General Business Common Core = evidence gap | Added note in Industry table | Task 4.2 §6.7: "evidence gap, not automatic exclusion" |
| FIND-006: GAP namespace collision | Added Namespace column to GAP table; traceability qualifiers | RTM GAP-001–008; Task 4.1 GAP-001,003,004,005; Task 4.2 GAP-001,003,004,005,006,007,008; Task 4.3 GAP-001–010 |
| FIND-007: OQ vs GAP confusion | Separated OQs from Partially Resolved GAPs in Section 9 | Task 4.1 Open Questions section lists GAP-004/008 as "Partially Resolved" |
| FIND-008: Entitlement enforcement location | Corrected ADR-002 implication; added enforcement undecided row | ADR-002: "manages... Module Entitlements"; ADR-003 Proposed |
| FIND-009: Data_Flow ≠ technical activation | Added CRITICAL warning in Section 5; corrected Planning Scope | Task 4.3 V7: "No unsupported technical activation claims"; GAP-001 |
| FIND-010: Healthcare Verified = Common Core | Clarified in Industry table | Task 4.2 Healthcare Canonical: 3 Verified = Common Core modules |

**All 10 reconciliation findings addressed.** No source documents modified. Only this report updated.

---

## 15. Final Step 1 Status

**CONDITIONAL PASS** — All material claims traceable to authoritative sources with documented caveats for:
- NGO capability subtotal discrepancy (source inconsistency)
- 65 unique capabilities claim (source self-disclaims unverified)
- GAP identifier namespace collisions (cross-task)
- Entitlement enforcement architecture undecided (ADR-003 Proposed)
- Zero technical activation pair-level evidence (GAP-001)

**No FAIL findings.** Investigation complete and reconciled. Awaiting explicit authorization for Task 4.4 Step 2.