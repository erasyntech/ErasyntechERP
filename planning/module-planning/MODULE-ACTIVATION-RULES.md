# Module Activation Rules Document
## Erasyntech ERP — Task 4.4 Step 2 Deliverable

**Date:** 2026-12-03  
**Status:** PLANNING ARTIFACT — DRAFT  
**Phase:** 4 — Module Planning  
**Task:** 4.4 Step 2 — Module Activation & Entitlement Planning  

---

## 1. Purpose and Scope

This document defines the **policy rules for module activation** in the Erasyntech ERP multi-tenant SaaS platform. It addresses:

- **When** modules may be technically activated per tenant
- **How** activation prerequisites are validated
- **Version constraints** for Tryton module compatibility
- **Lifecycle states** and transitions

**Out of scope:** Subscription pricing, industry package finalization, ADR-003 topology selection, physical database schemas, implementation code.

---

## 2. Authoritative Sources

| Source | Reference |
|--------|-----------|
| SRS v0.2 | FR-030–FR-035 (Module Management), FR-036–FR-040 (Subscription Management) |
| BRD v0.2 | BR-005 (Optional module activation), BR-008 (Subscription management), BRule-002, BRule-004 |
| ADR-001 | Hybrid Onboarding Model (Accepted) |
| ADR-002 | Database per Customer (Accepted) |
| ADR-003 | Application Server Architecture (Proposed) |
| Task 4.1 | MOD-01–MOD-20 catalog, classifications, Tryton-native vs Custom SaaS |
| Task 4.2 | 7 industries, 65 capabilities (self-disclaimed unverified), Healthcare RESEARCH_ONLY |
| Task 4.3 | 62 REL records; 52 Unknown technical activation; GAP-001 (no pair-level `tryton.cfg depends` evidence) |
| Tryton Research | §5 Module system (`tryton.cfg depends`, `ir.module`, activation mechanism) |

---

## 3. Core Definitions

| Term | Definition |
|------|------------|
| **Module Availability** | Module package exists in Tryton/server distribution (Tryton capability; verified) |
| **Module Installation** | `trytond-admin --activate-dependencies` or equivalent installs module into a tenant DB (Tryton capability; verified) |
| **Module Activation** | `ir.module` registry records module as `active` in a specific tenant DB; dependency resolution + version match completed (Tryton capability; verified) |
| **Module Entitlement** | Central SaaS Control DB records that a tenant's subscription plan permits this module (SRS FR-037, FR-039; requirement) |
| **Module Enablement** | Platform-level flag that module is turned on for a tenant (SRS FR-034: "not enabled **or** entitled" — separate from entitlement) |
| **Technical Activation Dependency** | Pair-level `tryton.cfg depends` declaration requiring Module A to be active before Module B can activate (GAP-001: **no evidence** for Erasyntech MOD-ID pairs) |

**Critical Distinction (per Step 1 reconciliation):**
- **Entitlement ≠ Enablement ≠ Activation** — three separate checks (SRS FR-034, ADR-001, BRule-002)
- **Data_Flow ≠ Technical Activation Prerequisite** — functional dependencies (Task 4.3) do not imply `tryton.cfg depends` (GAP-001)

---

## 4. Activation Prerequisites Policy

### 4.1 Mandatory Prerequisites (All Modules)

| Prerequisite | Description | Verification Point |
|--------------|-------------|-------------------|
| **Tenant Database Exists** | Target tenant DB provisioned and accessible | ADR-002; Central Control DB `tenant_registry` |
| **Subscription Active** | Tenant has valid, non-expired subscription | Central Control DB `subscription` table; FR-038 |
| **Module Entitled** | Tenant's subscription plan includes this module | Central Control DB `module_entitlement`; FR-037, FR-039 |
| **Platform Enablement** | Module not globally disabled by platform admin | Central Control DB `module_registry`; FR-030 |
| **Tryton Version Match** | Module version X.Y.* matches tenant's Tryton server major.minor | Tryton Research §5; enforced by `trytond-admin` |

### 4.2 Technical Activation Dependencies (Tryton `depends`)

**Current Evidence Status: GAP-001 — NO pair-level `tryton.cfg depends` evidence found for any Erasyntech MOD-ID pair.**

| Rule | Status | Rationale |
|------|--------|-----------|
| MOD-01 (Accounting) → MOD-02 (Sales) | **UNRESOLVED** | Task 4.1 §9.1 Row 1 documents data flow; no `tryton.cfg` evidence |
| MOD-04 (Inventory) → MOD-01 (Accounting) | **UNRESOLVED** | Task 4.1 §9.1 Row 2 documents data flow; `stock_account` module existence unverified (GAP-009) |
| MOD-18 (Access Control) → All Modules | **NOT A PREREQUISITE** | Task 4.3: Cross_Cutting_Enforcement; `technical_activation_dependency = Unknown` with explicit "not a prerequisite" note (V12) |
| Any MOD-ID pair | **UNRESOLVED** | GAP-001: No pair-level evidence in inspected documents |

