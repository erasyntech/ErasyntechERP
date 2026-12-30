"""Regression test for Control Plane migrations 009 & 010 RLS, grants, and idempotency."""

from __future__ import annotations

from pathlib import Path
from uuid import uuid4

import psycopg
import pytest

from erasyntech_control.migrations import apply_migrations


def test_migration_009_and_010_rls_owner_access_and_idempotency(
    conn: psycopg.Connection,
) -> None:
    sql_dir = Path(__file__).resolve().parents[1] / "erasyntech_control" / "sql"
    sql_009 = (sql_dir / "009_contact_enquiry.sql").read_text(encoding="utf-8")
    sql_010 = (sql_dir / "010_contact_enquiry_rls.sql").read_text(encoding="utf-8")

    # Ensure Supabase-style unprivileged roles exist in the disposable DB
    for role in ("anon", "authenticated"):
        conn.execute(
            f"""
            DO $$
            BEGIN
                IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = '{role}') THEN
                    CREATE ROLE {role} NOLOGIN;
                END IF;
            END $$;
            """
        )

    # Insert a row as table owner (BFF runtime role: postgres)
    enquiry_id = str(uuid4())
    conn.execute(
        """
        INSERT INTO public.contact_enquiry (id, name, email, company, subject, message, status)
        VALUES (%s, 'Alice', 'alice@example.com', 'Acme', 'Hello', 'Test message', 'new')
        """,
        (enquiry_id,),
    )

    # Re-apply canonical 009 and 010 twice to prove full idempotency
    for _ in range(2):
        conn.execute(sql_009)
        conn.execute(sql_010)
    assert apply_migrations(conn) == []

    # Verify RLS enabled
    rls_row = conn.execute(
        """
        SELECT relrowsecurity, relforcerowsecurity, pg_get_userbyid(relowner) AS owner_name
        FROM pg_class c
        JOIN pg_namespace n ON n.oid = c.relnamespace
        WHERE n.nspname = 'public' AND c.relname = 'contact_enquiry'
        """
    ).fetchone()
    assert rls_row is not None
    assert rls_row["relrowsecurity"] is True
    assert rls_row["relforcerowsecurity"] is False

    # Owner retains full CRUD and existing row is intact
    assert conn.execute(
        "SELECT status FROM public.contact_enquiry WHERE id = %s", (enquiry_id,)
    ).fetchone()["status"] == "new"
    conn.execute(
        "UPDATE public.contact_enquiry SET status = 'in_review' WHERE id = %s",
        (enquiry_id,),
    )
    assert conn.execute(
        "SELECT status FROM public.contact_enquiry WHERE id = %s", (enquiry_id,)
    ).fetchone()["status"] == "in_review"
    conn.execute("DELETE FROM public.contact_enquiry WHERE id = %s", (enquiry_id,))

    # Unprivileged roles must have NO table privileges on contact_enquiry
    for role in ("anon", "authenticated"):
        for priv in ("SELECT", "INSERT", "UPDATE", "DELETE"):
            allowed = conn.execute(
                "SELECT has_table_privilege(%s, 'public.contact_enquiry', %s) AS ok",
                (role, priv),
            ).fetchone()["ok"]
            assert allowed is False, f"{role} unexpectedly has {priv} on contact_enquiry"
