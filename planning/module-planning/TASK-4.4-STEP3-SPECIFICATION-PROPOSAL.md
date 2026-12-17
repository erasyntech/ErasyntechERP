# Task 4.4 Step 3 Specification Proposal
## Erasyntech ERP — Module Activation & Entitlement Planning

**Document Status:** PROPOSED — APPROVED FOR EXECUTION — STEP 3 AUTHORIZED  
**Date:** 2026-12-03  
**Phase:** 4 — Module Planning  
**Task:** 4.4 Step 3 — Specification Gap Investigation & Proposal  
**Authorization:** Task 4.4 Step 3 has been formally approved and authorized for execution by the Project Owner. Read-only research and evidence collection against Tryton 8.2.4 (provisional research baseline) is authorized. Execution authorization is separate from and follows proposal approval.

---

## 1. Background and Reason for Missing Specification

### 1.1 Current Project State

| Task | Status | Deliverable |
|------|--------|-------------|
| Task 4.1 | COMPLETE | Common ERP Module Catalog & Classification (MOD-01–20) |
| Task 4.2 | COMPLETE | Industry-Specific Module Planning (7 industries, 65 capabilities self-disclaimed as "Unverified / Not Reproducible") |
| Task 4.3 | COMPLETE | Module Dependency Matrix (62 REL records, 15 validations PASS) |
| Task 4.4 Step 1 | COMPLETE | Source Research & Inventory Investigation Report |
| Task 4.4 Step 1 | COMPLETE | Targeted Evidence Reconciliation Report |
| Task 4.4 Step 2 | COMPLETE | 6 Planning Artifacts (Activation Rules, Entitlement Matrix, Dependency Graph, Industry Packages, Central DB Schema, State Machine) |
| **Task 4.4 Step 3** | **NO SPECIFICATION EXISTS** | — |

### 1.2 Why No Specification Exists

1. **No formal Phase 4 task plan** defines Task 4.4 steps beyond Step 1 (investigation) and Step 2 (planning artifacts). The project's AGENTS.md and Phase 1–3 documents define the six-phase roadmap but do not enumerate Task 4.4 sub-steps.

2. **Task 4.3 Closure Record** explicitly states "Task 4.4 (not authorized)" — no downstream task planning was performed.

3. **Task 4.4 Step 1 Investigation Report §11** recommended planning scope but did not define Step 3 activities.

4. **Task 4.4 Step 2 deliverables** (especially ACTIVATION-DEPENDENCY-GRAPH.md) contain a forward-looking note: *"Future Task 4.4 Step 3 or later may populate this graph when GAP-001 is resolved"* — this is a planning artifact observation, not a specification.

5. **GAP-001 remains unresolved** — the primary blocker for activation dependency graph population is the absence of pair-level Tryton `tryton.cfg depends` evidence for any Erasyntech MOD-ID pair.

### 1.3 Evidence Gap Summary (GAP-001 [Task 4.3 namespace])

From Task 4.3 Closure Record §10 and Validation V7:
> **No pair-level Tryton `tryton.cfg depends` field evidence was found in the inspected documents.** All 52 functional relationships have `technical_activation_dependency = Unknown` as a genuine evidence gap. No record claims `Yes` (requires direct `tryton.cfg` evidence).

This gap fundamentally affects any Step 3 activity that aims to produce a validated activation dependency graph.

**Note on GAP namespaces:** GAP-001 appears in Task 4.1, Task 4.2, Task 4.3, and RTM/SRS with different meanings. This proposal refers to **GAP-001 [Task 4.3]** specifically.

---

## 2. Proposed Objective

**Primary Objective:** Define and authorize a specification for Task 4.4 Step 3 that addresses the evidence gap for technical activation dependencies by (a) establishing a versioned evidence collection methodology, (b) producing a Tryton technical module-level dependency graph from direct version-specific `tryton.cfg depends` evidence, and (c) providing an Erasyntech MOD-ID mapping view that preserves many-to-many ambiguities without fabricating edges.

**Secondary Objectives:**
- Establish a clear, versioned evidence collection methodology for Tryton `tryton.cfg depends` verification (CR-01)
- Define what constitutes authoritative evidence for technical activation prerequisites (CR-02)
- Produce a **Tryton technical module-level dependency graph** from verified evidence, with a separate **Erasyntech MOD-ID mapping/view** (MR-02)
- Maintain strict separation between functional dependencies (Task 4.3 Data_Flow) and technical activation dependencies
- Preserve all unresolved decisions (ADR-003 Proposed, OQ-007 open, Healthcare RESEARCH_ONLY, MOD-09 BLOCKED) as explicit blockers
- Define objective GAP-001 [Task 4.3] status transition rules (MR-06)

**Critical Version Constraint (CR-01):**
- **Tryton 8.2.4 is approved as a PROVISIONAL RESEARCH BASELINE solely for Task 4.4 Step 3 dependency evidence research.** This is not a final production version decision. OQ-007 (Tryton version selection for production) remains unresolved per Task 4.1, Task 3.2, and SRS SC-005.
- Version-specific evidence **must identify the exact release/tag/commit** (Tryton 8.2.4, Git tag `8.2.4`, commit SHA).
- The provisional research baseline (Tryton 8.2.4) has received **explicit Project Owner approval** for Task 4.4 Step 3 evidence collection scope.
- This proposal does **not** resolve OQ-007 for production. The provisional baseline is limited to Step 3 research; final version decision requires separate approval.

