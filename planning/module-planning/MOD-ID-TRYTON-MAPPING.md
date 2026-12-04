# MOD-ID → Tryton Module Mapping
## Erasyntech ERP — Canonical MOD-ID Identity Correction

**Document Status:** ACTIVE — corrected 2026-12-04  
**Phase:** 6 — Implementation Preparation  
**Authority:** Project Owner decision 2026-12-04  
**Canonical identity source:** `COMMON-ERP-MODULE-CATALOG-AND-CLASSIFICATION.md` (Task 4.1, §6.1)  
**Technical mapping evidence:** `TRYTON-DEPENDS-EVIDENCE-LOG.md` (Tryton 8.2.4, provisional)  
**Research baseline:** Tryton 8.2.4 — provisional only; OQ-007 remains OPEN.

---

## 1. Purpose

This document maps the twenty canonical Erasyntech MOD-IDs to Tryton technical
modules.

This revision corrects the module identities for nine MOD-IDs that had been
recorded against a different capability set. Capability names, classifications
and the MOD-ID population now match the canonical Task 4.1 catalog exactly.

**What this document does not do:**

- It does not assert any Tryton `depends` pair. Dependency evidence remains in
  `TRYTON-DEPENDS-EVIDENCE-LOG.md`; **GAP-001 remains OPEN**.
- It does not encode activation ordering.
- It does not promote an inferred or unverified mapping to verified.
- It does not resolve OQ-007 (production Tryton version), ADR-003, GAP-009,
  MOD-09 Payroll, or Healthcare restrictions.

---

## 2. Identity Correction Record

The following nine MOD-IDs carried a superseded capability identity. The
canonical catalog identity is authoritative.

| MOD-ID | Superseded identity | Canonical identity (Task 4.1) | Mapping outcome |
|--------|---------------------|-------------------------------|-----------------|
| **MOD-05** | Human Resources | **Product & Service Management** | `product` mapping recovered from superseded MOD-07 evidence (EVD-009) |
| **MOD-07** | Product & Service Management | **Human Resources (HR)** | No mapping — no official Tryton HR suite; `hr_payroll` confirmed absent |
| **MOD-08** | Supplier & Vendor Management | **Employee Attendance & Leave** | `attendance` documented; no Tier 1 `depends` evidence collected |
| **MOD-10** | Point of Sale | **Asset Management** | `account_asset` mapping recovered from superseded MOD-16 evidence (EVD-018) |
| **MOD-16** | Asset Management | **Reporting & Analytics** | No dedicated Tryton reporting module; base reporting infrastructure only |
| **MOD-17** | Fleet Management | **Notifications & Communication** | No mapping — no Tryton notifications module |
| **MOD-18** | Helpdesk & Support | **User, Role & Permission Management** | No activatable module — `res`/`ir` are base framework (EVD-022/023) |
| **MOD-19** | Contract Management | **Workflow & Approval Management** | No mapping — `ir.trigger` is infrastructure, not a workflow product |
| **MOD-20** | Business Intelligence | **Import, Export & Data Management** | No mapping — base `import_data`/`export_data` infrastructure only |

Mappings tied to the superseded identity are **not** carried across. In
particular, the old MOD-08 `purchase`/`party` mapping belongs to canonical
MOD-03 and is already recorded there; the old MOD-16 `account_asset` mapping
belongs to canonical MOD-10. No dependency pair is created or moved by this
correction.

---

## 3. Complete Canonical Mapping

Only Tryton modules with direct Tier 1 evidence in
`TRYTON-DEPENDS-EVIDENCE-LOG.md` are named, except MOD-08 `attendance`, which is
explicitly documented in `research/tryton/TRYTON-CAPABILITY-RESEARCH.md` §4.2
(official docs) and is marked **Inferred** because no `tryton.cfg` evidence was
collected for it.

### 3.1 Common Core

