# Phase 7 — WCAG 2.1 AA Accessibility Audit & Remediation Record

**Date:** 2026-12-05  
**Status:**
- **Automated semantic/ARIA/keyboard checks (Vitest + JSDOM):** **PASS** (`frontend/src/__tests__/wcag-accessibility.test.tsx`, `ui-components.test.tsx`, `localization.test.tsx`)
- **Live browser / screen-reader / axe-core WCAG 2.1 AA audit:** **OPEN** (no live browser automation connected in this workspace)
- **Governance Rule:** WCAG 2.1 AA conformance is **NOT** claimed without live browser/assistive-technology audit evidence.

---

## 1. Local Code Audit & Safe Accessibility Improvements Applied

| Component / File | Finding / Improvement | WCAG Criterion |
|---|---|---|
| `frontend/src/components/layout/AppShell.tsx` | Added `Skip to main content` link targeting `<main id="main-content" tabIndex={-1}>` | 2.4.1 Bypass Blocks |
| `frontend/src/app/globals.css` | Added global `:focus-visible` `2px` outline using `--brand-primary` and `@media (prefers-reduced-motion: reduce)` rule | 2.4.7 Focus Visible, 2.3.3 Animation from Interactions |
| `frontend/src/components/ui/Dialog.tsx` | Added `aria-describedby="dialog-description"` when `description` is present and `focus-visible:ring-2` on Close button; preserves `Escape` key close | 4.1.2 Name, Role, Value; 2.1.1 Keyboard |
| `frontend/src/components/ui/DataTable.tsx` | Verified semantic `<table>`, `<thead>`, `<th scope="col">`, `<tbody>` | 1.3.1 Info and Relationships |
| `frontend/src/components/auth/LoginForm.tsx` | Verified `<label htmlFor>` bindings and error status announcements | 3.3.1 Error Identification, 4.1.3 Status Messages |

---

## 2. Automated Verification

- `pnpm test` (`frontend/src/__tests__/wcag-accessibility.test.tsx` + 8 existing suites): **`9` files / `37` tests passed** (exit code `0`).
- `pnpm typecheck`, `pnpm lint`, `pnpm build`: all exit code `0`.

---

## 3. Manual Browser & Assistive-Technology Audit Procedure (OPEN)

When a live browser + BFF instance is started:
1. Run axe-core / Lighthouse Accessibility audit across `/login`, `/admin`, `/erp`, `/portal/custom-services`, `/services`, `/services/request`, `/services/requests`, `/services/quotations`, `/services/progress`, `/services/completed`, and `/settings`.
2. Verify keyboard-only navigation (`Tab`, `Shift+Tab`, `Enter`, `Space`, `Escape`), skip-link focus jump, and modal focus return.
3. Verify `200%` zoom and `320px` mobile reflow with zero horizontal overflow (`1.4.10 Reflow`).
4. Verify contrast ratios (`>= 4.5:1` normal text, `>= 3:1` large/UI) in both Light and Dark themes and in both `en-US` and `bn-BD` locales.
5. Verify screen reader (NVDA / VoiceOver) announcements for form validation errors, loading states, and MFA prompts.
