# CMS & Hybrid VPS Security, RBAC, Decision Register & CMS M1 Package

**Status:** DESIGN ONLY — No implementation, no IAM/secret changes, no Git/PR operations, no Phase 8 execution.  
**Phase 8 / CMS M1 Implementation:** NOT AUTHORIZED.  
**Last Updated:** 2026-12-12  

---

## 1. Security & RBAC Matrix (`SEC-01`, `SEC-02` — Proposed Design)

### 1.1 `PlatformPermission` Isolation (Remediation of `bff/erasyntech_bff/security.py`)
- **Existing Code Risk:** In `bff/erasyntech_bff/security.py:66`, `ROLE_PERMISSIONS["tenant_admin"] = frozenset(Permission)` grants every member of `Permission`. Adding `cms:*` or `vps:*` to `Permission` would automatically grant platform CMS/VPS admin privileges to tenant administrators.
- **Required Architecture Remediation:**
  - Define a separate `PlatformPermission(str, Enum)` for platform-scoped CMS, VPS, and Security operations, completely isolated from tenant-scoped `Permission`.
  - Replace any `frozenset(...)` wildcard assignment with **explicit per-role allowlists** (`frozenset({ ... })`) for every role.
  - Enforce least privilege and separation of duties across CMS, VPS, Tenant, and Customer roles:

| Role | Explicit `PlatformPermission` Allowlist |
|---|---|
| `CUSTOMER_USER` | None (`PlatformPermission` empty; customer portal routes authorize via `session.customer_id`) |
| `TENANT_ADMIN` | None (`Permission` ERP tenant scope only; zero `PlatformPermission` access) |
| `CMS_AUTHOR` | `cms:page:read`, `cms:page:write_own`, `cms:page:submit_review`, `cms:media:upload`, `cms:preview:create` |
| `CMS_EDITOR` | `cms:page:read`, `cms:page:write`, `cms:page:submit_review`, `cms:nav:write`, `cms:media:upload`, `cms:localization:write`, `cms:preview:create` |
| `CMS_REVIEWER` | `cms:page:read`, `cms:page:review`, `cms:localization:review`, `cms:preview:create` |
| `CMS_PUBLISHER` | `cms:page:read`, `cms:page:publish`, `cms:page:archive`, `cms:page:emergency_unpublish`, `cms:nav:publish`, `cms:preview:create` |
| `VPS_PRODUCT_MGR` | `vps:product:read`, `vps:product:write`, `vps:rules:write`, `vps:addon:write` |
| `VPS_TECH_REVIEWER` | `vps:request:read`, `vps:request:feasibility_review`, `vps:cost:read` |
| `VPS_QUOTER` | `vps:request:read`, `vps:quotation:write`, `vps:quotation:send`, `vps:cost:read` |
| `FINANCE_APPROVER` | `vps:quotation:read`, `vps:quotation:approve`, `vps:pricing:approve`, `platform:audit:read` |
| `SUPER_ADMIN` | Explicit allowlist of all `PlatformPermission` values + OQ-013 MFA + time-limited elevation (`elevation_id`) |

### 1.2 Mandatory Security Controls (`SEC-01` – `SEC-06`)
- **Admin Proxy & Route-Group Authorization (`SEC-02`):** `frontend/src/proxy.ts` verifies `/admin/:path*` via `GET /api/v1/admin/session?scope=cms|vps|security|superadmin` (never `/api/v1/admin/overview` for non-Super-Admin staff). Fails closed (`401` / `403` / `503`), enforces `mfa_verified=true`, sets `Cache-Control: no-store, private`, and BFF re-checks `PlatformPermission` on every request.
- **Content Approval Separation:** Under strict workflow (`G-13`), the actor who submitted a `ContentRevision` to `IN_REVIEW` cannot approve or publish that same revision.
- **Media Security (`SEC-03`):** `UPLOAD -> QUARANTINE -> SCAN -> CLEAN|REJECTED -> PUBLISHABLE`. SVG prohibited; EXIF stripped; scan timeout fails closed; `CLEAN` enforced at both BFF publish gate and CDN/storage prefix policy.
- **Explicit DTOs & Client Isolation (`SEC-04`, `PRE-TENANT`):** Customer endpoints use `ClientVPSRequestDTO`/`ClientQuotationDTO` (stripping `internal_cost_estimate`/margins) and scope strictly by `session.customer_id` (mandatory on `VPSRequest`/`ServiceSubscription`; `tenant_id` nullable for pre-ERP prospects only).
- **XSS & Input Validation:** Structured JSON blocks (no raw `<script>` HTML), server-side sanitization, strict CSP, and `PaginatedResponse<T>` / `BffApiError` contracts.
- **No Direct Super Admin Access from Client Screens:** Admin routes live exclusively under `/admin/*`; customer `PublicShell` and `AppShell` never render admin links.

