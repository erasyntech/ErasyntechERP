# MOD-ID Dependency View
## Erasyntech ERP — Task 4.4 Step 3

**Document Status:** ACTIVE — Step 3 Deliverable  
**Date:** 2026-12-03  
**Phase:** 4 — Module Planning  
**Task:** 4.4 Step 3 — Phase C.2  

> ## ⛔ SUPERSEDED IDENTITY NOTICE (2026-12-04)
>
> **This document's MOD-ID labels predate the canonical catalog.** Nine of the
> twenty MOD-IDs were recorded against a different capability set in Task 4.4
> and were corrected on 2026-12-04.
>
> - **Canonical identity source:** `COMMON-ERP-MODULE-CATALOG-AND-CLASSIFICATION.md` (Task 4.1, §6.1)
> - **Corrected mapping:** `MOD-ID-TRYTON-MAPPING.md` (rev. 2026-12-04)
> - **Read this document for its Tryton-module evidence, not for MOD-ID lookups.**
>
> Superseded MOD-IDs in this document: **MOD-05, MOD-07, MOD-08, MOD-10,
> MOD-16, MOD-17, MOD-18, MOD-19, MOD-20**. Every edge, no-mapping entry and
> summary count in §3–§7 that names one of them refers to the old capability.
> Specific hazards:
>
> | This document says | Canonical reality |
> |--------------------|-------------------|
> | MOD-05 = Human Resources, no mapping, Custom SaaS | MOD-05 = **Product & Service Management**, `product` (EVD-009) |
> | MOD-07 = Product & Service, `product` edges | MOD-07 = **Human Resources**, no native module |
> | MOD-08 = Supplier & Vendor, `purchase`/`party` edges | MOD-08 = **Employee Attendance & Leave**; supplier scope sits in MOD-03 |
> | MOD-10 = Point of Sale, no mapping | MOD-10 = **Asset Management**, `account_asset` (EVD-018) |
> | MOD-16 = Asset Management, `account_asset` edge | MOD-16 = **Reporting & Analytics**, no dedicated module |
> | MOD-17 = Fleet, MOD-18 = Helpdesk, MOD-19 = Contract, MOD-20 = BI | Notifications / User-Role-Permission / Workflow / Import-Export respectively |
>
> **No edge in this document is approved.** Edge re-derivation is deferred;
> **GAP-001 remains OPEN**. Capabilities that exist only under the superseded
> numbering (POS, Fleet, Helpdesk, Contract, Business Intelligence, standalone
> Supplier & Vendor) have no canonical MOD-ID and are retired from ID lookup.
> Only the Healthcare Common Core reference in §5 has been corrected here
> (MOD-16 → MOD-18, per `INDUSTRY-PACKAGE-DEFINITIONS.md` §3.5).

---

## 1. Purpose

This document provides the **Erasyntech MOD-ID Dependency View** — a derived perspective from the Tryton Technical Module-Level Graph (ACTIVATION-DEPENDENCY-GRAPH-V2.md). It preserves many-to-many ambiguities and mapping uncertainties without fabricating edges. Per MR-02, this is a separate deliverable from the technical graph.

**Key Principle:** Edges in this view are only created where underlying Tier 1 technical evidence exists. Where evidence is absent, ambiguous, or uncertain, the view explicitly documents the derivation status.

---

## 2. Graph Direction Convention

Same as the technical graph: **dependent → prerequisite** (MR-01). This convention applies to all graph descriptions, tables, schemas, and validation rules (AC-07).

---

## 3. MOD-ID Dependency Table

