-- Erasyntech ERP — Central SaaS Control Database
-- Migration 007: Durable append-only security audit log (Production Launch)
--
-- Idempotent: safe to re-run via apply_migrations().

create table if not exists security_audit_event (
    event_id uuid primary key,
    occurred_at timestamptz not null default now(),
    correlation_id text not null,
    event_type text not null,
    outcome text not null,
    subject text,
    tenant_id uuid,
    permission text,
    detail jsonb not null default '{}'::jsonb
);

create index if not exists idx_security_audit_occurred_at
    on security_audit_event (occurred_at desc, event_id desc);

create index if not exists idx_security_audit_tenant_occurred
    on security_audit_event (tenant_id, occurred_at desc)
    where tenant_id is not null;

create index if not exists idx_security_audit_event_type
    on security_audit_event (event_type, occurred_at desc);

create index if not exists idx_security_audit_subject
    on security_audit_event (lower(subject), occurred_at desc)
    where subject is not null;

create or replace function prevent_security_audit_mutation()
returns trigger
language plpgsql
as $$
begin
    raise exception 'security_audit_event is append-only; % is prohibited', tg_op;
end;
$$;

drop trigger if exists trg_security_audit_append_only on security_audit_event;
create trigger trg_security_audit_append_only
    before update or delete on security_audit_event
    for each row
    execute function prevent_security_audit_mutation();
