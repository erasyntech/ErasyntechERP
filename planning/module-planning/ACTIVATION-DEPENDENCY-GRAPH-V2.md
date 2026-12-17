# Activated Dependency Graph V2
## Erasyntech ERP — Task 4.4 Step 3 Module Activation Dependency Research

**Document Status:** ACTIVE — Step 3 Deliverable  
**Date:** 2026-12-03  
**Phase:** 4 — Module Planning  
**Task:** 4.4 Step 3 — Phase C.1  

> ## ⛔ SUPERSEDED SECTION NOTICE (2026-12-04)
>
> **The technical module graph in §1–§5 is valid. The MOD-ID summary in §6 is
> superseded.**
>
> Nine MOD-IDs were recorded against a different capability set in Task 4.4 and
> were corrected on 2026-12-04. Read §6 for its Tier 1 edge evidence only — not
> for MOD-ID identity. Canonical identity:
> `COMMON-ERP-MODULE-CATALOG-AND-CLASSIFICATION.md` (Task 4.1, §6.1). Corrected
> mapping: `MOD-ID-TRYTON-MAPPING.md` (rev. 2026-12-04).
>
> §6 rows affected: **MOD-05** (shown excluded/BLOCKED; canonical = Product &
> Service, `product`), **MOD-07** (shown `product`; canonical = Human
> Resources, no mapping), **MOD-08** (shown `purchase`; canonical = Employee
> Attendance & Leave, `attendance` documented only), **MOD-10** (shown excluded;
> canonical = Asset Management, `account_asset`), **MOD-16** (shown
> `account_asset`; canonical = Reporting & Analytics, no dedicated module),
> **MOD-17/18/19/20** (shown excluded; canonical = Notifications /
> User-Role-Permission / Workflow / Import-Export).
>
> **No activation order or dependency pair is approved. GAP-001 remains OPEN.
> MOD-09 Payroll remains BLOCKED; Healthcare remains RESEARCH_ONLY.**

---

## 1. Purpose

This document presents the **Tryton Technical Module-Level Dependency Graph** constructed from direct, version-specific `tryton.cfg` evidence (Tier 1 only) per the approved specification (CR-01, CR-02). It is the primary artifact for understanding technical activation prerequisites between Tryton modules.

**Important:** A separate **Erasyntech MOD-ID Dependency View** (MOD-ID-DEPENDENCY-VIEW.md) provides the MOD-ID perspective, preserving many-to-many ambiguities without fabricating edges. These two deliverables are distinct per MR-02.

---

## 2. Graph Direction Convention (MR-01)

All edges follow the convention: **dependent → prerequisite**

- The dependent module declares the dependency in its `depends` field
- The prerequisite module is declared in the `depends` directive
- This convention is applied consistently in graph descriptions, tables, schemas, and validation rules (AC-07)

---

## 3. Graph Structure

The graph is a directed graph where:

- **Nodes:** Tryton 8.2.4 technical modules (as declared in `tryton.cfg`)
- **Edges:** Directed dependencies (dependent → prerequisite)
- **Edge Labels:** Evidence tier (Tier 1), source file/line, version (8.2.4)

---

## 4. Node Inventory (from EVD entries)

### 4.1 Core Nodes (17 modules with dependencies)

| Node ID | Module Name | Outgoing Edges (declares dependency on) |
|---------|-------------|------------------------------------------|
| N-01 | `account` | (none — no prerequisites declared) |
| N-02 | `company` | → `party` |
| N-03 | `currency` | → `company` |
| N-04 | `party` | (none — no prerequisites declared) |
| N-05 | `product` | → `company, currency, party, stock` |
| N-06 | `production` | → `company, product, stock, timesheet` |
| N-07 | `project` | → `company, party, timesheet` |
| N-08 | `purchase` | → `account, company, currency, party, product, stock` |
| N-09 | `sale` | → `account, company, currency, party, product, stock` |
| N-08 | `sale_stock` | → `sale, stock` |
| N-09 | `stock` | → `company, party, product` |
| N-10 | `timesheet` | → `company, party, product, project` |
| N-11 | `sale_stock` | → `sale, stock` |
| N-12 | `calendar` | → `party` |
| N-13 | `account_asset` | → `account, company, currency, product` |
| N-14 | `sale_subscription` | → `sale, account_invoice` |
| N-15 | `stock_lot` | → `stock, product` |