---

## 2. Governance Conflicts & Reconciliations

1. **Conflict 1 — 2026-12-11 `CMS-CONTENT-AND-PUBLISHING-ARCHITECTURE.md` vs. Public CMS Requirement:** Earlier draft assumed `/api/v1/cms` existed and was tenant-only. Reconciled: zero `/api/v1/cms` routes exist in `bff/`; public website + VPS catalogue require platform-scoped public CMS delivery.
2. **Conflict 2 — 2026-12-11 `CUSTOMER-PORTAL-AND-FRONTEND-UX-SPECIFICATION.md` vs. Implemented `frontend/src/app/(app)/services/page.tsx`:** Earlier draft duplicated the 5th `Custom Solutions` tile (`Completed`) and used `/portal/quotations`. Reconciled: preserved the actual implemented 5-tile `Custom Solutions` hub (`Request a Solution`, `My Requests`, `Quotations`, `In Progress`, `Completed`) at `/services/*`.
3. **Conflict 3 — `SERVICE-MARKETPLACE-AND-SUBSCRIPTION-DESIGN.md` Hardcoded Tiers vs. VPS Pricing Rule:** Hardcoded ERP `BASIC`/`PRO` prices must not be applied to Hybrid VPS packages, which use CMS/Catalogue-managed `VPSPlanVersion` and formal quotations.

---

## 3. Project Owner Decision Register (5 CMS M1 Approved; Remaining Decisions `OPEN`)

*Approved CMS M1 decisions below were recorded per explicit Project Owner authorization on 2026-12-12. All remaining VPS/UX/billing decisions remain `OPEN` and unapproved. `G-05a` approval mandates a future compatibility gate and does NOT indicate that compatibility tests have already passed.*

