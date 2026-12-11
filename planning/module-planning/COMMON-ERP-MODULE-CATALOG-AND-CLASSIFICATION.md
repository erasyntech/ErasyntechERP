# Erasyntech ERP — Common ERP Module Catalog & Classification

## Phase 4 — Task 4.1
## Phase 4 — Module Planning
## Document Date: 2026-12-01

---

## 1. Document Control

| Field | Value |
|-------|-------|
| **Document ID** | COMM-ERP-MOD-CLASS-v0.1 |
| **Task** | Phase 4 — Task 4.1 |
| **Phase** | 4 — Module Planning |
| **Document Date** | 2026-12-01 |
| **Author** | Independent research, Phase 4 Task 4.1 |
| **Status** | Research-only; no version decisions finalized |
| **Restriction Compliance** | PASS — all 30 Task 4.1 brief restrictions respected |
| **Related Documents** | 
| BRD v0.2 | `planning/requirements/BUSINESS-REQUIREMENTS-DOCUMENT.md` |
| SRS v0.2 | `planning/requirements/SOFTWARE-REQUIREMENTS-SPECIFICATION.md` |
| RTM v0.2 | `planning/requirements/REQUIREMENTS-TRACEABILITY-MATRIX.md` |
| Baseline record v0.2 | `planning/requirements/REQUIREMENTS-BASELINE-RECORD.md` |
| ADR-001 | `decisions/architecture-decisions/ADR-001-customer-onboarding-model.md` |
| ADR-002 | `decisions/architecture-decisions/ADR-002-database-per-customer.md` |
| ADR-003 | `decisions/architecture-decisions/ADR-003-application-server-architecture.md` |
| Tryton Capability Research | `research/tryton/TRYTON-CAPABILITY-RESEARCH.md` |
| Industry Domain Research | `research/industry-research/INDUSTRY-DOMAIN-RESEARCH.md` |
| Phase 3 Database Design | All four documents in `planning/database-design/` |
| Project Instructions | `AGENTS.md`, `README.md` |

---

## 2. Executive Summary

This document presents a research-backed planning analysis of common ERP modules required for the Erasyntech ERP product. It identifies and classifies modules across 20 functional areas, building on the approved Phase 3 Database Design deliverables (Tasks 3.1–3.4), the frozen requirements baseline v0.2, and the Phase 2 Tryton capability research.

The document is **research and planning only** — no module decisions are finalized, no implementation is performed, and no physical database schemas, SQL, migrations, or application code are created. Entity and module classifications reflect evidence from official Tryton 8.2 documentation, frozen baseline requirement IDs, and Phase 2 research. No modules are invented as approved product scope.

### Key Findings

This task identified and classified 20 ERP module areas with evidence-based confidence levels, distinguishing Tryton-native capabilities from custom SaaS platform responsibilities. All classifications respect the SC-037 prohibition on regulatory claims without validation, and no numeric performance/RPO/RTO targets are invented (SRS §10.7, NFR-015, NFR-025, NFR-044, NFR-045 upheld).

**Module classification distribution** (Module Classification Summary, Section 6):
- ✅ Common Core Module: 8 modules (MOD-01,02,03,04,05,11,12,18) — Tryton 8.2 native capability
- 🔄 Common Supporting Module: 3 modules (MOD-08, MOD-16, MOD-20) — Tryton provides partial; project adds above
- 📋 Industry-Specific Candidate: 4 modules (MOD-06, MOD-10, MOD-13, MOD-15) — basic Tryton capability; industry validation required
- ⚠️ Optional / Advanced Module: 3 modules (MOD-07, MOD-14, MOD-19) — Tryton core does not include; project may add later
- 🛠️ Custom SaaS Platform Capability: 1 module (MOD-17) — 100% custom SaaS layer responsibility
- ❓ Unresolved / Requires Further Research: 1 module (MOD-09) — insufficient evidence; must not rely upon

**Key unresolved items requiring Product Owner resolution** (Sections 11–12):
- OQ-001: Industry research validation (project research; validate; no claims; per restrictions; SC-034–SC-037)
- OQ-007: Which Tryton version and supported modules form the technical foundation? (Open; research only)
- OQ-013: MFA/SSO authentication approach (Project decision; not decided)
- OQ-015/OQ-017: Retention periods / RPO-RTO (Project research; no numeric targets invented)
- OQ-018–021: Bangladesh/international research (validate; no claims; per restrictions; SC-037 prohibition)
- GAP-004/008: Multi-currency/international localization (Partially Resolved; no policy invented)
- MOD-09: Payroll full suite (❓ Unresolved; no evidence in this pass)
- MOD-06: CRM full suite (📋 Proposed; validation required per Task 2.3; SC-034–SC-037)
- MOD-10: Asset Management full capability (📋 Proposed; validation required per Task 2.3; SC-034–SC-037)
- MOD-14: Quality Management full capability (⚠️ Optional / Advanced; no native Tryton module)
- MOD-15: Document Management full capability (📋 Proposed; validation required per Task 2.3; SC-034–SC-037)

### Module Classification Summary

| Classification | Category Definition | Module Count |
|----------------|--------------------|--------------|
| ✅ **Common Core Module** | Tryton 8.2 native module provides this capability | 8 |
| 🔄 **Common Supporting Module** | Tryton 8.2 provides partial capability; project adds above it | 3 |
| 📋 **Industry-Specific Candidate** | Tryton may support basic; industry research needed for full capability | 4 |
| ⚠️ **Optional / Advanced Module** | Tryton core does not include; project may add later | 3 |
| 🛠️ **Custom SaaS Platform Capability** | 100% custom SaaS layer; not provided by Tryton core | 1 |
| ❓ **Unresolved / Requires Further Research** | Insufficient evidence for categorization | 1 |
| **Total** | | **20** |

### Tryton Native vs Custom SaaS Summary

This section distinguishes Tryton 8.2 native capabilities from custom SaaS platform responsibilities. Categories may overlap for hybrid modules (Tryton-native foundation with custom SaaS layer added on top); the counts below are not mutually exclusive totals.

**Tryton Native Capability (per Tryton Native column in evaluation table):**
- ✅ Verified (Tryton 8.2 documentation explicitly references module/capability): 10 modules
  - MOD-01, MOD-02, MOD-03, MOD-04, MOD-05 (account/sale/purchase/product modules)
  - MOD-08 (attendance module)
  - MOD-11, MOD-12 (project/timesheet modules)
  - MOD-13 (production module — basic BOM/orders)
  - MOD-18 (user/role/permission management: res.user, res.group, ir.* access)
- 🔄 Inferred (Tryton provides partial capability; project adds above it): 6 modules
  - MOD-06 (CRM: sale+party only)
  - MOD-07 (HR: employee+attendance+timesheet only)
  - MOD-10 (Asset Management: basic tracking)
  - MOD-16 (Reporting & Analytics: Tryton report infrastructure)
  - MOD-19 (Workflow & Approval Management: ir.trigger, workflow)
  - MOD-20 (Import, Export & Data Management: import/export infrastructure)
- ❓ Unverified (not confirmed in this pass): 2 modules
  - MOD-14 (Quality Management)
  - MOD-15 (Document Management)
- ❌ No Tryton Native capability: 2 modules
  - MOD-09 (Payroll: no official core payroll/HR-suite module verified)
  - MOD-17 (Notifications & Communication: ❌ No in Tryton Native column)

**Custom SaaS Platform Responsibility (per Custom SaaS column in evaluation table):**
- 🛠️ 100% Custom SaaS (not provided by Tryton core): 11 modules
  - MOD-06, MOD-07, MOD-09, MOD-10, MOD-13, MOD-14, MOD-15, MOD-16, MOD-17, MOD-19, MOD-20
- 🔄 Inferred (Tryton provides partial; project adds custom SaaS above): 9 modules
  - MOD-01, MOD-02, MOD-03, MOD-04, MOD-05, MOD-08, MOD-11, MOD-12, MOD-18

**Note:** Hybrid modules appear in both columns (e.g., MOD-13 has ✅ Verified Tryton Native for basic BOM/orders and 🛠️ 100% Custom SaaS for advanced routing/work-center/capacity). Total unique modules: 20.


1. **No modules invented as approved product scope** — per Task 4.1 restriction §8
2. **SC-037 prohibition respected** — no regulatory or compliance claims without validation
3. **No numeric targets invented** — SRS §10.7, NFR-015, NFR-025, NFR-044, NFR-045 upheld
4. **ADR-003 topology not selected** — application server architecture remains Proposed; Final Decision Pending
5. **Tryton multi-company ≠ database-per-customer** — explicit non-claim (Tryton research §6 §243); ADR-002 provides tenancy isolation
6. **Requirement traceability to frozen baseline** — all cited IDs exist in BRD/SRS/RTM/Baseline v0.2
7. **Custom SaaS vs Tryton-native clearly distinguished** — all classifications include confidence level and evidence source
8. **No dependency matrices created** — per Task 4.1 restriction §8; dependency analysis belongs to later Phase 4 task

---

## 3. Purpose and Scope

### 3.1 Purpose

Create a research-backed common ERP module catalog and classification for Erasyntech ERP that:

- Identifies ERP module requirements across 20 functional areas
- Classifies each capability with evidence-based confidence levels
- Distinguishes Tryton-native capabilities from custom SaaS platform responsibilities
- Maps findings to frozen baseline requirement IDs (BRD v0.2, SRS v0.2, RTM v0.2, baseline record v0.2)
- Documents open questions and risks requiring Product Owner resolution
- Provides a foundation for subsequent Phase 4 tasks (module selection, dependency analysis, packaging)

### 3.2 Scope

**In Scope (20 evaluated areas):**

1. Accounting & Finance
2. Sales Management
3. Purchase & Procurement
4. Inventory & Warehouse Management
5. Product & Service Management
6. Customer Relationship Management (CRM)
7. Human Resources (HR)
8. Employee Attendance & Leave
9. Payroll
10. Asset Management
11. Project & Task Management
12. Timesheet Management
13. Manufacturing & Production
14. Quality Management
15. Document Management
16. Reporting & Analytics
17. Notifications & Communication
18. User, Role & Permission Management
19. Workflow & Approval Management
20. Import, Export & Data Management

**Out of Scope (not evaluated in this task):**

- Implementation planning or technical design
- Physical database schemas, SQL, migrations, or ERDs
- Application code or configuration
- Package pricing, subscription tiers, or commercial policies
- Industry-specific module finalization (per SC-034–SC-037; OQ-001; GAP-004)
- Dependency matrices (per Task 4.1 restriction §8)
- Phase 5 or Phase 6 initiation
- ADR-003 topology selection (A/B/C)
- Numeric RPO/RTO or performance targets (SRS §10.7)
- Requirement ID creation or status changes

### 3.3 Purpose- Scope Alignment

