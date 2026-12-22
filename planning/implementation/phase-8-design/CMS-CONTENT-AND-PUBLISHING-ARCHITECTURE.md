# CMS Architecture, Content Model, Localization & Publishing Specification

**Status:** DESIGN ONLY — No CMS implementation, no content model creation, no publishing workflow deployment, no media security configuration.  
**Phase 8 Implementation:** NOT AUTHORIZED.  
**Last Updated:** 2026-12-12  

---

## Governance Classification Legend

| Classification | Meaning |
|---|---|
| **Existing Implemented Behavior** | Verified in repository source (`frontend/`, `bff/`, `platform/`) |
| **Existing Approved Architecture** | Approved via ADR-001/002/003 or Phase 7 governance records |
| **Proposed Design** | New design specification in this package; **NOT APPROVED** |
| **Open Decision (Owner Approval Required)** | Explicitly requires Project Owner sign-off before implementation |

---

## 1. Existing Architecture & Baseline

- **Existing Implemented Behavior:**
  - Frontend stack: Next.js 16, React 19, TypeScript (strict), Tailwind CSS 4 (`frontend/src/app/`).
  - Shells & Providers: `PublicShell` (`frontend/src/components/layout/PublicShell.tsx`), `AppShell` (`frontend/src/components/layout/AppShell.tsx`), `AuthContext` (`frontend/src/components/auth/AuthContext.tsx`), `bffFetch` (`frontend/src/lib/bff-client.ts`), `ThemeProvider`, and `LocaleProvider` (`frontend/src/components/i18n/LocaleProvider.tsx`) supporting `en-US` and `bn-BD`.
  - Admin separation: `frontend/src/app/(admin)/admin/page.tsx` is separated from customer routes.
- **Existing Approved Architecture:**
  - Database-per-tenant isolation (ADR-002); Central SaaS Control Database for platform-level registries.
  - BFF acts as the sole API gateway between Next.js and backend services; never expose Tryton, PostgreSQL, or internal IDs in customer-facing screens.
- **Conflict / Gap Identified (vs. 2026-12-11 Draft):**
  - The 2026-12-11 draft assumed an existing `/api/v1/cms` BFF surface and tenant-only `ContentFile` model. No `/api/v1/cms` endpoints exist in `bff/` today, and the prioritized Public Website + Hybrid VPS Marketplace requires **platform-scoped public CMS content** (editable by Erasyntech CMS staff/admins) in addition to optional future tenant-scoped notices.

---

## 2. CMS Architecture Specification (Proposed Design)

### 2.1 Content Domains
1. **Website Pages** (`CMSPage`): Marketing pages, VPS landing/detail/comparison pages, legal/compliance pages, about/contact.
2. **Navigation Menus** (`NavigationMenu`): Header, footer, and public/portal navigation trees with locale-aware labels and visibility rules.
3. **Homepage Sections & Hero Banners**: Structured modular sections (hero, value propositions, industry highlights, featured VPS packages, CTAs) backed by typed block schemas.
4. **Announcements**: Scheduled site-wide banners and maintenance/release notices with start/end windows.
5. **FAQs**: Categorized question/answer pairs (General, ERP, Standard VPS, Custom VPS & Quotations, Billing).
6. **Blog / Articles**: Long-form articles, release notes, and guides with author attribution, tags, and reading time.
7. **SEO Metadata**: Per-locale `seo_title`, `seo_description`, canonical URL, `og:image`, and `robots` directives (`index`/`noindex`).
8. **Media Library** (`MediaAsset`): Centralized, scanned, access-controlled image and document assets.
9. **Standard VPS Catalogue Content** (cross-referenced with `VPSProduct`): Marketing copy, localized feature bullets, and display ordering editable via CMS without hardcoding specs in frontend components.

### 2.2 CMS-to-BFF & Frontend Delivery Architecture
- **CMS-to-BFF Boundary:**
  - Next.js Server Components and Route Handlers communicate **only** with the Erasyntech BFF (`/api/v1/public/cms/*` for published public content; `/api/v1/admin/cms/*` for authenticated admin authoring/workflow).
  - Public endpoints return **only** `PUBLISHED` content whose `published_at <= now()` and `unpublish_at` (if set) `> now()`.
