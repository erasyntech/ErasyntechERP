# Central SaaS Control Database — Entitlement Schema Design
## Erasyntech ERP — Task 4.4 Step 2 Deliverable

**Date:** 2026-12-03  
**Status:** PLANNING ARTIFACT — DRAFT (CONCEPTUAL, NO SQL)  
**Phase:** 4 — Module Planning  
**Task:** 4.4 Step 2 — Module Activation & Entitlement Planning  

---

## 1. Purpose and Scope

This document defines the **conceptual schema design** for the Central SaaS Control Database entities related to module entitlements, subscription management, and tenant provisioning, per ADR-002.

**Sources:** ADR-002 (Accepted); SRS FR-030–FR-040, DR-004, DR-005; Task 4.1/4.2/4.3 module catalogs; Step 1 Reconciliation (FIND-008).

**Critical Constraints:**
- **Conceptual only** — no physical SQL, migrations, or DDL
- **ADR-002 specifies WHAT is managed, not HOW** — schema is a design proposal
- **Enforcement location undecided** — ADR-003 Proposed (Step 1 FIND-008)
- **No subscription tiers approved** — BRD §13, SRS §9.3

---

## 2. Architecture Context (Per ADR-002)

```
┌────────────────────────────────────────────────────────────────────┐
│                    CENTRAL SAAS CONTROL DATABASE                   │
│  (Separate PostgreSQL instance; NOT a Tryton database)            │
├────────────────────────────────────────────────────────────────────┤
│  Manages (ADR-002 §3):                                             │
│  ┌─────────────────┐ ┌─────────────────┐ ┌─────────────────────┐  │
│  │ Customer        │ │ Tenant          │ │ Subscription        │  │
│  │ Registry        │ │ Registry        │ │ Management          │  │
│  └─────────────────┘ └─────────────────┘ └─────────────────────┘  │
│  ┌─────────────────┐ ┌─────────────────┐ ┌─────────────────────┐  │
│  │ Module          │ │ Database        │ │ Tenant              │  │
│  │ Entitlements    │ │ Connection      │ │ Provisioning        │  │
│  └─────────────────┘ └─────────────────┘ └─────────────────────┘  │
│  ┌─────────────────┐ ┌─────────────────┐                          │
│  │ Tenant Status/  │ │ Platform-level  │                          │
│  │ Lifecycle       │ │ Configuration   │                          │
│  └─────────────────┘ └─────────────────┘                          │
└────────────────────────────────────────────────────────────────────┘
                              │
          ┌───────────────────┼───────────────────┐
          ▼                   ▼                   ▼
   ┌─────────────┐     ┌─────────────┐     ┌─────────────┐
   │ Tenant DB 1 │     │ Tenant DB 2 │     │ Tenant DB N │
   │ (Tryton)    │     │ (Tryton)    │     │ (Tryton)    │
   │ ir.module   │     │ ir.module   │     │ ir.module   │
   └─────────────┘     └─────────────┘     └─────────────┘
```

**Per Step 1 Reconciliation (FIND-008):** ADR-002 states Central Control DB *manages* entitlements. **Enforcement location (tenant DB vs app layer vs both) remains undecided pending ADR-003.**

---

## 3. Entity Definitions (Conceptual)

### 3.1 Customer Registry

| Attribute | Type | Description | Constraints |
|-----------|------|-------------|-------------|
| `customer_id` | UUID | Primary key | PK, NOT NULL |
| `legal_name` | VARCHAR(255) | Registered company name | NOT NULL |
| `trade_name` | VARCHAR(255) | Doing-business-as name |  |
| `registration_number` | VARCHAR(100) | Government registration ID | UNIQUE |
| `tax_id` | VARCHAR(50) | Tax identification (e.g., Bangladesh TIN) |  |
| `primary_contact_email` | VARCHAR(255) | Primary admin contact | NOT NULL |
| `primary_contact_phone` | VARCHAR(50) | Primary admin phone |  |
| `billing_address` | JSONB | Structured address |  |
| `status` | VARCHAR(20) | 'active' \| 'suspended' \| 'closed' | DEFAULT 'active' |
| `created_at` | TIMESTAMPTZ | Audit timestamp | NOT NULL |
| `updated_at` | TIMESTAMPTZ | Audit timestamp | NOT NULL |

