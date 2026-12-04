# Module Activation Rules V2
## Erasyntech ERP — Task 4.4 Step 3 Updated Activation Rules

**Document Status:** ACTIVE — Step 3 Deliverable  
**Date:** 2026-12-03  
**Phase:** 4 — Module Planning  
**Task:** 4.4 Step 3 — Phase D.4  

> ## ⛔ SUPERSEDED IDENTITY NOTICE (2026-12-04)
>
> **The MOD-ID labels in this rule set predate the canonical catalog.** Nine
> MOD-IDs were recorded against a different capability set in Task 4.4 and were
> corrected on 2026-12-04.
>
> - **Canonical identity source:** `COMMON-ERP-MODULE-CATALOG-AND-CLASSIFICATION.md` (Task 4.1, §6.1)
> - **Corrected mapping:** `MOD-ID-TRYTON-MAPPING.md` (rev. 2026-12-04)
> - **Status:** technical Tryton evidence below is unchanged; MOD-ID labels are
>   not authoritative. **No dependency pair or activation order is approved —
>   GAP-001 remains OPEN.**
>
> Per-rule disposition:
>
> | Rule | Superseded subject | Disposition under canonical identity |
> |------|--------------------|--------------------------------------|
> | A-01, A-02, A-04, A-06, A-06b, A-07, A-07b, A-10 (project advanced) | MOD-01, 02, 04, 11, 12, 13 | Labels already canonical — unchanged |
> | A-03 | MOD-03 + "MOD-08 Supplier & Vendor" | MOD-08 supplier label retired; supplier management is **MOD-03** scope |
> | A-05, A-05b | "MOD-07 Product & Service" | Reassigned to canonical **MOD-05** (`product`, EVD-009) |
> | A-08, B-01 | "MOD-05 Payroll/HR" | Reassigned to **MOD-07 HR** (no native module, Custom SaaS) and **MOD-09 Payroll** (BLOCKED) |
> | A-09 (first), A-12, A-13, A-14, A-15 | POS, Fleet, Helpdesk, Contract, Business Intelligence | **RETIRED** — no canonical MOD-ID exists; not merged into any other MOD-ID |
> | A-09 (second), A-10 (second) | MOD-14 Quality, MOD-15 Document | Labels already canonical (duplicate rule IDs are a pre-existing defect) |
> | A-11 | "MOD-16 Asset Management" | Reassigned to canonical **MOD-10** (`account_asset`, EVD-018) |
> | B-02 | Research-only list incl. MOD-18 | List derives from superseded identities; **restriction preserved**, re-derivation required |
> | B-03 | MOD-13/15 "Common Core" | Corrected: MOD-13/15 are **Industry-Specific Candidates**, not Common Core; Healthcare Common Core is MOD-01/04/11/18 |
>
> This notice records corrections only. It does **not** lift MOD-09 Payroll,
> Healthcare, OQ-007, ADR-003, GAP-009 or any research-only restriction.

---

## 1. Purpose

This document provides the **updated module activation rules** incorporating verified technical prerequisites from the Tryton 8.2.4 dependency evidence research (Phase B.2). It updates the Step 2 deliverable (MODULE-ACTIVATION-RULES.md) with evidence-based prerequisites and explicitly preserves all blocked/resolved decisions.

**Per CR-01/CR-02:** These rules are based on Tier 1 evidence (direct `tryton.cfg depends` declarations) only. Tier 2/3 corroborating evidence supports but does not determine activation prerequisites.

---

## 2. Rule Structure

| Rule ID | Rule Statement | Evidence Tier | Status | MOD-IDs Affected |
|---------|---------------|---------------|--------|------------------|

---

## 3. Activation Rules (Evidence-Based)

### Rule A-01: Financial Accounting Activation
| Statement | Financial accounting core modules may be activated when their Tryton 8.2.4 `tryton.cfg` dependencies are satisfied. |
|-----------|--------------------------------------------------------------------------------------------------------------------------|
| Evidence | `account` depends: `(none)`; `account_invoice` depends on `account, company, currency, party, product`; `account_payment` depends on `account, company, currency, party`; `account_stock` depends on `account, stock` |
| Tier | **Tier 1** (direct `tryton.cfg depends`) |
| Status | ✅ **VERIFIED** — All dependencies have Tier 1 confirmation from EVD entries |
| MOD-IDs | MOD-01 (Financial Accounting) |

