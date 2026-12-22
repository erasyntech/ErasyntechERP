# Industry Package Definitions
## Erasyntech ERP — Task 4.4 Step 2 Deliverable

**Date:** 2026-12-03  
**Status:** PLANNING ARTIFACT — DRAFT (PROVISIONAL)  
**Phase:** 4 — Module Planning  
**Task:** 4.4 Step 2 — Module Activation & Entitlement Planning  

---

## 1. Purpose and Scope

This document defines **industry package mappings** — which modules are included in each industry's base ERP package per the ADR-001 Hybrid Onboarding Model.

**Sources:** ADR-001 (Accepted); Task 4.1 MOD-01–20 catalog; Task 4.2 §6.1–§6.7 industry research; Task 4.2 §8.3 hybrid mappings.

**Critical Constraints:**
- **Task 4.2 self-disclaims:** "65 unique capabilities... Unverified / Not Reproducible from current corrected row counts" (Section 7.3)
- **OQ-001 open:** Industry research validation pending
- **Healthcare RESEARCH_ONLY:** No activation until compliance validated (Task 4.2 §6.5, Product Vision §4.4)
- **NGO subtotal discrepancy:** Source states 18, subtotals sum to 15 (Step 1 FIND-002)
- **General Business Common Core = evidence gap** (Task 4.2 §6.7)
- **Package definitions are planning proposals** — require Product Owner approval

---

## 2. Package Architecture (Per ADR-001)

```
CUSTOMER ONBOARDING FLOW (ADR-001 §3)

Step 1: Register          → Central SaaS Control DB
Step 2: Select Industry   → Determines base package
Step 3: Receive Package   → Auto-activate base modules
Step 4: Select Plan       → Determines optional eligibility
Step 5: Provision Tenant  → Create DB, activate base modules
Step 6: Enable Optional   → Customer selects add-ons
Step 7: Request Custom    → Custom module development
```

### Package Composition Rules

| Layer | Composition | Activation Timing | Authority |
|-------|-------------|-------------------|-----------|
| **Common Core Base** | 8 modules (MOD-01,02,03,04,05,11,12,18) | Step 5 (Provisioning) | Platform — always included |
| **Common Supporting** | 3 modules (MOD-08,16,20) | Step 5 or Step 6 | Platform — included where applicable |
| **Industry-Specific Core** | Per-industry modules | Step 3 (Package Assignment) | Platform — auto with industry selection |
| **Industry-Specific Supporting** | Per-industry modules | Step 6 (Optional) | Customer selection |
| **Custom SaaS Modules** | Industry-specific custom | Step 6 or 7 | Customer request / Platform build |

---

## 3. Industry Package Definitions

### 3.1 Manufacturing (MANU-01)

**Source:** Task 4.2 §6.1; 28 capabilities claimed (8 Verified, 13 Inferred, 4 Proposed, 3 Unverified)

| Module Layer | Modules | Activation | Confidence |
|--------------|---------|------------|------------|
| **Common Core Base** | MOD-01, MOD-02, MOD-03, MOD-04, MOD-05, MOD-11, MOD-12, MOD-18 | Auto (Step 5) | ✅ Verified (Task 4.1) |
| **Common Supporting** | MOD-08 (Attendance), MOD-16 (Reporting), MOD-20 (Import/Export) | Auto (Step 5) | 🔄 Inferred |
| **Industry-Specific Core** | **MOD-13 Manufacturing & Production** (Production Orders) | Auto (Step 3) | 📋 Proposed (Tryton `production` basic) |
| **Industry-Specific Supporting** | BOM, Routing, WIP, MRP, QC, Traceability, Scrap, Subcontract, Kitting, Maintenance, RMG Style/Color/LC/Compliance (13 capabilities) | Optional (Step 6) | 🔄 Inferred (Custom SaaS) |
| **Custom SaaS / Integration** | OEE Monitoring | Optional (Step 6) | 🛠️ Custom SaaS |
| **Unresolved / Research** | Std/Actual Costing, Engineering Change, Process/Batch Manufacturing (4) | **BLOCKED** | ❓ Unverified |

**Notes:**
- MOD-13 Tryton `production` provides basic BOM/Work Orders; advanced = custom
- RMG (Ready-Made Garments) extensions = Bangladesh-specific custom
- **NGO subtotal discrepancy noted** — source inconsistency preserved

### 3.2 Education (EDU-01)

**Source:** Task 4.2 §6.2; 19 capabilities claimed (3 Verified Common Core, 5 Proposed Industry Core, 8 Proposed Industry Supporting)