| MOD-ID | Canonical capability | Tryton module(s) | Cardinality | Evidence | Confidence | Scope limitations |
|--------|----------------------|------------------|-------------|----------|------------|-------------------|
| **MOD-01** | Accounting & Finance | `account`, `account_invoice`, `account_payment`, `bank`, `currency`, `company` | 1:many | EVD-001, 002, 003, 005, 006, 007 | **Verified** | Basic accounting core; jurisdiction-specific tax and consolidation are Custom SaaS |
| **MOD-02** | Sales Management | `sale`, `sale_stock`, `party` | 1:many | EVD-008, 013, 014 | **Verified** | Basic sale/order/invoice; CRM pipeline and subscription billing are Custom SaaS |
| **MOD-03** | Purchase & Procurement | `purchase`, `stock`, `party` | 1:many | EVD-008, 012, 015 | **Verified** | Basic procurement; `purchase_request` / `stock_supply` were not Tier 1-inspected and are not asserted |
| **MOD-04** | Inventory & Warehouse Management | `stock`, `stock_lot`, `account_stock` | 1:many | EVD-004, 015, 020 | **Verified** | Basic inventory and valuation; advanced WMS is Custom SaaS; `stock_supply` not asserted |
| **MOD-05** | Product & Service Management | `product` | 1:1 | EVD-009 | **Verified** | Product/template core; product add-on variants were not Tier 1-inspected and are not asserted |
| **MOD-11** | Project & Task Management | `project` | 1:1 | EVD-011 | **Verified** | Basic project/task; advanced PM is Custom SaaS; `project_plan`/`project_invoice`/`project_revenue` not asserted |
| **MOD-12** | Timesheet Management | `timesheet`, `project` | 1:many | EVD-016, 011 | **Verified** | Basic timesheet; advanced billing is Custom SaaS; `timesheet_cost` not asserted |
| **MOD-18** | User, Role & Permission Management | *(no activatable module)* | no mapping | EVD-022 (`ir`), EVD-023 (`res`) | **Verified (framework)** | `res.user`/`res.group`/`ir.*` are Tryton base framework and always present; tenant RBAC and platform/tenant separation are Custom SaaS |

### 3.2 Common Supporting

| MOD-ID | Canonical capability | Tryton module(s) | Cardinality | Evidence | Confidence | Scope limitations |
|--------|----------------------|------------------|-------------|----------|------------|-------------------|
| **MOD-08** | Employee Attendance & Leave | `attendance` | 1:1 | `TRYTON-CAPABILITY-RESEARCH.md` §4.2 (official docs) | **Inferred** | Module existence documented; no Tier 1 `tryton.cfg` / `depends` evidence collected (GAP-001). Leave management is Custom SaaS |
| **MOD-16** | Reporting & Analytics | *(no dedicated module)* | no mapping | `TRYTON-CAPABILITY-RESEARCH.md` — model reports, `ir.action.report`, relatorio/Genshi templates (framework section "Reports") | **Inferred** | Tryton base reporting infrastructure; no module name invented; dashboards are Custom SaaS |
| **MOD-20** | Import, Export & Data Management | *(no dedicated module)* | no mapping | `TRYTON-CAPABILITY-RESEARCH.md` — `import_data`/`export_data`, CSV import/export, XML data (framework section) | **Inferred** | Base `import_data`/`export_data` infrastructure; full data-management suite is Custom SaaS |

### 3.3 Industry-Specific Candidates

| MOD-ID | Canonical capability | Tryton module(s) | Cardinality | Evidence | Confidence | Scope limitations |
|--------|----------------------|------------------|-------------|----------|------------|-------------------|
| **MOD-06** | Customer Relationship Management (CRM) | `sale`, `party` | many:1 | EVD-008, 013 | **Inferred** | Basic CRM via sale+party; `sale_opportunity` confirmed absent; pipeline/lead management is Custom SaaS |
| **MOD-10** | Asset Management | `account_asset` | 1:1 | EVD-018 | **Verified (add-on existence)** [^mod10] | Basic fixed-asset add-on; advanced asset management is Custom SaaS |
| **MOD-13** | Manufacturing & Production | `production`, `mrp` | 1:many | EVD-010, 021 | **Verified (basic)** | Basic BOM/orders; `mrp_workcenter`/`mrp_routing` were not Tier 1-inspected and are not asserted |
| **MOD-15** | Document Management | *(no mapping)* | no mapping | No Tryton DMS module verified | **Unverified** | Basic attachments via `ir.attachment`; full DMS is Custom SaaS |