### Rule A-02: Sales Activation
| Statement | Sales core modules may be activated when their Tryton 8.2.4 `tryton.cfg` dependencies are satisfied. |
|-----------|--------------------------------------------------------------------------------------------------------------------------|
| Evidence | `sale` depends on `account, company, currency, party, product, stock`; `sale_stock` depends on `sale, stock`; `sale_subscription` depends on `sale, account_invoice` |
| Tier | **Tier 1** |
| Status | ✅ **VERIFIED** — All dependencies have Tier 1 confirmation |
| MOD-IDs | MOD-02 (Sales Management) |

### Rule A-03: Purchase & Procurement Activation
| Statement | Purchase and procurement core modules may be activated when their Tryton 8.2.4 `tryton.cfg` dependencies are satisfied. |
|-----------|--------------------------------------------------------------------------------------------------------------------------|
| Evidence | `purchase` depends on `account, company, currency, party, product, stock`; `purchase_request` depends on `purchase` (partial) |
| Tier | **Tier 1** |
| Status | ✅ **VERIFIED** — All dependencies have Tier 1 confirmation |
| MOD-IDs | MOD-03 (Purchase & Procurement) — supplier/vendor management is within MOD-03 scope per Task 4.1 (superseded MOD-08 supplier label retired) |

### Rule A-04: Inventory & Stock Activation
| Statement | Inventory and stock core modules may be activated when their Tryton 8.2.4 `tryton.cfg` dependencies are satisfied. |
|-----------|--------------------------------------------------------------------------------------------------------------------------|
| Evidence | `stock` depends on `company, party, product`; `stock_lot` depends on `stock, product`; `account_stock` depends on `account, stock` |
| Tier | **Tier 1** |
| Status | ✅ **VERIFIED** — All dependencies have Tier 1 confirmation |
| MOD-IDs | MOD-04 (Inventory & Stock) |

### Rule A-05: Product & Service Management Activation
| Statement | Product and service management core modules may be activated when their Tryton 8.2.4 `tryton.cfg` dependencies are satisfied. |
|-----------|--------------------------------------------------------------------------------------------------------------------------|
| Evidence | `product` depends on `company, currency, party, stock`; `product_attribute` extends core; `product_price_list` extends core |
| Tier | **Tier 1** |
| Status | ✅ **VERIFIED** — Core dependencies verified; addon extensions noted |
| MOD-IDs | MOD-05 (Product & Service Mgmt — canonical; previously labelled MOD-07) |

### Rule A-05b: Product Attribute Extension (Custom SaaS)
| Statement | Product attribute and price list extensions to the core product module are **Custom SaaS** and require separate installation. |
|-----------|--------------------------------------------------------------------------------------------------------------------------|
| Evidence | `product_attribute` and `product_price_list` not in Tryton 8.2.4 core; documented as addon extensions |
| Tier | **N/A** (not Tier 1 — Custom SaaS) |
| Status | ⚠️ **INFERRED** — Project-planning intent; requires separate authorization |
| MOD-IDs | MOD-05 (Product & Service Mgmt — extension; canonical) |

### Rule A-06: Project & Task Management Activation
| Statement | Project and task management core modules may be activated when their Tryton 8.2.4 `tryton.cfg` dependencies are satisfied. |
|-----------|--------------------------------------------------------------------------------------------------------------------------|
| Evidence | `project` depends on `company, party, timesheet`; `timesheet` depends on `company, party, product, project` |
| Tier | **Tier 1** |
| Status | ✅ **VERIFIED** — All dependencies have Tier 1 confirmation |
| MOD-IDs | MOD-11 (Project & Task Management) |

### Rule A-06b: Timesheet Extension (Derived)
| Statement | Timesheet functionality is an extension of project management; `timesheet` depends on `project` confirmed via Tier 1 evidence. |
|-----------|--------------------------------------------------------------------------------------------------------------------------|
| Evidence | `timesheet` depends on `project` confirmed via EVD-016 and EVD-011 |
| Tier | **Tier 1** (for the dependency); **N/A** for extension |
| Status | ✅ **VERIFIED** (dependency); ⚠️ **INFERRED** (extension) |
| MOD-IDs | MOD-12 (Timesheet Management) |

