-- Erasyntech ERP — Central SaaS Control Database
-- Migration 004: tenant provisioning attempt ledger
--
-- Authoritative sources:
--   planning/implementation/PHASE-6-TASK-TENANT-PROVISIONING.md (§6, §7.1, §7.4, D-06..D-10)
--   planning/implementation/TENANT-PROVISIONING-IMPLEMENTATION-BLUEPRINT.md (§3)
--
-- Deliberate restrictions preserved in this migration:
--   * Additive only: Migrations 001, 002, and 003 are not modified.
--   * No plaintext passwords or inline-password DSNs stored.
--   * Append-only audit history: retries insert a new attempt row; on delete restrict
--     prevents silent deletion of failed-attempt evidence (D-10).
--   * Partial unique index enforces at most one active non-terminal attempt per
--     tenant (including 'cleaning_up') across process crashes (D-07).

create table tenant_provisioning_attempt (
    attempt_id uuid primary key,
    tenant_id uuid not null
        references tenant (tenant_id) on update restrict on delete restrict,
    state varchar(30) not null,
    current_step varchar(30) not null,
    requested_by varchar(255) not null,
    target_host varchar(255) not null,
    target_port integer not null,
    target_database_name varchar(63) not null,
    target_role_name varchar(63) not null,
    target_secret_ref varchar(255),
    failure_reason text,
    cleanup_status varchar(20) not null default 'not_needed',
    cleanup_error text,
    requested_at timestamptz not null default clock_timestamp(),
    updated_at timestamptz not null default now(),
    completed_at timestamptz,
    constraint tenant_provisioning_attempt_state_valid check (state in (
        'requested', 'secret_stored', 'role_created', 'database_created',
        'grants_applied', 'verified', 'cleaning_up', 'completed', 'failed'
    )),
    constraint tenant_provisioning_attempt_step_valid check (current_step in (
        'requested', 'secret_stored', 'role_created', 'database_created',
        'grants_applied', 'verified', 'cleaning_up', 'completed'
    )),
    constraint tenant_provisioning_attempt_requested_by_not_blank
        check (length(btrim(requested_by)) > 0),
    constraint tenant_provisioning_attempt_host_valid
        check (length(btrim(target_host)) > 0 and position('://' in target_host) = 0),
    constraint tenant_provisioning_attempt_port_range
        check (target_port between 1 and 65535),
    constraint tenant_provisioning_attempt_db_name_shape
        check (target_database_name ~ '^[a-z_][a-z0-9_]{0,62}$'),
    constraint tenant_provisioning_attempt_role_name_shape
        check (target_role_name ~ '^[a-z_][a-z0-9_]{0,62}$'),
    constraint tenant_provisioning_attempt_secret_ref_shape
        check (
            target_secret_ref is null
            or target_secret_ref ~ '^(vault|secretsmanager|env|file)://[^[:space:]]+$'
        ),
    constraint tenant_provisioning_attempt_cleanup_status_valid
        check (cleanup_status in ('not_needed', 'pending', 'succeeded', 'failed'))
);

create index tenant_provisioning_attempt_tenant_history_idx
    on tenant_provisioning_attempt (tenant_id, requested_at desc);

create unique index tenant_provisioning_attempt_active_uidx
    on tenant_provisioning_attempt (tenant_id)
    where state not in ('completed', 'failed');

create trigger tenant_provisioning_attempt_set_updated_at
    before update on tenant_provisioning_attempt
    for each row execute function control_set_updated_at();
