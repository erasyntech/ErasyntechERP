-- CMS M1 Core Schema (Central Control Database — CMS-Only Scope)
-- Reversible via cms_sql/rollback/001_cms_core_down.sql

create table if not exists cms_page (
    id uuid primary key,
    page_type text not null check (page_type in ('landing', 'standard', 'article', 'faq_collection')),
    slug text not null unique,
    status text not null check (status in ('DRAFT', 'IN_REVIEW', 'APPROVED', 'PUBLISHED', 'ARCHIVED')),
    version integer not null default 1 check (version >= 1),
    current_revision_id uuid,
    published_revision_id uuid,
    scheduled_publish_at timestamptz,
    scheduled_unpublish_at timestamptz,
    created_by text not null,
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now()
);

create table if not exists cms_content_revision (
    id uuid primary key,
    page_id uuid not null references cms_page(id) on delete cascade,
    revision_number integer not null check (revision_number >= 1),
    restored_from_revision_id uuid,
    blocks_json jsonb not null default '[]'::jsonb,
    change_summary text not null default '',
    submitted_by text,
    created_by text not null,
    created_at timestamptz not null default now(),
    unique (page_id, revision_number)
);

create table if not exists cms_media_asset (
    id uuid primary key,
    filename_safe text not null,
    mime_type text not null,
    byte_size bigint not null check (byte_size > 0),
    sha256 text not null,
    width integer,
    height integer,
    storage_key text not null,
    cdn_url text,
    alt_text_en text not null default '',
    alt_text_bn text not null default '',
    scan_status text not null check (scan_status in ('PENDING', 'CLEAN', 'REJECTED', 'QUARANTINED')),
    visibility text not null check (visibility in ('PUBLIC', 'ADMIN_ONLY')),
    is_deleted boolean not null default false,
    uploaded_by text not null,
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now()
);

create table if not exists cms_content_translation (
    id uuid primary key,
    revision_id uuid not null references cms_content_revision(id) on delete cascade,
    locale text not null check (locale in ('en-US', 'bn-BD')),
    title text not null,
    localized_slug text not null,
    excerpt text not null default '',
    blocks_localized_json jsonb not null default '[]'::jsonb,
    seo_title text not null default '',
    seo_description text not null default '',
    og_image_asset_id uuid references cms_media_asset(id),
    completeness_pct integer not null default 0 check (completeness_pct between 0 and 100),
    translation_status text not null check (translation_status in ('MISSING', 'IN_PROGRESS', 'COMPLETE', 'VERIFIED')),
    bangla_approved_by text,
    bangla_approved_at timestamptz,
    updated_by text not null,
    updated_at timestamptz not null default now(),
    unique (revision_id, locale)
);

create table if not exists cms_navigation_menu (
    id uuid primary key,
    location text not null unique check (location in ('public_header', 'public_footer', 'portal_help')),
    items_json jsonb not null default '[]'::jsonb,
    status text not null check (status in ('DRAFT', 'PUBLISHED', 'ARCHIVED')),
    version integer not null default 1 check (version >= 1),
    updated_by text not null,
    updated_at timestamptz not null default now()
);

create table if not exists cms_slug_redirect (
    id uuid primary key,
    locale text not null check (locale in ('en-US', 'bn-BD')),
    old_slug text not null,
    new_slug text not null,
    status_code integer not null default 308 check (status_code in (301, 308)),
    created_at timestamptz not null default now(),
    unique (locale, old_slug)
);

create table if not exists cms_publishing_workflow (
    id uuid primary key,
    entity_type text not null,
    entity_id uuid not null,
    revision_id uuid,
    from_state text not null,
    to_state text not null,
    actor_id text not null,
    actor_role text not null,
    decision_note text not null default '',
    created_at timestamptz not null default now()
);

create table if not exists cms_emergency_unpublish_blocklist (
    slug text primary key,
    page_id uuid not null,
    reason text not null,
    actor_id text not null,
    revoked_at timestamptz not null default now()
);

create table if not exists cms_scheduled_job (
    id uuid primary key,
    page_id uuid not null references cms_page(id) on delete cascade,
    revision_id uuid not null references cms_content_revision(id) on delete cascade,
    scheduled_publish_at timestamptz not null,
    status text not null check (status in ('PENDING', 'RUNNING', 'SUCCEEDED', 'RETRYING', 'FAILED')),
    attempts integer not null default 0,
    last_error text,
    next_retry_at timestamptz,
    alert_sent boolean not null default false,
    completed_at timestamptz,
    created_at timestamptz not null default now()
);

create table if not exists cms_preview_token (
    jti text primary key,
    page_id uuid not null references cms_page(id) on delete cascade,
    revision_id uuid not null references cms_content_revision(id) on delete cascade,
    actor_id text not null,
    expires_at timestamptz not null,
    consumed_at timestamptz,
    revoked_at timestamptz,
    created_at timestamptz not null default now()
);

create table if not exists cms_audit_event (
    id uuid primary key,
    event_type text not null,
    actor_id text not null,
    actor_role text not null,
    entity_type text not null,
    entity_id text not null,
    outcome text not null,
    detail_json jsonb not null default '{}'::jsonb,
    created_at timestamptz not null default now()
);

create table if not exists cms_idempotency (
    actor_id text not null,
    endpoint text not null,
    idempotency_key text not null,
    payload_hash text not null,
    response_json jsonb not null,
    created_at timestamptz not null default now(),
    primary key (actor_id, endpoint, idempotency_key)
);

-- Fail-closed RLS & privilege hardening for direct PostgREST / Data API roles.
-- Control Plane BFF connects as table owner / privileged DB role.
DO $$
DECLARE
    tbl text;
    cms_tables text[] := ARRAY[
        'cms_page',
        'cms_content_revision',
        'cms_media_asset',
        'cms_content_translation',
        'cms_navigation_menu',
        'cms_slug_redirect',
        'cms_publishing_workflow',
        'cms_emergency_unpublish_blocklist',
        'cms_scheduled_job',
        'cms_preview_token',
        'cms_audit_event',
        'cms_idempotency'
    ];
BEGIN
    FOREACH tbl IN ARRAY cms_tables LOOP
        EXECUTE format('ALTER TABLE public.%I ENABLE ROW LEVEL SECURITY', tbl);
        EXECUTE format('REVOKE ALL ON TABLE public.%I FROM PUBLIC', tbl);
        IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'anon') THEN
            EXECUTE format('REVOKE ALL ON TABLE public.%I FROM anon', tbl);
        END IF;
        IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'authenticated') THEN
            EXECUTE format('REVOKE ALL ON TABLE public.%I FROM authenticated', tbl);
        END IF;
    END LOOP;
END
$$;