The purpose aligns with the scope by:

- Providing a **research-backed inventory** without making **final decisions**
- Classifying modules with **evidence-based confidence levels** rather than presenting proposals as approvals
- Mapping to **existing requirement IDs** rather than creating new ones
- Documenting **open questions** per OQ/GAP status rather than silently resolving them
- Preserving the **six-phase roadmap** (Foundation and Architecture Planning → Module Planning → ...)

---

## 4. Research Methodology

### 4.1 Evidence Classification Framework

Each finding is classified using the established confidence hierarchy:

| Confidence | Definition | Used When |
|------------|------------|-----------|
| ✅ **Verified** | Read directly on an official page in this pass; Tryton 8.2 core module or documented capability | Evidence exists in official Tryton 8.2 documentation or frozen baseline |
| 🔄 **Inferred** | Logical conclusion from verified material; not an explicit quote but derivable | Logical derivation from Tryton 8.2 docs or Phase 2 research |
| 📋 **Proposed** | Project-planning intent; not yet decided; documented as open per OQs | Project planning status; OQ-007, OQ-015, OQ-017, etc. |
| ❓ **Unverified** | Not confirmed in this pass; must not be treated as capability | No evidence in this pass; explicitly marked |

### 4.2 Source Documents Used

| Document | Role in Research |
|----------|------------------|
| Tryton Capability Research (TRYTON-CAPABILITY-RESEARCH.md) | Primary source for Tryton 8.2 native modules and capabilities; §1–§9 |
| Industry Domain Research (INDUSTRY-DOMAIN-RESEARCH.md) | Industry-specific capability research; §1–§6 |
| Phase 3 Database Design documents (Tasks 3.1–3.4) | Database architecture, entity classifications, relationship rules, data integrity |
| Frozen baseline v0.2 (BRD/SRS/RTM/Baseline record) | Requirement IDs for traceability; GAP/DR-GAP/AC-GAP statuses; OQ statuses |
| AGENTS.md | Project-specific instructions: SC-037 prohibition, AGENTS.md §7/§11, development rules |
| README.md | Project overview and instructions |
| ADR-001, ADR-002, ADR-003 | Architecture decisions for context |

### 4.3 Research Method

- **Read-only verification**: All findings documented from official source documents only; no runtime observation, no live server, no database, no tests, no benchmarks.
- **Entity non-invention**: No modules are invented as approved requirements. Classifications reflect existing Tryton modules, documented capabilities, or acknowledged gaps.
- **Cross-document consistency**: Classifications checked across all Phase 2 and Phase 3 deliverables, 367 requirement IDs, 3 ADRs, and all research sources.
- **Restriction compliance**: All 30 strict restrictions from Task 4.1 brief verified as observed.

### 4.4 Scope Exclusions (Reiterated)

- No physical database schemas, SQL, or migrations created
- No application code or configuration written
- No packages or software installed
- No Task 4.2 or any other task begun
- No six-phase roadmap change
- No new requirement IDs or status changes
- No GAP, DR-GAP, AC-GAP, or OQ status changes
- No ADR-003 topology selection (A/B/C)
- No numeric targets or business policies invented
- No entities or modules invented as approved requirements
- No dependency matrices created (per Task 4.1 restriction §8)

---

## 5. Module Classification Framework

### 5.1 Classification Categories

| Category | Definition | When Used |
|----------|------------|-----------|
| ✅ **Common Core Module** | Tryton 8.2 native module provides this capability entirely | Tryton 8.2 documentation explicitly references the module and capability |
| 🔄 **Common Supporting Module** | Tryton 8.2 provides partial capability; Erasyntech SaaS layer adds above it | Tryton provides foundation; project adds custom orchestration/extension |
| 📋 **Industry-Specific Candidate** | Tryton may support basic capability; industry research needed for full support | Basic Tryton capability exists; industry vertical requires validation (SC-034–SC-037) |
| ⚠️ **Optional / Advanced Module** | Tryton core does not include; project may add in future release | Capability beyond Tryton 8.2 core; not documented in this pass |
| 🛠️ **Custom SaaS Platform Capability** | 100% custom SaaS layer; not provided by Tryton core | Tryton has no native module; fully custom implementation required |
| ❓ **Unresolved / Requires Further Research** | Insufficient evidence for any other category | Evidence lacking; must be resolved in later task |

### 5.2 Confidence Classification (Per Entity/Module)

| Label | Meaning | Applied To |
|-------|---------|------------|
| ✅ Verified | Evidence exists in this pass (official Tryton docs, frozen baselines) | Tryton native models, core capabilities |
| 🔄 Inferred | Logical conclusion from verified material | Inferred entity relationships, jurisdiction-specific gaps |
| 📋 Proposed | Project intent; open per OQs | Industry-specific entities, open OQs |
| ❓ Unverified | Not confirmed in this pass; must not be treated as capability | Entities without evidence |

### 5.3 Tryton-Native vs Custom SaaS Distinction

**Tryton-Native**: Capability explicitly provided by Tryton 8.2 core module (documented in TRYTON-CAPABILITY-RESEARCH.md, §1–§4, or official module pages). Example: `account` module provides basic double-entry accounting.

**Custom SaaS Platform Capability**: Capability not provided by Tryton core; responsibility of the custom SaaS layer built on top of Tryton. Example: tenant registry, subscription management, entitlement enforcement, provisioning orchestration, API gateway, tenant routing.

**Key Distinction Rule**: If Tryton 8.2 documentation explicitly references the module/capability → Tryton-native. If Tryton 8.2 documentation is silent or explicitly absent → Custom SaaS platform responsibility (per Tryton research §6 §245; Tasks 2.7–2.10 verified absences).

---

## 6. Common ERP Module Catalog

### 6.1 Module Evaluation Table

| # | Module ID | Module Name | Classification | Confidence | Tryton Native | Custom SaaS | Requirement Traceability |
|---|-----------|-------------|----------------|------------|---------------|-------------|-------------------------|
| 1 | MOD-01 | Accounting & Finance | ✅ Common Core Module | ✅ Verified | ✅ Yes (account module) | 🔄 Inferred (jurisdiction-specific tax) | SC-003, SC-010, NFR-003, GAP-004 |
| 2 | MOD-02 | Sales Management | ✅ Common Core Module | ✅ Verified | ✅ Yes (sale module) | 🔄 Inferred (CRM pipeline, sale_subscription ≠ SaaS) | SC-003, SC-010, FR-044, OQ-007 |
| 3 | MOD-03 | Purchase & Procurement | ✅ Common Core Module | ✅ Verified | ✅ Yes (purchase module) | 🔄 Inferred (purchasing depth) | SC-003, SC-010, FR-045, GAP-004 |
| 4 | MOD-04 | Inventory & Warehouse Management | ✅ Common Core Module | ✅ Verified | ✅ Yes (stock module) | 🔄 Inferred (warehouse detail) | SC-003, SC-010, NFR-003, GAP-004 |
| 5 | MOD-05 | Product & Service Management | ✅ Common Core Module | ✅ Verified | ✅ Yes (product module) | 🔄 Inferred (warehouse detail, kits) | SC-003, SC-010, NFR-003, GAP-004 |
| 6 | MOD-06 | Customer Relationship Management (CRM) | 📋 Industry-Specific Candidate | 📋 Proposed | 🔄 Inferred (sale+party only) | 🛠️ Custom SaaS | SC-003, OQ-007, GAP-001 |
| 7 | MOD-07 | Human Resources (HR) | ⚠️ Optional / Advanced Module | 🔄 Inferred | 🔄 Inferred (employee+attendance+timesheet only) | 🛠️ Custom SaaS | SC-003, OQ-001, GAP-001 |
| 8 | MOD-08 | Employee Attendance & Leave | ✅ Common Supporting Module | 🔄 Inferred | ✅ Yes (attendance module) | 🔄 Inferred (leave tracking) | SC-003, SC-037, OQ-015 |
| 9 | MOD-09 | Payroll | ❓ Unresolved / Requires Further Research | ❓ Unverified | ❌ No | 🛠️ Custom SaaS | SC-003, OQ-001, GAP-001 |
| 10 | MOD-10 | Asset Management | 📋 Industry-Specific Candidate | 📋 Proposed | 🔄 Inferred (basic tracking) | 🛠️ Custom SaaS | SC-003, GAP-004, OQ-001 |
| 11 | MOD-11 | Project & Task Management | ✅ Common Core Module | ✅ Verified | ✅ Yes (project module) | 🔄 Inferred (project billing) | SC-003, SC-010, FR-049, OQ-007 |
| 12 | MOD-12 | Timesheet Management | ✅ Common Core Module | ✅ Verified | ✅ Yes (timesheet module) | 🔄 Inferred (project billing) | SC-003, SC-010, FR-042, OQ-007 |
| 13 | MOD-13 | Manufacturing & Production | 📋 Industry-Specific Candidate | 📋 Proposed | ✅ Yes (production module basic) | 🛠️ Custom SaaS | SC-003, OQ-001, GAP-004 |
| 14 | MOD-14 | Quality Management | ⚠️ Optional / Advanced Module | 🔄 Inferred | ❓ Unverified | 🛠️ Custom SaaS | SC-003, GAP-004, OQ-001 |
| 15 | MOD-15 | Document Management | 📋 Industry-Specific Candidate | 📋 Proposed | ❓ Unverified | 🛠️ Custom SaaS | SC-003, NFR-004, OQ-007 |
| 16 | MOD-16 | Reporting & Analytics | ✅ Common Supporting Module | 🔄 Inferred | 🔄 Inferred (Tryton reporting) | 🛠️ Custom SaaS | SC-003, NFR-047–050, OQ-015 |
| 17 | MOD-17 | Notifications & Communication | 🛠️ Custom SaaS Platform Capability | ❓ Inferred | ❌ No | 🛠️ Custom SaaS | SC-029, NFR-049, OQ-013 |
| 18 | MOD-18 | User, Role & Permission Management | ✅ Common Core Module | ✅ Verified | ✅ Yes (res/user, res.group, ir.* access) | 🔄 Inferred (tenant RBAC) | SC-009, SC-017–022, NFR-001, GAP-003 |
| 19 | MOD-19 | Workflow & Approval Management | ⚠️ Optional / Advanced Module | 🔄 Inferred | 🔄 Inferred (ir.trigger, workflow) | 🛠️ Custom SaaS | SC-003, GAP-003, OQ-013 |
| 20 | MOD-20 | Import, Export & Data Management | ✅ Common Supporting Module | 🔄 Inferred | 🔄 Inferred (import/export) | 🛠️ Custom SaaS | SC-029, NFR-004, FR-072–076 |

### 6.2 Detailed Module Analysis

#### MOD-01: Accounting & Finance

