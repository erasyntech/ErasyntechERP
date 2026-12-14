# Activation Dependency Graph
## Erasyntech ERP — Task 4.4 Step 2 Deliverable

**Date:** 2026-12-03  
**Status:** PLANNING ARTIFACT — DRAFT (EVIDENCE GAP DOCUMENTED)  
**Phase:** 4 — Module Planning  
**Task:** 4.4 Step 2 — Module Activation & Entitlement Planning  

---

## 1. Purpose and Scope

This document presents the **activation dependency graph** for Erasyntech ERP modules, documenting the technical activation prerequisites between modules as declared in Tryton `tryton.cfg depends` fields.

**Critical Finding (per Step 1 Reconciliation, FIND-009):**
> **GAP-001 [Task 4.3]: No pair-level Tryton `tryton.cfg depends` field evidence was found for any Erasyntech MOD-ID pair. All 52 functional relationships have `technical_activation_dependency = Unknown` as a genuine evidence gap. No record claims `Yes` (requires direct `tryton.cfg` evidence).**

**Therefore: This document cannot present a validated activation dependency graph. Instead, it documents:**
1. The evidence gap (GAP-001)
2. What *would* constitute evidence
3. Functional dependencies from Task 4.3 (explicitly NOT technical activation prerequisites)
4. Policy for when evidence becomes available

---

## 2. Evidence Gap Statement

### 2.1 GAP-001 [Task 4.3] — Authoritative Statement

From Task 4.3 Closure Record §10:
> **No pair-level Tryton `tryton.cfg depends` evidence was found in the inspected documents.** All 52 functional relationships have `technical_activation_dependency = Unknown` as a genuine evidence gap. Only Cross_Cutting_Enforcement (MOD-18, 7 records) and Hybrid_Foundation_Mapping (10 records) have non-functional activation statuses (`Unknown` and `Not_Applicable` respectively). No record claims `Yes` (requires direct `tryton.cfg` evidence). No record claims `No` for functional relationships (absence of evidence ≠ evidence of non-prerequisite).

### 2.2 Validation V7 Confirmation

Task 4.3 Validation V7: **PASS** — "No record has `technical_activation_dependency = Yes` (no `tryton.cfg` evidence found); all functional records now `Unknown` per Step 2 correction."

### 2.3 Implication for This Document

**No activation dependency graph can be built from current evidence.** Any graph presented would be speculative. This document serves as:
- A placeholder for future evidence-based graph
- A record of functional dependencies (for runtime data flow awareness)
- A policy definition for how to populate the graph when evidence is available

---

## 3. What Constitutes Valid Evidence

Per Tryton Capability Research §5 and Task 4.3 evidence standards:

| Evidence Type | Acceptable For Activation Graph | Example |
|---------------|--------------------------------|---------|
| **Direct `tryton.cfg depends` quote** | ✅ YES | `depends = account, stock, sale` in `sale_stock/tryton.cfg` |
| **Tryton official documentation** | ✅ YES | "Module `sale_stock` requires `stock` and `account`" |
| **Source code inspection** | ✅ YES | Verified `tryton.cfg` file in Tryton 8.2 repo |
| **Task 4.1 §9.1 Data_Flow** | ❌ NO | Functional dependency ≠ technical activation |
| **Task 4.2 §8.3 Hybrid Mapping** | ❌ NO | Conceptual mapping ≠ `tryton.cfg` declaration |
| **Inferred/Derived relationships** | ❌ NO | Logical derivation not evidence |

**Required for each MOD-ID pair claim:**
1. Exact `tryton.cfg` file path in Tryton 8.2 (or target version)
2. Exact `depends` line content
3. Version confirmed (module series matches server series)

---

## 4. Functional Dependencies (Not Activation Prerequisites)

The following are **functional data flow relationships** from Task 4.3. They represent runtime data movement patterns and are explicitly NOT technical activation prerequisites.

### 4.1 Data_Flow Relationships (37 records)