- **Public Content Delivery, ISR & Cache Invalidation:**
  - Public pages use Next.js Incremental Static Regeneration (ISR) with bounded short TTL (`revalidate = 60` seconds) and tag-based revalidation (`revalidateTag('cms-page:<slug>')`, `revalidateTag('cms-nav')`, `revalidateTag('vps-catalogue')`).
  - On `PUBLISHED`, `ARCHIVED`, or Emergency Unpublish transition, BFF immediately updates public query visibility and emits a signed server-to-server call to Next.js `/api/revalidate` to purge affected cache tags.
- **Preview Mode (Signed Single-Use Token Exchange):**
  - Authenticated CMS staff (`CMS_AUTHOR`, `CMS_EDITOR`, `CMS_REVIEWER`, `CMS_PUBLISHER`) with verified MFA request a short-lived, single-use signed preview token (`POST /api/v1/admin/cms/pages/{id}/preview-token`, `ttl = 15m`, unique `jti`, bound to `page_id`, `revision_id`, `actor_id`).
  - Opening `/api/preview?token=...` triggers a server-to-server exchange (`POST /api/v1/admin/cms/preview/exchange`) that atomically marks `jti` consumed (replays return `401`/`410`), sets an `HttpOnly`, `Secure`, `SameSite=Lax` preview cookie scoped to `(page_id, revision_id, exp)`, and renders with `Cache-Control: no-store, private` and `X-Robots-Tag: noindex, nofollow`.
  - **Revocation:** Calling `DELETE /api/v1/admin/cms/pages/{id}/preview-token`, or publishing/archiving the revision, revokes all active preview `jti` tokens for that revision.
  - **Preview SSR Retry & Fallback:** Preview SSR fetches BFF with `cache: "no-store"` (never ISR cache); on transient network error it retries once (`1s` backoff) and on failure renders `503 Preview Unavailable` without falling back to cached public content.
- **SEO & Metadata Handling:**
  - Next.js `generateMetadata()` fetches locale-specific SEO fields from BFF, emits `<link rel="alternate" hreflang="en-US" ...>` and `hreflang="bn-BD"`, and sets `noindex, nofollow` on preview, draft, and admin routes.
- **Error & Fallback Behavior:**
  - If BFF is temporarily unreachable during normal ISR revalidation, Next.js serves the last known good cached page (unless flagged for emergency unpublish).
  - On cold miss with BFF failure, render a clean branded fallback state (`PublicShell`) without exposing stack traces, BFF URLs, or internal error codes.

---

## 3. CMS Content Model (Proposed Design)

### 3.1 Core Entities Summary
- **`CMSPage`**: `id` (UUID), `page_type` (`landing` | `standard` | `article` | `faq_collection` | `vps_marketing`), `slug` (unique per scope), `status` (`DRAFT` | `IN_REVIEW` | `APPROVED` | `PUBLISHED` | `ARCHIVED`), `current_revision_id`, `published_revision_id`, `scheduled_publish_at`, `scheduled_unpublish_at`, `created_by`, `created_at`, `updated_at`.
- **`ContentRevision`**: `id` (UUID), `page_id`, `revision_number` (monotonic int), `blocks_json` (validated typed block array: `hero`, `rich_text`, `feature_grid`, `faq_list`, `vps_showcase`, `callout`, `image`, `cta`), `change_summary`, `created_by`, `created_at` (immutable).
- **`ContentTranslation`**: `id` (UUID), `revision_id`, `locale` (`en-US` | `bn-BD`), `title`, `excerpt`, `blocks_localized_json`, `seo_title`, `seo_description`, `og_image_asset_id`, `completeness_pct` (0–100), `translation_status` (`MISSING` | `IN_PROGRESS` | `COMPLETE` | `VERIFIED`), `updated_by`, `updated_at`.
- **`NavigationMenu`**: `id` (UUID), `location` (`public_header` | `public_footer` | `portal_help`), `items_json` (tree of `{ id, label_en, label_bn, href, target_page_id, visibility, order }`), `status`, `version`, `updated_by`, `updated_at`.
- **`MediaAsset`**: `id` (UUID), `filename_safe`, `mime_type`, `byte_size`, `sha256`, `width`, `height`, `storage_key` (private object key), `cdn_url` (signed/public CDN path for published assets), `alt_text_en`, `alt_text_bn`, `scan_status` (`PENDING` | `CLEAN` | `QUARANTINED`), `visibility` (`PUBLIC` | `ADMIN_ONLY`), `uploaded_by`, `created_at`.
- **`PublishingWorkflow`**: `id` (UUID), `entity_type`, `entity_id`, `revision_id`, `from_state`, `to_state`, `actor_id`, `actor_role`, `decision_note`, `created_at` (immutable audit trail).