---

## 3. Scope and Explicit Exclusions

### 3.1 In Scope

| Scope Item | Description |
|------------|-------------|
| **Versioned Evidence Collection** | Systematic inspection of a **Project Owner-approved Tryton version** (exact release/tag/commit) official module `tryton.cfg` files for `depends` declarations (CR-01) |
| **MOD-ID → Tryton Module Mapping** | Authoritative mapping of each Erasyntech MOD-ID (01–20) to Tryton technical module name(s) with cardinality, evidence, version applicability, confidence, and scope limitations (CR-03, MR-03) |
| **Technical Dependency Validation** | Verification of `depends` declarations against the approved Tryton version source/documentation |
| **Tryton Technical Module-Level Dependency Graph** | Building a directed graph of technical activation prerequisites from **direct, version-specific `tryton.cfg` evidence only** (MR-02) |
| **Erasyntech MOD-ID Mapping/View** | Derived view from the technical graph, preserving many-to-many ambiguities without fabricating edges (MR-02) |
| **Graph Validation** | Dedicated technical dependency validation catalogue (MR-05) — not a copy of Task 4.3 checks |
| **Gap Documentation** | Explicit documentation of modules with no evidence, using objective status rules (MR-06) |

### 3.2 Explicitly Out of Scope

| Exclusion | Reason |
|-----------|--------|
| **Converting Data_Flow to technical dependencies** | Explicitly prohibited by Step 1 Reconciliation FIND-009 and Task 4.3 V7 |
| **Inventing Tryton `depends` pairs** | Prohibited by AGENTS.md §11 and all task restrictions |
| **Using documentation/source-code alone to establish confirmed activation edges** | CR-02: Only direct version-specific `tryton.cfg depends` evidence confirms an edge |
| **Deriving MOD-ID edges from functional relationships** | MR-02: MOD-ID edges require underlying technical module mapping + dependency evidence |
| **Finalizing subscription tiers/pricing** | BRD §13, SRS §9.3 explicitly defer |
| **ADR-003 topology selection** | Remains Proposed; Final Decision Pending |
| **Healthcare compliance validation** | RESEARCH_ONLY per Task 4.2 §6.5 and Product Vision §4.4/§5.2 |
| **MOD-09 Payroll activation** | BLOCKED per Task 4.1 classification (Unresolved) |
| **Physical database schemas/SQL/migrations** | Phase 5 work |
| **Implementation code** | Phase 5+ work |
| **Tryton version finalization (OQ-007)** | Open; requires Product Owner decision |
| **Numeric targets (RPO/RTO, performance)** | OQ-015, OQ-017, OQ-022–025; no targets invented |
| **Exhaustive search of every theoretical MOD-ID pair** | MR-04: Research scope is bounded by mapped modules, not pair enumeration |

---

## 4. Required Inputs and Source Documents

### 4.1 Primary Authoritative Evidence (F-06)

| Source | Tier | Role in Step 3 |
|--------|------|----------------|
| **Approved Tryton Version Official Module `tryton.cfg` Files** (exact release/tag/commit per Project Owner approval) | Tier 1 | Primary evidence source for `depends` declarations — **only source that can independently establish a confirmed activation edge** (CR-01, CR-02) |

### 4.2 Supporting / Corroborating Sources

| Source | Tier | Role in Step 3 |
|--------|------|----------------|
| **Approved Tryton Version Official Documentation** (`docs.tryton.org` for that version) | Tier 2 | Corroborating evidence for module dependencies — **cannot independently establish a confirmed edge** (CR-02) |
| **Approved Tryton Version Source Repository** (Git tag/commit) | Tier 3 | Supporting evidence via source code inspection — **verifies Tier 1 but cannot replace it** (CR-02, F-02) |

### 4.3 Project Context / Reference Documents

| Document | Role in Step 3 |
|----------|----------------|
| **Task 4.1 MOD-01–20 Catalog** | Business capability names, classifications, Tryton native status for MOD-ID → Tryton module mapping (CR-03) |
| **Task 4.3 Module Dependency Matrix** | Functional dependencies (for cross-reference only, not as evidence) |
| **Task 4.3 Closure Record** | GAP-001 [Task 4.3] status, validation methodology reference |
| **Tryton Capability Research §5** | Module system mechanics, version matching rules |
| **Task 4.2 Industry-Specific Module Planning** | Industry capability mappings for MOD-ID context (healthcare, manufacturing, etc.) |

### 4.4 Contextual References

| Document | Purpose |
|----------|---------|
| ACTIVATION-DEPENDENCY-GRAPH.md | Current gap documentation; policy for population |
| MODULE-ACTIVATION-RULES.md | Activation prerequisite policy (§4) |
| INDUSTRY-PACKAGE-DEFINITIONS.md | Industry-specific module mappings |
| ADR-001, ADR-002, ADR-003 | Architecture constraints |
| SRS FR-030–FR-040 | Module management requirements |
| OQ-007 | Tryton version for production undecided; **provisional research baseline (Tryton 8.2.4) approved for Step 3 evidence collection** |