| REL-ID | Producer | Consumer | Direction | Evidence Status | Industry Applicability |
|--------|----------|----------|-----------|-----------------|------------------------|
| REL-001 | MOD-01 Accounting | MOD-02 Sales | Producer→Consumer | Verified (§9.1 Row 1) | Universal |
| REL-002 | MOD-03 Purchase | MOD-01 Accounting | Producer→Consumer | Verified (§9.1 Row 2) | Universal |
| REL-003 | MOD-04 Inventory | MOD-01 Accounting | Producer→Consumer | Verified (§9.1 Row 2) | Universal |
| REL-004 | MOD-02 Sales | MOD-04 Inventory | Producer→Consumer | Verified (§9.1 Row 3) | Universal |
| REL-005 | MOD-03 Purchase | MOD-04 Inventory | Producer→Consumer | Verified (§9.1 Row 3) | Universal |
| REL-006 | MOD-05 Products | MOD-02 Sales | Producer→Consumer | Verified (§9.1 Row 4) | Universal |
| REL-007 | MOD-05 Products | MOD-03 Purchase | Producer→Consumer | Verified (§9.1 Row 4) | Universal |
| REL-008 | MOD-05 Products | MOD-04 Inventory | Producer→Consumer | Verified (§9.1 Row 4) | Universal |
| REL-009 | MOD-01 Accounting | MOD-11 Projects | Producer→Consumer | Verified (§9.1 Row 5) | Universal |
| REL-010 | MOD-02 Sales | MOD-11 Projects | Producer→Consumer | Verified (§9.1 Row 5) | Universal |
| REL-011 | MOD-04 Inventory | MOD-11 Projects | Producer→Consumer | Verified (§9.1 Row 5) | Universal |
| REL-012 | MOD-12 Timesheet | MOD-11 Projects | Producer→Consumer | Verified (§9.1 Row 5) | Universal |
| REL-013 | MOD-11 Projects | MOD-01 Accounting | Producer→Consumer | Verified (§9.1 Row 6) | Universal |
| REL-014 | MOD-12 Timesheet | MOD-01 Accounting | Producer→Consumer | Verified (§9.1 Row 6) | Universal |
| REL-015 | MOD-08 Attendance | MOD-12 Timesheet | Producer→Consumer | Verified (§9.1 Row 7) | Universal |
| REL-016 | MOD-18 Access Control | All Modules | Cross_Cutting | Verified (§9.1 Row 8) | Universal |
| REL-017 | MOD-16 Reporting | All Modules | Data_Consumption | Verified (§9.1 Row 9) | Universal |
| REL-018 | MOD-20 Import/Export | All Modules | Data_Consumption | Verified (§9.1 Row 10) | Universal |
| REL-019 | MOD-02 Sales | MOD-20 Import/Export | Producer→Consumer | Verified (§9.1 Row 11) | Universal |
| REL-020 | MOD-03 Purchase | MOD-20 Import/Export | Producer→Consumer | Verified (§9.1 Row 11) | Universal |
| REL-021 | MOD-04 Inventory | MOD-20 Import/Export | Producer→Consumer | Verified (§9.1 Row 11) | Universal |
| REL-022 | MOD-01 Accounting | MOD-20 Import/Export | Producer→Consumer | Verified (§9.1 Row 11) | Universal |
| REL-101 to REL-110 | Task 4.2 §8.3 Mappings | Hybrid_Foundation | Not_Applicable | Verified (§8.3) | Per industry |
| REL-201 to REL-210 | Industry Inferences | Various | Various | Inferred | Per industry |

### 4.2 Data_Consumption Relationships (8 records)

| REL-ID | Consumer | Producer | Type | Evidence Status |
|--------|----------|----------|------|-----------------|
| REL-017 | MOD-16 Reporting | All Modules | Data_Consumption | Verified |
| REL-018 | MOD-20 Import/Export | All Modules | Data_Consumption | Verified |
| REL-021 | MOD-20 Import/Export | MOD-04 Inventory | Data_Consumption | Verified |
| ... | ... | ... | ... | ... |

### 4.3 Cross_Cutting_Enforcement (7 records)

| REL-ID | Enforcer | Target | Type | Evidence Status | Activation Prerequisite? |
|--------|----------|--------|------|-----------------|--------------------------|
| REL-016 | MOD-18 | All Modules | Cross_Cutting_Enforcement | Verified | **NO** (V12: explicit "not a prerequisite") |
| ... | ... | ... | ... | ... | ... |

