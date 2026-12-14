# Document 03 — CMS Architecture & Content Model

**Date:** 2026-12-05  
**Status:** **`DESIGN SPECIFICATION — NOT IMPLEMENTED`**  
**Boundary Rule:** The CMS manages **public marketing, catalog, editorial, and legal content only**. It must **never** become the source of truth for tenant employees, inventory, finance, invoices, or customer operational records (which remain in Tryton 8.0 / Tenant DBs and the Central Control DB).

---

## 1. Content Scope & Models

All content types support bilingual fields (`en-US` and `bn-BD` per `OQ-018`):

| Content Type | Purpose | Key Fields |
|---|---|---|
| **Landing & Company Pages** | `/`, `/about`, industry pages | `slug`, `locale`, `hero_title`, `hero_subtitle`, `sections[]`, `seo_meta` |
| **Service & Marketplace Catalog** | `/marketplace`, `/marketplace/[slug]` | `module_key` (linked to `MOD-ID` in Control DB, never `BLOCKED` modules), `display_name`, `summary`, `capabilities[]`, `benefits[]`, `preview_media` |
| **Pricing & Plan Descriptions** | `/pricing` | `tier_key`, `display_name`, `tagline`, `feature_bullets[]`, `illustrative_badge`, `cta_label` *(Note: commercial billing logic lives in Control Plane, not CMS)* |
| **Industry Pages** | `/industries/[slug]` | `industry_key`, `title`, `summary`, `recommended_bundle_copy` |
| **Blog / Articles & Announcements** | `/blog`, `/announcements` | `slug`, `title`, `excerpt`, `body_mdx`, `author_display`, `published_at`, `tags[]` |
| **Legal & Policy Documents** | Privacy, Terms, PDPA notices | `doc_key`, `version`, `effective_date`, `body_markdown`, `requires_reacceptance` |
| **Media Assets** | Images, PDFs, diagrams | `asset_id`, `object_key`, `mime_type`, `byte_size`, `sha256`, `alt_text_en`, `alt_text_bn` |

---

## 2. Editorial Workflow & RBAC

```mermaid
stateDiagram-v2
    [*] --> Draft
    Draft --> InReview : Submit for review
    InReview --> Draft : Request changes
    InReview --> Approved : Editor approves
    Approved --> Scheduled : Set publish_at
    Approved --> Published : Publish now
    Scheduled --> Published : Scheduler triggers
    Published --> Archived : Unpublish / retire
```

- **Editorial Roles**:
  - `cms_author`: Create/edit `Draft`, submit `InReview`.
  - `cms_reviewer`: Review and request changes or approve (`Approved`).
  - `cms_publisher`: Publish, schedule, archive, and trigger cache revalidation.
  - `cms_admin`: Manage CMS schemas/settings (strictly separated from tenant ERP roles and `SupportAccess`).
- **Revision History & Audit Trail**: Every save creates an immutable `cms_revision` snapshot (`revision_number`, `actor_id`, `diff_summary`, `created_at`). Publishing/archiving writes to the append-only audit log (`OQ-015`).

---

## 3. Media Security & Upload Validation

- **Allowed Types**: Strict allowlist (`image/png`, `image/jpeg`, `image/webp`, `application/pdf`). **SVG uploads blocked** (or strictly sanitized) to prevent stored XSS.
- **Validation**: Verify magic bytes (not just file extension), enforce max size (`5 MB` images, `15 MB` PDFs), strip EXIF/GPS metadata, and scan before marking `active`.
- **Storage**: Private object storage bucket (`S3` in `ap-southeast-1` per `OQ-020`) served via CDN/signed public distribution with `Content-Security-Policy` and `X-Content-Type-Options: nosniff`.

---

## 4. Next.js 16 Integration, ISR & BFF Boundary

- **API Boundary**: Next.js Server Components fetch published CMS content from Python BFF read endpoints (`GET /api/v1/cms/pages/{slug}?locale=...`, `GET /api/v1/cms/catalog`, etc.). Admin editorial mutations go through authenticated BFF endpoints (`POST /api/v1/cms/admin/...`) requiring `cms_*` roles + MFA (`OQ-013`) + CSRF.
- **Preview Mode**: Draft/InReview preview uses signed, short-lived preview tokens (`next/headers` `draftMode()`), never exposing unpublished content to public caches.
- **ISR & Revalidation**: Public pages use Next.js Incremental Static Regeneration (`revalidate`) + on-demand webhook revalidation (`revalidateTag` / `revalidatePath`) triggered by BFF upon `Published` / `Archived` transitions.
- **SEO**: Each published entry outputs `title`, `meta_description`, `canonical_url`, OpenGraph tags, and `hreflang` (`en-US` / `bn-BD`).