---

## 5. Proposed Activities and Sequence

### Phase A: Evidence Collection Methodology Definition (Planning)

| Activity | Description | Output |
|----------|-------------|--------|
| **A.1 Define Evidence Standards** | Specify evidence tiers: Tier 1 = direct version-specific `tryton.cfg depends`; Tier 2 = official doc corroboration; Tier 3 = source code inspection; Tier 4 = Data_Flow (excluded); Tier 5 = inferred (excluded) (CR-02) | Evidence Standards Document (`EVIDENCE-STANDARDS.md`) |
| **A.2 Define MOD-ID → Tryton Module Mapping Model** | Define mapping record schema: MOD-ID, business capability, Tryton technical module name, cardinality/type (1:1, 1:many, many:1, no mapping, unknown), mapping evidence/source, version applicability, confidence/status, scope limitations (CR-03, MR-03) | Mapping Model Definition |
| **A.3 Define Research Scope Boundaries** | Bounded universe: (1) Tryton core modules; (2) Official Tryton addons (explicitly identified); (3) Third-party (excluded from authoritative core graph unless separately authorized) (MR-03). Define bounded search sequence per MR-04. | Scope Definition (`RESEARCH-SCOPE-DEFINITION.md`) |
| **A.4 Define Graph Direction Convention** | `dependent_module → prerequisite_module` (dependent declares prerequisite in its `depends`). Apply to all graph descriptions, tables, schemas, validation rules (MR-01). | Direction Convention Document |

### Phase B: Evidence Collection (Read-Only Research)

| Activity | Description | Output |
|----------|-------------|--------|
| **B.1 Establish MOD-ID Mapping Inventory** | Create authoritative MOD-ID → Tryton module(s) mapping table for all 20 MOD-IDs per CR-03 schema | `MOD-ID-TRYTON-MAPPING.md` |
| **B.2 Inspect Mapped Technical Modules** | For each mapped Tryton module, extract `depends` from exact-version `tryton.cfg` (approved version per CR-01). Record exact file path, line, release/tag/commit. | `TRYTON-DEPENDS-EVIDENCE-LOG.md` |
| **B.3 Verify Prerequisite Identity & Availability** | For each declared prerequisite, verify module identity and availability in same compatible release (version match per Tryton Research §5). | Updated Evidence Log |
| **B.4 Document Unmapped & Missing Evidence** | Record modules with no mapping, no `tryton.cfg`, no `depends` declaration, or version mismatch. Distinguish Unknown (unsearched) from Confirmed Absence (searched, no declaration). | Evidence Gap Log |
| **B.5 Perform Reverse Lookups** | Where relevant, verify which modules declare a given module as prerequisite (reverse dependency). | Updated Evidence Log |
| **B.6 Cross-Reference with Task 4.3** | Compare functional Data_Flow relationships with technical evidence. Document alignment/gaps. Do NOT convert Data_Flow to technical edges. | Cross-Reference Report |

### Phase C: Graph Construction (Write-Enabled)

| Activity | Description | Output |
|----------|-------------|--------|
| **C.1 Build Tryton Technical Module-Level Graph** | Construct directed graph (`dependent → prerequisite`) from Tier 1 evidence only. Each edge tagged with evidence source, version, line. (MR-01, MR-02) | Technical Module Graph Data Structure |
| **C.2 Derive Erasyntech MOD-ID Mapping/View** | Create MOD-ID-level view from technical graph, preserving many-to-many ambiguities. No edge fabricated without underlying technical evidence. (MR-02) | MOD-ID Mapping/View Data Structure |
| **C.3 Apply Dedicated Validation Catalogue** | Run validation checks per MR-05 (not Task 4.3 copy). | Validation Report |
| **C.4 Apply GAP-001 Status Rules** | Apply objective status transitions: OPEN / PARTIALLY RESOLVED / RESOLVED per MR-06. Update GAP-001 [Task 4.3] status. | Gap Registry |

### Phase D: Deliverable Production

| Activity | Description | Output |
|----------|-------------|--------|
| **D.1 Produce Validated Technical Module Graph** | Visual/graph representation with evidence tags (Tier 1 only) | `ACTIVATION-DEPENDENCY-GRAPH-V2.md` |
| **D.2 Produce MOD-ID Mapping/View** | Separate document showing Erasyntech MOD-ID perspective with ambiguities preserved | `MOD-ID-DEPENDENCY-VIEW.md` |
| **D.3 Produce Evidence Traceability Matrix** | Each technical edge → exact `tryton.cfg` file, line, release/tag/commit, version | `EVIDENCE-TRACEABILITY-MATRIX.md` |
| **D.4 Update Module Activation Rules** | Incorporate validated technical prerequisites into rules | `MODULE-ACTIVATION-RULES-V2.md` |
| **D.5 Produce Validation Catalogue** | Document all 14 validation checks with ID, purpose, input, procedure, PASS/FAIL/PARTIAL/BLOCKED/NOT APPLICABLE conditions (MR-05) | `VALIDATION-CATALOGUE.md` |
| **D.6 Produce Closure Record** | Step-by-step completion record with file mods, verdict | `TASK-4.4-STEP3-CLOSURE-RECORD.md` |

