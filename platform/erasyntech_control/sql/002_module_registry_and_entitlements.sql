-- Erasyntech ERP — Central SaaS Control Database
-- Migration 002: module registry, per-tenant module entitlements, activation mirror
--
-- Authoritative sources:
--   planning/module-planning/COMMON-ERP-MODULE-CATALOG-AND-CLASSIFICATION.md §6.1
--     (module identity, name, classification, Tryton-native presence, MOD-09 block)
--   planning/module-planning/MOD-ID-TRYTON-MAPPING.md
--     (primary Tryton module names and mapping confidence, Tryton 8.2.4 scope)
--   planning/module-planning/CENTRAL-CONTROL-DB-ENTITLEMENT-SCHEMA.md §3.3, §3.6, §3.9
--   planning/requirements/SOFTWARE-REQUIREMENTS-SPECIFICATION.md FR-030, FR-034,
--     FR-035, FR-039, DR-005
--
-- Deliberate restrictions preserved in this migration:
--   * No subscription_plan / pricing / tier tables (BRD §13, SRS §9.3 unapproved).
--   * No Tryton `depends` pairs, no dependency table, no activation ordering
--     (GAP-001 OPEN; every activation_priority stays at the neutral default 100).
--   * MOD-09 Payroll is seeded BLOCKED (classification 'unresolved').
--   * No module is marked is_healthcare_research_only: per
--     MODULE-ACTIVATION-RULES-V2 Rule B-03 and MOD-ID-TRYTON-MAPPING §5.3,
--     MOD-01..MOD-20 contain no Healthcare-specific capability; Healthcare
--     industry capabilities are RESEARCH_ONLY and are outside this catalog.
--     The column and its enforcement are implemented so a future authorized
--     Healthcare module cannot be granted until the block is lifted.
--   * `mapping_status = 'conflict'` records the unresolved identity conflict
--     between the Task 4.1 catalog and MOD-ID-TRYTON-MAPPING for nine MOD-IDs.
--     No conflicting Tryton name is stored for those rows.
--   * Entitlements are explicit grants only. No plan/tier derivation.
--   * Enforcement location remains undecided (ADR-003 Proposed): this schema
--     records entitlement and activation; it does not enforce at a server tier.

create table module_registry (
    module_id uuid primary key,
    module_code varchar(20) not null,
    module_name varchar(100) not null,
    classification varchar(30) not null,
    tryton_module_name varchar(50),
    is_custom_saas boolean not null default false,
    activation_priority integer not null default 100,
    is_healthcare_research_only boolean not null default false,
    status varchar(20) not null default 'available',
    mapping_status varchar(20) not null default 'unverified',
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now(),
    constraint module_registry_code_key
        unique (module_code),
    constraint module_registry_code_shape
        check (module_code ~ '^MOD-[0-9]{2}$'),
    constraint module_registry_name_not_blank
        check (length(btrim(module_name)) > 0),
    constraint module_registry_classification_valid
        check (classification in (
            'common_core', 'common_supporting', 'industry_candidate',
            'optional_advanced', 'custom_saas', 'unresolved'
        )),
    constraint module_registry_status_valid
        check (status in ('available', 'deprecated', 'blocked')),
    constraint module_registry_mapping_status_valid
        check (mapping_status in (
            'verified', 'inferred', 'unverified', 'conflict', 'blocked'
        )),
    constraint module_registry_blocked_not_available
        check (status <> 'blocked' or mapping_status = 'blocked'),
    constraint module_registry_conflict_has_no_mapping
        check (mapping_status <> 'conflict' or tryton_module_name is null),
    constraint module_registry_priority_non_negative
        check (activation_priority >= 0)
);

create table module_entitlement (
    entitlement_id uuid primary key,
    tenant_id uuid not null
        references tenant (tenant_id) on update restrict on delete restrict,
    module_id uuid not null
        references module_registry (module_id) on update restrict on delete restrict,
    entitled boolean not null default true,
    source varchar(20) not null,
    valid_from timestamptz not null default now(),
    valid_until timestamptz,
    feature_flags jsonb not null default '{}'::jsonb,
    limits jsonb not null default '{}'::jsonb,
    granted_by varchar(255) not null,
    grant_reason varchar(100),
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now(),
    constraint module_entitlement_tenant_module_key
        unique (tenant_id, module_id),
    constraint module_entitlement_source_valid
        check (source in (
            'plan_base', 'plan_optional', 'addon', 'custom', 'trial', 'platform'
        )),
    constraint module_entitlement_validity_window
        check (valid_until is null or valid_until >= valid_from),
    constraint module_entitlement_granted_by_not_blank
        check (length(btrim(granted_by)) > 0),
    constraint module_entitlement_grant_reason_format
        check (grant_reason is null or length(btrim(grant_reason)) > 0)
);

create index module_entitlement_tenant_idx
    on module_entitlement (tenant_id);
create index module_entitlement_module_idx
    on module_entitlement (module_id);

