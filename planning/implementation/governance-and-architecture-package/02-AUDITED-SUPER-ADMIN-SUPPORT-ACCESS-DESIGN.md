# Document 02 — Audited Super Admin Support Access Design

**Date:** 2026-12-05  
**Status:** **`DESIGN SPECIFICATION — NOT IMPLEMENTED`**  
**Owner Selection:** Audited, controlled Super Admin support access  
**Dependencies:** `PlatformOperatorPrincipal` (`platform/erasyntech_control/resolution.py`), `OQ-013` TOTP MFA (`bff/erasyntech_bff/mfa.py`), `OQ-015` 7-year audit retention (`platform/erasyntech_control/retention.py`).

---

## 1. Security Principles

1. **Zero Standing Access**: Super Admin operators have **no** standing login or query access to any customer tenant database.
2. **Just-in-Time (JIT) & Time-Bound**: Every support session requires an active grant with a hard TTL (default `30 minutes`, max `4 hours`) and automatic revocation.
3. **Default Read-Only**: Support grants default to read-only inspection (`support:read`). Write/remediation access (`support:write`) requires separate dual-approval.
4. **Customer Consent First**: Standard support requires explicit customer Tenant Admin approval tied to a support ticket.

---

## 2. Support Access Lifecycle

```mermaid
flowchart LR
    T["1. Support Ticket Created"] --> R["2. Operator Requests JIT Grant"]
    R --> C{"3. Customer Consent?"}
    C -- "Standard" --> A["Tenant Admin Approves (Ticket + Scope + TTL)"]
    C -- "Break-Glass Emergency" --> BG["Dual Platform-Owner Approval + Mandatory Post-Incident Review"]
    A --> MFA["4. Operator MFA + Ephemeral Support Session"]
    BG --> MFA
    MFA --> ACT["5. Audited Tenant Session (Read-Only Default)"]
    ACT --> EXP["6. Auto-Expiry / Manual Revocation"]
```

---

## 3. Detailed Controls

### 3.1 Support Request & Ticket Reference
- Every support grant must bind to a non-empty `ticket_reference` (e.g., `SUP-2026-XXXX`) and a concise `justification` (min 20 chars).
- Requests without a valid ticket reference are rejected fail-closed.

### 3.2 Customer Consent & Approval
- **Standard Support**: Tenant Admin in the target customer organization must explicitly approve the grant request (via Customer Portal -> Security/Support Approvals) specifying allowed scope (`read_only` vs `read_write`) and duration.
- Customer can revoke an active support grant at any time with immediate session termination.

### 3.3 Actor Identity & MFA Requirements
- Operator must authenticate as `PlatformOperatorPrincipal` (`TG-02`) with verified TOTP MFA (`OQ-013`) within the last 15 minutes (step-up MFA check at grant activation).
- Shared/generic operator accounts are prohibited.

### 3.4 Tenant-Specific Access Scope & Default Read-Only
- Grants are scoped to a **single `tenant_id`** and optional `company_id`. Cross-tenant pivoting within a support session is forbidden.
- **Default**: `support:read` only (allows viewing diagnostics, logs, and read-only Tryton records via BFF; blocks all `POST`/`PUT`/`PATCH`/`DELETE` mutations and blocks secret retrieval).

### 3.5 Write Access & Break-Glass Emergency Restrictions
- **Write Access (`support:write`)**: Requires (a) explicit Customer Tenant Admin write-consent AND (b) second-operator (`PlatformOperatorPrincipal`) peer approval.
- **Break-Glass Emergency Access**: Allowed only when customer is unreachable during a P1 outage/security incident; requires **two** senior platform operators (`dual-control`), hard `60-minute` max TTL, immediate automated notification to Customer Primary Contact, and mandatory post-incident audit review within 24 hours.
- **Prohibited**: Support access never exposes raw `SecretStore` passwords, SCRAM verifiers, or MFA TOTP secrets.

### 3.6 Session Isolation & Credential Handling
- Support sessions execute via a dedicated ephemeral `SupportSession` token (separate from normal tenant user sessions), stored in the shared BFF session store with `is_support_session = true`, `support_grant_id`, and `expires_at`.
- Database routing uses `TenantResolver` (`ADR-002`); operator never supplies raw DB names or DSNs.

### 3.7 Immutable / Append-Only Audit Events & Retention (`OQ-015`)
- All events (`grant_requested`, `grant_approved`, `grant_denied`, `session_started`, `endpoint_accessed`, `mutation_executed`, `grant_revoked`, `session_expired`) are written to an **append-only** audit table (`UPDATE`/`DELETE` revoked at DB role level).
- Subject to `OQ-015` **7-year (2555-day)** audit retention policy with legal-hold support.

---

## 4. Abuse Scenarios & Required Security Tests

| Abuse Scenario | Control | Required Test |
|---|---|---|
| Operator accesses tenant without active grant | BFF rejects with `403` | `test_support_access_denied_without_grant` |
| Operator pivots from Tenant A to Tenant B | Grant bound to single `tenant_id` | `test_support_session_blocks_cross_tenant_switch` |
| Read-only support session attempts `POST`/`DELETE` | Middleware blocks mutations (`403`) | `test_support_readonly_blocks_mutations` |
| Expired grant or revoked by customer | Immediate session invalidation (`401`/`403`) | `test_support_grant_auto_expiry_and_customer_revoke` |
| Operator attempts to delete/modify audit rows | DB role lacks `UPDATE`/`DELETE` | `test_support_audit_log_append_only` |
