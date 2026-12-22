# Activation Lifecycle State Machine
## Erasyntech ERP — Task 4.4 Step 2 Deliverable

**Date:** 2026-12-03  
**Status:** PLANNING ARTIFACT — DRAFT  
**Phase:** 4 — Module Planning  
**Task:** 4.4 Step 2 — Module Activation & Entitlement Planning  

---

## 1. Purpose and Scope

This document defines the **state machine for module activation lifecycle** in the Erasyntech ERP platform, covering states, transitions, validation rules, and cross-system synchronization between the Central SaaS Control Database and tenant Tryton databases.

**Sources:** SRS FR-033, FR-034, FR-035, FR-039; ADR-001, ADR-002; Task 4.1/4.3 module dependencies; Tryton Capability Research §5.

**Critical Constraints:**
- **GAP-001:** No pair-level technical activation dependencies validated
- **ADR-003 Proposed:** Enforcement implementation varies by topology; **enforcement location undecided** (tenant DB vs app layer vs both)
- **OQ-015:** Retention/RPO-RTO not defined
- **Healthcare RESEARCH_ONLY:** State machine excludes Healthcare industry modules

---

## 2. State Definitions

### 2.1 Central Control DB State (Entitlement Perspective)

| State | Code | Description | Terminal? |
|-------|------|-------------|-----------|
| **AVAILABLE** | `available` | Module exists in registry; not entitled to this tenant | No |
| **ENTITLED** | `entitled` | Tenant's subscription permits this module; not yet activated | No |
| **ACTIVATION_REQUESTED** | `activation_requested` | Customer requested activation; validation pending | No |
| **ACTIVATING** | `activating` | Technical activation in progress in tenant DB | No |
| **ACTIVE** | `active` | Module activated in tenant DB (`ir.module` = active); synced | No |
| **DEACTIVATION_REQUESTED** | `deactivation_requested` | Customer requested deactivation; validation pending | No |
| **DEACTIVATING** | `deactivating` | Technical deactivation in progress | No |
| **INACTIVE** | `inactive` | Module deactivated in tenant DB; entitlement may remain | No |
| **ENTITLEMENT_REVOKED** | `entitlement_revoked` | Subscription change removed entitlement; module deactivated | No |
| **BLOCKED** | `blocked` | Module blocked (Healthcare, MOD-09, version incompatible) | Yes* |
| **FAILED** | `failed` | Activation/deactivation failed; manual intervention needed | No |

*Terminal for Healthcare/MOD-09 unless unblocked by Product Owner.

### 2.2 Tenant DB State (Tryton `ir.module` Perspective)

| Tryton State | Description | Maps To Central |
|--------------|-------------|-----------------|
| `to activate` | Module installed, pending activation | `ACTIVATING` |
| `to upgrade` | Module upgrade pending | `ACTIVATING` |
| `to remove` | Module deactivation pending | `DEACTIVATING` |
| `active` | Module fully active | `ACTIVE` |
| `inactive` | Module not active | `INACTIVE` / `ENTITLED` |

---

## 3. State Machine Diagram

```
┌─────────────┐
│  AVAILABLE  │ ◄──────────────────────────────────────────────────┐
└──────┬──────┘                                                    │
       │ Entitled (sub create/upgrade)                             │
       ▼                                                           │
┌─────────────┐                                                    │
│  ENTITLED   │ ◄──────────────────────────────────────────────────┤
└──────┬──────┘                                                    │
       │ Activation Request (customer/API)                         │
       ▼                                                           │
┌─────────────────────┐                                           │
│ ACTIVATION_REQUESTED│                                           │
└────────┬────────────┘                                           │
         │ Validate Prerequisites (§4.1 MODULE-ACTIVATION-RULES)   │
         ▼                                                         │
┌─────────────┐     Tryton Activation                              │
│  ACTIVATING  │ ──────────────────────────────────────────────────┤
└──────┬──────┘     (trytond-admin --activate-dependencies)       │
       │ Success                                                    │
       ▼                                                           │
┌──────────┐     Sync to Central                                    │
│  ACTIVE  │ ◄────────────────────────────────────────────────────┤
└────┬─────┘                                                         │
     │                                                              │
     │ Deactivation Request                                          │
     ▼                                                              │
┌────────────────────────┐                                          │
│ DEACTIVATION_REQUESTED │                                          │
└───────────┬────────────┘                                          │
            │ Validate (no dependent modules active)                │
            ▼                                                       │
      ┌───────────┐     Tryton Deactivation                          │
      │ DEACTIVATING│ ───────────────────────────────────────────────┤
      └─────┬─────┘                                                 │
            │ Success                                               │
            ▼                                                       │
      ┌──────────┐     Sync to Central                              │
      │ INACTIVE │ ◄───────────────────────────────────────────────┤
      └────┬─────┘                                                 │
           │                                                       │
           │ Re-activation Request                                 │
           └──────────────────────────────────────────────────────┘
```

