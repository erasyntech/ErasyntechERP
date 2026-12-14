# OQ-018 — English (`en-US`) + Bangla (`bn-BD`) Localization Implementation Report

**Date:** 2026-12-04  
**Decision:** `OQ-018` Option A (Approved by Project Owner)  
**Status:** **`IMPLEMENTED & VERIFIED`**

---

## 1. Translation & Locale Architecture

- **Typed Translation Catalog ([`frontend/src/i18n/messages.ts`](file:///d:/Erasyntech-ERP/frontend/src/i18n/messages.ts)):** Complete key-parity dictionary for `en-US` (default) and `bn-BD` covering app shell, navigation, auth forms, validation messages, dialogs, and loading/auth states.
- **Locale Provider & Persistence ([`LocaleProvider.tsx`](file:///d:/Erasyntech-ERP/frontend/src/components/i18n/LocaleProvider.tsx), [`LocaleSwitcher.tsx`](file:///d:/Erasyntech-ERP/frontend/src/components/i18n/LocaleSwitcher.tsx)):**
  - Persists user-selected locale in `localStorage` (`erasyntech_locale`), validates against `["en-US", "bn-BD"]`, defaults safely to `"en-US"`, and syncs `document.documentElement.lang`.
  - Integrated into [`layout.tsx`](file:///d:/Erasyntech-ERP/frontend/src/app/layout.tsx), [`Topbar.tsx`](file:///d:/Erasyntech-ERP/frontend/src/components/layout/Topbar.tsx), and [`LoginForm.tsx`](file:///d:/Erasyntech-ERP/frontend/src/components/auth/LoginForm.tsx).
- **Locale-Aware Display Formatting ([`formatters.ts`](file:///d:/Erasyntech-ERP/frontend/src/i18n/formatters.ts)):**
  - `formatCurrency`, `formatNumber`, and `formatDateTime` format `BDT` (`৳`), `USD` (`$`), numbers, and timestamps for `en-US` and `bn-BD` via `Intl.NumberFormat` / `Intl.DateTimeFormat` for display only, never mutating stored financial records or using float arithmetic in accounting.

## 2. Unresolved Statutory / Accounting Localization Decisions

- **Bangladesh Statutory VAT / Tax Rules (`OQ-019`):** Statutory VAT/Mushak/NBR tax rules are intentionally **not** invented or hardcoded; they remain gated on `OQ-019` (Launch Countries) validation.
