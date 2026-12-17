# Phase 8 SaaS Architecture Design

**Status:** DESIGN ONLY — No implementation, no infrastructure changes, no approval gates activated.
**Phase 8 Implementation:** NOT AUTHORIZED.
**Design Date:** 2026-12-11
**Prepared for:** Project Owner Review and Approval

## 1. Executive Overview

This document presents the Phase 8 SaaS architecture design for the Erasyntech ERP platform. It extends the existing Tryton 8.0 LTS + Python 3.11 + PostgreSQL 18.6 baseline with multi-tenant SaaS capabilities while preserving all existing approved architecture decisions.

**Key Design Principles:**
- Database-per-tenant (approved: each customer gets an isolated PostgreSQL database)
- Super Admin audited support access (controlled, logged, scoped)
- Customer-facing module subscription workflow
- Localization: en-US and bn-BD; currencies: BDT and USD
- Subscription lifecycle: monthly/yearly with add/remove later
- CMS-driven content and publishing
- Frontend preserves existing Next.js 16 / React 19 / TypeScript / Tailwind CSS 4 architecture
- All Super Admin navigation hidden from ordinary users
- Internal developer terminology hidden from customer-facing UI

**Unresolved Decisions (all marked OPEN — must be approved by Project Owner before implementation):**
- D-01: Super Admin access scope and elevation mechanism
- D-02: Subscription pricing engine architecture (monthly vs yearly calculation)
- D-03: CMS content ownership and transfer between tenants
- D-04: Customer portal page personalization depth
- D-05: Module activation deferred installation model
- D-06: Audit log retention period and immutability mechanism
- D-07: Third-party payment gateway selection (stripe vs paypal vs manual)

## 2. High-Level Architecture Diagram

```mermaid
flowchart TD
    subgraph "Customer Frontend (Next.js 16)"
        FC[Customer Portal]
        Auth[AuthContext + Login]
        Theme[ThemeProvider + LocaleProvider]
        Sidebar[Customer-Side Sidebar]
        Topbar[Customer-Side Topbar]
        Pages[Page Hierarchy: Home→Browse→Portal→Settings]
    end

    subgraph "BFF Layer (Erasyntech BFF)"
        BFF[Backend-for-Frontend API]
        Entitlements[Entitlement Service]
        Subscriptions[Subscription Service]
    end

    subgraph "Tryton Application Layer"
        Tryton[Tryton 8.0 LTS Application]
        Core[Tenant Core DB]
        Modules[Tenant-Installed Modules]
    end

    subgraph "PostgreSQL layer"
        PG1[Tenant DB 1: Customer A]
        PG2[Tenant DB 2: Customer B]
        PG3[Tenant DB N: Customer N]
    end

    subgraph "Super Admin Layer (Audited)"
        SA[Super Admin UI (hidden from customers)]
        SA_Auth[Super Admin Auth (audited elevation)]
        Audit[Audit Log Service]
    end

    FC -->|API Calls| BFF
    BFF -->|Tenant Resolution| Tryton
    Tryton -->|Isolated DB| PG1 & PG2 & PG3
    SA -->|Elevated Access| Tryton (audited only)
    SA -->|Write to| Audit Log

    style Tryton fill:#e3f2fd,stroke:#1565c0,stroke-width:2px
    style PG1 fill:#e8f5e9,stroke:#2e7d32,stroke-width:1px,stroke-dasharray: 5 5
    style SA fill:#fff3e0,stroke:#ef6c00,stroke-width:2px,stroke-dasharray: 2 2
```

## 3. Tenant Isolation and Database Architecture

### 3.1 Database-Per-Tenant (Approved Baseline)
- Each customer organization receives an isolated PostgreSQL database
- Database name format: `erasyntech_<customer_hash>` (e.g., `erasyntech_abc123def`)
- Schema shared across all tenants (tryton installed modules + customizations per tenant)
- Row-level security (RLS) as secondary isolation for tenant-specific data within shared tables

### 3.2 Tenant Lifecycle States