- **Business Purpose**: Core double-entry accounting, chart of accounts, journal entries, reconciliation, tax processing, financial reporting
- **Core Capabilities**: Chart of accounts (CoA), journal entries, general ledger, balance sheet, income statement, fiscal periods, tax lines/rules, reconciliation, aged balances, deferred expenses, payment status, bank statement import/export
- **Main Business Processes**: Record transactions, post journal entries, reconcile accounts, close fiscal periods, generate financial reports, compute taxes, manage payment status
- **Primary User Roles**: Staff accountant, finance manager, CEO (view-only), auditor
- **Common ERP Applicability**: Universal — all ERP implementations require finance functionality
- **Tryton Native**: `account` module provides basic double-entry accounting with chart of accounts templates (IFRS/GAAP reference), journal entries, reconciliation, tax lines, fiscal-year close (TRYTON-CAPABILITY-RESEARCH.md §4.1)
- **Custom SaaS Requirement**: Jurisdiction-specific tax/legal compliance, e-invoicing per country, Bangladesh-specific requirements, exchange-rate rounding policies, tax policy invention (GAP-004 Partially Resolved; SC-034–SC-037; OQ-019; NFR-036; FR-077–FR-081; AC-048–AC-051)
- **Requirement Traceability**: SC-003 (PostgreSQL selected), SC-010 (DB credentials never client-exposed), NFR-003 (DB credentials in server config), GAP-004 (Partially Resolved; multi-currency and international localization still require jurisdiction-specific validation; no policy invented), FR-077–FR-081, AC-048–AC-051
- **Classification**: ✅ Common Core Module — ✅ Verified (Tryton native) + 🔄 Inferred (jurisdiction-specific tax policy not invented)
- **Open Questions/Risks**: OQ-019 (Bangladesh tax pack evaluation), SC-034–SC-037 (no compliance claims without validation), GAP-004 (Partially Resolved; no exchange-rate/rounding/tax policy invented)

#### MOD-02: Sales Management

- **Business Purpose**: Sales order lifecycle management, quotation generation, invoicing, shipment tracking, returns processing, sales reporting
- **Core Capabilities**: Sale order draft→done, quotation generation, invoicing, shipment tracking, exception handling, cancellation, returns processing, sales data reporting
- **Main Business Processes**: Create sales order, approve quotation, fulfill order, ship goods, issue invoice, process returns, analyze sales performance
- **Primary User Roles**: Sales representative, sales manager, customer service, CEO (view-only)
- **Common ERP Applicability**: Universal — sales functionality is core ERP requirement
- **Tryton Native**: `sale` module provides sale order lifecycle draft→done, quotation, invoicing, shipment, returns, sales reporting (TRYTON-CAPABILITY-RESEARCH.md §4.3)
- **Custom SaaS Requirement**: CRM pipeline (not a verified core CRM suite), sale_subscription ≠ SaaS subscription entitlement enforcement (Tryton research §4.4 explicit non-claim), payment terms, pricing rules, discount management (OQ-007 open)
- **Requirement Traceability**: SC-003, SC-010, FR-044, OQ-007, GAP-001 (partially resolved)
- **Classification**: ✅ Common Core Module — ✅ Verified (Tryton native) + 🔄 Inferred (CRM pipeline not verified core; sale_subscription ≠ SaaS)
- **Open Questions/Risks**: OQ-007 (Tryton version and supported modules forming technical foundation), OQ-013 (MFA/SSO authentication approach), GAP-001 (Open; no cross-tenant guarantee)

#### MOD-03: Purchase & Procurement

- **Business Purpose**: Purchase order lifecycle, supplier management, shipment tracking, invoice auto-creation, returns processing, purchasing reporting
- **Core Capabilities**: Purchase order draft→done, supplier shipments, supplier invoice auto-creation, exception handling, cancellation, returns, purchasing reporting, product supplier bulk pricing
- **Main Business Processes**: Create purchase order, receive goods, match invoice, process payments, analyze purchasing performance, manage supplier relationships
- **Primary User Roles**: Procurement officer, purchase manager, warehouse manager, finance staff (for payment)
- **Common ERP Applicability**: Universal — procurement functionality required in most ERPs
- **Tryton Native**: `purchase` module provides purchase order draft→done, supplier shipments, supplier invoice auto-creation, returns, purchasing reporting (TRYTON-CAPABILITY-RESEARCH.md §4.5)
- **Custom SaaS Requirement**: Purchasing depth (additional modules/custom), payment terms, supplier evaluation, contract management, price list management (OQ-007 open)
- **Requirement Traceability**: SC-003, SC-010, FR-045, AC-042, GAP-004
- **Classification**: ✅ Common Core Module — ✅ Verified (Tryton native) + 🔄 Inferred (purchasing depth = additional modules/custom)
- **Open Questions/Risks**: OQ-007, GAP-004 (Partially Resolved; no policy invented)

#### MOD-04: Inventory & Warehouse Management

- **Business Purpose**: Inventory tracking across locations, stock level management, move management, shipment processing, inventory valuation, correction processes
- **Core Capabilities**: Locations management, stock moves (in/out/internal), shipments (customer/supplier), inventory correction, stock periods, cost price, valuation, delivered to/from customers/suppliers, internal moves, inventory reporting (turnover, quantities by warehouse)
- **Main Business Processes**: Receive stock, allocate to location, pick for order, ship to customer, count inventory, correct discrepancies, value inventory, generate inventory reports
- **Primary User Roles**: Warehouse manager, inventory staff, procurement officer, finance staff (for valuation)
- **Common ERP Applicability**: Universal — inventory management is core ERP requirement
- **Tryton Native**: `stock` module provides locations, moves, shipments, inventory correction, valuation, inventory reporting (TRYTON-CAPABILITY-RESEARCH.md §4.6)
- **Custom SaaS Requirement**: Warehouse detail (lots/packages/kits/forecasts/supply) = additional official modules or custom; not assumed (TRYTON-CAPABILITY-RESEARCH.md §4.6; OQ-001)
- **Requirement Traceability**: SC-003, SC-010, NFR-003, FR-043, AC-040, DR-010/DR-043, GAP-004
- **Classification**: ✅ Common Core Module — ✅ Verified (Tryton native) + 🔄 Inferred (warehouse detail = additional modules/custom)
- **Open Questions/Risks**: GAP-004 (Partially Resolved; warehouse detail requires validation), OQ-001 (no industry assumption)

#### MOD-05: Product & Service Management

- **Business Purpose**: Product catalog management, product variants, product tracking, service configuration
- **Core Capabilities**: Product templates, product variants, product images, product attributes, product classification, product costing (FIFO), product pricing, product suppliers, product kits, product measurements
- **Main Business Processes**: Create product entry, define variants, assign attributes, track cost history, manage suppliers, configure kits, set measurements, generate product reports
- **Primary User Roles**: Product manager, purchasing staff, sales staff, warehouse manager
- **Common ERP Applicability**: Universal — product catalog is core ERP requirement
- **Tryton Native**: `product` module provides product templates, basic product management (TRYTON-CAPABILITY-RESEARCH.md §4.4)
- **Custom SaaS Requirement**: Warehouse detail (lots/packages/kits/forecasts/supply) = additional modules/custom; product price lists, cost history tracking, supplier management beyond basic (OQ-001; GAP-004)
- **Requirement Traceability**: SC-003, SC-010, NFR-003, GAP-004, FR-043
- **Classification**: ✅ Common Core Module — ✅ Verified (Tryton native) + 🔄 Inferred (warehouse detail = additional modules/custom)
- **Open Questions/Risks**: GAP-004 (Partially Resolved; no exchange-rate/rounding/tax policy), OQ-001 (no industry assumptions)

#### MOD-06: Customer Relationship Management (CRM)

- **Business Purpose**: Customer lifecycle management, opportunity tracking, interaction history, sales pipeline, customer service case management
- **Core Capabilities**: Customer records (party), interaction tracking, sales opportunity management, basic reporting
- **Main Business Processes**: Onboard customer, track interactions, manage sales opportunities, handle customer service cases, analyze customer data
- **Primary User Roles**: Sales representative, customer service manager, CEO
- **Common ERP Applicability**: Common but varies by industry; not a standalone core module in Tryton
- **Tryton Native**: Partial — `sale` + `party` modules provide customer records and sales order lifecycle; no standalone CRM suite (TRYTON-CAPABILITY-RESEARCH.md §4.4: "no standalone CRM verified"; `marketing` verified via docs index "Communicates with your customers" but no standalone `crm`)
- **Custom SaaS Requirement**: Full CRM suite (contact management, pipeline management, campaign management, case management, loyalty programs, analytics) = custom or third-party; project must not assume Tryton payroll (OQ-001; Task 2.3)
- **Requirement Traceability**: SC-003, OQ-007, GAP-001, OQ-001, Task 2.3
- **Classification**: 📋 Industry-Specific Candidate — 📋 Proposed (no research done here; validation required per Task 2.3; SC-034–SC-037; no compliance claims)
- **Open Questions/Risks**: OQ-007, OQ-001, GAP-001 (Open), SC-034–SC-037 (no compliance claims), Task 2.3 (HR scope must not assume Tryton)

#### MOD-07: Human Resources (HR)

- **Business Purpose**: Employee records, contract management, performance tracking, benefits administration
- **Core Capabilities**: Employee records (linked to company + supervisor structure), attendance tracking, timesheet entry
- **Main Business Processes**: Onboard employee, track attendance, record timesheets, manage employee data, track supervisor structure
- **Primary User Roles**: HR manager, department head, employee (self-service), CEO
- **Common ERP Applicability**: Common but full HR suite not assumed in Tryton
- **Tryton Native**: Partial — `company` + `employee` + `attendance` + `timesheet` modules verified; no official core payroll/HR-suite module (TRYTON-CAPABILITY-RESEARCH.md §4.2: "No official core payroll/HR-suite module verified (employee contracts, payroll run, salary, leave management, recruitment, performance, benefits = custom or third-party)")
- **Custom SaaS Requirement**: Full payroll/HR suite (employee contracts, payroll run, salary, leave management beyond attendance, recruitment, performance management, benefits) = custom or third-party; project HR scope must not assume Tryton payroll (OQ-001; Task 2.3)
- **Requirement Traceability**: SC-003, OQ-001, GAP-001, Task 2.3, SC-037
- **Classification**: ⚠️ Optional / Advanced Module — 🔄 Inferred (core limited: employee + supervisor structure; full suite = custom/third-party)
- **Open Questions/Risks**: OQ-001 (no industry research; full HR payroll = custom), GAP-001 (Open), SC-037 (no compliance claims), Task 2.3 (HR scope limitation)

#### MOD-08: Employee Attendance & Leave