### 3.1 Subscription-Driven Transitions

```
SUBSCRIPTION EVENTS (Central DB) → MODULE ENTITLEMENT STATE CHANGES

Plan Upgrade:        ENTITLED → ACTIVATION_REQUESTED (for new base modules)
Plan Downgrade:      ACTIVE/ENTITLED → DEACTIVATION_REQUESTED (for removed modules)
Add-on Purchase:     AVAILABLE → ENTITLED → ACTIVATION_REQUESTED
Add-on Cancellation: ACTIVE/ENTITLED → DEACTIVATION_REQUESTED
Subscription Expiry: ALL → ENTITLEMENT_REVOKED → DEACTIVATION_REQUESTED
Subscription Renew:  ENTITLEMENT_REVOKED → ENTITLED → ACTIVATION_REQUESTED
```

---

## 4. Transition Validation Rules

### 4.1 AVAILABLE → ENTITLED

| Trigger | Validation | Authority |
|---------|------------|-----------|
| Subscription created | Plan active; module in `plan.base_module_ids` | Central DB |
| Plan upgrade | New plan includes module; tenant status = active | Central DB |
| Add-on purchased | Payment confirmed; module in `plan.optional_module_ids` | Central DB |
| Industry package assigned | Module in package `auto_activate` list | Central DB |

**Blocked if:** `module_registry.status != 'available'` OR `is_healthcare_research_only = true`

### 4.2 ENTITLED → ACTIVATION_REQUESTED

| Trigger | Validation | Authority |
|---------|------------|-----------|
| Customer UI/API request | Module entitled; tenant DB provisioned; subscription active | Central DB |
| Auto-activate (provisioning) | Module in package `auto_activate`; initial setup | Provisioning Service |

**Blocked if:** Tenant status ≠ 'active' OR Subscription status ∉ {'active', 'trial'}

### 4.3 ACTIVATION_REQUESTED → ACTIVATING

| Validation Rule | Check | Source |
|-----------------|-------|--------|
| **Prerequisites Met** | All §4.1 MODULE-ACTIVATION-RULES prerequisites | Central DB |
| **Tryton Version Match** | Module version compatible with tenant Tryton series | Tenant DB |
| **Dependency Resolution** | `trytond-admin --activate-dependencies` dry-run succeeds | Tenant DB |
| **No Conflicts** | No mutually exclusive modules active | Central DB |

**Note on Dependencies (GAP-001):** No pair-level `tryton.cfg depends` evidence. Validation relies on Tryton's native resolution. Failures logged for evidence building.

### 4.4 ACTIVATING → ACTIVE

| Validation Rule | Check | Source |
|-----------------|-------|--------|
| **Tryton Success** | `ir.module` state = 'active' | Tenant DB |
| **Sync Confirmed** | Central `module_activation_sync` updated | Central DB |
| **Access Control** | MOD-18 permissions applied for module | Tenant DB |

### 4.5 ACTIVE → DEACTIVATION_REQUESTED

| Trigger | Validation | Authority |
|---------|------------|-----------|
| Customer request | Module not in plan base (or customer overrides) | Central DB |
| Plan downgrade | Module removed from new plan base | Central DB |
| Add-on cancellation | `valid_until` reached; `entitled` = false | Central DB |
| Subscription expiry | All modules → deactivation | Central DB |

**Blocked if (UNRESOLVED — GAP-001):** Dependent modules active (no technical dependency evidence to validate)

### 4.6 DEACTIVATION_REQUESTED → DEACTIVATING

| Validation Rule | Check | Source |
|-----------------|-------|--------|
| **No Hard Dependencies** | No modules requiring this one (UNRESOLVED) | Central DB |
| **Data Retention** | Retention policy acknowledged (OQ-015) | Central DB |
| **No Active Sessions** | No users actively using module | Tenant DB |

### 4.7 DEACTIVATING → INACTIVE

| Validation Rule | Check | Source |
|-----------------|-------|--------|
| **Tryton Success** | `ir.module` state = 'inactive' / 'to remove' | Tenant DB |
| **Sync Confirmed** | Central `module_activation_sync` updated | Central DB |

### 4.8 INACTIVE → ENTITLED (Re-activation)

| Trigger | Validation | Authority |
|---------|------------|-----------|
| Customer request | Module still entitled; subscription active | Central DB |
| Plan upgrade | Module re-added to base | Central DB |

**Note:** Same validation as ACTIVATION_REQUESTED → ACTIVATING

### 4.9 ENTITLED → AVAILABLE (Entitlement Revoked)