| State | Description | Transitions | Super Admin Action |
|---|---|---|---|
| `PROSPECT` | Organization has registered, previewing ERP | → `TRIAL` (invite accepted), → `CLOSED` (no action) | None (self-service) |
| `TRIAL` | 30-day trial period active | → `ACTIVE` (subscription paid), → `CLOSED` (trial expired) | Send trial extension offer |
| `ACTIVE` | Full subscription active | → `CANCELLED` (customer request), → `SUSPENDED` (payment failed) | Suspend/restore after payment |
| `CANCELLED` | Subscription cancelled by customer | → `ARCHIVED` (after 90 days), data read-only | Remove billing, preserve data |
| `SUSPENDED` | Payment failed, 7-day grace period | → `ACTIVE` (payment recovered), → `CLOSED` (grace period expired) | Manual reinstatement or auto-close |
| `ARCHIVED` | Historical retention, read-only | → `CLOSED` (after retention period, e.g. 7 years) | None (retention policy) |

### 3.3 Tenant Metadata (Central Control DB)
- Stored in central SaaS Control Database (not per-tenant)
- Records: customer registry, tenant registry, subscription management, module entitlements, connection strings
- Never exposed to any tenant's application instance
- Tenant identifier validated server-side; client-provided tenant ID never trusted

## 4. Authentication, Authorization and Entitlement Flows

### 4.1 Authentication Architecture
- **Frontend:** Next.js 16 with AuthContext managing session
- **Providers:** Local password (bcrypt), OAuth2/OIDC (Google, Microsoft) — to be decided
- **Session Management:** JWT access tokens (short-lived) + refresh tokens (http-only cookies)
- **Super Admin Distinction:** Separate login flow; elevated session marked `is_super_admin`; all Super Admin actions audited and time-limited

### 4.2 Authorization Model
```
Permission Levels:
- CUSTOMER: View own portal, own subscribed modules, update profile
- SUPER_ADMIN: All customer actions + tenant management + module administration + audit access
- INTERNAL_STAFF: Role-based, scoped to supported industries (Manufacturing, Education, Retail, etc.)

Authorization Flow:
1. User authenticates → JWT issued with role claim(s)
2. BFF validates JWT + tenant context
3. Entitlement Service checks: customer_id → module entitlements → allowed operations
4. Tryton access controlled via: tenant DB + RLS policies + user role within that DB
5. Super Admin elevation: separate MFA + audit log entry + 30-minute timeout
```

### 4.3 Entitlement Flow (Customer-Facing)
```
Customer Portal → BFF Entitlement Service → Tryton Tenant DB → Module Availability

Steps:
1. Customer logs in → BFF resolves tenant_id from JWT
2. BFF queries entitlements: SELECT module FROM customer_modules WHERE customer_id = $1 AND status = 'ACTIVE'
3. Response includes: enabled modules, expiry date, upgrade options
4. Frontend renders: only subscribed modules visible in UI
5. Attempted access to non-subscribed module → 403 Fail-Closed
```

## 5. Subscription and Billing Lifecycle

### 5.1 Subscription Types
| Type | Billing Cycle | Features | Upgrade/Downgrade |
|---|---|---|---|
| `BASIC` | Monthly | Core modules only (1 industry) | → PRO monthly, → PRO yearly |
| `PRO` | Monthly/Yearly | All industry modules, advanced features | → PRO yearly (discount), → BASIC (downgrade at cycle end) |
| `ENTERPRISE` | Yearly only | All modules + dedicated Super Admin + SLA | Negotiated only |

### 5.2 Subscription Lifecycle States
```
INITIAL → ACTIVE → (CANCELLED | SUSPENDED | EXPIRED)
     ↓                ↓
  CANCELLED → ARCHIVED   SUSPENDED → ACTIVE (recovered)
```

### 5.3 Billing Operations (Design Only — Not Implemented)
- **Monthly:** Automatic renewal on credit card / bank transfer
- **Yearly:** Automatic renewal + 10% discount vs monthly aggregated
- **Add Module Mid-Cycle:** Prorated charge, new module activated immediately, next bill reflects change
- **Remove Module Mid-Cycle:** Module disabled at cycle end; no refund for current period
- **Payment Failure:** 7-day grace period → SUSPENDED → CLOSED if unpaid

**Unresolved (OPEN):** Payment gateway selection, proration algorithm, currency conversion (BDT/USD), tax calculation (BD VAT), receipt generation.

## 6. CMS Content and Publishing Architecture