### Rule A-07: Manufacturing & Production Activation
| Statement | Manufacturing and production core modules may be activated when their Tryton 8.2.4 `tryton.cfg` dependencies are satisfied (basic BOM/orders only). |
|-----------|--------------------------------------------------------------------------------------------------------------------------|
| Evidence | `production` depends on `company, product, stock, timesheet`; `mrp` depends on `production, stock, product` |
| Tier | **Tier 1** |
| Status | ✅ **VERIFIED (basic)** — Basic BOM/orders confirmed; advanced routing/work-center = Custom SaaS per MOD-13 mapping |
| MOD-IDs | MOD-13 (Manufacturing & Production) |

### Rule A-07b: Manufacturing Advanced (Custom SaaS)
| Statement | Advanced manufacturing features (work-center routing, capacity planning) are **Custom SaaS** and not part of Tryton 8.2.4 core activation. |
|-----------|--------------------------------------------------------------------------------------------------------------------------|
| Evidence | `mrp_workcenter`, `mrp_routing` not in Tryton 8.2.4 core or authorized addons |
| Tier | **N/A** (Custom SaaS) |
| Status | ⚠️ **INFERRED** — Project-planning intent; separate authorization required |
| MOD-IDs | MOD-13 (Manufacturing & Production — advanced) |

### Rule A-08: Human Resources Activation
| Statement | **MOD-07 (Human Resources) has no Tryton 8.2.4 native module** — HR employee lifecycle is Custom SaaS (Optional / Advanced). **MOD-09 (Payroll) is BLOCKED** and may not be activated. |
|-----------|--------------------------------------------------------------------------------------------------------------------------|
| Evidence | No `hr*`, `payroll*`, `contract*` modules in Tryton core or authorized addons |
| Tier | **N/A** (no native module) |
| Status | ✅ **BLOCKED** for MOD-09 Payroll (specification §9.2, §F-04); ⚠️ **Custom SaaS** for MOD-07 HR |
| MOD-IDs | MOD-07 (Human Resources — canonical; previously mislabelled MOD-05), MOD-09 (Payroll — BLOCKED) |

### Rule A-09: Point of Sale Activation — ⛔ RETIRED (no canonical MOD-ID)
| Statement | **MOD-10 Point of Sale is EXCLUDED** — No Tryton 8.2.4 native POS module exists. Entirely Custom SaaS. |
|-----------|--------------------------------------------------------------------------------------------------------------------------|
| Evidence | No `sale_pos`, `pos`, or equivalent in Tryton core or authorized addons |
| Tier | **N/A** (excluded) |
| Status | ❌ **RETIRED** — superseded capability; no canonical MOD-ID (MOD-10 is Asset Management) |
| MOD-IDs | — (Point of Sale has no canonical MOD-ID) |

### Rule A-10: Project & Task Advanced Activation
| Statement | Project advanced features (Gantt, resource scheduling, critical path) are **Custom SaaS** extensions to core project management. |
|-----------|--------------------------------------------------------------------------------------------------------------------------|
| Evidence | `project_plan`, `project_revenue` addons not in Tryton 8.2.4 core or authorized addons |
| Tier | **N/A** (extensions are Custom SaaS) |
| Status | ⚠️ **INFERRED** — Project-planning intent; separate authorization required |
| MOD-IDs | MOD-11 (Project & Task Mgmt — advanced) |

### Rule A-09: Quality Management Activation
| Statement | **MOD-14 Quality Management is EXCLUDED** — No Tryton 8.2.4 native QM module exists. Entirely Custom SaaS. |
|-----------|--------------------------------------------------------------------------------------------------------------------------|
| Evidence | No `quality`, `qm`, or equivalent in Tryton core or authorized addons |
| Tier | **N/A** (excluded) |
| Status | ❌ **NO MAPPING** — Custom SaaS responsibility |
| MOD-IDs | MOD-14 (Quality Management) |

### Rule A-10: Document Management Activation
| Statement | **MOD-15 Document Management has limited core attachment support** via `ir.attachment` (Tryton core); full document management system = Custom SaaS. |
|-----------|--------------------------------------------------------------------------------------------------------------------------|
| Evidence | `ir.attachment` (core) provides basic attachment; `document_management` addon not authorized |
| Tier | **Tier 1** (for `ir.attachment`); **N/A** for full DMS |
| Status | ⚠️ **INFERRED (basic)**; **Custom SaaS** (full) |
| MOD-IDs | MOD-15 (Document Management) |