[^mod10]: Task 4.1 catalog records MOD-10 as *Industry-Specific Candidate / Proposed* and did **not** research a native asset module ("not documented in this pass"). EVD-018 independently establishes that the official `account_asset` add-on exists in the 8.2.4 baseline with a `depends` declaration. That verifies **module existence**, not product approval, industry fit (SC-034–SC-037) or compliance readiness. The catalog's 100 % Custom SaaS requirement therefore still applies to full asset lifecycle, maintenance and depreciation policy.

### 3.4 Optional / Advanced

| MOD-ID | Canonical capability | Tryton module(s) | Cardinality | Evidence | Confidence | Scope limitations |
|--------|----------------------|------------------|-------------|----------|------------|-------------------|
| **MOD-07** | Human Resources (HR) | *(no mapping)* | no mapping | Evidence log §5.1: no HR/payroll module in Tryton core or addons (`hr_payroll` confirmed absent) | **Inferred** | No official HR suite verified; employee records/attendance/timesheet are the only adjacent capabilities; HR suite is Custom SaaS |
| **MOD-14** | Quality Management | *(no mapping)* | no mapping | No Tryton QM module verified | **Unverified** | Entirely Custom SaaS; integrates with production/stock |
| **MOD-19** | Workflow & Approval Management | *(no mapping)* | no mapping | `ir.trigger` documented; no complete workflow product | **Inferred** | Base triggers/buttons exist; configurable approval routing/versioning is Custom SaaS (GAP-003) |

### 3.5 Custom SaaS and Blocked

| MOD-ID | Canonical capability | Tryton module(s) | Cardinality | Evidence | Confidence | Scope limitations |
|--------|----------------------|------------------|-------------|----------|------------|-------------------|
| **MOD-17** | Notifications & Communication | *(no mapping)* | no mapping | No Tryton notifications module verified | **Custom SaaS** | Optional email/bus/queue infrastructure exists in Tryton; the communication capability is Custom SaaS |
| **MOD-09** | Payroll | **EXCLUDED** | excluded | Task 4.1; specification §9.2 | **BLOCKED** | Explicitly blocked; excluded from all evidence collection and graph construction |

---

## 4. Cardinality Summary

| Cardinality type | Count | MOD-IDs |
|------------------|-------|---------|
| **1:many** (one MOD-ID → multiple Tryton modules) | 6 | MOD-01, 02, 03, 04, 12, 13 |
| **1:1** (one MOD-ID → one Tryton module) | 4 | MOD-05, 08, 10, 11 |
| **many:1** (multiple MOD-IDs share a Tryton module) | 1 | MOD-06 → `sale`, `party` (shared with MOD-02); MOD-11/MOD-12 share `project` (counted under 1:1/1:many) |
| **no mapping** (Custom SaaS or unverified) | 8 | MOD-07, 14, 15, 16, 17, 18, 19, 20 |
| **BLOCKED** | 1 | MOD-09 |
| **Total** | **20** | All canonical MOD-IDs addressed |

No activation ordering is recorded: every module retains the neutral priority
used by the implementation (component `activation_priority = 100`).

---

## 5. Key Observations

### 5.1 Shared Modules (Many:1)

- **MOD-02 / MOD-06** share `sale` and `party`; CRM is an extension of sales.
- **MOD-11 / MOD-12** share `project`; timesheet extends project.
- **MOD-03** no longer shares `purchase`/`party` with MOD-08, because canonical
  MOD-08 is Employee Attendance & Leave. The old supplier mapping was an
  identity error and is not reactivated.

### 5.2 No Mapping Means Custom SaaS Responsibility