### 6.1 CMS Roles (Tenant-Aware)
| Role | Permissions | Scope |
|---|---|---|
| `SUPER_ADMIN` | Create/Edit/Delete all content across all tenants | Central control DB only |
| `TENANT_ADMIN` | Create/Edit/Delete content for own tenant only | Per-tenant boundary |
| `CONTENT_EDITOR` | Edit content within approved workflow | Per-tenant, subject to approval |
| `VIEWER` | Read content, no editing rights | Public-facing content only |

### 6.2 Content Model
```
type ContentFile {
  id: ID!
  tenant_id: ID!
  title: String!
  slug: String! (unique per tenant)
  body: RichText! (block-based, Tailwind-styled)
  excerpt: String
  status: ContentStatus! (DRAFT | REVIEW | PUBLISHED | ARCHIVED)
  published_at: Timestamp
  author_id: ID!
  version: Int! (optimistic locking)
  tags: [Tag!]!
  locale: Locale! (en-US, bn-BD)
  metadata: ContentMeta!
}

enum ContentStatus { DRAFT, REVIEW, PUBLISHED, ARCHIVED }

type Tag {
  id: ID!
  name: String!
  locale: Locale!
}

type ContentMeta {
  read_time_minutes: Int
  seo_title: String
  seo_description: String
  featured_image: ImageRef
  parent_content: ID (for child pages)
}
```

### 6.3 Publishing Workflow
```
DRAFT → (TENANT_ADMIN REVIEW) → REVIEW → (SUPER_ADMIN APPROVE) → PUBLISHED
     ↑                                                    |
     |--------------------------------------------------|
     (TENANT_ADMIN CANCEL / SAVE AS DRAFT)
```

**Steps:**
1. Content created in DRAFT status by TENANT_ADMIN
2. Optional internal review; can revert to DRAFT at any time
3. SUPER_ADMIN approves → status → PUBLISHED, `published_at` set to now
4. Published content rendered on frontend via CMS API, localized per `locale` field
5. Versioning: each edit creates new version; previous versions retained for rollback
6. Archival: after 2 years, content moved to ARCHIVED; retained per data retention policy

**Unresolved (OPEN):** Workflow strictness (mandatory SUPER_ADMIN approve vs TENANT_ADMIN self-publish), version retention period, SEO field requirements, image optimization policy.

## 7. Customer Portal and Frontend UX Specification

### 7.1 Page Hierarchy (Next.js 16 Routes)
```
/
  ├─ /portal/login (AuthContext-managed)
  ├─ /portal/register (Self-registration)
  ├─ /portal (Dashboard/Home)
  │  ├─ ModulesGrid (Customer's subscribed modules)
  │  ├─ ServicesPreview (Browse available modules)
  │  └─ MyRequests (Custom Solutions tile flow)
  ├─ /portal/quotations (Request a Solution flow)
  ├─ /portal/in-progress (In Progress requests)
  ├─ /portal/completed (Completed requests)
  ├─ /portal/settings (Subscription management)
  │  ├─ Change Plan (Monthly ↔ Yearly)
  │  ├─ Add Module (Mid-cycle add)
  │  ├─ Remove Module (At cycle end)
  │  └─ Billing History
  ├─ /portal/localization (Language selector: en-US / bn-BD)
  └─ /portal/currency (Currency selector: BDT / USD)
```

### 7.2 User Journeys

**Journey 1: Customer Onboards**
1. Register → set language (en-US/bn-BD) and currency (BDT/USD)
2. Preview available services/modules (ServicesPreview page)
3. Select subscription plan (Basic/Pro/Enterprise, monthly/yearly)
4. Enter payment info (design only — payment gateway not configured)
5. Receive activation email; tenant DB created; modules installed
6. Dashboard appears with only subscribed modules visible

**Journey 2: Customer Adds Module Mid-Cycle**
1. Navigate to Settings → Add Module
2. Select module from available list (entitlement-check against customer DB)
3. Prorated charge calculated (design note: algorithm not implemented)
4. Module becomes immediately available in UI
5. Next billing cycle reflects new module in subscription total

**Journey 3: Super Admin Support Access (Hidden from Customers)**
1. Super Admin logs in (separate flow, hidden navigation)
2. Elevate session (MFA + audit log entry)
3. Access tenant management UI (not visible to ordinary customers)
4. Perform supported actions (module install, user management, audit view)
5. Session auto-expires after 30 minutes; all actions logged