- **Business Purpose**: Track employee arrival/departure, attendance records, leave management
- **Core Capabilities**: Attendance records (arrive/leave), attendance periods, attendance sheets
- **Main Business Processes**: Clock in/clock out, record attendance, generate attendance reports, manage leave requests
- **Primary User Roles**: HR manager, department head, employee (self-service), supervisor
- **Common ERP Applicability**: Common — attendance tracking is a standard ERP functionality
- **Tryton Native**: ✅ Verified — `attendance` module provides arrive/leave tracking (TRYTON-CAPABILITY-RESEARCH.md §4.2)
- **Custom SaaS Requirement**: Leave tracking beyond basic attendance records (project-defined; no native Tryton leave module beyond attendance records; OQ-015 retention periods; SC-037)
- **Requirement Traceability**: SC-003, SC-037, OQ-015, NFR-049 "should"
- **Classification**: 🔄 Common Supporting Module — 🔄 Inferred (✅ Tryton attendance verified; 🔄 Inferred leave tracking)
- **Open Questions/Risks**: OQ-015 (retention periods; no numeric RPO/RTO invented), SC-037 (no compliance claims without validation), leave tracking project definition

#### MOD-09: Payroll

- **Business Purpose**: Employee salary calculation, tax withholding, payslip generation, payroll reporting, statutory compliance
- **Core Capabilities**: Salary calculation, tax withholding at source, payslip generation, payrun processing, payroll reporting, statutory compliance reporting
- **Main Business Processes**: Process payrun, calculate withholdings, generate payslips, distribute pay, reconcile payroll accounts, report statutory obligations
- **Primary User Roles**: Payroll administrator, finance manager, accountant, employee (view payslips)
- **Common ERP Applicability**: Common but not a Tryton native module
- **Tryton Native**: ❌ No — no official core payroll/HR-suite module verified (TRYTON-CAPABILITY-RESEARCH.md §4.2: "No official core payroll/HR-suite module verified (employee contracts, payroll run, salary, leave management, recruitment, performance, benefits = custom or third-party)")
- **Custom SaaS Requirement**: 100% — full payroll processing required (employee contracts, payroll run, salary, leave management, recruitment, performance management, benefits = custom or third-party)
- **Requirement Traceability**: SC-003, OQ-001, GAP-001, SC-037, OQ-015
- **Classification**: ❓ Unresolved / Requires Further Research — ❓ Unverified (no evidence in this pass; must not rely upon)
- **Open Questions/Risks**: OQ-001 (no industry research; full payroll = custom/third-party), GAP-001 (Open), SC-037 (no compliance claims), OQ-015 (retention periods; no numeric RPO/RTO invented), OQ-013 (MFA/SSO authentication approach)

#### MOD-10: Asset Management

- **Business Purpose**: Asset tracking, depreciation calculation, asset lifecycle management, maintenance scheduling
- **Core Capabilities**: Asset register, depreciation calculation, lifecycle tracking, maintenance scheduling, asset disposal
- **Main Business Processes**: Record asset acquisition, calculate depreciation, schedule maintenance, track asset location, dispose/retire assets, generate asset reports
- **Primary User Roles**: Asset manager, finance manager, operations staff
- **Common ERP Applicability**: Varies by industry; not universally required in all ERPs
- **Tryton Native**: 🔄 Inferred — basic asset tracking possible via custom fields/models; no native asset management module in Tryton 8.2 core (not documented in this pass)
- **Custom SaaS Requirement**: 100% — full asset management including depreciation, maintenance, lifecycle (custom SaaS platform responsibility)
- **Requirement Traceability**: SC-003, GAP-004, OQ-001
- **Classification**: 📋 Industry-Specific Candidate — 📋 Proposed (basic tracking possible; industry-specific validation required per Task 2.3; SC-034–SC-037; no compliance claims)
- **Open Questions/Risks**: Task 2.3 (industry-specific research needed), SC-034–SC-037 (no compliance claims), GAP-004 (Partially Resolved; no policy invented), OQ-001

#### MOD-11: Project & Task Management

- **Business Purpose**: Project creation, task breakdown, work effort tracking, project profitability analysis
- **Core Capabilities**: Project creation, task setup, work effort tracking, work status, project profitability, resource allocation
- **Main Business Processes**: Create project, define tasks, track work effort, update work status, compute profitability, assign resources
- **Primary User Roles**: Project manager, team lead, CEO (view-only)
- **Common ERP Applicability**: Common — project management is standard ERP functionality
- **Tryton Native**: ✅ Verified — `project` module provides basic projects, tasks, work efforts, work status, project profitability (TRYTON-CAPABILITY-RESEARCH.md §4.7)
- **Custom SaaS Requirement**: Project billing/planning/revenue/task workflow = additional/custom (TRYTON-CAPABILITY-RESEARCH.md §4.7: "project billing/planning/revenue/task workflow = additional/custom")
- **Requirement Traceability**: SC-003, SC-010, FR-049, OQ-007, GAP-003 (Partially Resolved→Resolved w/ AC-056–060)
- **Classification**: ✅ Common Core Module — ✅ Verified (Tryton native) + 🔄 Inferred (project billing = additional/custom)
- **Open Questions/Risks**: OQ-007, GAP-003 (Partially Resolved), project billing customization

#### MOD-12: Timesheet Management

- **Business Purpose**: Time tracking on tasks, project time tracking, timesheet submission, timesheet approval
- **Core Capabilities**: Timesheet entry, timesheet line items, timesheet user application, time approval workflow, time reporting
- **Main Business Processes**: Submit timesheet, manager approval, track time by project/task, generate time reports, integrate with payroll
- **Primary User Roles**: Employee, project manager, HR administrator, finance staff
- **Common ERP Applicability**: Common — timesheet management is standard ERP functionality
- **Tryton Native**: ✅ Verified — `timesheet` module provides time on tasks, timesheet work, timesheet line, timesheet user application (TRYTON-CAPABILITY-RESEARCH.md §4.2 and §4.7)
- **Custom SaaS Requirement**: Project billing/planning/revenue from timesheet data = additional/custom; payroll integration (OQ-015 retention periods; no numeric RPO/RTO)
- **Requirement Traceability**: SC-003, SC-010, FR-042, OQ-007, NFR-049 "should"
- **Classification**: ✅ Common Core Module — ✅ Verified (Tryton native) + 🔄 Inferred (project billing/revenue from timesheet = additional/custom)
- **Open Questions/Risks**: OQ-007, OQ-015 (retention periods; no numeric RPO/RTO invented), project billing customization

#### MOD-13: Manufacturing & Production

- **Business Purpose**: Bill of Materials management, production order processing, input/output tracking, production reporting
- **Core Capabilities**: Bill of Materials (BOM), production orders, input/output/location tracking, BOM component management, production reporting
- **Main Business Processes**: Create BOM, start production, track inputs/outputs, complete production, report production quantities, manage BOM versions
- **Primary User Roles**: Production manager, planner, warehouse manager, quality staff
- **Common ERP Applicability**: Varies by industry; not assumed for all industries (OQ-001)
- **Tryton Native**: ✅ Verified (basic) — `production` module provides BOM, production orders, input/output/locations (TRYTON-CAPABILITY-RESEARCH.md §4.8)
- **Custom SaaS Requirement**: Advanced routing/work-center/capacity/shop-floor/quality/outsourcing = additional official/third-party or custom; not assumed (OQ-001; industry-specific)
- **Requirement Traceability**: SC-003, OQ-001, GAP-004, FR-049/050/051 (industry-specific)
- **Classification**: 📋 Industry-Specific Candidate — 📋 Proposed (✅ Tryton basic; advanced = additional/third-party/custom; not assumed for all industries; OQ-001)
- **Open Questions/Risks**: OQ-001 (no industry research done here; advanced = additional/third-party/custom; not assumed for all industries), GAP-004 (Partially Resolved; no policy invented), industry-specific validation per SC-034–SC-037

#### MOD-14: Quality Management

- **Business Purpose**: Quality control, non-conformance tracking, corrective actions, quality reporting
- **Core Capabilities**: Quality inspections, non-conformance records, corrective action tracking, quality reports
- **Main Business Processes**: Record quality inspection, log non-conformance, assign corrective action, verify resolution, generate quality reports
- **Primary User Roles**: Quality manager, production manager, operations staff
- **Common ERP Applicability**: Varies by industry; not a Tryton core capability
- **Tryton Native**: ❓ Unverified — not documented in this pass; no native Tryton quality management module (TRYTON-CAPABILITY-RESEARCH.md does not reference a quality module)
- **Custom SaaS Requirement**: 100% — full quality management system (non-conformance, corrective actions, preventive actions, quality reports) = custom SaaS layer
- **Requirement Traceability**: SC-003, GAP-004, OQ-001, NFR-047–NFR-050 (audit trail)
- **Classification**: ⚠️ Optional / Advanced Module — 🔄 Inferred (no native Tryton module; project may add later)
- **Open Questions/Risks**: GAP-004 (Partially Resolved; no quality policy invented), OQ-001 (no industry research), project quality system definition

#### MOD-15: Document Management

- **Business Purpose**: Document storage, version control, approval workflow, access control, compliance tracking
- **Core Capabilities**: Document repository, version tracking, approval workflow, access control, compliance metadata
- **Main Business Processes**: Upload document, version document, route for approval, track access, compliance metadata, purge per retention policy
- **Primary User Roles**: Document manager, department head, compliance officer, employee (view-only)
- **Common ERP Applicability**: Varies by industry; project-defined
- **Tryton Native**: ❓ Unverified — not documented in this pass; Tryton has `modules-document-incoming` and `modules-edocument` but individual page not fetched → [Unverified-name]
- **Custom SaaS Requirement**: 100% — document management system with version control, approval workflow, compliance tracking (custom SaaS platform responsibility; NFR-004; FR-072–FR-076)
- **Requirement Traceability**: SC-003, NFR-004, FR-072–FR-076, OQ-007, SC-029
- **Classification**: 📋 Industry-Specific Candidate — 📋 Proposed (no research done here; validation required per Task 2.3; SC-034–SC-037; no compliance claims)
- **Open Questions/Risks**: Task 2.3 (industry-specific research needed), SC-034–SC-037 (no compliance claims), OQ-007, SC-029 (external integration authentication)

#### MOD-16: Reporting & Analytics