MOD-07, 14, 15, 17, 19 and 20 have no Tryton native equivalent. MOD-16 and
MOD-18 use Tryton base infrastructure rather than an activatable module. No
module name is fabricated to fill these gaps.

### 5.3 Healthcare Applicability

- No MOD-01..MOD-20 entry is Healthcare-specific.
- MOD-13 (Manufacturing) and MOD-15 (Document Management) are **not**
  Healthcare-specific.
- Healthcare industry capabilities remain **RESEARCH_ONLY / BLOCKED** and are
  outside the MOD-01..MOD-20 catalog.
- The Common Core modules used by the Healthcare package are those defined in
  `INDUSTRY-PACKAGE-DEFINITIONS.md` §3.5 (MOD-01, MOD-04, MOD-11, MOD-18).
  The superseded mapping document listed MOD-16 in this set because MOD-16 was
  then Asset Management; under canonical identity MOD-16 is Reporting &
  Analytics.

### 5.4 Evidence Boundary

- Tier 1 `depends` evidence covers 17 core modules, 4 authorized addons, and
  the `ir`/`res` framework modules. Module-level mappings named here are drawn
  from that log and from the Tryton capability research.
- Add-on or extension modules that were not inspected are not listed.
- **GAP-001 remains OPEN**: no MOD-ID dependency pair is approved by this
  document.

---

## 6. Unresolved Mappings

| MOD-ID | Capability | Unresolved item |
|--------|------------|-----------------|
| MOD-07 | Human Resources (HR) | No official Tryton HR suite; `hr_payroll` confirmed absent. HR remains Custom SaaS |
| MOD-08 | Employee Attendance & Leave | `attendance` module documented, but no Tier 1 `tryton.cfg`/`depends` evidence collected |
| MOD-14 | Quality Management | No Tryton QM module verified |
| MOD-15 | Document Management | No Tryton DMS module verified |
| MOD-16 | Reporting & Analytics | No dedicated Tryton reporting module; base infrastructure only |
| MOD-17 | Notifications & Communication | No Tryton notifications module verified |
| MOD-18 | User, Role & Permission Management | RBAC is base framework (`res`/`ir`), not an activatable module |
| MOD-19 | Workflow & Approval Management | No complete configurable workflow/approval product verified |
| MOD-20 | Import, Export & Data Management | No dedicated module; base import/export infrastructure only |
| MOD-09 | Payroll | **BLOCKED** — no evidence collected, no activation permitted |

---

## 7. Documents Carrying Superseded Identities

The documents below predate the identity correction. Their **technical**
Tryton-module evidence is unaffected; their **MOD-ID labels** are superseded.
Each has been given a superseded-identity notice that points here. None of them
may be used for MOD-ID lookup.

| Document | Superseded content | Disposition |
|----------|--------------------|-------------|
| `MOD-ID-DEPENDENCY-VIEW.md` | 37 MOD-ID edges, no-mapping table | Notice added; edge re-derivation deferred (GAP-001). Healthcare Common Core reference corrected to MOD-18. |
| `MODULE-ACTIVATION-RULES-V2.md` | 14 activation rules keyed to MOD-IDs | Notice added with per-rule disposition; product/asset/HR/Healthcare cross-references corrected. Capability rules with no canonical MOD-ID retired. |
| `ACTIVATION-DEPENDENCY-GRAPH-V2.md` | §6 MOD-ID summary table | Notice added to the document and to §6; technical module graph remains valid, MOD-ID summary superseded. |
| `MOD-ID-CLASSIFICATION-RECONCILIATION.REPORT.md` | Historical classification counts | Historical record; one-line notice added. Its conclusions are not re-validated. |

Capabilities that existed only under the superseded numbering — Point of Sale,
Fleet Management, Helpdesk & Support, Contract Management, Business
Intelligence, and standalone Supplier & Vendor Management — have **no canonical
MOD-ID**. They are retired from ID lookup. This document does not assign them to
another MOD-ID, and does not decide whether they become future catalog entries.

---

## 8. Version Applicability