### 4.4 Hybrid_Foundation_Mapping (10 records)

| REL-ID | Tryton Foundation | Custom SaaS Extension | Type | Tech Activation |
|--------|-------------------|----------------------|------|-----------------|
| REL-101 to REL-110 | Per Task 4.2 §8.3 | Per Task 4.2 §8.3 | Hybrid_Foundation_Mapping | Not_Applicable |

---

## 5. Graph Representation (Placeholder)

### 5.1 Current State: No Validated Edges

```
MOD-01 (Accounting)      MOD-02 (Sales)      MOD-03 (Purchase)
      │                       │                       │
      │  UNKNOWN              │  UNKNOWN              │  UNKNOWN
      │  (GAP-001)            │  (GAP-001)            │  (GAP-001)
      ▼                       ▼                       ▼
[No validated technical activation dependencies exist]
```

### 5.2 Functional Dependency Visualization (For Reference Only)

```
FUNCTIONAL DATA FLOWS (NOT ACTIVATION PREREQUISITES)

MOD-05 (Products) ──────────────► MOD-02 (Sales)
       │                              │
       ├──────────────► MOD-03 (Purchase)
       │
       └──────────────► MOD-04 (Inventory)

MOD-03 (Purchase) ──────────────► MOD-01 (Accounting)
MOD-04 (Inventory) ─────────────► MOD-01 (Accounting)

MOD-02 (Sales) ─────────────────► MOD-04 (Inventory)
MOD-03 (Purchase) ──────────────► MOD-04 (Inventory)

MOD-12 (Timesheet) ────────────► MOD-11 (Projects)
MOD-08 (Attendance) ───────────► MOD-12 (Timesheet)

MOD-11 (Projects) ─────────────► MOD-01 (Accounting)
MOD-12 (Timesheet) ────────────► MOD-01 (Accounting)

MOD-18 (Access Control) ──[Cross-Cutting]──► ALL MODULES
MOD-16 (Reporting) ───[Consumes]──────────► ALL MODULES
MOD-20 (Import/Export) [Consumes]────────► ALL MODULES
```

**⚠️ LEGEND: Solid arrows = Data_Flow (functional); Dashed arrows = Data_Consumption; Dotted = Cross_Cutting. NONE are technical activation prerequisites.**

---

## 6. Policy for Populating the Graph

When GAP-001 is resolved with direct Tryton `tryton.cfg depends` evidence, the following process shall apply:

### 6.1 Evidence Submission

1. **Source:** Tryton 8.2 (or approved version) official module `tryton.cfg` files
2. **Format:** For each Erasyntech MOD-ID, identify corresponding Tryton module(s) and extract `depends` lines
3. **Mapping:** Document MOD-ID → Tryton module name mapping (many-to-one or one-to-many possible)
4. **Validation:** Independent verification of each `depends` claim

### 6.2 Graph Construction Rules

| Rule | Description |
|------|-------------|
| **Node** | Each Erasyntech MOD-ID (01–20) |
| **Edge** | Directed: MOD-A → MOD-B means MOD-A must activate before MOD-B |
| **Edge Label** | Tryton module name(s) providing the dependency |
| **Evidence Tag** | Each edge tagged with `tryton.cfg` file path and line |
| **Version Tag** | Tryton series (e.g., 8.2) for which evidence is valid |
| **MOD-18 Exception** | No outgoing activation edges (V12 confirmed not prerequisite) |
| **MOD-20 Exception** | No incoming/outgoing activation edges (V13: direction Unknown) |

### 6.3 Graph Validation Checks

Before graph is considered authoritative:
- [ ] All edges have direct `tryton.cfg` evidence
- [ ] No inferred/derived edges
- [ ] MOD-18 has no outgoing activation edges
- [ ] MOD-20 has no activation edges (direction Unknown)
- [ ] Healthcare modules (RESEARCH_ONLY) excluded or flagged
- [ ] MOD-09 excluded (Unresolved)
- [ ] Version compatibility verified (OQ-007)

---

## 7. Industry-Specific Activation Dependencies

