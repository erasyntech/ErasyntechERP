# Multi-Tenant Database and Tenant Lifecycle Design

**Status:** DESIGN ONLY — No implementation, no database schema creation, no tenant provisioning.
**Phase 8 Implementation:** NOT AUTHORIZED.
**Design Date:** 2026-12-11

## 1. Database Isolation Architecture

### 1.1 Per-Tenant Database (Approved Baseline)
- **Model:** Each customer organization receives an isolated PostgreSQL 18.6 database
- **Naming Convention:** `erasyntech_<customer_hash>` where `<customer_hash>` is a 8-character alphanumeric derived from customer CNPJ/REG number hash
- **Schema Sharing:** Core Tryton 8.0 LTS schema shared across all tenants; customizations stored per-tenant as delta entries
- **Secondary Isolation:** Row-level security (RLS) policies on all tenant-adjacent tables enforce `tenant_id` boundary

### 1.2 Central Control Database (CCD)
- **Location:** Separate PostgreSQL instance; not co-located with tenant databases
- **Purpose:** Customer registry, tenant registry, subscription management, module entitlements, connection string registry
- **Access Pattern:** Read-only for tenant application instances; write access strictly limited to Super Admin elevation flows
- **Never Exposes:** Connection strings, schema details, or tenant identifiers to customer-facing applications
- **Tenant Identifier Validation:** Server-side only; client-provided tenant ID never trusted; must match JWT-derived tenant context

### 1.3 Database Connection Routing
```
Customer Portal Request
    → BFF validates JWT → extracts tenant_id
    → Looks up connection string in CCD (read-only)
    → Establishes PG connection via connection pool (pgbouncer-friendly)
    → All queries auto-filtered by tenant_id via RLS or application-level prefix
    → Response validated for tenant boundary before return
```

## 2. Tenant Lifecycle States and Transitions

### 2.1 Lifecycle State Diagram

```mermaid
stateDiagram-v2
    [*] --> PROSPECT
    PROSPECT --> TRIAL : Register & accept invite
    PROSPECT --> CLOSED : No action within 14 days
    TRIAL --> ACTIVE : Subscription paid before day 30
    TRIAL --> CLOSED : Trial expires (day 30+)
    ACTIVE --> CANCELLED : Customer requests cancellation
    ACTIVE --> SUSPENDED : Payment failed (day 1)
    CANCELLED --> ARCHIVED : 90 days after cancellation
    SUSPENDED --> ACTIVE : Payment recovered within 7 days
    SUSPENDED --> CLOSED : Grace period expired (day 7+)
    ARCHIVED --> CLOSED : After 7-year retention period
    
    state PROSPECT {
        [*] --> registered
        note right of PROSPECT : Organization registers,
            gets preview access to demo instance
    }
    
    state SUSPENDED {
        note right of SUSPENDED : 7-day grace period after
            payment failure; read-write access preserved
    }
    
    state ARCHIVED {
        note right of ARCHIVED : Read-only; data preserved
            per retention policy; no new transactions
    }
```

### 2.2 State Transition Rules

| From → To | Trigger | Super Admin Required | Auto-Transition After |
|---|---|---|---|
| PROSPECT → TRIAL | Registration with invite email | No | None (manual) |
| PROSPECT → CLOSED | No login within 14 days | No | Automated after 14 days |
| TRIAL → ACTIVE | Payment confirmation webhook | No | None |
| TRIAL → CLOSED | Day 30 elapsed, no payment | No | Automated |
| ACTIVE → CANCELLED | Customer submits cancellation form | No (customer-initiated) | Immediate; access preserved until cycle end |
| ACTIVE → SUSPENDED | Payment decline webhook (day 1) | No | Automatic after 24h no payment action |
| SUSPENDED → ACTIVE | Payment recovery webhook (day 7) | No | Automatic after payment confirmed |
| SUSPENDED → CLOSED | Day 7 elapsed, no recovery | No | Automated; data preserved in read-only mode |
| CANCELLED → ARCHIVED | 90 days after cancellation | No | Automated |
| ARCHIVED → CLOSED | 7-year retention elapsed | Yes (Super Admin) | Permanent deletion after verification |