| Module Layer | Modules | Activation | Confidence |
|--------------|---------|------------|------------|
| **Common Core Base** | MOD-01, MOD-11, MOD-12, MOD-18 | Auto (Step 5) | ✅ Verified |
| **Common Supporting** | MOD-08 (Attendance), MOD-16, MOD-20 | Auto (Step 5) | 🔄 Inferred |
| **Industry-Specific Core** | **SIS/Student Management**, **Grading**, **Exams**, **Transcript**, **Scholarship** (5 capabilities) | Auto (Step 3) | 📋 Proposed (Custom SaaS) |
| **Industry-Specific Supporting** | Attendance (MOD-08), Grants, Staff Scheduling, Campus Services, Parent/Student Portal, Accreditation, LMS Interop (8) | Optional (Step 6) | 📋 Proposed (Custom SaaS) |
| **Optional/Advanced** | MOD-07 Human Resources | Optional (Step 6) | ⚠️ Optional/Advanced |

**Notes:**
- No Tryton native SIS/Grading/Exams modules verified
- All industry-specific = Custom SaaS development required
- MOD-07 HR = Optional (Task 4.1: no official payroll/HR suite)

### 3.3 Retail & Trading (RET-01)

**Source:** Task 4.2 §6.3; 28 capabilities claimed (4 Verified Common Core, 5 Proposed Industry Core, 9 Proposed Industry Supporting, 9 Unresolved)

| Module Layer | Modules | Activation | Confidence |
|--------------|---------|------------|------------|
| **Common Core Base** | MOD-01, MOD-02, MOD-03, MOD-04, MOD-18 | Auto (Step 5) | ✅ Verified |
| **Common Supporting** | MOD-08, MOD-16, MOD-20 | Auto (Step 5) | 🔄 Inferred |
| **Industry-Specific Core** | **POS**, **Barcode/GS1**, **Real-Time Inventory**, **Price Lists**, **Returns/Refunds** (5 capabilities) | Auto (Step 3) | 📋 Proposed (Custom SaaS) |
| **Industry-Specific Supporting** | Promotions, Cash Mgmt, Multi-Store, Replenishment, Stocktake, Duty-Paid Import, LC, Settlement, CRM (9) | Optional (Step 6) | 📋 Proposed (Custom SaaS) |
| **Unresolved** | Loyalty, Gift Cards, Omnichannel, Consignment, Franchise, E-Commerce, Last-Mile, B2B, Segmentation (9) | **BLOCKED** | ❓ Unverified |

**Notes:**
- POS = Custom SaaS (no Tryton native POS verified)
- Real-Time Inventory = Custom SaaS extension on `stock`
- 9 Unresolved capabilities = require validation before activation

### 3.4 NGO & Non-profit (NGO-01)

**Source:** Task 4.2 §6.4; **18 stated / 15 subtotal sum** (discrepancy: Common Core 2 + Optional 1 + Unresolved 12 = 15)

| Module Layer | Modules | Activation | Confidence |
|--------------|---------|------------|------------|
| **Common Core Base** | MOD-01, MOD-11, MOD-18 | Auto (Step 5) | ✅ Verified |
| **Common Supporting** | MOD-08?, MOD-16, MOD-20 | Auto (Step 5) | 🔄 Inferred |
| **Optional/Advanced** | MOD-07 Human Resources | Optional (Step 6) | ⚠️ Optional/Advanced |
| **Unresolved** | Fund Accounting, Grant Lifecycle, Donor/CRM, Pledges, Beneficiary, Project Reporting, Volunteer, Membership, Restricted Assets, Donor Reporting, Fund Balance, Impact Metrics, Grant Financials (12-13) | **BLOCKED** | ❓ Unverified |

**Critical Note:** Task 4.2 Classification Summary states "Total: 18 candidate capabilities" but subtotals sum to 15. **Source document inconsistency preserved.** Package definition uses subtotal (15) with 3 unexplained capabilities.

**All industry-specific capabilities = Custom SaaS** — no Tryton native fund accounting/grant management verified.

### 3.5 Healthcare (HEA-01) — RESEARCH_ONLY

**Source:** Task 4.2 §6.5; 20 capabilities (3 Verified Common Core, 17 Unverified/Research)

| Module Layer | Modules | Activation | Status |
|--------------|---------|------------|--------|
| **Common Core Base** | MOD-01, MOD-04, MOD-11, MOD-18 | Auto (Step 5) | ✅ Verified |
| **Common Supporting** | MOD-16 Reporting | Auto (Step 5) | 🔄 Inferred |
| **Industry-Specific Core** | **NONE** | **BLOCKED** | 🔬 RESEARCH_ONLY |
| **Industry-Specific Supporting** | **NONE** | **BLOCKED** | 🔬 RESEARCH_ONLY |
| **Custom SaaS / Integration (CSS)** | 6 integration requirements | **BLOCKED** | 🔬 RESEARCH_ONLY |
| **Unresolved** | Patient Admin, EMR/EHR, Pharmacy, Controlled Substances, Claims/Insurance, HIS Integration, Public Health, Pharma GMP, Asset Mgmt, Clinical Trials (16) | **BLOCKED** | 🔬 RESEARCH_ONLY |