Task 4.2 §8.3 documents 10 Hybrid_Foundation_Mappings. These map Tryton foundation modules to custom SaaS extensions per industry.

| Mapping | Industry | Tryton Foundation | Custom SaaS Extension | Activation Dependency |
|---------|----------|-------------------|----------------------|----------------------|
| Row 7 | Manufacturing | `production` | RMG Style/Color/LC/Compliance | Not_Applicable (Hybrid) |
| Row 8 | Manufacturing | `stock` | Multi-warehouse detail | Not_Applicable (Hybrid) |
| Row 9 | Manufacturing | `account` | Std/Actual Costing | Not_Applicable (Hybrid) |
| Row 10 | Education | `party` | SIS/Student Management | Not_Applicable (Hybrid) |
| Row 11 | Retail | `sale` | POS/Barcode/Real-Time | Not_Applicable (Hybrid) |
| Row 12 | Retail | `stock` | Multi-store/Replenishment | Not_Applicable (Hybrid) |
| Row 13 | NGO | `account` | Fund Accounting/Grant Lifecycle | Not_Applicable (Hybrid) |
| Row 14 | Healthcare | `party` | Patient Admin/EMR | Not_Applicable (Hybrid) — **RESEARCH_ONLY** |
| Row 15 | Services | `project` | Project Billing/Time/Expense | Not_Applicable (Hybrid) |
| Row 16 | General | Common Core | None | Not_Applicable (Hybrid) |

**Key:** `technical_activation_dependency = Not_Applicable` — these are conceptual mappings, not Tryton `depends` declarations.

---

## 8. Known Gaps Blocking Graph Completion

| Gap | Description | Impact |
|-----|-------------|--------|
| **GAP-001 [Task 4.3]** | No pair-level `tryton.cfg depends` evidence | **Complete block** — no edges can be validated |
| **GAP-009 [Task 4.3]** | `stock_account` module existence unverified | Blocks MOD-04 → MOD-01 accounting integration edge |
| **OQ-007** | Tryton version not selected | Module availability/depends may vary by version |
| **Task 4.1 §7** | MOD-ID → Tryton module mapping incomplete | Many MOD-IDs map to multiple or no Tryton modules |
| **Healthcare RESEARCH_ONLY** | 6 records blocked | Healthcare subgraph cannot be built |
| **MOD-09 Unresolved** | Payroll status unknown | Payroll subgraph cannot be built |

---

## 9. Traceability

| Graph Element | Source | Status |
|---------------|--------|--------|
| GAP-001 evidence gap | Task 4.3 Closure Record §10, V7 | VERIFIED |
| 52 Unknown technical activation | Task 4.3 Matrix | VERIFIED |
| 0 Yes claims | Task 4.3 Matrix, V7 | VERIFIED |
| MOD-18 not prerequisite | Task 4.3 V12 | VERIFIED |
| MOD-20 direction Unknown | Task 4.3 V13 | VERIFIED |
| Functional ≠ technical | Task 4.3 V7, Step 1 Reconciliation FIND-009 | VERIFIED |
| Hybrid mappings Not_Applicable | Task 4.2 §8.3, Task 4.3 Matrix | VERIFIED |
| Healthcare RESEARCH_ONLY | Task 4.2 §6.5, Task 4.3 V10 | VERIFIED |
| MOD-09 blocked | Task 4.1 MOD-09 | VERIFIED |

---

## 10. Compliance and Restrictions

- ✅ No activation dependency graph invented (GAP-001 explicitly documented)
- ✅ Functional dependencies explicitly labeled as NOT technical activation prerequisites
- ✅ No Tryton `depends` pairs invented
- ✅ Healthcare RESEARCH_ONLY preserved
- ✅ MOD-09 blocked
- ✅ GAP identifiers namespaced per task
- ✅ No implementation code, SQL, or migrations
- ✅ Phase 4 planning scope only
- ✅ Policy defined for future evidence-based population

---

**End of Document**  
*This is a planning artifact documenting an evidence gap. No activation dependency graph exists in current evidence. Future Task 4.4 Step 3 or later may populate this graph when GAP-001 is resolved with direct Tryton `tryton.cfg` evidence.*