### 3.2 Tenant Registry

| Attribute | Type | Description | Constraints |
|-----------|------|-------------|-------------|
| `tenant_id` | UUID | Primary key | PK, NOT NULL |
| `customer_id` | UUID | FK → Customer Registry | FK, NOT NULL |
| `tenant_code` | VARCHAR(50) | Unique tenant identifier (subdomain) | UNIQUE, NOT NULL |
| `display_name` | VARCHAR(255) | Tenant display name | NOT NULL |
| `industry_id` | VARCHAR(20) | FK → Industry Catalog (MANU-01, EDU-01, etc.) | NOT NULL |
| `industry_package_code` | VARCHAR(50) | Assigned package (e.g., 'pkg-manufacturing') |  |
| `db_connection_id` | UUID | FK → Database Connection Registry | FK, NOT NULL |
| `subscription_id` | UUID | FK → Subscription (nullable during provisioning) | FK |
| `status` | VARCHAR(20) | 'provisioning' \| 'active' \| 'suspended' \| 'deprovisioning' \| 'decommissioned' | DEFAULT 'provisioning' |
| `timezone` | VARCHAR(50) | IANA timezone (e.g., 'Asia/Dhaka') | DEFAULT 'UTC' |
| `default_currency` | CHAR(3) | ISO 4217 currency code | DEFAULT 'BDT' |
| `default_language` | CHAR(2) | ISO 639-1 language code | DEFAULT 'en' |
| `created_at` | TIMESTAMPTZ | Audit timestamp | NOT NULL |
| `updated_at` | TIMESTAMPTZ | Audit timestamp | NOT NULL |
| `activated_at` | TIMESTAMPTZ | When tenant became active |  |

### 3.3 Module Registry (FR-030)

| Attribute | Type | Description | Constraints |
|-----------|------|-------------|-------------|
| `module_id` | UUID | Primary key | PK, NOT NULL |
| `module_code` | VARCHAR(20) | Erasyntech code (MOD-01 through MOD-20) | UNIQUE, NOT NULL |
| `module_name` | VARCHAR(100) | Display name | NOT NULL |
| `classification` | VARCHAR(30) | Per Task 4.1: 'common_core' \| 'common_supporting' \| 'industry_candidate' \| 'optional_advanced' \| 'custom_saas' \| 'unresolved' | NOT NULL |
| `tryton_module_name` | VARCHAR(50) | Tryton technical name (e.g., 'account', 'sale') |  |
| `is_custom_saas` | BOOLEAN | True if 100% Custom SaaS (no Tryton equivalent) | DEFAULT FALSE |
| `activation_priority` | INTEGER | Order for bulk activation (lower = first) | DEFAULT 100 |
| `is_healthcare_research_only` | BOOLEAN | True if Healthcare-blocked | DEFAULT FALSE |
| `status` | VARCHAR(20) | 'available' \| 'deprecated' \| 'blocked' | DEFAULT 'available' |
| `version_min` | VARCHAR(20) | Minimum Tryton series (e.g., '8.2') |  |
| `version_max` | VARCHAR(20) | Maximum Tryton series (e.g., '8.2') |  |
| `description` | TEXT | Module description |  |
| `created_at` | TIMESTAMPTZ | Audit timestamp | NOT NULL |
| `updated_at` | TIMESTAMPTZ | Audit timestamp | NOT NULL |

### 3.4 Subscription Plan Catalog

