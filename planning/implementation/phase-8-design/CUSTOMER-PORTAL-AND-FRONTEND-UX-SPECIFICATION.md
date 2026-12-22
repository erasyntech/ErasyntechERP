# Customer Portal, Hybrid VPS & Frontend Screen Specification

**Status:** DESIGN ONLY — No frontend implementation, no component creation, no CSS/JS/routing changes.  
**Phase 8 Implementation:** NOT AUTHORIZED.  
**Last Updated:** 2026-12-12  

---

## 1. Existing Frontend Architecture (Verified in Repository)

### 1.1 Existing Implemented Behavior
- **Stack:** Next.js 16, React 19, TypeScript (strict), Tailwind CSS 4 (`frontend/src/`).
- **Shells & Navigation:**
  - `PublicShell` (`frontend/src/components/layout/PublicShell.tsx`): Top bar with `PUBLIC_NAV` (`/`, `/marketplace`, `/pricing`, `/portal`, `/erp`), `LocaleSwitcher`, `ThemeToggle`, and `useAuth()`.
  - `AppShell` (`frontend/src/components/layout/AppShell.tsx`): Left `Sidebar`, `Topbar`, skip-to-content accessibility link, and `main#main-content`.
- **Providers & API Client:**
  - `AuthContext` (`frontend/src/components/auth/AuthContext.tsx`): Manages `bffApi.me()`, `login`, `logout`, `switchCompany`, `switchTenant`, `hasPermission(perm)`, `isModuleEntitled(moduleId)`.
  - `bffFetch` (`frontend/src/lib/bff-client.ts`): Sends `credentials: "include"`, `X-CSRF-Token` from `erasyntech_csrf` cookie, and parses `BffApiError` with `correlationId`.
  - `LocaleProvider` (`frontend/src/components/i18n/LocaleProvider.tsx`): `en-US` and `bn-BD` persisted in `erasyntech_locale`.
  - `ThemeProvider` (`frontend/src/components/theme/ThemeProvider.tsx`): Light/dark theme toggle.
- **Preserved Custom Solutions Hub (`frontend/src/app/(app)/services/page.tsx`):**
  - Implemented as **Custom Solutions** (never renamed to `Custom Services`) using `SquareDashboardTile` in a 5-tile grid:
    1. **Request a Solution** (`/services/request`)
    2. **My Requests** (`/services/requests`)
    3. **Quotations** (`/services/quotations`)
    4. **In Progress** (`/services/progress`)
    5. **Completed** (`/services/completed`)
- **Admin Separation (`frontend/src/app/(admin)/admin/page.tsx`):**
  - Admin routes live under `(admin)/admin/*`, completely isolated from customer `PublicShell` and `AppShell` navigation.

### 1.2 Terminology & Isolation Rules (Mandatory)
- **Hidden from Customers:** All Super Admin / CMS Admin navigation, routes, and elevation controls are hidden when the user lacks admin permissions.
- **Forbidden Customer-Facing Terms:** Never display `Tryton`, `BFF`, `PostgreSQL`, `CCD`, `tenant_id`, `company_id`, `control-plane`, or internal UUIDs in customer UI. Use business labels (`Service Instance`, `Server Configuration`, `Quotation Reference`, `Portal API`).

---

## 2. Customer-Facing Hybrid VPS Screen Inventory (Proposed Design)

### 2.1 Public & Authenticated Route Map