| Trigger | Validation | Authority |
|---------|------------|-----------|
| Plan downgrade | Module not in new plan | Central DB |
| Add-on cancelled | `valid_until` passed | Central DB |
| Subscription expired | All entitlements revoked | Central DB |

**Action:** If module was ACTIVE → DEACTIVATION_REQUESTED automatically

---

## 5. Error States and Recovery

### 5.1 FAILED State Transitions

| From State | Failure Cause | Recovery Action |
|------------|---------------|-----------------|
| ACTIVATING | Tryton dependency resolution failed | Log error; notify customer; remain ENTITLED; manual review |
| ACTIVATING | Version mismatch | Mark module `incompatible`; require version alignment |
| ACTIVATING | Tenant DB unavailable | Retry with backoff; alert ops |
| DEACTIVATING | Tryton removal failed | Log error; mark `deactivation_failed`; manual review |
| DEACTIVATING | Dependent data prevents removal | Soft deactivate (hide UI); mark `data_retention_pending` |

### 5.2 Drift Detection and Remediation

Per SRS FR-035, DR-005: Central DB tracks activation state; periodic sync required.

| Drift Type | Detection | Remediation |
|------------|-----------|-------------|
| **Central=ACTIVE, Tenant=INACTIVE** | Sync job compares states | Re-activate in tenant DB; alert |
| **Central=ENTITLED, Tenant=ACTIVE** | Sync job | Investigate: possible manual activation; reconcile |
| **Central=INACTIVE, Tenant=ACTIVE** | Sync job | Entitlement revoked but module still active → force deactivate |
| **Central=BLOCKED, Tenant=ACTIVE** | Sync job | Healthcare/MOD-09 activated in error → force deactivate; alert compliance |

**Sync Frequency:** Configurable (default: hourly); triggered on entitlement change.

---

## 6. Industry-Specific State Rules

### 6.1 Healthcare Modules (RESEARCH_ONLY)

| State | Rule |
|-------|------|
| **All Healthcare industry modules** | Permanently `BLOCKED` in `module_registry` |
| **Transition to ENTITLED** | **BLOCKED** — requires Product Owner + Legal approval |
| **Transition to ACTIVE** | **BLOCKED** — even if entitled |
| **Common Core modules** | Normal lifecycle (MOD-01, 04, 11, 18) |

### 6.2 MOD-09 Payroll (UNRESOLVED)

| State | Rule |
|-------|------|
| **MOD-09** | Permanently `BLOCKED` in `module_registry` |
| **Any activation transition** | **BLOCKED** — requires Task 4.1 validation completion |

### 6.3 General Business Evidence Gap

| Module | Rule |
|--------|------|
| Common Core modules | Normal lifecycle, but **per-module applicability for General Business is evidence gap** (Task 4.2 §6.7) |
| Activation allowed | Yes, but flagged for review |

---

## 7. Bulk Activation During Provisioning (ADR-001 Step 5)

### 7.1 Provisioning Sequence

```
1. Tenant DB created (PostgreSQL)
2. Tryton initialized (ir, res modules)
3. Common Core modules activated in priority order:
   a. MOD-18 (Access Control) — FIRST (platform requirement)
   b. MOD-01 (Accounting) — Foundation
   c. MOD-05 (Products) — Dependency for Sales/Purchase/Inventory
   d. MOD-04 (Inventory) — Dependency for Sales/Purchase
   e. MOD-02 (Sales), MOD-03 (Purchase) — Parallel
   f. MOD-11 (Projects), MOD-12 (Timesheet) — Parallel
   g. MOD-08 (Attendance), MOD-16 (Reporting), MOD-20 (Import/Export)
4. Industry-Specific Core modules (auto-activate per package)
5. Verify all activations successful
6. Mark tenant status = 'active'
```

### 7.2 Activation Priority (from `module_registry.activation_priority`)

| Priority | Modules | Rationale |
|----------|---------|-----------|
| 10 | MOD-18 | Access control foundation |
| 20 | MOD-01 | Accounting foundation |
| 30 | MOD-05 | Product master data |
| 40 | MOD-04 | Inventory (depends on Product) |
| 50 | MOD-02, MOD-03 | Sales/Purchase (depend on Product, Inventory, Accounting) |
| 60 | MOD-11, MOD-12 | Projects/Timesheet |
| 70 | MOD-08, MOD-16, MOD-20 | Supporting |
| 80 | Industry-Specific Core | Per package |
| 90 | Optional modules | Customer selection |

**Note:** Priority order is a **planning proposal** — actual order determined by Tryton's native dependency resolution (GAP-001).

---

## 8. Subscription Lifecycle Integration