| Attribute | Type | Description | Constraints |
|-----------|------|-------------|-------------|
| `plan_id` | UUID | Primary key | PK, NOT NULL |
| `plan_code` | VARCHAR(50) | Unique code (e.g., 'starter', 'professional') | UNIQUE, NOT NULL |
| `plan_name` | VARCHAR(100) | Display name | NOT NULL |
| `description` | TEXT | Plan description |  |
| `base_module_ids` | UUID[] | Array of module_ids included by default |  |
| `optional_module_ids` | UUID[] | Array of module_ids available as add-ons |  |
| `industry_package_mappings` | JSONB | Industry → module overrides |  |
| `feature_flags` | JSONB | Plan-level feature flags | DEFAULT '{}' |
| `limits` | JSONB | Plan-level quotas/limits | DEFAULT '{}' |
| `billing_cycle` | VARCHAR(20) | 'monthly' \| 'annual' \| 'custom' | NOT NULL |
| `price_amount` | DECIMAL(12,2) | Base price (currency in plan_currency) |  |
| `plan_currency` | CHAR(3) | ISO 4217 | DEFAULT 'BDT' |
| `is_active` | BOOLEAN | Available for sale | DEFAULT TRUE |
| `is_internal` | BOOLEAN | Platform/internal use only (e.g., 'platform' tier) | DEFAULT FALSE |
| `created_at` | TIMESTAMPTZ | Audit timestamp | NOT NULL |
| `updated_at` | TIMESTAMPTZ | Audit timestamp | NOT NULL |

**⚠️ Note:** Subscription tiers/pricing NOT APPROVED (BRD §13, SRS §9.3). This table structure supports future tier definition.

### 3.5 Subscription (Per Tenant)

| Attribute | Type | Description | Constraints |
|-----------|------|-------------|-------------|
| `subscription_id` | UUID | Primary key | PK, NOT NULL |
| `tenant_id` | UUID | FK → Tenant Registry | FK, UNIQUE, NOT NULL |
| `plan_id` | UUID | FK → Subscription Plan Catalog | FK, NOT NULL |
| `status` | VARCHAR(20) | 'trial' \| 'active' \| 'past_due' \| 'cancelled' \| 'expired' \| 'suspended' | DEFAULT 'trial' |
| `trial_ends_at` | TIMESTAMPTZ | Trial expiry |  |
| `current_period_start` | TIMESTAMPTZ | Current billing period start | NOT NULL |
| `current_period_end` | TIMESTAMPTZ | Current billing period end | NOT NULL |
| `cancel_at_period_end` | BOOLEAN | Scheduled cancellation | DEFAULT FALSE |
| `cancelled_at` | TIMESTAMPTZ | When cancelled |  |
| `payment_method_id` | UUID | FK → Payment Methods (future) |  |
| `billing_email` | VARCHAR(255) | Billing contact |  |
| `metadata` | JSONB | Extensible attributes | DEFAULT '{}' |
| `created_at` | TIMESTAMPTZ | Audit timestamp | NOT NULL |
| `updated_at` | TIMESTAMPTZ | Audit timestamp | NOT NULL |

### 3.6 Module Entitlement (Per Tenant) — Core Entitlement Entity

| Attribute | Type | Description | Constraints |
|-----------|------|-------------|-------------|
| `entitlement_id` | UUID | Primary key | PK, NOT NULL |
| `tenant_id` | UUID | FK → Tenant Registry | FK, NOT NULL |
| `module_id` | UUID | FK → Module Registry | FK, NOT NULL |
| `entitled` | BOOLEAN | Whether tenant may activate this module | DEFAULT TRUE |
| `source` | VARCHAR(20) | 'plan_base' \| 'plan_optional' \| 'addon' \| 'custom' \| 'trial' \| 'platform' | NOT NULL |
| `valid_from` | TIMESTAMPTZ | Entitlement effective date | DEFAULT NOW() |
| `valid_until` | TIMESTAMPTZ | Entitlement expiry (nullable = perpetual) |  |
| `feature_flags` | JSONB | Tenant-specific feature overrides | DEFAULT '{}' |
| `limits` | JSONB | Tenant-specific quota overrides | DEFAULT '{}' |
| `granted_by` | UUID | Platform admin user who granted | FK → Platform Users |
| `grant_reason` | VARCHAR(100) | Reason for grant (e.g., 'plan_upgrade', 'addon_purchase') |  |
| `created_at` | TIMESTAMPTZ | Audit timestamp | NOT NULL |
| `updated_at` | TIMESTAMPTZ | Audit timestamp | NOT NULL |

**Unique Constraint:** `(tenant_id, module_id)` — one entitlement record per tenant-module pair.

### 3.7 Database Connection Registry