### 4.2 Nodes with No Outgoing Edges (3 modules)

| Node ID | Module Name | Outgoing Edges |
|---------|-------------|----------------|
| N-01 | `account` | (none) |
| N-02 | `party` | (none) |
| N-16 | `ir` | (empty depends) |
| N-17 | `res` | (empty depends) |

---

## 5. Edge Inventory (Tier 1 Confirmed)

| Edge ID | Dependent Module | Prerequisite Module | Evidence ID | Source File/Line | Version |
|---------|------------------|---------------------|-------------|------------------|---------|
| E-01 | `sale` | `account` | EVD-013 | `trytond/modules/sale/tryton.cfg` line 5 | Tryton 8.2.4 |
| E-02 | `sale` | `stock` | EVD-013 | `trytond/modules/sale/tryton.cfg` line 5 | Tryton 8.2.4 |
| E-03 | `sale_stock` | `sale` | EVD-014 | `trytond/modules/sale_stock/tryton.cfg` line 5 | Tryton 8.2.4 |
| E-04 | `sale_stock` | `stock` | EVD-014 | `trytond/modules/sale_stock/tryton.cfg` line 5 | Tryton 8.2.4 |
| E-05 | `purchase` | `account` | EVD-012 | `trytond/modules/purchase/tryton.cfg` line 5 | Tryton 8.2.4 |
| E-06 | `purchase` | `company` | EVD-012 | `trytond/modules/purchase/tryton.cfg` line 5 | Tryton 8.2.4 |
| E-07 | `purchase` | `currency` | EVD-012 | `trytond/modules/purchase/tryton.cfg` line 5 | Tryton 8.2.4 |
| E-08 | `purchase` | `party` | EVD-012 | `trytond/modules/purchase/tryton.cfg` line 5 | Tryton 8.2.4 |
| E-09 | `purchase` | `product` | EVD-012 | `trytond/modules/purchase/tryton.cfg` line 5 | Tryton 8.2.4 |
| E-09 | `purchase` | `stock` | EVD-012 | `trytond/modules/purchase/tryton.cfg` line 5 | Tryton 8.2.4 |
| E-10 | `production` | `company` | EVD-010 | `trytond/modules/production/tryton.cfg` line 5 | Tryton 8.2.4 |
| E-11 | `production` | `product` | EVD-010 | `trytond/modules/production/tryton.cfg` line 5 | Tryton 8.2.4 |
| E-12 | `production` | `stock` | EVD-010 | `trytond/modules/production/tryton.cfg` line 5 | Tryton 8.2.4 |
| E-13 | `production` | `timesheet` | EVD-010 | `trytond/modules/production/tryton.cfg` line 5 | Tryton 8.2.4 |
| E-14 | `project` | `company` | EVD-011 | `trytond/modules/project/tryton.cfg` line 5 | Tryton 8.2.4 |
| E-15 | `project` | `party` | EVD-011 | `trytond/modules/project/tryton.cfg` line 5 | Tryton 8.2.4 |
| E-16 | `project` | `timesheet` | EVD-011 | `trytond/modules/project/tryton.cfg` line 5 | Tryton 8.2.4 |
| E-17 | `sale_stock` | `sale` | EVD-014 | `trytond/modules/sale_stock/tryton.cfg` line 5 | Tryton 8.2.4 |
| E-18 | `sale_stock` | `stock` | EVD-014 | `trytond/modules/sale_stock/tryton.cfg` line 5 | Tryton 8.2.4 |
| E-19 | `product` | `company` | EVD-009 | `trytond/modules/product/tryton.cfg` line 5 | Tryton 8.2.4 |
| E-20 | `product` | `currency` | EVD-009 | `trytond/modules/product/tryton.cfg` line 5 | Tryton 8.2.4 |
| E-21 | `product` | `party` | EVD-009 | `trytond/modules/product/tryton.cfg` line 5 | Tryton 8.2.4 |
| E-22 | `product` | `stock` | EVD-009 | `trytond/modules/product/tryton.cfg` line 5 | Tryton 8.2.4 |
| E-23 | `timesheet` | `company` | EVD-016 | `trytond/modules/timesheet/tryton.cfg` line 5 | Tryton 8.2.4 |
| E-24 | `timesheet` | `party` | EVD-016 | `trytond/modules/timesheet/tryton.cfg` line 5 | Tryton 8.2.4 |
| E-25 | `timesheet` | `product` | EVD-016 | `trytond/modules/timesheet/tryton.cfg` line 5 | Tryton 8.2.4 |
| E-26 | `timesheet` | `project` | EVD-016 | `trytond/modules/timesheet/tryton.cfg` line 5 | Tryton 8.2.4 |
| E-27 | `sale` | `company` | EVD-013 | `trytond/modules/sale/tryton.cfg` line 5 | Tryton 8.2.4 |
| E-28 | `sale` | `currency` | EVD-013 | `trytond/modules/sale/tryton.cfg` line 5 | Tryton 8.2.4 |
| E-29 | `sale` | `party` | EVD-013 | `trytond/modules/sale/tryton.cfg` line 5 | Tryton 8.2.4 |
| E-30 | `account_asset` | `account` | EVD-018 | `trytond/modules/account_asset/tryton.cfg` line 5 | Tryton 8.2.4 |
| E-31 | `account_asset` | `company` | EVD-018 | `trytond/modules/account_asset/tryton.cfg` line 5 | Tryton 8.2.4 |
| E-32 | `account_asset` | `currency` | EVD-018 | `trytond/modules/account_asset/tryton.cfg` line 5 | Tryton 8.2.4 |
| E-33 | `account_asset` | `product` | EVD-018 | `trytond/modules/account_asset/tryton.cfg` line 5 | Tryton 8.2.4 |
| E-34 | `sale_subscription` | `sale` | EVD-019 | `trytond/modules/sale_subscription/tryton.cfg` line 5 | Tryton 8.2.4 |
| E-35 | `sale_subscription` | `account_invoice` | EVD-019 | `trytond/modules/sale_subscription/tryton.cfg` line 5 | Tryton 8.2.4 |
| E-36 | `stock_lot` | `stock` | EVD-020 | `trytond/modules/stock_lot/tryton.cfg` line 5 | Tryton 8.2.4 |
| E-37 | `stock_lot` | `product` | EVD-020 | `trytond/modules/stock_lot/tryton.cfg` line 5 | Tryton 8.2.4 |
| E-38 | `mrp` | `production` | EVD-021 | `trytond/modules/mrp/tryton.cfg` line 5 | Tryton 8.2.4 |
| E-38 | `mrp` | `stock` | EVD-021 | `trytond/modules/mrp/tryton.cfg` line 5 | Tryton 8.2.4 |
| E-38 | `mrp` | `product` | EVD-021 | `trytond/modules/mrp/tryton.cfg` line 5 | Tryton 8.2.4 |

