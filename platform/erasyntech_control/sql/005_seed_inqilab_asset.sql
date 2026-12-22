-- Erasyntech ERP — Central SaaS Control Database
-- Migration 005: seed Inqilab Physical Asset Register custom module (MOD-21)
--
-- Authoritative sources:
--   TASK-66X Custom Module Entitlement Design (Approved Option A: Dedicated MOD-ID)
--   TASK-66Y MOD-09 Collision Verification (MOD-09 occupied; MOD-21 free)
--   TASK-66Z-1 Live Registry & Prerequisite Verification (Gate F' required)
--   TASK-66Z-3 Migration 005 SQL Design Review
--   TASK-66Z-4 Migration 005 Implementation Readiness Review
--   planning/module-planning/COMMON-ERP-MODULE-CATALOG-AND-CLASSIFICATION.md
--   planning/module-planning/MOD-ID-TRYTON-MAPPING.md
--
-- Prerequisites:
--   Migrations 001, 002, 003, 004 already applied
--   Control Plane project exists (Gate F' completed)
--
-- Design:
--   * MOD-21 uses deterministic UUID per 002 convention
--   * classification = 'custom_saas' (customer-specific module)
--   * is_custom_saas = true
--   * status = 'available' (ready for entitlement grants)
--   * mapping_status = 'verified' (we own this module; mapping confirmed)
--   * tryton_module_name = 'inqilab_asset' (Tryton module name)
--   * is_healthcare_research_only = false
--   * Preserves MOD-09 Payroll blocked invariant

-- Seed MOD-21 Inqilab Physical Asset Register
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
    seed.is_healthcare_research_only,
    seed.status,
    seed.mapping_status
from (values
    ('MOD-21',
     'Inqilab Physical Asset Register',
     'custom_saas',
     'inqilab_asset',
     true,
     false,
     'available',
     'verified')
) as seed(
    module_code, module_name, classification, tryton_module_name,
    is_custom_saas, is_healthcare_research_only, status, mapping_status
)
on conflict (module_code) do nothing;

-- Verification block: fail-closed if expected state not reached
do $$
declare
    mod21_count integer;
    mod09_status text;
    mod09_mapping_status text;
    mod09_classification text;
    mod09_tryton_name text;
begin
    -- 1. MOD-21 must exist exactly once
    select count(*) into mod21_count
      from module_registry
     where module_code = 'MOD-21';

    if mod21_count <> 1 then
        raise exception 'migration 005: MOD-21 seed failed (count = %)', mod21_count;
    end if;

    -- 2. MOD-21 row must have expected values
    if exists (
        select 1 from module_registry
         where module_code = 'MOD-21'
           and (classification <> 'custom_saas'
                or status <> 'available'
                or mapping_status <> 'verified'
                or tryton_module_name <> 'inqilab_asset'
                or is_custom_saas <> true
                or is_healthcare_research_only <> false
                or activation_priority <> 100)
    ) then
        raise exception 'migration 005: MOD-21 row has unexpected values';
    end if;

    -- 3. MOD-09 Payroll blocked invariant must be preserved
    select status, mapping_status, classification, tryton_module_name
      into mod09_status, mod09_mapping_status, mod09_classification, mod09_tryton_name
      from module_registry
     where module_code = 'MOD-09';

    if mod09_status <> 'blocked' then
        raise exception 'migration 005: MOD-09 status invariant violated (expected blocked, got %)', mod09_status;
    end if;
    if mod09_mapping_status <> 'blocked' then
        raise exception 'migration 005: MOD-09 mapping_status invariant violated (expected blocked, got %)', mod09_mapping_status;
    end if;
    if mod09_classification <> 'unresolved' then
        raise exception 'migration 005: MOD-09 classification invariant violated (expected unresolved, got %)', mod09_classification;
    end if;
    if mod09_tryton_name is not null then
        raise exception 'migration 005: MOD-09 tryton_module_name invariant violated (expected null, got %)', mod09_tryton_name;
    end if;

    -- 4. Total module count should be 21 (MOD-01 through MOD-21)
    if (select count(*) from module_registry where module_code ~ '^MOD-[0-9]{2}$') <> 21 then
        raise exception 'migration 005: expected 21 MOD-XX modules, got %',
            (select count(*) from module_registry where module_code ~ '^MOD-[0-9]{2}$');
    end if;
end $$;