| MOD-ID | Dependent MOD-ID | Prerequisite MOD-ID | Underlying Tryton Module(s) | Derivation Status | Confidence | Notes |
|--------|------------------|---------------------|-----------------------------|-------------------|------------|-------|
| MOD-01 | — | — | `account` (core) | **Derived** | **Verified** | No incoming dependencies; core accounting module |
| MOD-02 | MOD-01 | — | `sale`, `party` (core) | **Derived** | **Inferred** | CRM pipeline = Custom SaaS; only basic sale+party confirmed |
| MOD-02 | MOD-06 | — | `sale`, `party` (core) | **Derived** | **Inferred** | Overlapping CRM/sale coverage |
| MOD-03 | MOD-01 | — | `account` (core) | **Derived** | **Verified** | Procurement core; overlaps with MOD-03 business scope |
| MOD-03 | MOD-08 | — | `purchase`, `party` (core) | **Derived** | **Verified** | Shared technical modules; distinct business scope |
| MOD-03 | MOD-04 | — | `stock` (core) | **Derived** | **Verified** | Stock/core inventory linkage |
| MOD-04 | MOD-01 | — | `account` (core) | **Derived** | **Verified** | Accounting core linkage |
| MOD-04 | MOD-03 | — | `stock` (core) | **Derived** | **Verified** | Reciprocal inventory linkage |
| MOD-04 | MOD-08 | — | `purchase` (core) | **Derived** | **Verified** | Purchase core linkage |
| MOD-05 | — | — | N/A | **No Mapping** | **Custom SaaS** | Entirely Custom SaaS; no Tryton native equivalent |
| MOD-06 | MOD-02 | — | `sale`, `party` (core) | **Derived** | **Inferred** | CRM is extension of sales pipeline |
| MOD-06 | MOD-01 | — | `account` (core) | **Derived** | **Inferred** | Basic accounting for CRM |
| MOD-07 | MOD-01 | — | `product` (core) | **Derived** | **Inferred** | Product core linkage |
| MOD-06 | — | — | `sale`, `party` (core) | **Derived** | **Inferred** | CRM pipeline confirmed via sale+party only |
| MOD-07 | MOD-01 | — | `product` (core) | **Derived** | **Inferred** | Product management core linkage |
| MOD-07 | MOD-01 | → | `product` (core) | **Derived** | **Inferred** | Product management |
| MOD-08 | MOD-03 | — | `purchase`, `party` (core) | **Derived** | **Verified** | Shared technical modules |
| MOD-08 | MOD-01 | — | `account` (core) | **Derived** | **Verified** | Accounting for purchasing |
| MOD-09 | — | — | N/A | **BLOCKED** | **Blocked** | MOD-09 Payroll — explicitly excluded |
| MOD-10 | — | — | N/A | **No Mapping** | **Custom SaaS** | Entirely Custom SaaS; no Tryton native |
| MOD-11 | MOD-01 | — | `project` (core) | **Derived** | **Inferred** | Project core linkage |
| MOD-11 | MOD-12 | — | `timesheet` (core) | **Derived** | **Inferred** | Timesheet is extension of project |
| MOD-11 | MOD-06 | — | `sale`, `party` (core) | **Derived** | **Inferred** | CRM/sale overlap |
| MOD-12 | MOD-11 | — | `timesheet` (core) | **Derived** | **Inferred** | Timesheet is extension of project |
| MOD-12 | MOD-01 | — | `account` (core) | **Derived** | **Inferred** | Accounting for timesheet |
| MOD-13 | MOD-01 | — | `production` (core) | **Derived** | **Verified (basic)** | Basic BOM/orders confirmed; advanced = Custom SaaS |
| MOD-13 | MOD-06 | — | `sale` (core) | **Derived** | **Inferred** | CRM/manufacturing overlap |
| MOD-14 | — | — | N/A | **No Mapping** | **Custom SaaS** | Entirely Custom SaaS |
| MOD-15 | — | — | N/A | **No Mapping** | **Unverified** | Basic `ir.attachment` only; full DMS = Custom SaaS |
| MOD-16 | MOD-01 | — | `account_asset` (addon) | **Derived** | **Verified** | Addon-based; depreciation = core |
| MOD-17 | — | — | N/A | **No Mapping** | **Custom SaaS** | Entirely Custom SaaS |
| MOD-17 | MOD-01 | → | `account` (core) | **Derived** | **Inferred** | Accounting for fleet |
| MOD-18 | — | — | N/A | **No Mapping** | **Custom SaaS** | Entirely Custom SaaS |
| MOD-18 | MOD-01 | → | `account` (core) | **Derived** | **Inferred** | Accounting for helpdesk |
| MOD-19 | — | — | N/A | **No Mapping** | **Custom SaaS** | Entirely Custom SaaS |
| MOD-19 | MOD-01 | → | `account` (core) | **Derived** | **Inferred** | Accounting for contracts |
| MOD-20 | — | — | N/A | **No Mapping** | **Custom SaaS** | Entirely Custom SaaS |