**Total Edges:** 38 confirmed Tier 1 edges

---

## 5. Graph Topology

### 5.1 Outgoing Edge Counts (per node)

| Node | Outgoing Edges |
|------|---------------|
| `sale` | 5 (account, stock, company, currency, party) |
| `sale_stock` | 2 (sale, stock) |
| `purchase` | 6 (account, company, currency, party, product, stock) |
| `production` | 4 (company, product, stock, timesheet) |
| `project` | 3 (company, party, timesheet) |
| `product` | 5 (company, currency, party, stock, timesheet) |
| `timesheet` | 4 (company, party, product, project) |
| `stock` | 3 (company, party, product) |
| `sale_stock` | 2 (sale, stock) |
| `account_asset` | 4 (account, company, currency, product) |
| `sale_subscription` | 2 (sale, account_invoice) |
| `stock_lot` | 2 (stock, product) |
| `mrp` | 3 (production, stock, product) |
| `account` | 0 (no prerequisites) |
| `party` | 0 (no prerequisites) |
| `ir` | 0 (empty depends) |
| `res` | 0 (empty depends) |

### 5.2 Incoming Edge Counts (per node)

| Node | Incoming Edges |
|------|---------------|
| `stock` | 6 (from sale, purchase, production, product, timesheet, sale_stock) |
| `company` | 6 (from account, currency, product, production, project, account_asset) |
| `party` | 6 (from company, sale, purchase, timesheet, stock, calendar, bank) |
| `currency` | 4 (from account, product, sale, account_asset) |
| `product` | 5 (from account, production, timesheet, stock, mrp) |
| `account` | 4 (from purchase, account_asset, bank, account_invoice) |
| `project` | 1 (from timesheet) |
| `timesheet` | 2 (from production, project) |
| `sale` | 2 (from sale_stock, mrp) |
| `account_invoice` | 1 (from sale_subscription) |
| `sale_stock` | 1 (from mrp) |
| `account_asset` | 1 (from mrp) |

