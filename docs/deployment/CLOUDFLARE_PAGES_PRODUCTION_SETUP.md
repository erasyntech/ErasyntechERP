# Cloudflare Pages Production Frontend Setup (Option A)

This guide documents the dedicated **Production** Cloudflare Pages project setup for Erasyntech ERP.
The existing **`erasyntech-public-preview`** project remains **Preview-only** and must not be modified to target Production.

## 1. Create a Dedicated Cloudflare Pages Project

In Cloudflare Dashboard → **Workers & Pages** → **Create** → **Pages** → **Connect to Git**:

- **Repository:** `erasyntech/ErasyntechERP`
- **Project name:** e.g. `erasyntech-erp-production` (must be distinct from `erasyntech-public-preview`)
- **Production branch:** `main`
- **Root directory:** `frontend`
- **Build command:** `npm run build:static` *(or `pnpm build:static` — required so `NEXT_STATIC_EXPORT=true` emits `frontend/out/`; plain `npm run build` emits `.next/` only)*
- **Build output directory:** `out` *(relative to `frontend/`, matching `pages_build_output_dir = "frontend/out"` in root `wrangler.toml`)*

> Do **not** deploy until the environment variables below are configured and PR review is complete.
> Do **not** attach a custom domain or change DNS yet.

## 2. Production Environment Variables (Pages Functions)

Configure these under **Settings → Environment variables → Production** on the **new Production Pages project only**:

| Variable Name | Required Value | Notes |
|---|---|---|
| `BFF_ENVIRONMENT` | `production` | Enables strict Production proxy mode in `frontend/functions/api/v1/[[path]].ts` |
| `PROD_BFF_ORIGIN` | `https://erasyntech-bff.onrender.com` | Exact HTTPS origin; no path, query, fragment, port, or userinfo |
| `PROD_BFF_ALLOWED_HOST` | `erasyntech-bff.onrender.com` | Must match `PROD_BFF_ORIGIN` hostname and the approved Production allowlist |

### Strict Separation Guarantee

- On `erasyntech-public-preview`, leave `BFF_ENVIRONMENT` unset. It continues to use `PREVIEW_BFF_ORIGIN` and `PREVIEW_BFF_ALLOWED_HOST` exclusively.
- On the new Production Pages project, do **not** set `PREVIEW_BFF_ORIGIN` or `PREVIEW_BFF_ALLOWED_HOST`.
- The proxy rejects any non-approved host (including Preview hosts in Production mode), non-HTTPS origins, userinfo, paths, queries, fragments, and non-default ports with HTTP `503`.
- No Production secrets, database DSNs, API keys, or MFA keys are embedded in frontend assets.

## 3. Render Production BFF Verification (Do Not Change Yet)

Before enabling live traffic from the new Production Pages project, verify in **Render Dashboard** → `erasyntech-bff` (`srv-dcnpp34ipgvc73db1d50`) → **Environment**:

- `ALLOWED_ORIGINS` must include the exact new Production Pages origin (e.g. `https://<production-project>.pages.dev`) once created.
- Do **not** add Preview origins to Production `ALLOWED_ORIGINS`.
- Do **not** modify Render settings or deploy Render until separately approved.