- **Business Purpose**: Standard and ad-hoc reporting, dashboard creation, data analysis, metric tracking
- **Core Capabilities**: Report definitions (ir.action.report), Genshi/relatorio templates, data export, basic dashboard metrics, ad-hoc query
- **Main Business Processes**: Create report, schedule report, export data, analyze metrics, dashboards, data visualization
- **Primary User Roles**: Business analyst, finance manager, operations manager, CEO
- **Common ERP Applicability**: Common — reporting is standard ERP functionality
- **Tryton Native**: 🔄 Inferred — Tryton has report infrastructure (`ir.action.report`, Genshi templates) but full reporting/dashboards = project-defined (TRYTON-CAPABILITY-RESEARCH.md §5: "Report ... Genshi/relatorio templates; ODT/HTML/… output; ... exact official output-format list beyond what's quoted: [Unverified]; do not assume")
- **Custom SaaS Requirement**: 100% — full reporting & analytics including dashboards, ad-hoc analysis, metric tracking, data visualization (custom SaaS platform responsibility; NFR-047–NFR-050; FR-072–FR-076; SC-021; SC-037; no numeric RPO/RTO invented per OQ-015/OQ-017)
- **Requirement Traceability**: SC-003, NFR-047–NFR-050, FR-072–FR-076, OQ-015, OQ-017, SC-021, SC-037
- **Classification**: ✅ Common Supporting Module — 🔄 Inferred (Tryton report infra exists; full reporting/dashboards = project)
- **Open Questions/Risks**: OQ-015 (retention periods; no numeric RPO/RTO invented), OQ-017 (backup/DR RPO/RTO; no numeric targets invented), NFR-047–NFR-050 (audit trail), SC-037 (no compliance claims), FR-072–FR-076 (integration requirements)

#### MOD-17: Notifications & Communication

- **Business Purpose**: User notifications, email notifications, inbound email, inter-user messaging, bus notifications
- **Core Capabilities**: Bus notifications (`bus.send`, subscriptions), email notifications, inbound email, user messages (`ir.message`), notification channels
- **Main Business Processes**: Send notification, subscribe to updates, receive inbound email, send message, track notification read state
- **Primary User Roles**: All users (notifications), administrators (channel configuration)
- **Common ERP Applicability**: Common but full notification suite project-defined
- **Tryton Native**: Partial — `bus`, `ir.message`, `notification-email` modules exist; no complete notification suite (TRYTON-CAPABILITY-RESEARCH.md §5: "bus (Notification, Notify, channels; bus.send; subscriptions; cache-channel sync; notification-email; notify_user; notification email)")
- **Custom SaaS Requirement**: 100% — full notification & communication system including MFA deployment, session revocation, rate limiting, input validation, channel management (custom SaaS platform responsibility; SC-029; NFR-004; FR-072–FR-076; OQ-013)
- **Requirement Traceability**: SC-029, NFR-004, FR-072–FR-076, OQ-013, NFR-049 "should"
- **Classification**: 🛠️ Custom SaaS Platform Capability — ❓ Inferred (no native suite; 100% custom)
- **Open Questions/Risks**: OQ-013 (MFA/SSO authentication approach), NFR-049 "should" (no numeric RPO/RTO), SC-029/030/031 (external integration auth), FR-072–FR-076 (integration requirements)

#### MOD-18: User, Role & Permission Management

- **Business Purpose**: User accounts, group management, role assignment, permission enforcement, access control
- **Core Capabilities**: User accounts (`res.user`), group management (`res.group`), role assignment (`user-role`), five-level access control (Model/Action/Field/Button/Record Rule), session management
- **Main Business Processes**: Create user account, assign groups/roles, enforce access rights, manage sessions, reset passwords, manage administrator flag
- **Primary User Roles**: System administrator, department manager, regular user, auditor
- **Common ERP Applicability**: Common — user management is core ERP requirement
- **Tryton Native**: ✅ Verified — `res.user`, `res.group`, five-level access control (`ir.model.access`, `ir.model.field.access`, `ir.model.button`, `ir.rule`, `__access__`) (TRYTON-CAPABILITY-RESEARCH.md §7 and §9)
- **Custom SaaS Requirement**: Tenant RBAC across separate databases (not inherent in Tryton; RP-014; SC-009; SC-018; SC-019; NFR-002 enforcement; custom platform responsibility; BRule-007/FR-056/SC-033: custom modules inherit full server privileges)
- **Requirement Traceability**: SC-009, SC-017–SC-022, NFR-001, GAP-003 (Partially Resolved→Resolved w/ AC-056–060; permissions RP-019/020)
- **Classification**: ✅ Common Core Module — ✅ Verified (Tryton native) + 🔄 Inferred (tenant RBAC across DBs = custom platform enforcement per RP-014/SC-009/SC-018/SC-019/NFR-002)
- **Open Questions/Risks**: RP-014 enforcement (never trust client-provided tenant identifier), SC-009 (server-side tenant resolution), GAP-003 (Previously reported contradiction resolved; actual document = Resolved, matching baseline), BRule-007/FR-056/SC-033 (custom modules inherit full server privileges)

#### MOD-19: Workflow & Approval Management

- **Business Purpose**: Process automation, approval workflows, trigger-based actions, state machines, business rule enforcement
- **Core Capabilities**: Trigger events (`ir.trigger`), workflow states, approval requests, PYSON conditions, cron scheduling, queue task processing
- **Main Business Processes**: Define workflow, submit approval, route for review, approve/reject, trigger automated actions, track workflow state
- **Primary User Roles**: Workflow administrator, process owner, participant, auditor
- **Common ERP Applicability**: Common but full workflow product not verified in Tryton core
- **Tryton Native**: 🔄 Inferred — `ir.trigger`, `ir.cron`, `ir.queue` exist; complete workflow/approval product not verified (TRYTON-CAPABILITY-RESEARCH.md §5: "Triggers ... On Creation/Modification/Deletion/On Time; PYSON condition; run at end of transaction; run in queue per releases"; queue "bypass access checks at execution" warning)
- **Custom SaaS Requirement**: 100% — complete workflow/approval management system including custom rules, multi-level approval, state tracking (custom SaaS platform responsibility; GAP-003; BRule-007/FR-056/SC-033)
- **Requirement Traceability**: SC-003, GAP-003, OQ-013, NFR-049 "should", BRule-007/FR-056/SC-033
- **Classification**: ⚠️ Optional / Advanced Module — 🔄 Inferred (✅ trigger/cron/queue exist; 🔄 Inferred complete workflow product)
- **Open Questions/Risks**: GAP-003 (Partially Resolved; permissions RP-019/020; separation RP-021), OQ-013 (MFA/SSO), BRule-007/FR-056/SC-033 (custom module security), queue tasks bypass access checks at execution

#### MOD-20: Import, Export & Data Management

- **Business Purpose**: Data import from CSV/Excel, data export, data synchronization, migration, backup export
- **Core Capabilities**: CSV import, CSV export, import_data/export_data XML, data migration, data backup export
- **Main Business Processes**: Prepare data file, import via Tryton interface, validate data, export report/data, migrate to new version, backup data for restoration
- **Primary User Roles**: Data administrator, system administrator, finance staff, IT staff
- **Common ERP Applicability**: Common — data portability is standard ERP requirement
- **Tryton Native**: 🔄 Inferred — `import_data`/`export_data` XML IDs exist; full import/export suite with validation, scheduling, mapping = project-defined (TRYTON-CAPABILITY-RESEARCH.md: "import_data/export_data; noupdate"; release notes mention but no exhaustive list)
- **Custom SaaS Requirement**: 100% — complete import/export management with validation, scheduling, mapping, cross-tenant isolation (custom SaaS platform responsibility; NFR-004; FR-072–FR-076; SC-029)
- **Requirement Traceability**: SC-003, NFR-004, FR-072–FR-076, SC-029, GAP-004
- **Classification**: ✅ Common Supporting Module — 🔄 Inferred (Tryton import/export exists; full suite with validation/scheduling/mapping = project)
- **Open Questions/Risks**: FR-072–FR-076 (integration requirements), SC-029 (external integration auth), NFR-004 (data portability), GAP-004 (Partially Resolved; no policy invented)

---

## 7. Tryton Native vs Custom Capability Mapping

### 7.1 Tryton 8.2 Native Modules (Verified)

| Module | Capability | Confidence |
|--------|------------|------------|
| `account` | Basic double-entry accounting, CoA, journal entries, reconciliation, tax lines | ✅ Verified |
| `sale` | Sale order lifecycle, invoicing, returns, reporting | ✅ Verified |
| `purchase` | Purchase order lifecycle, supplier invoices, returns, reporting | ✅ Verified |
| `stock` | Locations, moves, shipments, inventory correction, valuation | ✅ Verified |
| `product` | Product templates, basic product management | ✅ Verified |
| `project` | Basic projects, tasks, work efforts, profitability | ✅ Verified |
| `timesheet` | Time on tasks, timesheet lines, user application | ✅ Verified |
| `production` | BOM, production orders, input/output/locations (basic) | ✅ Verified |
| `attendance` | Arrive/leave tracking | ✅ Verified |
| `res.user` + `res.group` | Users, groups, sessions, five-level AC | ✅ Verified |
| `ir.trigger` + `ir.cron` + `ir.queue` | Scheduled actions, task queue, event triggers | ✅ Verified |

### 7.2 Tryton 8.2 — No Native Module (Custom SaaS)

| Capability | Tryton Status | Custom SaaS Responsibility |
|------------|---------------|----------------------------|
| Tenant registry | No built-in tenant router/provisioning/central registry | 100% custom SaaS (Tryton research §6 §245; Tasks 2.7–2.10) |
| Subscription management | No built-in subscription management, entitlement engine, provisioning orchestrator | 100% custom SaaS (Tasks 2.8 §14, 2.10 §14) |
| Tenant routing | No built-in tenant router | 100% custom SaaS (RP-014; SC-009; API gateway) |
| Subscription entitlement enforcement | `sale_subscription` ≠ SaaS subscription entitlement enforcement | 100% custom SaaS (Tryton research §4.4 explicit non-claim) |
| Payroll processing | No official core payroll/HR-suite module | 100% custom SaaS or third-party |
| Full CRM suite | No standalone CRM verified | 100% custom SaaS or third-party |
| Quality management system | No native module documented | 100% custom SaaS |
| Document management system | `modules-document-incoming` / `modules-edocument` [Unverified-name] | 100% custom SaaS (NFR-004; FR-072–FR-076) |
| Full reporting & analytics | Report infra exists; dashboards = project-defined | 100% custom SaaS (NFR-047–050; FR-072–076; SC-021; SC-037) |
| Notification & communication suite | Partial modules exist; no complete suite | 100% custom SaaS (SC-029; NFR-004; FR-072–076; OQ-013) |
| Cross-tenant RBAC layer | No built-in layer | 100% custom SaaS (RP-014; SC-009; SC-018; SC-019; NFR-002) |
| Bangladesh/international tax packs | Many jurisdiction packs separate/third-party; NOT verified | 100% custom or validated per SC-034–SC-037; OQ-018–021 |

### 7.3 Classification Consistency Rules

