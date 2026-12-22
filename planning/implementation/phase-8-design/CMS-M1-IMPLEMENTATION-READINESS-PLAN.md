# Erasyntech ERP — CMS M1 Implementation Readiness Plan

**Status:** PLANNING ONLY — **CMS M1 IMPLEMENTATION NOT AUTHORIZED**  
**Date:** 2026-12-12  
**Authoritative Baseline:** [`CMS-M1-FINAL-DESIGN-CLOSURE-REPORT.md`](file:///d:/Erasyntech-ERP/planning/implementation/phase-8-design/CMS-M1-FINAL-DESIGN-CLOSURE-REPORT.md) and the seven design documents in `planning/implementation/phase-8-design/`.

---

## 1. Approved Baseline & Remaining Open Decisions

- **Approved CMS M1 Decisions (Project Owner, 2026-12-12):**
  - `G-13 / CMS-OD-01`: Mandatory 4-eyes publishing approval (`Author/Editor != Approver`, 5-state workflow, separate audited Emergency Unpublish).
  - `CMS-OD-02`: Locale-prefixed URLs (`/en/`, `/bn/`) with localized slugs, canonical + `hreflang`, slug-change redirects, locale-switch resolution.
  - `G-14`: Mandatory Bangla-proficient Reviewer approval before `bn-BD` publication (machine translation draft-only).
  - `CMS-OD-03`: Scheduled publishing SLA within 5 minutes (UTC storage, `Asia/Dhaka` admin display, job retries, admin alerts, post-run status & cache confirmation, audit trail).
  - `G-05a`: Retain Next.js 16 / React 19 / Tailwind CSS 4, subject to mandatory compatibility gate before CMS M1 release (**gate not yet executed/passed**).
- **Remaining `OPEN` Decisions (Excluded from CMS M1 — Do NOT Block M1):**
  - `VPS-OD-01`, `VPS-OD-02`, `VPS-OD-03`, `VPS-OD-04`, `G-05b` (VPS billing/payment gateway), `UX-OD-01`, `UX-OD-02`.

---

## 2. Milestone Sequence & Dependency Graph

```
M1.1 (CMS Foundation, Content Model & PlatformPermission RBAC)
  ├──▶ M1.2 (Localization, Navigation & Slug Redirects)
  └──▶ M1.3 (Media Quarantine, Scanning & CLEAN Delivery)
          │
          ▼
       M1.4 (Editorial Workflow, Emergency Unpublish, Scheduled Publish & Audit)
          │
          ▼
       M1.5 (Admin UI, Signed Preview Tokens, ISR & SEO)
          │
          ▼
       M1.6 (Security, Integration, G-05a Compatibility Gate & Acceptance)
```

**Sequencing Rationale:**
- `M1.1` establishes the Control DB tables, `PlatformPermission` isolation (`SEC-01`), `proxy.ts` `/api/v1/admin/session` contract (`SEC-02`), and explicit DTO envelopes (`API-STD`) required by every downstream milestone.
- `M1.2` and `M1.3` depend on `M1.1` and can run in parallel.
- `M1.4` requires both `M1.2` (`G-14` Bangla review gate) and `M1.3` (`SEC-03` `CLEAN` media gate) before `APPROVED`/`PUBLISHED` transitions can be enforced.
- `M1.5` wires the 7 CMS Admin screens, single-use preview tokens, and Next.js ISR/SEO to `M1.4`'s publishing and emergency-unpublish APIs.
- `M1.6` executes end-to-end security/negative tests and the `G-05a` compatibility gate.

---

## 3. Milestone Specifications

### M1.1 — CMS Foundation, Content Model & Platform RBAC

1. **Objective and Scope:** Create the platform-scoped CMS data model (`CMSPage`, `ContentRevision`, `AuditEvent`), isolate `PlatformPermission` from tenant `Permission`, implement `/api/v1/admin/session?scope=cms`, and establish `PaginatedResponse<T>`, `BffApiError`, and optimistic-locking `version` contracts.
2. **Design-Document References:** `CMS-CONTENT-AND-PUBLISHING-ARCHITECTURE.md` §1–§3; `CMS-VPS-DATA-MODEL-AND-API-CONTRACT.md` §1, §2.0, §2.3; `CMS-VPS-SECURITY-RBAC-AND-GOVERNANCE.md` §1.1, §1.2.
3. **Expected Frontend/BFF/Backend Components:**
   - *Backend (`platform`):* CMS repository/service layer in Central Control DB package.
   - *BFF (`bff`):* `PlatformPermission` enum + explicit allowlists (`CMS_AUTHOR`, `CMS_EDITOR`, `CMS_REVIEWER`, `CMS_PUBLISHER`, `SUPER_ADMIN`), `GET /api/v1/admin/session?scope=cms`, `GET/POST/PUT /api/v1/admin/cms/pages`, `PublicCMSPageDTO`.
   - *Frontend (`frontend`):* Update `proxy.ts` `/admin/:path*` verification to call `/api/v1/admin/session` for `/admin/cms/*`.
4. **Expected Database Changes:** New Control DB migration (proposed `005_cms_core.sql`) for `cms_page`, `cms_content_revision`, and `cms_audit_event` (or extending `audit_event` with `cms_*` fields) with `version` column.
5. **Dependencies and Prerequisites:** Separate Project Owner M1 implementation authorization; Control DB migration baseline (`001`–`004`).
6. **Expected Files/Directories Likely Affected:**
   - *Known Existing:* `bff/erasyntech_bff/security.py`, `bff/erasyntech_bff/app.py`, `frontend/src/proxy.ts`, `frontend/src/lib/bff-client.ts`, `platform/erasyntech_control/sql/`.
   - *Proposed:* `bff/erasyntech_bff/cms_routes.py`, `bff/erasyntech_bff/platform_permissions.py`, `platform/erasyntech_control/cms_models.py`, `platform/erasyntech_control/sql/005_cms_core.sql`.
7. **Acceptance Criteria:** `TENANT_ADMIN` cannot inherit `PlatformPermission` (`403` on `/api/v1/admin/cms/*`); stale `expected_version` returns `409 Conflict`; `PaginatedResponse<T>` and `BffApiError` schemas validated.
8. **Security & Authorization Requirements:** `SEC-01` (no `frozenset(Permission)` wildcard), `SEC-02` (fail-closed `proxy.ts` + OQ-013 MFA `mfa_verified=true`), `SEC-04` (explicit DTOs), CSRF on all `POST`/`PUT`.
9. **Verification Strategy:** Automated unit tests for `PlatformPermission` allowlists, negative auth tests (`TENANT_ADMIN` -> `403`, unverified MFA -> `403`), optimistic-locking `409` tests, and `proxy.ts` mock tests.
10. **Rollback Strategy:** Down-migration / drop proposed CMS tables (zero impact on existing `001`–`004` tenant/control tables); revert `proxy.ts` to `/api/v1/admin/overview` for Super Admin only.
11. **Estimated Effort & Sequencing:** ~4–5 engineering days; **must complete first**.
12. **Explicit Out-of-Scope:** Media upload/scan, `bn-BD` review gate, scheduled publish worker, VPS tables/routes, Tryton modules.

---

### M1.2 — Localization, Navigation & Slug Redirects

1. **Objective and Scope:** Implement `ContentTranslation` (`en-US`, `bn-BD`), `NavigationMenu`, localized slug routing (`/en/`, `/bn/`), `301`/`308` slug-change redirects, translation completeness tracking, and missing-translation fallback.
2. **Design-Document References:** `CMS-CONTENT-AND-PUBLISHING-ARCHITECTURE.md` §2.2, §3.1, §5.1, §6 (`CMS-OD-02`, `G-14`); `CMS-VPS-DATA-MODEL-AND-API-CONTRACT.md` §1, §2.1, §2.3.
3. **Expected Frontend/BFF/Backend Components:**
   - *Backend/BFF:* `ContentTranslation` + `NavigationMenu` + `SlugRedirect` persistence; `GET /api/v1/public/cms/navigation`, `GET /api/v1/admin/cms/navigation`, `GET /api/v1/admin/cms/localization/completeness`, `bn-BD` reviewer approval flag (`G-14`).
   - *Frontend:* Locale-prefixed Next.js App Router wrapper (`/en/...`, `/bn/...`) integrated with existing `LocaleProvider` and `PublicShell`.
4. **Expected Database Changes:** Proposed `006_cms_localization_nav.sql` (`cms_content_translation`, `cms_navigation_menu`, `cms_slug_redirect`).
5. **Dependencies and Prerequisites:** `M1.1` completed.
6. **Expected Files/Directories Likely Affected:**
   - *Known Existing:* `frontend/src/components/i18n/LocaleProvider.tsx`, `frontend/src/components/layout/PublicShell.tsx`, `frontend/src/i18n/messages.ts`.
   - *Proposed:* `frontend/src/app/(public)/[locale]/...`, `bff/erasyntech_bff/cms_localization.py`, `platform/erasyntech_control/sql/006_cms_localization_nav.sql`.
7. **Acceptance Criteria:** `/en/...` and `/bn/...` resolve per-locale slugs; changing a published slug creates a redirect; `bn-BD` cannot publish without `G-14` Bangla Reviewer approval; missing `bn-BD` falls back to `en-US` with `fallback_locale_used: true`.
8. **Security & Authorization Requirements:** Only `CMS_REVIEWER` with Bangla-reviewer capability can set `G-14` approval; machine translation cannot self-approve; validate redirect targets to prevent open redirects.
9. **Verification Strategy:** Unit tests for completeness calculation, `G-14` publish-block check, redirect-loop prevention, and `LocaleProvider` sync tests.
10. **Rollback Strategy:** Drop `006` tables; disable `[locale]` route prefix behind feature flag.
11. **Estimated Effort & Sequencing:** ~4 engineering days; parallelizable with `M1.3` after `M1.1`.
12. **Explicit Out-of-Scope:** Media scanning, scheduled publishing, VPS catalogue routes, ERP `/services` 5-tile changes.

---

### M1.3 — Media Management & Security (`SEC-03`)

1. **Objective and Scope:** Implement `MediaAsset` lifecycle (`UPLOAD -> QUARANTINE -> SCAN -> CLEAN | REJECTED -> PUBLISHABLE`), magic-byte MIME validation, SVG prohibition, EXIF stripping, WebP/AVIF derivatives, and dual-boundary `CLEAN` enforcement.
2. **Design-Document References:** `CMS-CONTENT-AND-PUBLISHING-ARCHITECTURE.md` §4 (`SEC-03`); `CMS-VPS-DATA-MODEL-AND-API-CONTRACT.md` §1, §2.3; `CMS-VPS-SECURITY-RBAC-AND-GOVERNANCE.md` §1.2, §5 (`CMS-SEC-03`).
3. **Expected Frontend/BFF/Backend Components:**
   - *BFF:* `POST /api/v1/admin/cms/media/upload-url`, scan-result callback/worker, `DELETE /api/v1/admin/cms/media/{id}`, `ADMIN_ONLY` signed-proxy endpoint.
   - *Worker/Storage:* Quarantine prefix -> AV scanner -> EXIF strip + image processor -> `CLEAN` prefix.
4. **Expected Database Changes:** Proposed `007_cms_media.sql` (`cms_media_asset` with `scan_status`, `sha256`, `visibility`, `is_deleted`).
5. **Dependencies and Prerequisites:** `M1.1` completed; local/non-prod object storage & AV scanner mock/service for dev/CI.
6. **Expected Files/Directories Likely Affected:**
   - *Proposed:* `bff/erasyntech_bff/cms_media.py`, `platform/erasyntech_control/media_scanner.py`, `platform/erasyntech_control/sql/007_cms_media.sql`.
7. **Acceptance Criteria:** SVG upload rejected (`415`/`422`); >5 MiB image rejected (`413`/`422`); scan timeout/failure/unavailable service sets `REJECTED` (fail-closed); only `CLEAN` assets linkable to `PUBLISHED` pages; deletion/quarantine blocks delivery.
8. **Security & Authorization Requirements:** `SEC-03` dual enforcement (BFF + storage/CDN prefix policy); `Content-Disposition: attachment` + `X-Content-Type-Options: nosniff` on PDFs; `cms:media:upload` permission check.
9. **Verification Strategy:** Negative tests with EICAR test payload, fake-extension SVG, oversized files, simulated scanner timeout, and EXIF-strip verification.
10. **Rollback Strategy:** Drop `007` table; revoke upload-url endpoint.
11. **Estimated Effort & Sequencing:** ~4–5 engineering days; parallelizable with `M1.2` after `M1.1`.
12. **Explicit Out-of-Scope:** Public CDN production provisioning, VPS attachments.

---

### M1.4 — Editorial Workflow, Scheduled Publishing & Emergency Recovery (`SEC-06`)

1. **Objective and Scope:** Implement the 5-state workflow (`DRAFT -> IN_REVIEW -> APPROVED -> PUBLISHED -> ARCHIVED`), strict 4-eyes separation (`G-13/CMS-OD-01`), scheduled publishing (`CMS-OD-03`, 5-min SLA, UTC storage, retries, alerts), Emergency Unpublish (`emergency_unpublish_blocklist` + `GET /api/v1/public/cms/status/{slug}`), and Revision Restore.
2. **Design-Document References:** `CMS-CONTENT-AND-PUBLISHING-ARCHITECTURE.md` §5.2, §5.3, §6; `CMS-VPS-DATA-MODEL-AND-API-CONTRACT.md` §1, §2.1, §2.3.
3. **Expected Frontend/BFF/Backend Components:**
   - *BFF:* `submit-review`, `approve`, `publish`, `archive`, `emergency-unpublish`, `restore-revision`, `GET /api/v1/public/cms/pages/{slug}`, `GET /api/v1/public/cms/status/{slug}`.
   - *Worker:* Scheduled publish poller (UTC, retry with backoff, alert on repeated failures, ISR purge trigger).
4. **Expected Database Changes:** Proposed `008_cms_workflow_schedule.sql` (`cms_publishing_workflow`, `cms_emergency_unpublish_blocklist`, `cms_scheduled_job`).
5. **Dependencies and Prerequisites:** `M1.1`, `M1.2` (`G-14` check), `M1.3` (`CLEAN` media check).
6. **Expected Files/Directories Likely Affected:**
   - *Proposed:* `bff/erasyntech_bff/cms_workflow.py`, `bff/erasyntech_bff/cms_scheduler.py`, `platform/erasyntech_control/sql/008_cms_workflow_schedule.sql`.
7. **Acceptance Criteria:** Author cannot approve own revision (`403`); Emergency Unpublish removes public page (`404`) and blocks stale ISR HTML even when `/api/revalidate` fails; Revision Restore creates new `DRAFT` without mutating history; scheduled jobs record UTC execution and audit events.
8. **Security & Authorization Requirements:** `G-13` 4-eyes enforcement, `cms:page:emergency_unpublish` restricted to `CMS_PUBLISHER`/`SUPER_ADMIN`, fail-closed `503` if status check unavailable.
9. **Verification Strategy:** Workflow state-machine tests, 4-eyes negative tests, simulated `/api/revalidate` failure + blocklist test, scheduler retry/alert unit tests.
10. **Rollback Strategy:** Pause scheduler worker; drop `008` tables.
11. **Estimated Effort & Sequencing:** ~5 engineering days; requires `M1.2` and `M1.3`.
12. **Explicit Out-of-Scope:** VPS quotation workflow, Tryton workflow changes.

---

### M1.5 — Admin UI, Signed Preview Tokens, ISR & SEO

1. **Objective and Scope:** Build the 7 CMS Admin screens (`/admin/cms*`), Next.js ISR (`revalidate = 60`, tag purge, `stale-while-revalidate=0`), signed single-use preview token flow (`/api/preview`, `POST /preview/exchange`, `no-store` 1-retry), `Asia/Dhaka` schedule display, and SEO metadata (`canonical`, `hreflang`).
2. **Design-Document References:** `CMS-ADMIN-UX-UI-SPECIFICATION.md` §1–§3 (screens 1–7, 14–15 read-only); `CMS-CONTENT-AND-PUBLISHING-ARCHITECTURE.md` §2.2; `CUSTOMER-PORTAL-AND-FRONTEND-UX-SPECIFICATION.md` §1.
3. **Expected Frontend/BFF/Backend Components:**
   - *BFF:* `POST /api/v1/admin/cms/pages/{id}/preview-token`, `POST /api/v1/admin/cms/preview/exchange`, `DELETE .../preview-token`.
   - *Frontend:* `/admin/cms`, `/admin/cms/pages`, `/admin/cms/pages/[id]`, `/admin/cms/navigation`, `/admin/cms/media`, `/admin/cms/localization`, `/admin/cms/queue`, `/api/revalidate`, `/api/preview`, public CMS page renderer in `PublicShell`.
4. **Expected Database Changes:** Proposed `009_cms_preview_tokens.sql` (`cms_preview_token` with `jti`, `consumed_at`, `revoked_at`, `expires_at`).
5. **Dependencies and Prerequisites:** `M1.4` completed.
6. **Expected Files/Directories Likely Affected:**
   - *Known Existing:* `frontend/src/components/layout/PublicShell.tsx`, `frontend/src/components/layout/AppShell.tsx`, `frontend/src/proxy.ts`.
   - *Proposed:* `frontend/src/app/(admin)/admin/cms/...`, `frontend/src/app/api/preview/route.ts`, `frontend/src/app/api/revalidate/route.ts`, `frontend/src/components/cms/...`.
7. **Acceptance Criteria:** All 7 CMS Admin screens functional with clean empty states and `Asia/Dhaka` scheduled-time display; preview token single-use (`jti` consumed, replay `401`/`410`, `15m` TTL, `noindex`); `proxy.ts` blocks unprivileged/un-MFA access to `/admin/cms/*`.
8. **Security & Authorization Requirements:** `SEC-02` `proxy.ts` check, `no-store` preview SSR, typed JSON block rendering (no raw unsanitized HTML/XSS), server-to-server secret on `/api/revalidate`.
9. **Verification Strategy:** React Testing Library / Vitest component tests, preview token replay/expiry integration tests, `proxy.ts` revocation check tests, accessibility (WCAG) checks.
10. **Rollback Strategy:** Disable `/admin/cms` routes in `proxy.ts` and revert public CMS page routes.
11. **Estimated Effort & Sequencing:** ~6–7 engineering days; requires `M1.4`.
12. **Explicit Out-of-Scope:** The 8 VPS Admin screens (`/admin/vps/*`) and 10 Customer VPS screens (`/vps*`, `/portal/vps/*`).

---

### M1.6 — Security, Integration & `G-05a` Compatibility Acceptance

1. **Objective and Scope:** Execute end-to-end CMS M1 security tests (`CMS-SEC-01`–`05`), functional acceptance tests (`CMS-ACC-01`–`05`), and the mandatory `G-05a` compatibility gate (dependency compatibility, TypeScript typecheck, lint, production build, automated tests, focused CMS integration verification).
2. **Design-Document References:** `CMS-VPS-SECURITY-RBAC-AND-GOVERNANCE.md` §3 (`G-05a`), §5 (`CMS-ACC-*`, `CMS-SEC-*`); `CMS-M1-FINAL-DESIGN-CLOSURE-REPORT.md` §8.
3. **Expected Frontend/BFF/Backend Components:** Test suites only (no new product features).
4. **Expected Database Changes:** None.
5. **Dependencies and Prerequisites:** `M1.1`–`M1.5` completed.
6. **Expected Files/Directories Likely Affected:**
   - *Known Existing:* `frontend/src/__tests__/`, `bff/tests/`, `platform/tests/`.
   - *Proposed:* `bff/tests/test_cms_m1_security.py`, `frontend/src/__tests__/cms-m1.test.tsx`, `platform/tests/test_cms_m1.py`.
7. **Acceptance Criteria:** 100% pass on `CMS-ACC-01`–`05`, `CMS-SEC-01`–`05`, TypeScript `tsc --noEmit`, ESLint, `next build`, and existing regression suites (including `Custom Solutions` 5-tile hub preservation).
8. **Security & Authorization Requirements:** Full verification of `SEC-01`–`SEC-06`, XSS sanitization, CSRF, MFA, and audit completeness.
9. **Verification Strategy:** Automated CI/local pytest + Vitest + Next.js production build + manual walkthrough of 4-eyes, Bangla review, preview, and emergency unpublish.
10. **Rollback Strategy:** Halt release; fix failing gate before any deployment authorization.
11. **Estimated Effort & Sequencing:** ~3 engineering days; final M1 gate.
12. **Explicit Out-of-Scope:** External Linux staging (`OQ-017`/`TB-06`), VPS M2–M5, payment gateway, production deployment.

---

## 4. Summary: Effort, Boundaries, Risks & Open Decisions

- **Total Estimated CMS M1 Effort:** ~26–29 engineering days across 6 milestones (`M1.2` and `M1.3` overlap in parallel).
- **Proposed Implementation Boundaries:** Strictly platform-scoped CMS (`bff/`, `platform/`, `frontend/`) without touching Tryton ERP modules, `Custom Solutions` (`/services/*`), or VPS/billing/staging.
- **Key Risks & Prerequisites:**
  1. `G-05a` compatibility gate has **not** run yet; Next.js 16 + React 19 + Tailwind CSS 4 build/lint/test verification is mandatory in `M1.6`.
  2. External AV/malware scanner availability in dev/CI must be mocked/sandboxed cleanly without external cloud provisioning.
  3. Separate Project Owner authorization is required before starting `M1.1`.
- **Decisions Still `OPEN` (7 Decisions — Do Not Block M1):** `VPS-OD-01`, `VPS-OD-02`, `VPS-OD-03`, `VPS-OD-04`, `G-05b`, `UX-OD-01`, `UX-OD-02`.

---

**IMPLEMENTATION PLAN PREPARED — CMS M1 IMPLEMENTATION NOT AUTHORIZED. SEPARATE PROJECT OWNER APPROVAL REQUIRED.**
