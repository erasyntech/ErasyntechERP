# Full Public Website CMS Control Matrix

Scope: **main public website only** (`/`, public marketing/info routes, public locale delivery, public preview).  
Out of scope (protected/system): `/admin/*` (CMS admin itself), `/login`, `/forgot-password`, `/register` form/auth logic, `/portal/*`, `/erp`, `/workspace/*`, `/services/*`, `/invite/*`, Inqilab/Tryton.

Legend: **CMS** = editable via CMS admin (published content wins). **Protected** = system/business logic, not arbitrary CMS content. **Presentation-only CMS** = labels/copy/ordering/visibility only.

## Shared public chrome (all public pages using `PublicShell`)

| Route | Element/Section | Current source | CMS field/block | Admin module | Locale | Publish behavior | Status |
|---|---|---|---|---|---|---|---|
| (shared) | Brand name | `__site_theme__` setting `site_name` (fallback: Erasyntech ERP) | `site_settings.site_name` | Theme & Branding | shared (global) | 4-eyes page publish | CMS-editable content |
| (shared) | Tagline | `__site_theme__` `tagline` (fallback: locale copy) | `site_settings.tagline` | Theme & Branding | shared | 4-eyes | CMS-editable content |
| (shared) | Logo image | `__site_theme__` `logo_asset_id` -> public media content endpoint (fallback: "E" mark) | `site_settings.logo_asset_id` | Theme & Branding + Media | shared | 4-eyes + media CLEAN/public | CMS-editable design/presentation |
| (shared) | Favicon | `__site_theme__` `favicon_asset_id` (fallback: default favicon) | `site_settings.favicon_asset_id` | Theme & Branding + Media | shared | 4-eyes | CMS-editable design/presentation |
| (shared) | Primary/accent colors | `__site_theme__` `primary_color`/`accent_color` (CSS vars `--cms-primary/--cms-accent`) | `site_settings.primary_color/accent_color` | Theme & Branding | shared | 4-eyes | CMS-editable design/presentation |
| (shared) | Typography/font | `__site_theme__` `font_family` (fallback: default sans) | `site_settings.font_family` | Theme & Branding | shared | 4-eyes | CMS-editable design/presentation |
| (shared) | Header nav items/labels/URLs/order | CMS navigation `public_header` (fallback: built-in nav list) | Navigation items | Navigation / Header & Footer | `label_en`/`label_bn` | 4-eyes | CMS-editable content+presentation |
| (shared) | Header CTA (Sign in label) | theme `sign_in_label` (fallback locale) | `site_settings.sign_in_label` | Theme & Branding | shared/global label | 4-eyes | CMS-editable content |
| (shared) | Header CTA (Get started label/link) | theme `get_started_label`/`get_started_href` (fallback `/register`) | `site_settings.get_started_label/get_started_href` | Theme & Branding | shared | 4-eyes | CMS-editable content+presentation |
| (shared) | Footer headings | theme `footer_platform_heading/workspaces_heading/account_heading` (fallback locale) | site_settings keys | Theme & Branding | shared | 4-eyes | CMS-editable content |
| (shared) | Footer text/copyright | theme `footer_text`/`copyright_text` (fallback locale) | site_settings keys | Theme & Branding | shared | 4-eyes | CMS-editable content |
| (shared) | Footer nav extra links | CMS navigation `public_footer` (additive) | Navigation items | Navigation / Header & Footer | en/bn labels | 4-eyes | CMS-editable content |
| (shared) | Footer default link set (Marketplace/Pricing/Onboarding/ERP/Portal/Contact/Login/Register/Reset/Privacy/Terms) | Built-in footer links in `PublicShell.tsx` (labels partly locale fallback) | **GAP**: not fully CMS-managed as structured link groups; only headings/text/extra nav editable | Theme & Branding / Navigation | locale literals present | n/a | **REMAINING GAP** (protected-safe structure, but labels/targets should be CMS link groups) |
| (shared) | Theme toggle / locale switcher behavior | Code (`ThemeToggle`, `LocaleProvider`) | n/a | n/a | en-US/bn-BD | n/a | Protected functional logic (presentation of labels is localized) |
| (shared) | Mobile nav open/close/accessibility | Code | n/a | n/a | n/a | n/a | Protected functional logic |

## Public routes