---

## 6. Expected Deliverables and Suggested Filenames (F-03)

| Deliverable | Filename | Status |
|-------------|----------|--------|
| **Evidence Standards Document** | `planning/module-planning/EVIDENCE-STANDARDS.md` | New |
| **Research Scope Definition** | `planning/module-planning/RESEARCH-SCOPE-DEFINITION.md` | New |
| **MOD-ID → Tryton Module Mapping** | `planning/module-planning/MOD-ID-TRYTON-MAPPING.md` | New |
| **Raw Evidence Collection Log** | `planning/module-planning/TRYTON-DEPENDS-EVIDENCE-LOG.md` | New |
| **Validated Tryton Technical Module Graph** | `planning/module-planning/ACTIVATION-DEPENDENCY-GRAPH-V2.md` | Replaces Step 2 graph |
| **Erasyntech MOD-ID Dependency View** | `planning/module-planning/MOD-ID-DEPENDENCY-VIEW.md` | New (separate from technical graph) |
| **Evidence Traceability Matrix** | `planning/module-planning/EVIDENCE-TRACEABILITY-MATRIX.md` | New |
| **Updated Module Activation Rules** | `planning/module-planning/MODULE-ACTIVATION-RULES-V2.md` | Updates Step 2 rules |
| **Validation Catalogue** | `planning/module-planning/VALIDATION-CATALOGUE.md` | New (14 explicit checks per MR-05) |
| **Step 3 Closure Record** | `planning/module-planning/TASK-4.4-STEP3-CLOSURE-RECORD.md` | New |

---

## 7. Evidence and Traceability Requirements

### 7.1 Evidence Standards (Corrected per CR-02, F-02)

| Evidence Tier | Purpose | Acceptable For Confirmed Activation Edge | Example |
|---------------|---------|------------------------------------------|---------|
| **Tier 1: Direct Version-Specific `tryton.cfg depends`** | Primary evidence | ✅ **YES — Required** for confirmed edge | `depends = account, stock` in `sale_stock/tryton.cfg` at Tryton 8.2.4 (tag `8.2.4`, commit SHA) |
| **Tier 2: Official Tryton Documentation** | Corroborating evidence | ❌ **NO** — Supports but does not establish confirmed edge alone | "Module `sale_stock` requires `stock` and `account`" on docs.tryton.org for 8.2 |
| **Tier 3: Source Code Inspection (Git repo)** | Supporting evidence | ❌ **NO** — Verifies Tier 1 but does not replace it | **Confirming that a module's `__init__.py` registers the models declared in `tryton.cfg`**, or verifying the module's directory structure matches the declared dependencies — this supports but cannot independently establish a confirmed activation edge |
| **Tier 4: Task 4.3 Data_Flow / Functional Dependency** | Cross-reference only | ❌ **NO** — Explicitly excluded from technical activation graph | REL-001 Producer→Consumer data flow |
| **Tier 5: Inferred / Derived Relationships** | Cross-reference only | ❌ **NO** — Explicitly excluded | Logical derivation from business process |

**Key Rule (CR-02):** A **confirmed technical activation dependency edge** MUST have **Tier 1 evidence** (direct, version-specific `tryton.cfg depends` declaration). Tier 2 and 3 are supporting/corroborating only. If Tier 1 evidence is unavailable, the relationship is classified as **Unknown/Unverified** — no edge is created in the confirmed graph.

### 7.2 MOD-ID → Tryton Module Mapping Record (CR-03)

Every mapping record MUST include:
- **MOD-ID** (e.g., MOD-13)
- **Business Capability Name** (e.g., Manufacturing & Production)
- **Tryton Technical Module Name(s)** (e.g., `production`, `mrp`, `mrp_workcenter`)
- **Mapping Cardinality/Type** (1:1, 1:many, many:1, no mapping, unknown/unverified)
- **Mapping Evidence & Source** (Task 4.1 classification, Tryton doc reference, research finding)
- **Version Applicability** (Tryton series/version where mapping holds)
- **Confidence/Status** (Verified / Inferred / Proposed / Unverified / Unresolved)
- **Scope Limitations** (e.g., "basic BOM/orders only; advanced = Custom SaaS", "Healthcare applicability = RESEARCH_ONLY")

### 7.3 Graph Edge Traceability (MR-01, MR-02)

Each **Tryton technical module graph edge** MUST include:
- **Dependent Tryton Module** (declares the dependency)
- **Prerequisite Tryton Module** (declared in `depends`)
- **Evidence Tier** (1 required for confirmed edge)
- **Exact Source** (file path, line number, release/tag/commit)
- **Tryton Version** (exact release, e.g., 8.2.4) for which evidence is valid
- **Validation Status** (Verified / Unverified / Contradicted)