| # | ID | Authority / Owner | Decision / Options | Impact & Dependencies | Status |
|---|---|---|---|---|---|
| 1 | `G-13` / `CMS-OD-01` | Project Owner (2026-12-12) | **Mandatory four-eyes publishing approval:** Author/Editor != final Approver; Authors cannot approve own content; Reviewer/Approver required; Emergency Unpublish remains separate audited permission; 5-state workflow preserved. | CMS M1 governance (`CMS-CONTENT-AND-PUBLISHING-ARCHITECTURE.md` §5.2, §5.3, §6). | **APPROVED** |
| 2 | `CMS-OD-02` | Project Owner (2026-12-12) | **Locale-prefixed URLs with localized slugs:** `/en/` and `/bn/` prefixes, per-locale slugs & SEO, canonical + `hreflang`, slug-change redirects, locale-switch resolution. | CMS M1 routing & SEO (`CMS-CONTENT-AND-PUBLISHING-ARCHITECTURE.md` §5.1, §6). | **APPROVED** |
| 3 | `G-14` | Project Owner (2026-12-12) | **Mandatory Bangla editorial review:** Authorized Bangla-proficient Reviewer approval required before `bn-BD` publication; machine translation draft-only; missing approval blocks `bn-BD` publish. | CMS M1 localization (`CMS-CONTENT-AND-PUBLISHING-ARCHITECTURE.md` §5.1, §6). | **APPROVED** |
| 4 | `CMS-OD-03` | Project Owner (2026-12-12) | **Scheduled publishing target within 5 minutes:** SLA/acceptance target (not guarantee); UTC storage; `Asia/Dhaka` admin display; job retries; alerts on repeated failure; post-run status & cache revalidation confirmation; audit trail. | CMS M1 scheduler (`CMS-CONTENT-AND-PUBLISHING-ARCHITECTURE.md` §5.2, §6). | **APPROVED** |
| 5 | `VPS-OD-01` | Project Owner | A: Quotation-only for all VPS<br>B: Direct order for Standard VPS (no gateway) | Sales/ops workflow; **blocks VPS M2/M4** (not CMS M1) | **OPEN** |
| 6 | `VPS-OD-02` | Project Owner | Quotation expiry: 7d / 14d / 30d | Commercial validity; **blocks VPS M4** (not CMS M1) | **OPEN** |
| 7 | `VPS-OD-03` | Project Owner | Dual-approval on all quotes vs. > threshold | Margin protection; **blocks VPS M4** (not CMS M1) | **OPEN** |
| 8 | `VPS-OD-04` | Project Owner | Per-`VPSPlanVersion` annual discount vs. global | Pricing flexibility; **blocks VPS M2** (not CMS M1) | **OPEN** |
| 9 | `G-05` (`G-05a` CMS / `G-05b` VPS) | Project Owner (2026-12-12 for `G-05a`) | **`G-05a` (CMS):** Retain Next.js 16 / React 19 / Tailwind CSS 4, subject to mandatory compatibility gate (dependency compat, TypeScript typecheck, lint, prod build, automated tests, focused CMS route/auth/RBAC/preview integration verification).<br>**`G-05b` (VPS / Billing):** Manual invoicing vs. payment gateway selection. | **Independently approvable:** `G-05a` gate is a required future check before CMS M1 release (NOT yet passed); `G-05b` **blocks VPS M4/M5 only and MUST NOT block CMS M1**. | **`G-05a`: APPROVED — COMPATIBILITY GATE REQUIRED**; **`G-05b`: OPEN** |
| 10 | `UX-OD-01` | Project Owner | A: Guest configurator preview + login on submit<br>B: Login required before configuring | Conversion vs. auth; **blocks VPS M3** (not CMS M1) | **OPEN** |
| 11 | `UX-OD-02` | Project Owner | A: Show indicative estimate range with disclaimer<br>B: "Quote on Request" only | Price transparency; **blocks VPS M3** (not CMS M1) | **OPEN** |

---

## 4. CMS-Only M1 Scope, Exclusions & Dependencies

### 4.1 CMS M1 In-Scope (Proposed — NOT AUTHORIZED)
- Platform-scoped `CMSPage`, `ContentRevision`, `ContentTranslation` (`en-US` / `bn-BD`), `NavigationMenu`, `MediaAsset`, `PublishingWorkflow`, `AuditEvent`.
- `PlatformPermission` RBAC + OQ-013 MFA + route-group `proxy.ts` (`/api/v1/admin/session?scope=cms`).
- Media `UPLOAD -> QUARANTINE -> SCAN -> CLEAN|REJECTED -> PUBLISHABLE` pipeline (no SVG, EXIF strip, dual-boundary `CLEAN` enforcement).
- 5-state workflow (`DRAFT -> IN_REVIEW -> APPROVED -> PUBLISHED -> ARCHIVED`) + audited Emergency Unpublish (with `emergency_unpublish_blocklist` fallback) + controlled Revision Restore.
- Next.js ISR (`revalidate = 60` + tag purge), single-use signed preview tokens (`POST /preview/exchange`, `15m` TTL, `no-store` + 1 retry), SEO metadata & `hreflang`.
- Preserves Next.js 16 / React 19, `PublicShell`, `AppShell`, `AuthContext`, `bffFetch`, `LocaleProvider`, 5-tile `Custom Solutions` hub, and ERP marketplace separation.

### 4.2 Explicitly Excluded from CMS M1
- VPS product catalogue, standard VPS pages, custom VPS configurator, VPS quotation workflow, billing/payment gateway, VPS provisioning, hypervisor/cloud infrastructure, real tenant provisioning, production deployment, and external Linux staging (`OQ-017` / `TB-06` are **not** CMS M1 dependencies).

---

## 5. CMS M1 Acceptance Criteria & Security Test Matrix

