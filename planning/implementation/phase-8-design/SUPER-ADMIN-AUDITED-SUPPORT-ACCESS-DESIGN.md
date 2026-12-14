# Super Admin Audited Support Access Design

**Status:** DESIGN ONLY — No implementation, no database schema creation, no real tenant provisioning, no configuration changes, no API deployment.
**Phase 8 Implementation:** NOT AUTHORIZED.
**Design Date:** 2026-12-11

## 1. Super Admin Access Philosophy

### 1.1 Core Principles
- **Audited Every Action:** Every Super Admin action must be logged to an immutable audit database with `elevation_id`, `actor`, `action`, `target`, `timestamp`, and `outcome`.
- **Time-Limited Elevation:** Super Admin sessions automatically expire; no persistent elevated privileges.
- **Hidden from Customers:** Super Admin navigation and capabilities are completely hidden from ordinary customer-facing UI.
- **Minimum Privilege:** Super Admin access is scoped to the minimum required for support; no unrestricted DB query access from the UI.
- **Single Sign-On (SSO) Integration:** Super Admin uses same identity provider as customers, but with separate MFA and elevated role.

### 1.2 Unresolved (OPEN): G-21 — Super Admin Access Scope
- Define exact scope: which operations require elevation; which are always available to Super Admin; which are customer-self-service only
- Decision required before support access implementation

## 2. Super Admin Elevation Flow

### 2.1 Login Flow (Separate from Customer)
1. Super Admin navigates to `/admin/login` (URL not visible in customer portal; internal staff only)
2. Standard authentication against staff identity provider (same IdP as customers, but separate user database)
3. MFA challenge (TOTP or hardware token — to be decided; **Unresolved (OPEN): G-22 — MFA method for Super Admin**)
4. Successful authentication: JWT issued with claims:
   - `sub`: Super Admin user ID
   - `role`: `super_admin`
   - `is_super_admin`: `true`
   - `elevation_id`: unique UUID (v4); generated at login
   - `elevated_at`: server timestamp (when elevation started)
   - `exp`: standard JWT expiration (short: 30 minutes default)
5. BFF middleware validates JWT on every request; `is_super_admin` flag controls UI rendering

### 2.2 Session Elevation (Auto-Expire)
- **Default Timeout:** 30 minutes from `elevated_at` (configurable per G-23 gate)
- **Activity Reset:** Interactions reset the timeout timer (heartbeat via invisible AJAX call)
- **Manual Revocation:** Super Admin can click "Revoke Session" in the UI; immediate invalidation; audit log entry
- **Concurrent Sessions:** Maximum 1 active elevated session per Super Admin user (enforced by JWT `elevation_id` store in Redis with TTL)

**Security:** If a Super Admin walks away from their workstation, the 30-minute auto-expire protects against unauthorized access. Emergency revocation available.

### 2.3 All Actions Audited (Mandatory)
Every Super Admin action generates an audit log entry with this schema:
```typescript
interface SuperAdminAuditLog {
  id: string; // UUID; auto-generated; append-only; never overwritten
  elevation_id: string; // links to the elevation session
  actor: string; // Super Admin user ID
  action: string; // e.g., "module_activate", "tenant_switch", "user_add", "subscription_change"
  target_tenant_id: string; // which tenant the action targeted (internal; not shown to customer)
  outcome: "success" | "failure" | "partial";
  details: string; // free-form description (no PII; masked if present)
  timestamp: Date; // immutable; server-side; cannot be modified post-creation
  ip_address: string; // masked (e.g., "203.0.113.XXX"); logged for security monitoring
  user_agent: string; // for anomaly detection
}
```

**Audit Storage:** Central audit database, append-only; never overwritten; retention 7 years (statutory); cryptographic erasure at disposal; indexed by `elevation_id` and `timestamp` for query performance.

### 2.4 Audit Log Access (Super Admin Themselves)
- Super Admin can view their own audit history via `/admin/audit-history` (read-only)
- Filter by: date range, `elevation_id`, `action`, `outcome`, `target_tenant_id`
- Export capability: CSV/JSON download (audit itself logged; export action recorded)
- **No** ability to delete or modify audit entries (append-only by design)
- **Unresolved (OPEN):** G-23 — Retention period for audit viewer (7 years minimum vs configurable)

## 3. Super Admin Navigation (Hidden from Customers)

### 3.1 Conditional Rendering via AuthContext
```tsx
// Simplified: inside Sidebar component
{is_super_admin && (
  <nav className="super-admin-nav">
    <Link href="/admin/tenants">Tenant Management</Link>
    <Link href="/admin/modules">Module Administration</Link>
    <Link href="/admin/audit">Audit Log Viewer</Link>
    <Link href="/admin/support">Support Tools</Link>
  </nav>
)}
```

- **Customer Mode (`is_super_admin = false`):** Super Admin nav completely hidden; Sidebar contains only customer-facing items (Dashboard, Services, MyRequests, Settings, Logout)
- **Super Admin Mode (`is_super_admin = true`):** Full navigation visible; all admin links functional
- **Topbar:** User profile dropdown shows "Elevated — Super Admin" when session elevated; otherwise normal "Logout"

**Unresolved (OPEN): G-21 — Super Admin navigation item text** (internal terminology hiding: "Tenant Management" vs "Manage Customers"; design preserved existing convention from earlier docs).

