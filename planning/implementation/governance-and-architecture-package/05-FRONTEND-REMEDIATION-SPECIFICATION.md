# Document 05 — Frontend Remediation Specification

**Date:** 2026-12-05  
**Status:** **`SPECIFICATION ONLY — DO NOT IMPLEMENT IN THIS TASK`**  
**Target:** `D:\Erasyntech-ERP\frontend`

---

## 1. `/admin` Route-Level Authentication & Role Guard
- **Current Gap**: `Sidebar.tsx` hides `/admin` from non-admins, but `src/app/(admin)/admin/page.tsx` renders directly for any unauthenticated or non-admin user.
- **Remediation**:
  - Wrap `/admin` in a route-level guard checking `useAuth()` (`status === "authenticated"` and `hasPermission("admin:read")` or `session.user.role === "admin" | "super_admin"`).
  - Show `LoadingState` while `status === "loading"`; redirect or render an explicit `403 Access Restricted` view with link to `/login` or `/erp` when unauthorized.
  - Add unit test verifying unauthenticated and non-admin users cannot view `/admin` content.

## 2. MFA Login & Recovery UI (`OQ-013`)
- **Current Gap**: `bff/erasyntech_bff/app.py` exposes `/api/v1/auth/mfa/enroll`, `/mfa/enroll/confirm`, `/mfa/verify`, `/mfa/recover`, and `/mfa/reset`, but `frontend/src/lib/bff-client.ts` and `LoginForm.tsx` do not support MFA challenges.
- **Remediation**:
  - Extend `bffApi` in `src/lib/bff-client.ts` with typed MFA methods matching exact BFF contracts.
  - Update `LoginForm.tsx` to handle MFA-required responses by transitioning to a 6-digit TOTP code input (with fallback link to recovery-code entry `/api/v1/auth/mfa/recover`).
  - Add MFA enrollment/recovery management section in `/settings` (or `/portal/workspace`) for authenticated admin/operator users.

## 3. Tenant Switching via Existing BFF Boundary
- **Current Gap**: `bff/erasyntech_bff/app.py` implements `POST /api/v1/context/tenant`, while `Topbar.tsx` and `AuthContext.tsx` only expose `switchCompany(companyId)`.
- **Remediation**:
  - Add `switchTenant(tenantId: string)` to `bffApi` and `AuthContext.tsx` (calling `POST /api/v1/context/tenant` + `refresh()`).
  - Extend `BffContext` type if `allowed_tenant_ids` is returned by `/api/v1/auth/me`, and add a Tenant Switcher in `Topbar.tsx` alongside the Company Switcher (never trusting client-supplied DB names).

## 4. Remove `BLOCKED` Payroll & Healthcare from Active Catalogs
- **Current Gap**: `src/lib/demo-data.ts` lists `Payroll` (`MOD-09`, `BLOCKED`) in `MARKETPLACE_MODULES` and `Healthcare` (`RESEARCH_ONLY / BLOCKED`) in `TARGET_INDUSTRIES`, surfacing them on `/`, `/marketplace`, `/pricing`, `/register`, and `/onboarding`.
- **Remediation**:
  - Remove `Payroll` from active `MARKETPLACE_MODULES` (and `PRICING_TIERS` module lists) and remove `Healthcare` from active `TARGET_INDUSTRIES` until separately authorized by Project Owner governance.

## 5. Align `/portal/custom-services` with Custom Solutions Hub
- **Current Gap**: `/services` was upgraded to the 5-tile Custom Solutions hub + 5 dedicated routes (`/services/request`, `/requests`, `/quotations`, `/progress`, `/completed`), while `src/app/(app)/portal/custom-services/page.tsx` still renders `CustomServicesView`.
- **Remediation**:
  - Update `/portal/custom-services` to either redirect cleanly to `/services` or render the same 5-tile Custom Solutions hub so customers have one consistent experience.

## 6. Replace Hardcoded Module Entitlement Flags with Server Contract
- **Current Gap**: `Sidebar.tsx`, `/erp/page.tsx`, `/portal/page.tsx`, and `module-dashboards.ts` hardcode `manufacturing` and `shipment` as `Add-on` / unpurchased.
- **Remediation**:
  - Define an explicit `entitled_modules: string[]` field on `BffSessionResponse` (populated by BFF from `EntitlementService` when connected), and fall back to clearly labeled preview defaults only when `status !== "authenticated"`.

## 7. Separate CMS-Managed Public Content from Demo/Static Content
- **Current Gap**: Marketing copy, pricing descriptions, and catalog summaries are hardcoded in `src/app/page.tsx` and `src/lib/demo-data.ts`.
- **Remediation**:
  - Introduce a typed `src/lib/cms-client.ts` reading from BFF `/api/v1/cms/*` endpoints (with static fallback marked as fallback/demo until CMS backend is live), keeping operational demo data strictly in `demo-data.ts`.