### Rule A-11: Asset Management Activation
| Statement | **MOD-10 Asset Management** may be activated via the `account_asset` official addon (Tryton 8.2.4 authorized). Depreciation and asset tracking core rules apply. Module existence only — industry fit is not validated (Task 4.1 SC-034–SC-037). |
|-----------|--------------------------------------------------------------------------------------------------------------------------|
| Evidence | `account_asset` addon depends on `account, company, currency, product` (EVD-018) |
| Tier | **Tier 1** (addon, authorized) |
| Status | ✅ **VERIFIED (add-on existence)** — core `account` rules apply |
| MOD-IDs | MOD-10 (Asset Management — canonical; previously mislabelled MOD-16) |

### Rule A-12: Fleet Management Activation — ⛔ RETIRED (no canonical MOD-ID)
| Statement | **MOD-17 Fleet Management is EXCLUDED** — No Tryton 8.2.4 native fleet module exists. Entirely Custom SaaS. |
|-----------|--------------------------------------------------------------------------------------------------------------------------|
| Evidence | No `fleet`, `vehicle`, `transport` modules in Tryton core or authorized addons |
| Tier | **N/A** (excluded) |
| Status | ❌ **RETIRED** — superseded capability; no canonical MOD-ID |
| MOD-IDs | — (Fleet Management has no canonical MOD-ID) |

### Rule A-13: Helpdesk & Support Activation — ⛔ RETIRED (no canonical MOD-ID)
| Statement | **MOD-18 Helpdesk & Support has limited core support** via `project` and `party` (Tryton core); full helpdesk = Custom SaaS. |
|-----------|--------------------------------------------------------------------------------------------------------------------------|
| Evidence | `project` and `party` confirmed via EVD-011 and EVD-008; no dedicated helpdesk module |
| Tier | **Tier 1** (for core dependencies); **N/A** for full helpdesk |
| Status | ⚠️ **RETIRED** — superseded capability; no canonical MOD-ID |
| MOD-IDs | — (Helpdesk & Support has no canonical MOD-ID; MOD-18 is User, Role & Permission Management) |

### Rule A-14: Contract Management Activation — ⛔ RETIRED (no canonical MOD-ID)
| Statement | **MOD-19 Contract Management has limited core support** via `sale` and `party` (Tryton core); full contract lifecycle management = Custom SaaS. |
|-----------|--------------------------------------------------------------------------------------------------------------------------|
| Evidence | `sale` and `party` confirmed via EVD-013 and EVD-008; no dedicated contract module |
| Tier | **Tier 1** (for core dependencies); **N/A** for full CLM |
| Status | ⚠️ **RETIRED** — superseded capability; no canonical MOD-ID |
| MOD-IDs | — (Contract Management has no canonical MOD-ID) |

### Rule A-15: Business Intelligence Activation — ⛔ RETIRED (no canonical MOD-ID)
| Statement | **MOD-20 Business Intelligence is EXCLUDED** — No Tryton 8.2.4 native BI module exists. Entirely Custom SaaS. |
|-----------|--------------------------------------------------------------------------------------------------------------------------|
| Evidence | No `bi`, `report`, `dashboard` modules in Tryton core or authorized addons |
| Tier | **N/A** (excluded) |
| Status | ❌ **RETIRED** — superseded capability; no canonical MOD-ID (MOD-16 is Reporting & Analytics) |
| MOD-IDs | — (Business Intelligence has no canonical MOD-ID) |

---

## 4. Blocked and Excluded Rules

### Rule B-01: MOD-09 Payroll (BLOCKED)
| Statement | MOD-07 (Human Resources) and MOD-09 (Payroll) have **no Tryton 8.2.4 native module**. MOD-09 remains **BLOCKED**; MOD-07 remains Custom SaaS (Optional / Advanced). Neither may be activated as a Tryton module. |
|-----------|--------------------------------------------------------------------------------------------------------------------------|
| Evidence | No `hr`, `payroll`, `salary`, `timesheet` extension modules in Tryton core or authorized addons |
| Tier | **N/A** (explicitly blocked) |
| Status | ✅ **BLOCKED** — Per Task 4.1 classification and specification §9.2 |
| MOD-IDs | MOD-07 (HR), MOD-09 (Payroll — BLOCKED) |