| Attribute | Type | Description | Constraints |
|-----------|------|-------------|-------------|
| `connection_id` | UUID | Primary key | PK, NOT NULL |
| `tenant_id` | UUID | FK → Tenant Registry | FK, UNIQUE, NOT NULL |
| `host` | VARCHAR(255) | PostgreSQL host | NOT NULL |
| `port` | INTEGER | PostgreSQL port | DEFAULT 5432 |
| `database_name` | VARCHAR(100) | Tenant database name | NOT NULL |
| `db_user` | VARCHAR(100) | Application DB user (NOT admin) | NOT NULL |
| `encrypted_password_ref` | VARCHAR(255) | Reference to secret store (Vault/AWS Secrets Manager) | NOT NULL |
| `ssl_mode` | VARCHAR(20) | 'require' \| 'verify-full' \| 'disable' | DEFAULT 'require' |
| `pool_size` | INTEGER | Connection pool size | DEFAULT 10 |
| `pool_timeout` | INTEGER | Pool timeout seconds | DEFAULT 30 |
| `is_primary` | BOOLEAN | Primary connection (vs read-replica) | DEFAULT TRUE |
| `status` | VARCHAR(20) | 'active' \| 'maintenance' \| 'failed' \| 'rotating' | DEFAULT 'active' |
| `last_verified_at` | TIMESTAMPTZ | Last connectivity check |  |
| `created_at` | TIMESTAMPTZ | Audit timestamp | NOT NULL |
| `updated_at` | TIMESTAMPTZ | Audit timestamp | NOT NULL |

**Security (ADR-002 §5):** `encrypted_password_ref` points to external secret store. **Never store plaintext credentials.** Database credentials never exposed to frontend (NFR-003, SC-010, DR-013).

### 3.8 Tenant Provisioning & Lifecycle

| Attribute | Type | Description | Constraints |
|-----------|------|-------------|-------------|
| `provisioning_id` | UUID | Primary key | PK, NOT NULL |
| `tenant_id` | UUID | FK → Tenant Registry | FK, NOT NULL |
| `phase` | VARCHAR(30) | 'db_create' \| 'db_migrate' \| 'modules_activate' \| 'config_apply' \| 'verify' \| 'complete' \| 'failed' \| 'rollback' | NOT NULL |
| `status` | VARCHAR(20) | 'pending' \| 'running' \| 'completed' \| 'failed' \| 'rolled_back' | DEFAULT 'pending' |
| `started_at` | TIMESTAMPTZ | Phase start |  |
| `completed_at` | TIMESTAMPTZ | Phase end |  |
| `error_message` | TEXT | Failure details |  |
| `retry_count` | INTEGER | Retry attempts | DEFAULT 0 |
| `executed_by` | UUID | Provisioning service/worker |  |
| `created_at` | TIMESTAMPTZ | Audit timestamp | NOT NULL |

### 3.9 Module Activation State Sync (Tenant → Central)

Per SRS FR-035, DR-005: "Central database shall maintain module entitlements and activation status."

| Attribute | Type | Description | Constraints |
|-----------|------|-------------|-------------|
| `sync_id` | UUID | Primary key | PK, NOT NULL |
| `tenant_id` | UUID | FK → Tenant Registry | FK, NOT NULL |
| `module_id` | UUID | FK → Module Registry | FK, NOT NULL |
| `activation_state` | VARCHAR(20) | 'available' \| 'activating' \| 'active' \| 'deactivating' \| 'inactive' \| 'failed' \| 'incompatible' | NOT NULL |
| `tryton_module_state` | VARCHAR(20) | Tryton `ir.module` state: 'to activate' \| 'to upgrade' \| 'to remove' \| 'active' \| 'inactive' |  |
| `activated_at` | TIMESTAMPTZ | When activated in tenant DB |  |
| `deactivated_at` | TIMESTAMPTZ | When deactivated |  |
| `last_synced_at` | TIMESTAMPTZ | Last sync from tenant DB | NOT NULL |
| `sync_status` | VARCHAR(20) | 'synced' \| 'pending' \| 'drift_detected' \| 'error' | DEFAULT 'pending' |
| `drift_details` | JSONB | Details if drift detected |  |