---

## 4. Media Management & Upload Security (`SEC-03` — Proposed Design)

### 4.1 Media Lifecycle
```
UPLOAD ──▶ QUARANTINE ──▶ SCAN ──▶ CLEAN ──▶ PUBLISHABLE
                            │
                            └──▶ REJECTED (malware / corrupt / scan timeout / scanner unavailable)
```

- **Allowed File Types & Size Limits:**
  - Images: `image/jpeg`, `image/png`, `image/webp`, `image/avif` (max `5 MiB` per file). **SVG uploads are prohibited** for general editors to prevent stored XSS (unless a separate sanitization policy is explicitly approved).
  - Documents (spec sheets / guides): `application/pdf` (max `10 MiB`), served with `Content-Disposition: attachment` and `X-Content-Type-Options: nosniff`.
- **Secure Upload & Scan Pipeline:**
  1. **UPLOAD:** BFF validates RBAC permission (`cms:media:upload`), magic-byte MIME signature (never file extension alone), and byte size limit, then issues a short-lived pre-signed upload URL to an isolated **quarantine** bucket/prefix.
  2. **QUARANTINE & SCAN:** Asynchronous malware/antivirus scanner inspects the quarantined object (`scan_status = PENDING`).
  3. **SCAN OUTCOME:**
     - `CLEAN`: Strip EXIF/GPS metadata, re-encode/generate responsive WebP/AVIF variants (`thumbnail`, `card`, `hero`), record dimensions + SHA-256, and promote to the publishable storage prefix (`scan_status = CLEAN`).
     - `REJECTED` (malware detected, corrupt payload, **scan timeout, scanner failure, or unavailable scanning service** — fail-closed): Block promotion, never publish or serve, retain in isolated quarantine for security audit or purge per retention policy, and emit `AuditEvent`.
- **Dual-Boundary `CLEAN` Enforcement & Safe Delivery:**
  - **BFF Publishing Gate:** `CMSPage` / `ContentTranslation` cannot transition to `APPROVED` or `PUBLISHED` if any referenced `MediaAsset` has `scan_status != CLEAN` or missing `alt_text_en`.
  - **Storage / CDN Boundary:** Public CDN origins map **only** to the promoted `CLEAN` prefix; quarantined/rejected prefixes have public read denied at bucket/IAM policy level.
  - `ADMIN_ONLY` assets require authenticated BFF proxy or short-lived signed URLs; never exposed on public CDN paths.
- **Safe Replacement & Deletion:**
  - Replacing a `MediaAsset` creates a new `MediaAsset` version/ID and re-runs the full `QUARANTINE -> SCAN -> CLEAN` pipeline before swap.
  - Deleting or quarantining an active asset soft-deletes it (`is_deleted = true` / `scan_status = QUARANTINED`), immediately blocks public delivery, and triggers CDN/ISR cache invalidation.

---

## 5. Localization & Publishing Workflow (Proposed Design)

