"""Temporary read-only diagnostic endpoint for Production Control DB identity.

REMOVE THIS MODULE in a follow-up PR once the runtime PostgreSQL role is captured.
"""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import JSONResponse

from .security import PlatformPermission

SESSION_COOKIE_NAME = "erasyntech_session"

_DIAGNOSTIC_SQL = """
WITH role_info AS (
    SELECT
        current_user AS cur_user,
        session_user AS sess_user
),
roles AS (
    SELECT
        r.cur_user,
        r.sess_user,
        COALESCE(cu.rolsuper, false) AS cur_rolsuper,
        COALESCE(cu.rolbypassrls, false) AS cur_rolbypassrls,
        COALESCE(su.rolsuper, false) AS sess_rolsuper,
        COALESCE(su.rolbypassrls, false) AS sess_rolbypassrls
    FROM role_info r
    LEFT JOIN pg_roles cu ON cu.rolname = r.cur_user
    LEFT JOIN pg_roles su ON su.rolname = r.sess_user
),
tbl AS (
    SELECT
        c.oid,
        pg_get_userbyid(c.relowner) AS owner_name,
        c.relrowsecurity,
        c.relforcerowsecurity
    FROM pg_class c
    JOIN pg_namespace n ON n.oid = c.relnamespace
    WHERE n.nspname = 'public' AND c.relname = 'contact_enquiry'
)
SELECT
    roles.cur_user,
    roles.sess_user,
    roles.cur_rolsuper,
    roles.cur_rolbypassrls,
    roles.sess_rolsuper,
    roles.sess_rolbypassrls,
    (tbl.oid IS NOT NULL) AS contact_enquiry_exists,
    tbl.owner_name,
    tbl.relrowsecurity,
    tbl.relforcerowsecurity,
    CASE WHEN tbl.oid IS NOT NULL THEN has_table_privilege(roles.cur_user, tbl.oid, 'SELECT') ELSE false END AS can_select,
    CASE WHEN tbl.oid IS NOT NULL THEN has_table_privilege(roles.cur_user, tbl.oid, 'INSERT') ELSE false END AS can_insert,
    CASE WHEN tbl.oid IS NOT NULL THEN has_table_privilege(roles.cur_user, tbl.oid, 'UPDATE') ELSE false END AS can_update,
    CASE WHEN tbl.oid IS NOT NULL THEN has_table_privilege(roles.cur_user, tbl.oid, 'DELETE') ELSE false END AS can_delete
FROM roles
LEFT JOIN tbl ON true;
"""


def create_control_db_identity_router(
    *,
    session_store: Any,
    control_plane: Any,
) -> APIRouter:
    router = APIRouter()

    @router.get("/api/v1/admin/diagnostics/control-db-identity")
    def get_control_db_identity(request: Request) -> JSONResponse:
        token = request.cookies.get(SESSION_COOKIE_NAME)
        if not token or session_store is None:
            raise HTTPException(status_code=401, detail="Authentication required")

        session = session_store.get(token)
        if session is None or getattr(session, "revoked", False):
            raise HTTPException(status_code=401, detail="Authentication required")

        if getattr(session, "role_name", None) != "super_admin":
            raise HTTPException(status_code=403, detail="Super Admin access required")

        if getattr(session, "mfa_required", False) and not getattr(
            session, "mfa_verified", False
        ):
            raise HTTPException(status_code=403, detail="MFA verification required")

        platform_perms = getattr(session, "platform_permissions", set()) or set()
        if PlatformPermission.SECURITY_AUDIT_READ not in platform_perms:
            raise HTTPException(status_code=403, detail="Permission denied")

        pool = getattr(control_plane, "_pool", None)
        if pool is None:
            raise HTTPException(status_code=503, detail="Control plane pool unavailable")

        try:
            with pool.connection() as conn:
                row = conn.execute(_DIAGNOSTIC_SQL).fetchone()
        except Exception:
            raise HTTPException(
                status_code=503, detail="Control plane diagnostic query unavailable"
            ) from None

        if row is None:
            raise HTTPException(
                status_code=503, detail="Control plane diagnostic query unavailable"
            )

        if isinstance(row, dict):
            payload = {
                "current_user": row["cur_user"],
                "session_user": row["sess_user"],
                "current_user_rolsuper": bool(row["cur_rolsuper"]),
                "current_user_rolbypassrls": bool(row["cur_rolbypassrls"]),
                "session_user_rolsuper": bool(row["sess_rolsuper"]),
                "session_user_rolbypassrls": bool(row["sess_rolbypassrls"]),
                "contact_enquiry_exists": bool(row["contact_enquiry_exists"]),
                "contact_enquiry_owner": row["owner_name"],
                "relrowsecurity": row["relrowsecurity"],
                "relforcerowsecurity": row["relforcerowsecurity"],
                "can_select": bool(row["can_select"]),
                "can_insert": bool(row["can_insert"]),
                "can_update": bool(row["can_update"]),
                "can_delete": bool(row["can_delete"]),
            }
        else:
            payload = {
                "current_user": row[0],
                "session_user": row[1],
                "current_user_rolsuper": bool(row[2]),
                "current_user_rolbypassrls": bool(row[3]),
                "session_user_rolsuper": bool(row[4]),
                "session_user_rolbypassrls": bool(row[5]),
                "contact_enquiry_exists": bool(row[6]),
                "contact_enquiry_owner": row[7],
                "relrowsecurity": row[8],
                "relforcerowsecurity": row[9],
                "can_select": bool(row[10]),
                "can_insert": bool(row[11]),
                "can_update": bool(row[12]),
                "can_delete": bool(row[13]),
            }

        return JSONResponse(content=payload, headers={"Cache-Control": "no-store"})

    return router
