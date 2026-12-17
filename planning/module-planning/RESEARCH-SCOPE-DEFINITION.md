# Research Scope Definition
## Erasyntech ERP — Task 4.4 Step 3 Module Activation Dependency Research

**Document Status:** ACTIVE — Step 3 Deliverable  
**Date:** 2026-12-03  
**Phase:** 4 — Module Planning  
**Task:** 4.4 Step 3 — Phase A.3  

---

## 1. Purpose

This document defines the bounded research scope for Task 4.4 Step 3 dependency evidence collection. It specifies which Tryton modules are in scope, the search sequence, and explicit exclusions per MR-03 and MR-04.

---

## 2. Approved Research Baseline

**Tryton Version:** 8.2.4 (provisional research baseline — approved for Step 3 only)  
**Status:** Provisional — NOT a production version decision  
**OQ-007:** Production version selection remains unresolved  

All evidence must be collected against this exact version.

---

## 3. Bounded Research Universe (MR-03)

### 3.1 Tier 1: Tryton Core Modules (In Scope)

Official modules distributed as part of the Tryton 8.2.4 core release. These are the primary evidence sources.

**Source Repository:** `tryton/tryton` at tag `8.2.4`

**In-Scope Core Modules (non-exhaustive — mapped to MOD-IDs):**

| Module | Description | Relevant MOD-IDs |
|--------|-------------|------------------|
| `account` | Accounting core | MOD-01, MOD-04 |
| `account_invoice` | Customer/supplier invoices | MOD-02, MOD-03 |
| `account_stock` | Stock-account integration | MOD-03, MOD-04 |
| `company` | Multi-company support | MOD-01 |
| `currency` | Multi-currency | MOD-01, MOD-04 |
| `party` | Party (customer/supplier/contact) | MOD-02, MOD-06, MOD-08 |
| `product` | Product management | MOD-03, MOD-07, MOD-10 |
| `production` | Manufacturing/MRP | MOD-13 |
| `project` | Project/task management | MOD-11 |
| `purchase` | Purchase management | MOD-08 |
| `sale` | Sales management | MOD-02, MOD-06 |
| `sale_stock` | Sale-stock integration | MOD-02, MOD-03 |
| `stock` | Stock/inventory management | MOD-03, MOD-04, MOD-07 |
| `timesheet` | Timesheet management | MOD-12 |
| `bank` | Bank account management | MOD-01 |
| `calendar` | Calendar/scheduling | MOD-11 |

*Note: Complete module list to be determined during B.1 mapping activity.*

---

### 3.2 Tier 2: Official Tryton Addons (In Scope — Explicitly Identified)

Official modules maintained by Tryton project but not in core. Each must be explicitly identified before research.

**Candidate Addons for Research:**

| Module | Description | Status | Relevant MOD-IDs |
|--------|-------------|--------|------------------|
| `account_payment` | Payment processing | Candidate | MOD-01, MOD-04 |
| `account_invoice_stock` | Invoice-stock linking | Candidate | MOD-02, MOD-03 |
| `sale_subscription` | Recurring sales | Candidate | MOD-02, MOD-06 |
| `stock_supply` | Supply chain | Candidate | MOD-03, MOD-08 |
| `project_invoice` | Project billing | Candidate | MOD-11 |
| `project_plan` | Project planning | Candidate | MOD-11 |
| `mrp` | Advanced manufacturing | Candidate | MOD-13 |
| `mrp_workcenter` | Work center management | Candidate | MOD-13 |
| `purchase_request` | Purchase requests | Candidate | MOD-08 |
| `stock_lot` | Lot/serial tracking | Candidate | MOD-03, MOD-07 |
| `product_attribute` | Product variants | Candidate | MOD-07, MOD-10 |
| `account_asset` | Fixed assets | Candidate | MOD-01 |

**Explicit Authorization Required:** Each addon module must be explicitly authorized before evidence collection begins. Research starts with core modules only; addons are added to scope per MR-03 authorization.

---

### 3.3 Tier 3: Third-Party Modules (Excluded from Authoritative Core Graph)

Modules from community, commercial vendors, or custom repositories.

**Status:** **EXCLUDED** from authoritative core graph unless separately authorized by Project Owner.

**Examples (NOT in scope):**
- `tryton-modules-health` (healthcare-specific)
- `tryton-modules-education` (education-specific)
- Custom SaaS modules (Erasyntech Custom SaaS layer)

**Authorization Path:** If third-party module evidence is needed for a MOD-ID mapping, separate Project Owner authorization is required per MR-03.

---

