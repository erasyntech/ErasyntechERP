-- Erasyntech ERP — Central SaaS Control Database
-- Migration 001: customer registry, tenant registry, database connection registry
--
-- Source of truth:
--   ADR-002 (Accepted) — Database per Customer; central control database manages
--   the customer registry, tenant registry, connection registry and lifecycle.
--   planning/module-planning/CENTRAL-CONTROL-DB-ENTITLEMENT-SCHEMA.md §3.1, §3.2, §3.7
--
-- Deliberately excluded from this migration:
--   * No subscription / plan pricing entities (tiers not approved; BRD §13).
--   * No module registry / entitlement tables yet (next slice).
--   * No plaintext credentials. Only an external secret-store reference is stored.
--   * No row-level security: enforcement location is undecided (ADR-003 Proposed).
--     Isolation is enforced in the repository / resolver layer for now.

create table customer (
    customer_id uuid primary key,
    legal_name varchar(255) not null,
    trade_name varchar(255),
    registration_number varchar(100),
    tax_id varchar(50),
    primary_contact_email varchar(255) not null,
    primary_contact_phone varchar(50),
    billing_address jsonb,
    status varchar(20) not null default 'active',
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now(),
    constraint customer_legal_name_not_blank
        check (length(btrim(legal_name)) > 0),
    constraint customer_email_shape
        check (position('@' in primary_contact_email) > 1),
    constraint customer_status_valid
        check (status in ('active', 'suspended', 'closed')),
    constraint customer_registration_number_key
        unique (registration_number)
);

create table tenant (
    tenant_id uuid primary key,
    customer_id uuid not null
        references customer (customer_id) on update restrict on delete restrict,
    tenant_code varchar(50) not null,
    display_name varchar(255) not null,
    industry_id varchar(20) not null,
    industry_package_code varchar(50),
    status varchar(20) not null default 'provisioning',
    timezone varchar(64) not null default 'UTC',
    default_currency char(3) not null default 'BDT',
    default_language char(2) not null default 'en',
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now(),
    activated_at timestamptz,
    constraint tenant_code_key
        unique (tenant_code),
    constraint tenant_code_subdomain_safe
        check (tenant_code ~ '^[a-z0-9][a-z0-9-]{1,48}[a-z0-9]$'),
    constraint tenant_code_no_double_hyphen
        check (position('--' in tenant_code) = 0),
    constraint tenant_display_name_not_blank
        check (length(btrim(display_name)) > 0),
    constraint tenant_industry_id_shape
        check (industry_id ~ '^[A-Z][A-Z0-9]{1,9}-[0-9]{2}$'),
    constraint tenant_status_valid
        check (status in (
            'provisioning', 'active', 'suspended',
            'deprovisioning', 'decommissioned'
        )),
    constraint tenant_currency_iso4217_shape
        check (default_currency ~ '^[A-Z]{3}$'),
    constraint tenant_language_iso6391_shape
        check (default_language ~ '^[a-z]{2}$')
);

create index tenant_customer_id_idx on tenant (customer_id);
create index tenant_status_idx on tenant (status);

create table database_connection (
    connection_id uuid primary key,
    tenant_id uuid not null
        references tenant (tenant_id) on update restrict on delete restrict,
    host varchar(255) not null,
    port integer not null default 5432,
    database_name varchar(100) not null,
    db_user varchar(100) not null,
    encrypted_password_ref varchar(255) not null,
    ssl_mode varchar(20) not null default 'require',
    pool_size integer not null default 10,
    pool_timeout integer not null default 30,
    is_primary boolean not null default true,
    status varchar(20) not null default 'active',
    last_verified_at timestamptz,
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now(),
    constraint database_connection_tenant_key
        unique (tenant_id),
    constraint database_connection_host_not_blank
        check (length(btrim(host)) > 0),
    constraint database_connection_host_no_credentials
        check (position('://' in host) = 0),
    constraint database_connection_port_range
        check (port between 1 and 65535),
    constraint database_connection_name_shape
        check (database_name ~ '^[a-z_][a-z0-9_]{0,62}$'),
    constraint database_connection_user_not_blank
        check (length(btrim(db_user)) > 0),
    -- Only a reference to an external secret store is permitted. Plaintext
    -- passwords and inline DSNs (postgresql://user:pass@...) are rejected.
    constraint database_connection_secret_reference
        check (encrypted_password_ref ~ '^(vault|secretsmanager|env|file)://[^[:space:]]+$'),
    constraint database_connection_ssl_mode_valid
        check (ssl_mode in ('require', 'verify-full', 'verify-ca', 'disable')),
    constraint database_connection_pool_size_range
        check (pool_size between 1 and 1000),
    constraint database_connection_pool_timeout_range
        check (pool_timeout between 1 and 3600),
    constraint database_connection_status_valid
        check (status in ('active', 'maintenance', 'failed', 'rotating'))
);

create index database_connection_status_idx on database_connection (status);

-- Keep updated_at correct regardless of which code path performs the update.
create function control_set_updated_at() returns trigger
language plpgsql
as $$
begin
    new.updated_at = now();
    return new;
end;
$$;

create trigger customer_set_updated_at
    before update on customer
    for each row execute function control_set_updated_at();

create trigger tenant_set_updated_at
    before update on tenant
    for each row execute function control_set_updated_at();

create trigger database_connection_set_updated_at
    before update on database_connection
    for each row execute function control_set_updated_at();