### 2.3 Tenant Metadata (Per-Lifecycle State)
Each tenant record in CCD stores:
- `current_state`: ENUM(PROSPECT, TRIAL, ACTIVE, CANCELLED, SUSPENDED, ARCHIVED, CLOSED)
- `state_changed_at`: Timestamp (immutable, audit-logged)
- `state_changed_by`: SUPER_ADMIN_ID or CUSTOMER_ID (for cancellation)
- `trial_ends_at`: TIMESTAMP (for TRIAL state)
- `subscription_ends_at`: TIMESTAMP (for ACTIVE/CANCELLED/SUSPENDED states)
- `cancellation_at`: TIMESTAMP (for CANCELLED state)
- `archive_initiated_at`: TIMESTAMP (for ARCHIVED state)
- `data_retention_deadline`: TIMESTAMP (7 years from creation or last activity, whichever is later)

## 3. Authentication and Tenant Context

### 3.1 Login Flow (Customer)
1. Customer navigates to `/portal/login`
2. AuthContext prompts for email/password (or OAuth)
3. Credentials validated against customer's tenant DB
4. Successful login: JWT issued with claims:
   - `sub`: user identifier
   - `tenant_id`: reference to CCD tenant record
   - `role`: `customer` or `super_admin` (if elevated session)
   - `iat`, `exp`: standard JWT timestamps
5. BFF middleware validates JWT on every request
6. Tenant context injected into Tryton connection setup

### 3.2 Super Admin Elevation Flow (Hidden from Customers)
1. Super Admin logs in via separate `/admin/login` (not visible in customer portal)
2. MFA challenge (TOTP or hardware token — to be decided)
3. Session marked `is_super_admin = true` with `elevation_id` and `elevated_at` timestamp
4. All actions logged to audit database with `elevation_id` reference
5. Automatic expiry after 30 minutes (configurable) or manual revocation
6. Every Super Admin action includes: `elevation_id`, `actor`, `action`, `target_tenant_id`, `timestamp`, `outcome`

**Security:** Super Admin navigation hidden from ordinary users via `AuthContext` conditional rendering; `Sidebar` component checks `is_super_admin` before rendering admin links; `Topbar` hides admin-specific items for customer role.

## 4. Entitlement and Module Management

### 4.1 Module Entitlement Per Tenant
- **Schema:** `customer_modules` table in CCD (or per-tenant DB, denormalized)
- **Fields:** `tenant_id`, `module_name`, `activated_at`, `expires_at`, `status` (ACTIVE/EXPIRED/REVOKED), `license_key`
- **Query (BFF):** `SELECT module_name, expires_at FROM customer_modules WHERE tenant_id = $1 AND status = 'ACTIVE'`
- **Result:** Frontend renders only subscribed modules; non-subscribed modules hidden via CSS/routing

### 4.2 Module Activation Flow
```
Customer selects module → BFF entitlement check → CCD entitlements table updated →
Tryton tenant DB module installed (trytond-admin --all --activate-modules) →
Frontend reflects new module in UI (immediate or next cycle, per G-04 gate)
```

### 4.3 Add Module Mid-Cycle (Design Option)
- **Immediate Activation:** Module installed immediately; prorated charge applied to next invoice
- **Cycle-Bound Activation:** Module activated at next billing cycle boundary; no proration
- **Unresolved (OPEN):** G-04 gate decision required — immediate vs cycle-bound

### 4.4 Remove Module Mid-Cycle
- **Design Option A:** Module disabled at cycle end; no refund for current period
- **Design Option B:** Module immediately removed; pro-rated credit; next bill reflects reduction
- **Unresolved (OPEN):** G-04 gate decision required

## 5. Subscription Lifecycle Details

### 5.1 Billing Cycle Types
| Cycle Type | Renewal | Discount | Module Add | Module Remove |
|---|---|---|---|---|
| `MONTHLY` | Auto-recur monthly | None (base price) | Prorated (immediate) | Cycle-end (no refund) |
| `YEARLY` | Auto-recur yearly | 10% discount vs monthly aggregated | Prorated (immediate) | Cycle-end (no refund) |
| `YEARLY_FIRST_MONTH_DISCOUNT` | Auto-recur yearly | 50% first month only | Prorated (immediate) | Cycle-end (no refund) |

