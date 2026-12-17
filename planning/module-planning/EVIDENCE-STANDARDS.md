# Evidence Standards Document
## Erasyntech ERP — Task 4.4 Step 3 Module Activation Dependency Research

**Document Status:** ACTIVE — Step 3 Deliverable  
**Date:** 2026-12-03  
**Phase:** 4 — Module Planning  
**Task:** 4.4 Step 3 — Phase A.1  

---

## 1. Purpose

This document defines the evidence standards for Task 4.4 Step 3 dependency evidence research. It establishes what constitutes authoritative evidence for technical activation dependencies between Tryton modules, and by extension, between Erasyntech MOD-IDs.

These standards are derived from the approved specification (TASK-4.4-STEP3-SPECIFICATION-PROPOSAL.md) and incorporate corrections CR-02 and F-02.

---

## 2. Evidence Tier Hierarchy

### 2.1 Tier 1: Primary Authoritative Evidence (Required for Confirmed Edge)

**Definition:** Direct, exact-version `tryton.cfg` `depends` declaration from the approved Tryton version source.

**Criteria:**
- Must be from the exact approved version (Tryton 8.2.4 — provisional research baseline)
- Must be a verbatim `depends = ...` declaration from an official module's `tryton.cfg` file
- Must identify exact source: module name, file path, line number, Git tag/commit

**Acceptable For:** ✅ **YES — Required** to confirm a technical activation dependency edge

**Example:**
```
depends = account, stock, sale
```
From: `sale_stock/tryton.cfg` at Tryton 8.2.4 (tag `8.2.4`, commit SHA)

---

### 2.2 Tier 2: Corroborating Evidence (Supporting Only)

**Definition:** Official Tryton documentation referencing module dependencies.

**Criteria:**
- Must be from `docs.tryton.org` for the approved version (8.2.x)
- Must explicitly state module dependency relationships
- Cannot replace Tier 1 evidence

**Acceptable For:** ❌ **NO** — Cannot independently establish a confirmed activation edge

**Example:**
> "Module `sale_stock` requires `stock` and `account` modules to be installed."
> Source: docs.tryton.org/8.2/modules/sale_stock.html

---

### 2.3 Tier 3: Supporting Source-Code Inspection (Verifying Only)

**Definition:** Source-code inspection that verifies Tier 1 evidence but cannot replace it.

**Criteria:**
- Must be from the approved version's Git repository at exact tag/commit
- Can confirm module structure matches `tryton.cfg` declarations
- Can verify `__init__.py` registers models declared in `tryton.cfg`
- Cannot independently establish a confirmed edge

**Acceptable For:** ❌ **NO** — Verifies Tier 1 but cannot replace it

**Example:**
Confirming that `sale_stock/__init__.py` imports and registers models from `account` and `stock` modules, consistent with its `tryton.cfg depends` declaration.

---

### 2.4 Tier 4: Functional Dependency Cross-Reference (Reference Only)

**Definition:** Task 4.3 Data_Flow / functional dependency relationships.

**Criteria:**
- Derived from business process analysis, not technical module configuration
- Explicitly excluded from technical activation graph construction

**Acceptable For:** ❌ **NO** — Explicitly excluded from technical activation graph

**Example:**
REL-001: Producer (sale) → Consumer (account) data flow for invoice creation.

---

### 2.5 Tier 5: Inferred / Derived Relationships (Reference Only)

**Definition:** Logical derivations from business process, naming conventions, or architectural assumptions.

**Criteria:**
- Not based on any authoritative source
- Explicitly excluded from technical activation graph

**Acceptable For:** ❌ **NO** — Explicitly excluded

**Example:**
"Module `project` likely depends on `timesheet` because they are often used together."

---

## 3. Key Rules (from CR-02, F-02)

| Rule | Statement |
|------|-----------|
| **R1** | A **confirmed technical activation dependency edge** MUST have **Tier 1 evidence** (direct, version-specific `tryton.cfg depends` declaration). |
| **R2** | Tier 2 and Tier 3 are **supporting/corroborating only**. They cannot independently establish a confirmed edge. |
| **R3** | If Tier 1 evidence is unavailable, the relationship is classified as **Unknown/Unverified** — no edge is created in the confirmed graph. |
| **R4** | **Absence of evidence must not be treated as proof of no dependency** — Unknown ≠ False. |
| **R5** | Tier 2/3 evidence must be explicitly labeled as such and never promoted to Tier 1 status. |

---

## 4. Evidence Recording Requirements

For each collected evidence item, record:

| Field | Requirement |
|-------|-------------|
| **Evidence ID** | Unique identifier (e.g., EVD-001) |
| **Tryton Module** | Official module name (e.g., `sale_stock`) |
| **Evidence Tier** | 1, 2, or 3 |
| **Source** | File path, line number, URL, or Git reference |
| **Version Provenance** | Tryton 8.2.4, Git tag `8.2.4`, commit SHA |
| **Depends Declaration** | Verbatim `depends = ...` content (Tier 1) or description (Tier 2/3) |
| **Prerequisites Declared** | List of module names declared as dependencies |
| **Collected By** | Researcher / tool identifier |
| **Date Collected** | ISO 8601 date |
| **Verification Status** | Verified / Unverified / Contradicted |

---

## 5. Version Provenance Requirements

All evidence must be traceable to exact version:

- **Release:** Tryton 8.2.4
- **Git Tag:** `8.2.4` (or equivalent for the specific module repository)
- **Commit SHA:** Full commit hash where `tryton.cfg` was inspected
- **Repository:** Official Tryton module repository (tryton/tryton or tryton-modules/*)

If exact commit SHA cannot be established for a module, this limitation must be documented in the evidence log.

---

## 6. Distinction: Technical Activation vs. Functional Dependency

| Aspect | Technical Activation Dependency | Functional Dependency (Data_Flow) |
|--------|--------------------------------|-----------------------------------|
| **Source** | `tryton.cfg depends` | Business process analysis (Task 4.3) |
| **Evidence Tier** | Tier 1 required | Tier 4 (reference only) |
| **Graph** | Module-level technical graph | REL records in Task 4.3 matrix |
| **Purpose** | Module installation/activation order | Business capability integration |
| **MOD-ID Mapping** | Derived via mapping table | Direct in Task 4.3 |

---

## 7. Unknown/Unverified Classification

When Tier 1 evidence is unavailable for a module pair:

| Classification | Meaning |
|----------------|---------|
| **Unknown** | Module not yet searched; no evidence collected |
| **Unverified** | Module searched; no `tryton.cfg` found or no `depends` declaration found |
| **Contradicted** | Tier 1 evidence contradicts Tier 2/3 or other Tier 1 sources |

These classifications must be explicitly recorded in the evidence log and traceability matrix.

---

## 8. Change Control

This document may be updated during Step 3 execution if:
- New evidence types are encountered that require classification
- Provenance standards need clarification

All changes must be recorded with rationale and date in the Step 3 closure record.

---

**End of Evidence Standards Document**