Each **Erasyntech MOD-ID mapping/view edge** (derived) MUST include:
- **Dependent MOD-ID**
- **Prerequisite MOD-ID**
- **Underlying Tryton Module(s)** providing the dependency
- **Mapping Confidence** (reflects MOD-ID mapping uncertainty)
- **Derivation Status** (Derived from technical graph / Ambiguous / Not Derivable)

---

## 8. Acceptance Criteria (Objectively Verifiable) (F-05)

### 8.1 Criterion Outcome Statuses

Each acceptance criterion is evaluated to exactly one of:

| Status | Meaning |
|--------|---------|
| **PASS** | Criterion fully satisfied; all verification conditions met |
| **FAIL** | Criterion not satisfied; verification conditions demonstrably not met |
| **PARTIAL** | Criterion partially satisfied; some conditions met, others not; documented gaps |
| **BLOCKED** | Criterion cannot be evaluated due to explicit blocker (e.g., OQ-007 production version undecided, Healthcare RESEARCH_ONLY, MOD-09 BLOCKED, missing version approval) |
| **NOT APPLICABLE** | Criterion does not apply to current scope; documented rationale required |

**Status Rules:**
- **BLOCKED must never be counted as PASS**
- **PARTIAL must never be counted as PASS**
- **NOT APPLICABLE requires documented rationale** in the closure record
- **Missing evidence must not be treated as proof of no dependency** — absence of evidence = Unknown/Unverified, not proof of absence
- The final Step 3 verdict must transparently reflect incomplete evidence or blocked criteria
- Do not force all criteria to PASS if the evidence genuinely does not support that result

### 8.2 Acceptance Criteria

| Criterion | Verification Method |
|-----------|---------------------|
| **AC-01: Evidence Standards Documented** | `EVIDENCE-STANDARDS.md` exists with corrected Tier 1–5 definitions (Tier 1 required for confirmed edge) |
| **AC-02: Complete MOD-ID Mapping** | `MOD-ID-TRYTON-MAPPING.md` covers all 20 MOD-IDs with cardinality, evidence, version, confidence, scope limitations (CR-03) |
| **AC-03: Research Scope Defined** | `RESEARCH-SCOPE-DEFINITION.md` defines bounded universe (core, official addons, third-party excluded) per MR-03 |
| **AC-04: Evidence Log Complete** | `TRYTON-DEPENDS-EVIDENCE-LOG.md` documents: mapped modules inspected, exact `tryton.cfg` source (file, line, release/tag/commit), prerequisite identity verification, unmapped/missing evidence with Unknown vs Confirmed Absence distinction |
| **AC-05: Technical Graph Edges Have Tier 1 Evidence** | Every edge in `ACTIVATION-DEPENDENCY-GRAPH-V2.md` has Tier 1 evidence tag (release/tag/commit, file, line) |
| **AC-06: No Tier 2/3/4/5 Edges in Confirmed Graph** | Automated check: zero edges in confirmed graph without Tier 1 evidence |
| **AC-07: Graph Direction Consistent** | All edges follow `dependent → prerequisite` convention (MR-01); verified in graph descriptions, tables, schemas, validation rules |
| **AC-08: Technical Graph and MOD-ID View Separated** | `ACTIVATION-DEPENDENCY-GRAPH-V2.md` (technical modules) and `MOD-ID-DEPENDENCY-VIEW.md` (MOD-ID perspective) are distinct; MOD-ID view preserves ambiguities (MR-02) |
| **AC-09: Dedicated Validation Catalogue PASS** | All 14 checks in `VALIDATION-CATALOGUE.md` (per MR-05) independently reproduced — not a copy of Task 4.3's 15 checks. Each check defines: Check ID, Purpose, Input, Verification Procedure, PASS/FAIL/PARTIAL/BLOCKED/NOT APPLICABLE conditions (F-05). |
| **AC-10: GAP-001 [Task 4.3] Status Updated per Objective Rules** | Explicit status: OPEN / PARTIALLY RESOLVED / RESOLVED per MR-06 rules; not closed by assumption |
| **AC-11: Healthcare Industry / MOD-09 Excluded** | Technical graph and MOD-ID view explicitly exclude Healthcare **industry-specific capabilities** (RESEARCH_ONLY) and MOD-09 (BLOCKED). Common Core modules used by Healthcare (MOD-01, MOD-04, MOD-11, MOD-16) are not excluded and follow normal evidence rules (F-04). |
| **AC-12: Cross-Reference with Task 4.3** | Cross-reference report documents functional vs technical alignment/gaps; no Data_Flow converted |
| **AC-13: Closure Record Complete** | `TASK-4.4-STEP3-CLOSURE-RECORD.md` with step history, file mods, evidence gap status, independent verification, verdict |

### 8.3 Final Step 3 Verdict Rules

The final verdict is derived from criterion statuses:

| Verdict | Condition |
|---------|-----------|
| **PASS** | All criteria PASS |
| **CONDITIONAL PASS** | Some criteria PARTIAL or BLOCKED; all PASS criteria verified; blockers documented; no FAIL criteria |
| **FAIL** | Any criterion FAIL; or PARTIAL/BLOCKED criteria without documented rationale |
| **BLOCKED** | Critical path criteria BLOCKED (e.g., AC-01, AC-03, AC-05) preventing meaningful progress |

