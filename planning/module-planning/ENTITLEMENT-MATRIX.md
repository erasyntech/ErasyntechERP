# Entitlement Matrix
## Erasyntech ERP — Task 4.4 Step 2 Deliverable

**Date:** 2026-12-03  
**Status:** PLANNING ARTIFACT — DRAFT  
**Phase:** 4 — Module Planning  
**Task:** 4.4 Step 2 — Module Activation & Entitlement Planning  

---

## 1. Purpose and Scope

This document defines the **subscription plan × module eligibility matrix** for the Erasyntech ERP platform, mapping which modules are entitled under which subscription tiers.

**Sources:** SRS FR-031, FR-037, FR-039; BRD BR-008, BRule-002; ADR-001; Task 4.1/4.2 module catalogs.

**Critical Constraints:**
- **No subscription tiers approved** — BRD §13, SRS §9.3: "Optional industry-specific features may be scheduled for later releases"
- **OQ-001 open** — Industry research validation pending
- **Matrix is a planning proposal** — requires Product Owner approval before implementation

---

## 2. Entitlement Model Architecture

### 2.1 Three-Layer Entitlement Model

```
┌─────────────────────────────────────────────────────────────┐
│                    SUBSCRIPTION PLAN                        │
│  (Central SaaS Control DB: subscription_plan table)        │
│  Defines: Base modules + Optional modules + Limits         │
└─────────────────────┬───────────────────────────────────────┘
                      │ 1:N
                      ▼
┌─────────────────────────────────────────────────────────────┐
│                  MODULE ENTITLEMENT                         │
│  (Central SaaS Control DB: module_entitlement table)       │
│  Per-tenant: module_id + entitled (Y/N) + feature_flags    │
└─────────────────────┬───────────────────────────────────────┘
                      │ 1:1 (per tenant DB)
                      ▼
┌─────────────────────────────────────────────────────────────┐
│                   MODULE ACTIVATION                         │
│  (Tenant DB: ir.module table via Tryton)                   │
│  Runtime state: active/inactive; Tryton dependency resolve │
└─────────────────────────────────────────────────────────────┘
```

### 2.2 Key Distinctions (Per Step 1 Reconciliation)

| Layer | Managed By | Scope | SRS Reference |
|-------|------------|-------|---------------|
| **Subscription Plan** | Platform Admin | Commercial product catalog | FR-037 |
| **Module Entitlement** | Platform Admin / Automated | Per-tenant permitted modules | FR-037, FR-039 |
| **Module Enablement** | Platform / Customer Admin | Per-tenant enabled flag | FR-034 ("not enabled **or** entitled") |
| **Module Activation** | Customer / Automated | Per-tenant DB `ir.module` state | FR-033, FR-035 |

**Enforcement:** FR-034 — "prevent access to modules that are not enabled **or** entitled" — both checks required.

---

## 3. Proposed Subscription Tiers (Planning Proposal Only)

**⚠️ NOT APPROVED — For architectural planning only. BRD §13 and SRS §9.3 explicitly defer tier definitions.**

| Tier | Code | Target | Base Modules Included | Optional Add-ons | Industry Packages |
|------|------|--------|----------------------|------------------|-------------------|
| **Starter** | `starter` | Small business / General | Common Core (8) + Common Supporting (3) | Industry-Specific (max 2) | One industry package |
| **Professional** | `professional` | Growing business | Starter + Optional/Advanced (3) | Industry-Specific (max 5), Custom (max 2) | One industry + cross-industry |
| **Enterprise** | `enterprise` | Large / Multi-entity | Professional + all Industry-Specific | Unlimited Custom, Priority Support | All industries |
| **Platform** | `platform` | SaaS internal | All modules (MOD-17 always) | N/A | N/A |

**Notes:**
- "Common Core (8)" = MOD-01, 02, 03, 04, 05, 11, 12, 18 (Task 4.1 verified)
- "Common Supporting (3)" = MOD-08, MOD-16, MOD-20 (Task 4.1 inferred)
- "Optional/Advanced (3)" = MOD-07, MOD-14, MOD-19 (Task 4.1 proposed/inferred)
- "Industry-Specific (4)" = MOD-06, MOD-10, MOD-13, MOD-15 (Task 4.1 proposed)
- MOD-09 Payroll = **BLOCKED** (Unresolved)
- MOD-17 Notifications = Platform tier only (Custom SaaS infrastructure)

---

## 4. Module Entitlement Matrix

### 4.1 By Module (MOD-01 through MOD-20)

