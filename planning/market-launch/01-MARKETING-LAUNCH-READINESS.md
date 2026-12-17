# Erasyntech SaaS Website — Marketing Launch Readiness Review

**Date:** 2026-12-14  
**Preview URL:** `https://preview.erasyntech-public-preview.pages.dev`  
**Scope:** Read-only UX, content, localization, and customer journey review of the public marketing website (`frontend/out` static export).  
**Important Note:** Registration, authentication, payments, subscriptions, Customer Portal, and ERP Workspace are **not live**; `/portal`, `/erp`, `/login`, and `/register` intentionally display bilingual "Coming Soon" pages.

---

## 1. Current Website Readiness Status

**Verdict: CONDITIONAL — NOT READY FOR PUBLIC MARKETING LAUNCH (P0 blockers must be resolved first)**

The public website has a clean, modern SaaS layout (teal/slate theme, dark mode support, responsive grid) and all 11 static routes (`/`, `/about`, `/products`, `/marketplace`, `/pricing`, `/contact`, `/onboarding`, `/portal`, `/erp`, `/login`, `/register`) are present in the static export without 404s. However, **three P0 blockers** prevent a safe marketing launch:
1. The **Contact / Inquiry form** (`/contact`) only updates local React state and does not actually deliver inquiries to Erasyntech (risk of lost leads).
2. **Blocked/excluded offerings** (`Payroll` and `Healthcare`) still appear in `demo-data.ts` catalogs on `/marketplace` and `/onboarding`.
3. **Bilingual (`bn-BD`) coverage is incomplete** on core marketing pages (`/`, `/pricing`, `/onboarding`), creating a jarring mixed-language experience when users switch to Bangla.

---

## 2. Page-by-Page Findings

| Route | Status | Key Findings | Priority |
|---|---|---|---|
| `/` (Home) | Live Static | Strong value proposition ("Modular Enterprise Cloud ERP", database-per-customer). Secondary hero CTA points to `/erp` (Coming Soon) instead of `/products` or `/contact`. English-only. | **P1** |
| `/about` | Live Static | Bilingual (`en-US` / `bn-BD`) company & architecture overview. Clear, readable layout. | **P2** |
| `/products` | Live Static | Bilingual (`en-US` / `bn-BD`) product suite overview. | **P2** |
| `/marketplace` | Live Static | Displays modular ERP catalog; `Payroll` (`MOD-09`) is still listed despite being excluded in Phase 7 governance. | **P0** |
| `/pricing` | Live Static | Clearly badged `Illustrative / Demo Pricing` with Monthly/Yearly toggle. English-only. | **P1** |
| `/contact` | Live Static | Bilingual (`en-US` / `bn-BD`). **Form submission only sets local `submitted` state**—no email, webhook, or form backend is connected, so real customer inquiries are silently dropped. | **P0** |
| `/onboarding` | Live Static | Interactive 3-step workspace configurator preview. Lists `Healthcare` in `TARGET_INDUSTRIES` despite exclusion. English-only. | **P0** / **P1** |
| `/portal`, `/erp`, `/login`, `/register` | Coming Soon | Consistent, responsive, bilingual (`en-US` / `bn-BD`) Coming Soon pages with `Back to Home` (`/`) and `Contact Us` (`/contact`) links. | **OK** |

---

## 3. Critical Launch Blockers (P0 — Must Fix Before Marketing Launch)

1. **[P0] Contact Form Does Not Deliver Inquiries (`/contact`)**  
   - `frontend/src/app/(public)/contact/page.tsx` sets `submitted = true` in local state without sending data anywhere. A prospective customer will believe they submitted a demo request, but Erasyntech will never receive it.  
   - **Fix:** Connect `/contact` to a static-compatible form endpoint (e.g., Formspree, Cloudflare Workers form handler, or `mailto:` fallback) or clearly display direct contact channels (email/phone/WhatsApp).
2. **[P0] Excluded Modules/Industries in Public Catalogs (`/marketplace`, `/onboarding`)**  
   - `frontend/src/lib/demo-data.ts` still includes `Payroll` in `MARKETPLACE_MODULES` and `Healthcare` in `TARGET_INDUSTRIES`, which are excluded/blocked in Phase 7 governance.  
   - **Fix:** Remove `Payroll` and `Healthcare` from `demo-data.ts` so marketing does not advertise unavailable capabilities.