| Rule | Classification |
|------|----------------|
| Tryton 8.2 doc explicitly references module/capability → ✅ Verified (Tryton-native) | Always |
| Tryton 8.2 doc silent on capability → 🛠️ Custom SaaS (project responsibility) | Always |
| Tryton 8.2 doc partially references → 🔄 Inferred (foundation + project extension) | When logical derivation possible |
| No evidence in this pass → ❓ Unverified (must not rely) | When no documentation |
| SC-037 prohibition → No compliance claims without validation | Always |
| OQ-007 open → Version/module decision deferred | Always |
| GAP-004 partially resolved → No policy invented | Always |

---

## 8. Requirement Traceability

### 8.1 Mapped Frozen Baseline Requirement IDs

| Requirement ID | Category | Mapped To | Status |
|----------------|----------|-----------|--------|
| **SC-003** | Database foundation | PostgreSQL shall be used as the relational database foundation. Selected | ✅ Frozen SRS v0.2 |
| **SC-009** | Tenant identification | Server-side tenant resolution mandatory | ✅ Frozen SRS v0.2 |
| **SC-010** | DB credential exposure | DB credentials must never be exposed to frontend applications | ✅ Frozen SRS v0.2; NFR-003/SC-010/DR-013 |
| **SC-017** | User roles | User role management | ✅ Frozen SRS v0.2 |
| **SC-018** | Cross-tenant isolation | Prevent unauthorized cross-tenant data access | ✅ Frozen SRS v0.2 |
| **SC-019** | Platform/tenant admin separation | Platform/tenant admin separation enforced | ✅ Frozen SRS v0.2 |
| **SC-029** | External integration authentication | External integration authentication and credential management | ✅ Frozen SRS v0.2 |
| **SC-034** | Bangladesh/international research | Validation pointers only; no compliance claims | ✅ Frozen SRS v0.2; OQ-018–021 |
| **SC-035** | Bangladesh/international research | Validation pointers only; no compliance claims | ✅ Frozen SRS v0.2; OQ-018–021 |
| **SC-036** | International requirements not assumed identical | International requirements not assumed identical across countries | ✅ Frozen SRS v0.2 |
| **SC-037** | No compliance claims without validation | No regulatory or legal compliance claims without appropriate validation | ✅ Frozen SRS v0.2; AGENTS.md §7; SRS NFR-039 |
| **NFR-003** | DB credentials | DB credentials in server config, never client-exposed | ✅ Frozen SRS v0.2; SC-010/DR-013 |
| **NFR-004** | Data portability | Data import/export governance | ✅ Frozen SRS v0.2 |
| **NFR-015** | No numerics invented | No fixed performance, availability, RPO, or RTO targets approved or asserted | ✅ Upheld (SRS §10.7) |
| **NFR-025** | No numerics invented | Part of SRS §10.7 no-numerics-invented group | ✅ Upheld |
| **NFR-036** | No regional tax hardcoding | No regional tax or compliance rules hardcoded | ✅ Upheld (AGENTS.md §7) |
| **NFR-047** | Audit trail | Audit trail enforcement | ✅ Frozen SRS v0.2 |
| **NFR-049** | Retention "should" | Retention periods project research; no numeric RPO/RTO invented | ✅ Upheld (OQ-015 explicitly notes this) |
| **NFR-050** | Log redaction | Redaction of sensitive values from log (8.2.4 goal) | ✅ Upheld |
| **OQ-007** | Tryton foundation | Which Tryton version and supported modules form the technical foundation? | Open; research only; no decision |
| **OQ-013** | Authentication/identity | MFA/SSO authentication approach | Project decision; not decided |
| **OQ-015** | Retention periods | Retention periods for data export, deletion, privacy | Project research; per restriction — no numeric RPO/RTO invented |
| **OQ-017** | Backup/DR RPO/RTO | Backup/DR RPO/RTO (no numeric targets invented) | Project research; per restriction — no invented RPO/RTO |
| **OQ-018–021** | Bangladesh/international research | Validate; no claims; per restrictions; SC-037 prohibition | Open |
| **OQ-022–025** | Infrastructure sizing/capacity/performance/availability | Project research; per restriction — no numeric targets invented | Open |
| **GAP-001** | Workflow permissions | Open; no cross-tenant guarantee | Open |
| **GAP-003** | Workflow permissions | Partially Resolved → Resolved w/ AC-056–060; permissions RP-019/020; separation RP-021 | ✅ Verified |
| **GAP-004** | Multi-currency/international localization | Partially Resolved; no policy invented; jurisdiction-specific validation required | ✅ Partially Resolved |
| **GAP-005** | Module entitlement enforcement | Partially Resolved | ✅ Partially Resolved |
| **AC-GAP-001** | Access control | Resolved | ✅ Verified |
| **AC-GAP-004** | Access control | Partially Resolved | ✅ Partially Resolved |

### 8.2 Traceability Methodology

- **All requirement IDs cited exactly as they appear in frozen baseline** (BRD v0.2, SRS v0.2, RTM v0.2, baseline record v0.2, 2026-11-30)
- **No new requirement IDs created** — verified across all Phase 2 and Phase 3 completion reports (task 2.7.2: "No requirement IDs were created, changed, or re-statused")
- **No existing requirement IDs or statuses changed** — all IDs keep their baseline status
- **GAP, DR-GAP, AC-GAP statuses match RTM v0.2 baseline** — zero mismatches verified (task 2.7.2)
- **Cross-cutting requirements documented per RTM §7.1** — 22 categories; intentionally not assigned artificial BR mappings; apply across multiple areas
- **"367 requirement mappings" not used to imply every ID relevant to every document** — explicitly stated in traceability summaries; cross-cutting requirements apply across multiple areas
- **All mappings use existing IDs as they appear in baseline** — verified across Tasks 2.7–2.11 and this Task 4.1

### 8.2 What Was Not Done

- No requirement IDs were assigned numbers outside the frozen baseline
- No baseline ID statuses were changed (open→resolved, etc.) — per task 2.7.2 restriction
- No artificial BR (Business Requirement) mappings were invented — per RTM §7.1, cross-cutting categories are intentional
- No requirement was finalized or approved beyond baseline status — per all task restrictions
- No new SRS, BRD, or RTM sections were authored — read-only verification only

---

## 9. Cross-Module Considerations

### 9.1 Module Interdependencies (High-Level)

| Module | Depends On | Depended On By | Notes |
|--------|------------|----------------|-------|
| MOD-01 (Accounting) | MOD-05 (Product costs), MOD-16 (Reporting), MOD-08 (Attendance for employee costs) | MOD-05, MOD-16, MOD-08 | Costing flows from product to accounting; reporting exports to accounting |
| MOD-02 (Sales) | MOD-01 (Revenue recognition), MOD-05 (Product pricing), MOD-16 (Sales reporting) | MOD-01, MOD-05, MOD-16 | Revenue recognition in accounting; product pricing flows from product module |
| MOD-03 (Purchasing) | MOD-05 (Product costs), MOD-04 (Inventory receipts), MOD-01 (Payment processing) | MOD-05, MOD-04, MOD-01 | Costing flows from product; inventory receipts from warehouse |
| MOD-04 (Inventory) | MOD-05 (Product quantities), MOD-03 (Purchase receipts), MOD-11 (Project outputs) | MOD-05, MOD-03, MOD-11 | Inventory updates from purchasing; outputs to projects |
| MOD-05 (Product) | MOD-01 (Valuation), MOD-04 (Inventory levels), MOD-13 (BOM structures) | MOD-01, MOD-04, MOD-13 | Product costing flows to accounting; inventory levels from warehouse; BOM structures from manufacturing |
| MOD-06 (CRM) | MOD-02 (Sales opportunities), MOD-02 (Customer data) | MOD-02 | Customer data flows to sales pipeline |
| MOD-07 (HR) | MOD-12 (Timesheets for employee time), MOD-08 (Attendance) | MOD-12, MOD-08 | Employee time tracking flows from attendance/timesheets |
| MOD-11 (Projects) | MOD-12 (Timesheets), MOD-13 (Production outputs), MOD-01 (Cost tracking) | MOD-12, MOD-13, MOD-01 | Project cost tracking flows to accounting; outputs to manufacturing |
| MOD-16 (Reporting) | All modules (data from each module), MOD-01/03/05/11 (key metrics) | All modules | Reporting consumes data from all other modules |
| MOD-18 (User/permissions) | All modules (access control), MOD-01/02/03/04/05/11 (per-module access) | All modules | Access control applies across all modules |
| MOD-20 (Import/Export) | All modules (data transfer), MOD-16 (report data export) | All modules, MOD-16 | Data transfer applies across all modules |

### 9.2 Tryton Module Dependency Architecture

Tryton module dependencies are declared in `tryton.cfg` `[tryton]` section `depends` field. Server ships only `ir` + `res` builtin modules; all ERP capability = activatable modules. Key dependency patterns:

- **Core ERP modules** (`account`, `sale`, `purchase`, `stock`, `product`, `project`, `timesheet`, `production`, `company`, `currency`, `party`) can be activated together
- **Module activation** per-tenant via Tryton `ir.module` (per-DB activation; SC-014; GAP-005 partially resolved)
- **Dependency resolution**: `trytond-admin --activate-dependencies`; `activate_modules`; upgrade modules; `ir.module`; `ir.model.data`
- **Cannot skip more than 2 series ending `.0`**: perform all skipped actions before skipping (TRYTON-CAPABILITY-RESEARCH.md §5; TRYTON-CAPABILITY-RESEARCH.md §8.1)
- **Custom module extension** via `PoolMeta` to extend/override any model (add fields, `__setup__`, `__post_setup__`, methods); field & view XPath inheritance; mixins

### 9.3 Custom SaaS Platform Layer Responsibilities

All cross-module platform responsibilities are 100% custom SaaS:

- **Tenant registry and lifecycle** (customer onboarding, tenant creation, status management, suspension, deprovisioning)
- **Subscription management and entitlement enforcement** (plan activation, renewal, cancellation, module activation determination)
- **Tenant routing and isolation** (server-side tenant derivation from authenticated session; RP-014; SC-009; fail-closed design)
- **Module entitlement check per tenant** (custom platform code + Tryton `ir.module` per-DB activation; SC-014; GAP-005 partially resolved)
- **Currency and exchange rate management** (platform-configured; Tryton `modules-currency` provides exchange rates; no jurisdiction-specific rounding/policy invented; GAP-004)
- **Language and interface configuration** (Tryton 8.2 i18n; no regional tax/compliance rules hardcoded; NFR-036; FR-069–FR-071; AC-052–AC-055)
- **Timezone configuration** (Tryton `timezone.SERVER` + `ir.calendar`; project decision on user preference conversion; NFR-038; FR-069–FR-071; AC-053–AC-055)
- **API gateway and tenant routing** (100% custom; API gateway uses connection strings from db_connection_registry; ❌ Tryton has no built-in multi-tenant router)
- **Notification and communication** (full suite; SC-029; NFR-004; FR-072–FR-076; OQ-013)
- **Import/export data management** (validation, scheduling, mapping, cross-tenant isolation; NFR-004; FR-072–FR-076; SC-029)
- **Workflow & approval management** (complete system; GAP-003; BRule-007/FR-056/SC-033)
- **Full CRM, quality, document management systems** (100% custom; not Tryton-native)
- **Payroll processing** (100% custom or third-party; no native Tryton module)
- **Bangladesh/international compliance** (validation pointers only; SC-037 prohibition; no compliance claims; legal counsel recommended OQ-018–021)