---

## 4. Relationships (Conceptual ERD)

```
Customer (1) ──────< (N) Tenant
Tenant (1) ──────── (1) DatabaseConnection
Tenant (1) ──────── (1) Subscription
Subscription (1) ──< (N) ModuleEntitlement (per tenant-module)
ModuleEntitlement >─ (1) ModuleRegistry
ModuleEntitlement >─ (1) SubscriptionPlan (via plan.base_module_ids)
Tenant (1) ────────< (N) ProvisioningLog
Tenant (1) ────────< (N) ModuleActivationSync
```

**Key Cardinalities:**
- Customer : Tenant = 1 : N (multi-tenant per customer allowed)
- Tenant : Subscription = 1 : 1 (one active subscription)
- Subscription : ModuleEntitlement = 1 : N (plan defines base; addons create more)
- Tenant : ModuleEntitlement = 1 : N (per-module entitlement)
- Tenant : ModuleActivationSync = 1 : N (per-module sync state)

---

## 5. Key Design Decisions

### 5.1 Entitlement vs Activation Separation

| Concept | Table | Authority |
|---------|-------|-----------|
| **Entitlement** (commercial right) | `module_entitlement` | Central Control DB — Platform Admin |
| **Activation** (technical state) | `module_activation_sync` (mirror) + Tenant DB `ir.module` | Tenant DB (Tryton) — synced to Central |

**Per FR-034:** Access requires BOTH entitled (Central) AND enabled/active (Tenant DB).

### 5.2 Module Registry as Source of Truth (FR-030)

- `module_registry` maintains canonical list of MOD-01–20
- `tryton_module_name` maps to Tryton technical name
- `classification` drives default entitlement logic
- `is_healthcare_research_only` enforces block

### 5.3 Subscription Plan → Module Entitlement Derivation

On subscription create/change:
1. Read `plan.base_module_ids` → create `module_entitlement` (source='plan_base')
2. Read `plan.optional_module_ids` → create `module_entitlement` (source='plan_optional', entitled=FALSE initially)
3. Apply `plan.industry_package_mappings` → override for tenant's industry
4. Customer selects optional → set `entitled`=TRUE, `source`='addon'

### 5.4 Industry Package as Entitlement Overlay

`subscription_plan.industry_package_mappings` (JSONB):
```json
{
  "MANU-01": {
    "auto_activate": ["MOD-13"],
    "eligible_optional": ["MOD-06", "MOD-10", "MOD-14", "MOD-15", "MOD-19"]
  },
  "HEA-01": {
    "auto_activate": [],
    "eligible_optional": [],
    "blocked": true
  }
}
```

### 5.5 Activation Sync Protocol

1. **Tenant DB activates module** → Tryton `ir.module` state = 'active'
2. **Background job / event** → Detects change in tenant DB
3. **Central DB updates** `module_activation_sync` record
4. **Drift detection** → Compare Central `module_entitlement.entitled` vs Tenant `ir.module.active`
5. **Remediation** → If drift: alert, auto-correct per policy (OQ-015, R11)

---

## 6. Security and Access Control

| Requirement | Implementation |
|-------------|----------------|
| **Server-side tenant resolution** (ADR-002 §5, SC-009, RP-014) | All Central DB queries scoped by authenticated tenant_id |
| **Never trust client tenant ID** (ADR-002 §5) | Middleware resolves tenant from authenticated session |
| **DB credentials never exposed** (ADR-002 §5, SC-010, NFR-003, DR-013) | `encrypted_password_ref` → external secret store (Vault/AWS SM) |
| **Platform/tenant admin separation** (SC-017, SC-019) | `module_entitlement.granted_by` = platform admin only |
| **Cross-tenant isolation** (BRule-001, SC-018) | Row-level security policies on all tenant-scoped tables |
| **Audit logging** | `created_at`/`updated_at`/`granted_by` on all entitlement changes |
| **Secrets rotation** | `database_connection_registry` supports rotation via `status='rotating'` |

---

## 7. Enforcement Architecture (Undecided — ADR-003 Proposed)