### 7.3 User Interface Conventions (Preserve Existing)
- **AppShell:** Preserved — left rail navigation (hidden for customers, visible for Super Admin)
- **PublicShell:** Preserved — public-facing pages without authentication
- **Sidebar:** Customer-facing sidebar hides internal terminology (e.g., "Tryton modules" → "ERP Features")
- **Topbar:** Language/currency selector, user profile, notifications
- **AuthContext:** Preserved — manages login/logout, role detection, tenant context
- **ThemeProvider:** Preserved — customer-facing color scheme, not internal developer terms
- **LocaleProvider:** Preserved — en-US and bn-BD localization; no internal config keys exposed

**Terminology Mapping (Hide Internal from Customer):**
| Internal Term | Customer-Facing Label |
|---|---|
| `tryton_module` | `ERP Feature` |
| `module_activation` | `Add Module` |
| `tenant_database` | `Your ERP Instance` |
| `super_admin` | `System Administrator` (visible only to elevated sessions) |
| `bff_api` | `Erasyntech Portal API` |

## 8. Security and Audit Requirements

### 8.1 Data Isolation
- **Database-Level:** Each tenant has isolated PostgreSQL database; no cross-tenant data exposure via SQL
- **Row-Level Security:** RLS policies on all shared tables (`res_partner`, `ir_attachment`, etc.) enforce `tenant_id` filter
- **Application-Level:** BFF entitlement checks before any cross-tenant data access attempt
- **Super Admin Access:** Audited, time-limited, elevation required; no direct DB query access from UI

### 8.2 Audit Logging (Mandatory)
**Logged Events (all immutable, append-only):**
- User login/logout (timestamp, IP, user agent, success/failure)
- Tenant switch (who switched, from-to, timestamp)
- Module install/remove (who, when, target tenant)
- Subscription change (plan, cycle, before/after state)
- Content publish/Unpublish (who, what content, previous state)
- Super Admin elevation (who, when, elevation ID, automatic expiry)
- Failed access attempts (requested resource, user ID, IP, timestamp)

**Storage:** Central audit database, separate from tenant databases; retention per regulatory requirement (minimum 7 years for financial/administrative, minimum 30 days for operational).

**Unresolved (OPEN):** Exact retention period, encryption-at-rest for audit logs, immutable storage technology (WORM vs append-only DB), log aggregation platform.

### 8.3 Failure Cases and Recovery
| Failure Scenario | Detection | Recovery |
|---|---|---|
| Payment declined → Grace period | BFF webhook / cron job | 7-day SUSPENDED state → auto-close or manual reinstatement |
| Super Admin session expiry | Session timeout middleware | Re-elevate requires fresh MFA + audit entry |
| Tenant DB connection lost | PG connection pool health check | Automatic reconnection; if persistent → support ticket queue |
| Content publish conflict (two versions) | Optimistic locking version mismatch | Rollback to previous version; UI prompt to resolve |
| RLS policy misconfiguration | Automated policy audit job | Alert → DBA review → policy recreation from last known-good state |
| Payment gateway unreachable | Webhook timeout | Fallback to manual invoice generation; mark order PENDING_PAYMENT |

## 9. Data Retention and Observability

### 9.1 Data Retention Policy
| Data Type | Retention Period | Storage | Disposal |
|---|---|---|---|
| Transactional records (invoices, payments) | 7 years | Per-tenant DB | Secure wipe (pg_dump + shred) |
| Audit logs | 7 years (minimum) | Central audit DB | Cryptographic erasure |
| Session data | 30 days | Redis / memory | TTL expiration |
| Content versions | 2 years active + 5 years archived | Per-tenant DB | Move to cold storage then delete |
| Error logs / observability | 90 days | Central observability DB | Automated purge |
| Audit recordings (Super Admin sessions) | 7 years | Central audit DB | Cryptographic erasure |

### 9.2 Observability Requirements
- **Metrics:** Prometheus-style counters for: active tenants, subscription conversions, module activations, authentication failures, RLS policy violations
- **Tracing:** OpenTelemetry traces for: BFF → Tryton requests, tenant DB queries, Super Admin elevation flows
- **Logging:** Structured JSON logs (structured structure: timestamp, level, tenant_id, user_id, event, payload_hash) — no PII in plain text, masking enabled
- **Alerting:** SLA breaches (downtime > 5 min), subscription payment failures > 3 in 24h, RLS policy violations, Super Admin elevation count > 5/day per tenant