3. **[P0] Live Browser Verification of Preview URL**  
   - Visual/responsive/interaction verification on `https://preview.erasyntech-public-preview.pages.dev` via Chrome DevTools was blocked because Chrome remote debugging was not enabled.  
   - **Fix:** Complete a quick live-browser pass across desktop, tablet, and mobile viewports before announcing launch.

---

## 4. Important Improvements (P1 — Important for Launch Quality)

1. **[P1] Incomplete Bangla (`bn-BD`) Localization on Core Pages (`/`, `/pricing`, `/onboarding`)**  
   - `PublicShell`, `/about`, `/products`, `/contact`, and the Coming Soon pages support `bn-BD`, but `/`, `/pricing`, and `/onboarding` are hardcoded in English.  
   - **Fix:** Add `bn-BD` copy for `/`, `/pricing`, and `/onboarding` (or clearly scope the launch to English-first if Bangla is deferred).
2. **[P1] Hero Secondary CTA Points to Coming Soon (`/`)**  
   - The homepage hero secondary button links to `/erp` (Coming Soon).  
   - **Fix:** Point the secondary CTA to `/products` or `/contact` ("Request a Demo") so visitors stay in an active marketing flow.
3. **[P1] Product Screenshots & Visual Demo Presentation**  
   - Public pages rely on text/icon cards rather than real product screenshots or annotated previews of the ERP/Inqilab workspace.  
   - **Fix:** Add curated, static screenshots (with no private customer data) on `/` and `/products`.

---

## 5. Optional Post-Launch Improvements (P2)

1. **[P2] SEO & OpenGraph Metadata**: Add route-specific `<title>`, `<meta name="description">`, and OpenGraph tags for social sharing.
2. **[P2] Analytics & Conversion Tracking**: Add privacy-friendly analytics (e.g., Cloudflare Web Analytics) to measure `/contact` and `/onboarding` conversion.
3. **[P2] Case Studies / FAQ Section**: Add a concise FAQ on `/pricing` and `/about` addressing database-per-customer isolation, Bangladesh localization, and onboarding timelines.

---

## 6. Recommended Customer Journey

```
Homepage (/)
  → Understand value proposition & modular architecture
  → Products (/products) & Marketplace (/marketplace)
    → Explore active ERP modules
  → Pricing (/pricing)
    → Review illustrative tiers
  → Interactive Onboarding Preview (/onboarding) OR Request Demo (/contact)
    → Submit real inquiry to Erasyntech Sales/Implementation team
```

*(Note: `/login`, `/register`, `/portal`, and `/erp` remain clearly marked as **Coming Soon** with direct links back to `/` and `/contact`.)*

---

## 7. Recommended Demo and Inquiry Flow

1. **Primary CTA ("Request a Demo" / "Contact Us")**: Routes to `/contact` with a working submission mechanism + visible direct email/phone.
2. **Secondary CTA ("Explore Interactive Preview")**: Routes to `/onboarding` so prospects can configure their industry, modules, and currency/locale before speaking with sales.
3. **No Dead Ends**: Every Coming Soon page (`/portal`, `/erp`, `/login`, `/register`) routes visitors back to `/` or `/contact`.

---

## 8. Prioritized Implementation Checklist

- [ ] **P0-1**: Connect `/contact` form to a real delivery mechanism (or display verified direct contact channels).
- [ ] **P0-2**: Remove excluded `Payroll` and `Healthcare` entries from `frontend/src/lib/demo-data.ts`.
- [ ] **P0-3**: Complete live-browser responsive & visual check on `https://preview.erasyntech-public-preview.pages.dev`.
- [ ] **P1-1**: Add `bn-BD` translations to `/`, `/pricing`, and `/onboarding`.
- [ ] **P1-2**: Update homepage hero secondary CTA from `/erp` to `/products` or `/contact`.
- [ ] **P1-3**: Add curated static product screenshots to `/` and `/products`.
- [ ] **P2-1**: Add per-page SEO/OpenGraph metadata and Cloudflare Web Analytics.