**Policy:** Until GAP-001 is resolved with direct Tryton `tryton.cfg depends` evidence:
- Platform **must not assume** technical activation prerequisites between Erasyntech MOD-IDs
- Platform **must validate** Tryton's native dependency resolution at activation time (`trytond-admin --activate-dependencies`)
- Platform **must record** activation outcomes (success/failure) for future evidence building

### 4.3 Functional Dependencies (Data_Flow / Data_Consumption)

Task 4.3 documents 45 functional relationships (37 Data_Flow + 8 Data_Consumption). These represent **data movement patterns**, not technical activation prerequisites.

| Functional Dependency | Activation Policy |
|----------------------|-------------------|
| Producer → Consumer data flow | **No activation block** — consumer module may activate without producer; runtime data may be empty |
| Consumer ← Producer data consumption | **No activation block** — reporting/import modules may activate without source modules; runtime results may be empty |
| Cross_Cutting_Enforcement (MOD-18) | **Not an activation prerequisite** — access control enforced at runtime, not activation time |

---

## 5. Version Constraints

| Constraint | Rule | Source |
|------------|------|--------|
| **Tryton Series Match** | Module version X.Y.* must match Tryton server major.minor version exactly | Tryton Research §5 |
| **Module Series Consistency** | All activated modules in a tenant DB must share the same Tryton series | Tryton Research §5 |
| **Central Control DB Version** | Central DB schema version tracked independently; no Tryton version coupling | ADR-002 (separate database) |
| **Upgrade Path** | Module upgrades follow Tryton `activate_modules` / upgrade procedure per tenant DB | Tryton Research §5 |

**OQ-007:** Exact Tryton/Python/PostgreSQL versions not decided — version policy applies once versions are selected.

---

## 6. Activation Rules by Module Classification (Task 4.1)

### 6.1 Common Core Modules (8 modules: MOD-01, 02, 03, 04, 05, 11, 12, 18)

| Rule | Description |
|------|-------------|
| **Default Entitlement** | Included in all industry base packages per ADR-001; entitled by default for all valid subscriptions |
| **Activation Timing** | Activated during initial tenant provisioning (Step 5 of ADR-001 workflow) |
| **Deactivation** | Not permitted while subscription active (core platform requirement) |
| **Dependencies** | UNRESOLVED (GAP-001) — rely on Tryton native resolution |

### 6.2 Common Supporting Modules (3 modules: MOD-08, MOD-16, MOD-20)

| Rule | Description |
|------|-------------|
| **Entitlement** | Included in base packages where applicable (Task 4.2 industry mappings) |
| **Activation** | On-demand during onboarding or later via customer selection (ADR-001 Step 6) |
| **Deactivation** | Permitted if no dependent modules active (UNRESOLVED: no pair-level evidence) |

### 6.3 Industry-Specific Candidate Modules (4 modules: MOD-06, MOD-10, MOD-13, MOD-15)

| Rule | Description |
|------|-------------|
| **Entitlement** | Only for tenants in applicable industries (Task 4.2 mappings) |
| **Activation** | Customer selection during onboarding (ADR-001 Step 6) or post-onboarding |
| **Healthcare (MOD-13, MOD-15)** | **RESEARCH_ONLY** — no activation permitted until compliance validated (Task 4.2 §6.5) |

### 6.4 Optional/Advanced Modules (3 modules: MOD-07, MOD-14, MOD-19)

| Rule | Description |
|------|-------------|
| **Entitlement** | Requires explicit subscription plan inclusion or add-on purchase |
| **Activation** | Customer-initiated; dependency validation required (FR-033) |
| **Deactivation** | Permitted with data retention policy (OQ-015 open) |

### 6.5 Custom SaaS Platform Capability (1 module: MOD-17)

| Rule | Description |
|------|-------------|
| **Entitlement** | Platform-level; not customer-selectable |
| **Activation** | Always active for all tenants (platform infrastructure) |
| **Deactivation** | Not applicable |

### 6.6 Unresolved Module (1 module: MOD-09 Payroll)

| Rule | Description |
|------|-------------|
| **Entitlement** | **BLOCKED** — no activation permitted until Task 4.1 validation complete |
| **Reason** | Task 4.1: "No evidence in this pass; must not rely upon" (Unresolved/Unverified) |

---

## 7. Industry Package Activation Rules

Per ADR-001 Hybrid Onboarding and Task 4.2 research:

| Industry | Base Package Modules (Common Core) | Industry-Specific Core | Activation Rule |
|----------|-----------------------------------|------------------------|-----------------|
| Manufacturing | 7 core | MOD-13 (Production Orders) | MOD-13 auto-activated with industry selection |
| Education | 3 core | MOD-06? (SIS), MOD-07? (HR) | Per Task 4.2 §6.2; MOD-06 validation required |
| Retail & Trading | 4 core | POS, Barcode, Real-Time Inv | Industry-specific modules auto-activated |
| NGO & Non-profit | 2 core | Fund Accounting (Custom) | Custom SaaS modules; no Tryton native |
| Healthcare | 3 core | **NONE** — RESEARCH_ONLY | **No industry modules activated** until validated |
| Services & Corporate | 4 core | Project/Time/Billing (Custom) | Custom SaaS modules per Task 4.2 §6.6 |
| General Business | Common Core only | None | Only Common Core activated |