**Mandatory Compliance (per Task 4.2 §6.5, Product Vision §4.4/§5.2):**
> "Healthcare and other regulated sectors will require domain-specific research before implementation."
> "No compliance claims; Product Vision §4.4/§5.2"

**Policy:** **NO Healthcare industry modules may be activated until:**
1. Legal/regulatory validation complete (OQ-018–021)
2. Bangladesh patient-data statute verified (SC-034–SC-037)
3. HIPAA/FERPA applicability determined (do not assume)
4. Product Owner explicit approval

### 3.6 Services & Corporate (SER-01)

**Source:** Task 4.2 §6.6; 27 capabilities (4 Verified Common Core, 22 Unresolved, 1 Proposed)

| Module Layer | Modules | Activation | Confidence |
|--------------|---------|------------|------------|
| **Common Core Base** | MOD-01, MOD-11, MOD-12, MOD-18 | Auto (Step 5) | ✅ Verified |
| **Common Supporting** | MOD-08, MOD-16, MOD-20 | Auto (Step 5) | 🔄 Inferred |
| **Industry-Specific Core** | **NONE** (all Custom SaaS) | N/A | — |
| **Industry-Specific Supporting** | **NONE** (all Custom SaaS) | N/A | — |
| **Custom SaaS (Unresolved)** | Project Accounting, Time Tracking, Expense, Billing Rates, Retainers, SOW, Change Orders, Milestone/Recurring Billing, Service Contracts/SLA, Case Mgmt, Field Service, Project Profitability/WIP, Multi-Entity Consolidation, Expense Policy (14) | Optional (Step 6/7) | ❓ Unverified |
| **Optional/Advanced** | MOD-19 Workflow & Approval | Optional (Step 6) | ⚠️ Optional/Advanced |

**Notes:**
- All service-industry capabilities = Custom SaaS development
- MOD-11 Project + MOD-12 Timesheet provide Tryton foundation
- Project billing extensions = custom

### 3.7 General Business (GEN-01)

**Source:** Task 4.2 §6.7; 0 industry-specific capabilities

| Module Layer | Modules | Activation | Notes |
|--------------|---------|------------|-------|
| **Common Core Base** | MOD-01, MOD-02, MOD-03, MOD-04, MOD-05, MOD-11, MOD-12, MOD-18 | Auto (Step 5) | **Evidence Gap** |
| **Common Supporting** | MOD-08, MOD-16, MOD-20 | Auto (Step 5) | 🔄 Inferred |

**Critical Note (Task 4.2 §6.7):**
> "Common ERP classification reference (Task 4.1): eight Common Core modules... These are catalog classifications; they do not independently establish General Business-specific applicability for every module. An omitted General Business mapping in §8.1 is an evidence gap, not an automatic exclusion."

**Policy:** General Business tenants receive Common Core modules by default, but **per-module applicability for General Business is an evidence gap** requiring validation.

---

## 4. Package Assignment Rules (ADR-001 Step 3)

### 4.1 Industry → Base Package Mapping

| Industry Selection | Base Package Code | Auto-Activated Modules |
|--------------------|-------------------|------------------------|
| Manufacturing | `pkg-manufacturing` | Common Core + Common Supporting + MOD-13 |
| Education | `pkg-education` | Common Core (01,11,12,18) + Common Supporting + SIS Core (5) |
| Retail & Trading | `pkg-retail` | Common Core (01,02,03,04,18) + Common Supporting + POS Core (5) |
| NGO & Non-profit | `pkg-ngo` | Common Core (01,11,18) + Common Supporting + MOD-07 |
| Healthcare | `pkg-healthcare` | **Common Core (01,04,11,18) + Common Supporting ONLY** |
| Services & Corporate | `pkg-services` | Common Core (01,11,12,18) + Common Supporting |
| General Business | `pkg-general` | Common Core (8) + Common Supporting |

### 4.2 Package Versioning

| Package | Version | Tryton Series | Status |
|---------|---------|---------------|--------|
| All packages | v1.0-draft | Pending OQ-007 | DRAFT |

---

## 5. Optional Module Eligibility by Industry

