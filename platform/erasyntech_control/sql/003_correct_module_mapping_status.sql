-- Erasyntech ERP — Central SaaS Control Database
-- Migration 003: correct the nine MOD-ID module registry mappings (follow-up F-1)
--
-- Context:
--   Migration 002 seeded MOD-01..MOD-20 from the Task 4.1 catalog, but the
--   then-current MOD-ID-TRYTON-MAPPING.md recorded nine MOD-IDs against a
--   superseded capability set. Those nine rows were stored with
--   mapping_status = 'conflict' and tryton_module_name = NULL so that neither
--   document was silently preferred.
--
--   The Project Owner approved the Task 4.1 catalog as the canonical identity
--   source on 2026-12-04, and MOD-ID-TRYTON-MAPPING.md was corrected to match.
--   This migration forward-fixes the registry rows. Migration 002 is checksummed
--   and is intentionally not modified.
--
-- Authoritative sources:
--   planning/module-planning/COMMON-ERP-MODULE-CATALOG-AND-CLASSIFICATION.md §6.1
--     (MOD-ID identity, name, classification — unchanged by this migration)
--   planning/module-planning/MOD-ID-TRYTON-MAPPING.md (rev. 2026-12-04)
--     (primary Tryton module name and Confidence column)
--
-- Mapping rule applied (no judgement beyond the corrected document):
--   mapping_status mirrors MOD-ID-TRYTON-MAPPING.md §3 Confidence column.
--   "Custom SaaS" is not a registry value, so MOD-17 (no Tryton module exists)
--   is recorded as 'unverified'. A row may be 'inferred' or 'verified' with a
--   NULL tryton_module_name where Tryton provides infrastructure but no
--   activatable module (MOD-16, MOD-18, MOD-19, MOD-20).
--
-- Deliberately unchanged:
--   * module_name, classification, status, is_custom_saas, activation_priority
--     and is_healthcare_research_only are not touched. Identity/classification
--     were already canonical in Migration 002.
--   * MOD-09 Payroll stays status = 'blocked', mapping_status = 'blocked',
--     classification = 'unresolved', tryton_module_name = NULL.
--   * No dependency table, no `depends` pair, no activation order (GAP-001 OPEN).
--   * No entitlement or activation record is read or written. Existing grants
--     and activation mirrors are preserved because module_id values are stable
--     deterministic UUIDs and only mapping columns change.
--   * GAP-009, OQ-007 and ADR-003 are untouched.
--
-- Safety:
--   * The UPDATE only writes rows whose values actually differ, so re-executing
--     this SQL is a no-op (idempotent, no updated_at churn).
--   * A verification block raises an exception if any of the nine rows is not
--     corrected, if any MOD-01..MOD-20 row still claims an identity conflict, or
--     if the MOD-09 block invariant was altered. apply_migrations() runs the
--     file inside a transaction, so a failure rolls the whole migration back and
--     leaves no partially applied data.

update module_registry as registry
   set tryton_module_name = corrected.tryton_module_name,
       mapping_status = corrected.mapping_status
  from (values
        -- MOD-ID, primary Tryton module, mapping status
        ('MOD-05', 'product',       'verified'),    -- Product & Service Management
        ('MOD-07', null,            'inferred'),    -- Human Resources (no native module)
        ('MOD-08', 'attendance',    'inferred'),    -- Employee Attendance & Leave (docs only)
        ('MOD-10', 'account_asset', 'verified'),    -- Asset Management (official add-on)
        ('MOD-16', null,            'inferred'),    -- Reporting & Analytics (base infrastructure)
        ('MOD-17', null,            'unverified'),  -- Notifications & Communication (Custom SaaS)
        ('MOD-18', null,            'verified'),    -- User, Role & Permission (base framework)
        ('MOD-19', null,            'inferred'),    -- Workflow & Approval (ir.trigger only)
        ('MOD-20', null,            'inferred')     -- Import, Export & Data Management (base)
       ) as corrected(module_code, tryton_module_name, mapping_status)
 where registry.module_code = corrected.module_code
   and (registry.tryton_module_name is distinct from corrected.tryton_module_name
        or registry.mapping_status is distinct from corrected.mapping_status);

-- Verification: fail closed if the expected post-state is not reached.
do $$
declare
    mismatched integer;
    stale_conflicts integer;
    payroll_ok integer;
    healthcare_flagged integer;
begin
    select count(*) into mismatched
      from module_registry as registry
      join (values
            ('MOD-05', 'product',       'verified'),
            ('MOD-07', null,            'inferred'),
            ('MOD-08', 'attendance',    'inferred'),
            ('MOD-10', 'account_asset', 'verified'),
            ('MOD-16', null,            'inferred'),
            ('MOD-17', null,            'unverified'),
            ('MOD-18', null,            'verified'),
            ('MOD-19', null,            'inferred'),
            ('MOD-20', null,            'inferred')
           ) as corrected(module_code, tryton_module_name, mapping_status)
        on corrected.module_code = registry.module_code
     where registry.tryton_module_name is distinct from corrected.tryton_module_name
        or registry.mapping_status is distinct from corrected.mapping_status;

    if mismatched > 0 then
        raise exception
            'migration 003: % corrected MOD-ID row(s) do not match the mapping document',
            mismatched;
    end if;

    select count(*) into stale_conflicts
      from module_registry
     where module_code between 'MOD-01' and 'MOD-20'
       and mapping_status = 'conflict';

    if stale_conflicts > 0 then
        raise exception
            'migration 003: % MOD-ID row(s) still record an identity conflict',
            stale_conflicts;
    end if;

    select count(*) into payroll_ok
      from module_registry
     where module_code = 'MOD-09'
       and classification = 'unresolved'
       and status = 'blocked'
       and mapping_status = 'blocked'
       and tryton_module_name is null;

    if payroll_ok <> 1 then
        raise exception
            'migration 003: MOD-09 Payroll block invariant was altered';
    end if;

    select count(*) into healthcare_flagged
      from module_registry
     where module_code between 'MOD-01' and 'MOD-20'
       and is_healthcare_research_only;

    if healthcare_flagged > 0 then
        raise exception
            'migration 003: % catalog module(s) are flagged healthcare research-only',
            healthcare_flagged;
    end if;
end;
$$;