All mappings are for **Tryton 8.2.4** (provisional research baseline).
Production Tryton version selection remains **OQ-007 OPEN**. Mappings may
differ for other versions.

---

## 9. Identity Verification Against the Canonical Catalog

All twenty identities were checked line by line against
`COMMON-ERP-MODULE-CATALOG-AND-CLASSIFICATION.md` §6.1 (Task 4.1).

| MOD-ID | Canonical name (Task 4.1) | Canonical classification | Name here | Class here | Match |
|--------|---------------------------|--------------------------|-----------|------------|-------|
| MOD-01 | Accounting & Finance | Common Core | same | same | ✅ |
| MOD-02 | Sales Management | Common Core | same | same | ✅ |
| MOD-03 | Purchase & Procurement | Common Core | same | same | ✅ |
| MOD-04 | Inventory & Warehouse Management | Common Core | same | same | ✅ |
| MOD-05 | Product & Service Management | Common Core | same | same | ✅ (corrected) |
| MOD-06 | Customer Relationship Management (CRM) | Industry-Specific Candidate | same | same | ✅ |
| MOD-07 | Human Resources (HR) | Optional / Advanced | same | same | ✅ (corrected) |
| MOD-08 | Employee Attendance & Leave | Common Supporting | same | same | ✅ (corrected) |
| MOD-09 | Payroll | Unresolved / Requires Further Research | same | same | ✅ (BLOCKED) |
| MOD-10 | Asset Management | Industry-Specific Candidate | same | same | ✅ (corrected) |
| MOD-11 | Project & Task Management | Common Core | same | same | ✅ |
| MOD-12 | Timesheet Management | Common Core | same | same | ✅ |
| MOD-13 | Manufacturing & Production | Industry-Specific Candidate | same | same | ✅ |
| MOD-14 | Quality Management | Optional / Advanced | same | same | ✅ |
| MOD-15 | Document Management | Industry-Specific Candidate | same | same | ✅ |
| MOD-16 | Reporting & Analytics | Common Supporting | same | same | ✅ (corrected) |
| MOD-17 | Notifications & Communication | Custom SaaS Platform Capability | same | same | ✅ (corrected) |
| MOD-18 | User, Role & Permission Management | Common Core | same | same | ✅ (corrected) |
| MOD-19 | Workflow & Approval Management | Optional / Advanced | same | same | ✅ (corrected) |
| MOD-20 | Import, Export & Data Management | Common Supporting | same | same | ✅ (corrected) |

Result: **20 of 20 identities match**; zero names or classifications invented.
Nine identities were replaced; eleven were already correct.

---

## 10. Follow-Ups This Correction Does Not Perform

| # | Item | Why deferred |
|---|------|--------------|
| F-1 | `platform/erasyntech_control/sql/002_module_registry_and_entitlements.sql` still seeds the nine corrected MOD-IDs (MOD-05, 07, 08, 10, 16, 17, 18, 19, 20) as `mapping_status = 'conflict'` with `tryton_module_name = NULL` | Application code and Migrations 001/002 were out of scope for this documentation task. A forward data migration must align the registry with this document (`product` for MOD-05, `account_asset` for MOD-10, `attendance` for MOD-08 as inferred, no module for MOD-07/16/17/18/19/20). |
| F-2 | `MOD-ID-DEPENDENCY-VIEW.md` edge re-derivation | MOD-ID → module → edge mapping cannot be rebuilt without deciding what happens to the six retired capabilities; **GAP-001 OPEN**. |
| F-3 | `MODULE-ACTIVATION-RULES-V2.md` duplicate rule IDs (A-09 and A-10 each used twice) | Pre-existing numbering defect, unrelated to identities. |
| F-4 | `MODULE-ACTIVATION-RULES-V2.md` Rule B-02 treats MOD-18 as RESEARCH_ONLY | The rule predates the correction; the notice flags it for re-derivation. **No restriction is lifted by this document.** |
| F-5 | Tenant provisioning workflow | Separate Phase 6 task definition, not part of this correction. |

---

**End of MOD-ID → Tryton Module Mapping**
