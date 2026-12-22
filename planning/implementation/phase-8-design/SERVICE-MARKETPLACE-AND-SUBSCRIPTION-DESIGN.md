# Service Marketplace and Subscription Design

**Status:** DESIGN ONLY — No implementation, no payment gateway configuration, no database schema creation, no real tenant provisioning.
**Phase 8 Implementation:** NOT AUTHORIZED.
**Design Date:** 2026-12-11

## 1. Service Marketplace Overview

### 1.1 Customer-Facing Service Catalog
- **Path:** `/portal/services` (Frontend route)
- **Purpose:** Customers browse available ERP modules/services; preview features; subscribe/upgrade
- **Module Categories (per approved industry):**
  - Manufacturing: `inventory`, `procurement`, `production`, `quality`, `shipping`
  - Education: `admissions`, `grading`, `schedule`, `library`, `communications`
  - Retail: `inventory`, `pos`, `order_management`, `customer_management`, `analytics`
  - NGO: `donor_management`, `volunteer_coordination`, `grant_tracking`, `reporting`
  - Healthcare: *configurable per Owner decision (G-10 gate)*
- **en-US / bn-BD Localization:** All service descriptions, feature labels, and UI strings available in both languages
- **BDT / USD Currency:** Pricing displayed in customer's selected currency; conversion applied at view time (no stored converted values; real-time conversion via API)

### 1.2 Service Preview Model
- **Preview Mode:** Customer clicks "Preview" on any service — sees read-only demo data; no configuration possible
- **Trial Mode:** Customer clicks "Start Trial" — 30-day TRIAL state activated; tenant DB created; module installed in trial mode (feature flags disabled for non-essential ops)
- **Subscribe Mode:** Customer clicks "Subscribe" — subscription record created in CCD; billing cycle selected; immediate or cycle-bound activation (G-04 gate decision)

### 1.2 Unresolved (OPEN): G-05 Frontend Compatibility Gate
- Verify Next.js 16 + Tailwind CSS 4 service catalog component compatibility
- Ensure Bengali (bn-BD) translations render correctly for all service descriptions
- Decision required before proceeding to implementation

## 2. Subscription Tiers and Pricing