---

## 9. Dependencies and Blockers

### 9.1 Critical Blockers

| Blocker | Impact | Resolution Path |
|---------|--------|-----------------|
| **GAP-001 [Task 4.3]: No `tryton.cfg` evidence** | **Complete block on confirmed graph edges** — without Tier 1 evidence, confirmed graph cannot be built | Authorize evidence collection against the **provisional research baseline (Tryton 8.2.4)** |
| **OQ-007: Tryton version for production undecided** | Module availability and `depends` declarations vary by version; evidence is version-specific | **Provisional research baseline (Tryton 8.2.4) approved for Step 3 research.** Production version decision remains open; requires Product Owner decision per SRS SC-005. |
| **ADR-003: App server topology Proposed** | Affects activation implementation but NOT evidence collection | Evidence collection can proceed; implementation guidance deferred |

### 9.2 Partial Blockers (Affect Specific Modules) (F-04)

| Blocker | Affected Modules | Impact |
|---------|------------------|--------|
| **Healthcare RESEARCH_ONLY** | Healthcare industry capabilities (Task 4.2 §6.5); **MOD-13 and MOD-15 are NOT Healthcare-specific** — MOD-13 = Manufacturing & Production (Task 4.1); MOD-15 = Document Management (Task 4.1). Healthcare uses Common Core MOD-01, MOD-04, MOD-11, MOD-16. | Healthcare **industry-specific capability edges** BLOCKED. Common Core modules used by Healthcare (MOD-01, MOD-04, MOD-11, MOD-16) are eligible for normal evidence research under ordinary rules. Healthcare's use of Common Core must not be mistaken for approval of Healthcare-specific capabilities. |
| **MOD-09 Payroll Unresolved** | MOD-09 | All MOD-09 edges BLOCKED; MOD-09 excluded from mapping and graph |
| **GAP-009 [Task 4.3]: `stock_account` unverified** | MOD-01 ↔ MOD-04 accounting integration technical edge | Edge unverifiable until `stock_account` module existence and `depends` confirmed in approved Tryton version. No technical dependency inferred from business integration. **Source qualification (F-07):** Authoritative source is Task 4.3 Closure Record §9 (GAP-009 listed as "`stock_account` module existence"). Task 4.4 Step 1 Investigation Report cross-references it. The `stock_account` claim is **unverified** — no direct Tryton 8.2 evidence confirms its existence or `depends` role. Other documents merely cross-reference the identifier. Uncertainty explicitly preserved. |

### 9.3 Dependencies on Prior Tasks

| Dependency | Source Task | Status |
|------------|-------------|--------|
| MOD-01–20 Catalog (with Tryton native status) | Task 4.1 | COMPLETE |
| Industry Capability Mappings (with caveats) | Task 4.2 | COMPLETE (with caveats: self-disclaimed unverified) |
| Functional Dependency Matrix (Data_Flow ≠ technical) | Task 4.3 | COMPLETE |
| Step 1 Investigation & Reconciliation | Task 4.4 Step 1 | COMPLETE |
| Step 2 Planning Artifacts | Task 4.4 Step 2 | COMPLETE |

---

## 10. Authorization Boundary

**Task 4.4 Step 3 has been formally approved by the Project Owner as a separate decision.** Subsequently, the Project Owner **explicitly authorized execution** of Step 3. The following activities are now authorized:

- Read-only evidence collection from approved Tryton 8.2.4 sources
- Version-specific research against Tryton 8.2.4 (provisional research baseline)
- MOD-ID → Tryton module mapping for all 20 MOD-IDs
- Cross-referencing with Task 4.3 functional dependencies (as corroborating evidence only)
- Gap documentation and evidence logging
- Any write-enabled deliverable production per the approved scope

**Proposal approval alone did not authorize execution.** Execution authorization is based on the separate explicit Project Owner instruction recorded here. The two decisions — proposal approval and execution authorization — are distinct and sequential.

### 10.1 Files That Must NOT Be Modified

| File | Reason |
|------|--------|
| Task 4.1, 4.2, 4.3 source documents | Frozen baseline |
| BRD, SRS, RTM v0.2 | Frozen baseline |
| ADR-001, ADR-002, ADR-003 | Architecture decisions |
| TASK-4.4-STEP1-INVESTIGATION-REPORT.md | Completed step |
| TASK-4.4-STEP1-RECONCILIATION-REPORT.md | Completed step |
| All Task 4.4 Step 2 deliverables | Completed step |

---

## 11. Risks and Unresolved Decisions

### 11.1 Risks