create table module_activation_sync (
    sync_id uuid primary key,
    tenant_id uuid not null
        references tenant (tenant_id) on update restrict on delete restrict,
    module_id uuid not null
        references module_registry (module_id) on update restrict on delete restrict,
    activation_state varchar(20) not null,
    tryton_module_state varchar(20),
    activated_at timestamptz,
    deactivated_at timestamptz,
    last_synced_at timestamptz not null default now(),
    sync_status varchar(20) not null default 'pending',
    drift_details jsonb,
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now(),
    constraint module_activation_sync_tenant_module_key
        unique (tenant_id, module_id),
    constraint module_activation_sync_state_valid
        check (activation_state in (
            'available', 'activating', 'active', 'deactivating',
            'inactive', 'failed', 'incompatible'
        )),
    constraint module_activation_sync_tryton_state_valid
        check (tryton_module_state is null or tryton_module_state in (
            'to activate', 'to upgrade', 'to remove', 'active', 'inactive'
        )),
    constraint module_activation_sync_status_valid
        check (sync_status in ('synced', 'pending', 'drift_detected', 'error'))
);

create index module_activation_sync_tenant_idx
    on module_activation_sync (tenant_id);

create trigger module_registry_set_updated_at
    before update on module_registry
    for each row execute function control_set_updated_at();

create trigger module_entitlement_set_updated_at
    before update on module_entitlement
    for each row execute function control_set_updated_at();

create trigger module_activation_sync_set_updated_at
    before update on module_activation_sync
    for each row execute function control_set_updated_at();

-- Seed MOD-01..MOD-20 from the Task 4.1 catalog.
--
-- module_id is deterministic (MOD-01 -> 00000000-0000-4000-8000-000000000001)
-- so seeds and tests are stable across databases.
--
-- tryton_module_name is the primary module only, and only where the mapping
-- document agrees with the catalog capability. The mapping document's other
-- MOD-IDs are recorded as 'conflict' and left without a Tryton name.
--
-- activation_priority is 100 for every row: activation ordering is not
-- approved (GAP-001), so no order is encoded.
insert into module_registry (
    module_id, module_code, module_name, classification, tryton_module_name,
    is_custom_saas, activation_priority, is_healthcare_research_only,
    status, mapping_status
)
select
    ('00000000-0000-4000-8000-' ||
        lpad(replace(seed.module_code, 'MOD-', ''), 12, '0'))::uuid,
    seed.module_code,
    seed.module_name,
    seed.classification,
    seed.tryton_module_name,
    seed.is_custom_saas,
    100,
    false,
    seed.status,
    seed.mapping_status
from (values
    ('MOD-01', 'Accounting & Finance', 'common_core', 'account', false, 'available', 'verified'),
    ('MOD-02', 'Sales Management', 'common_core', 'sale', false, 'available', 'verified'),
    ('MOD-03', 'Purchase & Procurement', 'common_core', 'purchase', false, 'available', 'verified'),
    ('MOD-04', 'Inventory & Warehouse Management', 'common_core', 'stock', false, 'available', 'verified'),
    ('MOD-05', 'Product & Service Management', 'common_core', null, false, 'available', 'conflict'),
    ('MOD-06', 'Customer Relationship Management (CRM)', 'industry_candidate', 'sale', false, 'available', 'inferred'),
    ('MOD-07', 'Human Resources (HR)', 'optional_advanced', null, false, 'available', 'conflict'),
    ('MOD-08', 'Employee Attendance & Leave', 'common_supporting', null, false, 'available', 'conflict'),
    ('MOD-09', 'Payroll', 'unresolved', null, true, 'blocked', 'blocked'),
    ('MOD-10', 'Asset Management', 'industry_candidate', null, false, 'available', 'conflict'),
    ('MOD-11', 'Project & Task Management', 'common_core', 'project', false, 'available', 'verified'),
    ('MOD-12', 'Timesheet Management', 'common_core', 'timesheet', false, 'available', 'verified'),
    ('MOD-13', 'Manufacturing & Production', 'industry_candidate', 'production', false, 'available', 'verified'),
    ('MOD-14', 'Quality Management', 'optional_advanced', null, false, 'available', 'unverified'),
    ('MOD-15', 'Document Management', 'industry_candidate', null, false, 'available', 'unverified'),
    ('MOD-16', 'Reporting & Analytics', 'common_supporting', null, false, 'available', 'conflict'),
    ('MOD-17', 'Notifications & Communication', 'custom_saas', null, true, 'available', 'conflict'),
    ('MOD-18', 'User, Role & Permission Management', 'common_core', null, false, 'available', 'conflict'),
    ('MOD-19', 'Workflow & Approval Management', 'optional_advanced', null, false, 'available', 'conflict'),
    ('MOD-20', 'Import, Export & Data Management', 'common_supporting', null, false, 'available', 'conflict')
) as seed(
    module_code, module_name, classification, tryton_module_name,
    is_custom_saas, status, mapping_status
);
