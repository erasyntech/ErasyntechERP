# OQ-018 — Localization and Translation Coverage Matrix

**Date:** 2026-12-04  
**Supported Locales:** `en-US` (default), `bn-BD`  
**Supported Currencies:** `BDT`, `USD`

---

| Surface / Key Group | `en-US` | `bn-BD` | Persistence / Formatting | Verification |
|---|---|---|---|---|
| App Shell & Navigation (`app.*`, `nav.*`) | Complete | Complete | `LocaleProvider` (`erasyntech_locale`) | `localization.test.tsx` key parity + UI switch |
| Auth, Login & Validation (`auth.*`) | Complete | Complete | `LoginForm` + `LocaleSwitcher` | `localization.test.tsx`, `ui-components.test.tsx` |
| Dialogs & UI States (`dialog.*`, `state.*`) | Complete | Complete | `ConfirmDialog`, `ModuleFoundationView` | `ui-components.test.tsx`, `localization.test.tsx` |
| Currency Display (`BDT`, `USD`) | `$99.00`, `1,250.50` | `৳`, `১,২৫০.৫০` | `Intl.NumberFormat` (display-only) | `localization.test.tsx` |
| Numbers & Dates | `en-US` | `bn-BD` | `Intl.NumberFormat` / `Intl.DateTimeFormat` | `localization.test.tsx` |