| MOD-ID | Module Name | Classification | Starter | Professional | Enterprise | Platform | Notes |
|--------|-------------|----------------|---------|--------------|------------|----------|-------|
| MOD-01 | Accounting & Finance | Common Core ✅ | ✅ Base | ✅ Base | ✅ Base | ✅ Base | Universal; tax jurisdiction = custom |
| MOD-02 | Sales Management | Common Core ✅ | ✅ Base | ✅ Base | ✅ Base | ✅ Base | Universal; CRM pipeline = custom |
| MOD-03 | Purchase & Procurement | Common Core ✅ | ✅ Base | ✅ Base | ✅ Base | ✅ Base | Universal |
| MOD-04 | Inventory & Warehouse | Common Core ✅ | ✅ Base | ✅ Base | ✅ Base | ✅ Base | Universal |
| MOD-05 | Product & Service Mgmt | Common Core ✅ | ✅ Base | ✅ Base | ✅ Base | ✅ Base | Universal |
| MOD-06 | CRM | Industry Candidate 📋 | ⚠️ Opt | ✅ Opt | ✅ Opt | ✅ Base | Validation required (Task 2.3) |
| MOD-07 | Human Resources | Optional/Advanced ⚠️ | ❌ | ✅ Opt | ✅ Opt | ✅ Base | No official Tryton payroll/HR suite |
| MOD-08 | Employee Attendance & Leave | Common Supporting 🔄 | ✅ Base | ✅ Base | ✅ Base | ✅ Base | Attendance verified; leave = custom |
| MOD-09 | Payroll | **UNRESOLVED ❓** | ❌ **BLOCKED** | ❌ **BLOCKED** | ❌ **BLOCKED** | ❌ **BLOCKED** | No evidence; must not rely upon |
| MOD-10 | Asset Management | Industry Candidate 📋 | ⚠️ Opt | ✅ Opt | ✅ Opt | ✅ Base | Validation required |
| MOD-11 | Project & Task Mgmt | Common Core ✅ | ✅ Base | ✅ Base | ✅ Base | ✅ Base | Universal |
| MOD-12 | Timesheet Management | Common Core ✅ | ✅ Base | ✅ Base | ✅ Base | ✅ Base | Universal |
| MOD-13 | Manufacturing & Production | Industry Candidate 📋 | ⚠️ Mfg | ✅ Mfg | ✅ Opt | ✅ Base | Basic Tryton `production`; advanced = custom |
| MOD-14 | Quality Management | Optional/Advanced ⚠️ | ❌ | ✅ Opt | ✅ Opt | ✅ Base | No native Tryton module verified |
| MOD-15 | Document Management | Industry Candidate 📋 | ⚠️ Opt | ✅ Opt | ✅ Opt | ✅ Base | Unverified Tryton modules |
| MOD-16 | Reporting & Analytics | Common Supporting 🔄 | ✅ Base | ✅ Base | ✅ Base | ✅ Base | Tryton reports; dashboards = custom |
| MOD-17 | Notifications & Communication | Custom SaaS 🛠️ | ❌ | ❌ | ❌ | ✅ Base | Platform infrastructure |
| MOD-18 | User, Role & Permission Mgmt | Common Core ✅ | ✅ Base | ✅ Base | ✅ Base | ✅ Base | 5-level AC; tenant RBAC = custom |
| MOD-19 | Workflow & Approval Mgmt | Optional/Advanced ⚠️ | ❌ | ✅ Opt | ✅ Opt | ✅ Base | Complete workflow product not verified |
| MOD-20 | Import, Export & Data Mgmt | Common Supporting 🔄 | ✅ Base | ✅ Base | ✅ Base | ✅ Base | Full suite = custom project |

**Legend:** ✅ = Included/Entitled; ⚠️ = Conditional/Optional; ❌ = Not entitled; Mfg = Manufacturing industry only; Opt = Optional add-on; **BLOCKED** = No activation permitted.

### 4.2 By Industry Package (Task 4.2 Mappings)

**⚠️ Task 4.2 claims 65 capabilities but self-disclaims "Unverified / Not Reproducible." Industry mappings below are planning proposals.**

| Industry | Industry ID | Base Tier | Auto-Activated Modules | Eligible Optional Modules | Healthcare Note |
|----------|-------------|-----------|------------------------|---------------------------|-----------------|
| Manufacturing | MANU-01 | Professional | MOD-13 (Production) | MOD-06, 10, 14, 15, 19 | — |
| Education | EDU-01 | Professional | MOD-06? (SIS), MOD-07? (HR) | MOD-10, 14, 15, 19 | — |
| Retail & Trading | RET-01 | Professional | POS, Barcode, Real-Time (Custom) | MOD-06, 10, 14, 15, 19 | — |
| NGO & Non-profit | NGO-01 | Professional | Fund Accounting (Custom) | MOD-06, 07, 10, 14, 15, 19 | — |
| Healthcare | HEA-01 | **RESEARCH_ONLY** | **NONE** | **NONE** | No activation until validated |
| Services & Corporate | SER-01 | Professional | Project Billing (Custom) | MOD-06, 07, 10, 14, 15, 19 | — |
| General Business | GEN-01 | Starter | Common Core only | Common Supporting | Common Core applicability = evidence gap |