**Total Table Rows:** 37 (covering all 20 MOD-IDs with their dependency relationships)

---

## 4. Derivation Status Definitions (per MR-02)

| Status | Meaning |
|--------|---------|
| **Derived** | Edge exists in underlying technical graph; MOD-ID mapping confirms linkage |
| **Ambiguous** | Multiple possible Tryton modules or unclear mapping; not a single confirmed edge |
| **Not Derivable** | No underlying technical evidence; edge cannot be created in MOD-ID view |

---

## 5. Key: BLOCKED / RESEARCH_ONLY / No Mapping

| MOD-ID | Status | Reason |
|--------|--------|--------|
| MOD-09 | **BLOCKED** | Explicitly excluded per Task 4.1 classification and specification §9.2 |
| MOD-10 | **No Mapping** | Entirely Custom SaaS; no Tryton 8.2.4 native module |
| MOD-14 | **No Mapping** | Entirely Custom SaaS; no Tryton 8.2.4 native module |
| MOD-15 | **No Mapping / Unverified** | Basic `ir.attachment` (core) only; full DMS = Custom SaaS |
| MOD-17 | **No Mapping** | Entirely Custom SaaS; no Tryton 8.2.4 native module |
| MOD-18 | **No Mapping** | Entirely Custom SaaS; no Tryton 8.2.4 native module |
| MOD-19 | **No Mapping** | Entirely Custom SaaS; no Tryton 8.2.4 native module |
| MOD-20 | **No Mapping** | Entirely Custom SaaS; no Tryton 8.2.4 native module |

**Healthcare-specific note (per F-04):** Healthcare industry capabilities are not in this view. Common Core modules used by Healthcare (MOD-01, MOD-04, MOD-11, MOD-18) follow normal evidence rules. *(Corrected 2026-12-04: this list previously named MOD-16, which was Asset Management under the superseded numbering; canonical MOD-16 is Reporting & Analytics. Source: `INDUSTRY-PACKAGE-DEFINITIONS.md` §3.5.)*

---

## 6. MOD-ID Dependency Summary by Cardinality

| Cardinality | MOD-IDs | Description |
|-------------|---------|-------------|
| **1:many** (one MOD-ID → multiple dependency MOD-IDs) | MOD-01 (→ MOD-02, 03, 04, 06, 07, 08), MOD-03 (→ MOD-04, 08), MOD-06 (→ MOD-02, 01), MOD-07 (→ MOD-01), MOD-08 (→ MOD-03, 01), MOD-11 (→ MOD-01, 06, 12), MOD-12 (→ MOD-01, 11), MOD-13 (→ MOD-01, 06), MOD-16 (→ MOD-01) | One MOD-ID's capability depends on capabilities of other MOD-IDs |
| **many:1** (multiple MOD-IDs → same dependency MOD-ID) | MOD-03/MOD-08 (→ `purchase`, `party`), MOD-11/MOD-12 (→ `timesheet`, `project`), MOD-13/MOD-17 (→ `account`), MOD-11/MOD-12 (→ `timesheet`, `project`) | Multiple MOD-IDs share the same Tryton module dependency |
| **no mapping** | MOD-05, MOD-10, MOD-14, MOD-15, MOD-17, MOD-18, MOD-19, MOD-20 | No Tryton native equivalent; Custom SaaS responsibility |
| **excluded** | MOD-09 | Explicitly BLOCKED per Task 4.1 |

---

## 6. Dependency Chain Examples

### 6.1 Chain: MOD-03 → MOD-04 → MOD-01