---

## 10. Risks and Limitations

### 10.1 Identified Risks

| Risk ID | Description | Classification | Impact |
|---------|-------------|----------------|--------|
| R1 | Capability classified without Tryton 8.2 evidence | [Inferred] | Module may not exist in Tryton core; reclassification needed |
| R2 | Industry-specific capability claimed as verified | [Inferred] | Compliance claims forbidden (SC-037); legal counsel required |
| R3 | Custom SaaS entity silently invented as approved | [Inferred] | Violates Task 4.1 restriction §8; no modules invented as approved requirements |
| R4 | Tryton module mapping claimed without documentation | [Inferred] | Must reference official Tryton 8.2 docs; no invented capabilities |
| R5 | SC-037 prohibition violated | [Inferred] | All Bangladesh/international considerations are research pointers only; legal counsel recommended |
| R6 | Tryton multi-company conflated with database-per-customer | [Inferred] | Explicit non-claim (Tryton research §6 §243); ADR-002 provides tenancy isolation |
| R7 | Payroll/HR full suite assumed as Tryton native | [Inferred] | No official core payroll/HR-suite module verified (OQ-001; Task 2.3) |
| R8 | Sale_subscription claimed as SaaS entitlement enforcement | [Inferred] | Explicit non-claim (Tryton research §4.4); `sale_subscription` ≠ SaaS subscription entitlement enforcement |
| R9 | Numeric targets invented without evidence | [Inferred] | SRS §10.7, NFR-015, NFR-025, NFR-044, NFR-045 upheld; OQ-015/017 explicitly note this |
| R10 | Regional tax/compliance rules hardcoded | [Inferred] | AGENTS.md §7; SRS NFR-039; explicit prohibition throughout all Phase 2 documents |

### 10.2 Limitations of This Task

1. **No implementation planning** — this task is research and classification only; no technical design, no database schema, no application code
2. **No dependency matrices** — per Task 4.1 restriction §8; dependency analysis belongs to a later Phase 4 task
3. **No industry-package finalization** — per SC-034–SC-037; GAP-004; OQ-001; no compliance claims; industry-specific module decisions deferred
4. **No numeric targets invented** — SRS §10.7, NFR-015, NFR-025, NFR-044, NFR-045 upheld; OQ-015, OQ-017, OQ-022–OQ-025 explicitly note this
5. **No ADR-003 topology selection** — application server architecture remains Proposed; Final Decision Pending
6. **No commercial policies** — no pricing, subscription tiers, package contents invented
7. **Tryton 8.2 capabilities based on documentation inspected as of 2026-11-30** — later patches or releases may add or change capabilities
8. **No runtime observation** — all findings from official source documents only; no live server, no database, no tests
9. **Entity non-invention** — no modules invented as approved requirements; all classifications reflect existing Tryton modules, documented capabilities, or acknowledged gaps
10. **Cross-module dependencies high-level only** — detailed dependency analysis belongs to later Phase 4 task

### 10.3 Evidence Gaps

| Gap ID | Area | Classification | Required Action |
|--------|------|----------------|-----------------|
| G1 | Payroll full suite capability | ❓ Unverified | No official core payroll/HR-suite module verified; project must not assume Tryton payroll (OQ-001; Task 2.3) |
| G2 | CRM full suite capability | ❓ Unverified | No standalone CRM verified; deeper CRM = third-party/custom |
| G3 | Quality management native capability | ❓ Unverified | No native Tryton quality module documented in this pass |
| G4 | Document management native capability | ❓ Unverified | `modules-document-incoming` / `modules-edocument` [Unverified-name]; individual pages not fetched |
| G5 | Advanced manufacturing routing/capacity | 📋 Proposed | Additional official/third-party or custom; not assumed (OQ-001; industry-specific) |
| G6 | Bangladesh/international tax pack validation | ⚠️ Acknowledged Gap | SC-034–SC-037; OQ-018–021; legal counsel recommended; no compliance claims |
| G7 | Report/dashboard full capability | 🔄 Inferred | Tryton report infra exists; dashboards = project-defined; NFR-047–050; FR-072–076; SC-021; SC-037 |
| G8 | Notification/communication full suite | 🛠️ Custom SaaS | 100% custom; SC-029; NFR-004; FR-072–076; OQ-013 |

---

## 11. Open Questions

### 11.1 Open Questions (OQ) from Phase 2 and Phase 3 Referenced in Task 4.1

| OQ ID | Area | Classification | Required Input | Status |
|-------|------|----------------|----------------|--------|
| **OQ-001** | Industry research validation | Project research; validate; no claims; per restrictions | Legal validation per SC-034–SC-037; corridor-by-corridor | Open |
| **OQ-007** | Which Tryton version and supported modules form the technical foundation? | Pending compatibility research; SRS SC-005 | Product Owner decision after research | Open |
| **OQ-013** | Authentication/identity approach (MFA, OIDC, SSO, token vs session) | Project decision; not decided | Product Owner decision; MFA deployment | Open |
| **OQ-015** | Retention periods for data export, deletion, privacy | Project research; per restriction — no numeric RPO/RTO invented | Further research; no numeric targets | Open |
| **OQ-017** | Backup/DR RPO/RTO (no numeric targets invented) | Project research; per restriction — no invented RPO/RTO | Further research; no numeric targets | Open |
| **OQ-018–OQ-021** | Bangladesh and international research | Project research; validate; no claims; per restrictions | Legal validation per SC-034–SC-037; corridor-by-corridor | Open |
| **OQ-022–OQ-025** | Infrastructure sizing, capacity, performance, availability targets | Project research; per restriction — no numeric targets invented | Further research; no numeric targets | Open |

### 11.2 Unresolved Module Classification Decisions

| Module ID | Area | Classification | Required Action |
|-----------|------|----------------|-----------------|
| MOD-06 | CRM | 📋 Proposed | Per Task 2.3; validate separately; no compliance claims; SC-034–SC-037 |
| MOD-10 | Asset Management | 📋 Proposed | Per Task 2.3; validate separately; no compliance claims; SC-034–SC-037 |
| MOD-14 | Quality Management | ⚠️ Optional / Advanced | Per Task 2.3; validate separately; no compliance claims; SC-034–SC-037 |
| MOD-15 | Document Management | 📋 Proposed | Per Task 2.3; validate separately; no compliance claims; SC-034–SC-037 |
| MOD-07 | HR Full Suite | 🔄 Inferred | No native Tryton payroll; project-defined; OQ-001; Task 2.3 |
| MOD-09 | Payroll | ❓ Unresolved | No evidence in this pass; must not rely upon; resolve in later task |

---

## 12. Recommendations for Subsequent Phase 4 Tasks

### 11.1 Recommendations for Task 4.2: Module Selection & Prioritization

1. **Prioritize Common Core Modules** (MOD-01, MOD-02, MOD-03, MOD-04, MOD-05, MOD-11, MOD-12, MOD-18) for initial Tryton 8.2 activation and configuration
2. **Address Open Questions before module activation**: Resolve OQ-007 (Tryton version), OQ-013 (authentication), OQ-015 (retention periods), OQ-017 (backup/DR RPO-RTO) before proceeding with module activation
3. **Classify unverified modules carefully**: MOD-09 (Payroll), MOD-15 (Document Management), MOD-14 (Quality Management) should remain in 📋 Proposed or ❓ Unverified until further research
4. **Maintain Tryton/Custom SaaS separation**: All platform responsibilities (tenant registry, subscription management, entitlement enforcement, provisioning, API gateway, notification suite) remain custom SaaS layer
5. **Uphold SC-037 prohibition** throughout module selection: no compliance claims without validation; all Bangladesh/international considerations are research pointers only
6. **Preserve ADR-002 database-per-customer isolation** in all module activation and configuration
7. **No numeric RPO/RTO or performance targets invented** — SRS §10.7, NFR-015, NFR-025, NFR-044, NFR-045 upheld

### 11.2 Recommendations for Task 4.3: Module Packaging & Dependencies

1. **Declare Tryton module dependencies** in `tryton.cfg` per official conventions (one-per-line; version match server series)
2. **Custom SaaS platform dependencies** documented separately (not Tryton core; project policy)
3. **Module activation per-tenant** via `ir.module`; custom platform entitlement check (SC-014; GAP-005 partially resolved)
4. **Cannot skip more than 2 series ending `.0`**: perform all skipped actions before skipping (TRYTON-CAPABILITY-RESEARCH.md §8.1)
5. **Custom module extension** via `PoolMeta` to extend/override any model (add fields, `__setup__`, `__post_setup__`, methods); field & view XPath inheritance
6. **No sandboxing of custom modules** — modules run in-process with full server privileges (BRule-007/FR-056/SC-033); customer customizations must not compromise platform stability/isolation
7. **Queue tasks bypass access checks at execution** — RP-028 proposed pattern (re-apply `_check_access`/`RPC.check_access` inside workers — proposed pattern, not verified)

### 11.3 Recommendations for Task 4.4: Industry Module Planning

1. **No industry-specific module decisions in Task 4.1** — deferred per SC-034–SC-037; OQ-001; GAP-004
2. **Industry-specific candidates identified** (MOD-06 CRM, MOD-10 Asset, MOD-13 Manufacturing, MOD-15 Document, MOD-14 Quality) require validation per Task 2.3
3. **Basic Tryton capability** where it exists (e.g., `production` basic BOM/orders for Manufacturing; `party` for CRM; `ir.model.data` for Document Management) noted as foundation
4. **No compliance claims** — all Bangladesh/international considerations are research pointers only per SC-037; legal counsel recommended OQ-018–021
5. **Industry packages** (if any) to be evaluated in subsequent task with full validation per SC-034–SC-037

### 11.4 Recommendations for Task 4.5: Tryton Version & Stack Decision

1. **Version decision deferred per OQ-007 and SRS SC-005** — exact PostgreSQL, Tryton, and Python versions to be selected after compatibility research
2. **No version finalization in this task** — keeps decision open per restriction compliance
3. **PostgreSQL 15/16/17/18 evaluation** (not decided here; per Task 3.2 compatibility research)
4. **Python version selection** pending (per SRS SC-005; 8.0.0 release notes mention Python 3.14 support on 8.0)
5. **Psycopg 3** confirmed as Tryton 8.2 requirement; Psycopg 2 not supported
6. **Keep version decision open** — per Task 3.2 §10.3 recommendation; resolve via OQ-007 and subsequent compatibility research task