**Key:**
- "Auto-Activated" = activated during ADR-001 Step 5 provisioning
- "Eligible Optional" = customer may activate via ADR-001 Step 6
- Healthcare: **All industry modules BLOCKED** per Task 4.2 §6.5 RESEARCH_ONLY disclaimer

---

## 5. Feature Flags and Limits (Per Module)

| Module | Feature Flags (Proposed) | Limits (Proposed) |
|--------|-------------------------|-------------------|
| MOD-01 Accounting | multi_currency, multi_company, tax_jurisdiction | Companies per tenant, fiscal years |
| MOD-02 Sales | crm_pipeline, subscription_billing, portal | Sales orders/month, customer records |
| MOD-03 Purchase | approval_workflow, vendor_portal | Purchase orders/month, vendors |
| MOD-04 Inventory | multi_warehouse, lots_serials, forecasting | Warehouses, stock moves/month |
| MOD-05 Products | variants, kits, configurator | Product variants, BOM levels |
| MOD-06 CRM | lead_scoring, campaign_mgmt, segmentation | Leads, contacts, campaigns |
| MOD-13 Manufacturing | mrp, routing, work_centers, subcontracting | Work orders/month, BOM complexity |
| MOD-18 Access Control | custom_roles, record_rules, field_acl | Roles, groups, rules per tenant |

**Note:** Feature flags and limits are **planning proposals** — not approved. Final definitions require Product Owner decision on subscription tiers.

---

## 6. Central SaaS Control DB Entitlement Schema (Design)

Per ADR-002: "Central SaaS Control Database will manage: Module Entitlements"

### 6.1 `subscription_plan` Table

| Column | Type | Description |
|--------|------|-------------|
| `plan_id` | UUID | Primary key |
| `plan_code` | VARCHAR(50) | Unique code (e.g., 'starter', 'professional') |
| `plan_name` | VARCHAR(100) | Display name |
| `description` | TEXT | Plan description |
| `base_module_ids` | UUID[] | Array of MOD-IDs included by default |
| `optional_module_ids` | UUID[] | Array of MOD-IDs available as add-ons |
| `industry_packages` | JSONB | Industry → module mappings |
| `feature_flags` | JSONB | Plan-level feature flags |
| `limits` | JSONB | Plan-level limits (quotas, rates) |
| `is_active` | BOOLEAN | Plan available for sale |
| `created_at` | TIMESTAMPTZ | Audit |
| `updated_at` | TIMESTAMPTZ | Audit |

### 6.2 `module_entitlement` Table

| Column | Type | Description |
|--------|------|-------------|
| `entitlement_id` | UUID | Primary key |
| `tenant_id` | UUID | FK → `tenant_registry` |
| `module_id` | UUID | FK → `module_registry` (MOD-01–20) |
| `entitled` | BOOLEAN | Whether tenant may activate |
| `source` | VARCHAR(20) | 'plan' \| 'addon' \| 'custom' \| 'trial' |
| `valid_from` | TIMESTAMPTZ | Entitlement start |
| `valid_until` | TIMESTAMPTZ | Entitlement expiry (nullable) |
| `feature_flags` | JSONB | Tenant-specific overrides |
| `limits` | JSONB | Tenant-specific overrides |
| `created_by` | UUID | Platform admin user |
| `created_at` | TIMESTAMPTZ | Audit |
| `updated_at` | TIMESTAMPTZ | Audit |

### 6.3 `module_registry` Table (FR-030)

| Column | Type | Description |
|--------|------|-------------|
| `module_id` | UUID | Primary key (maps to MOD-01–20) |
| `module_code` | VARCHAR(20) | e.g., 'MOD-01' |
| `module_name` | VARCHAR(100) | Display name |
| `classification` | VARCHAR(30) | Per Task 4.1 classification |
| `tryton_module_name` | VARCHAR(50) | Tryton module name (e.g., 'account') |
| `is_custom_saas` | BOOLEAN | True if 100% Custom SaaS |
| `activation_priority` | INTEGER | Order for bulk activation |
| `is_healthcare_research_only` | BOOLEAN | True for Healthcare-blocked modules |
| `status` | VARCHAR(20) | 'available' \| 'deprecated' \| 'blocked' |

---

## 7. Entitlement Enforcement Rules