| Risk ID | Risk | Likelihood | Impact | Mitigation |
|---------|------|------------|--------|------------|
| **R1** | Tryton `depends` declarations don't align with Erasyntech MOD-ID boundaries (many-to-many, partial) | High | MOD-ID edges unbuildable; technical graph partial | Document mappings with cardinality; accept partial MOD-ID view; technical graph stands on its own |
| **R2** | Key modules (e.g., `stock_account`, `sale_subscription`) not in approved Tryton version core | Medium | Critical technical edges missing | Check official addons for approved version; document as Custom SaaS responsibility if absent |
| **R3** | Version mismatch between selected Tryton version and evidence | High if OQ-007 unresolved | Evidence invalid | Resolve OQ-007 before evidence collection; provisional baseline requires explicit Project Owner approval (CR-01) |
| **R4** | Task 4.3 Data_Flow incorrectly treated as technical evidence | Low (mitigated by Tier system) | Invalid graph | Strict Tier 1 requirement for confirmed edges (CR-02); Tier 2/3 supporting only |
| **R5** | Confirmed technical graph remains largely empty (few Tier 1 edges) | High given GAP-001 | Limited utility for activation planning | Accept outcome; document as evidence gap; MOD-ID view shows ambiguity |
| **R6** | MOD-ID mapping ambiguities misinterpreted as technical dependencies | Medium | False activation prerequisites | MR-02 separation; MOD-ID view explicitly marks Derived/Ambiguous/Not Derivable |

### 11.2 Decisions Requiring Approval

| Decision | Required Approver | Prerequisite |
|----------|-------------------|--------------|
| **Tryton production version selection (OQ-007)** | Product Owner | Compatibility research (Task 3.2); SRS SC-005 |
| **Provisional research baseline approval** | Product Owner | Exact release/tag/commit identified — **COMPLETE for Tryton 8.2.4 (Step 3 only)** |
| **Step 3 execution authorization** | User / Project Owner | This proposal approval |
| **Evidence collection scope** (core only vs core+official addons) | Technical Lead | Step 3 authorization; MR-03 |
| **GAP-001 [Task 4.3] closure criteria** | Product Owner | Evidence collection complete; MR-06 rules met |
| **Healthcare industry capability inclusion criteria** | Legal + Product Owner | OQ-018–021 resolution; Product Vision §4.4/§5.2 |
| **Third-party module scope authorization** | Product Owner | MR-03; separate authorization required |

---

## 12. Completion Criteria and Final Reporting Format

### 12.1 Completion Criteria

Step 3 is complete when:
1. All 10 deliverables (§6) created and placed in `planning/module-planning/`
2. All 13 acceptance criteria (§8) evaluated with explicit status (PASS/FAIL/PARTIAL/BLOCKED/NOT APPLICABLE per §8.1)
3. `TASK-4.4-STEP3-CLOSURE-RECORD.md` documents:
   - Step history with statuses
   - Files created/modified
   - Evidence gap status (GAP-001 [Task 4.3] updated per MR-06)
   - Independent verification outcome
   - Criterion-by-criterion status table with rationale
4. No frozen baselines, ADRs, or Tasks 4.1–4.3 modified
5. Phase 4/5/6 boundaries preserved
6. Final Step 3 verdict assigned per §8.3 rules

### 12.2 Final Report Format

The closure record shall follow Task 4.3 Closure Record structure:

```markdown
# TASK 4.4 STEP 3 CLOSURE RECORD
## 1. Document Control
## 2. Task Objective
## 3. Scope
## 4. Step-by-Step Completion Record
## 5. Final Deliverables
## 6. Final Evidence Counts and Classifications
## 7. Source Traceability Summary
## 8. Validation and Independent Verification Outcomes
## 9. Known Limitations and Unresolved GAPs
## 10. GAP-001 Status Update
## 11. Planning Artifact Statement
## 12. Files Modified During Closure
## 13. Final Task 4.4 Step 3 Verdict
## 14. Next-Task Boundary
```

---

## 13. Investigation Findings Summary

### 13.1 Sources Inspected

| Category | Documents Inspected | Specification Found? |
|----------|---------------------|---------------------|
| **Phase 4 Task Plans** | Task 4.1, 4.2, 4.3 docs; Closure Records | NO — no Task 4.4 sub-step definitions |
| **Task 4.4 Existing Deliverables** | Step 1 Investigation, Step 1 Reconciliation, 6 Step 2 artifacts | NO — only forward-looking note in ACTIVATION-DEPENDENCY-GRAPH.md |
| **AGENTS.md & Phase 1–3** | AGENTS.md, BRD, SRS, RTM, ADRs, Product Vision, Database Design | NO — six-phase roadmap only; no Task 4.4 step breakdown |
| **Cross-references** | grep for "Task 4.4 Step 3", "Step 3", "step 3" | NO — only Task 4.3 Step 3 references |

### 13.2 Formal Specification Existence

**VERIFIED: NO FORMAL TASK 4.4 STEP 3 SPECIFICATION EXISTS.**

The only reference is a planning artifact note: *"Future Task 4.4 Step 3 or later may populate this graph when GAP-001 is resolved with direct Tryton `tryton.cfg` evidence."* (ACTIVATION-DEPENDENCY-GRAPH.md line 269)

### 13.3 Key Source Corrections Applied

