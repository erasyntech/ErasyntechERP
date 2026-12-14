# CMS & Hybrid VPS Admin UX/UI Specification

**Status:** DESIGN ONLY — No frontend admin components created, no routes implemented.  
**Phase 8 Implementation:** NOT AUTHORIZED.  
**Design Date:** 2026-12-12  

---

## 1. Design Principles & Existing Alignment

- **Existing Implemented Behavior:** Admin dashboard foundation exists at `frontend/src/app/(admin)/admin/page.tsx` and `AdminDashboardClient.tsx`, completely separated from customer routes. `frontend/src/proxy.ts` (`matcher: ["/admin/:path*"]`) currently verifies `/api/v1/admin/overview?limit=1` (Super Admin).
- **Proposed Route-Group-Aware Proxy & Admin Authorization (`SEC-02`):**
  - At implementation time, `frontend/src/proxy.ts` must verify `/admin/:path*` against a proposed `GET /api/v1/admin/session?scope=<cms|vps|security|superadmin>` endpoint instead of `/api/v1/admin/overview`, so non-Super-Admin CMS and VPS staff (`CMS_AUTHOR`, `CMS_EDITOR`, `CMS_REVIEWER`, `CMS_PUBLISHER`, `VPS_PRODUCT_MGR`, `VPS_TECH_REVIEWER`, `VPS_QUOTER`, `FINANCE_APPROVER`) can access their authorized route groups without requiring `SUPER_ADMIN` privileges.
  - All `/admin/*` proxy responses enforce `Cache-Control: no-store, private`, fail closed (`401` -> redirect `/login?next=...`, `403` -> Access Restricted, `503` -> Service Unavailable), require verified MFA (`mfa_verified = true`), and BFF independently re-verifies `PlatformPermission` on every API call.
- **UI Principles:**
  - Clean, uncluttered enterprise layout using existing Tailwind CSS 4 design tokens (`AppShell` admin variant with collapsible sidebar and `Topbar`).
  - No excessive metric cards, no unnecessary dense tables, and no raw developer/database terminology (`pg_*`, `Tryton`, `UUID` primary keys) as primary labels.
  - Consistent status badges (`Draft`, `In Review`, `Approved`, `Published`, `Archived`; `Submitted`, `Feasibility Review`, `Quotation Sent`, `Accepted`).
  - Actionable empty states with a single clear primary CTA on every list view.

---

## 2. Admin Screen Inventory (15 Required Screens — Proposed Design)

| # | Screen | Route | Primary Users | Core Capabilities & UX |
|---|---|---|---|---|
| 1 | **CMS Overview** | `/admin/cms` | All CMS Staff | Summary of items awaiting review, scheduled publications, incomplete `bn-BD` translations, and quick-action links. |
| 2 | **Website Pages** | `/admin/cms/pages` | Author, Editor, Reviewer, Publisher | Filterable list by status, page type, and `bn-BD` completeness; create page, open editor, preview, archive. Empty state: *"No pages created yet — Create First Page"*. |
| 3 | **Content Editor** | `/admin/cms/pages/[id]` | Author, Editor, Reviewer | Split-pane block editor (`en-US` / `bn-BD` tabs), SEO metadata panel, scheduled publish picker, revision history drawer, Preview button, and workflow action bar (`Save Draft`, `Submit for Review`, `Approve`, `Publish`). |
| 4 | **Navigation Manager** | `/admin/cms/navigation` | Editor, Publisher | Visual drag/reorder tree for `Public Header`, `Public Footer`, and `Portal Help` menus with bilingual labels (`en-US` / `bn-BD`) and visibility toggles. |
| 5 | **Media Library** | `/admin/cms/media` | Author, Editor | Grid/list view with scan-status badges (`Clean`, `Scanning`, `Blocked`), mandatory `alt_text_en` / `alt_text_bn` editor, MIME/size validation feedback, and usage count. |
| 6 | **Localization Manager** | `/admin/cms/localization` | Editor, Translator, Reviewer | Side-by-side `en-US` vs `bn-BD` completeness tracker showing missing fields, SEO gaps, and alt-text gaps per page/package. |
| 7 | **Publishing Queue** | `/admin/cms/queue` | Reviewer, Publisher | Focused queue of `In Review` and `Approved` items awaiting sign-off or scheduled release, with inline diff viewer and Approve / Request Changes actions. |
| 8 | **VPS Package Manager** | `/admin/vps/packages` | Product Manager, Publisher | Create/edit standard `VPSProduct` packages and publish immutable `VPSPlanVersion` revisions (vCPU, RAM, NVMe/SSD, bandwidth, traffic, OS, regions, backup, support, billing cycles). |
| 9 | **VPS Configuration Rules** | `/admin/vps/rules` | Technical Admin, Product Manager | Configure `VPSConfigurationOption` bounds (min/max/step for CPU, RAM, storage), allowed OS templates, region choices, and incompatible-combination guardrails. |
| 10 | **Pricing and Add-on Manager** | `/admin/vps/pricing` | Finance Admin, Product Manager | Manage `VPSAddon` items, internal cost estimate baselines, service/managed/setup charge rules, tax rules, and currency display settings (subject to pricing change audit). |
| 11 | **Client VPS Requests** | `/admin/vps/requests` | Sales Ops, Technical Reviewer | Triage queue of submitted client `VPSRequest` & `VPSConfiguration` records; transition through `Requirement Review` -> `Technical Feasibility Review` -> `Create Quotation Draft`. |
| 12 | **Quotation Manager** | `/admin/vps/quotations` | Quoter, Approver | Draft itemized `Quotation` & `QuotationRevision` records (recurring, one-time setup, add-ons, taxes, expiry), submit for `Internal Approval`, send to client, and view `ClientAcceptance` evidence. |
| 13 | **Service Catalogue Settings** | `/admin/vps/settings` | Super Admin, Product Manager | Global toggles: indicative estimate visibility (`UX-OD-02`), default quotation validity days (`VPS-OD-02`), support tier descriptions, and custom-request disclaimer text. |
| 14 | **Roles and Permissions** | `/admin/security/roles` | Super Admin | Read-only matrix or controlled assignment view of CMS & VPS RBAC roles, MFA enforcement status, and 4-eyes approval policies. |
| 15 | **Audit Log** | `/admin/security/audit` | Super Admin, Auditor | Filterable, read-only, append-only `AuditEvent` viewer (date range, actor, action, target entity, outcome) with masked IP and audited CSV/JSON export. |

---

## 3. Workflow & Empty-State Standards (Proposed Design)

- **Status Labels:** Use plain business language (`Draft`, `In Review`, `Approved`, `Published`, `Archived`; `Submitted`, `Under Technical Review`, `Awaiting Internal Approval`, `Sent to Client`, `Accepted`, `Expired`, `Declined`).
- **Actionable Empty States:** Every list screen (e.g., `Publishing Queue`, `Client VPS Requests`, `Quotation Manager`) must display a clear explanation of why the list is empty and a relevant next action (e.g., *"All caught up — no content revisions awaiting review"*).
- **Destructive Action Guardrails:** Archiving a published page, retiring a VPS plan version, or cancelling a sent quotation requires a confirmation dialog with a mandatory reason note.