| Test ID | Category | Scenario & Expected Measurable Result |
|---|---|---|
| `CMS-ACC-01` | Public Delivery | `GET /api/v1/public/cms/pages/{slug}` returns `200` (`PublicCMSPageDTO`) **only** for `PUBLISHED` pages; `DRAFT`/`IN_REVIEW`/`APPROVED`/`ARCHIVED` return `404`. |
| `CMS-ACC-02` | Localization | `bn-BD` missing/incomplete translation returns `200` with `en-US` content and `fallback_locale_used: true` + localized notice. |
| `CMS-ACC-03` | Emergency Unpublish | `POST .../emergency-unpublish` transitions `PUBLISHED -> ARCHIVED`, writes `AuditEvent`, blocks public delivery immediately (`404`), and blocks stale ISR HTML even when `/api/revalidate` fails. |
| `CMS-ACC-04` | Revision Restore | `POST .../restore-revision` creates a new `DRAFT` revision (`revision_number + 1`) without mutating historical revisions. |
| `CMS-ACC-05` | Preview Security | Preview token exchange consumes `jti` on first use (`200`); second use returns `401`/`410`; expired (`>15m`) or revoked token returns `401`; response has `Cache-Control: no-store, private` and `noindex, nofollow`. |
| `CMS-SEC-01` | `SEC-01` RBAC Isolation | `TENANT_ADMIN` calling `/api/v1/admin/cms/*` returns `403`; `CMS_AUTHOR` calling `approve` or `publish` returns `403`; `CMS_REVIEWER` approving own submitted revision returns `403`. |
| `CMS-SEC-02` | `SEC-02` Admin Proxy | Unauthenticated `/admin/cms` redirects to `/login`; authenticated `CUSTOMER_USER` or `TENANT_ADMIN` returns `403`; unverified MFA returns `403`; `CMS_EDITOR` with MFA succeeds (`200`). |
| `CMS-SEC-03` | `SEC-03` Media Security | SVG upload returns `415`/`422`; oversized (`>5MiB` image) returns `413`/`422`; publishing a page referencing `PENDING`/`REJECTED`/`QUARANTINED` media returns `409`/`422`. |
| `CMS-SEC-04` | `SEC-05` Optimistic Lock | `PUT /api/v1/admin/cms/pages/{id}` with stale `expected_version` returns `409 Conflict`. |
| `CMS-SEC-05` | XSS Sanitization | Script tags/event handlers in rich-text blocks are rejected (`422`) or stripped; zero executable JS rendered. |

---

## 6. Phased Implementation Roadmap (Design Proposal Only — NOT AUTHORIZED)

- **Gate 0 — Design & Decision Sign-Off (CMS M1 Decisions Recorded 2026-12-12):** All five CMS M1 design decisions (`G-13`/`CMS-OD-01`, `CMS-OD-02`, `G-14`, `CMS-OD-03`, `G-05a`) are `APPROVED` by the Project Owner (`G-05a` as `APPROVED — COMPATIBILITY GATE REQUIRED`; compatibility checks have **not** yet run). `G-05b` and all `VPS-OD-*`/`UX-OD-*` decisions remain `OPEN` and do not block CMS M1. **CMS M1 implementation remains NOT AUTHORIZED pending separate explicit implementation authorization.**
- **Milestone 1 (CMS-Only):** CMS schema, `PlatformPermission` RBAC, `proxy.ts` `/api/v1/admin/session`, media quarantine/scan pipeline, 7 CMS admin screens, public ISR + preview, and `CMS-ACC-*`/`CMS-SEC-*` test suite.
- **Milestone 2 (VPS Catalogue):** `VPSProduct`, `VPSPlanVersion`, `/vps`, `/vps/compare`, `/vps/plans/[slug]` (gated on `VPS-OD-01`, `VPS-OD-04`).
- **Milestone 3 (Custom Configurator):** `VPSConfigurationOption`, `VPSAddon`, `/vps/configure`, `/vps/configure/review` (gated on `UX-OD-01`, `UX-OD-02`).
- **Milestone 4 (Quotation Workflow):** `VPSRequest`, `Quotation`, `QuotationRevision`, `ClientAcceptance`, `Idempotency-Key`, `ClientQuotationDTO` (gated on `VPS-OD-02`, `VPS-OD-03`, `G-05` manual invoicing).
- **Milestone 5 (Subscription View & Provisioning Design):** `ServiceSubscription`, `/portal/vps/subscriptions` (gated on separate provisioning authorization and external staging).
