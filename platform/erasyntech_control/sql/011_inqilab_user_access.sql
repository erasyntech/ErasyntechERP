-- Control Plane Migration 011: Inqilab Manager-Controlled User & Access Management
-- Independent of Contact migrations 009/010. Pure additive tables with fail-closed RLS.

CREATE TABLE IF NOT EXISTS public.inqilab_user_account (
    id UUID PRIMARY KEY,
    email TEXT NOT NULL UNIQUE CHECK (char_length(trim(email)) BETWEEN 3 AND 254),
    display_name TEXT NOT NULL CHECK (char_length(trim(display_name)) BETWEEN 1 AND 120),
    tenant_id UUID NOT NULL,
    company_id INTEGER NOT NULL CHECK (company_id >= 1),
    tryton_login TEXT NOT NULL CHECK (char_length(trim(tryton_login)) BETWEEN 1 AND 120),
    tryton_user_id INTEGER,
    role_template TEXT NOT NULL CHECK (role_template IN ('inqilab_manager', 'inqilab_read_only')),
    granted_permissions TEXT[] NOT NULL DEFAULT '{}'::text[],
    status TEXT NOT NULL DEFAULT 'active' CHECK (status IN ('invited', 'active', 'suspended')),
    invite_token_hash TEXT,
    invite_expires_at TIMESTAMPTZ,
    created_by TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_inqilab_user_account_scope
    ON public.inqilab_user_account (tenant_id, company_id, status);

CREATE TABLE IF NOT EXISTS public.inqilab_user_access_audit (
    id UUID PRIMARY KEY,
    occurred_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    tenant_id UUID NOT NULL,
    company_id INTEGER NOT NULL,
    actor_subject TEXT NOT NULL,
    target_email TEXT NOT NULL,
    event_type TEXT NOT NULL,
    detail_json JSONB NOT NULL DEFAULT '{}'::jsonb
);

CREATE INDEX IF NOT EXISTS idx_inqilab_user_access_audit_scope
    ON public.inqilab_user_access_audit (tenant_id, company_id, occurred_at DESC);

-- Fail-closed RLS & privilege hardening for direct PostgREST / Data API roles.
DO $$
DECLARE
    tbl text;
    tables text[] := ARRAY['inqilab_user_account', 'inqilab_user_access_audit'];
BEGIN
    FOREACH tbl IN ARRAY tables LOOP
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
