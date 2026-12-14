# Phase 8 Implementation Roadmap and Approval Gates

**Status:** DESIGN ROADMAP ONLY — No implementation activities, no infrastructure changes, no deployment, no Git mutations.
**Phase 8 Implementation:** NOT AUTHORIZED.
**Roadmap Date:** 2026-12-11
**Design Package:** 7 documents created under `planning/implementation/phase-8-design/`

## 1. Roadmap Overview

This roadmap presents the Phase 8 implementation sequence, dependency order, and approval gates required before any implementation activity may begin. All design work is complete (7 documents), but **all decisions remain OPEN** — must be approved by Project Owner before any implementation gate may be triggered.

**Design Documents Created:**
1. `PHASE-8-SAAS-ARCHITECTURE-DESIGN.md` — SaaS architecture, diagrams, tenant isolation, authentication, audit requirements
2. `MULTI-TENANT-DATABASE-AND-TENANT-LIFECYCLE-DESIGN.md` — Database-per-tenant, lifecycle states, metadata, isolation
3. `SERVICE-MARKETPLACE-AND-SUBSCRIPTION-DESIGN.md` — Service catalog, subscription tiers, billing lifecycle, customer journeys
4. `CMS-CONTENT-AND-PUBLISHING-ARCHITECTURE.md` — Content model, publishing workflow, roles, media security
5. `CUSTOMER-PORTAL-AND-FRONTEND-UX-SPECIFICATION.md` — Page hierarchy, user journeys, localization, accessibility
6. `SUPER-ADMIN-AUDITED-SUPPORT-ACCESS-DESIGN.md` — Super Admin elevation, audited access, session management, support tools
7. (This document) — Implementation roadmap and approval gates

**All 24 OPEN Decisions (R-01 through R-10, G-01 through G-24):**
Must be resolved and recorded by Project Owner before any implementation gate may be triggered.

## 2. Implementation Dependency Order

Implementation must follow this exact sequence — no parallel starts until dependencies are met:

```
Phase 8 Implementation Sequence:
G-01 → G-02 → G-03 → G-04 → G-05 → G-06 → G-07 → G-08 → G-09 → G-10 → 
G-10 → G-11 → G-12 → G-13 → G-14 → G-15 → G-16 → G-17 → G-18 → G-19 → G-20 → 
G-21 → G-22 → G-23 → G-24
```

**Critical Path:**
- G-01 through G-04: Infrastructure & architecture foundation (Super Admin, payment, proration, module timing)
- G-05 through G-08: Frontend & localization (Next.js 16/Tailwind CSS 4 compatibility, Bengali formatting, currency, enterprise pricing)
- G-09 through G-12: CMS & content workflow (workflow strictness, Bengali localization, publishing design, CSP)
- G-13 through G-16: Frontend features and security (tile semantics, color contrast, screen reader, CSP)
- G-17 through G-20: Accessibility and mobile (tile duplication, color contrast audit, screen reader, mobile responsiveness)
- G-21 through G-24: Super Admin support access (access scope, MFA, timeout, anomaly detection)

## 3. Approval Gates (All OPEN — Must Be Recorded by Project Owner Before Implementation)