| # | Screen | Route | Shell | Auth | Purpose |
|---|---|---|---|---|---|
| 1 | **VPS Landing Page** | `/vps` (or `/marketplace/vps`) | `PublicShell` | Public | CMS-driven hero, hybrid model overview (Standard vs Custom Quotation), featured CMS-managed VPS packages, FAQs, CTAs. |
| 2 | **VPS Package Comparison** | `/vps/compare` | `PublicShell` | Public | Side-by-side matrix of CMS-managed standard VPS plans (`vCPU`, `RAM`, `NVMe/SSD`, `Bandwidth`, `Traffic`, `Backup`, `Support`, `Billing Cycle`, `Setup Charge`, indicative pricing). |
| 3 | **VPS Package Detail Page** | `/vps/plans/[slug]` | `PublicShell` | Public | Detailed CMS-driven specification for a single standard package, included OS/region choices, optional add-ons, SLA/support summary, and "Configure & Request Quote" CTA. |
| 4 | **Custom VPS Configurator** | `/vps/configure` (or `/portal/vps/configure`) | `PublicShell` / `AppShell` | Public preview; Auth on submit | Interactive step-by-step builder: start from standard plan or custom baseline; select CPU, RAM, storage, OS, region preference, bandwidth, backup, managed/unmanaged, security/monitoring/support add-ons. |
| 5 | **Configuration Review** | `/vps/configure/review` | `PublicShell` / `AppShell` | Auth on submit | Clean summary of selected hardware/service parameters, indicative estimate (clearly labeled *"Indicative Estimate — Subject to Technical Review & Formal Quotation"*), and edit-step links. |
| 6 | **Quotation Request Form** | `/portal/vps/request` | `AppShell` | Authenticated | Captures organization/contact details, intended workload summary, preferred billing cycle (`Monthly` / `Annual`), compliance/timeline notes, and consent checkbox. |
| 7 | **Request Confirmation** | `/portal/vps/requests/[id]/confirmed` | `AppShell` | Authenticated | Confirms submission with human-readable Request Reference (e.g., `VPS-REQ-2026-0042`), current status (`Submitted — Requirement Review`), expected review SLA, and link to Request History. |
| 8 | **Client VPS Request History** | `/portal/vps/requests` | `AppShell` | Authenticated | Focused list/cards of client's VPS requests with clear status badges (`Submitted`, `Under Review`, `Quotation Ready`, `Accepted`, `Cancelled`, `Declined`) and actionable empty state. |
| 9 | **Quotation Details** | `/portal/vps/quotations/[id]` | `AppShell` | Authenticated | Itemized formal quotation: recurring monthly/annual charges, one-time setup charge, add-ons, taxes, currency (`BDT` / `USD`), validity/expiry countdown, revision selector, and Accept / Reject / Request Revision actions. |
| 10 | **Service Subscription Overview** | `/portal/vps/subscriptions` | `AppShell` | Authenticated | Overview of active/pending VPS subscriptions, renewal cycle, support tier, backup policy, and approved configuration summary (design-only for provisioning status). |

### 2.2 Customer-Facing VPS Navigation Integration
- **Public Navigation (`PublicShell`):** Add `Cloud VPS` (`/vps`) to `PUBLIC_NAV` (or as a top-level item alongside `Marketplace` and `Pricing`), driven by CMS `NavigationMenu`.
- **Customer Portal (`AppShell` `Sidebar`):** Add a customer-friendly `Cloud VPS` group containing:
  - `Browse & Configure` (`/vps`)
  - `My VPS Requests` (`/portal/vps/requests`)
  - `My Quotations` (`/portal/vps/quotations`)
  - `My VPS Services` (`/portal/vps/subscriptions`)
- **Preserved `Custom Solutions` Hub (`/services`):** Remains untouched as the 5-tile `SquareDashboardTile` workspace (`Request a Solution`, `My Requests`, `Quotations`, `In Progress`, `Completed`).

---

## 3. Custom VPS Configurator UX Rules (Proposed Design)

1. **No Hardcoded Specifications:** All standard packages, min/max sliders, OS options, regions, and add-ons are fetched from BFF (`GET /api/v1/public/vps/catalogue` and `GET /api/v1/public/vps/options`).
2. **No Unverified Availability Promises:** Never display "Instant Provisioning", "In Stock: X servers", or real-time bare-metal capacity. Always show *"Subject to technical feasibility review"*.
3. **Indicative vs. Approved Pricing:**
   - Standard packages and configurator rules may show an **Indicative Estimate** (if enabled by CMS/Catalogue rules) with a mandatory disclaimer: *"Indicative estimate only. Final pricing, taxes, and delivery timeline are confirmed in your formal quotation."*
   - Custom configurations **always** enter the Quotation Workflow; never allow direct self-service checkout or payment capture.
4. **Actionable Empty States:**
   - Empty `My VPS Requests`: Clean illustration + *"You haven't requested a VPS configuration yet"* + primary CTA *"Configure a VPS"*.
   - Empty `My VPS Services`: *"No active VPS subscriptions"* + CTA *"Explore Standard Packages"* / *"Request Custom Quote"*.

---

## 4. Decisions & Approvals

| ID | Decision | Details / Options | Status |
|---|---|---|---|
| `UX-OD-01` | Configurator guest access | Allow unauthenticated configuration preview with login/register prompt at submit vs. require login before configuring | **OPEN** |
| `UX-OD-02` | Indicative pricing visibility | Show indicative range on custom configurator vs. show "Quote on Request" for all custom specs | **OPEN** |
| `G-05a` (CMS) | Next.js 16 / React 19 / Tailwind CSS 4 gate | Retain existing stack, subject to mandatory compatibility gate (dependency compat, TypeScript typecheck, lint, prod build, automated tests, focused CMS route/auth/RBAC/preview integration verification). *Gate not yet executed/passed.* | **APPROVED — COMPATIBILITY GATE REQUIRED** (Project Owner, 2026-12-12) |