### 5.2 Subscription Change Flow
```
Customer initiates change → BFF validates → CCD subscription record updated →
Proration calculation (if applicable) → Next invoice reflects change →
Immediate effect (if mid-cycle) or cycle-end effect (if scheduled)
```

### 5.3 Change Scenarios
- **Monthly ↔ Yearly:** Customer can switch at any time; remaining value prorated; new cycle starts immediately
- **Basic ↔ PRO:** Same proration logic; module entitlements updated instantly (or at cycle bound, per G-04)
- **Add Module:** Immediate activation (immediate proration) or at next cycle (no proration)
- **Remove Module:** Immediate deactivation at cycle end; no refund for current period

## 6. Tenant Isolation and Data Boundary

### 6.1 Isolation Guarantees
- **Database-Level:** Each tenant has isolated PostgreSQL database; no shared user data across tenants
- **Application-Level:** BFF entitlement checks before any data retrieval; RLS policies as secondary boundary
- **Super Admin Boundary:** All Super Admin actions scoped to `target_tenant_id`; cross-tenant actions blocked without explicit elevation per-tenant
- **Client-Provided Tenant ID:** Never trusted; server always derives tenant_id from JWT + CCD lookup

### 6.2 Data Classification
| Data Type | Storage Location | Access Policy |
|---|---|---|
| Customer profile (name, email, address) | CCD (central) | Read: customer + super admin; write: super admin only |
| Subscription records | CCD (central) | Read: customer + super admin; write: super admin / billing system |
| Module entitlements | CCD (central) + tenant DB | Read: customer + super admin; write: super admin |
| Transactional records (invoices, payments) | Per-tenant DB | Read: customer + super admin; write: billing system only |
| Audit logs | Central audit DB | Read: super admin + compliance; write: immutable append-only |
| Content files (CMS) | Per-tenant DB + CCD metadata | Read: customer (own) + super admin; write: tenant admin + super admin |

## 7. Failure Cases and Recovery Scenarios

| Failure Scenario | Detection | Recovery |
|---|---|---|
| Tenant DB connection lost | PG pool health check + heartbeat | Automatic reconnection; if persistent → support ticket; tenant marked `OFFLINE` in CCD |
| RLS policy misconfiguration | Automated daily audit job | Alert → DBA review → policy recreation from last known-good backup; affected tenant data quarantined until fixed |
| Subscription record corruption | Checksum validation (MD5/CRC32) | Restore from last CCD backup; manual reconciliation with tenant DB invoice history |
| Super Admin elevation storm (>5/min) | Rate-limiting middleware | Automatic session termination; alert security team; require re-auth + MFA |
| Payment webhook not received | Cron job polling + webhook timeout | Manual intervention; mark order PENDING_PAYMENT; customer notified to retry |
| Module activation fails (tryton-admin) | BFF response validation + DB constraint check | Rollback CCD entitlements; log error; support ticket; manual tryton-admin re-run |
| Tenant DB quota exceeded (max connections) | PG monitoring | Scale connection pool; consider read-replica for reporting; alert DBA |

## 8. Data Retention Policy

| Data Type | Retention Period | Storage | Disposal Method |
|---|---|---|---|
| Customer profile + subscription | 7 years (statutory) | CCD + per-tenant DB | Secure wipe: pg_dump → shred; CCD delete + verify |
| Audit logs | 7 years (minimum) | Central audit DB, append-only | Cryptographic erasure (pg_basebackup --verify + disk wipe) |
| Transactional records (invoices, payments) | 7 years (statutory) | Per-tenant DB | pg_dump → shred; verify zero-residual |
| Session data (Redis/memory) | 30 days | Redis with TTL | TTL expiration + memory clear |
| Content versions | 2 years active + 5 years archived | Per-tenant DB | Move to cold storage (separate bucket) → delete after 7 years |
| Error logs / observability data | 90 days | Central observability DB | Automated purge (SQL DELETE + VACUUM) |
| Super Admin elevation recordings | 7 years | Central audit DB | Cryptographic erasure; never overwritten (append-only) |

## 9. Observability Requirements