| Subscription Event | Module State Impact | Automatic? |
|--------------------|---------------------|------------|
| **Trial Started** | Base modules → ENTITLED → ACTIVATION_REQUESTED | Yes |
| **Trial → Paid** | No change (modules remain) | N/A |
| **Plan Upgrade** | New base modules → ENTITLED → ACTIVATION_REQUESTED | Yes |
| **Plan Downgrade** | Removed base modules → DEACTIVATION_REQUESTED | Yes (with grace period) |
| **Add-on Purchase** | Module → ENTITLED → ACTIVATION_REQUESTED | Yes |
| **Add-on Cancel** | Module → DEACTIVATION_REQUESTED (at period end) | Yes |
| **Payment Failed** | Grace period → modules remain ACTIVE | Yes |
| **Subscription Cancelled** | All modules → ENTITLEMENT_REVOKED → DEACTIVATION_REQUESTED | Yes |
| **Subscription Reactivated** | Previous modules → ENTITLED → ACTIVATION_REQUESTED | Yes |

---

## 9. Audit and Compliance

### 9.1 Required Audit Fields (Per Transition)

| Field | Description |
|-------|-------------|
| `transition_id` | UUID |
| `tenant_id` | FK |
| `module_id` | FK |
| `from_state` | Previous state |
| `to_state` | New state |
| `trigger` | 'customer_request' \| 'subscription_change' \| 'provisioning' \| 'drift_remediation' \| 'manual' |
| `triggered_by` | User ID or system process |
| `validation_results` | JSONB (prerequisite checks passed/failed) |
| `tryton_operation_id` | Correlation ID for Tryton operation |
| `started_at` | Transition start |
| `completed_at` | Transition end |
| `error_details` | If failed |

### 9.2 Retention (OQ-015 Open)

| Record Type | Retention Period | Notes |
|-------------|------------------|-------|
| State transitions | TBD (OQ-015) | Minimum: subscription lifetime + legal hold |
| Drift detection logs | TBD | Minimum: 1 year |
| Failed activation logs | TBD | Minimum: 2 years for debugging |

---

## 10. Unresolved Decisions and Dependencies

| ID | Decision | Impact on State Machine |
|----|----------|------------------------|
| **GAP-001** | Technical activation dependencies | DEACTIVATION_REQUESTED validation blocked; priority order provisional |
| **OQ-007** | Tryton version | Version match validation; `module_registry.version_min/max` |
| **OQ-015** | Retention/RPO-RTO | Audit retention; deactivation data retention policy |
| **ADR-003** | App server topology | Where transition validation runs (Central vs Tenant middleware) |
| **OQ-001** | Industry validation | Industry package auto-activate lists provisional |
| **MOD-09** | Payroll validation | State machine excludes MOD-09 |
| **Healthcare** | Compliance | State machine blocks Healthcare industry modules |

---

## 11. Traceability

| State Machine Element | Source | Classification |
|----------------------|--------|----------------|
| States: Available → Entitled → Active → Inactive | FR-030, FR-032, FR-033, FR-034, FR-035 | VERIFIED |
| Entitlement vs Enablement vs Activation | FR-034, BRule-002, ADR-001 | VERIFIED |
| Dependency validation before activation | FR-033 | VERIFIED |
| Track activation/deactivation | FR-035, DR-005 | VERIFIED |
| Subscription enforces entitlements | FR-039, FR-037, FR-038 | VERIFIED |
| Upgrade/downgrade support | FR-040 | VERIFIED |
| Provisioning activates base modules | ADR-001 Step 5 | VERIFIED |
| Customer enables optional modules | ADR-001 Step 6 | VERIFIED |
| Tryton activation mechanism | Tryton Research §5 | VERIFIED |
| GAP-001 blocks dependency validation | Task 4.3 V7, V12, V13 | VERIFIED |
| Healthcare RESEARCH_ONLY blocks | Task 4.2 §6.5, Product Vision §4.4 | VERIFIED |
| MOD-09 blocked | Task 4.1 MOD-09 | VERIFIED |
| General Business evidence gap | Task 4.2 §6.7 | VERIFIED |

---

## 12. Compliance and Restrictions

- ✅ No subscription tiers/pricing invented
- ✅ No ADR-003 topology assumed (validation location = pending)
- ✅ No Tryton `depends` pairs invented (GAP-001 preserved)
- ✅ Data_Flow not treated as technical activation prerequisite
- ✅ Healthcare RESEARCH_ONLY preserved (state = BLOCKED)
- ✅ MOD-09 Payroll blocked
- ✅ No implementation code, SQL, or migrations
- ✅ Phase 4 planning scope only
- ✅ Audit fields defined but retention TBD (OQ-015)

---

**End of Document**  
*This is a planning artifact for architectural review. State machine implementation pending ADR-003, OQ-007, OQ-015, and GAP-001 resolution.*