| Gate | Dependent Design Decisions | Required Authorization | Implementation Trigger |
|---|---|---|---|
| **G-01** | G-01: Super Admin access scope; G-22: MFA method | Project Owner sign-off | Super Admin login/elevation service (BFF + JWT + MFA) — no DB/schema changes until G-02 |
| **G-02** | G-02: Payment gateway selection (Stripe/PayPal/manual); G-05: Payment model | Project Owner sign-off | Payment gateway configuration + billing engine (API contracts; no live transactions until G-03) |
| **G-03** | G-03: Plan change proration algorithm (immediate vs cycle-end vs hybrid) | Project Owner sign-off | Proration logic in BFF + CCD subscription records — no customer-visible changes until G-04 |
| **G-04** | G-04: Module add/remove timing (immediate vs cycle-bound) | Project Owner sign-off | Module activation/deactivation flow in BFF + tenant DB — no UI changes until G-05 |
| **G-05** | G-05: Frontend compatibility (Next.js 16 + Tailwind CSS 4); G-06: Bengali localization quality; G-07: Currency format verification | Project Owner sign-off | Frontend component development (service catalog, settings pages) — no deployment until G-06 |
| **G-06** | G-06: Bengali (bn-BD) localization completeness; G-08: Enterprise tier pricing model | Project Owner sign-off | Locale bundles completed + UI strings translated + date/currency formatting verified — no i18n deployment until G-07 |
| **G-07** | G-08: Enterprise tier pricing (published vs negotiated); G-10: Data retention period | Project Owner sign-off | Pricing page updated + retention policy documented — no backend changes until G-08 |
| **G-08** | G-09: CMS workflow strictness (mandatory SUPER_ADMIN approve vs TENANT_ADMIN self-publish); G-11: FX rate source + caching | Project Owner sign-off | CMS publish workflow implemented in BFF + content creation UI — no content migration until G-09 |
| **G-09** | G-10: CMS mandatory SUPER_ADMIN approval vs TENANT_ADMIN self-publish; G-12: FX rate refresh frequency | Project Owner sign-off | BFF `POST /api/v1/cms/publish/{id}` endpoint behavior + REVIEW → PUBLISHED workflow — no content migration until G-10 |
| **G-10** | G-13: CMS workflow design (strict vs flexible); G-14: Bengali content localization completeness | Project Owner sign-off | CMS BFF endpoints + frontend content creation UI — no content migration until G-11 |
| **G-11** | G-14: Bengali content localization (all strings translated; date/currency formatting verified); G-15: CSP policy strictness | Project Owner sign-off | Bengali locale files merged + UI strings verified + CSP header configured — no i18n deployment until G-12 |
| **G-12** | G-15: CSP policy strictness vs developer convenience; G-16: Image CDN + per-tenant security | Project Owner sign-off | CSP header deployed + image optimization configured + signed URL logic — no production deployment until G-13 |
| **G-13** | G-17: My Requests tile duplication semantics; G-18: Color contrast verification (4.5:1 AA) | Project Owner sign-off | Frontend CSS adjusted + tile labels clarified + contrast enhanced — no deployment until G-14 |
| **G-14** | G-18: Color contrast; G-19: Screen reader accessibility audit (NVDA/JAWS/VoiceOver); G-20: Mobile responsiveness audit | Project Owner sign-off | CSS adjustments + accessibility remediations + mobile breakpoints fixed — no deployment until G-15 |
| **G-15** | G-19: Screen reader audit results; G-20: Mobile responsiveness fixes; G-21: Super Admin access scope | Project Owner sign-off | Accessibility fixes applied + mobile breakpoints resolved + Super Admin scope documented — no support tool deployment until G-16 |
| **G-16** | G-20: Mobile responsiveness fixes; G-21: Super Admin access scope definition; G-25: (future) | Project Owner sign-off | Mobile breakpoints resolved + Super Admin scope + MFA method decided — no support deployment until G-17 |
| **G-17** | G-21: Super Admin access scope definition; G-22: MFA method for Super Admin; G-26: (future) | Project Owner sign-off | Super Admin login flow + MFA implementation + elevation logic — no support tools deployment until G-18 |
| **G-18** | G-22: MFA method; G-23: Elevation timeout duration; G-27: (future) | Project Owner sign-off | MFA enrolled + elevation timeout configured + session management — no support tool deployment until G-19 |
| **G-19** | G-23: Elevation timeout duration; G-24: Audit anomaly detection thresholds; G-28: (future) | Project Owner sign-off | Elevation timeout configured + anomaly detection rules + alerting — no support deployment until G-20 |
| **G-20** | G-24: Audit anomaly detection thresholds; G-29: (future) | Project Owner sign-off | Anomaly detection rules + alerting configured + dashboard deployed — full Super Admin support access operational |

**All 24 gates are DESIGN ONLY — no implementation may begin until each gate has a recorded Project Owner approval decision. This roadmap remains open for review and revision until all 24 decisions are resolved and recorded.**

## 4. Risks and Assumptions (Carried Forward from Design Documents)