### 9.1 Metrics (Prometheus-Format)
- `erasyntech_tenant_active` ( gauge): count of ACTIVE tenants
- `erasyntech_tenant_trial` ( gauge): count of TRIAL tenants
- `erasyntech_tenant_suspended` ( gauge): count of SUSPENDED tenants
- `erasyntech_subscription_monthly_active` ( gauge): count of monthly subscriptions active
- `erasyntech_subscription_yearly_active` ( gauge): count of yearly subscriptions active
- `erasyntech_module_activated_total` ( counter): total module activations (cumulative)
- `erasyntech_auth_login_success_total` ( counter): login successes by tenant + method
- `erasyntech_auth_login_failure_total` ( counter): login failures by tenant + reason
- `erasyntech_audit_log_event_total` ( counter): audit events total (cumulative)
- `erasyntech_super_admin_elevation_active` ( gauge): count of currently elevated super admin sessions

### 9.2 Tracing (OpenTelemetry)
- **End-to-End Traces:** BFF → Tryton → PG query flows
- **Key Trace IDs:** `tenant_id`, `elevation_id` (for Super Admin), `correlation_id` (per-request)
- **Spans:** Login, module activation, subscription change, content publish, Super Admin action

### 9.3 Logging (Structured JSON)
```json
{
  "timestamp": "2026-12-11T14:30:00Z",
  "level": "INFO",
  "tenant_id": "erasyntech_abc123def",
  "user_id": "user_789",
  "event": "login_success",
  "method": "password",
  "ip": "203.0.113.45",
  "user_agent": "Mozilla/5.0 ...",
  "masked_payload": "{...no PII..., ...}",
  "event_hash": "sha256:... (for immutability verification)"
}
```
- **No PII in plain text:** SSN, bank account, full credit card never logged unmasked
- **Masking enabled:** Credit card last 4 digits only; email hashed; IP masked to /24

**Unresolved (OPEN):** Observability platform selection (Datadog vs Prometheus+Grafana+Loki); metric naming conventions; alert severity thresholds; retention period for observability data beyond 90 days.

## 10. Risks and Assumptions

| ID | Risk | Mitigation | Status |
|---|---|---|---|
| R-01 | Tenant DB isolation breach via RLS misconfiguration | Pre-deployment RLS audit; automated regression test suite; chaos engineering test (inject bad RLS, verify data isolation) | OPEN |
| R-02 | Super Admin elevation without adequate audit | Mandatory audit logging for every elevation action; immutable append-only storage; 30-min auto-expiry; emergency revocation procedure | OPEN |
| R-03 | Payment webhook failure → incorrect subscription state | Webhook retry logic (exponential backoff + dead-letter queue); cron job polling + state reconciliation; manual override via Super Admin | OPEN |
| R-04 | Tenant DB scaling at 1000+ tenants on single PG 18.6 instance | Connection pool sizing (pgbouncer); read-replica for reporting; sharding strategy if needed (per-tenant DB on separate instance) | OPEN |
| R-05 | Bengali localization (bn-BD) formatting errors (date/currency) | Engage Bengali language reviewer; format verification before release; fallback to en-US if formatting fails | OPEN |
| R-06 | Module add/remove mid-cycle complexity (proration, entitlement sync) | Document algorithm or restrict to cycle boundaries only (G-04 gate decision required) | OPEN |
| R-07 | Customer-provided tenant ID trusted (security boundary) | Server-side derivation only; JWT + CCD lookup; never accept tenant ID from client query params | OPEN (architecture design already addresses this) |
| R-08 | Super Admin session timeout vs active transaction risk | Max elevation duration (configurable, default 30 min); emergency revocation procedure; all actions logged with elevation_id | OPEN |

## 11. Design Sign-Off

This document represents the Multi-Tenant Database and Tenant Lifecycle Design for Phase 8 only. It does not authorize any implementation, database schema creation, tenant provisioning, or deployment.

**Prepared by:** Terminal 2 Audit Agent  
**Date:** 2026-12-11  
**Review Cycle:** Open — awaiting Project Owner decisions on all OPEN items (R-01 through R-08, G-04 gate: immediate vs cycle-bound module add/remove)  
**Next Review:** After Owner decisions recorded on all unresolved items  
**Implementation Status:** NOT AUTHORIZED — Phase 8 implementation must not begin until all design decisions are approved and separate implementation authorization granted.  

--- 

*End of MULTI-TENANT-DATABASE-AND-TENANT-LIFECYCLE-DESIGN.md*