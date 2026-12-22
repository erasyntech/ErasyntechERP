# Demo Hosting Implementation Plan (Option 1)

**Date:** 2026-12-14  
**Branch:** `chore/phase7-ci-baseline` | **HEAD:** `3eaa05b`  
**Approved Architecture:** Cloudflare Pages (Frontend) + Render Free Web Service (BFF) + Existing Non-Production Supabase (PostgreSQL + Private Storage), **synthetic/demo data only**.  
**Status:** Planning & preparation only — no services created, no deployments, no database changes.

---

## 1. Configuration Requirements
- **Frontend (`frontend/next.config.ts`)**: Static export (`NEXT_STATIC_EXPORT=true`) disables Next.js `rewrites()`. Frontend must call the Render BFF via `NEXT_PUBLIC_BFF_URL`.
- **Backend (`bff/erasyntech_bff/app.py`)**: FastAPI ASGI app (`uvicorn erasyntech_bff.app:create_bff_app --factory --host 0.0.0.0 --port $PORT`).
- **Environment Variable Names (Values Omitted)**:
  - `ERASYNTECH_ENV=demo`
  - `ERASYNTECH_CONTROL_DSN`, `ERASYNTECH_TENANT_ADMIN_DSN`
  - `ERASYNTECH_TENANT_DB_HOST`, `ERASYNTECH_TENANT_DB_PORT`, `ERASYNTECH_TENANT_DB_PREFIX`, `ERASYNTECH_TENANT_DB_SSL_MODE=require`
  - `ERASYNTECH_SECRET_BACKEND`, `ALLOWED_ORIGINS` (e.g., `https://preview.erasyntech-public-preview.pages.dev`)
  - `TZ=UTC`

---

## 2. Proposed Render Service Configuration (Draft `render.yaml`)
```yaml
services:
  - type: web
    name: erasyntech-bff-demo
    runtime: python
    plan: free
    region: singapore
    buildCommand: pip install -r bff/requirements.txt
    startCommand: PYTHONPATH=platform:bff uvicorn erasyntech_bff.app:create_bff_app --factory --host 0.0.0.0 --port $PORT
    healthCheckPath: /health
    envVars:
      - key: PYTHON_VERSION
        value: 3.11.9
      - key: TZ
        value: UTC
      - key: ERASYNTECH_ENV
        value: demo
```
- **Limitations**: Free tier sleeps after 15m idle (30–60s cold-start); ephemeral local disk (do not store sessions or uploads on disk).

---

## 3. Supabase Connection & Storage Requirements
- **PostgreSQL**: Use Supavisor **Session mode** (not transaction mode) for Tryton 8.0.15 compatibility (`TB-06`), with `sslmode=require`.
- **Pre-Cutover Reconciliations**:
  - Reconcile `ae72cf4b-9aa1-413d-a549-46dbba6945` `company_id` (`1` vs `98`).
  - Verify `MOD-04` (`00000000-0000-4000-8000-000000000004`) entitlement.
- **Private Storage**: BFF-mediated uploads/downloads only, with ClamAV/size validation (`media_scanner.py`) and short-lived signed URLs.
- **Backup Limitation**: Non-production Supabase only; no production SLA or verified PITR (`OQ-017` open).

---

## 4. Frontend Integration Requirements
- Set `NEXT_PUBLIC_BFF_URL` to the Render service URL.
- Configure `ALLOWED_ORIGINS` on Render BFF to allow `https://preview.erasyntech-public-preview.pages.dev`.
- Cross-origin cookies require `SameSite=None; Secure` + CSRF token validation.
- UI must handle 502/503 cold-start responses gracefully when Render wakes from sleep.

---

## 5. Pre-Deployment Security & Readiness Checklist
- [ ] Tenant/company ID mapping (`1` vs `98`) reconciled.
- [ ] `MOD-04` entitlement verified.
- [ ] Supavisor Session-mode pooling verified.
- [ ] Authentication, CSRF, and cross-tenant isolation verified.
- [ ] Private Storage bucket authorization & file scanning verified.
- [ ] Strict `ALLOWED_ORIGINS` CORS configured.
- [ ] `/health` endpoint responding `200 OK`.
- [ ] Synthetic/demo data only confirmed (zero real customer data).

---

## 6. Deployment Sequence & Separate Approvals Required
1. **PO Approval**: Reconcile Control Plane / Supabase `company_id` (`1` vs `98`) and `MOD-04`.
2. **PO Approval**: Create Render Web Service and set environment secrets in Render Dashboard.
3. **PO Approval**: Verify `/health` and BFF-to-Supabase connectivity.
4. **PO Approval**: Set `NEXT_PUBLIC_BFF_URL` and redeploy Cloudflare Pages preview.