## 4. Bounded Search Sequence (MR-04)

Research follows this reproducible sequence:

| Step | Activity | Output |
|------|----------|--------|
| **1** | **MOD-ID Mapping Inventory (B.1)** | Create authoritative MOD-ID → Tryton module(s) mapping for all 20 MOD-IDs per CR-03 schema. This defines WHAT to search for. |
| **2** | **Core Module Inspection (B.2)** | For each mapped Tryton module in core, extract `depends` from exact-version `tryton.cfg` (Tryton 8.2.4). Record exact file path, line, tag/commit. |
| **3** | **Addon Module Inspection (B.2 extended)** | For authorized official addons, repeat extraction. Only after core complete and addons explicitly authorized. |
| **4** | **Prerequisite Identity Verification (B.3)** | For each declared prerequisite, verify module identity and availability in same compatible release (Tryton 8.2.4). |
| **5** | **Unmapped/Missing Evidence Documentation (B.4)** | Record modules with no mapping, no `tryton.cfg`, no `depends` declaration, or version mismatch. Distinguish Unknown (unsearched) from Confirmed Absence (searched, no declaration). |
| **6** | **Reverse Lookups (B.5)** | Where relevant, verify which modules declare a given module as prerequisite (reverse dependency). |
| **7** | **Task 4.3 Cross-Reference (B.6)** | Compare functional Data_Flow relationships with technical evidence. Document alignment/gaps. Do NOT convert Data_Flow to technical edges. |

**No deviation from this sequence is permitted** without documented rationale in the closure record.

---

## 5. MOD-ID Coverage Requirements

All 20 MOD-IDs from Task 4.1 must be addressed:

| MOD-ID | Name | Classification | Mapping Target |
|--------|------|----------------|----------------|
| MOD-01 | Financial Accounting | Common Core | `account`, `account_*` |
| MOD-02 | Sales Management | Common Core | `sale`, `sale_*` |
| MOD-03 | Purchase & Procurement | Common Core | `purchase`, `stock`, `account` |
| MOD-04 | Inventory & Stock | Common Core | `stock`, `stock_*` |
| MOD-05 | Human Resources | Common Core | `hr*` (custom) |
| MOD-06 | Customer Relationship | Industry-Specific | `sale`, `party`, `crm*` |
| MOD-07 | Product & Service Mgmt | Common Core | `product`, `product_*` |
| MOD-08 | Supplier & Vendor Mgmt | Common Core | `purchase`, `party` |
| MOD-09 | Payroll | Unresolved/BLOCKED | **EXCLUDED** |
| MOD-10 | Point of Sale | Industry-Specific | `sale_pos*` (custom) |
| MOD-11 | Project & Task Mgmt | Common Core | `project`, `project_*` |
| MOD-12 | Timesheet Management | Common Core | `timesheet`, `timesheet_*` |
| MOD-13 | Manufacturing & Production | Industry-Specific | `production`, `mrp*` |
| MOD-14 | Quality Management | Industry-Specific | `quality*` (custom) |
| MOD-15 | Document Management | Industry-Specific | `document*` (custom) |
| MOD-16 | Asset Management | Common Core | `account_asset*` (addon) |
| MOD-17 | Fleet Management | Industry-Specific | `fleet*` (custom) |
| MOD-18 | Helpdesk & Support | Industry-Specific | `helpdesk*` (custom) |
| MOD-19 | Contract Management | Industry-Specific | `contract*` (custom) |
| MOD-20 | Business Intelligence | Industry-Specific | `bi*` (custom) |

**Note:** Many Industry-Specific MOD-IDs map to Custom SaaS modules (not Tryton native). These will have "no mapping" or "unknown/unverified" cardinality with scope limitations documented.

---

## 6. Explicit Exclusions

| Exclusion | Reason |
|-----------|--------|
| Tryton versions other than 8.2.4 | OQ-007 unresolved; provisional baseline only |
| Third-party modules | MR-03: excluded unless separately authorized |
| Healthcare industry capabilities | RESEARCH_ONLY / BLOCKED (industry-specific only) |
| MOD-09 Payroll | BLOCKED — excluded from mapping and graph |
| Functional Data_Flow → technical edges | CR-02: Tier 4 excluded |
| Exhaustive pair enumeration | MR-04: scope bounded by mapped modules |

---

## 7. Scope Change Control

Any change to this scope definition requires:
1. Documented rationale in closure record
2. Explicit authorization (Project Owner for version/addons; Technical Lead for core scope)
3. Updated scope definition version

---

**End of Research Scope Definition**