### 3.2 Tenant Switching (Super Admin)
- Super Admin can switch between any tenant's UI view (read-only preview)
- Switch via: `/admin/tenants/{tenant_id}/preview` (renders customer portal for that tenant)
- All actions in preview mode are logged with `target_tenant_id = {tenant_id}`
- **No** modifications allowed in preview mode (read-only); any attempt → 403 + audit entry
- **Purpose:** Support verification — "Does the customer see this correctly?"

## 4. Support Tools (Super Admin)

### 4.1 Module Management
- **List Installed Modules:** Per-tenant view; toggle ACTIVE/INACTIVE; audit logged
- **Module Install:** Select module from available list (entitlement check: customer must have subscription right) → install in tenant DB → CCD entitlements updated → audit logged
- **Module Remove:** Select module → remove from tenant DB → CCD entitlements updated → audit logged → module hidden from customer UI immediately (or at cycle end, per G-04 gate)

### 4.2 User Management (Per-Tenant)
- **List Users:** Per-tenant; roles: `customer_user`, `tenant_admin`; never show internal Tryton user IDs; display names only
- **Add User:** Invite email → send invitation (email template; branded, no internal terminology) → new user sets password → role assignment → audit logged
- **Remove User:** Revoke access → audit logged; user retains read-only data access until session expires

### 4.3 Subscription Management
- **Change Plan:** Super Admin can change customer's plan (tier + cycle) → CCD updated → next invoice reflects change → audit logged
- **Suspend/Resume:** Super Admin can suspend customer subscription (payment failed scenario) → status → SUSPENDED → audit logged → customer notified via email
- **Extend Trial:** Super Admin can extend TRIAL state by 30 days → CCD updated → audit logged → customer notified

### 4.4 Audit Log Viewer
- **Filter Options:** Date range, `elevation_id`, `action`, `outcome`, `target_tenant_id`, `ip_address` (masked)
- **Search:** Free-text search across `action` and `details` fields (masked PII)
- **Export:** CSV/JSON download (export action itself logged to audit)
- **Visualizations:** Charts: audit events per day, per action type, per Super Admin; anomaly detection (elevated actions outside business hours)

**Unresolved (OPEN):** G-24 — Anomaly detection thresholds (what constitutes "suspicious" Super Admin activity); alerting configuration.

## 5. Super Admin Session Management

### 5.1 Elevation Lifecycle
```
Login (MFA) → Session Elevated (elevation_id generated, elevated_at timestamp) → 
  │
  ├─── Auto-Expire (30 min default, configurable per G-23) ──▶ Session reverted
  │
  ├─── Manual Revoke (Super Admin clicks "Revoke") ──▶ Session immediately invalidated
  │
  └─── Activity Reset (heartbeat every 2 min resets timeout) ──▶ Extended elevation
```

### 5.2 Concurrent Session Control
- **Max 1 Active Session:** Per Super Admin user; attempt to elevate while already elevated → new elevation invalidates previous; `elevation_id` rotated
- **Session Store:** Redis (in-memory, TTL-matched to timeout); key: `super_admin:elevation:{user_id}`; value: `elevation_id;expires_at`
- **Redis Failure Degrade:** If Redis unavailable, fallback to JWT `exp` claim only; less precise but functional; alert ops team

### 5.2 Unresolved (OPEN): G-23 — Elevation Timeout Duration
- Default 30 minutes vs 15 minutes vs 45 minutes
- Activity reset: enable vs disable (privacy vs security trade-off)
- Business hours vs 24/7 support consideration

## 6. Failure Cases and Recovery

| Failure Scenario | Detection | Recovery |
|---|---|---|
| Super Admin session expires mid-action | API response 401 + JWT `exp` check | Re-authenticate (MFA); re-elevate session; resume action; audit logged |
| Elevation auto-expire during critical support | Heartbeat missed (network issue) | Manual revocation + re-elevate; support ticket; document in incident report |
| Super Admin accidentally modifies customer data during elevated session | All actions audited + immutable log | Document in incident report; remediation via Super Admin rollback (if within same session); compliance review |
| Super Admin forgets to revoke session (walks away) | 30-min auto-expire (default) | Automatic session termination; no manual intervention required; audit entry: "Session auto-expired due to inactivity" |
| Redis session store unavailable | Health check + fallback to JWT `exp` | Operations alert; degraded precision (rely on JWT expiration only); re-elevate session when Redis restored |
| Cross-tenant action without proper target_tenant_id | BFF validation + audit log check | 403 Forbidden + audit entry: "Cross-tenant action blocked; missing target_tenant_id"; log anomaly |
| Audit log viewer performance degradation (large date range) | Performance monitoring + query timing | Pagination; date range narrowing; ops alert; consider read-replica for audit DB |

**Unresolved (OPEN):** G-21 (Super Admin access scope), G-22 (MFA method), G-23 (elevation timeout), G-24 (audit anomaly detection).

## 6. Design Sign-Off

This document represents the Super Admin Audited Support Access Design for Phase 8 only. It does not authorize any Super Admin implementation, database schema creation, support tool deployment, audit logging configuration, or access provisioning.

**Prepared by:** Terminal 2 Audit Agent  
**Date:** 2026-12-11  
**Review Cycle:** Open — awaiting Project Owner decisions on all OPEN items (G-21 Super Admin access scope, G-22 MFA method, G-23 elevation timeout duration, G-24 audit anomaly detection thresholds)  
**Next Review:** After Owner decisions recorded on all unresolved items  
**Implementation Status:** NOT AUTHORIZED — Phase 8 implementation must not begin until all design decisions are approved and separate implementation authorization granted.  

--- 

*End of SUPER-ADMIN-AUDITED-SUPPORT-ACCESS-DESIGN.md*