| ID | Risk | Mitigation | Status |
|---|---|---|---|
| R-01 | Tenant DB isolation breach via RLS misconfiguration | Pre-deployment RLS audit; automated regression test; chaos engineering | OPEN (carried from G-01) |
| R-02 | Super Admin elevation without adequate audit | Mandatory audit logging; immutable append-only; 30-min auto-expiry; emergency revocation | OPEN (carried from G-17-G-20) |
| R-03 | Payment webhook failure → incorrect subscription state | Webhook retry + cron polling + manual override | OPEN (carried from G-02) |
| R-04 | Tenant DB scaling at 1000+ tenants | Connection pool sizing; read-replica; sharding strategy if needed | OPEN (carried from G-01) |
| R-05 | Bengali localization formatting errors | Engage reviewer; format verification before release | OPEN (carried from G-05-G-06) |
| R-06 | Module add/remove mid-cycle complexity | Document algorithm or restrict to cycle boundaries (G-04 gate) | OPEN (carried from G-04) |
| R-07 | Super Admin session timeout vs active transaction risk | Max elevation duration (configurable); emergency revocation | OPEN (carried from G-18) |
| R-07 | Cross-tenant data exposure via BFF endpoint | BFF tenant validation + RLS + audit logging | OPEN (carried from G-01, G-17) |
| R-09 | Observability platform selection | Pending G-01 through G-04 (infrastructure foundation) | OPEN |
| R-10 | Third-party dependency (payment gateway, CDN, CSP) not vetted | Pending gateway selection (G-02); CDN config (G-16); CSP policy (G-15) | OPEN |

## 5. Implementation Prerequisites (Must Be Completed Before Phase 8 Start)

### 4.1 Design Completion Checklist
- [ ] All 24 OPEN decisions (R-01 through R-10, G-01 through G-24) recorded and approved by Project Owner
- [ ] All 7 design documents reviewed and signed off
- [ ] No unresolved OPEN items remain in any design document
- [ ] Design package archived under `planning/implementation/phase-8-design/` (read-only for implementation team)

### 4.2 Infrastructure Prerequisites
- [ ] PostgreSQL 18.6 instances available (tenant databases + central control DB + audit DB)
- [ ] Redis available (for Super Admin session elevation store; required G-17+)
- [ ] Payment gateway account configured (G-02 decision required: Stripe/PayPal/manual)
- [ ] CDN access for image optimization (G-16 decision required)
- [ ] Observability stack available (Prometheus+Grafana+Loki or Datadog — pending G-01 through G-04)
- [ ] Redis for session management (G-17+ required)
- [ ] Backup/restore procedures documented for all databases

### 4.3 Team Prerequisites
- [ ] Frontend team familiar with Next.js 16 + Tailwind CSS 4 (production readiness verified per G-05)
- [ ] Backend team familiar with BFF layer + CCD + Tryton 8.0 LTS integration patterns
- [ ] Security team review of Super Admin elevation flow (G-17+)
- [ ] Accessibility team engagement for WCAG 2.1 AA audit (G-19 required)
- [ ] Bengali language reviewer engaged (G-06 required)
- [ ] Audit database setup + append-only schema + retention policy

## 5. Roadmap Sign-Off

This roadmap represents the Phase 8 Implementation Roadmap and Approval Gates only. It does not authorize any implementation activities, infrastructure changes, database schema creation, deployment, or Git mutations.

**All design decisions marked OPEN must be resolved and recorded by the Project Owner before any implementation gate may be triggered.**

**Prepared by:** Terminal 2 Audit Agent  
**Roadmap Date:** 2026-12-11  
**Design Package:** 7 documents under `planning/implementation/phase-8-design/`  
**Open Decisions:** 24 (R-01 through R-10, G-01 through G-24)  
**Implementation Status:** NOT AUTHORIZED — Phase 8 implementation must not begin until all 24 approval gates have recorded Project Owner decisions.

**Next Review:** After all 24 OPEN decisions are recorded and verified.

--- 

*End of PHASE-8-IMPLEMENTATION-ROADMAP-AND-APPROVAL-GATES.md*