| Architecture Option | Entitlement Check Point | Notes |
|---------------------|------------------------|-------|
| **Shared App Server** | Middleware/router layer (pre-Tryton dispatch) | Central DB queried per request |
| **Dedicated App Server** | Per-tenant middleware (cached entitlements) | Cache invalidation on entitlement change |
| **Hybrid** | Configurable per deployment | Feature flag controls enforcement mode |
| **Tryton-native** | `ir.rule` / access rights in tenant DB | Limited to tenant DB; no cross-tenant |

**Per Step 1 Reconciliation (FIND-008):** ADR-002 specifies Central DB *manages* entitlements. **Enforcement location undecided pending ADR-003.**

---

## 8. Unresolved Decisions and Dependencies

| ID | Decision | Dependency |
|----|----------|------------|
| **ADR-003** | Application server topology | Determines enforcement implementation |
| **OQ-007** | Tryton version | Affects `module_registry.version_min/max` |
| **OQ-015** | Retention/RPO-RTO | Affects `module_activation_sync` retention policy |
| **BRD §13** | Subscription tiers | Populates `subscription_plan_catalog` |
| **GAP-001** | Technical activation deps | Affects bulk activation ordering |
| **Healthcare** | Compliance validation | Affects `module_registry.is_healthcare_research_only` enforcement |

---

## 9. Traceability

| Schema Element | Source | Classification |
|----------------|--------|----------------|
| Central DB manages: Customer Registry, Tenant Registry, Subscription, Module Entitlements, DB Connection Registry, Provisioning | ADR-002 §3 | VERIFIED |
| Module registry (FR-030) | SRS FR-030 | VERIFIED |
| Industry packages ↔ modules (FR-031) | SRS FR-031 | VERIFIED |
| Customer module activation (FR-032) | SRS FR-032 | VERIFIED |
| Dependency validation before activation (FR-033) | SRS FR-033 | VERIFIED |
| Prevent access if not enabled OR entitled (FR-034) | SRS FR-034 | VERIFIED |
| Track activation/deactivation (FR-035) | SRS FR-035, DR-005 | VERIFIED |
| Subscription info (FR-036) | SRS FR-036 | VERIFIED |
| Plan ↔ features/modules (FR-037) | SRS FR-037 | VERIFIED |
| Subscription status/validity (FR-038) | SRS FR-038 | VERIFIED |
| Enforce entitlements (FR-039) | SRS FR-039 | VERIFIED |
| Upgrade/downgrade support (FR-040) | SRS FR-040 | VERIFIED |
| Central DB maintains entitlements + activation status | SRS DR-005 | VERIFIED |
| Server-side tenant resolution | ADR-002 §5, SC-009, RP-014 | VERIFIED |
| DB credentials never exposed | ADR-002 §5, SC-010, NFR-003, DR-013 | VERIFIED |
| Platform/tenant admin separation | SC-017, SC-019 | VERIFIED |
| Cross-tenant isolation | BRule-001, SC-018 | VERIFIED |
| Enforcement location undecided | ADR-003 Proposed, Step 1 FIND-008 | VERIFIED |
| Module classifications (MOD-01–20) | Task 4.1 §6, §7 | VERIFIED |
| Healthcare RESEARCH_ONLY | Task 4.2 §6.5, Product Vision §4.4 | VERIFIED |

---

## 10. Compliance and Restrictions

- ✅ Conceptual schema only — no SQL, DDL, or migrations
- ✅ No subscription tiers/pricing invented (table structure only)
- ✅ No ADR-003 topology assumed (enforcement = pending)
- ✅ No Tryton `depends` pairs invented (GAP-001 preserved)
- ✅ Healthcare RESEARCH_ONLY enforced via `is_healthcare_research_only` flag
- ✅ MOD-09 blocked via `module_registry.status='blocked'`
- ✅ Secrets management via external reference (no plaintext)
- ✅ GAP identifiers namespaced per task
- ✅ Phase 4 planning scope only

---

**End of Document**  
*This is a conceptual schema design for architectural review. No physical database objects created. Enforcement architecture pending ADR-003 decision. Subscription tiers pending Product Owner approval per BRD §13 and SRS §9.3.*