### 2.1 Tier Structure
| Tier | Monthly Price (BDT) | Monthly Price (USD) | Included Modules | Features |
|---|---|---|---|---|
| `BASIC` | 500 | 4 | 1 industry (customer's default) | Core ERP functionality; 1 user; report exports |
| `PRO` | 1,200 | 10 | All industry modules | Advanced features; unlimited users; API access; premium reports |
| `ENTERPRISE` | Negotiated | Negotiated | All modules + dedicated Super Admin + SLA | Full feature set; SLA 99.9%; priority support; custom modules |

**Pricing Notes:**
- Prices in BDT and USD fixed for initial launch; subject to revision after 12 months (Owner decision required — G-11 gate)
- Yearly billing: 10% discount vs monthly aggregated (e.g., PRO yearly = 10 × 12 × 0.9 = 108 USD/month equivalent)
- Enterprise tier: custom quote; minimum 3-year commitment; SLA defined separately

### 2.2 Pricing Currency Conversion
- **No stored converted prices:** All prices stored in BDT (base); USD price calculated at view time via API
- **API Endpoint:** `GET /api/v1/pricing?currency=USD` → returns BDT price converted to USD using current FX rate
- **FX Rate Source:** Central bank published rates (Bangladesh Bank + Federal Reserve) — cached for 24h
- **Unresolved (OPEN):** G-12 gate — FX rate source selection, caching frequency, fallback when API unavailable

## 3. Subscription Lifecycle Operations

### 3.1 Plan Change (Monthly ↔ Yearly)
```
Customer initiates plan change → BFF validates → CCD subscription record updated →
Proration calculation → Next invoice reflects change → Immediate effect or cycle-end effect
```

**Proration Algorithm (Design Option, OPEN — G-04 gate):**
- **Immediate:** Used if customer changes mid-cycle; credit/debit applied to next invoice
- **Cycle-End:** Change takes effect at next billing anniversary; no proration; customer keeps current tier until anniversary
- **Default (pending Owner decision):** Cycle-end for downgrades; immediate for upgrades (to avoid revenue leakage)

### 3.2 Module Add Mid-Cycle
```
Customer selects module → BFF entitlement check (CCD + tenant DB) →
Proration calculation → CCD customer_modules updated → Tryton module installed (immediate or cycle-bound) →
Frontend reflects new module in UI
```

**Two Options (both OPEN — G-04 gate):**
- **Immediate Activation:** Module available instantly; prorated charge on next invoice
- **Cycle-Bound:** Module activated at next billing anniversary; no proration

### 3.3 Module Remove Mid-Cycle
```
Customer requests removal → BFF validation → CCD customer_modules status →
Module disabled at cycle end → No refund for current period → Next bill reflects reduction
```

**Two Options (both OPEN — G-04 gate):**
- **Cycle-End Only:** Module stays active until billing anniversary; no refund
- **Immediate with Credit:** Module disabled immediately; pro-rated credit issued; next bill reflects reduction

### 3.4 Cancellation Flow
```
Customer initiates cancellation → BFF form → CCD subscription state →
CANCELLED state (active until cycle end) → Customer notified → Access continues until cycle end →
ARCIVED after 90 days → Data read-only per retention policy
```

### 3.5 Subscription States
```
INITIAL → ACTIVE → (CANCELLED | SUSPENDED | EXPIRED)
     ↓                ↓
  CANCELLED → ARCHIVED   SUSPENDED → ACTIVE (recovered)
```

## 4. Customer Portal User Journeys

### 4.1 Journey 1: Browse and Subscribe to Services
1. Customer logs into portal (`/portal`)
2. Clicks "Services" → service catalog renders with categories
3. Filters by industry (preset per customer profile) or searches
4. Clicks "Preview" on desired service → read-only demo opens in modal
5. Clicks "Subscribe" → subscription tier selector (BASIC/PRO/ENTERPRISE, monthly/yearly)
6. Enter payment info (design: payment gateway not configured; manual invoice generation)
7. Receive confirmation email; tenant DB created; modules installed
8. Dashboard appears with only subscribed modules visible; "My Requests" tile enabled

### 4.2 Journey 2: Add Module Mid-Cycle
1. Customer navigates to Settings → "Add Module"
2. Available modules list renders (entitlement check against CCD + tenant DB)
3. Customer clicks desired module → preview modal + proration info
4. Customer confirms → proration calculated + CCD updated + module installed (immediate or cycle-bound)
5. Module appears in dashboard + navigation; billing history updated

### 4.3 Journey 3: Change Subscription Plan
1. Customer navigates to Settings → "Change Plan"
2. Current plan displayed + upgrade/downgrade options + price difference
3. Customer selects new plan (monthly ↔ yearly, BASIC ↔ PRO)
4. Confirmation → proration calculated (algorithm pending G-04 gate) → CCD updated → next invoice reflects change
5. If immediate: module entitlements update instantly; if cycle-end: current plan active until anniversary

### 4.4 Journey 4: Super Admin Support (Hidden from Customers)
1. Super Admin logs in via `/admin/login` (not visible in customer portal)
2. MFA challenge → session elevated (`is_super_admin = true`)
3. Access tenant management UI (hidden from customers; visible only to elevated sessions)
4. Perform: module install/remove, user management, subscription changes, audit log view
5. Session auto-expires after 30 minutes; all actions logged with elevation_id
6. Super Admin navigates back to normal session; admin links hide automatically

## 4. Termilogy Mapping (Hide Internal from Customer)
| Internal Term | Customer-Facing Label |
|---|---|
| `tryton_module` | `ERP Feature` |
| `module_activation` | `Add Module` |
| `subscription_tier` | `Subscription Plan` |
| `customer_modules` | `My ERP Features` |
| `entitlement_check` | `Feature Availability` |
| `proration` | `Adjustment on next bill` |
| `super_admin` | `System Administrator` (visible only in elevated session) |
| `ccd_tenant_id` | `Your ERP Instance` |

## 5. Security and Entitlement Enforcement

### 5.1 Fail-Closed Subscription Enforcement
- **BFF Middleware:** Every API request checks: `if module not in customer_entitlements → 403 Fail-Closed`
- **Frontend Guard:** React components check `useEntitlement(module_name)` before rendering; greyed-out or hidden if not subscribed
- **Tryton RLS:** `tenant_id` column on all module-related tables; enforces boundary at DB level
- **Attempted Access to Non-Subscribed Module → 403** (no error detail leaked; generic "access denied" message)

### 5.2 Module Activation Authorization
```
BFF Endpoint: POST /api/v1/modules/{module_name}/activate
Steps:
1. Validate JWT + extract tenant_id
2. CCD entitlements check: customer_modules WHERE tenant_id = $1 AND module_name = $2 AND status = 'ACTIVE'
3. If already ACTIVE → return 409 (already active)
4. If not subscribed → return 403 (not entitled)
5. If subscribed but not activated → activate in tenant DB (trytond-admin --activate-modules) → update CCD → return 200
```

## 6. Unresolved Decisions (all OPEN)

| ID | Decision | Options | Owner Action Required |
|---|---|---|---|
| G-01 | Pricing currency model | Stored BDT + real-time USD conversion vs stored dual prices | Select model; implement FX API |
| G-02 | Pricing storage | Store prices in BDT only vs store both BDT + USD | Decision; implement accordingly |
| G-03 | Plan change proration algorithm | Immediate (mid-cycle) vs cycle-end vs hybrid (upgrade immediate, downgrade cycle-end) | Decide; implement algorithm |
| G-04 | Module add/remove timing | Immediate activation vs cycle-bound only | Decide; communicate to customers |
| G-05 | Payment model | Manual invoice generation (design: no gateway configured) vs payment gateway (Stripe/PayPal — to be selected) | Select gateway or document manual process |
| G-05 | Frontend compatibility | Next.js 16 + Tailwind CSS 4 service catalog component | Verify production readiness; decision before implementation |
| G-06 | Bengali localization quality | Engage reviewer; ensure all service descriptions translated; format verification | Engage reviewer; verify formats |
| G-07 | Enterprise tier pricing | Negotiated per customer vs published price list | Define pricing model; minimum commitment |
| G-08 | Free trial duration | 30 days standard vs 14 days vs 45 days | Set duration; automate TRIAL → ACTIVE transition |

## 6. Design Sign-Off

This document represents the Service Marketplace and Subscription Design for Phase 8 only. It does not authorize any implementation, payment gateway configuration, database schema creation, tenant provisioning, or deployment.

**Prepared by:** Terminal 2 Audit Agent  
**Date:** 2026-12-11  
**Review Cycle:** Open — awaiting Project Owner decisions on all OPEN items (G-01 through G-08, G-05 frontend compatibility)  
**Next Review:** After Owner decisions recorded on all unresolved items  
**Implementation Status:** NOT AUTHORIZED — Phase 8 implementation must not begin until all design decisions are approved and separate implementation authorization granted.  

---

## 7. Hybrid VPS Marketplace Integration (Cross-Reference — Proposed Design)

- **Scope Separation:** Sections 1–6 above govern the **ERP Module Marketplace** (Tryton-backed ERP modules). The prioritized **Hybrid VPS Service Marketplace** (standard CMS-editable VPS packages, custom VPS configurator, and quotation-driven sales) is specified in [`HYBRID-VPS-MARKETPLACE-AND-CATALOGUE-DESIGN.md`](file:///d:/Erasyntech-ERP/planning/implementation/phase-8-design/HYBRID-VPS-MARKETPLACE-AND-CATALOGUE-DESIGN.md).
- **Shared Governance Rules:** Both marketplaces share the same BDT/USD currency display conventions (`G-01`/`G-02`), fail-closed BFF authorization, `en-US`/`bn-BD` localization, and prohibition on payment gateway implementation without separate authorization (`G-05b`, which is decoupled from `G-05a` CMS M1 compatibility).
- **Conflict Noted:** Existing ERP tiers in Section 2.1 (`BASIC` 500 BDT, `PRO` 1,200 BDT) are hardcoded examples for ERP SaaS tiers; the Hybrid VPS Marketplace **must not** hardcode selling prices or package specs in frontend components and instead uses CMS/Catalogue-managed `VPSPlanVersion` and internal pricing approval rules.

--- 

*End of SERVICE-MARKETPLACE-AND-SUBSCRIPTION-DESIGN.md*