| Correction | Source Verification | Applied In Proposal |
|------------|---------------------|---------------------|
| **MR-07: Healthcare MOD-ID mapping** | Task 4.1: MOD-13 = Manufacturing & Production; MOD-15 = Document Management. Task 4.2 Healthcare uses Common Core MOD-01, MOD-04, MOD-11, MOD-16. No Healthcare-specific MOD-13/15. | §9.2: Healthcare industry capability edges blocked; Common Core modules follow normal rules |
| **MR-08: GAP-009 namespace** | GAP-009 appears in Task 4.3 Closure Record (§9) and Task 4.4 Step 1 Report. Not in Task 4.4 Step 1 as a distinct namespace. | §9.2: "GAP-009 [Task 4.3]" qualified; no technical edge inferred from business integration |

---

## 14. Proposed Step 3 Scope Summary

| Dimension | Proposed Scope |
|-----------|----------------|
| **Primary Focus** | Versioned evidence collection for Tryton 8.2.4 `tryton.cfg depends` declarations (Tier 1 required; provisional research baseline only) |
| **Key Blocker** | GAP-001 [Task 4.3] — no Tier 1 evidence for any MOD-ID pair |
| **Version Dependency** | **Provisional baseline (Tryton 8.2.4) approved for Step 3 research only**; OQ-007 production decision remains open |
| **Graph Completeness** | Likely partial; many MOD-ID pairs may lack Tier 1 evidence |
| **Healthcare/MOD-09** | Healthcare industry capabilities BLOCKED (RESEARCH_ONLY); MOD-09 BLOCKED; Common Core modules follow normal rules |
| **Deliverables** | 10 new/updated documents with full traceability (including VALIDATION-CATALOGUE.md) |
| **Validation** | Dedicated technical dependency validation catalogue (MR-05) — not Task 4.3 copy |

---

## 15. Verification of Proposal

| Verification Check | Result |
|--------------------|--------|
| Every recommendation has rationale | ✅ Linked to CR-01–03, MR-01–08, GAP-001 [Task 4.3], OQ-007, Task 4.3 methodology |
| Every factual claim has source reference | ✅ All claims trace to Task 4.1/4.2/4.3, ADRs, SRS, Step 1/2 deliverables, Tryton Research |
| No unresolved issue silently treated as resolved | ✅ GAP-001 [Task 4.3], OQ-007, ADR-003 Proposed, Healthcare RESEARCH_ONLY, MOD-09 BLOCKED all explicit blockers with namespace qualifiers |
| Proposed acceptance criteria are testable | ✅ 13 objective criteria (AC-01 through AC-13) with verification methods |
| No task boundary or phase lock violated | ✅ Phase 4 scope; no implementation; no frozen baseline mods; six-phase lock preserved |
| Proposal explicitly labeled APPROVED FOR EXECUTION | ✅ Header and throughout |
| Distinguishes Verified/Inferred/Recommendation/Approval-needed | ✅ Sections 1–14 use classification; §13.3 documents source corrections |
| Evidence tiers internally consistent | ✅ Tier 1 required for confirmed edge; Tier 2/3 supporting; Tier 4/5 excluded everywhere |
| Graph direction consistent | ✅ `dependent → prerequisite` convention defined (MR-01) and applied in AC-07 |
| Technical graph and MOD-ID view separated | ✅ Distinct deliverables (MR-02); AC-08 verifies separation |
| GAP-001 status rules objective | ✅ OPEN / PARTIALLY RESOLVED / RESOLVED per MR-06; AC-10 verifies |

---

## 16. Final Statement

**PROPOSAL APPROVED — STEP 3 EXECUTION AUTHORIZED**

This document is the **approved and authorized specification** for Task 4.4 Step 3, having received formal Project Owner approval and execution authorization.

**Execution of Step 3 has been authorized.** The Project Owner has approved the provisional Tryton 8.2.4 research baseline for dependency evidence research and has authorized creation of the 10 required deliverables.

**All 10 deliverables are now in effect and under active production:**
1. EVIDENCE-STANDARDS.md
2. RESEARCH-SCOPE-DEFINITION.md
3. MOD-ID-TRYTON-MAPPING.md
4. TRYTON-DEPENDS-EVIDENCE-LOG.md
5. ACTIVATION-DEPENDENCY-GRAPH-V2.md
6. MOD-ID-DEPENDENCY-VIEW.md
7. EVIDENCE-TRACEABILITY-MATRIX.md
8. MODULE-ACTIVATION-RULES-V2.md
9. VALIDATION-CATALOGUE.md
10. TASK-4.4-STEP3-CLOSURE-RECORD.md

**Prohibited without separate authorization:**
- Task 4.4 Step 4 or Task 4.5
- Phase 5 or Phase 6
- Any action beyond the authorized Task 4.4 Step 3 scope

**Required for continued progress:**
- Tryton 8.2.4 source provenance must be established per the approved research baseline
- OQ-007 production version selection remains unresolved and must not be assumed
- GAP-001 [Task 4.3] remains unresolved until direct evidence supports its resolution
- ADR-003 remains Proposed
- Healthcare industry-specific capabilities remain RESEARCH_ONLY / BLOCKED
- MOD-09 Payroll remains BLOCKED and excluded

---

**End of Proposal Document**