| Optional Module | Manufacturing | Education | Retail | NGO | Healthcare | Services | General Business |
|-----------------|---------------|-----------|--------|-----|------------|----------|------------------|
| MOD-06 CRM | ✅ Eligible | ✅ Eligible | ✅ Eligible | ✅ Eligible | ❌ BLOCKED | ✅ Eligible | ✅ Eligible |
| MOD-07 HR | ✅ Eligible | ✅ Core | ✅ Eligible | ✅ Core | ❌ BLOCKED | ✅ Eligible | ✅ Eligible |
| MOD-10 Asset Mgmt | ✅ Eligible | ✅ Eligible | ✅ Eligible | ✅ Eligible | ❌ BLOCKED | ✅ Eligible | ✅ Eligible |
| MOD-13 Manufacturing | ✅ Core | ❌ N/A | ❌ N/A | ❌ N/A | ❌ BLOCKED | ❌ N/A | ❌ N/A |
| MOD-14 Quality | ✅ Eligible | ✅ Eligible | ✅ Eligible | ✅ Eligible | ❌ BLOCKED | ✅ Eligible | ✅ Eligible |
| MOD-15 Doc Mgmt | ✅ Eligible | ✅ Eligible | ✅ Eligible | ✅ Eligible | ❌ BLOCKED | ✅ Eligible | ✅ Eligible |
| MOD-19 Workflow | ✅ Eligible | ✅ Eligible | ✅ Eligible | ✅ Eligible | ❌ BLOCKED | ✅ Eligible | ✅ Eligible |
| Custom SaaS (Industry) | ✅ RMG, etc. | ✅ SIS, etc. | ✅ POS, etc. | ✅ Fund Acct | ❌ BLOCKED | ✅ Proj Billing | ❌ N/A |

---

## 6. Confidence Levels and Evidence Status

Per Task 4.2 classification and Step 1 reconciliation:

| Confidence | Meaning | Activation Policy |
|------------|---------|-------------------|
| ✅ **Verified** | Tryton 8.2 doc explicitly references | Activate per standard rules |
| 🔄 **Inferred** | Tryton foundation + project extension | Activate with custom extension awareness |
| 📋 **Proposed** | Project planning intent; open per OQs | Activate only after Product Owner approval |
| ❓ **Unverified** | Not confirmed | **BLOCKED** — do not activate |
| 🔬 **RESEARCH_ONLY** | Healthcare; compliance unvalidated | **BLOCKED** — requires legal validation |

---

## 7. Unresolved Decisions and Open Questions

| ID | Question | Impact on Packages |
|----|----------|-------------------|
| **OQ-001** | Industry research validation (which first?) | All package definitions provisional |
| **OQ-007** | Tryton version selection | Module availability per version unknown |
| **NGO discrepancy** | 18 stated vs 15 subtotal | NGO package scope uncertain |
| **General Business gap** | Common Core applicability evidence gap | Per-module activation uncertain |
| **Healthcare** | Compliance validation | All industry modules blocked |
| **MOD-06 CRM** | Validation required (Task 2.3) | CRM eligibility uncertain |
| **MOD-10/14/15** | Asset/Quality/Doc validation | Eligibility uncertain |
| **BRD §13** | Subscription tiers | Package-to-tier mapping undefined |

---

## 8. Traceability

| Package Element | Source | Classification |
|-----------------|--------|----------------|
| ADR-001 Hybrid Onboarding Steps 2-3 | ADR-001 §3 | VERIFIED |
| Common Core 8 modules | Task 4.1 §6.1 | VERIFIED |
| Industry capability counts | Task 4.2 §6.1–§6.7 | VERIFIED (counts) / INFERRED (per-capability) |
| 65 capabilities self-disclaimer | Task 4.2 §7.3 | VERIFIED (source self-disclaims) |
| Healthcare RESEARCH_ONLY | Task 4.2 §6.5, Product Vision §4.4 | VERIFIED |
| NGO subtotal discrepancy | Task 4.2 Classification Summary | VERIFIED (source inconsistency) |
| General Business evidence gap | Task 4.2 §6.7 | VERIFIED |
| Hybrid foundation mappings | Task 4.2 §8.3 | VERIFIED |
| MOD-09 blocked | Task 4.1 MOD-09 | VERIFIED |
| No approved tiers | BRD §13, SRS §9.3 | VERIFIED |

---

## 9. Compliance and Restrictions

- ✅ No subscription tiers/pricing invented
- ✅ No ADR-003 topology assumed
- ✅ No Tryton `depends` pairs invented (GAP-001 preserved)
- ✅ Data_Flow not treated as technical activation prerequisite
- ✅ Healthcare RESEARCH_ONLY preserved (all industry modules blocked)
- ✅ MOD-09 Payroll blocked
- ✅ NGO discrepancy documented (not resolved)
- ✅ General Business evidence gap documented
- ✅ 65 capabilities claim qualified as self-disclaimed
- ✅ GAP identifiers namespaced per task
- ✅ No implementation code, SQL, or migrations
- ✅ Phase 4 planning scope only

---

**End of Document**  
*This is a planning artifact for architectural review. Industry package definitions are provisional pending Product Owner validation (OQ-001) and resolution of source discrepancies. Healthcare modules remain blocked pending compliance validation.*