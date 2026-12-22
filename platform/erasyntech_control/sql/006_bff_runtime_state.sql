-- Erasyntech ERP — Central SaaS Control Database
-- Migration 006: Persistent BFF runtime state (TB-06 / Production Launch)
--
-- Tables:
--   1. bff_session: persistent server-side sessions (stores SHA-256 hash of session token only)
--   2. bff_rate_limit: shared sliding-window rate-limit hits (login & MFA namespaces)
--   3. bff_mfa_record: persistent MFA enrollment metadata (stores secret_ref only, never plaintext secrets)
--
-- Idempotent: safe to re-run via apply_migrations().

create table if not exists bff_session (
    session_token_hash text primary key,
    subject text not null,
    display_name text not null,
    role_name text not null,
    permissions text[] not null default '{}',
    platform_permissions text[] not null default '{}',
    tenant_id uuid not null,
    tenant_ids uuid[] not null,
    company_id integer not null,
    allowed_company_ids integer[] not null,
    tryton_user_id integer not null,
    csrf_token text not null,
    expires_at timestamptz not null,
    revoked boolean not null default false,
    mfa_required boolean not null default false,
    mfa_verified boolean not null default true,
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now(),
    check (length(session_token_hash) = 64),
    check (cardinality(tenant_ids) >= 1),
    check (cardinality(allowed_company_ids) >= 1)
);

create index if not exists idx_bff_session_subject_active
    on bff_session (lower(subject))
    where not revoked;

create index if not exists idx_bff_session_expires_at
    on bff_session (expires_at);

create table if not exists bff_rate_limit (
    bucket_key text not null,
    hit_at timestamptz not null default now()
);

create index if not exists idx_bff_rate_limit_bucket_hit
    on bff_rate_limit (bucket_key, hit_at);

create table if not exists bff_mfa_record (
    subject text primary key,
    secret_ref text not null,
    enrolled boolean not null default false,
    last_used_step bigint not null default -1,
    recovery_salt text not null default '',
    recovery_hashes text[] not null default '{}',
    used_recovery_hashes text[] not null default '{}',
    updated_at timestamptz not null default now(),
    check (subject = lower(subject))
);