### 7.1 Enforcement Points

| Check Point | Layer | Rule |
|-------------|-------|------|
| **API Gateway / Router** | Platform | Reject requests to non-entitled modules (FR-034, SC-009) |
| **Tryton RPC Dispatch** | Tenant DB | Validate `ir.module` state = active before dispatch |
| **UI Navigation** | Frontend | Hide menu items for non-entitled modules |
| **Report Generation** | Tenant DB | Filter data by entitled modules only |
| **Background Jobs** | Tenant DB | Skip jobs for non-activated modules |

### 7.2 Enforcement Location (Per Step 1 Reconciliation)

**ADR-002 states Central Control DB *manages* entitlements. Enforcement location is undecided (ADR-003 Proposed).**

| Architecture Option | Entitlement Check Location | Status |
|---------------------|---------------------------|--------|
| Shared App Server | Middleware layer (router) | Plausible |
| Dedicated App Server | Per-tenant middleware | Plausible |
| Hybrid | Configurable per deployment | Plausible |
| **Decision** | **PENDING ADR-003** | **Proposed** |

---

## 8. Subscription Lifecycle and Entitlement Changes

| Event | Entitlement Action | Activation Impact |
|-------|-------------------|-------------------|
| **Subscription Created** | Create `module_entitlement` rows for base modules | Auto-activate base modules (provisioning) |
| **Plan Upgrade** | Add new base modules; extend optional eligibility | Activate new base modules; optional = customer choice |
| **Plan Downgrade** | Revoke entitlements no longer in plan | Deactivate revoked modules (with data retention policy) |
| **Add-on Purchase** | Add `module_entitlement` row (source='addon') | Customer may activate |
| **Add-on Cancellation** | Set `valid_until` = now; `entitled` = false | Deactivate at expiry |
| **Subscription Expired** | Set all `entitled` = false | Deactivate all modules |
| **Subscription Renewed** | Extend `valid_until`; restore entitlements | Reactivate previously active modules |

---

## 9. Unresolved Decisions and Open Questions

| ID | Question | Impact on Matrix |
|----|----------|------------------|
| **OQ-001** | Industry research validation | Industry package mappings provisional |
| **OQ-007** | Tryton version selection | Module availability per version unknown |
| **BRD §13** | Subscription tiers/pricing | Entire tier structure unapproved |
| **ADR-003** | App server topology | Enforcement implementation varies |
| **GAP-001** | Technical activation dependencies | Cannot validate dependency-based entitlement rules |
| **MOD-09** | Payroll status | Row blocked indefinitely |
| **Healthcare** | Compliance validation | All healthcare modules blocked |

---

## 10. Traceability

| Matrix Element | Source | Classification |
|----------------|--------|----------------|
| Three-layer model (Plan/Entitlement/Enablement/Activation) | FR-034, FR-037, FR-039, BRule-002, ADR-001 | VERIFIED |
| Subscription plan → module mapping | FR-037 | VERIFIED (requirement) |
| Module entitlement per tenant | FR-037, FR-039, ADR-002 | VERIFIED |
| Enforcement: not enabled OR entitled | FR-034 | VERIFIED |
| Central Control DB manages entitlements | ADR-002 | VERIFIED |
| Enforcement location undecided | ADR-003 Proposed | VERIFIED |
| Module classifications (MOD-01–20) | Task 4.1 §6, §7 | VERIFIED |
| Industry package mappings | Task 4.2 §6.1–§6.7, §8.3 | INFERRED (source self-disclaims) |
| Healthcare RESEARCH_ONLY block | Task 4.2 §6.5, Product Vision §4.4 | VERIFIED |
| MOD-09 blocked | Task 4.1 MOD-09 classification | VERIFIED |
| 65 capabilities claim | Task 4.2 Executive Summary | UNRESOLVED (self-disclaimed) |
| No approved tiers | BRD §13, SRS §9.3 | VERIFIED |

---

## 11. Compliance and Restrictions

- ✅ No subscription tiers/pricing approved (explicitly noted as proposals)
- ✅ No ADR-003 topology assumed (enforcement location = pending)
- ✅ No Tryton `depends` pairs invented (GAP-001 preserved)
- ✅ Data_Flow not treated as technical activation prerequisite
- ✅ Healthcare RESEARCH_ONLY preserved (all modules blocked)
- ✅ MOD-09 Payroll blocked
- ✅ GAP identifiers namespaced per task
- ✅ No implementation code, SQL, or migrations
- ✅ Phase 4 planning scope only

---

**End of Document**  
*This is a planning artifact for architectural review. Not approved for implementation. Subscription tiers require Product Owner approval per BRD §13 and SRS §9.3.*