### Rule B-02: Industry-Specific Capabilities (RESEARCH_ONLY)
| Statement | Healthcare industry-specific capabilities and MOD-10, MOD-14, MOD-17, MOD-18, MOD-19, MOD-20 activation is **RESEARCH_ONLY** — No claims of regulatory, clinical, or operational readiness. Common Core modules (MOD-01, MOD-04, MOD-11, MOD-18) follow normal evidence rules. *(MOD-16 corrected to MOD-18 on 2026-12-04. The presence of MOD-18 in the research-only list above is a superseded-identity artifact; the restriction is preserved pending re-derivation and no restriction is lifted by this correction.)* |
|-----------|--------------------------------------------------------------------------------------------------------------------------|
| Evidence | Industry-specific mappings have "no mapping" or "inferred" confidence; research required |
| Tier | **N/A** (research-only) |
| Status | ⚠️ **RESEARCH_ONLY** — Per Task 4.2 §6.5 and Product Vision §4.4/§5.2 |
| MOD-IDs | MOD-10, MOD-14, MOD-15, MOD-17, MOD-18, MOD-19, MOD-20 |

### Rule B-03: MOD-13/15 Healthcare Non-Approval
| Statement | **MOD-13** (Manufacturing & Production) and **MOD-15** (Document Management) are **NOT Healthcare-specific** — Both are **Industry-Specific Candidates** under Task 4.1, not Common Core modules. Healthcare Common Core is MOD-01, MOD-04, MOD-11, MOD-18. Healthcare industry capabilities remain RESEARCH_ONLY / BLOCKED; Common Core modules follow normal evidence rules. |
|-----------|--------------------------------------------------------------------------------------------------------------------------|
| Evidence | Per Task 4.1: MOD-13 = Manufacturing & Production (Industry-Specific Candidate); MOD-15 = Document Management (Industry-Specific Candidate). Per Task 4.2: Healthcare uses Common Core MOD-01, MOD-04, MOD-11, MOD-18. |
| Tier | **N/A** (mapping clarification) |
| Status | ✅ **Clarified** — No confusion between industry-specific and Common Core |
| MOD-IDs | MOD-13, MOD-15 |

---

## 5. Rule Status Summary

| Rule ID | Status | Description |
|---------|--------|-------------|
| A-01 through A-07 | ✅ **VERIFIED** | Core Tryton 8.2.4 modules with Tier 1 confirmed dependencies |
| A-05b, A-06b, A-07b | ⚠️ **INFERRED** | Project-planning intent; separate authorization required |
| B-01 | ✅ **BLOCKED** | MOD-09 Payroll — explicitly excluded |
| B-02 | ⚠️ **RESEARCH_ONLY** | Industry-specific capabilities beyond core |
| B-03 | ✅ **Clarified** | MOD-13/15 not Healthcare-specific |
| A-08 through A-15 | ⚠️ **VARIES** | Mix of verified, inferred, excluded, and no mapping |

---

## 5. Rule Application Order

When determining activation prerequisites for a MOD-ID:

1. **Check if MOD-ID is BLOCKED** (MOD-09) → BLOCKED, stop
2. **Check if MOD-ID has "no mapping"** (MOD-07, 14, 15, 17, 19, 20) → Custom SaaS, no Tryton native module. MOD-16 (Reporting) and MOD-18 (User/Role/Permission) use Tryton base infrastructure and are **not activatable modules**.
3. **Check if MOD-ID is Healthcare-specific** → RESEARCH_ONLY per F-04
4. **Check if MOD-ID has verified Tryton 8.2.4 core mapping** → Apply Tier 1 rules A-01 through A-07
5. **Check if MOD-ID has inferred mapping** → Apply A-05b, A-06b, A-07b with separate authorization
6. **Document status** per five criterion statuses (PASS/FAIL/PARTIAL/BLOCKED/NOT APPLICABLE)

---

## 6. Interaction with MOD-ID Dependency View

These rules are **complementary** to MOD-ID-DEPENDENCY-VIEW.md:

- **Technical Graph (this document):** Nodes = Tryton modules; Edges = Tier 1 `depends` declarations
- **MOD-ID View:** Nodes = MOD-IDs (01–20); Edges = derived from underlying technical graph + ambiguity markers
- **Consistency Rule:** No edge in MOD-ID view exists without Tier 1 evidence in the technical graph
- **Ambiguity Preservation:** Missing/inferred/unverified dependencies are explicitly marked, not fabricated

---

## 6. Change Control

This document may be updated when:
- New Tier 1 evidence is collected for currently unmapped MOD-IDs
- OQ-007 production version decision changes the research baseline
- ADR-003 topology decision affects activation rules
- Healthcare regulatory requirements change (requires separate authorization)

All changes must be recorded with rationale and date in the Step 3 closure record.

---

**End of Module Activation Rules V2**