**Unresolved (OPEN):** Observability platform (Datadog vs Prometheus+Grafana), metric naming conventions, alert severity thresholds, third-party SaaS observability subscription.

## 10. Risks, Assumptions and Unresolved Project Owner Decisions

| ID | Risk / Assumption / Decision | Status | Owner Action Required |
|---|---|---|---|
| R-01 | Super Admin elevation without customer notification creates compliance gap | OPEN | Define notification requirement + audit transparency |
| R-02 | Tenant DB isolation — RLS misconfiguration could leak data across tenants | OPEN | Pre-deployment RLS policy audit; automated regression test |
| R-03 | Payment gateway selection affects billing compliance (BDT/USD, VAT) | OPEN | Select gateway (Stripe/PayPal/manual) and document compliance |
| R-03 | CMS workflow strictness impacts content creation velocity | OPEN | Decide: mandatory SUPER_ADMIN approve vs TENANT_ADMIN self-publish |
| R-04 | Module add/remove mid-cycle proration complexity | OPEN | Document algorithm or restrict to cycle boundaries only |
| R-05 | Super Admin navigation hidden from customers — edge case: support requests | OPEN | Design support request flow that doesn't require customer DB access visibility |
| R-06 | Next.js 16 + Tailwind CSS 4 compatibility — alpha/beta status | OPEN | Verify production readiness before committing to frontend stack |
| R-07 | Bengali (bn-BD) localization quality — right-to-left + locale-specific formatting | OPEN | Engage Bengali language reviewer; ensure date/currency formatting correct |
| R-08 | Super Admin session timeout vs active transaction risk | OPEN | Define maximum elevation duration; emergency revocation procedure |
| R-09 | Database-per-tenant at scale — 1000+ tenants on single PG 18.6 instance | OPEN | Perform capacity testing; connection pool sizing; connection routing logic |
| R-10 | Third-party dependencies (pip packages, npm) not yet vetted for Python 3.11 / Node 16 | OPEN | Conduct dependency audit; pin versions; document upgrade path |

## 11. Implementation Dependencies and Separate Approval Gates

| Gate | Dependency | Required Authorization | Notes |
|---|---|---|---|
| G-01 | Super Admin access mechanism + audit logging | Project Owner sign-off | Must not grant unrestricted DB access; all actions audited + time-limited |
| G-02 | Payment gateway selection + billing engine | Project Owner sign-off | Currency (BDT/USD), tax (BD VAT), proration, receipt generation |
| G-03 | CMS content workflow strictness | Project Owner sign-off | Mandatory SUPER_ADMIN approve vs TENANT_ADMIN self-publish |
| G-04 | Module activation deferred installation model | Project Owner sign-off | Immediate vs cycle-bound activation; tenant DB provisioning trigger |
| G-05 | Frontend framework compatibility (Next.js 16, Tailwind CSS 4) | Project Owner sign-off | Production readiness verification; migration path from current stack |
| G-05 | Super Admin navigation hidden from ordinary users + support flow | Project Owner sign-off | Design support request flow; ensure no customer data exposure |
| G-06 | Bengali localization (bn-BD) quality and formatting | Project Owner sign-off | Language reviewer engagement; format verification (date, currency, numbers) |
| G-07 | Data retention period and immutability mechanism | Project Owner sign-off | Minimum 7 years audit logs; encryption requirements; disposal procedure |
| G-08 | Super Admin session timeout duration + emergency revocation | Project Owner sign-off | Maximum elevation time; audit logging of all elevation events |

**All gates are DESIGN ONLY — no implementation may begin until each gate has a recorded Project Owner approval decision. This design package remains open for review and revision until all OPEN decisions are resolved and recorded.**

## 12. Design Sign-Off

This document represents the Phase 8 SaaS Architecture Design only. It does not authorize any implementation, infrastructure change, or deployment.

**Prepared by:** Terminal 2 Audit Agent  
**Date:** 2026-12-11  
**Review Cycle:** Open — awaiting Project Owner decisions on all OPEN items (R-01 through R-10, G-01 through G-08)  
**Next Review:** After Owner decisions recorded on all unresolved items  
**Implementation Status:** NOT AUTHORIZED — Phase 8 implementation must not begin until all design decisions are approved and separate implementation authorization granted.  

--- 

*End of PHASE-8-SAAS-ARCHITECTURE-DESIGN.md*