| Route | Element/Section | Current source | CMS field/block | Admin module | Locale | Publish behavior | Status |
|---|---|---|---|---|---|---|---|
| `/` | All homepage marketing sections (hero, stats, features, industries, modules, pricing highlights, trust, CTA) | CMS page slug `home` when published; **fallback is hardcoded TSX in `app/page.tsx`** | Any typed blocks (`hero`, `features`, `cards`, `statistics`, `testimonials`, `faq`, `announcement`, `pricing`, `button`, `image`, `richtext`, etc.) | Pages / Visual Builder | en-US/bn-BD revisions | 4-eyes publish; public reads published only | CMS-editable when published; **fallback still source-coded (GAP)** |
| `/about` | About hero/mission/vision/story/values/CTA | CMS slug `about` when published; fallback hardcoded TSX | typed blocks | Pages / Visual Builder | en-US/bn-BD | 4-eyes | CMS-editable when published; fallback source-coded (GAP) |
| `/products` | Product catalogue presentation, Inqilab section, cards/labels/ordering | CMS slug `products` when published; fallback hardcoded TSX + `demo-data.ts` catalogue | typed blocks/cards/features | Pages / Visual Builder / Products & Services | en-US/bn-BD | 4-eyes | CMS-editable when published; fallback source-coded (GAP); entitlement logic protected |
| `/marketplace` | Listing title/description/categories/cards/featured/CTAs | CMS slug `marketplace` when published; fallback hardcoded TSX + `demo-data.ts` | typed blocks/cards | Pages / Visual Builder | en-US/bn-BD | 4-eyes | CMS-editable when published; fallback source-coded (GAP) |
| `/marketplace/[slug]` | Module detail presentation/copy/images/CTA | CMS page slug = module slug when published (SSR + static client shell); fallback `MarketplaceDetail` + `demo-data.ts` | typed blocks | Pages / Visual Builder | en-US/bn-BD | 4-eyes | CMS-editable when published; fallback source-coded (GAP) |
| `/marketplace/[slug]` | Price/entitlement/provisioning/access decisions | System/business logic | n/a | n/a | n/a | n/a | Protected functional logic |
| `/pricing` | Plan copy/features/FAQ/CTA presentation | CMS slug `pricing` when published; fallback hardcoded TSX + `demo-data.ts` | typed blocks/pricing/faq | Pages / Visual Builder | en-US/bn-BD | 4-eyes | CMS-editable when published; fallback source-coded (GAP) |
| `/pricing` | Actual billing/pricing calculations/entitlements/payment | System logic | n/a | n/a | n/a | n/a | Protected functional logic |
| `/contact` | Contact page intro/copy/address/labels | CMS slug `contact` rendered above preserved form when published; fallback hardcoded TSX | typed blocks | Pages / Visual Builder | en-US/bn-BD | 4-eyes | CMS-editable when published; fallback source-coded (GAP) |
| `/contact` | Contact form submission/validation/rate limiting/backend flow | Existing BFF/public API flow | n/a | n/a | n/a | n/a | Protected functional logic |
| `/onboarding` | Onboarding intro/instructions/explanatory sections | CMS slug `onboarding` rendered above preserved flow when published; fallback hardcoded TSX | typed blocks | Pages / Visual Builder | en-US/bn-BD | 4-eyes | CMS-editable when published; fallback source-coded (GAP) |
| `/onboarding` | Registration/onboarding/provisioning/security behavior | Existing auth/provisioning flow | n/a | n/a | n/a | n/a | Protected functional logic |
| `/privacy` | Legal content/title/body | CMS slug `privacy` when published; fallback hardcoded TSX | typed blocks/richtext/heading | Pages / Visual Builder | en-US/bn-BD | 4-eyes | CMS-editable when published; fallback source-coded (GAP) |
| `/terms` | Legal content/title/body | CMS slug `terms` when published; fallback hardcoded TSX | typed blocks/richtext/heading | Pages / Visual Builder | en-US/bn-BD | 4-eyes | CMS-editable when published; fallback source-coded (GAP) |
| `/en/[...slug]` | Any published CMS page by slug (locale en) | CMS public page API (`LocalizedCmsPageView` SSR; static shell on Pages export) | all typed blocks + SEO fields | Pages/SEO/Publishing | en-US (bn fallback indicator supported) | 4-eyes; public published only | CMS-editable content |
| `/bn/[...slug]` | Any published CMS page by slug (locale bn) | same | same | same | bn-BD (en fallback indicator) | 4-eyes | CMS-editable content |
| `/preview?token=...` | Draft preview render (single-use token exchange) | SSR preview page / static `PublicPreviewClient` token exchange | draft revision blocks | Preview/Publishing | locale param | tokenized, noindex, no-store | Protected preview (authorized) |
| `/register` | Introductory copy around registration | CMS slug `register` rendered above preserved form when published; fallback null (form remains) | typed blocks | Pages / Visual Builder | en-US/bn-BD | 4-eyes | CMS-editable when published (form protected) |
| `/register` | Registration/auth/tenant creation flow | System logic | n/a | n/a | n/a | n/a | Protected functional logic |
| `/login` | Login copy | Hardcoded TSX (auth) | n/a (protected) | n/a | mixed | n/a | Protected functional logic/UI |
| `/forgot-password` | Password reset copy/flow | Hardcoded TSX (auth) | n/a | n/a | n/a | n/a | Protected functional logic |