### 5.1 Localization (`en-US` and `bn-BD`) — `CMS-OD-02` & `G-14` (`APPROVED`, 2026-12-12)
- **Locale-Prefixed URLs with Localized Slugs (`CMS-OD-02` — `APPROVED` by Project Owner, 2026-12-12):**
  - English URLs use `/en/` (e.g., `/en/services/inventory`); Bangla URLs use `/bn/` (e.g., `/bn/services/inventory`).
  - Each locale maintains its own localized `slug` and SEO metadata (`seo_title`, `seo_description`).
  - **Canonical & `hreflang`:** Every published page emits a self-referencing `<link rel="canonical">` and bidirectional `<link rel="alternate" hreflang="en-US" ...>` / `hreflang="bn-BD" ...>` (plus `x-default` -> `/en/...`).
  - **Slug-Change Redirects:** When a published page's localized slug changes, BFF records an immutable `301`/`308` redirect mapping (`old_slug -> current_slug` per locale) so bookmarked/indexed URLs resolve cleanly.
  - **Locale Switching:** `LocaleSwitcher` / `LocaleProvider` resolves to the corresponding translated page slug in the target locale when `PUBLISHED`; if unavailable, falls back to the locale's fallback behavior.
- **Bangla Editorial Review (`G-14` — `APPROVED` by Project Owner, 2026-12-12):**
  - `bn-BD` content **must** receive approval from an authorized Bangla-proficient Reviewer (`cms:localization:review`) before `bn-BD` publication.
  - Machine translation may assist drafting but cannot independently approve or publish content.
  - Review must verify spelling, terminology, meaning, and editorial suitability.
  - Missing Bangla editorial approval blocks `bn-BD` publication.
- **Translation Completeness & Fallback:**
  - `ContentTranslation` computes `completeness_pct` across required fields (`title`, `blocks`, `seo_title`, `seo_description`, `MediaAsset.alt_text_bn`).
  - If `bn-BD` translation is `MISSING` or `IN_PROGRESS`, render `en-US` content with a subtle localized notice rather than a `404`.

### 5.2 Publishing Workflow (5-State Model)
```
DRAFT ──(Author/Editor: Submit for Review)──▶ IN_REVIEW
  ▲                                               │
  │ (Reviewer/Editor: Request Changes)            │ (Reviewer: Approve)
  └─────────────────────────────────────────── APPROVED
                                                  │ (Publisher: Publish Now / Schedule)
                                                  ▼
                                              PUBLISHED ──(Publisher: Archive)──▶ ARCHIVED
```
- **Role Separation (Proposed Design):**
  - `CMS_AUTHOR`: Create/edit `DRAFT` revisions; submit to `IN_REVIEW`. Cannot approve or publish.
  - `CMS_EDITOR`: Edit any `DRAFT`/`IN_REVIEW` content, manage navigation/media/translations; submit to `IN_REVIEW`.
  - `CMS_REVIEWER`: Review `IN_REVIEW` content; transition to `APPROVED` or return to `DRAFT` with mandatory feedback note.
  - `CMS_PUBLISHER` / `SUPER_ADMIN`: Transition `APPROVED` -> `PUBLISHED` (immediate or `scheduled_publish_at`) or `PUBLISHED` -> `ARCHIVED`.
- **Separation of Duties (`G-13` / `CMS-OD-01` — `APPROVED` by Project Owner, 2026-12-12):** Mandatory four-eyes publishing approval: the Author/Editor who created or submitted a revision to `IN_REVIEW` and the final Approver/Reviewer must be different individuals; Authors cannot approve their own content; publishing requires an authorized Reviewer/Approver; Emergency Unpublish (`SEC-06`) remains a separate, audited permission (`cms:page:emergency_unpublish`).
- **Scheduled Publishing SLA (`CMS-OD-03` — `APPROVED` by Project Owner, 2026-12-12):**
  - Scheduled target is **within 5 minutes** of configured `scheduled_publish_at` (defined as an SLA/acceptance target, not a hard guarantee).
  - Store all scheduled timestamps in **UTC**; display Bangladesh-local time (`Asia/Dhaka`) in the CMS Admin UI.
  - Failed publishing jobs retry with bounded backoff; repeated failures trigger administrator alerts.
  - After execution, confirm `status = PUBLISHED` and ISR/CDN cache revalidation, and record all events in `AuditEvent`.
- **Revision History & Audit:** Every state transition writes an immutable `PublishingWorkflow` record and `AuditEvent`. Content is never physically deleted; `ARCHIVED` removes it from public delivery while preserving audit/compliance history.

