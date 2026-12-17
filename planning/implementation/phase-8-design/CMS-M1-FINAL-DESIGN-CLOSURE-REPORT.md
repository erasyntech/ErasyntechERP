# CMS M1 Final Design Closure Report

**Date:** 2026-12-12  
**Scope:** Design Verification & Closure of the Seven CMS/VPS Design Documents (`planning/implementation/phase-8-design/`)  

---

## 1. Final Design Status

**Status: `PASS` (Design Package Consistent & Complete; Implementation Gated on Project Owner Decisions)**

All seven design documents in `planning/implementation/phase-8-design/` are cross-consistent, aligned with the actual implemented `frontend/` and `bff/` codebase (`PublicShell`, `AppShell`, `AuthContext`, `bffFetch`, `LocaleProvider`, `frontend/src/proxy.ts`, `frontend/src/app/(app)/services/page.tsx`, `bff/erasyntech_bff/security.py`, `bff/erasyntech_bff/app.py`), and incorporate all security and contract remediations (`SEC-01`–`SEC-06`, `PRE-TENANT`, `API-STD`, and `G-05a`/`G-05b` separation).

---

## 2. `SEC-03` Media Security Lifecycle Verification Result

**Result: `PASS`** — Verified in [`CMS-CONTENT-AND-PUBLISHING-ARCHITECTURE.md`](file:///d:/Erasyntech-ERP/planning/implementation/phase-8-design/CMS-CONTENT-AND-PUBLISHING-ARCHITECTURE.md) §4:
- Explicit lifecycle defined: `UPLOAD -> QUARANTINE -> SCAN -> CLEAN -> PUBLISHABLE` (and `SCAN -> REJECTED`).
- Only `CLEAN` media may be attached to `APPROVED`/`PUBLISHED` content; `REJECTED` media cannot be published or served.
- Scan timeout, scanner failure, and unavailable scanning service **fail closed** (`REJECTED`).
- Dual-boundary enforcement: BFF publishing gate (`scan_status == CLEAN` + `alt_text_en`) and CDN/storage bucket policy (public CDN maps only to promoted `CLEAN` prefix).
- SVG prohibited for general editors; EXIF/GPS stripped; safe replacement re-runs full pipeline; deletion/quarantine immediately blocks delivery and purges cache.

---

## 3. `SEC-06` Emergency Unpublish & Stale Cache Protection Verification Result

**Result: `PASS`** — Verified in [`CMS-CONTENT-AND-PUBLISHING-ARCHITECTURE.md`](file:///d:/Erasyntech-ERP/planning/implementation/phase-8-design/CMS-CONTENT-AND-PUBLISHING-ARCHITECTURE.md) §5.3 and [`CMS-VPS-DATA-MODEL-AND-API-CONTRACT.md`](file:///d:/Erasyntech-ERP/planning/implementation/phase-8-design/CMS-VPS-DATA-MODEL-AND-API-CONTRACT.md) §2.1:
- Emergency Unpublish (`PUBLISHED -> ARCHIVED`) immediately removes the page from `/api/v1/public/cms/*`, revokes all active preview `jti` tokens, quarantines unsafe linked media, writes `PublishingWorkflow` + `AuditEvent`, and triggers ops alerting.
- Public CMS HTML/CDN responses enforce `Cache-Control: public, s-maxage=60, stale-while-revalidate=0`.
- Authoritative revocation status is checked at **Next.js Edge/Proxy (`proxy.ts`) before serving any public/ISR/CDN-cached CMS route** via `GET /api/v1/public/cms/status/{slug}` (`no-store`), blocking `emergency_unpublish_blocklist` slugs (`404`) even if `/api/revalidate` or CDN purge fails.
- If the revocation status check is unavailable or times out, Next.js **fails closed** (`503 Service Unavailable`, `Cache-Control: no-store`).
- Failed `/api/revalidate` or CDN purges are retried asynchronously with exponential backoff + ops alert.

---

## 4. `G-05` Split & Dependency Verification Result

**Result: `PASS`** — Verified in [`CMS-VPS-SECURITY-RBAC-AND-GOVERNANCE.md`](file:///d:/Erasyntech-ERP/planning/implementation/phase-8-design/CMS-VPS-SECURITY-RBAC-AND-GOVERNANCE.md) §3 & §6, [`CUSTOMER-PORTAL-AND-FRONTEND-UX-SPECIFICATION.md`](file:///d:/Erasyntech-ERP/planning/implementation/phase-8-design/CUSTOMER-PORTAL-AND-FRONTEND-UX-SPECIFICATION.md) §4, and [`SERVICE-MARKETPLACE-AND-SUBSCRIPTION-DESIGN.md`](file:///d:/Erasyntech-ERP/planning/implementation/phase-8-design/SERVICE-MARKETPLACE-AND-SUBSCRIPTION-DESIGN.md) §7:
- `G-05a (CMS)`: Next.js 16 / React 19 / Tailwind CSS 4 compatibility and CMS M1 design acceptance gate (`APPROVED — COMPATIBILITY GATE REQUIRED`, Project Owner 2026-12-12; required future gate before CMS M1 release, not yet passed).
- `G-05b (VPS / Billing)`: Manual invoicing vs. payment gateway selection (`OPEN`; **blocks VPS M4/M5 only — does NOT block CMS M1**).
- Both sub-items are independently approvable while preserving the 11-item Project Owner Decision Register.

---

## 5. Governance Register Status (5 CMS M1 Approved on 2026-12-12; 7 Remaining `OPEN`)

| # | ID | Scope | Status | Blocks CMS M1? |
|---|---|---|---|---|
| 1 | `G-13` / `CMS-OD-01` | Mandatory 4-eyes CMS publishing approval (`Author/Editor != Approver`) | **APPROVED** (Project Owner, 2026-12-12) | Resolved |
| 2 | `CMS-OD-02` | Locale-prefixed URLs (`/en/`, `/bn/`) with localized slugs, canonical/`hreflang`, redirects | **APPROVED** (Project Owner, 2026-12-12) | Resolved |
| 3 | `G-14` | Mandatory Bangla-proficient Reviewer approval before `bn-BD` publication | **APPROVED** (Project Owner, 2026-12-12) | Resolved |
| 4 | `CMS-OD-03` | Scheduled publishing SLA within 5 min (UTC storage, `Asia/Dhaka` display, retries, alerts, audit) | **APPROVED** (Project Owner, 2026-12-12) | Resolved |
| 5 | `VPS-OD-01` | Standard VPS quotation-only vs. direct order | **OPEN** | No (VPS M2/M4) |
| 6 | `VPS-OD-02` | Quotation expiry window (`7d`/`14d`/`30d`) | **OPEN** | No (VPS M4) |
| 7 | `VPS-OD-03` | Quotation dual-approval threshold | **OPEN** | No (VPS M4) |
| 8 | `VPS-OD-04` | Annual billing discount rule | **OPEN** | No (VPS M2) |
| 9 | `G-05` (`G-05a` / `G-05b`) | `G-05a`: Next.js 16 / React 19 / Tailwind CSS 4 compat gate (not yet passed); `G-05b`: billing/gateway | **`G-05a`: APPROVED — COMPATIBILITY GATE REQUIRED** (2026-12-12); **`G-05b`: OPEN** | `G-05a` future gate; `G-05b` No |
| 10 | `UX-OD-01` | Guest configurator preview vs. login required | **OPEN** | No (VPS M3) |
| 11 | `UX-OD-02` | Indicative estimate range vs. "Quote on Request" | **OPEN** | No (VPS M3) |

---

## 6. Seven-Document Cross-Consistency Result

**Result: `PASS`** — Verified consistent across all seven documents for:
- 5-state CMS workflow (`DRAFT -> IN_REVIEW -> APPROVED -> PUBLISHED -> ARCHIVED`) + Emergency Unpublish + Revision Restore.
- `PlatformPermission` isolation from tenant `Permission` (`bff/erasyntech_bff/security.py`), explicit allowlists, and `proxy.ts` `/api/v1/admin/session?scope=...`.
- Mandatory `customer_id` and nullable `tenant_id` for pre-ERP VPS prospects (`PRE-TENANT`).
- Explicit DTOs (`PublicCMSPageDTO`, `ClientVPSRequestDTO`, `ClientQuotationDTO`, `AdminQuotationDTO`, `InternalPricingDTO`), `PaginatedResponse<T>`, `BffApiError`, `Idempotency-Key`, and optimistic-locking `version`.
- Single-use preview tokens (`POST /preview/exchange`, `15m` TTL, revocation, `no-store` SSR retry).
- CMS-only M1 scope vs. VPS scope, preserved 5-tile `Custom Solutions` hub, and ERP Marketplace separation.

---

## 7. Exact Modified & Reviewed-Only File Lists

**Modified During Closure Remediation:**
1. [`planning/implementation/phase-8-design/CMS-CONTENT-AND-PUBLISHING-ARCHITECTURE.md`](file:///d:/Erasyntech-ERP/planning/implementation/phase-8-design/CMS-CONTENT-AND-PUBLISHING-ARCHITECTURE.md)
2. [`planning/implementation/phase-8-design/CMS-VPS-DATA-MODEL-AND-API-CONTRACT.md`](file:///d:/Erasyntech-ERP/planning/implementation/phase-8-design/CMS-VPS-DATA-MODEL-AND-API-CONTRACT.md)
3. [`planning/implementation/phase-8-design/CMS-VPS-SECURITY-RBAC-AND-GOVERNANCE.md`](file:///d:/Erasyntech-ERP/planning/implementation/phase-8-design/CMS-VPS-SECURITY-RBAC-AND-GOVERNANCE.md)
4. [`planning/implementation/phase-8-design/CUSTOMER-PORTAL-AND-FRONTEND-UX-SPECIFICATION.md`](file:///d:/Erasyntech-ERP/planning/implementation/phase-8-design/CUSTOMER-PORTAL-AND-FRONTEND-UX-SPECIFICATION.md)
5. [`planning/implementation/phase-8-design/SERVICE-MARKETPLACE-AND-SUBSCRIPTION-DESIGN.md`](file:///d:/Erasyntech-ERP/planning/implementation/phase-8-design/SERVICE-MARKETPLACE-AND-SUBSCRIPTION-DESIGN.md)

**Created (Expressly Authorized Closure Report):**
6. [`planning/implementation/phase-8-design/CMS-M1-FINAL-DESIGN-CLOSURE-REPORT.md`](file:///d:/Erasyntech-ERP/planning/implementation/phase-8-design/CMS-M1-FINAL-DESIGN-CLOSURE-REPORT.md)

**Reviewed-Only (Consistent, No Additional Edits Needed in This Pass):**
7. [`planning/implementation/phase-8-design/HYBRID-VPS-MARKETPLACE-AND-CATALOGUE-DESIGN.md`](file:///d:/Erasyntech-ERP/planning/implementation/phase-8-design/HYBRID-VPS-MARKETPLACE-AND-CATALOGUE-DESIGN.md)
8. [`planning/implementation/phase-8-design/CMS-ADMIN-UX-UI-SPECIFICATION.md`](file:///d:/Erasyntech-ERP/planning/implementation/phase-8-design/CMS-ADMIN-UX-UI-SPECIFICATION.md)

---

## 8. Remaining Design Blockers, Compatibility Gate & Assumptions
- **CMS M1 Decisions Recorded (2026-12-12):** `G-13`/`CMS-OD-01`, `CMS-OD-02`, `G-14`, `CMS-OD-03`, and `G-05a` (`APPROVED — COMPATIBILITY GATE REQUIRED`).
- **Remaining Required Gate Before CMS M1 Release:** `G-05a` compatibility gate (dependency compatibility, TypeScript typecheck, lint, production build, automated tests, focused CMS route/auth/RBAC/preview integration verification) must be executed and passed during future implementation—it has **not** passed yet.
- **Remaining `OPEN` Decisions (VPS/UX Only — Not CMS M1 Blockers):** `VPS-OD-01`, `VPS-OD-02`, `VPS-OD-03`, `VPS-OD-04`, `G-05b`, `UX-OD-01`, `UX-OD-02`.
- **Assumptions:** Existing `bffFetch`, `AuthContext`, `LocaleProvider`, `PublicShell`, `AppShell`, and OQ-013 TOTP MFA will be reused as designed; external Linux staging (`OQ-017`/`TB-06`) remains suspended and is not a CMS M1 blocker.

---

## 9. Explicit Authorization Boundary Statement

**CMS M1 DESIGN DECISIONS RECORDED. CMS M1 IMPLEMENTATION REMAINS NOT AUTHORIZED. SEPARATE EXPLICIT PROJECT OWNER APPROVAL IS REQUIRED BEFORE IMPLEMENTATION.**