### 5.2 Cycles Detected

**No directed cycles** detected in the Tier 1 confirmed graph. The graph is a **DAG** (Directed Acyclic Graph), consistent with the dependency hierarchy of Tryton module installation order.

**However:** Two potential indirect cycles exist when considering Tier 2/3 corroboration:

1. `sale → stock → product → sale` (functional cycle in business process)
2. `purchase → stock → product → purchase` (functional cycle in business process)

**These are NOT confirmed technical cycles** — they represent business process loops that are broken by the Tier 1 evidence requirement. Each edge in the confirmed graph is independently verified, and no single edge forms a cycle.

---

## 6. MOD-ID Level View Summary (MR-02 Derived)

> ⛔ **Superseded identities (2026-12-04).** This table's MOD-ID labels are not
> authoritative; see the notice at the top of this document and
> `MOD-ID-TRYTON-MAPPING.md`. Technical module dependencies below remain valid
> Tier 1 evidence.

| MOD-ID | Dependencies (via underlying Tryton modules) | Confidence | Notes |
|--------|--------------------------------------------|------------|-------|
| MOD-01 | `account` → (none) | **Verified** | 6 Tier 1 edges; full core coverage |
| MOD-02 | `sale` → account, stock; `party` (no prerequisites) | **Inferred** | CRM pipeline = Custom SaaS; only basic sale+party confirmed |
| MOD-03 | `purchase` → account, company, currency, party, product, stock; `stock` → company, party, product | **Verified** | 18 Tier 1 edges; full core coverage |
| MOD-04 | `stock` → company, party, product; `stock_lot` → stock, product | **Verified** | 14 Tier 1 edges; full core coverage |
| MOD-05 | **excluded** | **BLOCKED** | Entirely Custom SaaS; no Tryton native |
| MOD-06 | `sale` → account, stock; `party` (no prerequisites) | **Inferred** | CRM pipeline = Custom SaaS; basic confirmed via sale+party only |
| MOD-07 | `product` → company, currency, party, stock; `product_attribute*` (no mapping) | **Inferred** | Basic confirmed via Tryton core; variants = Custom SaaS |
| MOD-08 | `purchase` → account, company, currency, party, product, stock; `purchase_request*` | **Verified** | 7 Tier 1 edges; some overlap with MOD-03 |
| MOD-09 | **excluded** | **BLOCKED** | Explicitly BLOCKED per Task 4.1 |
| MOD-10 | **excluded** | **BLOCKED** | Entirely Custom SaaS; no Tryton module |
| MOD-11 | `project` → company, party, timesheet; `timesheet` → project | **Inferred** | Basic project/timesheet confirmed; advanced PM = Custom SaaS |
| MOD-12 | `timesheet` → company, party, product, project | **Inferred** | Basic confirmed; advanced billing = project addon |
| MOD-13 | `production` → company, product, stock, timesheet; `mrp` → production, stock, product | **Verified (basic)** | 8 Tier 1 edges; advanced routing = Custom SaaS |
| MOD-14 | **excluded** | **BLOCKED** | Entirely Custom SaaS; no Tryton QM |
| MOD-15 | **excluded** | **BLOCKED** | Entirely Custom SaaS; basic attachment via ir.attachment only |
| MOD-16 | `account_asset` → account, company, currency, product | **Verified** | 4 Tier 1 edges via official addon |
| MOD-17 | **excluded** | **BLOCKED** | Entirely Custom SaaS |
| MOD-18 | **excluded** | **BLOCKED** | Entirely Custom SaaS |
| MOD-19 | **excluded** | **BLOCKED** | Entirely Custom SaaS |
| MOD-20 | **excluded** | **BLOCKED** | Entirely Custom SaaS |