### 5.3 Emergency Unpublish & Revision Restore (`SEC-06` — Proposed Design)
Without adding extra states to the 5-state lifecycle, two distinct audited operations handle urgent remediation:
1. **Emergency Unpublish (`PUBLISHED -> ARCHIVED`):**
   - Authorized for `CMS_PUBLISHER` and `SUPER_ADMIN` (`cms:page:emergency_unpublish`) with mandatory `reason`, `actor_id`, and UTC timestamp logged to `PublishingWorkflow` and `AuditEvent`, plus immediate ops alert.
   - BFF immediately sets `status = ARCHIVED`, clears `published_revision_id`, revokes all active preview `jti` tokens, removes the page from `/api/v1/public/cms/*` (`404`/`410`), and marks any linked unsafe `MediaAsset` as `QUARANTINED` so neither the page, its media, nor preview paths remain accessible.
   - **Stale ISR / CDN Prevention & Fail-Closed Revocation Check:**
     - Public CMS HTML/CDN responses enforce `Cache-Control: public, s-maxage=60, stale-while-revalidate=0` (no stale-while-revalidate serving past expiry).
     - BFF calls Next.js `/api/revalidate` (and CDN purge) synchronously (`2s` timeout). Regardless of purge outcome, BFF writes an `emergency_unpublish_blocklist` entry (keyed by `slug` / `page_id`).
     - Authoritative revocation status is checked at the **Next.js Edge/Proxy (`proxy.ts`) before serving any public/ISR/CDN-cached CMS route** via `GET /api/v1/public/cms/status/{slug}` (`cache: "no-store"`).
     - **Fail-Closed Guarantee:** If `slug` is on `emergency_unpublish_blocklist`, Next.js immediately returns `404` (`Cache-Control: no-store`) even if ISR/CDN holds stale HTML. If the revocation status check itself is unavailable or times out, Next.js **fails closed** (`503 Service Unavailable`, `Cache-Control: no-store`) rather than serving potentially revoked cached content.
     - If `/api/revalidate` or CDN purge failed, BFF enqueues an async retry job with exponential backoff and ops alerting until purge succeeds.
2. **Controlled Revision Restore:**
   - Authorized for `CMS_EDITOR` / `CMS_PUBLISHER` (`cms:page:write`).
   - Selecting an older `ContentRevision` **clones** its blocks and translations into a **new** `DRAFT` revision (`revision_number = max + 1`, `restored_from_revision_id = target_id`), never overwriting or deleting historical revisions.
   - The restored `DRAFT` must pass through `IN_REVIEW -> APPROVED -> PUBLISHED` before going live.

---

## 6. CMS M1 Approved Decisions (Project Owner — 2026-12-12)

*Cross-reference: [`CMS-VPS-SECURITY-RBAC-AND-GOVERNANCE.md`](file:///d:/Erasyntech-ERP/planning/implementation/phase-8-design/CMS-VPS-SECURITY-RBAC-AND-GOVERNANCE.md) §3.*

| ID | Approved Decision | Authority & Date | Status |
|---|---|---|---|
| `G-13` / `CMS-OD-01` | Mandatory four-eyes publishing approval (`Author/Editor != Approver`, 5-state workflow preserved, emergency unpublish separate audited permission) | Project Owner (2026-12-12) | **APPROVED** |
| `CMS-OD-02` | Locale-prefixed URLs (`/en/`, `/bn/`) with localized slugs, canonical/`hreflang`, slug-change redirects, and locale-switch resolution | Project Owner (2026-12-12) | **APPROVED** |
| `G-14` | Mandatory Bangla editorial review by Bangla-proficient Reviewer before `bn-BD` publication (machine translation draft-only) | Project Owner (2026-12-12) | **APPROVED** |
| `CMS-OD-03` | Scheduled publishing SLA within 5 minutes (UTC storage, `Asia/Dhaka` admin display, retries, alerts, post-run cache/status confirmation, audit) | Project Owner (2026-12-12) | **APPROVED** |
