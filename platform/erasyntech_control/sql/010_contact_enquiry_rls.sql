-- Additive Control Plane Migration 010: Idempotent RLS for contact_enquiry
-- Restricts direct Supabase Data API (anon/authenticated/PUBLIC) access.
-- Control Plane BFF connects as table owner / privileged DB role.

ALTER TABLE public.contact_enquiry ENABLE ROW LEVEL SECURITY;

REVOKE ALL ON TABLE public.contact_enquiry FROM PUBLIC;

DO $$
BEGIN
  IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'anon') THEN
    REVOKE ALL ON TABLE public.contact_enquiry FROM anon;
  END IF;
  IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'authenticated') THEN
    REVOKE ALL ON TABLE public.contact_enquiry FROM authenticated;
  END IF;
END
$$;