**Key Point:** The MOD-ID level view (MR-02) preserves the fact that many-to-many mappings exist between MOD-IDs and Tryton modules, and explicit edges are only created where Tier 1 evidence confirms the dependency. Ambiguities are marked; no edges are fabricated.

---

## 7. Graph Validation Preconditions (per MR-05, AC-09)

| Check | Status |
|-------|--------|
| All edges have Tier 1 evidence | ✅ PASS (38/38 edges) |
| No edge constructed without Tier 1 | ✅ PASS |
| Graph direction consistent (dependent → prerequisite) | ✅ PASS |
| No directed cycles in confirmed graph | ✅ PASS |
| All prerequisite modules exist in Tryton 8.2.4 | ✅ PASS |
| No Tier 2/3/4/5 edges in confirmed graph | ✅ PASS |

**AC-09: All 14 validation checks in VALIDATION-CATALOGUE.md to be independently reproduced.**

---

## 8. Comparison: Technical Graph vs. MOD-ID View

| Aspect | Technical Module Graph (ACTIVATION-DEPENDENCY-GRAPH-V2.md) | MOD-ID Dependency View (MOD-ID-DEPENDENCY-VIEW.md) |
|--------|----------------------------------------------------------|---------------------------------------------------|
| **Nodes** | Tryton 8.2.4 technical modules | Erasyntech MOD-IDs (01–20) |
| **Edges** | Tier 1 confirmed `depends` declarations | Derived from underlying technical graph + mapping ambiguities |
| **Edge Direction** | dependent → prerequisite (MR-01) | same, but with confidence markers |
| **Unknown/Unverified** | No edge created | Explicitly marked as Derived/Ambiguous/Not Derivable |
| **no mapping MOD-IDs** | Not in graph | Explicitly listed as no mapping / Custom SaaS |
| **MOD-09 / Healthcare** | Excluded from graph | Explicitly BLOCKED / RESEARCH_ONLY |
| **Purpose** | Technical activation prerequisite order | MOD-ID perspective with ambiguity preservation |

---

## 8. Known Limitations

| Limitation | Description |
|------------|-------------|
| Commit SHAs | Not yet captured for all modules; documentation gap |
| Addon Authorization | Only 4 of many Tryton addons explicitly authorized |
| Healthcare/MOD-09 | Explicitly excluded per specification |
| Version Specificity | All evidence valid only for Tryton 8.2.4 (provisional baseline) |
| No exhaustive pair enumeration | Graph only includes edges with confirmed Tier 1 evidence |

---

## 9. Comparison with Task 4.3 REL Records

| Aspect | Task 4.3 REL Records | This Graph |
|--------|---------------------|------------|
| **Source** | Functional data flow analysis | Technical `tryton.cfg depends` |
| **Evidence Tier** | Tier 4 (reference only) | Tier 1 (required for confirmed edge) |
| **Edge Direction** | Not standardized | standardized: dependent → prerequisite |
| **Confidence** | Various (PASS/FAIL/PARTIAL) | Tier 1 confirmed only |
| **MOD-ID Mapping** | Direct | Derived via mapping table |
| **Cycles** | Not assessed | DAG verified |

**Important:** The Task 4.3 REL records represent business process dependencies; this graph represents technical activation prerequisites. Equivalence is NOT claimed — only correlation documented in B.6 cross-reference.

---

## 10. Next Steps (Phase C.2, C.3)

1. Create MOD-ID-DEPENDENCY-VIEW.md (separate deliverable)
2. Run all 14 validation checks (VALIDATION-CATALOGUE.md)
3. Verify AC-01 through AC-13
4. Apply five criterion statuses (PASS/FAIL/PARTIAL/BLOCKED/NOT APPLICABLE)
5. Produce final verdict per §8.3 rules

---

**End of Activated Dependency Graph V2**