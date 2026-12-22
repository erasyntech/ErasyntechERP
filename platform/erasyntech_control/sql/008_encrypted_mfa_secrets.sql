-- Erasyntech ERP — Central SaaS Control Database
-- Migration 008: AES-256-GCM encrypted secret storage for MFA (Production Launch)
--
-- Idempotent: safe to re-run via apply_migrations().

create table if not exists encrypted_secret (
    secret_id text primary key,
    key_version text not null,
    nonce bytea not null,
    ciphertext bytea not null,
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now(),
    check (octet_length(nonce) = 12),
    check (octet_length(ciphertext) >= 16)
);
