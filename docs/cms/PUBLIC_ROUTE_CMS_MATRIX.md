# Public Website CMS Control — Route-to-CMS Matrix

Scope: Main Website only. CMS admin lives under `/admin/cms/*` (16 modules).
Public delivery: SSR deployment uses server pages (`(public)/en/[..slug]`,
`(public)/bn/[..slug]`, `(public)/preview`); the Cloudflare Pages static
export stages client shells (`PublicCmsDelivery`, `PublicPreviewClient`,
`MarketplaceCmsDetail`) plus `_redirects` rewrites for `/en/*` and `/bn/*`.
Published content only is ever served publicly; drafts/previews require
auth or a single-use token.

| Public route | CMS control | Fallback (pre-seed only) |
|---|---|---|
| `/` (home) | CMS page slug `home` (`PublicCmsContent`, shell-wrapped) | Built-in landing page |
| `/about` | CMS page slug `about` | Built-in About page |
| `/products` | CMS page slug `products` | Built-in products page (demo catalogue cards) |
| `/marketplace` | CMS page slug `marketplace` | Built-in marketplace list |
| `/marketplace/[slug]` | CMS page slug = module slug (CMS-first, server + static client shell) | Built-in `MarketplaceDetail` catalogue entry |
| `/pricing` | CMS page slug `pricing` | Built-in pricing page |
| `/contact` | CMS page slug `contact` rendered above the preserved contact form/flow | Built-in contact page (incl. form submission) |
| `/onboarding` | CMS page slug `onboarding` rendered above the preserved onboarding flow | Built-in onboarding flow |
| `/privacy`, `/terms` | CMS page slugs `privacy`, `terms` | Built-in legal pages |
| `/en/[..slug]`, `/bn/[..slug]` | Arbitrary published CMS pages (locale-prefixed delivery; Pages: client shell + `_redirects`) | 404 |
| `/preview?token=` | Single-use preview exchange (SSR page / static client shell) | Error states, no content |
| `/login`, `/register`, `/forgot-password`, `/portal`, `/erp`, `/workspace/*`, `/services/*` | **Protected application logic — intentionally not CMS-converted** (auth flows, ERP workspace, Inqilab, services) | n/a |

## Global settings (Theme & Branding module)
Persisted as the dedicated system page `__site_theme__` through the normal
four-eyes workflow (no schema migration; a `cms_site_settings` table remains
a separately-approved future migration). Supported keys: `site_name`,
`tagline`, `primary_color`, `accent_color`, `logo_asset_id`,
`favicon_asset_id`, `font_family`, `footer_text`. Consumed by `PublicShell`
(brand name/tagline, logo, favicon, CSS variables `--cms-primary` /
`--cms-accent`, font family, footer text). Header/footer menus are managed
as navigation (`public_header` / `public_footer`) and consumed by the shell
with built-in navigation as pre-seed fallback.

## Typed blocks
`heading`, `paragraph`, `richtext`, `quote`, `button`, `image`, `list`,
`hero`, `features`, `cards`, `statistics`, `testimonials`, `faq`,
`announcement`, `pricing`, `site_settings` — validated server-side in
`_sanitize_blocks` (per-type field/length/URL rules + XSS rejection) and
rendered by the shared `CmsBlockRenderer` in preview, SSR delivery, and
static client delivery.

## Media
Uploads are malware-scanned (fail-closed), stored as real bytes in the
configured object-storage backend (Supabase/R2 via
`build_asset_storage_backend_from_env`), and served through
`GET /api/v1/public/cms/media/{id}/content` (PUBLIC + CLEAN only) or the
admin content endpoint (staff). No fabricated CDN URLs: `cdn_url` is the
content-endpoint path and exists only when bytes are actually stored.

## Caching
Public CMS pages: BFF sends `Cache-Control: public, s-maxage=60` (SSR);
the Pages Functions proxy passes headers through. Publish/emergency actions
run the existing revalidation hook on the SSR deployment. Worst-case
propagation bound on static hosting is the 60-second edge TTL.

## Known limitations (separate architectural items)
- `/en/*` and `/bn/*` on static Pages are client-rendered (no server
  metadata/OG from the SSR path; document title is set client-side).
- Marketplace detail CMS override on Pages is client-rendered; demo
  catalogue fallback remains until CMS detail pages are seeded.
- Admin & Roles provisioning is env/registry-managed (no in-app user CRUD).