## CMS admin / API / delivery controls (existing)

| Route | Element/Section | Current source | CMS field/block | Admin module | Locale | Publish behavior | Status |
|---|---|---|---|---|---|---|---|
| `/admin/cms/*` | 16 CMS modules | `CmsAdminClient.tsx` + BFF CMS routes | pages/blocks/nav/media/theme/publish/seo/languages/versions/audit/etc. | CMS Admin | en-US/bn-BD fields where supported | RBAC + 4-eyes + audit | Implemented (admin UI) |
| `/api/v1/admin/cms/*` | CMS mutations/reads | BFF + `CmsService` | n/a | n/a | n/a | RBAC/CSRF/audit enforced | Implemented |
| `/api/v1/public/cms/*` | Public published content + media | BFF public routes | n/a | n/a | locale query | published/CLEAN only | Implemented |

## Key gaps blocking ?Complete?

(Updated after this slice: register now has a CMS intro slot; header CTA labels/links and footer headings/copyright are theme-settings editable.)

Additional phase-2 controls (this branch, local):
- Header: CMS-consumable `header_config_json` (layout, logo_position, logo_size sm/md/lg, sticky, show_sign_in/get_started/locale_switcher/theme_toggle, mobile_nav_enabled). Admin editor in Theme & Branding.
- Footer: CMS-consumable `footer_config_json` (layout 3col/4col, columns[] with locale headings + links[visible/url/label_en/bn], social_links[], contact email/phone/address_en/bn). Rendered by PublicShell with safe fallback to default footer.
- Navigation: `public_header`/`public_footer` remain CMS-managed; nav visibility respects `visible !== false`.
- Bootstrap: admin-assisted "Bootstrap missing default content" action creates missing draft pages/locales + nav drafts via existing CMS APIs (no migration, no auto-seed). Publishing still requires normal four-eyes workflow.


1. **Hardcoded fallback remains source-coded** for home/about/products/marketplace/pricing/contact/onboarding/legal/register intro. Published CMS overrides work, but default visible content is still in TSX/demo-data until seeded/published via CMS. A no-migration bootstrap/default-content seeding mechanism (admin-triggered, separately approved for data seeding) or full removal of fallback copy requires a product decision.
2. **Footer default link groups/structure** are not fully CMS-editable as structured data (only headings/text/extra footer nav items are). Header/footer layout variants/responsive breakpoint controls are not exposed as full layout builder controls.
3. **Marketplace listing/catalogue presentation** still uses `demo-data.ts` fallback; product/module catalogue source-of-truth boundary needs a CMS-managed presentation model (without touching protected entitlements/provisioning/pricing logic).
4. **Locale completeness** not fully verified for every field/route (static `/en/*`/`bn/*` are client-rendered shells; SSR metadata/OG parity differs on static Pages). Register/login/forgot-password are not fully localized/CMS-presented.
5. **Tests** do not yet cover every public route ? locale ? publish/preview/permission/cache/static-output/protected-flow matrix.
6. **No new schema migration / no data seeding** performed (gated). No push/PR/merge/deploy.

## Protected (must remain code-controlled)

Auth/session/MFA/CSRF/RBAC, contact submission backend, onboarding provisioning/tenant creation, entitlements/pricing calculations/payments, ERP/Tryton/workspace, `/services/*`, module access/blocked-module rules, public API auth boundaries, draft-vs-published enforcement.