1. **MOD-03** (Purchase & Procurement) depends on `stock` (Tryton core) and `purchase` (Tryton core)
2. **MOD-04** (Inventory & Stock) depends on `stock` (Tryton core) and `company` (Tryton core) and `party` (Tryton core)
3. **MOD-01** (Financial Accounting) depends on `account` (Tryton core) and `company` (Tryton core) and `party` (Tryton core)

**Path:** MOD-03 → `stock` → MOD-04 → `company` → MOD-01

**Evidence:** All three edges have Tier 1 confirmation from Tryton 8.2.4 `tryton.cfg` (EVD-012, EVD-004, EVD-001).

### 6.2 Chain: MOD-11 → MOD-12 → Timesheet

1. **MOD-11** (Project & Task Management) depends on `project` (Tryton core) and `timesheet` (Tryton core)
2. **MOD-12** (Timesheet Management) depends on `timesheet` (Tryton core) and `project` (Tryton core)

**Path:** MOD-11 → `timesheet` → MOD-12

**Evidence:** Both edges have Tier 1 confirmation from Tryton 8.2.4 `tryton.cfg` (EVD-011, EVD-016).

### 6.3 MOD-09: Excluded from All Chains

MOD-09 (Payroll) has **no edges** in any graph — excluded per specification §9.2, §9.1.

---

## 7. Unknown and Unverified Dependencies

| MOD-ID | Dependency | Status | Reason |
|--------|------------|--------|--------|
| MOD-05 | Any | **Not Derivable** | Entirely Custom SaaS; no Tryton native |
| MOD-10 | Any | **Not Derivable** | Entirely Custom SaaS; no Tryton native |
| MOD-14 | Any | **Not Derivable** | Entirely Custom SaaS; no Tryton native |
| MOD-15 | Any | **Ambiguous** | Basic `ir.attachment` (core) only; full DMS = Custom SaaS |
| MOD-17 | Any | **Not Derivable** | Entirely Custom SaaS |
| MOD-18 | Any | **Not Derivable** | Entirely Custom SaaS |
| MOD-19 | Any | **Not Derivable** | Entirely Custom SaaS |
| MOD-20 | Any | **Not Derivable** | Entirely Custom SaaS |

**For all UNKNOWN/UNVERIFIED dependencies:** No edge is created in either the technical graph or the MOD-ID view. The dependency status is explicitly documented.

---

## 8. Comparison: Technical Graph vs. MOD-ID View

| Aspect | Technical Graph (ACTIVATION-DEPENDENCY-GRAPH-V2.md) | MOD-ID View (this document) |
|--------|---------------------------------------------------|----------------------------|
| **Nodes** | Tryton 8.2.4 technical modules | Erasyntech MOD-IDs (01–20) |
| **Edges** | Tier 1 confirmed `depends` declarations | Derived + ambiguity markers |
| **Unknown** | No edge created | Explicitly marked Ambiguous/Not Derivable |
| **no mapping** | Not in graph | Explicitly listed with reason |
| **MOD-09 / Healthcare** | Excluded from graph | Explicitly BLOCKED / RESEARCH_ONLY |
| **Goal** | Technical activation prerequisite order | MOD-ID perspective with ambiguity preservation |

---

## 8. Validation Consistency (AC-08)

Per acceptance criterion AC-08: The technical graph and MOD-ID view are **distinct deliverables** that are verified separately. AC-08 confirms:

- Both documents exist in `planning/module-planning/`
- They use different node sets (technical modules vs. MOD-IDs)
- Edges in the MOD-ID view are always traceable to underlying Tier 1 evidence in the technical graph
- No edge in the MOD-ID view exists without Tier 1 evidence in the technical graph
- Ambiguities in the MOD-ID view are explicitly documented with derivation status
- The five criterion statuses apply independently to each deliverable

---

## 9. Next Steps

1. **Phase C.3:** Run all 14 validation checks (VALIDATION-CATALOGUE.md)
2. **Phase D:** Verify AC-01 through AC-13
3. **Phase E:** Create closure record (TASK-4.4-STEP3-CLOSURE-RECORD.md)

---

**End of MOD-ID Dependency View**