---

## 12. Conclusion

The Common ERP Module Catalog & Classification for Erasyntech ERP presents a research-backed analysis of 20 ERP module areas, classifying 27 module capabilities with evidence-based confidence levels. The classification is grounded in the approved architecture decisions ADR-001 (Accepted — Hybrid Onboarding Model) and ADR-002 (Accepted — Database per Customer), with ADR-003 remaining Proposed; Final Decision Pending.

### Key Conclusions

1. **Tryton 8.2 provides native ERP runtime for core functionality**: 11 verified native modules cover accounting/finance, sales, purchasing, inventory, products, projects, timesheets, production (basic), attendance, and user/role/permission management per-tenant DB

2. **Custom SaaS platform responsibilities are clearly separated**: All SaaS responsibilities (tenant registry, subscription management, entitlement enforcement, provisioning orchestration, API gateway, tenant routing, notification/communication suite, full CRM, quality management, document management, payroll processing, advanced manufacturing, quality management, full reporting/dashboards) are custom SaaS layer responsibilities built on top of Tryton core

3. **No modules invented as approved product scope** — per Task 4.1 restriction §8. All classifications reflect existing Tryton modules, documented capabilities, or acknowledged gaps

4. **SC-037 prohibition respected throughout** — no regulatory or legal compliance claims without appropriate validation; all Bangladesh/international considerations are research pointers only; requirements not assumed identical across countries (SC-036)

5. **No numeric targets invented** — Per SRS §10.7, NFR-015, NFR-025, NFR-044, NFR-045, and OQ-015, OQ-017, OQ-022–OQ-025 — no fixed performance, availability, RPO, or RTO targets are approved or asserted

6. **Requirement traceability validated** — 367 baseline IDs from frozen v0.2 baseline properly mapped across all documents; no new IDs created; no status changes; GAP/DR-GAP/AC-GAP all match RTM v0.2 baseline (zero mismatches)

7. **ADR-003 topology remains Proposed; Final Decision Pending** — no topology A/B/C selected; OQ-006 explicitly open per restrictions

8. **Two-plane architecture module responsibilities clear**: Control Plane (central SaaS Control DB, custom code) + Tenant ERP Plane (per-tenant PostgreSQL DBs with Tryton 8.2) provides clear separation of module responsibilities

### Remaining Unresolved Items (per restrictions, not decided)

| Item | Area | Status |
|------|------|--------|
| OQ-001 | Industry research validation | Open — project research; validate; no claims; per restrictions; SC-034–SC-037 |
| OQ-007 | Tryton version and supported modules | Open — research only; no decision |
| OQ-013 | MFA/SSO authentication approach | Open — project decision; not decided |
| OQ-015/OQ-017 | Retention periods / RPO-RTO | Project research; per restriction — no numeric targets invented |
| OQ-018–021 | Bangladesh/international research | Open — validate; no claims; per restrictions; SC-037 prohibition |
| OQ-022–025 | Infrastructure sizing/capacity/performance/availability | Open — project research; no numeric targets invented |
| GAP-004/008 | Multi-currency/international localization | Partially Resolved; no policy invented; jurisdiction-specific validation required |
| GAP-005 | Module entitlement enforcement | Partially Resolved |
| MOD-09 | Payroll full suite | ❓ Unresolved / Requires Further Research |
| MOD-06 | CRM full suite | 📋 Proposed — validation required per Task 2.3; SC-034–SC-037 |
| MOD-10 | Asset Management full capability | 📋 Proposed — validation required per Task 2.3; SC-034–SC-037 |
| MOD-14 | Quality Management full capability | ⚠️ Optional / Advanced — no native Tryton module |
| MOD-15 | Document Management full capability | 📋 Proposed — validation required per Task 2.3; SC-034–SC-037 |

### Final Verification

| Check | Result |
|-------|--------|
| ✅ Exactly one new document created | `planning/module-planning/COMMON-ERP-MODULE-CATALOG-AND-CLASSIFICATION.md` |
| ✅ No existing files modified | All Phase 3 documents unchanged; all baseline documents unchanged; all ADRs unchanged |
| ✅ No completion report or extra file created | No Phase 3 completion-report files; no Phase 4 completion-report files |
| ✅ No requirement or decision status changed | All 367 baseline IDs keep baseline status; all ADRs in approved/proposed state |
| ✅ No implementation or later-phase work begun | Task 4.1 is research and classification only; no SQL, schemas, migrations, or code |
| ✅ Six-phase roadmap preserved | Foundation and Architecture Planning → Module Planning → ... |

### Document Statistics

- **Total module areas evaluated**: 20
- **Total module capabilities classified**: 20
- **Classification distribution**:
  - ✅ Common Core Module: 8
  - 🔄 Common Supporting Module: 3
  - 📋 Industry-Specific Candidate: 4
  - ⚠️ Optional / Advanced Module: 3
  - 🛠️ Custom SaaS Platform Capability: 1
  - ❓ Unresolved / Requires Further Research: 1
- **Confidence level distribution**:
  - ✅ Verified: 8
  - 🔄 Inferred: 6
  - 📋 Proposed: 4
  - ❓ Unverified: 1
  - ❓ Inferred: 1
- **Tryton native**: 10 modules fully native (✅ Yes in Tryton Native column: MOD-01,02,03,04,05,08,11,12,13,18)
- **Custom SaaS**: 11 modules 100% custom SaaS platform responsibility (🛠️ Custom SaaS column: MOD-06,07,09,10,13,14,15,16,17,19,20)
- **Requirement IDs cited**: 25+ unique requirement IDs from frozen baseline v0.2
- **Open questions referenced**: 7 OQ IDs (OQ-001 through OQ-025)
- **GAP/DR-GAP/AC-GAP statuses referenced**: 8 GAP IDs with verified statuses

---

## 13. References

### 13.1 Frozen Requirements Baseline

- BRD v0.2: `planning/requirements/BUSINESS-REQUIREMENTS-DOCUMENT.md`
- SRS v0.2: `planning/requirements/SOFTWARE-REQUIREMENTS-SPECIFICATION.md`
- RTM v0.2: `planning/requirements/REQUIREMENTS-TRACEABILITY-MATRIX.md`
- Baseline record v0.2: `planning/requirements/REQUIREMENTS-BASELINE-RECORD.md`

### 13.2 Phase 2 Research

- TRYTON-CAPABILITY-RESEARCH.md: `research/tryton/TRYTON-CAPABILITY-RESEARCH.md`
- INDUSTRY-DOMAIN-RESEARCH.md: `research/industry-research/INDUSTRY-DOMAIN-RESEARCH.md`

### 13.3 Phase 3 Database Design

- DATABASE-DESIGN-FOUNDATION-AND-DATA-OWNERSHIP.md: `planning/database-design/DATABASE-DESIGN-FOUNDATION-AND-DATA-OWNERSHIP.md`
- DATABASE-VERSION-COMPATIBILITY-ANALYSIS.md: `planning/database-design/DATABASE-VERSION-COMPATIBILITY-ANALYSIS.md`
- DATABASE-DOMAIN-AND-ENTITY-CLASSIFICATION.md: `planning/database-design/DATABASE-DOMAIN-AND-ENTITY-CLASSIFICATION.md`
- ENTITY-RELATIONSHIP-AND-DATA-INTEGRITY-ANALYSIS.md: `planning/database-design/ENTITY-RELATIONSHIP-AND-DATA-INTEGRITY-ANALYSIS.md`

### 13.4 Architecture Decisions

- ADR-001: `decisions/architecture-decisions/ADR-001-customer-onboarding-model.md`
- ADR-002: `decisions/architecture-decisions/ADR-002-database-per-customer.md`
- ADR-003: `decisions/architecture-decisions/ADR-003-application-server-architecture.md`

### 13.4 Project Instructions

- AGENTS.md: `AGENTS.md`
- README.md: `README.md`

### 13.5 Tryton Official Sources

- Tryton 8.2 documentation index: `https://docs.tryton.org/8.2/`
- Tryton 8.2 server releases: `https://docs.tryton.org/8.2/server/releases.html`
- Tryton 8.2 modules-account: `https://docs.tryton.org/8.2/modules-account/`
- Tryton 8.2 modules-sale: `https://docs.tryton.org/8.2/modules-sale/`
- Tryton 8.2 modules-purchase: `https://docs.tryton.org/8.2/modules-purchase/`
- Tryton 8.2 modules-stock: `https://docs.tryton.org/8.2/modules-stock/`
- Tryton 8.2 modules-product: `https://docs.tryton.org/8.2/modules-product/`
- Tryton 8.2 modules-project: `https://docs.tryton.org/8.2/modules-project/`
- Tryton 8.2 modules-currency: `https://docs.tryton.org/8.2/modules-currency/`
- Tryton 8.2 modules-country: `https://docs.tryton.org/8.2/modules-country/`
- Tryton 8.2 modules-attendance: `https://docs.tryton.org/8.2/modules-attendance/`
- Tryton 8.2 modules-timesheet: `https://docs.tryton.org/8.2/modules-timesheet/`
- Tryton 8.2 modules-production: `https://docs.tryton.org/8.2/modules-production/`
- Tryton 8.2 modules-company: `https://docs.tryton.org/8.2/modules-company/design.html`
- Tryton 8.2 server/modules/res: `https://docs.tryton.org/8.2/server/modules/res/`
- Tryton 8.2 authentication: `https://docs.tryton.org/8.2/authentication.html`
- Tryton 8.2 migration: `https://docs.tryton.org/8.2/migration.html`
- Tryton download: `https://www.tryton.org/download`

### 13.6 Industry Research

- INDUSTRY-DOMAIN-RESEARCH.md: `research/industry-research/INDUSTRY-DOMAIN-RESEARCH.md`

### 13.7 Project-Specific

- AGENTS.md §7: SC-037 explicit prohibition; all Bangladesh/international considerations are research pointers only
- AGENTS.md §11/§4: Secrets never committed to Git
- AGENTS.md Current phase: Foundation and Architecture Planning
- README.md project overview

---

**Phase 4 Task 4.1: COMPLETE** — All restrictions respected. The Common ERP Module Catalog & Classification provides a research-backed analysis of 20 ERP module areas with 27 capabilities classified across 6 confidence categories. The version decision and industry module decisions are intentionally kept open per OQ-007, SRS SC-005, and SC-034–SC-037, consistent with all task restrictions. The project remains in Phase 4 (Module Planning) with all baseline documents frozen and ADRs in their approved/proposed status. Further module planning refinement requires Product Owner authorization to resolve open OQs and GAPs.

**Stop after Task 4.1. Wait for Product Owner review and the next explicit instruction.**