**Note:** Task 4.2 claims 65 unique capabilities but **self-disclaims as "Unverified / Not Reproducible"**. Industry package definitions above are **planning proposals** pending Product Owner validation (OQ-001).

---

## 8. Activation Lifecycle State Machine

```
┌─────────────┐     Entitled      ┌─────────────┐     Validated      ┌──────────────┐
│  AVAILABLE  │ ────────────────► │  ENTITLED   │ ────────────────►  │  ACTIVATED   │
│  (Registry) │   (Subscription)  │  (Central   │   (Dependencies,   │  (ir.module  │
│             │                   │   Control)  │    Version Match)  │   = active)  │
└─────────────┘                   └─────────────┘                    └──────┬───────┘
                                                                           │
                      ┌────────────────────────────────────────────────────┘
                      │ Deactivated
                      ▼
              ┌───────────────┐
              │  DEACTIVATED  │
              │ (ir.module    │
              │  = inactive)  │
              └───────────────┘
```

### State Transitions and Validation Rules

| Transition | Trigger | Validation Rules | Authority |
|------------|---------|------------------|-----------|
| AVAILABLE → ENTITLED | Subscription plan assignment | Plan active; module in plan; tenant DB provisioned | Central Control DB |
| ENTITLED → ACTIVATED | Customer activation request (UI/API) | All §4.1 prerequisites met; Tryton `depends` resolution succeeds; version match | Tenant DB (`trytond-admin`) |
| ACTIVATED → DEACTIVATED | Customer deactivation request | No active dependent modules (UNRESOLVED); data retention policy (OQ-015) | Tenant DB (`trytond-admin`) |
| DEACTIVATED → ENTITLED | Customer re-activation request | Re-validate §4.1 prerequisites; Tryton upgrade path | Tenant DB |
| ENTITLED → AVAILABLE | Subscription downgrade/cancellation | Module removed from entitlement; deactivate if active | Central Control DB |

---

## 9. Error Handling and Edge Cases

| Scenario | Policy |
|----------|--------|
| **Tryton `depends` resolution fails** | Activation blocked; error logged; customer notified; Central Control DB entitlement unchanged |
| **Version mismatch** | Activation blocked; module marked `incompatible` in tenant DB; requires version alignment |
| **Subscription expires mid-activation** | Activation rolls back; module remains `inactive`; entitlement revoked |
| **Concurrent activation requests** | Central Control DB serializes per tenant; idempotent activation requests |
| **Partial activation (some modules fail)** | Atomic per-module; successful activations commit; failed modules remain `inactive` |
| **MOD-18 (Access Control) activation** | Always activated first (platform requirement); not customer-controllable |

---

## 10. Unresolved Decisions and Dependencies

| ID | Decision | Blocking Factor |
|----|----------|-----------------|
| **GAP-001** | Technical activation prerequisite graph | No pair-level `tryton.cfg depends` evidence |
| **OQ-007** | Tryton version selection | Version constraints policy depends on this |
| **OQ-015** | Data retention / RPO-RTO | Deactivation policy incomplete |
| **ADR-003** | Application server topology | Affects activation implementation (shared vs dedicated) |
| **OQ-001** | Industry package validation | Industry-specific activation rules provisional |
| **MOD-09** | Payroll module status | Blocked until Task 4.1 validation |

---

## 11. Traceability

| Rule | Source Requirement | Classification |
|------|-------------------|----------------|
| Prerequisites §4.1 | FR-030, FR-032, FR-033, FR-034, FR-036–FR-040 | VERIFIED |
| Entitlement ≠ Enablement ≠ Activation | FR-034, BRule-002, ADR-001 | VERIFIED |
| GAP-001 = no technical activation graph | Task 4.3 V7, V12, V13 | VERIFIED |
| Data_Flow ≠ activation prerequisite | Task 4.3 Validation V7 | VERIFIED |
| Industry package mappings | Task 4.2 §6.1–§6.7 | INFERRED (source self-disclaims) |
| Healthcare RESEARCH_ONLY | Task 4.2 §6.5, Product Vision §4.4 | VERIFIED |
| MOD-09 blocked | Task 4.1 MOD-09 classification | VERIFIED |
| Version constraints | Tryton Research §5 | VERIFIED |
| Central Control DB manages entitlements | ADR-002 | VERIFIED |
| Enforcement location undecided | ADR-003 Proposed | VERIFIED |

---

## 12. Compliance and Restrictions

- ✅ No subscription tiers/pricing invented
- ✅ No ADR-003 topology assumed
- ✅ No Tryton `depends` pairs invented (GAP-001 preserved)
- ✅ Data_Flow not treated as technical activation prerequisite
- ✅ Healthcare RESEARCH_ONLY preserved
- ✅ MOD-09 blocked
- ✅ GAP identifiers namespaced per task
- ✅ No implementation code, SQL, or migrations
- ✅ Phase 4 planning scope only

---

**End of Document**  
*This is a planning artifact for architectural review. Not approved for implementation.*