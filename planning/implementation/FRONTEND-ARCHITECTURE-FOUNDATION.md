# Erasyntech ERP — Frontend Architecture Foundation (Phase 1)

**Document Status:** Implemented — Phase 1 Complete  
**Date:** 2026-12-04  
**Location:** `D:\Erasyntech-ERP\frontend`

---

## 1. Stack & Tooling

- **Framework:** Next.js 16 (App Router, React 19)
- **Language:** TypeScript (`strict: true`, `noUncheckedIndexedAccess: true`)
- **Styling:** Tailwind CSS v4 (`@tailwindcss/postcss`) with CSS custom property theme tokens (`light` / `dark` / `system`)
- **Icons:** `lucide-react`
- **Testing:** Vitest + React Testing Library + `@testing-library/jest-dom` + `jsdom`
- **Linting:** ESLint 9 (`eslint-config-next/core-web-vitals` + `eslint-config-next/typescript`)

---

## 2. Directory Architecture (`frontend/src/`)

| Directory | Responsibility |
|---|---|
| `src/types/erp.ts` | Strict TypeScript contracts for navigation, breadcrumbs, notifications, KPI slots, theme mode, and session UI state |
| `src/lib/navigation.ts` | Canonical 13-group ERP navigation registry (`Dashboard` through `Settings`) |
| `src/lib/erp-boundary.ts` | `ErpIntegrationBoundary` interface and `PHASE1_UI_BOUNDARY` placeholder provider (isolated for Phase 5 BFF swap) |
| `src/lib/utils.ts` | `cn()` Tailwind class-merging helper |
| `src/components/theme/` | `ThemeProvider` (localStorage + system media listener) and `ThemeToggle` |
| `src/components/ui/` | `Button`, `Badge`, `Card`, `Input`, `FormField`, `DataTable`, `Dialog`, `ConfirmDialog`, `LoadingState`, `EmptyState`, `ErrorState` |
| `src/components/layout/` | `AppShell`, `Sidebar`, `Topbar` (search modal, notifications popover, company badge, profile menu, logout confirm), `Breadcrumbs`, `PageHeader` |
| `src/components/dashboard/` | `BusinessOverviewBanner`, `KpiGrid`, `AnalyticsPlaceholderCard`, `RecentActivityCard`, `ModuleShortcutsCard`, `AlertsCard` |
| `src/components/erp/` | `ModuleFoundationView` shared across the 11 ERP domain routes |
| `src/components/auth/` | `LoginForm`, `ForgotPasswordForm` (client validation + explicit Phase 1 UI notice) |
| `src/app/` | Root layout, `(app)` shell route group (`/` dashboard, `/[module]` static-params ERP routes, `/settings`), and `(auth)` route group (`/login`, `/forgot-password`) |
| `src/__tests__/` | Vitest unit & component test suites |

---

## 3. Integration Boundaries Preserved

1. **Zero Tryton Engine Coupling in Phase 1:** No `trytond` modules are installed or called. All module views display explicit `Module Not Activated` / `Placeholder` indicators.
2. **No Fake ERP Data:** Dashboard KPIs use `—` and placeholder notes isolated in `PHASE1_UI_BOUNDARY`.
3. **Milestones A–C Preserved:** `platform/` control-plane and tenant-provisioning code, migrations `001`–`004`, and `142` pytest tests remain untouched.
