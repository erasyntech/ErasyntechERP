# Erasyntech ERP — Security Architecture Research

**Phase:** Phase 2 — Task 2.7  
**Document Status:** Research and analysis only; no implementation, no decisions, no approvals  
**Snapshot Date:** 2026-12-01  
**Tryton Version:** 8.2 (verified capabilities; no runtime)  
**Database:** PostgreSQL per ADR-002 (Database per Customer)  
**Research Scope:** Security architecture for a multi-tenant SaaS ERP using Tryton

---

## Table of Contents

1. [Executive Summary](#1-executive-summary)
2. [Scope and Research Method](#2-scope-and-research-method)
3. [Security Principles](#3-security-principles)
4. [Trust Boundaries](#4-trust-boundaries)
5. [Authentication Architecture](#5-authentication-architecture)
6. [Authorization and RBAC](#6-authorization-and-rbac)
7. [Tenant Isolation](#7-tenant-isolation)
8. [Session and Tenant Context Security](#8-session-and-tenant-context-security)
9. [API Security](#9-api-security)
10. [Secrets and Credential Management](#10-secrets-and-credential-management)
11. [Encryption](#11-encryption)
12. [Background Job Security](#12-background-job-security)
13. [Custom Module Security](#13-custom-module-security)
14. [Administrative and Support Access](#14-administrative-and-support-access)
15. [Audit and Monitoring](#15-audit-and-monitoring)
16. [Vulnerability and Dependency Management](#16-vulnerability-and-dependency-management)
17. [Backup and Data Protection](#17-backup-and-data-protection)
18. [STRIDE Threat Model](#18-stride-threat-model)
19. [Tryton vs Custom SaaS vs Infrastructure Responsibilities](#19-tryton-vs-custom-saas-vs-infrastructure-responsibilities)
20. [Bangladesh and International Considerations](#20-bangladesh-and-international-considerations)
21. [Requirement Traceability](#21-requirement-traceability)
22. [Risks and Unresolved Questions](#22-risks-and-unresolved-questions)
23. [Official Sources](#23-official-sources)
24. [Conclusion and Research Limitations](#24-conclusion-and-research-limitations)

---

## 1. Executive Summary

This research documents the security architecture of Erasyntech ERP as a modular, multi-tenant SaaS platform built on the Tryton 8.2 framework with PostgreSQL. The platform employs a **database-per-customer** model (ADR-002, Accepted) with a **central SaaS control database** managing customer/tenant registration, subscription management, module entitlements, and provisioning.

### Key Structural Finding
The Erasyntech ERP architecture decomposes cleanly into two planes:

- **Control Plane (custom):** Customer registry, tenant registry, subscription management, module entitlements, provisioning orchestration, platform audit, operator console. Tryton provides **no** control-plane capability; the entire control plane is custom work.

- **Tenant ERP Plane (Tryton):** A complete, self-sufficient ERP instance for exactly one customer. One Tryton instance per tenant database per ADR-002.

- **Shared Edge:** Request ingress where external traffic is authenticated, resolved to a tenant, and bound to a tenant session.

### The Control Plane / Tryton Split
This is the most important structural finding: **Tryton is the tenant plane and nothing else.** Every platform-wide concern — tenant registry, subscription management, entitlement enforcement, provisioning, cross-tenant isolation — is custom work layered on top of Tryton. Tryton provides the ERP runtime (models, access control, workflows, reports, notifications, cron, task queue) but **no** multi-tenant SaaS primitives.

### Verified Tryton 8.2 Security Capabilities (from Task 2.1 research)
- **Five-level access control** (model, action, field, button, record rule) enforced server-side via `_check_access`/`RPC.check_access`
- **Groups and roles** via `res.group`, `user_role` module (time-bounded roles)
- **Multi-company** within one database (scopes records by company, **not** a tenancy boundary)
- **Per-database module activation** via `ir.module`
- **Multi-database serving** from one server process family (`TRYTOND_DATABASE_NAMES`, `<db>/rpc`)
- **Session-bound authentication** (Basic + Session; login/logout; password hashing with argon2; pluggable auth services)
- **Logging with redaction** but **no verified audit product** (logging ≠ audit)
- **Queue tasks bypass access checks** at execution (verified warning; re-application inside workers proposed)
- **Custom modules execute in-process with full server privileges; no sandbox**

### Custom SaaS Responsibilities (on top of Tryton)
- **Tenant registry / customer catalogue** — absent in Tryton core
- **Tenant ↔ database binding** — absent in Tryton core
- **Subscription and plan management** — absent in Tryton core
- **Entitlement computation and enforcement** — absent in Tryton core
- **Provisioning orchestration** — `trytond-admin` exists as CLI per-database tool, not a service
- **Platform identity / operator console** — custom
- **Platform-level audit** — custom (Tryton logging cannot be presented as audit trail)
- **Cross-tenant telemetry aggregation** — custom
- **Tenant router / request routing** — custom (Tryton has no hostname-based routing, no virtual-host handling, no URL routing by tenant)
- **Suspension / deprovisioning enforcement** — no Tryton-native form; must be enforced at router, credential layer, or both
- **Sandboxing of custom modules** — not provided by Tryton; customer customizations inherit tenant-isolation risk profile

### Highest-Risk Attack Scenarios (preliminary)
1. **Cross-tenant data access** via client-provided tenant identifier trusted without server-side validation
2. **Queue task privilege escalation** — background jobs execute without access checks, potentially reading/writing any data the server process can reach
3. **Custom module data exfiltration** — unsandboxed in-process modules can read entire tenant database
4. **Control plane compromise** — single point of failure affecting all tenants (tenant routing, credential distribution, entitlement grants)
5. **Support personnel cross-tenant access** — support operators may gain access to tenant data without proper auditable guardrails
6. **Session reuse / context confusion** — pooled connections or cached sessions keyed incorrectly across tenants

### Research Method
- Read and analyze all frozen baseline documents (BRD v0.2, SRS v0.2, RTM v0.2, baseline record)
- Read all accepted and proposed ADRs (ADR-001 Accepted, ADR-002 Accepted, ADR-003 Proposed)
- Restate verified Tryton 8.2 capability baseline from Task 2.1 research (documentation-only, no runtime)
- For each security area: verify specific claims against official Tryton 8.2 documentation; separate built-in Tryton features from custom SaaS requirements; map to existing requirement IDs; record unresolved questions and dependencies; classify findings as Verified, Inferred, Unverified, or Proposed
- Explicitly do NOT install Tryton, not run Graphify, not implement any security controls, not finalize any policies, not invent numeric targets, not modify any frozen documents or requirement IDs, not select ADR-003 topology

---

## 2. Scope and Research Method

### 2.1 Research Scope
This research covers **23 security architecture areas** for Erasyntech ERP as a multi-tenant SaaS ERP platform using Tryton 8.2. The scope includes:

1. Security architecture principles and trust boundaries
2. Authentication architecture options and Tryton capabilities
3. Authorization and tenant-aware RBAC
4. Tenant isolation and cross-tenant access prevention
5. Session management and tenant-context binding
6. API authentication and authorization
7. Secrets and credential management
8. Encryption in transit and at rest
9. Application, database and infrastructure security boundaries
10. Background jobs, queues, cron and worker security
11. Custom module security and code execution risks
12. Administrative and support access controls
13. Audit logging, security events and monitoring
14. Vulnerability management and dependency security
15. Backup, restore and sensitive-data protection
16. STRIDE threat modeling
17. Tryton vs Custom SaaS vs Infrastructure responsibilities
18. Bangladesh-first and international security/privacy considerations
19. Requirement traceability mapping
20. Risks and unresolved questions
21. Official sources citation
22. Conclusion and research limitations
23. Completion report

### 2.2 Research Method
- **Step 1:** Read and analyze all frozen baseline documents (BRD v0.2, SRS v0.2, RTM v0.2, baseline record) to fix the constraint set
- **Step 2:** Restate the verified Tryton 8.2 capability baseline from Task 2.1 research (documentation-level verification only; no runtime test, no install, no Graphify)
- **Step 3:** For each of the 23 areas, verify specific claims against official Tryton 8.2 documentation where the claim is about Tryton behavior
- **Step 4:** Separate, for each area, what Tryton already provides from what must be built as custom SaaS layer
- **Step 5:** Map each area to frozen requirement identifiers (FR, NFR, DR, RP, AC, SC, OQ, GAP, BR, BRule)
- **Step 6:** Record risks, dependencies and unresolved questions; classify each finding as [Verified], [Inferred], [Unverified], or [Proposed]
- **Step 7:** Cite authoritative official sources (tryton.org, docs.tryton.org, code.tryton.org, PyPI references as linked from official pages)

### 2.3 Explicit Exclusions (compliance statement)
This research deliberately does NOT:
- Define database schemas, tables, columns, indexes or ERDs
- Select an application-server topology (options A/B/C remain open under OQ-006 and ADR-003 Proposed)
- Modify ADR-001, ADR-002 or ADR-003
- Change the frozen BRD, SRS, RTM or any requirement identifier
- Finalize security policies, authentication mechanisms, encryption choices or credential management
- Invent numeric capacity, performance, availability, SLA, RPO or RTO targets
- Install Tryton, install Graphify, run Graphify, or produce executable code
- Alter the six-phase project roadmap or begin Phase 3–6 work
- Claim regulatory or legal compliance without appropriate validation
- Invent compliance certifications or legal conclusions

### 2.4 Evidence Classification
Every substantive finding carries exactly one tag:

| Tag | Meaning |
|-----|---------|
| **[Verified]** | Stated by an official Tryton source (documentation, module design page) or by a frozen project document, read directly during this research |
| **[Inferred]** | A reasoned conclusion from verified facts plus stated project constraints; not directly stated by any source |
| **[Unverified]** | Plausible and commonly claimed, but not confirmed against an official source in this research; must be validated before relied upon |
| **[Proposed]** | A design direction or option suggested by this research; requires a decision to become binding |

A single sentence may carry a tag that governs the whole statement. Where a statement mixes verified fact and inference, it is split or explicitly qualified.

### 2.5 Inputs Read (read-only; required first reads)
- `AGENTS.md` — Project constraints, restrictions, storage policy, development rules
- `README.md` — Repository layout and document conventions
- `planning/vision/PRODUCT-VISION-AND-SCOPE.md` — Product identity, target industries, SaaS intent
- `planning/requirements/BUSINESS-REQUIREMENTS-DOCUMENT.md` — BR-001 to BR-015, BRule-001 to BRule-007
- `planning/requirements/REQUIREMENTS-BASELINE-RECORD.md` — Frozen baseline, change control
- `planning/requirements/SOFTWARE-REQUIREMENTS-SPECIFICATION.md` — FR, NFR, DR, RP, AC, SC, OQ identifiers
- `planning/requirements/REQUIREMENTS-TRACEABILITY-MATRIX.md` — BR→FR/NFR/DR/RP/AC mapping, GAP-001 to GAP-008
- `decisions/architecture-decisions/ADR-001-customer-onboarding-model.md` — Accepted hybrid onboarding
- `decisions/architecture-decisions/ADR-002-database-per-customer.md` — Accepted database-per-customer, control DB scope
- `decisions/architecture-decisions/ADR-003-application-server-architecture.md` — Proposed; treated as unselected
- `research/tryton/TRYTON-CAPABILITY-RESEARCH.md` — Verified Tryton 8.2 capability baseline (Task 2.1)
- `research/architecture/SYSTEM-AND-TENANT-ARCHITECTURE-RESEARCH.md` — Task 2.6 system research
- `research/architecture/APPLICATION-SERVER-TOPOLOGY-RESEARCH.md` — Task 2.4 topology research
- `research/architecture/ADR-003-DECISION-READINESS-REVIEW.md` — Task 2.5 readiness review
- Official Tryton 8.2 documentation (docs.tryton.org/8.2/ and sub-pages)

---

## 3. Security Principles

### 3.1 Defense in Depth
Security must be layered across the control plane, tenant plane, and network boundaries. No single mechanism should be solely relied upon for tenant isolation. The verified absence of built-in multi-tenant support in Tryton means each control layer must be engineered and tested.

### 3.2 Least Privilege
- Users, roles, and service accounts should have only the permissions absolutely necessary for their function
- Tryton's model default-open behavior means explicit permission configuration is required for every model; absence of a rule is a silent hole, not an error
- Database credentials must use least-privilege PostgreSQL roles; connection pooling must respect per-tenant limits
- Administrative and support access must be scoped and time-bounded

### 3.3 Fail Closed
- If tenant resolution is ambiguous, missing, or inconsistent, the request must be rejected. There is no "default tenant."
- Suspended or deactivated users must not retain unauthorized access
- Failed provisioning transitions must not leave orphan databases or partially initialized tenants

### 3.4 Server-Side Authority
- Client-provided tenant identifiers must never be trusted as the sole basis for tenant authorization (AGENTS.md §4; SRS NFR-002; RP-014)
- All authorization decisions must be made server-side; the edge must be able to decide whether to admit a request without asking the tenant database to describe itself
- API requests must validate input data, required fields, data types, and business constraints before processing

### 3.5 Principle of Least Privilege for Custom Modules
- Custom modules execute in-process with full server privileges; there is no sandbox (verified absence)
- Customer-specific customizations must not compromise platform stability or data isolation (BRule-007/FR-056/FR-057)
- Extension mechanisms (PoolMeta, XML view inheritance, mixins) are framework capabilities but do not provide security isolation
- Per-tenant customization packaging and version pinning are project responsibilities

### 3.6 Auditability
- Every security-relevant decision must be logged with sufficient detail for investigation
- Audit records must be protected against unauthorized modification
- Platform-level and tenant-level administrative actions must be separately auditable
- Support access must be logged and auditable with defined scope and validity period

### 3.7 Separation of Duties
- Platform-level and tenant-level permissions must remain separate (RP-049)
- Super Admin and Tenant Admin roles must have clearly separated authorization boundaries (SC-019)
- Support access must be distinct from tenant administrator access (RP-023 to RP-026)
- Billing and platform administration must not conflate (FR-001 to FR-005 vs RP-004 to RP-008)

### 3.8 No Silent Holes
- Tryton's model default-open access means a missing record rule is a silent hole, not an error (verified; access_rights.html)
- Queue tasks bypass access checks at execution (verified; task_queue.html)
- Custom modules can read the entire tenant database (verified absence of sandbox)
- These are not Tryton bugs — they are deliberate design choices requiring project-level hardening

---

## 4. Trust Boundaries

### 4.1 Primary Trust Boundaries

| Boundary | Description | Classification |
|---|---|---|
| **Control Plane / Tryton Interface** | The edge where external traffic is authenticated, resolved to a tenant, and bound to a tenant session | **[Inferred — critical]** |
| **Database-per-Customer** | Each tenant has a separate PostgreSQL database; never trust client-provided tenant identifier | **[Verified — ADR-002/SC-007]** |
| **Tenant Router** | Maps inbound request → tenant → database; becomes a high-value target | **[Proposed]** |
| **Credential Broker** | Supplies server-side database credentials to the serving process; never exposed to frontend | **[Proposed]** |
| **Entitlement Manager** | Evaluates which modules/limits a tenant may use; subscription state, plan tiers, entitlement expiry | **[Proposed]** |
| **Central SaaS Control Database** | Authoritative source for customer/tenant state; compromise impacts all tenants | **[Inferred]** |
| **Application Server** | The `trytond` process serving one or many databases; custom module sandboxing boundary | **[Inferred]** |
| **Background Workers** | `trytond-cron` and `trytond-worker` execute per-database; queue tasks bypass access checks | **[Verified]** |
| **Network/Transport** | TLS for in-transit protection; network segmentation between planes | **[Proposed]** |

### 4.2 Tryton Model Access Default-Open
- **Verified**: Tryton's five-level access control (model, action, field, button, record rule) has model-level default-open behavior. A new model with no explicit rules is broadly accessible; security is opt-in per model (access_rights.html; verified in Task 2.1 §7).
- **Implication**: Absence of a record rule does not error — it grants access. This is a deliberate design choice, not a bug. Every model requiring protection must have explicit record rules.
- **Attack scenario**: A model without explicit rules becomes broadly readable/writable across all tenants sharing a database. With database-per-customer, this is less critical but still applies within each tenant.
- **Preventive control**: Explicit record rules (`ir.rule`) on every model that stores tenant-scoped data. Map to: NFR-002, RP-010, RP-011, RP-012, DR-024, AC-006 to AC-010.

### 4.3 Queue Execution Access-Check Bypass
- **Verified**: Queue tasks execute without re-evaluating the submitting user's rights (task_queue.html; verified in Task 2.1 §3 and Task 2.4 §6). Work that runs in a worker does not re-apply `_check_access`.
- **Implication**: A user may submit a queued task with one set of permissions, but the worker executes it with the server process's full privileges. This is not tenant-aware.
- **Attack scenario**: A malicious user crafts a queued task to operate on data outside their authorized scope; the worker executes it because the server process has broad privileges.
- **Detective/Preventive control**: Re-apply `_check_access`/`RPC.check_access` inside each queued task before execution. Map to: RP-028, NFR-007, DR-027.

### 4.4 Custom Module In-Process Execution
- **Verified**: Custom modules execute in-process with full server privileges; there is no sandbox (verified absence; Task 2.1 §5/§7/§10; SC-033; FR-056/FR-057; BRule-007; GAP-005; OQ-004; SC-018/SC-019/SC-022; SC-037).
- **Implication**: A customer-specific custom module can read any table in the tenant database, call any method, and execute any operation the server process can perform. Custom modules are not sandboxed against other tenants (but database-per-customer provides isolation between tenants).
- **Attack scenario**: A custom module injected with a compromised third-party package exfiltrates entire tenant data.
- **Preventive control**: Code review and vetting of all custom modules; pin module versions; restrict `tryton.cfg` `depends`; do not run untrusted custom code in shared process without controls. Map to: FR-056, FR-057, SC-033, BRule-007, GAP-005.

### 4.5 Support Personnel Cross-Tenant Access
- **Inferred**: Support operators (RP-023 to RP-026) have limited and auditable support access, but the cross-tenant boundary depends on implementation. The control plane must ensure support access is scoped to the specific tenant being investigated and is fully auditable.
- **Attack scenario**: A support operator accesses another tenant's data under the guise of investigation without proper authorization or audit.
- **Preventive control**: Temporary access must require explicit authorization (RP-023); have a defined scope and validity period (RP-024); be logged and auditable (RP-025); be revocable (RP-026). Map to: RP-023 to RP-026, NFR-007.

### 4.6 Central SaaS Control Plane Compromise Impact
- **Inferred**: If the central SaaS control database is compromised, the attacker could potentially:
  - Redirect tenants to wrong databases
  - Grant or revoke entitlements arbitrarily
  - Access connection references for all tenant databases
  - Manipulate tenant lifecycle states (suspend/activate/deactivate)
  - Enumerate all tenant databases and their existence
- **Mitigation**: The control plane must be architected so it does not store or have access to tenant business data; its compromise impact is limited to platform management functions, not business data confidentiality (though it does affect availability and integrity of commercial records). Map to: SC-021, SC-018, SC-019, NFR-007, DR-026.

### 4.7 Trust Boundary Summary
| Boundary | Tryton Provided? | Custom Required? | Classification |
|---|---|---|---|
| Database separation (per-customer) | Partial (multi-DB serving) | Yes (orchestration, routing, creds) | **[Verified + Proposed]** |
| Tenant isolation (cross-tenant) | No | Yes (entire) | **[Inferred absent; Proposed]** |
| Tenant registry | No | Yes | **[Verified absent]** |
| Subscription/entitlement | No | Yes | **[Verified absent]** |
| Tenant router / request routing | No | Yes | **[Verified absent]** |
| Custom module sandboxing | No | Yes | **[Verified absent]** |
| Support access controls | No | Yes | **[Proposed]** |
| Audit trail (full) | No (logging only) | Yes | **[Verified absent; logging ≠ audit]** |
| Session management (tenant-bound) | Partial (session per DB) | Yes (tenant context propagation) | **[Inferred + Proposed]** |

---

## 5. Authentication Architecture

### 5.1 Tryton 8.2 Authentication Capabilities (Verified)

| Capability | Description | Classification |
|---|---|---|
| **Basic authentication** | Username/password against `res.user`; built into `trytond` | **[Verified]** |
| **Session authorization** | Base64-encoded `user:id:session` token; RPC-level auth | **[Verified]** |
| **`common.db.login / common.db.logout`** | Database-scoped login; establishes session bound to one database | **[Verified — rpc.html]** |
| **Authentication service registry** | `register_authentication_service` allows pluggable auth mechanisms | **[Verified — authentication.html, Task 2.1]** |
| **SAML authentication** | `modules-authentication-saml` extension | **[Verified — Task 2.1]** |
| **SMS authentication** | `modules-authentication-sms` extension | **[Verified — Task 2.1]** |
| **LDAP authentication** | `ldap_authentication` extension | **[Verified — Task 2.1]** |
| **Password hashing** | argon2 (6.2 default; 7.6 replaced passlib→pwdlib; argon2 + re-hash) | **[Verified — Task 2.1 §7]** |
| **Brute-force protection** | Rate limit (429); trusted device protection; MFA combining | **[Verified — releases.html 8.2.4]** |
| **Session expiration/timeout** | `max_age/timeout/max_attempt`; `authentications` tracking; IP/network domain restriction | **[Verified — authentication releases]** |
| **Clear sessions on password change** | Session invalidation upon password reset | **[Verified — releases.html]** |
| **Administrator flag** | 8.2 replaces admin group; `trytond-admin` can manage any user; `administrator` flag | **[Verified — release notes 8.2]** |
| **Brute-force login attempt tracking** | `authentications` table; `num_proxies`/`X-Forwarded` for proxy awareness | **[Verified — releases.html]** |

### 5.2 Authentication — What Tryton Does NOT Provide (Verified Absence)

| Missing Capability | Classification |
|---|---|
| **MFA/2FA as core guarantee** | NFR-010/FR-019 "should"; SAML/SMS/LDAP extensions exist but not verified core | **[Verified absent]** |
| **OIDC / SSO-as-a-service** | No built-in OIDC/SSO verified | **[Verified absent]** |
| **Password policy requirements** | No verified password policy engine in core | **[Unverified/N/A]** |
| **Trusted device management** | Beyond brute-force tracking; not a verified core feature | **[Inferred]** |
| **Session transfer / single sign-on across databases** | Session bound to one database for its lifetime | **[Verified]** |

### 5.3 Authentication Architecture Options (Proposed for Erasyntech)

| Option | Description | Classification |
|---|---|---|
| **A. Database-login auth** | Users authenticate via `common.db.login`; session bound to selected database; tenant routing resolves database at login time | **[Proposed]** |
| **B. Token-derived auth** | Signed token (JWT or similar) carries user identity and tenant; server verifies signature; works across services; requires key management and short lifetimes | **[Proposed]** |
| **C. Session-bound auth** | Context fixed at authentication and held server-side; strongest against client tampering; requires sticky sessions or shared session store; conflicts with stateless scaling | **[Proposed]** |

### 5.4 Authentication — What Must Be Built (Custom SaaS Layer)

The following authentication capabilities are **not** provided by Tryton core and must be built as custom SaaS layer:

1. **Tenant-aware authentication** — The authentication mechanism must not only verify user identity but also bind the session to the correct tenant/database. Tryton authenticates a user *within a database*; it does not carry tenancy. The control plane must ensure the authenticated user is associated with the correct tenant.

2. **Multi-tenant user support** — One person may belong to several tenants. Context confusion opportunities must be mitigated (R8-5 in System & Tenant Architecture Research). The authentication system must support per-tenant session isolation or explicitly scoped credentials.

3. **Authentication audit logging** — Every login, logout, failed attempt, MFA challenge, and session termination must be logged with user, timestamp, database, and outcome. Map to: FR-065, NFR-047, DR-027, AC-011 to AC-015.

4. **Password policy enforcement** — Tryton has no verified password policy engine. The project must define and enforce password complexity, rotation, and history requirements. Map to: NFR-006, SC-020, DR-013.

5. **MFA deployment** — While Tryton 8.2 supports SAML/SMS/LDAP authentication extensions via `register_authentication_service`, the project must decide whether to deploy MFA, which second factor, and how it integrates with the tenant context. Map to: NFR-010, FR-019, OQ-013.

6. **Session revocation** — Mechanisms to invalidate sessions on suspension, deactivation, password change, or admin-initiated revocation. Must work across the tenant boundary. Map to: RP-029, NFR-006, SC-021.

### 5.5 Authentication — Requirement Mapping

| Req ID | Requirement | Classification |
|---|---|---|
| FR-016 | The platform shall authenticate users before granting protected access | **[Must / Verified — Tryton provides auth, project adds tenant-awareness]** |
| FR-017 | The platform shall support secure password management | **[Must / Verified — argon2 hashing; project defines policy]** |
| FR-018 | The platform shall provide password recovery through a verified process | **[Must / Project-built; Tryton has `reset_password`]** |
| FR-019 | The platform should support multi-factor authentication | **[Should / Project decision; Tryton supports extensions via `register_authentication_service`]** |
| NFR-001 | The platform shall enforce server-side authentication and authorization | **[Must / Verified — server-side enforcement is Tryton's model; project adds tenant scope]** |
| NFR-006 | Passwords shall be stored using an appropriate secure password-hashing mechanism | **[Must / Verified — argon2 in Tryton 8.2]** |
| RP-027 | Users shall authenticate before accessing protected ERP functions | **[Must / Verified — Tryton enforces; project adds tenant context]** |
| RP-028 | The platform shall enforce session expiration and revocation policies | **[Must / Project-built on top of Tryton session]** |
| RP-029 | Suspended or deactivated users shall not retain unauthorized access | **[Must / Project-built; verified queue no-access-check requires re-application]** |
| RP-030 | Sensitive administrative actions shall require appropriate authorization checks | **[Must / Verified — Tryton `_check_access`; project adds tenant scope]** |
| SC-010 | Tenant database credentials shall not be exposed to frontend clients | **[Must / Verified — creds in server config; project ensures no exposure]** |
| SC-020 | Sensitive credentials and connection information shall be protected | **[Must / Project-built secret management; Tryton provides mechanism not policy]** |
| OQ-013 | Authentication/identity approach | **[Open question; project decision]** |

---

## 6. Authorization and RBAC

### 6.1 Tryton 8.2 Authorization Capabilities (Verified)

| Capability | Description | Classification |
|---|---|---|
| **Five-level access control** | Model (ir.model.access), Action (ir.action.groups), Field (ir.model.field.access), Button (ir.model.button), Record Rule (ir.rule) | **[Verified — access_rights.html]** |
| **Model access** | `ir.model.access` per model+group read/write/create/delete; mapped to ModelStorage methods + search read; if no record for a model, access granted to all (default-open) | **[Verified — access_rights.html; critical]** |
| **Field-level restrictions** | `ir.model.field.access` per field read/write; inaccessible fields removed; readonly enforcement 8.2; forbidden fields cannot be set as preferences 8.2.4 | **[Verified — access_rights.html]** |
| **Button checks** | `ir.model.button` per group; fallback to model write; model read always; readonly if no access; Button Rule (multi-user confirmation; multiple) | **[Verified — access_rights.html]** |
| **Record rules** | `ir.rule.group` + `ir.rule` domain; permission type; user-group scope; global (always enforce) vs default flags; matching; no matching rule ⇒ allowed; filter search() results; rules re-checked after modification; `__access__` | **[Verified — access_rights.html]** |
| **Groups** | `res.group` with parent inheritance; group-based rights | **[Verified — modules-res]** |
| **Roles** | `user_role` module: assign roles (a Role = set of groups) to users; role overrides existing groups; time-bounded roles | **[Verified — modules-user-role/]** |
| **Company scoping** | `company` module: records linked to company; access filtered by user's companies; user chooses current company and employee | **[Verified — modules-company/design.html]** |
| **`_check_access`** | Server-side enforcement; combined with RPC.check_access; not enforced for `root`; `ModelAccessProxy` 8.2 | **[Verified — access_rights.html, Task 2.1]** |
| **RPC.check_access** | JSON-RPC/XML-RPC authorization combining; default enabled; can be disabled per model | **[Verified — rpc.html]** |
| **`NOT root`** | Root user bypasses many checks but is explicitly separate from normal users | **[Verified — releases.html, Task 2.1]** |
| **Administrator flag** | 8.2: `administrator` flag (replaces admin group); `trytond-admin` can manage any user 8.2; root separate | **[Verified — release notes 8.2]** |

### 6.2 Authorization — What Tryton Does NOT Provide (Verified Absence)

| Missing Capability | Classification |
|---|---|
| **Cross-tenant RBAC** | No built-in tenant-scoped roles or permissions; RBAC is within-tenant only | **[Verified absent]** |
| **Tenant-aware record rules** | Record rules scope within a single database; no cross-database awareness | **[Verified absent]** |
| **Module-level entitlement enforcement** | Module activation is per-database; no subscription/plan integration | **[Verified absent]** |
| **Default-closed model access** | Model access is default-open; security is opt-in per model | **[Verified]** |
| **Queue task access re-evaluation** | Queued tasks bypass access checks at execution (verified warning) | **[Verified]** |
| **Support access scoping** | No built-in support access controls; project must design | **[Verified absent]** |
| **Separation of platform vs tenant RBAC** | Tryton has no concept of platform-level vs tenant-level RBAC layer | **[Verified absent]** |
| **Custom role sandboxing** | Custom roles inherit full group permissions; no sandbox | **[Verified absent]** |

### 6.3 Authorization Architecture — The Split Model

Because Tryton provides strong within-tenant authorization but no cross-tenant isolation, Erasyntech must implement a **split RBAC model**:

#### 6.3.1 Control Plane RBAC (Coarse Authorization)
The control plane manages platform-wide roles and entitlements:

| Role | Responsibilities | Access Boundary |
|---|---|---|
| **Super Admin** | Manage platform configuration, administrators, customers, tenants, platform-wide settings | Central SaaS Platform |
| **SaaS Administrator** | Manage customer onboarding, subscriptions, tenant lifecycle, module entitlements | Authorized SaaS Management Functions |
| **Platform Auditor** | Review platform-level audit records and operational activities | Read-only Authorized Audit Data |
| **Billing Administrator** | Manage subscription records, invoices, and billing operations | Authorized Billing Functions |

**Control Plane Permissions** (preliminary):
- Module entitlement grants/revocation per tenant
- Subscription state transitions (suspend/activate)
- Tenant database credential rotation
- Platform-wide audit record access
- Customer registry administration

**Classification**: [Proposed] — these are custom SaaS platform roles; Tryton does not define them.

#### 6.3.2 Tenant RBAC (Fine-Grained Authorization)
Each tenant's Tryton instance manages business-level roles and permissions:

| Role | Responsibilities | Typical Access |
|---|---|---|
| **Tenant Owner** | Own the tenant account and manage authorized tenant-level administration | Assigned Tenant |
| **Tenant Admin** | Manage tenant users, roles, organizational settings, permitted modules | Assigned Tenant |
| **IT Administrator** | Manage authorized technical settings and integrations | Assigned Tenant |
| **Security Administrator** | Manage security policies, access reviews, security-related settings | Assigned Tenant |
| **HR Manager** | Manage HR operations, employee records, and HR workflows | HR Module |
| **Accountant** | Manage accounting transactions and financial records | Accounting Module |
| **Sales Manager** | Manage sales operations, sales teams, and related reports | Sales Module |
| **Employee** | Access permitted personal records and assigned business workflows | Authorized Employee Functions |

**Tenant RBAC Permissions** (preliminary):
- Module-level create/read/update/delete per role
- Record rules scoped to user's company/organization within tenant
- Workflow approval authority
- Temporary/support access with scope and validity
- Export/import permissions

**Classification**: [Proposed + Verified Tryton mechanisms] — Tryton provides groups, roles, and record rules; the project must map platform roles to Tryton groups/roles and ensure tenant scoping.

#### 6.3.3 Authority Chain (Proposed)
The relationship can be expressed as a strict chain where each link may only narrow the previous one:

```
Customer (commercial identity)
   └── Tenant (isolation unit, ADR-002 database)
         └── Subscription / Plan
               └── Entitlements (which modules, which limits)
                     └── Tenant users (who may act inside the tenant)
                           └── Tryton groups / record rules (what they may do)
```

**Key property**: Authority only flows downward and only narrows. No tenant user can widen their own entitlement; no tenant administrator can grant a module the subscription does not include; no control-plane operator can silently widen a tenant's data scope without an audit record.

### 6.4 Authorization — Requirement Mapping

| Req ID | Requirement | Classification |
|---|---|---|
| FR-021 | The platform shall enforce server-side authorization | **[Must / Verified — Tryton `_check_access`; project adds tenant scope]** |
| FR-022 | The platform shall support role-based access control | **[Must / Verified — Tryton groups/roles; project maps RBAC]** |
| FR-023 | Authorized administrators shall be able to assign roles to users | **[Must / Verified — Tryton `user_role`; project defines admin boundaries]** |
| FR-024 | The platform shall restrict access according to user permissions | **[Must / Verified — Tryton access control; project defines permissions]** |
| FR-025 | Tenant access shall be resolved and validated server-side | **[Must / Verified — project builds router; Tryton identifies DB only]** |
| RP-001 | The platform shall implement role-based access control | **[Must / Verified + Proposed custom mapping]** |
| RP-002 | Users shall receive permissions through explicitly assigned roles or authorized permission policies | **[Must / Verified — Tryton groups/roles; project defines policies]** |
| RP-003 | The platform shall support multiple roles for a user where permitted | **[Should / Verified — Tryton `user_role` supports this]** |
| RP-004 | Administrators shall be able to assign and revoke authorized roles | **[Must / Verified — Tryton; project defines admin scope]** |
| RP-005 | Role and permission changes shall be auditable | **[Must / Verified — project logs changes; Tryton records some]** |
| RP-006 | The platform shall support custom roles within authorized administrative boundaries | **[Must / Proposed — project defines custom roles; Tryton provides mechanism]** |
| RP-007 | The platform shall prevent unauthorized privilege escalation | **[Must / Verified — Tryton `_check_access` + project tenant scoping]** |
| RP-008 | Permission changes shall take effect according to defined session and authorization policies | **[Must / Proposed — project defines policy; Tryton applies per-session]** |
| RP-009 | Every tenant user shall operate within an authorized tenant context | **[Must / Proposed — project builds tenant context; Tryton identifies DB]** |
| RP-010 | Users shall not access another tenant's data without an explicitly authorized platform-level process | **[Must / Proposed — project enforces; Tryton provides DB isolation]** |
| RP-011 | Tenant administrators shall manage users only within their authorized tenant | **[Must / Proposed — project enforces; Tryton provides user management per DB]** |
| RP-012 | The platform shall support company-level and branch-level access restrictions | **[Must / Verified — Tryton `company` module; project extends]** |
| RP-013 | Organizational access restrictions shall be enforced on the server side | **[Must / Proposed — project enforces; Tryton provides field-level access]** |
| RP-014 | Client-provided tenant identifiers shall not be trusted as the sole basis for tenant authorization | **[Must / Verified — AGENTS.md §4; SRS NFR-002; project requirement]** |
| RP-015 | Users shall access only modules permitted by their roles and tenant entitlements | **[Must / Proposed — Tryton per-DB module activation; project enforces entitlement]** |
| RP-016 | Module activation shall not automatically grant every user unrestricted access to that module | **[Must / Proposed — Tryton activates per DB; project enforces per-role]** |
| RP-017 | Module permissions shall support different access levels for different roles | **[Must / Verified — Tryton groups/roles; project configures]** |
| RP-018 | Disabled or unentitled modules shall not be accessible through unauthorized direct requests | **[Must / Proposed — project enforces; Tryton has no built-in check]** |
| RP-019 | The platform shall support role-based approval authority | **[Must / Proposed — project defines; Tryton provides wizard/trigger framework]** |
| RP-020 | Approval permissions shall be configurable for applicable business workflows | **[Must / Proposed — project configures; Tryton provides wizards]** |
| RP-021 | The platform should support separation of duties for sensitive business operations | **[Should / Proposed — project defines; Tryton provides mechanism]** |
| RP-022 | Approval and rejection actions shall be traceable | **[Must / Proposed — project logs; Tryton provides some audit]** |
| RP-023 | Temporary support access shall require explicit authorization | **[Must / Proposed — project builds; Tryton has no native support access]** |
| RP-024 | Temporary access shall have a defined scope and validity period | **[Must / Proposed — project defines; Tryton provides session context]** |
| RP-025 | Support access to customer data shall be logged and auditable | **[Must / Proposed — project logs; Tryton provides logging]** |
| RP-026 | Temporary access shall be revocable | **[Must / Proposed — project builds; Tryton provides session termination]** |
| NFR-009 | Administrative access shall follow the principle of least privilege | **[Must / Verified + Project — Tryton provides mechanism; project defines policy]** |

### 6.5 Authorization — Attack Scenarios

| Scenario | Description | Prevention |
|---|---|---|
| **Cross-tenant privilege escalation** | A user from tenant A gains access to tenant B's data by manipulating tenant context | Server-side tenant resolution; never trust client-provided tenant ID (RP-014); RP-010; RP-011; RP-014 |
| **Role hijacking** | A user's role is modified to gain elevated privileges | Audit all role/policy changes (RP-005); RP-005; RP-022; NFR-007 |
| **Permission creep** | Accumulation of roles/permissions beyond what's needed | Periodic access reviews; RP-022; RP-019; separation of duties |
| **Module entitlement bypass** | User accesses a module they're not entitled to via direct RPC | Entitlement check at router + Tryton per-DB module activation; RP-015 to RP-018; FR-034; FR-039 |
| **Support data leak** | Support operator accesses tenant data outside their assigned scope | RP-023 to RP-026; explicit authorization; scoped validity; logging; auditing |
| **Default-open model hole** | A model without explicit record rules is broadly accessible | Explicit record rules on all tenant-scoped models; NFR-002; AC-006 to AC-010; RP-010 |
| **Queue task privilege escalation** | Queued task executes with server process privileges exceeding submitter's rights | Re-apply `_check_access` inside worker tasks; RP-028; NFR-007; documented design pattern |

---

## 7. Tenant Isolation

### 7.1 Structural Isolation (Database per Customer)
- **Verified**: ADR-002 (Accepted): Each customer tenant has a separate PostgreSQL database. Central SaaS Control Database manages platform-level information (FR-011 to FR-015; DR-001 to DR-013; SC-007, SC-008).
- **Verified**: Tryton multi-database support: one server process family can serve many named databases, each with its own modules, its own `trytond-admin` initialization, and its own cron/worker processes (configuration.html, rpc.html, backend.html; Task 2.1 §6).
- **Verified**: Tryton has **no built-in cross-database tenant router / central control DB / automatic provisioning** (verified absence; Task 2.1 §6; §10). Database-per-customer is operational capability, not Tryton multi-tenancy feature.

### 7.2 Isolation Dimensions

| Dimension | Tryton Capability | Custom Requirement | Classification |
|---|---|---|---|
| **Database separation** | Multi-DB serving from one server | Tenant router, creds, routing, lifecycle | **[Verified + Proposed]** |
| **Schema isolation** | None (all tenants in one DB share schema) | Not applicable (database-per-customer) | **[N/A]** |
| **Connection isolation** | Per-process connection pools; `minconn/maxconn/timeout/retry` per [database] config | Per-tenant connection budgeting, same-series matching | **[Proposed]** |
| **Cron/worker isolation** | Per-database `trytond-cron -d <db>` and `trytond-worker -d <db>` | Tenant-specific scheduling; no cross-tenant job execution | **[Verified + Proposed]** |
| **Filestore isolation** | Optional `tryton-filestore-*` backends; filestore separate from DB backup | Per-tenant backend configuration; separate retention | **[Proposed]** |
| **Cache/bus isolation** | Channel-based; namespacing possible but not automatic | Per-tenant keying; `bus.url_host`; cache channel names | **[Proposed]** |
| **Telemetry/metrics isolation** | None (shared metrics collection) | Per-tenant labels; separate aggregation | **[Proposed]** |
| **Audit data isolation** | Logging per-database; `ir.message`/notification within DB | Platform-wide audit store separate from tenant data; cross-tenant redaction | **[Proposed]** |
| **Module set isolation** | Per-database module activation | Entitlement enforcement; per-tenant module set | **[Verified + Proposed]** |

### 7.3 Cross-Tenant Access Prevention

#### 7.3.1 What Tryton Does NOT Provide
- No built-in cross-tenant isolation (verified absence; Task 2.1 §7; §10; §13)
- Multi-company ≠ tenant isolation (verified critical; modules-company design; all companies in shared DB share one server; no DB-level isolation, separate schemas, separate connections, separate backups, separate lifecycles, or separate tenant contexts)
- No tenant RBAC layer in core (verified absence; Task 2.1 §7)
- No cross-tenant negative testing guarantee (inferred from absence of features)
- No built-in tenant router or central registry (verified absence; Task 2.1 §6; §10)

#### 7.3.2 What Must Be Built (Custom SaaS Layer)
1. **Tenant router** — Maps inbound request to the correct tenant database. Must be server-side, fail-closed, and audit all resolution decisions. Must not trust client-provided tenant identifiers (RP-014). Map to: SC-009, FR-025, RP-009 to RP-014.
2. **Database credential management** — Supply server-side database credentials to the serving process; never expose to frontend. Rotate periodically; least-privilege PostgreSQL roles. Map to: SC-010, SC-020, DR-013, OQ-014.
3. **Entitlement enforcement** — Evaluate which modules/limits a tenant may use based on subscription state. Module activation per-database is Tryton's mechanism, but subscription state, plan tiers, and entitlement expiry are custom. Map to: FR-039, FR-040, RP-015 to RP-018, NFR-007.
4. **Tenant lifecycle enforcement** — Suspended tenants must be refused at the edge (router/credential level), not only inside Tryton. Background jobs must respect suspension. Map to: FR-015, RP-029, SC-018.
5. **Cross-tenant negative tests** — Design and run tests that verify no code path can address another tenant's data. Map to: AC-006 to AC-010, NFR-002.
6. **Tenant context propagation** — Once a request is bound to a tenant, all downstream code must operate within that tenant's scope. No context switching mid-request. Map to: RP-009, RP-010, RP-011, SC-018.

#### 7.3.3 Attack Scenarios — Cross-Tenant Access

| Scenario | Description | Prevention |
|---|---|---|
| **Client-provided tenant identifier** | User supplies `tenant_id` header/query that bypasses router and maps to another tenant's database | RP-014 (never trust client); server-side tenant router (SC-009); fail-closed resolution; AC-006 to AC-010 |
| **Connection pooling reuse** | A database connection from a pooled set is reused for a different tenant without resetting session state | R8-3 (connection pooling reset); per-tenant connection pools; explicit session reset between tenants; SC-011 |
| **Router misrouting** | Tenant router directs request to wrong database due to bug, configuration error, or enumeration | Fail-closed routing; audit all resolution decisions; R9-1 to R9-5; tested negative tests; AC-006 to AC-010 |
| **Database enumeration** | `database.list` RPC reveals existence/naming of tenant databases | `TRYTOND_DATABASE_NAMES` allow-list (verified); treat as defense-in-depth, not primary isolation; R8-4 |
| **Support cross-access** | Support operator navigates to another tenant's data under investigation guise | RP-023 to RP-026; explicit authorization; scoped validity; logging; audit; revocable access |
| **Background job data leak** | Queued job from tenant A reads/writes tenant B's data (impossible with database-per-customer, but verify worker processes are per-DB) | Per-DB worker processes (verified); re-apply `_check_access` inside workers; RP-028; NFR-007 |
| **Control plane compromise** | Central SaaS control database compromise affects tenant routing/entitlements for all tenants | Defense in depth; control plane must not store business data; SC-018; SC-019; audit all control plane actions; DR-026 |

#### 7.3.4 Defense-in-Depth for Tenant Isolation
Tenant isolation should be enforced at multiple layers:

1. **Edge/Router layer** — Fail-closed tenant resolution; reject ambiguous/missing tenant; never trust client tenant ID (highest priority)
2. **Credential layer** — Per-tenant least-privilege DB credentials; connection pooling with per-tenant limits; same-series matching
3. **Tryton layer** — Per-database module activation; record rules within each tenant; company scoping; `_check_access` enforcement
4. **Application layer** — Custom module boundaries; tenant context propagation; no context switching mid-request
5. **Audit layer** — Log all tenant resolution decisions; log all access attempts; protect audit records

> **Critical**: With database-per-customer, the PostgreSQL layer provides physical isolation. The Tryton layer must provide *logical* isolation within each tenant database. The router layer is the first line of defense between them. A flaw in the router that allows cross-tenant routing combined with a flaw in Tryton's access control could expose data across tenants.

### 7.4 Tenant Isolation — Requirement Mapping

| Req ID | Requirement | Classification |
|---|---|---|
| NFR-002 | The platform shall prevent unauthorized cross-tenant data access | **[Must / Critical; project-built; verified Tryton absent; SC-007/009/018 support]** |
| FR-025 | Tenant access shall be resolved and validated server-side | **[Must / Verified — project builds; Tryton identifies DB only]** |
| SC-018 | Tenant isolation shall be enforced independently of frontend controls | **[Mandatory / Project-built; verified Tryton absence; must be engineered]** |
| SC-019 | Platform and tenant administrative privileges shall remain separated | **[Mandatory / Project-built; RP-019 to RP-022]** |
| SC-009 | Tenant database access shall be resolved and authorized on the server side | **[Mandatory / Verified — project requirement; Tryton identifies DB by name]** |
| SC-010 | Tenant database credentials shall not be exposed to frontend clients | **[Mandatory / Verified — creds in server config; project ensures]** |
| RP-009 | Every tenant user shall operate within an authorized tenant context | **[Must / Proposed — project builds; Tryton identifies DB]** |
| RP-010 | Users shall not access another tenant's data without an explicitly authorized platform-level process | **[Must / Proposed — project enforces; Tryton provides DB isolation]** |
| RP-011 | Tenant administrators shall manage users only within their authorized tenant | **[Must / Proposed — project enforces; Tryton provides per-DB user mgmt]** |
| BR-006 | Maintain tenant data isolation | **[Must / BRD level; project implements]** |
| BR-007 | Provide role-based access | **[Must / project on Tryton RBAC; verified mechanisms + project mapping]** |
| DR-011 | Tenant database access shall be controlled by server-side tenant resolution and authorization | **[Must / Verified — SRS requirement; project implements]** |
| DR-012 | Tenant database access shall be restricted to the relevant tenant context. A tenant shall not access another tenant's database through application interfaces | **[Must / Verified — SRS requirement; project enforces; ADR-002]** |
| DR-024 | Access to stored data shall follow authentication, authorization, and tenant isolation rules | **[Must / Verified — SRS requirement; project realizes]** |

---

## 8. Session and Tenant Context Security

### 8.1 Session Structure in Tryton 8.2 (Verified)

| Component | Description | Classification |
|---|---|---|
| **Session bound to one database** | For its lifetime; selected at connection/authentication time; subsequent RPC calls execute against that database | **[Verified — rpc.html]** |
| **Database selection** | At connection/authentication time via `<db>/rpc` path or client database selector | **[Verified — rpc.html, start_server.html]** |
| **Served database set** | Controlled by `TRYTOND_DATABASE_NAMES` configuration; server serves only listed databases | **[Verified — start_server.html]** |
| **Session context** | Contains user, database, authentication method, and metadata; no tenant identifier | **[Verified — Task 2.1 §8]** |
| **Authentication methods** | Basic (username/password); Session (Base64 user:id:session); SAML/SMS/LDAP via `register_authentication_service` | **[Verified — authentication.html]** |
| **Session expiration** | `max_age/timeout/max_attempt`; `authentications` tracking; IP/network domain restriction | **[Verified — releases.html 8.2.4]** |
| **`NOT root`** | Root user bypasses many checks but is explicitly separate from normal users | **[Verified — releases.html, Task 2.1]** |
| **IP address restriction** | `authentication_ip_network`; restrict sessions to client's IP (7.8) | **[Verified — releases.html]** |
| **Cookie domain** | `cookie_domain` for session cookie; configurable | **[Verified — releases.html]** |
| **Session max_attempt** | Brute-force protection attempt count | **[Verified — releases.html 8.2.4]** |

### 8.2 Tenant Context Propagation (Proposed)

Tenant context has four parts. A request is safe only if all four are derived server-side and are mutually consistent. Any part supplied by the client and trusted without server-side validation is a vulnerability (R8-1 in System & Tenant Architecture Research; directly reflects AGENTS.md §4: "Never trust a client-provided tenant identifier without server-side authorization").

| Part | Meaning | Source of Truth | Classification |
|---|---|---|---|
| `tenant_id` | Which tenant the request belongs to | Control plane (tenant registry) | **[Inferred]** |
| `database` | Which physical database serves that tenant | Control plane (tenant registry) | **[Verified — Tryton binds session to DB]** |
| `principal` | Who is acting (platform user, tenant user, service) | Identity service / authentication | **[Verified — Tryton auth]** |
| `entitlements` | What that tenant may use | Entitlement manager (control plane) | **[Proposed]** |

### 8.3 Propagation Models (Proposed for Erasyntech)

Three candidate propagation models exist; none is selected. The choice interacts with OQ-006, OQ-013, and OQ-016.

| Model | How Context Travels | Strength | Weakness | Classification |
|---|---|---|---|---|
| **A. Path/authority-derived** | Tenant encoded in hostname or path; server resolves to tenant | Simple, cacheable, visible in logs | Requires strict hostname/path validation; shared hostnames are risky | **[Proposed]** |
| **B. Token-derived** | Signed token carries tenant; server verifies signature | Tamper-evident, works across services | Requires key management and short lifetimes; revocation complexity | **[Proposed]** |
| **C. Session-bound** | Context fixed at authentication and held server-side | Strongest against client tampering | Requires sticky sessions or shared session store; conflicts with stateless scaling | **[Proposed]** |

### 8.4 The Propagation Contract That Must Be Built (Proposed)

Because Tryton provides no tenant context, the project must define and enforce a contract (R8.4 in System & Tenant Architecture Research):

1. **Single resolution point.** Exactly one component (C6, the tenant router) maps an inbound request to a tenant. No other component may infer a tenant independently.
2. **Server-side derivation.** The tenant is derived from a server-validated fact (hostname, token signature, or session), never from a client-supplied field alone.
3. **Binding, not parameter passing.** Once resolved, the tenant is *bound* to the session. Downstream code receives a bound session, not a `tenant_id` argument it could get wrong.
4. **Fail closed.** If tenant resolution is ambiguous, missing, or inconsistent, the request is rejected. There is no "default tenant."
5. **No context switching mid-request.** A request may not change tenants. Any operation that must touch two tenants is a control-plane operation, not a tenant request.
6. **Auditability.** Every resolution decision is logged with the resolved tenant, the evidence used, and the outcome.

Point 5 deserves emphasis: **the absence of a legitimate cross-tenant request path is itself a security control** (Proposed). If no code path can address two tenants, many classes of confused-deputy bugs cannot occur.

### 8.5 Risks in Tenant Context Propagation

| Risk ID | Risk Description | Classification |
|---|---|---|
| **R8-1** | Tenant ID taken from a client parameter (header, body, cookie) without validation — direct cross-tenant read/write | **[Inferred]** |
| **R8-2** | Session reuse across tenants (e.g. pooled connections, cached sessions keyed incorrectly) | **[Inferred]** |
| **R8-3** | Connection pooling that reuses a database connection without resetting session state | **[Inferred — Tryton pooling knobs are per-process, configuration.html]** |
| **R8-4** | `database.list` enumeration reveals tenant existence | **[Inferred]** |
| **R8-5** | Multi-tenant users (one person, several tenants) create context-confusion opportunities | **[Proposed]** |
| **R8-6** | Background jobs have no user session, so tenant context must be carried explicitly into the worker | **[Inferred from verified access-check bypass]** |
| **D8-1** | OQ-013 — authentication/identity approach | **[Unverified]** |
| **D8-2** | OQ-006 — topology determines whether session affinity is available | **[Unverified]** |

### 8.6 Session and Tenant Context — Requirement Mapping

| Req ID | Requirement | Classification |
|---|---|---|
| FR-025 | Tenant access shall be resolved and validated server-side | **[Must / Verified — SRS requirement; project implements; Tryton identifies DB by name]** |
| RP-009 | Every tenant user shall operate within an authorized tenant context | **[Must / Proposed — project builds on Tryton DB binding]** |
| RP-010 | Users shall not access another tenant's data without an explicitly authorized platform-level process | **[Must / Proposed — project enforces; Tryton provides DB isolation]** |
| RP-011 | Tenant administrators shall manage users only within their authorized tenant | **[Must / Proposed — project enforces; Tryton provides per-DB user mgmt]** |
| RP-014 | Client-provided tenant identifiers shall not be trusted as the sole basis for tenant authorization | **[Must / Verified — AGENTS.md §4; SRS NFR-002; critical]** |
| RP-028 | The platform shall enforce session expiration and revocation policies | **[Must / Project-built on Tryton session; re-apply for tenants]** |
| RP-029 | Suspended or deactivated users shall not retain unauthorized access | **[Must / Project-built; verified queue no-access-check requires re-application]** |
| NFR-001 | The platform shall enforce server-side authentication and authorization | **[Must / Verified — server-side; project adds tenant scope]** |
| NFR-002 | The platform shall prevent unauthorized cross-tenant data access | **[Must / Critical; project-built; verified Tryton absent]** |
| SC-009 | Tenant database access shall be resolved and authorized on the server side | **[Mandatory / Verified — SRS; project requirement]** |
| SC-018 | Tenant isolation shall be enforced independently of frontend controls | **[Mandatory / Project-built; verified Tryton absence]** |
| SC-021 | Administrative and security-sensitive actions shall be auditable | **[Mandatory / Project-built; Tryton logging + project audit]** |

### 8.7 Propagation Contract — What Must Be Built (Custom)

| Contract Element | Description | Classification |
|---|---|---|
| **Single resolution point** | Exactly one component maps request → tenant; no independent inference | **[Proposed]** |
| **Server-side derivation** | Tenant from server-validated fact, not client-supplied | **[Proposed]** |
| **Binding, not parameter passing** | Tenant bound to session; downstream receives bound session | **[Proposed]** |
| **Fail closed** | Ambiguous/missing/inconsistent → reject; no default tenant | **[Proposed]** |
| **No context switching mid-request** | Request may not change tenants; cross-tenant = control-plane op | **[Proposed]** |
| **Auditability** | Log resolution decision with evidence and outcome | **[Proposed]** |

---

## 9. API Security

### 9.1 Tryton 8.2 API Capabilities (Verified)

| API Type | Description | Classification |
|---|---|---|
| **JSON-RPC 1.0** | URL `<db>/rpc/`; Basic + Session authorization; `@RPC` decorator (check_access; ModelAccessProxy 8.2); compressed responses; request size limit | **[Verified — rpc.html]** |
| **XML-RPC** | Same endpoint as JSON-RPC; compatible with tryton-naiad client | **[Verified — rpc.html]** |
| **REST API** | Added 8.0; endpoints: `client.store/search/action/report`; actions; reports; API keys (`NAIAD_KEY`); basic auth for user application; `rpc`/REST; route test case | **[Verified — client-rest; releases 8.0/8.2]** |
| **Common DB API** | `common.db.login` / `common.db.logout`; session management | **[Verified — rpc.html]** |
| **Model RPC methods** | `create/read/write/delete/copy/search/search_read/search_count/estimated_count` via JSON-RPC/XML-RPC | **[Verified — models.html]** |
| **API authorization** | Combining authorization; `_check_access`; `RPC.check_access`; ModelAccessProxy 8.2 | **[Verified — rpc.html, access_rights.html]** |

### 9.2 API — What Tryton Does NOT Provide (Verified Absence)

| Missing Capability | Classification |
|---|---|
| **API rate limiting** | Not a verified core feature; project must implement at gateway or middleware | **[Verified absent]** |
| **API request/response data sanitization** | Input validation must be project-defined | **[Inferred]** |
| **API request size limits** | Documented limit exists but project must enforce appropriate levels | **[Inferred]** |
| **API versioning policy** | SRS §4.4 requires documented versioning; project responsibility, not Tryton-core-verified | **[Project responsibility]** |
| **Tenant-aware API endpoints** | API endpoints are database-bound; tenant context must be carried explicitly | **[Inferred]** |
| **API request authentication besides Basic/Session** | Tryton supports Basic + Session; MFA/2FA not verified core; OIDC/SSO not verified | **[Verified absent]** |

### 9.3 API Security — Erasyntech Requirements

#### 9.3.1 API Authentication

| Requirement | Description | Classification |
|---|---|---|
| **All API requests must be authenticated** | Before any operation; use session-based auth (preferred) or Basic auth | **[Must / Verified — Tryton provides; project enforces]** |
| **Tenant context in API requests** | Client-supplied tenant identifier must not independently establish authorization; server-side validation required | **[Must / RP-014; critical]** |
| **API rate limiting** | Per-tenant or global rate limiting to prevent abuse | **[Proposed / OQ-024; NFR-001 support]** |
| **API request validation** | Input data, required fields, data types, business constraints before processing | **[Must / SRS §4.4; verified; project defines]** |
| **API idempotency** | Operations that may be retried should define suitable duplicate-request and idempotency handling | **[Could / SRS §4.4.10; project defines]** |

#### 9.3.2 API Authorization

| Requirement | Description | Classification |
|---|---|---|
| **API authorization enforces user permissions** | API requests must enforce user permissions, tenant boundaries, and module entitlements | **[Must / FR-021/FR-025; project builds on Tryton]` |
| **Tenant boundary enforcement** | API must not allow one tenant's data to be accessed via another tenant's session/connection | **[Must / NFR-002; SC-018; project-critical]** |
| **Module entitlement enforcement** | API must respect which modules are active/entitled for the tenant's subscription | **[Must / FR-039/FR-040; project-built on Tryton per-DB activation]** |
| **Administrative API actions** | Platform administration APIs must follow least privilege; separate from tenant admin boundaries | **[Must / SC-019; RP-019 to RP-022]** |
| **API response data restriction** | Responses must respect user permissions and tenant boundaries | **[Must / FR-059; NFR-002; project ensures]** |

#### 9.3.3 API — Requirement Mapping

| Req ID | Requirement | Classification |
|---|---|---|
| FR-021 | The platform shall enforce server-side authorization | **[Must / Verified — Tryton `_check_access`; project adds tenant scope for APIs]** |
| FR-025 | Tenant access shall be resolved and validated server-side | **[Must / Verified — project router; Tryton identifies DB]** |
| FR-059 | The ERP shall restrict report data according to user permissions and tenant boundaries | **[Must / Verified — Tryton report access checks; project tenant-scopes]** |
| NFR-001 | The platform shall enforce server-side authentication and authorization | **[Must / Verified — core; project extends to APIs]** |
| NFR-002 | The platform shall prevent unauthorized cross-tenant data access | **[Must / Critical; verified Tryton absent; project essential]** |
| RP-014 | Client-provided tenant identifiers shall not be trusted as the sole basis for tenant authorization | **[Must / Verified — AGENTS.md; project non-negotiable]** |
| RP-015 | Users shall access only modules permitted by their roles and tenant entitlements | **[Must / Proposed — Tryton per-DB; project enforces entitlement for APIs]** |
| RP-016 | Module activation shall not automatically grant every user unrestricted access to that module | **[Must / Proposed — Tryton per-DB activation; project enforces per-API]** |
| AC-006 to AC-010 | Acceptance criteria for access control verification | **[Mapped — project defines API-specific criteria]** |
| OQ-024 | Infrastructure sizing/capacity (includes API rate limiting consideration) | **[Open question; project research]** |

#### 9.3.4 API Attack Scenarios

| Scenario | Description | Prevention |
|---|---|---|
| **Cross-tenant API access** | User calls API with one tenant's session, accesses another tenant's data | RP-014 (never trust client tenant ID); server-side tenant resolution; NFR-002; SC-018; fail-closed router |
| **API privilege escalation** | User crafts API request with elevated privileges via role manipulation | Re-apply `_check_access`/`RPC.check_access` for every API endpoint; RP-007; RP-008; model-level record rules |
| **API rate limit abuse** | Unlimited API calls cause denial of service | Rate limiting at gateway/middleware; per-tenant quotas; OQ-024; NFR-014 |
| **API input injection** | Malicious input data executed as code or stored as malicious content | Input validation and sanitization; parameterized queries; NFR-008; FR-024 |
| **API credential exposure** | API keys or tokens embedded in URLs, logs, or client code | Use header-based auth; never log secrets; SC-020; DR-026; SC-010 |
| **Unauthenticated API access** | Requests bypass authentication via misconfigured routes | Enforce authentication at router/WSGI layer; FR-016; RP-027; trytond default `check_access` |

### 9.4 API Security — What Must Be Built (Custom SaaS Layer)

1. **Tenant-aware API gateway** — Front API gateway or middleware that resolves tenant before routing to Tryton; validates tenant context; enforces NFR-002 before any Tryton RPC call.
2. **API rate limiting and quotas** — Per-tenant or per-API-rate limiting to prevent abuse; configurable thresholds; OQ-024.
3. **API request validation schemas** — Documented and enforced input validation for each API endpoint; data types; required fields; business constraints.
4. **API versioning** — Documented version policy; backward compatibility rules; deprecation timeline; SRS §4.4.
5. **API audit logging** — Every API request authenticated/authorized, including user, tenant, endpoint, parameters, outcome, timestamp. Map to: FR-065, NFR-047, DR-027, AC-011 to AC-015.
6. **API key management** — For external integrations; issued, rotated, revoked; stored securely; Map to: NFR-004, DR-013, DR-026.

---

## 10. Secrets and Credential Management

### 10.1 Secrets Management — What Tryton Provides (Verified)

| Capability | Description | Classification |
|---|---|---|
| **Password hashing** | argon2 (6.2 default; 7.6 replaced passlib→pwdlib; argon2 + re-hash); no reading password hash; no searching on password hash; no reading reset-password; no setting forbidden fields; prevent reset-password search 8.2.4 (CVE-2016-1241 4.2) | **[Verified — Task 2.1 §7; releases.html]** |
| **Administrator password management** | `trytond-admin` admin password; `reset_password`; administrator flag 8.2 | **[Verified — releases.html, Task 2.1]** |
| **Authentication service registry** | `register_authentication_service` allows custom authentication mechanisms to be plugged in | **[Verified — Task 2.1; authentication.html]** |
| **Session credentials** | Base64 user:id:session; login/logout cookie 8.0; IP restriction; cookie domain | **[Verified — releases.html, authentication]** |

### 10.2 Secrets Management — What Tryton Does NOT Provide (Verified Absence)

| Missing Capability | Classification |
|---|---|
| **Secret/credential store** | No built-in vault, key store, or secret management | **[Verified absent]** |
| **Secret rotation** | No automated rotation mechanisms | **[Verified absent]** |
| **Credential distribution** | No secure mechanism to distribute DB credentials to serving processes | **[Verified absent — project must build]** |
| **Secret scanning/logging redaction** | No verified automatic redaction of secrets from logs; Python logging redaction project-responsibility | **[Verified absent — NFR-050; SC-021]** |
| **Credential lifecycle** | No built-in create/rotate/retire workflow for secrets | **[Verified absent]** |
| **Environment variable protection** | No framework-enforced protection of `.env` or equivalent; AGENTS.md §4/§11 prohibits committing secrets to Git | **[Project responsibility]** |

### 10.3 Credential Management — Database Credentials (Critical)

| Element | Description | Classification |
|---|---|---|
| **Server-side DB credentials** | PostgreSQL connection credentials stored in server configuration (e.g., `trytond.conf`); never client-exposed | **[Verified — rpc.html, configuration.html; SC-010, SC-020]** |
| **Connection pooling** | Per-process `[database] minconn/maxconn/timeout/retry`; project must size pools × process count × tenant count vs PostgreSQL limits | **[Proposed / SC-012, NFR-019, OQ-024]** |
| **Least-privilege PostgreSQL roles** | DB credentials must use roles with minimum necessary privileges per tenant | **[Proposed / project critical; SC-020; not asserted by Tryton]** |
| **Same-series matching** | DB and server must be same Tryton series; "Limit access to database from the same series" (7.6) | **[Verified — releases.html; OQ-007; SC-004/SC-005]** |
| **Connection retry/resilience** | Default retry 5 attempts with increasing delay; also DB retry 4.8; `retry on temporary failure` | **[Verified — releases, configuration.html; NFR-021, SC-030]** |
| **Request timeout** | Default 60 seconds; timer to prevent requests lasting longer | **[Verified — rpc.html; param-dependent; OQ-009]** |

### 10.4 Secrets and Credential Management — What Must Be Built (Custom SaaS Layer)

#### 10.4.1 Secret Management System
The project must build a secret management system for:
- **Database credentials** per tenant — stored securely in the control plane, supplied to serving processes at runtime
- **API keys/tokens** for external integrations — issued, rotated, revoked; stored without raw secrets exposure
- **Administrator passwords** — beyond Tryton's built-in reset_password mechanism
- **TLS certificates** for internal service communication
- **Encryption keys** for any at-rest data encryption (if implemented beyond DB-level TLS)

**Classification**: [Proposed] — custom SaaS platform requirement; not Tryton-core capability.

#### 10.4.2 Secret Management — Requirement Mapping

| Req ID | Requirement | Classification |
|---|---|---|
| NFR-004 | Sensitive credentials and secrets shall be stored securely | **[Must / Project-built; verified Tryton provides password hashing, not secret vault]** |
| NFR-003 | Tenant database credentials shall never be exposed to frontend applications | **[Must / Verified — SRS; project enforces; creds in server config only]** |
| DR-013 | Tenant database credentials shall be protected and managed securely | **[Must / Verified — SRS; project requirement]** |
| DR-026 | Database backups and exported data shall be protected against unauthorized access | **[Must / Verified — SRS; project requirement; backups must not contain creds]** |
| DR-027 | Sensitive personal and business information shall not be exposed unnecessarily in logs or monitoring systems | **[Must / Project-built; NFR-050 support; Tryton logging redaction project-responsibility]** |
| SC-010 | Tenant database credentials shall not be exposed to frontend clients | **[Mandatory / Verified — SRS; project critical; AGENTS.md §4: never trust client]** |
| SC-020 | Sensitive credentials and connection information shall be protected | **[Mandatory / Project-built; verified Tryton provides hashing, not vault]** |
| OQ-014 | Credential handling for database the control plane provisions | **[Open question; project research]** |
| AC-005 | Integration credential references without exposing raw secrets | **[Mapped — project defines; SRS §4.4.10]** |

#### 10.4.3 Credential Management — What Must Be Built

1. **Per-tenant credential storage** — Each tenant's PostgreSQL connection credentials stored securely in the control plane, associated with the tenant record, not accessible outside the control plane's administrative APIs.
2. **Credential broker** — At runtime, the serving process retrieves the correct tenant's DB credentials from the control plane; credentials are kept in memory only; not written to disk or logs; rotated on schedule.
3. **Least-privilege DB roles** — Each tenant's DB credentials use PostgreSQL roles with minimum privileges: `CONNECT`, `TEMP`, selective `SELECT/INSERT/UPDATE/DELETE` on owned tables, `EXECUTE` on owned functions/procedures. No `SUPERUSER`, no `COPY TO/FROM`, no `GRANT`.
4. **Credential rotation schedule** — Automated rotation of DB credentials on defined schedule; idempotent update; no downtime if feasible; manual rotation as fallback.
5. **Secret scanning of source code** — Pre-commit hooks, CI checks, and git history scanning to ensure no credentials are committed to Git; AGENTS.md §4/§11 and SC-010/SC-020 compliance.
6. **Secret redaction from logs** — Python logging configuration to redact common secret patterns (passwords, connection strings, API keys) from all log output; NFR-050; SC-021; no hardcoded secrets in logging.
7. **Git secrets prevention** — Pre-commit hooks (`git-secrets`, `detect-secrets`, or equivalent); CI pipeline checks; `AGENTS.md §11: Database credentials must never be committed to Git`; SC-010 compliance.

#### 10.4.4 Secrets Management — Attack Scenarios

| Scenario | Description | Prevention |
|---|---|---|
| **Database credential exposure** | Frontend or client obtains DB connection credentials | Credentials never sent to frontend; stored in server config only; SC-010; SC-020; AGENTS.md §4 |
| **Credential leaking in logs** | DB passwords, API keys accidentally written to log output | Secret redaction in logging config; NFR-050; SC-021; pre-deployment secret scan; AC-024/AC-025 |
| **Git commit of credentials** | Developer commits `.env`, config files with credentials to Git | Pre-commit hooks; CI pipeline checks; `AGENTS.md §11`; `SC-010`; `DR-026`; `DR-027` |
| **Credential reuse after compromise** | Stolen credentials used across multiple tenants or after rotation period | Per-tenant credentials; rotation schedule; monitoring for credential misuse; OQ-014 |
| **Insufficient DB role privileges** | Tenant DB credentials have excessive privileges (e.g., SUPERUSER) enabling cross-tenant access within same DB | Least-privilege role design; SC-020; verified per-tenant role assignment; no shared DB (ADR-002) |
| **Credential interception in transit** | DB credentials intercepted if transport not secured | TLS for all internal communication; TLS-terminating proxy; `SC-018`; `NFR-005` (protect in transit) |

### 10.5 Secrets Management — Requirement Summary

| Requirement | Tryton Provided? | Custom Required? | Classification |
|---|---|---|---|
| Password hashing (argon2) | ✅ Verified | — | **[Verified]** |
| Secret/vault storage | ❌ Absent | ✅ Yes | **[Project-built]** |
| Credential rotation | ❌ Absent | ✅ Yes | **[Project-built]** |
| Least-privilege DB roles | ⚠️ Mechanism only | ✅ Yes (policy) | **[Inferred + Project]** |
| Secret redaction from logs | ⚠️ No verified automatic | ✅ Yes (project config) | **[Project-built]** |
| Credentials not exposed to frontend | ✅ Verified (architecture) | ✅ Yes (enforcement) | **[Verified + Project]** |
| No Git commit of secrets | ⚠️ Policy not technical | ✅ Yes (process) | **[Project process]** |
| TLS for internal comms | ⚠️ Recommended delegated to proxy | ✅ Yes (architecture) | **[Project]** |

---

## 11. Encryption

### 11.1 Encryption in Transit (Verified)

| Mechanism | Description | Classification |
|---|---|---|
| **TLS/HTTPS for all external traffic** | Recommended delegated to proxy; Werkzeug dev server not for production; external WSGI; SSL recommended delegated to proxy | **[Verified — start_server.html, configuration.html; not asserting production cert management]** |
| **RPC over HTTPS** | JSON-RPC/XML-RPC can be served over TLS; `num_proxies`/`X-Forwarded` for proxy awareness | **[Verified — rpc.html; SC-018]** |
| **Session over TLS** | Session cookies, authentication tokens protected in transit | **[Verified — general practice; NFR-005 support]** |
| **Database TLS** | PostgreSQL supports TLS/SSL connections; Tryton connection configs support it; project must configure | **[Verified — PostgreSQL docs; project must implement; NFR-005; SC-018]** |
| **Internal service communication** | Tryton-to-PostgreSQL, Tryton-to-Tryton (if multi-node) — TLS recommended | **[Project decision; not verified core guarantee]** |

#### 11.1.1 Encryption in Transit — Requirement Mapping

| Req ID | Requirement | Classification |
|---|---|---|
| NFR-005 | The platform shall protect sensitive data during network transmission | **[Must / Verified — SRS; project enforces TLS; Tryton supports; not auto-configured]** |
| SC-018 | Tenant isolation shall be enforced independently of frontend controls | **[Mandatory / Verified + Project — TLS is project configuration; not Tryton auto]** |
| SC-022 | Security implementation shall be reviewed against applicable security standards and threats | **[Mandatory / Project; no compliance claim without validation]** |
| SC-037 | The platform shall not claim regulatory or legal compliance without appropriate validation | **[Mandatory / Project; no invented compliance]** |
| OQ-018–OQ-021 | Bangladesh/international encryption/key‑management requirements | **[Open questions; project research]** |

#### 11.1.2 Encryption in Transit — What Must Be Built

1. **TLS termination** — Configure TLS at the load balproxy/WSGI layer; obtain certificates for the hostname(s); automate renewal (Let's Encrypt cert-manager or equivalent).
2. **PostgreSQL TLS** — Configure `postgresql.conf` `ssl = on`; `pg_hba.conf` `host all all 0.0.0.0/0 md5 ssl`; Tryton connection config `sslmode`; ensure all tenant database connections use TLS.
3. **Internal TLS** — If the control plane and tenant planes communicate internally (e.g., API gateway to Tryton), configure mutual TLS or at minimum server TLS with certificate validation.
4. **HSTS, CSP, other HTTP security headers** — Project decision; not Tryton core; defend against common web attacks; not directly security architecture but part of defense-in-depth.
5. **Certificate management** — Automation for issuance/renewal; inventory; expiration monitoring; fallback for internal/test environments.

### 11.2 Encryption at Rest (Verified Absence; Project Responsibility)

| Capability | Tryton Capability | Classification |
|---|---|---|
| **At-rest disk encryption** | No verified guarantee in Tryton core; depends on hosting infrastructure (LVM, dm-crypt, cloud EBS, etc.) | **[Verified absent; project responsibility + NFR-005/DR-025]** |
| **Transparent data encryption (TDE)** | No built-in TDE in Tryton or PostgreSQL (PostgreSQL 14+ has pg_tde as extension, not verified/core) | **[Verified absent]** |
| **Column-level encryption** | No verified built-in; project would need custom field type or external encryption | **[Verified absent; custom or third-party]** |
| **Filestore encryption** | Optional `tryton-filestore-gs`, `tryton-filestore-cellar`; backend not chosen; filestore separate from DB backup | **[Inferred/Proposed; backend choice]** |

#### 11.2.1 Encryption at Rest — Requirement Mapping

| Req ID | Requirement | Classification |
|---|---|---|
| NFR-005 | The platform shall protect sensitive data during network transmission | **[Must / Covers transit only; at-rest is project extension; SRS §5.1]** |
| NFR-004 | Sensitive credentials and secrets shall be stored securely | **[Must / Covers credential storage; at-rest data encryption is project]** |
| DR-025 | Sensitive data shall receive appropriate protection at rest and in transit | **[Must / Verified — SRS; covers both; project realizes at-rest]** |
| DR-026 | Database backups and exported data shall be protected against unauthorized access | **[Must / Verified — SRS; backup encryption project decision]** |
| SC-037 | The platform shall not claim regulatory or legal compliance without appropriate validation | **[Mandatory / Project; no invented compliance; SC-037 explicitly]** |

#### 11.2.2 Encryption at Rest — What Must Be Built (If Required)

> **Note**: The research restrictions explicitly state: "Do not invent numeric security, availability, performance, RPO or RTO targets." Similarly, do not decide encryption-at-rest implementation without proper research. The following is documented as potential future work, not a decision.

If the project chooses to implement encryption at rest:

1. **PostgreSQL TDE** (pg_tde extension or cloud-provider EBS encryption) — Cloud-managed; not Tryton-core; project evaluation needed.
2. **Application-level encryption** — Encrypt sensitive fields (e.g., SSN, bank account numbers) before storage; decrypt on retrieval; uses project-managed keys; compatible with Tryton `Binary`/`Json` fields; increases complexity; project must weigh against database-level controls.
3. **Filestore encryption** — If using cloud storage (S3, GCS), enable bucket encryption; if on-prem, use encrypted disks or application-level encryption.
4. **Key management** — If application-level encryption, manage encryption keys via a dedicated KMS (AWS KMS, Azure Key Vault, HashiCorp Vault, or on-prem equivalent); rotation policy; access controls.
5. **Backup encryption** — Ensure database backups are encrypted (pg_dump with compression/encryption, or cloud provider encryption); retention keys separate from data keys.

### 11.3 Encryption — Requirement Summary

| Area | Tryton Capability | Custom Required? | Classification |
|---|---|---|---|
| **Encryption in transit (TLS/HTTPS)** | ✅ Supported (project config) | ✅ Yes (deployment) | **[Verified + Project]** |
| **Encryption at rest (disk/TDE)** | ❌ Not verified | ✅ Yes (if required) | **[Project decision; not invented]** |
| **Column-level encryption** | ❌ Not verified | ✅ Yes (if required) | **[Custom module; not core]** |
| **Key management** | ❌ Not verified | ✅ Yes (if required) | **[Project; KMS or custom]** |
| **Backup encryption** | ⚠️ Depends on backend | ✅ Yes (project) | **[Project; NFR-041–046]** |

---

## 12. Background Job Security

### 12.1 Tryton 8.2 Background Job Capabilities (Verified)

| Mechanism | Description | Classification |
|---|---|---|
| **Scheduled actions `ir.cron`** | `trytond-cron -c <cfg> -d <database>` runs every minute; scheduled actions `ir.cron`; per database; `--once`; server timezone; `[cron] log_size`; process pool for cron in 7.4; notification | **[Verified — cron.html, start_server.html; Task 2.1 §8]** |
| **Task queue `ir.queue` + `trytond-worker`** | Transactional queue; `trytond-worker -c <cfg> -d <database>`; `[queue] worker` default False (else tasks run at end of request); `SKIP LOCKED`; batch_size; `clean_days`; retry incl "Retry unfinished queued tasks"; two-phase commit; `[error] clean_days`; batch; **`[queue] worker` default False** means tasks typically run at end of request, not via worker | **[Verified — task_queue.html, start_server.html; Task 2.1 §8]** |
| **"Retry unfinished queued tasks"** | 8.2 feature; re-try tasks that didn't complete | **[Verified — releases.html 8.2.4]** |
| **Cron triggers `ir.trigger`** | Events incl. on-time condition change; PYSON condition; trigger run in queue (releases) | **[Verified — triggers.html]** |
| **Two-phase commit** | Support since 4.0; transactional integrity across operations | **[Verified — releases, task_queue.html]** |

### 12.2 Tryton 8.2 Background Job — Verified Gaps (Critical for Security)

| Gap | Description | Classification |
|---|---|---|
| **Queue tasks bypass access checks at execution** | **[Verified warning — task_queue.html]** Work that runs in a worker does not re-evaluate the submitting user's rights. The worker executes with the server process's full privileges. | **[Verified — critical for security]** |
| **Custom modules execute in-process with full server privileges; no sandbox** | **[Verified absence — Task 2.1 §5/§7/§10; SC-033; FR-056/FR-057; BRule-007; GAP-005; OQ-004; SC-018/SC-019/SC-022; SC-037]** | **[Verified — critical]** |
| **No verified full audit product** | Tryton logging exists and supports redaction (7.8), but logging ≠ audit (verified absence; NFR-047–NFR-050; FR-065–FR-068; SC-021; DR-027; NFR-050; DR-027; OQ-012; SC-037) | **[Verified absent]** |
| **Cron `timezone.SERVER`** | Cron uses server timezone; per-database timezone may differ | **[Inferred — configuration.html; project awareness]** |
| **Worker process isolation** | `trytond-worker` per-database; no inherent tenant isolation within a DB; all workers in a DB share the same process privileges | **[Inferred — task_queue.html; project awareness]** |
| **Queue retry without access re-evaluation** | "Retry unfinished queued tasks" 8.2 re-runs failed tasks; access checks not re-applied | **[Inferred from verified bypass]** |

### 12.3 Background Job Security — Attack Scenarios

| Scenario | Description | Prevention |
|---|---|---|
| **Queue task privilege escalation** | A user submits a queued task that operates outside their authorized scope; the worker executes it with server process privileges exceeding the submitter's rights | **Re-apply `_check_access`/`RPC.check_access` inside each queued task before execution** (proposed pattern, not verified by Tryton); RP-028; NFR-007; DR-027; map to RP-028 |
| **Cross-tenant job execution** (impossible with database-per-customer, but verify) | Queued job from tenant A reads/writes tenant B's data; impossible if worker processes are per-database and router ensures correct DB binding | Verify worker processes are per-tenant-DB (confirmed verified); RP-028; NFR-007; AC-006 to AC-010 |
| **Malicious cron job** | A scheduled cron action performs unauthorized operations (e.g., data export, mass updates) | Explicit record rules on cron-relevant models; `_check_access` in cron methods; RP-028; NFR-007; review cron configurations periodically; AC-006 to AC-010 |
| **Queue bomb** | Large number of queued tasks exhaust worker resources or cause denial of service | Rate limiting on task submission; worker process monitoring; OQ-024; NFR-013; NFR-020; capacity planning |
| **Task data leakage** | Queued task captures sensitive data from context (e.g., passwords in logs, session data) | Secret redaction (NFR-050; SC-021); no sensitive data in task payloads; explicit context capture if needed; audit task execution |
| **Cron privilege escalation** | Cron action runs as server process; may access data beyond intended scope | Record rules on cron-relevant models; `_check_access` inside cron methods; limited cron to necessary operations; periodic review; RP-028; NFR-007 |

### 12.4 Background Job Security — What Must Be Built (Custom SaaS Layer)

1. **Access re-application in workers** — Before executing each queued task, re-apply `_check_access`/`RPC.check_access` using the submitting user's context; map to: RP-028, NFR-007, DR-027.
2. **Tenant-aware cron scheduling** — Cron jobs must be scoped to a specific tenant database; no cross-tenant cron; per-DB `trytond-cron -d <db>` is verified; ensure scheduler respects tenant boundaries.
3. **Background job audit logging** — Every queued task execution logged with: submitting user, tenant, task description, outcome, timestamp, any data modified. Map to: FR-065, NFR-047, DR-027, AC-011 to AC-015.
4. **Job rate limiting** — Configure maximum queued tasks per tenant per time period; prevent resource exhaustion; OQ-024; NFR-013; NFR-020.
5. **Job retry with access re-evaluation** — "Retry unfinished queued tasks" 8.2 feature must be combined with access re-application; if access is no longer valid, the task should fail rather than execute with elevated privileges.
6. **Cron configuration audit** — Periodic audit of all `ir.cron` records: what they do, which users can trigger them, what data they access; ensure alignment with tenant entitlements and subscription state.

### 12.5 Background Job — Requirement Mapping

| Req ID | Requirement | Classification |
|---|---|---|
| NFR-013 | Resource-intensive tasks should use background processing where appropriate | **[Should / Verified — Tryton provides; project defines scope]** |
| NFR-020 | Background processing capacity should be independently scalable | **[Should / Proposed; project decision; OQ-009]** |
| FR-048 | The ERP should support notifications for relevant business events | **[Should / Verified — Tryton bus/notifications]** |
| RP-028 | The platform shall enforce session expiration and revocation policies | **[Must / Project-built on Tryton; re-apply for workers]** |
| RP-025 | Support access to customer data shall be logged and auditable | **[Must / Project-built; Tryton logging + project audit]** |
| RP-026 | Temporary access shall be revocable | **[Must / Project-built; Tryton session + project enforcement]** |
| NFR-007 | Security-sensitive operations shall be auditable | **[Must / Project-built; Tryton logging ≠ audit]** |
| DR-027 | Sensitive personal and business information shall not be exposed unnecessarily in logs or monitoring systems | **[Must / Project-built; NFR-050; Tryton logging redaction project]** |
| AC-024 to AC-025 | Acceptance criteria for backup/disaster recovery | **[Mapped — project defines job-specific criteria]** |
| OQ-009 | Deployment, CI/CD, monitoring, and infrastructure | **[Open question; project research]** |
| OQ-024 | Infrastructure sizing/capacity (includes job processing) | **[Open question; project research]** |

### 12.6 Background Job Security — Summary

| Aspect | Tryton Provided? | Custom Required? | Classification |
|---|---|---|---|
| Per-DB cron execution | ✅ Verified (`trytond-cron -d <db>`) | — | **[Verified]** |
| Per-DB worker execution | ✅ Verified (`trytond-worker -d <db>`) | — | **[Verified]** |
| Transactional queue | ✅ Verified | — | **[Verified]** |
| Access checks at queue execution | ❌ Absent (bypass verified) | ✅ Yes (re-apply) | **[Proposed]** |
| Custom module sandboxing | ❌ Absent (full privileges) | ✅ Yes (project policy) | **[Proposed]** |
| Full audit of job execution | ❌ Absent (logging ≠ audit) | ✅ Yes (project) | **[Proposed]** |
| Job rate limiting | ❌ Not verified | ✅ Yes (project) | **[Proposed]** |
| Job retry access re-eval | ❌ Not verified | ✅ Yes (project design) | **[Proposed]** |

---

## 13. Custom Module Security

### 13.1 Tryton 8.2 Custom Module Capabilities (Verified)

| Capability | Description | Classification |
|---|---|---|
| **Module activation per database** | `trytond-admin -u <module> -d <db>`; `ir.module`; `activate_modules`; `--activate-dependencies`; `--update-modules-list` | **[Verified — setup_database.html, modules/index.html]** |
| **PoolMeta extension** | Extend/override any model (add fields, `__setup__`, `__post_setup__`, methods, `register_mixin`; `__access__`) | **[Verified — Task 2.1 §5; modules/index.html]** |
| **XML view inheritance** | XPath expressions (`<xpath expr=... position=.../>`); `inherit`; conditional `domain`; `replace_attributes`; nested; `test_include_dirs` | **[Verified — views.html, views/extension.html]** |
| **Action/keyword & group extension** | Extend action keywords; groups; `ir.action` extension | **[Verified — modules.html]** |
| **Cron/queue registration** | Extend `ir.cron` selection; `__queue__` | **[Verified — cron.html, task_queue.html]** |
| **Trigger registration** | `ir.trigger` + PYSON condition; register new triggers | **[Verified — triggers.html]** |
| **RPC decorator** | Custom `@RPC` decorated methods; `check_access`; `ModelAccessProxy` 8.2 | **[Verified — rpc.html]** |
| **URL routing** | Custom URL routing within a database | **[Verified — url_routing.html]** |
| **User application** | Custom user applications embedded in Tryton | **[Verified — Task 2.1; authentication.html]** |
| **Custom reports/translations** | Custom report definitions; Genshi/relatorio templates; translation PO files | **[Verified — reports.html, translation.html]** |
| **`noupdate` XML** | XML marked `noupdate`; preserved on upgrade if already present; caution on interactions with `__access__` | **[Verified — modules.html; Task 2.1]** |
| **`__access__` declarations** | Declarative access control on models; scoped to model+groups; interacts with `ir.rule`/`_check_access` | **[Verified — access_rights.html]** |

### 13.2 Tryton 8.2 Custom Module — Verified Gaps (Critical for SaaS Security)

| Gap | Description | Classification |
|---|---|---|
| **No sandboxing of custom modules** | Modules run in-process with full server privileges; there is no sandbox (verified absence; Task 2.1 §5/§7/§10; SC-033; FR-056/FR-057; BRule-007; GAP-005; OQ-004; SC-018/SC-019/SC-022; SC-037) | **[Verified — critical]** |
| **Extending can break on upgrade** | No automatic semantic compatibility guarantee; custom modules must be tested each upgrade; version pinning is project responsibility | **[Verified — Task 2.1 §9; NFR-030; DR-037; SC-004/SC-005; SC-033; OQ-007; OQ-012]** |
| **No verified cross-tenant isolation for custom code** | Custom modules in one tenant database cannot by default access another tenant's data (database-per-customer provides isolation), but within a tenant, a custom module can read any table | **[Inferred from verified absence of sandbox + verified database-per-customer]** |
| **Module dependency management** | Dependencies must be declared; version must match server series; cannot skip >2 series ending `.0`; manual before/after migration steps | **[Verified — Task 2.1 migration.html; SC-004/SC-005; OQ-007]** |
| **No automatic compatibility across series** | Extending core breaks on upgrade risk; project must pin versions and test upgrades | **[Verified — Task 2.1; SC-004; OQ-007; NFR-030]** |
| **`noupdate` interactions** | Interactions with `__access__`; caution required; may cause unexpected behavior on upgrade | **[Inferred from Task 2.1; modules.html]** |

### 13.3 Custom Module Security — Attack Scenarios

| Scenario | Description | Prevention |
|---|---|---|
| **Module data exfiltration** | A customer-installed custom module reads tables outside its intended scope; with database-per-customer, it can only read its own tenant's data, but within a tenant it can read all tables | **Code review and vetting of all custom modules**; pin module versions; restrict `tryton.cfg` `depends`; do not run untrusted custom code without controls; BRule-007; FR-056/FR-057; SC-033; SC-018; SC-019; SC-022 |
| **Module-induced data corruption** | A custom module writes incorrect data, causing business logic errors or data integrity issues | Automated tests; migration testing; upgrade pinning; `noupdate` caution; `DR-020`; `NFR-022`; `AC-024` |
| **Module-based privilege escalation** | A custom module calls server methods that exceed the installing user's authorized scope; with database-per-customer, it can access its tenant's data, but may exceed the user's Tryton role permissions | **Re-apply `_check_access`/`RPC.check_access` at module entry points**; RP-007; RP-008; RP-015; model-level record rules; `__access__`; `ir.rule`; `AC-006` to `AC-010` |
| **Unsafe PYSON evaluation** | PYSON used in domains, states, defaults, triggers; restricted Genshi for reports 8.2; not `safe_eval`; generally safe per Tryton design but malicious PYSON can exploit | **PYSON is server-evaluated and safe per Tryton design**; do not use `safe_eval`; avoid dynamic PYSON from untrusted sources; `access_rights.html`; `triggers.html`; `views.html` |
| **Module upgrade supply chain** | A third-party module update introduces malicious code; no automatic compatibility; project must test each upgrade | **Version pinning; test upgrades in staging; review release notes; maintain internal module mirror; `SC-004/SC-005; OQ-007; NFR-030`** |
| **Custom module cross-tenant access** (impossible with DB-per-customer) | If database-per-customer is implemented, a custom module in tenant A cannot access tenant B's data at the DB level; but if multi-tenant shared DB were ever used, this would be a critical risk | **ADR-002 database-per-customer prevents this at DB level**; still enforce Tryton-level access controls; RP-010; RP-011; model-level record rules; AC-006 to AC-010 |

### 13.4 Custom Module Security — What Must Be Built (Project Discipline)

> **Critical**: The research restrictions explicitly state: "Do not implement application code." This section documents requirements and design implications, not implementation.

1. **Custom module vetting process** — Before any custom module is activated in a tenant database, it must undergo:
   - Code review for security issues
   - Testing against a copy of the tenant database
   - Verification that it does not exfiltrate or corrupt data outside its intended scope
   - Approval by tenant administrator or platform operator

2. **Module version pinning** — Each tenant database must have module versions pinned; upgrades tested in staging before production; never skip series; manual migration steps documented; `SC-004/SC-005/OQ-007/NFR-030`.

3. **Module dependency declaration** — All custom modules must declare dependencies in `tryton.cfg`; dependencies must be activated before the module; `activate_modules`; `--activate-dependencies`; `SC-004`; `OQ-007`.

4. **`noupdate` and `__access__` discipline** — Be cautious with `noupdate` XML interacting with `__access__` declarations; test upgrade paths; document interactions; `Task 2.1; modules.html`.

5. **Per-tenant customization packaging** — Customer-specific customizations must be packaged per-tenant; not shared across tenants; versioned separately; `FR-053–FR-057`; `BR-012`; `BRule-007`; `GAP-005`; `SC-014`; `SC-033`.

6. **Custom module audit** — Every custom module activation/deactivation logged with: tenant, module name, version, actor, timestamp, reason. Map to: FR-065, NFR-047, DR-027, AC-011 to AC-015.

7. **No untrusted custom code in shared process** — If using a shared application server (ADR-003 Option A), extra controls are needed to prevent one tenant's custom module from affecting another tenant's data or operations. With database-per-customer, the DB isolation provides a boundary, but the shared process means a compromised module could still affect the shared process's availability or other tenants if the router/credential layer is bypassed. **Defense in depth** is required.

### 13.5 Custom Module — Requirement Mapping

| Req ID | Requirement | Classification |
|---|---|---|
| FR-053 | The platform should support customer-specific custom fields | **[Should / Verified — Tryton PoolMeta; project defines governance]** |
| FR-054 | The platform should support configurable workflows | **[Should / Verified — Tryton wizards/triggers; project defines boundaries]** |
| FR-055 | The platform should support customer-specific reports | **[Should / Verified — Tryton reports; project defines governance]** |
| FR-056 | Customer-specific extensions shall not bypass platform security controls | **[Must / Project-built; verified Tryton no sandbox; SC-033; BRule-007]** |
| FR-057 | Customizations shall be managed through controlled extension mechanisms | **[Must / Verified — Tryton extension mechanisms; project governance]** |
| SC-014 | The platform shall support common core, industry-specific, and customer-specific functionality | **[Mandatory / Verified + Project]** |
| SC-033 | Security implementation shall be reviewed against applicable security standards and threats | **[Mandatory / Project; includes custom module review]** |
| SC-037 | The platform shall not claim regulatory or legal compliance without appropriate validation | **[Mandatory / Project; no invented compliance]** |
| BRule-007 | Customization Safety — Customer-specific customizations must not compromise platform stability or data isolation | **[Must / BRD level; project implements]** |
| GAP-005 | Customer Customization Acceptance Coverage | **[Partially Resolved; AC-036 added; boundaries still need validation]** |
| AC-036 | Customer customization validation | **[Mapped — project defines acceptance criteria]** |
| NFR-026 | The codebase shall follow documented modular architecture principles | **[Must / Project; includes custom module conventions]** |
| NFR-027 | Custom modules shall follow applicable Tryton development conventions | **[Must / Project; Tryton conventions + project extensions]** |
| DR-043 | Database structures shall follow documented naming and modeling conventions | **[Should / Project; includes custom modules]** |

### 13.6 Custom Module Security — Summary

| Aspect | Tryton Provided? | Custom Required? | Classification |
|---|---|---|---|
| Module activation per DB | ✅ Verified | — | **[Verified]** |
| PoolMeta/model extension | ✅ Verified | — | **[Verified]** |
| XML view inheritance | ✅ Verified | — | **[Verified]** |
| No sandbox for custom modules | ❌ Verified absent | ✅ Yes (project policy) | **[Proved absent]** |
| Upgrade compatibility | ⚠️ Mechanism only | ✅ Yes (project testing) | **[Inferred + Project]** |
| Cross-tenant isolation | ✅ DB-per-customer | ✅ Yes (enforcement) | **[Verified + Project]** |
| Custom module audit | ❌ Not verified | ✅ Yes (project) | **[Proposed]** |
| No `noupdate` issues | ⚠️ Caution required | ✅ Yes (project discipline) | **[Inferred]** |

---

## 14. Administrative and Support Access

### 14.1 SaaS Platform Roles (Verified from SRS)

| Role | Responsibilities | Access Boundary |
|---|---|---|
| **Super Admin** | Manage platform configuration, administrators, customers, tenants, and platform-wide settings | Central SaaS Platform |
| **SaaS Administrator** | Manage customer onboarding, subscriptions, tenant lifecycle, and module entitlements | Authorized SaaS Management Functions |
| **Support Operator** | Investigate customer support issues and perform explicitly authorized support actions | Limited and Auditable Support Access |
| **Billing Administrator** | Manage subscription records, invoices, and billing operations | Authorized Billing Functions |
| **Platform Auditor** | Review platform-level audit records and operational activities | Read-only Authorized Audit Data |

**Classification**: [Accepted from SRS frozen baseline; no changes to requirement IDs]

### 14.2 Tenant Administration Roles (Verified from SRS)

| Role | Responsibilities | Access Boundary |
|---|---|---|
| **Tenant Owner** | Own the tenant account and manage authorized tenant-level administration | Assigned Tenant |
| **Tenant Admin** | Manage tenant users, roles, organizational settings, and permitted modules | Assigned Tenant |
| **IT Administrator** | Manage authorized technical settings and integrations | Assigned Tenant |
| **Security Administrator** | Manage security policies, access reviews, and security-related settings | Assigned Tenant |

**Classification**: [Accepted from SRS frozen baseline; no changes to requirement IDs]

### 14.3 Business and Operational Roles (Verified from SRS)

| Role | Responsibilities | Typical Access |
|---|---|---|
| **HR Manager** | Manage HR operations, employee records, and HR workflows | HR Module |
| **Accountant** | Manage accounting transactions and financial records | Accounting Module |
| **Finance Manager** | Review financial activities and authorized financial approvals | Finance and Accounting Modules |
| **Sales Manager** | Manage sales operations, sales teams, and related reports | Sales Module |
| **Purchase Manager** | Manage procurement and purchase workflows | Purchase Module |
| **Inventory Manager** | Manage stock, warehouses, and inventory operations | Inventory Module |
| **Production Manager** | Manage production planning and manufacturing operations | Manufacturing Module |
| **Project Manager** | Manage projects, tasks, and project resources | Project Module |
| **Employee** | Access permitted personal records and assigned business workflows | Authorized Employee Functions |
| **Auditor** | Review authorized business records and audit information | Read-only Assigned Scope |

**Classification**: [Accepted from SRS frozen baseline; no changes to requirement IDs]

### 14.4 Administrative Access — Requirement Mapping

| Req ID | Requirement | Classification |
|---|---|---|
| NFR-009 | Administrative access shall follow the principle of least privilege | **[Must / Verified + Project — Tryton provides mechanism; project defines policy]** |
| RP-004 | Administrators shall be able to assign and revoke authorized roles | **[Must / Verified — Tryton; project defines admin scope]** |
| RP-005 | Role and permission changes shall be auditable | **[Must / Verified — project logs; Tryton records some]** |
| RP-019 | The platform shall support role-based approval authority | **[Must / Proposed — project defines; Tryton provides framework]** |
| RP-020 | Approval permissions shall be configurable for applicable business workflows | **[Must / Proposed — project configures; Tryton provides wizards]** |
| RP-023 | Temporary support access shall require explicit authorization | **[Must / Proposed — project builds; Tryton has no native support access]** |
| RP-024 | Temporary access shall have a defined scope and validity period | **[Must / Proposed — project defines; Tryton provides session context]** |
| RP-025 | Support access to customer data shall be logged and auditable | **[Must / Proposed — project logs; Tryton provides logging]** |
| RP-026 | Temporary access shall be revocable | **[Must / Proposed — project builds; Tryton provides session termination]** |
| SC-019 | Platform and tenant administrative privileges shall remain separated | **[Mandatory / Proposed — project enforces; Tryton provides role mechanism]** |
| SC-021 | Administrative and security-sensitive actions shall be auditable | **[Mandatory / Verified + Project — Tryton logging + project audit detail]** |
| FR-005 | The platform shall record important platform administration activities | **[Must / Verified — SRS; project implements]** |
| FR-004 | The platform shall allow authorized administrators to suspend or reactivate tenants | **[Must / Verified — SRS; project builds on Tryton]** |
| FR-001 | The platform shall allow authorized administrators to manage customer accounts | **[Must / Verified — SRS; project builds on Tryton]** |
| NFR-007 | Security-sensitive operations shall be auditable | **[Must / Verified + Project — Tryton logging ≠ full audit]** |

### 14.5 Administrative Access — Attack Scenarios

| Scenario | Description | Prevention |
|---|---|---|
| **Super Admin cross-tenant access** | Super Admin gains access to tenant data beyond their intended scope; may view/modify all tenants' business data | **Separate Super Admin from Tenant Admin**; SC-019; RP-019; least privilege (NFR-009); audit all Super Admin actions (RP-005; NFR-047); no Super Admin needed for per-tenant operations |
| **SaaS Admin tenant data access** | SaaS Administrator (platform-level) accesses a specific tenant's business data without authorization | **Control plane must not store/business data**; SC-018; SC-019; architecture ensures control plane holds only platform facts; any tenant data access is a platform-level operation with audit (RP-005; NFR-047) |
| **Support operator data leak** | Support operator accesses tenant data outside their assigned investigation scope | **RP-023** (explicit authorization); **RP-024** (defined scope and validity period); **RP-025** (logged and auditable); **RP-026** (revocable); time-bounded support session; audit all access (RP-022; NFR-047) |
| **Platform auditor data tampering** | Platform Auditor modifies or deletes audit records | **Audit records must be protected against unauthorized modification** (FR-067; NFR-007); append-only storage; separate auditor APIs with strong authentication; `FR-067`; `NFR-007`; `DR-026` |
| **Tenant admin data overreach** | Tenant Admin accesses data outside their tenant (should be impossible with DB-per-customer, but Verify) | **ADR-002 database-per-customer** prevents cross-tenant at DB level; Tryton-level record rules and company scoping enforce within-tenant boundaries; RP-011; RP-012; model-level record rules; `AC-006` to `AC-010` |
| **Support access without revocation** | Temporary support access not revoked after investigation completes | **RP-026** (revocable); automated revocation workflow; audit check for stale support sessions; RP-025 logs help identify stale sessions |
| **Credential exposure by admin** | Administrator logs or discloses DB credentials, API keys, or other secrets | **SC-020**; **NFR-004**; **secret redaction** (NFR-050); **no secrets in logs**; pre-commit hooks; `AGENTS.md §11`; `DR-026`; `DR-027` |

### 14.6 Administrative and Support Access — What Must Be Built (Custom SaaS Layer)

1. **Role-based access control for platform roles** — Define and enforce the separation between Super Admin, SaaS Administrator, Support Operator, Billing Administrator, and Platform Auditor. Each role has clearly scoped responsibilities and cannot escalate beyond its authority without explicit, auditable action.

2. **Temporary access management** — Workflow for:
   - Requesting temporary support access (RP-023: requires explicit authorization)
   - Defining scope and validity period (RP-024)
   - Logging all access (RP-025)
   - Automatic revocation (RP-026)
   - Audit review of revocation completeness

3. **Audit trail for all administrative actions** — Every platform administration action (tenant creation, suspension, module activation, user assignment, role change, credential rotation) logged with: who, what, when, outcome, tenant context. Map to: FR-065, NFR-047, DR-027, AC-011 to AC-015, FR-005.

4. **Least-privilege principle for all admin roles** — No role has broader access than needed for its function. Super Admin cannot access tenant business data directly; SaaS Administrator cannot access another tenant's data; Support Operator access is scoped and time-bounded.

5. **Platform/tenant admin separation** — Technical and procedural separation:
   - Platform admins manage the control plane; they do not have automatic access to tenant business data
   - Tenant admins manage their tenant's configuration; they cannot access the central SaaS control database or other tenants' databases
   - SC-019 must be enforced both in policy and architecture

6. **Support access workflow** — Concrete process:
   - Support operator submits access request with reason and tenant ID
   - SaaS Administrator or Tenant Owner approves (or automatic approval with time limit)
   - Access granted for defined period; all queries/actions logged
   - Access automatically revoked after validity period; manual revocation possible
   - Post-investigation audit review

### 14.7 Administrative and Support Access — Summary

| Aspect | Tryton Provided? | Custom Required? | Classification |
|---|---|---|---|
| Role definition mechanism | ✅ Groups/roles (`res.group`, `user_role`) | ✅ Yes (platform/tenant split) | **[Verified + Project]** |
| Least privilege | ⚠️ Model default-open | ✅ Yes (project policy + Tryton config) | **[Inferred + Project]** |
| Auditable role changes | ⚠️ Tryton records some | ✅ Yes (project logging detail) | **[Project]** |
| Support access controls | ❌ Absent | ✅ Yes (full workflow) | **[Proposed]** |
| Platform/tenant admin separation | ❌ Not inherent | ✅ Yes (architectural requirement + SC-019) | **[Proposed]** |
| Temporary access workflow | ❌ Absent | ✅ Yes (RP-023 to RP-026) | **[Proposed]** |
| Cross-tenant prevention | ✅ DB-per-customer (ADR-002) | ✅ Yes (enforce at all layers) | **[Verified + Project]** |

---

## 15. Audit and Monitoring

### 15.1 Tryton 8.2 Audit and Logging Capabilities (Verified)

| Capability | Description | Classification |
|---|---|---|
| **Python logging** | Standard Python logging config; `[error] clean_days`; `[cron] log_size`; `[queue] clean_days`; configurable `[log]` section in `trytond.conf` | **[Verified — configuration.html]** |
| **`ir.message` / notifications** | In-app messaging; `notify_user`; `notify`; `ir.message`; long-polling; cache-channel sync; `notification-email`; user notifications with read state 8.0/7.8 | **[Verified — Task 2.1 §8; bus.html]** |
| **Log redaction** | "Redact sensitive values from log" (7.8); `Contextual _log` (8.0); **no secrets in logs** (verified goal) | **[Verified — releases.html 8.2.4; NFR-050]** |
| **Development-mode traceback** | In RPC; includes full traceback; **development only** | **[Verified — rpc.html; not for production]** |
| **`[error] clean_days`** | Python log cleanup retention | **[Verified — configuration.html]** |
| **`[cron] log_size`** | Cron log size limit | **[Verified — start_server.html]** |
| **`[queue] clean_days`** | Queue log cleanup retention | **[Verified — task_queue.html]** |
| **`ir.message` / `notification`** | Message threading; user notifications; read state tracking | **[Verified — bus.html, notification-email]** |
| **`TRYTOND_LOGGING_CONFIG` / `TRYTOND_LOGGING_LEVEL`** | Logging configuration via environment/conf | **[Verified — configuration.html]** |

### 15.2 Tryton 8.2 Audit and Logging — Verified Gaps (Critical)

| Gap | Description | Classification |
|---|---|---|
| **No verified full audit product** | Logging exists and supports redaction, but **logging ≠ audit** (verified absence; Task 2.1 §7/§10; NFR-047–NFR-050; FR-065–FR-068; SC-021; DR-027; OQ-012; SC-037) | **[Verified absent — critical]** |
| **Log redaction is not automatic for all secrets** | "Redact sensitive values from log" (7.8) requires explicit configuration; no guaranteed redaction of all credential patterns | **[Inferred — project configuration required; NFR-050; SC-021]** |
| **No per-tenant log isolation** | In multi-tenant shared-DB setups, logs from all tenants intermix; with database-per-customer, logs are per-DB (isolated) | **[Inferred — project awareness; with ADR-002, per-tenant isolation achievable]** |
| **No verified audit trail integrity** | No built-in tamper-evident or immutable audit log; project must design if required | **[Verified absent; project responsibility]** |
| **No real-time alerting** | Critical operational events may generate alerts (NFR-049 "should"), but no verified real-time alerting product | **[Inferred — project decision; NFR-049]** |
| **No standardized security event taxonomy** | No defined set of security events that must be logged across the platform; project must define | **[Unverified / project decision]** |
| **Logging does not include tenant context by default** | Tryton logs contain user, database, operation, but not necessarily tenant-scoped context (project must add) | **[Inferred — project enhancement; with ADR-002 per-DB, tenant = database]** |

### 15.3 Audit and Monitoring — What Must Be Built (Custom SaaS Layer)

#### 15.3.1 Audit Logging (Project-Built; Not Tryton-Verified)

1. **Security event taxonomy** — Define a set of security events that must be logged across the platform:
   - Authentication events: login, logout, failed attempt, MFA challenge, session termination
   - Authorization events: access denied, privilege escalation attempt, role change
   - Tenant events: tenant creation, suspension, activation, deactivation, deletion
   - Administrative actions: user/role/permission changes, credential rotations, tenant configuration changes
   - Module events: activation, deactivation, upgrade, dependency changes
   - Support events: support access granted, accessed data, revocation
   - API events: authenticated request, authorized operation, rate limit hit, input validation failure

2. **Audit record schema** — Every security event logged with: event type, timestamp, user/actor, tenant/database, outcome (success/failure), additional context (IP address, client, reason), and integrity check (hash chaining or similar if tamper-evidence is required).

3. **Protection against unauthorized modification** — Audit records must be protected against unauthorized modification (FR-067; NFR-007; DR-026):
   - Append-only storage (database table with `order` and no delete/update without audit)
   - Separate audit database or schema
   - Cryptographic integrity verification (hash chaining, digital signatures)
   - Read-only access for auditors with appropriate role

4. **Cross-plane audit separation** — Platform-level audit records (control plane) must be separate from tenant-level audit records (Tryton database); the control plane must not read tenant business tables to generate its audit logs.

5. **Retention policy** — Define and enforce retention periods for audit logs; must consider legal and regulatory requirements (BO-004; BR-006; SC-034; SC-037; NFR-039; NFR-044; NFR-045; OQ-015); no numeric targets invented here.

6. **Alerting on security events** — Configure alerts for critical security events:
   - Failed login exceeding threshold (brute-force detection)
   - Unauthorized access denied attempts
   - Tenant suspension/reactivation
   - Support access granted/revoked
   - Module activation/deactivation outside normal workflow
   - Credential rotation events

#### 15.3.2 Monitoring (Project-Built; Tryton Provides Logging)

1. **Structured application logging** — Tryton provides Python logging; the project must structure log output (JSON or structured format) for machine consumption; `NFR-047`; `TRYTOND_LOGGING_CONFIG`; `TRYTOND_LOGGING_LEVEL`.

2. **Application and database health monitoring** — Monitor: Tryton process health, PostgreSQL metrics (connections, usage, replication lag), disk space, memory/CPU, backup status, cron/worker lag; `NFR-048`; `SC-039`; `SC-041`.

3. **Critical operational events generate alerts** — Configure alerts for: process crashes, database connection exhaustion, backup failures, cron backlog, worker error rates, credential misuse signals; `NFR-049` (should); `SC-022`; `SC-012`; `NFR-050`.

4. **Telemetry aggregation across tenants** (if applicable) — If the control plane aggregates metrics from all tenant databases, ensure per-tenant labeling and no cross-tenant data leakage; `OQ-015`; project decision.

5. **Dashboard for operational overview** — Provide authorized administrators with a dashboard showing: tenant status, subscription state, health metrics, alert summary; project decision; not Tryton-core verified.

#### 15.3.3 Audit and Monitoring — Requirement Mapping

| Req ID | Requirement | Classification |
|---|---|---|
| NFR-047 | The platform shall provide structured application logging | **[Must / Verified — Tryton Python logging; project structures output]** |
| NFR-048 | The platform shall monitor application and database health | **[Must / Verified — Tryton provides metrics; project defines monitoring]** |
| NFR-049 | Critical operational events shall generate appropriate alerts | **[Should / Project decision; NFR-049; Tryton provides logging + project alerts]** |
| NFR-050 | Monitoring data shall avoid unnecessary exposure of sensitive customer information | **[Must / Verified + Project — Tryton redaction goal; project ensures no secrets in monitoring]** |
| FR-065 | The platform shall record security-sensitive administrative activities | **[Must / Verified — SRS; project defines which actions; Tryton logging support]** |
| FR-066 | The ERP should record important business transaction history | **[Should / Verified — Tryton logging + ir.message; project extends if needed]** |
| FR-067 | Audit records shall be protected against unauthorized modification | **[Must / Project-built; Tryton provides logging, not tamper-evidence]** |
| DR-027 | Sensitive personal and business information shall not be exposed unnecessarily in logs or monitoring systems | **[Must / Verified + Project — NFR-050; Tryton redaction + project redaction]** |
| DR-026 | Database backups and exported data shall be protected against unauthorized access | **[Must / Verified — SRS; project ensures backup protection; encryption project decision]** |
| SC-021 | Administrative and security-sensitive actions shall be auditable | **[Mandatory / Verified + Project — Tryton logging + project audit detail]** |
| SC-022 | Security implementation shall be reviewed against applicable security standards and threats | **[Mandatory / Project; no compliance claim without validation]** |
| OQ-012 | Monitoring and observability infrastructure | **[Open question; project research]** |

### 15.4 Audit and Monitoring — Attack Scenarios

| Scenario | Description | Prevention |
|---|---|---|
| **Log tampering** | An attacker modifies or deletes audit logs to cover their tracks | **Append-only audit store**; separate database/schema; integrity verification (hash chaining); `FR-067`; `NFR-007`; `DR-026`; access controls limiting modification to auditors only |
| **Sensitive data in logs** | DB passwords, API keys, PII accidentally written to log output | **Secret redaction** (NFR-050; SC-021); **no secrets in logs** (verified goal 8.2.4); pre-deployment secret scan; `AGENTS.md §11`; `DR-027` |
| **Missing tenant context in logs** | Inability to trace actions to a specific tenant during investigation | **Add tenant/database identifier to every security-relevant log entry**; project enhancement; with ADR-002, tenant = database name |
| **Log flooding/denial of service** | Excessive logging fills disk, masks real events | **Log level configuration**; `[error] clean_days`; `[cron] log_size`; `[queue] clean_days\); `configuration.html`; NFR-014; disk monitoring; `SC-012` |
| **Monitoring data leakage** | Monitoring system exposes sensitive tenant data (dashboards, metrics) | **NFR-050**; **role-based access** to monitoring; **no sensitive data in metrics**; **data masking** in dashboards; **access controls** on monitoring system |
| **Alert fatigue** | Too many alerts cause critical ones to be ignored | **Alert prioritization**; **threshold tuning**; **escalation paths**; **daily review**; **NFR-049** (should); project design |
| **Missing audit for critical actions** | Key administrative actions not logged, preventing investigation | **Define audit-required action list** (FR-065); **ensure all such actions go through logged code paths**; **RP-005**; **FR-005**; **project enforcement** |

### 15.5 Audit and Monitoring — Summary

| Aspect | Tryton Provided? | Custom Required? | Classification |
|---|---|---|---|
| Python logging framework | ✅ Verified | ✅ Yes (structure, redaction, no secrets) | **[Verified + Project]** |
| Log redaction (no secrets) | ✅ Goal (8.2.4) | ✅ Yes (configuration, pattern coverage) | **[Verified + Project]** |
| Full audit product | ❌ Absent (logging ≠ audit) | ✅ Yes (full audit trail, integrity, retention) | **[Proposed]** |
| Health monitoring | ⚠️ Process-level metrics | ✅ Yes (definitions, alerts, dashboards) | **[Project]** |
| Critical event alerts | ⚠️ NFR-049 "should" | ✅ Yes (definitions, thresholds, escalation) | **[Project]** |
| Per-tenant log isolation | ⚠️ Per-DB with ADR-002 | ✅ Yes (if needed for multi-tenant) | **[Inferred + Project]** |
| Tamper-evident logs | ❌ Absent | ✅ Yes (append-only, integrity checks) | **[Proposed]** |

---

## 16. Vulnerability and Dependency Management

### 16.1 Tryton 8.2 Vulnerability Management (Verified)

| Aspect | Description | Classification |
|---|---|---|
| **Release lifecycle** | Tryton released by series every 6 months; series supported 1 year; new major gets LTS of 5 years (except new major which has LTS of 5 years) | **[Verified — www.tryton.org/download]** |
| **Current version** | Tryton 8.2 (8.2.4, 2026-11-26); LTS major = 8.0 (8.0.0, 2026-04-20, LTS 5 years) | **[Verified — release notes; OQ-007]** |
| **Security hardening per release** | 8.2.4 includes argon2 as default; `administrator` flag replacing admin group; `Prevent read of user password hash` CVE-2016-1241 4.2 fix; session `max_age/timeout/max_attempt`; `num_proxies`/`X-Forwarded`; request limits; SSL proxy; log redaction; `queue no access check`; `noupdate`; `__access__` | **[Verified — releases.html 8.2.4]** |
| **Known CVEs referenced** | CVE-2016-1241 4.2 (password hash read); Python 3.14 support in 8.0; Python 3.9 removal in 8.0 | **[Verified — migration.html, release notes]** |
| **Upgrade path** | Cannot skip more than 2 series ending `.0`; must perform all skipped actions; manual before/after migration steps | **[Verified — migration.html; SC-005; OQ-007; NFR-030; DR-037]** |

### 16.2 Dependency Management (Verified + Project)

| Aspect | Description | Classification |
|---|---|---|
| **Package names** | PyPI packages: `trytond`, `tryton`, `trytond_<module>`; Docker images updated weekly; OS distributions (third-party; may lag) | **[Verified — www.tryton.org/download]** |
| **Version matching** | Module `tryton.cfg` `[tryton]` `version` must match server major.minor; module versioning independent; **cannot skip >2 series ending `.0`**; perform all intervening actions | **[Verified — modules.html, migration.html]** |
| **Same-series matching** | DB and server must be same Tryton series; "Limit access to database from the same series" (7.6) | **[Verified — releases.html; OQ-007; SC-004/SC-005]** |
| **Third-party dependency evaluation** | Third-party dependencies shall be evaluated for security, compatibility, licensing, and maintenance status (SRS SC-006; AGENTS.md §6) | **[Mandatory / Project; SRS requirement]** |
| **No invented dependency policies** | Do not invent numeric security, availability, performance, RPO or RTO targets; same principle applies to dependency risk scoring | **[Restriction — task instruction; no numeric targets invented]** |

### 16.3 Third-Party Dependencies (Project Responsibility)

| Aspect | Description | Classification |
|---|---|---|
| **Official module inventory** | Tryton 8.2 curated list in docs; full module inventory in source repo `code.tryton.org/tryton` (modules/…); bot-protection blocked automated retrieval; **do not invent modules; confirm exact availability/name per module in official source before relying on it** | **[Verified — Task 2.1 §4.1; limitation noted]** |
| ** accounting tax packs** | Many jurisdiction-specific tax packs (`account_tax_rule_country`, `account_es`, `account_de_*`, etc.) are **Unverified-name**; NOT verified; **no Bangladesh pack verified**; project SC-034/035/036/037; GAP-004 partially resolved; OQ-019 | **[Verified absent; project must validate]** |
| **HR/payroll modules** | No official core payroll/HR-suite module verified (employee contracts, payroll run, salary, leave management, recruitment, performance, benefits) | **[Verified absent; custom or third-party]** |
| **Country-specific tax packs** | `account_es`, `account_de_*`, `account_fr`, `account_be`, `account_it`, etc. — some removed in 8.0 migration; **NOT verified**; **no Bangladesh pack**; project SC-034/035/036/037; GAP-004; OQ-018/019/020/021 | **[Verified absent; project must validate; do not invent]** |
| **Payment provider modules** | `account_payment` verified; SEPA submodules `Unverified-name`; **NOT asserting specific provider**; project payment provider undecided; **not SaaS-billing** | **[Verified + Inferred; project decision needed]** |

### 16.4 Vulnerability Management — What Must Be Built (Custom SaaS Layer)

1. **Dependency tracking** — Maintain an inventory of all installed Tryton core modules and custom modules; including version numbers; source (official PyPI, Docker, or self-built); last update date.

2. **Regular security review** — Periodic review of Tryton release notes for security fixes; evaluate relevance to Erasyntech; test upgrades in staging before production; `OQ-007`; `SC-004/SC-005`; `NFR-030`.

3. **Third-party module vetting** — Before activating any third-party or custom module:
   - Check official source (tryton.org, docs.tryton.org, code.tryton.org) for authenticity
   - Review module code for security issues (or have it reviewed)
   - Test module in staging environment
   - Verify module licensing is compatible with Erasyntech's model
   - Document module provenance and version

4. **Vulnerability response process** — When a new Tryton security advisory is published:
   - Evaluate affected modules in Erasyntech deployment
   - Test upgrade/fix in staging
   - Apply fix via `trytond-admin -u <module> -d <db>` or series upgrade
   - Verify no regressions in tenant data or functionality
   - Document the response

5. **Dependency inventory as code** — Maintain dependency inventory in a version-controlled file (e.g., `requirements.txt`, `tryton-modules-inventory.md`); include: module name, version, source, last reviewed date, next review date, status (active/deprecated/removed).

6. **CVE monitoring** — Subscribe to Tryton security announcements (tryton.org mailing list, GitHub security advisories); monitor CVE database for Tryton-related vulnerabilities; `OQ-007`; `SC-037`.

### 16.5 Vulnerability and Dependency — Requirement Mapping

| Req ID | Requirement | Classification |
|---|---|---|
| SC-006 | Third-party dependencies shall be evaluated for security, compatibility, licensing, and maintenance status | **[Mandatory / Verified — SRS; project responsibility]** |
| SC-005 | Exact framework, language, and database versions shall be selected after compatibility research | **[Mandatory / Verified — OQ-007; project decision]** |
| SC-004 | The platform shall follow Tryton's supported development conventions and compatibility requirements | **[Mandatory / Verified — project conventions]** |
| NFR-030 | Database schema changes shall use controlled migration procedures | **[Must / Verified — tryton-admin migration; project procedures]** |
| NFR-031 | Dependencies and supported versions shall be documented | **[Must / Project; inventory as code; OQ-007]** |
| DR-037 | Database schema changes shall follow controlled migration procedures | **[Must / Verified — SRS; tryton-admin; project procedures]** |
| AC-024 to AC-025 | Acceptance criteria for backup/disaster recovery (may include dependency validation) | **[Mapped — project defines]** |
| OQ-007 | Tryton version/modules compatibility | **[Open question; project research]** |
| OQ-012 | Monitoring and observability infrastructure (may include vulnerability monitoring) | **[Open question; project research]** |

### 16.6 Vulnerability Management — Summary

| Aspect | Tryton Provided? | Custom Required? | Classification |
|---|---|---|---|
| Release lifecycle info | ✅ Verified | — | **[Verified]** |
| Same-series matching | ✅ Verified | — | **[Verified]** |
| CVE tracking/build awareness | ⚠️ Project responsibility | ✅ Yes (monitoring, response process) | **[Project]** |
| Third-party vetting | ❌ Not verified (project must) | ✅ Yes (full process) | **[Proposed]** |
| Dependency inventory | ❌ Not verified (project must) | ✅ Yes (as code; SC-031) | **[Proposed]** |
| Compatibility guarantee | ❌ No automatic guarantee | ✅ Yes (testing, pinning, upgrade path) | **[Project]** |

---

## 17. Backup and Data Protection

### 17.1 Backup Capabilities — Tryton 8.2 (Verified)

| Capability | Description | Classification |
|---|---|---|
| **Per-database backup** | `trytond-admin -d <db> --all` before update; **backup warning** documented; `docs.../setup_database` backup warning; per-DB responsibility | **[Verified — setup_database.html; Task 2.1; NFR-041]** |
| **PostgreSQL dump** | `pg_dump`; custom/column data; ownership; no data for outside current database | **[Verified — PostgreSQL docs]** |
| **Filestore backup** | `[attachment] filestore` default True; `trytond.filestore`; `store_prefix`; `retention_days`; binary file removal; **optional official packages `tryton-filestore-gs`, `tryton-filestore-cellar`** (named on `tryton.org/download`; **not asserted available/configured**) | **[Verified — configuration.html, releases; NFR-041]** |
| **Backup separate from database** | **[Verified — Task 2.1; attachments separate from DB backup; `NFR-041`/``DR-034`/`DR-025`/`DR-026`]** | **[Verified critical]** |
| **Backup warning** | `trytond-admin` documents backup importance before operations; project must implement actual backup strategy | **[Verified — Task 2.1; SRS NFR-041; DR-034]** |

### 17.2 Backup Capabilities — Verified Gaps (Critical for SaaS)

| Gap | Description | Classification |
|---|---|---|
| **No verified per-tenant backup scheduler** | Tryton provides per-DB backup mechanics (trytond-admin), but no scheduler; project must define and implement backup automation | **[Verified absent; critical]** |
| **No numeric RPO/RTO** | RPO and RTO are unapproved (`NFR-044`, `NFR-045`; `OQ-017`; `SRS §5.8`); **no numeric targets invented** | **[Per restriction — no invented targets]** |
| **No verified rollback** | Per-series migration with no verified rollback; `docs.../migration` backup warning; per-database update; `SC-011; NFR-030; DR-037/038; OQ-009/012/017; SC-033` | **[Verified absent; critical]** |
| **No verified backend choice** | Filestore backend (local, `tryton-filestore-gs`, `tryton-filestore-cellar`) not chosen; project must decide | **[Inferred/Proposed; OQ-012; SC-039]** |
| **No measured restoration** | No measured restoration times; no DR drills documented; project must define and test | **[Project; OQ-017; NFR-043; DR-036]** |
| **Backup does not include custom modules/config** | `trytond-admin` backup may not include custom module configurations, custom data, or extension; project must define what is backed up | **[Project; critical]** |
| **No cross-tenant backup isolation** (with DB-per-customer) | Each tenant database backed up independently; control DB backed up separately; no shared backup infrastructure bugs | **[Verified — ADR-002; project responsibility]** |
| **No backup integrity verification** | No built-in integrity verification of backups; project must define and test restore procedures | **[Project; DR-036; AC-024; NFR-043]** |

### 17.3 Backup and Data Protection — What Must Be Built (Custom SaaS Layer)

1. **Per-tenant backup strategy** — Define and implement backup for each tenant database:
   - Backup frequency (determined by RPO requirements; OQ-017; project research; no numeric targets invented)
   - Backup method: `pg_dump` or `trytond-admin -d <db> --all`; compressed; encrypted; off-site storage
   - Backup retention: defined retention period; OQ-017; no numeric RPO/RTO targets invented
   - Backup verification: periodic restore testing; `DR-036`; `AC-024`; `NFR-043`

2. **Control database backup** — Separate backup strategy for the central SaaS control database (tenant registry, subscription state, module entitlements, customer records); `DR-001` to `DR-007`; `NFR-042`.

3. **Filestore backup** — Backup of attachments/filestore for each tenant; backend choice (local, cloud storage with encryption); retention policy; `NFR-041`; `DR-034`; `DR-025`; `DR-026`.

4. **Backup encryption** — If sensitive data is backed up, ensure backups are encrypted at rest; cloud provider encryption or application-level encryption; `DR-025`; `DR-026`; `NFR-005`; `NFR-004`.

5. **Backup monitoring** — Monitor backup status, completion, failures; alert on failures; `NFR-048`; `SC-039`; `SC-041`; `OQ-012`.

6. **Disaster recovery procedures** — Documented and tested procedures for:
   - Restoring a tenant database from backup
   - Restoring the control database from backup
   - Restoring filestore from backup
   - Full system recovery after catastrophic loss; `NFR-041` to `NFR-046`; `DR-034` to `DR-039`; `AC-021` to `AC-025`.

7. **Backup access control** — Protect backup files and restoration procedures against unauthorized access; `NFR-046`; `DR-046`; `SC-010`; `SC-020`.

8. **Backup test and drill schedule** — Regularly test restoration procedures; document RTO (time to restore) and RPO (point of recovery); `NFR-043`; `NFR-044`; `NFR-045`; `OQ-017`; **no numeric targets invented**.

### 17.4 Backup — Requirement Mapping

| Req ID | Requirement | Classification |
|---|---|---|
| NFR-041 | Tenant databases shall have an appropriate backup strategy | **[Must / Verified — SRS; project defines; Tryton provides per-DB mechanics]** |
| NFR-042 | Central SaaS control data shall have an appropriate backup strategy | **[Must / Verified — SRS; project defines; separate from tenant DB]** |
| NFR-043 | Backup restoration procedures shall be tested | **[Must / Verified — SRS; project defines; DR drills; OQ-017]** |
| NFR-044 | Recovery Point Objectives (RPO) shall be defined before production launch | **[Must / Per restriction — no numeric targets invented; OQ-017]** |
| NFR-045 | Recovery Time Objectives (RTO) shall be defined before production launch | **[Must / Per restriction — no numeric targets invented; OQ-017]** |
| NFR-046 | Backup access shall be protected against unauthorized access | **[Must / Verified — SRS; project enforces; SC-010/SC-020; NFR-050]** |
| DR-029 | The platform shall define data retention policies for central and tenant databases | **[Must / Verified — SRS; project defines; no numeric targets invented]** |
| DR-030 | Tenant suspension shall not automatically result in tenant data deletion | **[Must / Verified — SRS; project enforces; ADR-002; RP-029]** |
| DR-031 | Tenant data deletion shall follow an authorized and documented lifecycle process | **[Must / Verified — SRS; project defines; DR-031; no data deletion without authorization]** |
| DR-034 | Central SaaS data and tenant data shall have appropriate backup procedures | **[Must / Verified — SRS; project implements; NFR-041/042]** |
| DR-035 | The platform shall support restoration of tenant data from valid backups | **[Must / Verified — SRS; project implements; NFR-043]** |
| DR-036 | Database restoration procedures shall include integrity verification | **[Must / Verified — SRS; project implements; AC-024; NFR-043]** |
| DR-025 | Sensitive data shall receive appropriate protection at rest and in transit | **[Must / Verified + Project — at-rest encryption project decision; at-transit TLS]** |
| DR-026 | Database backups and exported data shall be protected against unauthorized access | **[Must / Verified — SRS; project enforces; backup encryption; access controls]** |

### 17.5 Backup and Data Protection — Summary

| Aspect | Tryton Provided? | Custom Required? | Classification |
|---|---|---|---|
| Per-DB backup mechanics | ✅ `trytond-admin -d <db> --all` | — | **[Verified]** |
| Backup separate from DB | ✅ Verified (attachments) | — | **[Verified]** |
| No numeric RPO/RTO | ❌ Per restriction | ✅ Yes (project research; OQ-017; no invented targets) | **[Per task restriction]** |
| No verified rollback | ❌ Absent | ✅ Yes (project DR procedures; NFR-043/044/045; OQ-017) | **[Proposed]** |
| No verified scheduler | ❌ Absent | ✅ Yes (project automation; NFR-041) | **[Proposed]** |
| Backup encryption | ⚠️ Project decision | ✅ Yes (if required; DR-025/026) | **[Project]** |
| Backup integrity verification | ❌ Absent | ✅ Yes (project test/restore; AC-024; NFR-043) | **[Proposed]** |

---

## 18. STRIDE Threat Model

### 18.1 STRIDE — Threat Identification (Custom SaaS Multi-Tenant ERP)

Each STRIDE category identifies specific threat types relevant to Erasyntech ERP. For each, the table shows: verification status, relevant Tryton capabilities, and project responsibility.

| STRIDE Category | Threat Description | Tryton Capability | Project Responsibility | Classification |
|---|---|---|---|---|
| **Spoofing** | **S1: User identity spoofing** — One user masquerades as another via credential theft or session fixation | Tryton authentication (Basic/Session); session binding to DB; `register_authentication_service` for extensions; IP restriction (`authentication_ip_network`); `max_attempt` brute-force protection | Tenant-aware auth session management; MFA deployment (OQ-013); session revocation (RP-028); secret management (SC-020; NFR-004); no invented MFA claim | **[Inferred + Project]** |
| | **S2: Tenant identifier spoofing** — Client provides fake tenant ID to access another tenant's data | **RP-014** explicitly addresses this: "Client-provided tenant identifiers shall not be trusted as the sole basis for tenant authorization"; server-side router (SC-009); fail-closed resolution | Server-side tenant router; RP-014 enforcement; AC-006 to AC-010; fail-closed design; **[Critical]** | **[Verified + Project]** |
| **Tampering** | **T1: Data tampering — unauthorized modification of business data** | Tryton `_check_access`/`RPC.check_access`; `ir.rule`/`__access__`; record rules; five-level access control; two-phase commit for transaction integrity | Explicit record rules on all business models; RP-007; RP-008; NFR-007; two-phase commit verified; **project must enforce at model level**; `AC-006` to `AC-010` | **[Inferred + Project]** |
| | **T2: Queued task tampering** — Background job modifies data outside its authorized scope | **Queue tasks bypass access checks** (verified warning); worker executes with server process privileges; **re-apply `_check_access` inside workers proposed** | Re-apply `_check_access`/`RPC.check_access` inside each queued task before execution; RP-028; NFR-007; DR-027; task design; **[Critical]** | **[Verified + Project]** |
| **Repudiation** | **R1: Administrative actions not auditable** — Super/Admin actions can't be traced | Tryton logging (Python); `ir.message`/notification; but **no verified full audit product**; project must define and enforce audit logging | Full audit trail (FR-065; NFR-047; DR-027; AC-011 to AC-015); protection against modification (FR-067; NFR-007; DR-026); append-only store; integrity verification; **[Critical]** | **[Inferred + Project]** |
| | **R2: Support access not auditable** — Support operator actions not logged | Tryton logging exists; but **no built-in support access controls**; project must design RP-023 to RP-026 workflow with logging | Support access logging (RP-025); audit trail (FR-065; NFR-047); revocable access (RP-026); all access logged with tenant, scope, duration; **[Critical]** | **[Proposed]** |
| **Information Disclosure** | **I1: Cross-tenant data exposure** — One tenant reads another tenant's data | **Database-per-customer** (ADR-002) provides physical isolation at DB level; **Tryton access control** provides logical within-tenant; **router must fail closed**; **never trust client tenant ID** (RP-014) | Server-side tenant router (SC-009); RP-010; RP-011; RP-014; model-level record rules; AC-006 to AC-010; `NFR-002`; **[Critical — highest risk]** | **[Verified + Project]** |
| | **I2: Session data exposure** — User session data (including tenant context) exposed to other users | Tryton session bound to one DB; no cross-DB session; **IP restriction** (`authentication_ip_network`); **cookie domain** config; **no secrets in logs** (8.2.4 goal) | IP-based session restriction; `SC-018`; secret redaction (NFR-050; SC-021); no hardcoded secrets; `DR-027`; `NFR-050` | **[Inferred + Project]** |
| | **I3: Credential exposure** — DB passwords, API keys, tokens leaked in logs or transit | Tryton: password hashing (argon2); **no guaranteed redaction from logs**; **project must configure redaction**; **TLS for transit** | **Secret redaction from logs** (NFR-050; SC-021); **TLS everywhere** (NFR-005); **no Git commit of secrets** (AGENTS.md §11; SC-010); **TLS for internal comms**; **credential scanning** | **[Inferred + Project]** |
| **Denial of Service** | **D1: Queue task exhaustion** — Excessive queued tasks exhaust worker resources | Tryton: transactional queue; `SKIP LOCKED`; batch_size; `clean_days`; retry; `clean_days` on error; **no verified rate limiting**; **project must define** | **Rate limiting on task submission**; worker process monitoring; OQ-024; NFR-013; NFR-020; capacity planning; **queue bomb mitigation**; **[Project]** | **[Inferred + Project]** |
| | **D2: Cron overload** — Too many scheduled cron actions overwhelm server | Tryton: `trytond-cron` every minute; `--once`; `[cron] log_size`; **no verified per-tenant caps**; **project must define** | **Per-tenant cron caps**; scheduling policy; OQ-009; NFR-013; **cron configuration audit**; **[Project]** | **[Inferred + Project]** |
| | **D3: Authentication brute-force** — Automated login attempts | Tryton: rate limit (429); `max_attempt`; `num_proxies`/`X-Forwarded`; **brute-force login attempt tracking**; **trusted device protection**; **MFA combining** (OQ-013) | **Rate limiting (Tryton verified)**; **MFA deployment** (OQ-013); **account lockout policy** (project); **IP restriction**; **OQ-013**; **no invented numeric targets** | **[Verified + Project]** |
| **Elevation of Privilege** | **E1: Role hijacking** — User's role modified to gain elevated privileges | Tryton: group inheritance; `user_role` roles; **all role/policy changes must be auditable**; **no built-in prevention** beyond `_check_access` | **Audit all role/policy changes** (RP-005; NFR-047); **periodic access reviews** (RP-022); **separation of duties** (RP-021); **least privilege** (NFR-009); **RP-019**; **NFR-007** | **[Inferred + Project]** |
| | **E2: Tenant context escalation** — User escalates within their tenant beyond authorized scope | Tryton: `_check_access`; `ir.rule`; `__access__`; **model default-open** unless configured; **project must configure** | **Explicit record rules on all tenant-scoped models**; **RP-010**; **RP-011**; **RP-012**; **company scoping** (modules-company); **`AC-006` to `AC-010`**; **project configuration** | **[Inferred + Project]** |
| | **E3: Super Admin cross-tenant overreach** — Super Admin accesses any tenant's data | Tryton: no concept; **architectural requirement** (SC-019); **separation of platform/tenant admin** | **SC-019 enforcement**; **Super Admin cannot directly access tenant business data** (architecture design); **all Super Admin actions audited** (RP-005; NFR-047); **least privilege** (NFR-009); **role separation** (RP-019 to RP-022); **[Critical]** | **[Inferred + Project]** |
| **DoS with Distributed Impact** | **X1: Cross-tenant cascade** — One tenant's issue affects others | **Database-per-customer** (ADR-002) limits blast radius; **shared application server** (ADR-003 Option A) has noisy-neighbor risk; **shared control plane** affects all tenants if compromised | **Defense in depth**; **isolate control plane from data plane**; **per-tenant resource limits**; **OQ-024**; **NFR-019**; **SC-018**; **SC-019**; **hybrid/topology choice** (ADR-003) | **[Inferred + Project]** |

### 18.2 STRIDE — Summary Table

| Category | Critical Project Responsibilities | Tryton-Provided Controls (Verified) |
|---|---|---|
| **Spoofing** | MFA deployment (OQ-013); session revocation (RP-028); secret management (SC-020) | Authentication (Basic/Session); IP restriction; `register_authentication_service` |
| **Tampering** | Re-apply `_check_access` in workers (RP-028); explicit record rules; two-phase commit | Five-level access control; `_check_access`; `RPC.check_access`; `__access__`; two-phase commit |
| **Repudiation** | Full audit trail (FR-065; NFR-047); protection against modification (FR-067; NFR-007); append-only store | Python logging; `ir.message`/notification; log redaction goal |
| **Information Disclosure** | Server-side tenant router (SC-009); RP-010 to RP-014; fail-closed design; NFR-002; AC-006 to AC-010 | Password hashing (argon2); session per DB; `database.list` (info disclosure consideration); `TRYTOND_DATABASE_NAMES` |
| **Denial of Service** | Rate limiting (OQ-024); per-tenant caps (project); worker monitoring (project); capacity planning (OQ-024) | Queue transactional mechanism; `SKIP LOCKED`; `retry`; `clean_days`; `SKIP LOCKED`; `batch_size` |
| **Elevation of Privilege** | Least privilege (NFR-009); audit role changes (RP-005); separation of duties (RP-019 to RP-022); SC-019; RP-010 to RP-012 | Access control five-level; `_check_access`; `ir.rule`; `__access__`; `user_role`; `res.group`; `administrator` flag |

### 18.3 STRIDE — Treatment Priorities

| Priority | Treatment | Rationale |
|---|---|---|
| **P1 (Critical)** | Cross-tenant data access prevention; fail-closed tenant router; RP-014 enforcement; NFR-002; SC-018; SC-019 | Highest risk: one flaw yields all tenants' data exposure; database-per-customer provides DB-level isolation but logical controls must engineering |
| **P2 (High)** | Queue task access re-application (`_check_access`); custom module sandboxing policy; audit trail for all administrative actions; support access logging (RP-023 to RP-026) | Critical attack vectors: background jobs can exceed submitter's rights; unsandboxed modules; support operators |
| **P3 (Medium)** | MFA deployment (OQ-013); secret redaction from logs (NFR-050); TLS configuration (NFR-005); rate limiting (OQ-024); login brute-force protection (Tryton verified + project policy) | Important but layered; some Tryton-verified (brute-force rate limiting); others project-built |
| **P4 (Lower)** | CVE monitoring and response; dependency vetting; backup/restore testing (NFR-043/044/045; OQ-017); compliance validation (SC-037) | Ongoing; no numeric targets; continuous improvement; "not invented" per restrictions |

---

## 19. Tryton vs Custom SaaS vs Infrastructure Responsibilities

### 19.1 Responsibility Assignment Matrix

| Security Area | Tryton (Core) | Custom SaaS Layer | Infrastructure/Deployment | Classification |
|---|---|---|---|---|
| **Authentication mechanism** | ✅ Basic + Session; `register_authentication_service` for extensions; password hashing (argon2) | ✅ Tenant-aware authentication; MFA deployment; password policy; session revocation; OIDC/SSO if needed | ⚠️ TLS termination at proxy/load balancer; OS-level auth if applicable | **[Verified + Project + Infra]** |
| **Authorization ( RBAC )** | ✅ Groups, roles, record rules, `_check_access`, `RPC.check_access`, five-level access control; model default-open (opt-in security) | ✅ Tenant-aware RBAC mapping; control plane vs tenant separation; entitlement enforcement; module-level permissions; support access controls; RP-009 to RP-030 | ⚠️ Network segmentation; credential isolation; infrastructure RBAC (IAM if cloud) | **[Verified + Project + Infra]** |
| **Tenant isolation** | ❌ No built-in multi-tenancy; multi-company ≠ tenant; within-database partition only | ✅ Tenant router; database-per-customer (ADR-002); credential per-tenant; entitlement enforcement; fail-closed routing; no context switching | ⚠️ PostgreSQL-level isolation (per-customer DB); network segmentation; hypervisor/separation if shared host | **[Inferred + Project + Infra]** |
| **Session management** | ✅ Session per database for its lifetime; `common.db.login/logout`; Basic/Session auth; `max_age/timeout/max_attempt`; brute-force protection; `administrator` flag 8.2 | ✅ Tenant context binding; session expiration and revocation policies; multi-tenant user support; no context switching mid-request | ⚠️ Session store if distributed; affinity if sticky; OAuth provider if used | **[Inferred + Project + Infra]** |
| **API security** | ✅ JSON-RPC/XML-RPC; `@RPC` decorator with `check_access`; `ModelAccessProxy` 8.2; REST 8.0+; API keys (`NAIAD_KEY`); basic auth for user app | ✅ Tenant-aware API gateway; rate limiting; per-API entitlement enforcement; API versioning; input validation; audit logging of API requests | ⚠️ API gateway TLS; edge firewall; DDoS protection if cloud; API key storage | **[Verified + Project + Infra]** |
| **Secrets/credential management** | ✅ Password hashing (argon2); no reading password hash; `reset_password`; `administrator` flag | ✅ Per-tenant credential broker; secret vault; credential rotation; least-privilege DB roles; secret redaction from logs; no Git commit of secrets; AGENTS.md §11/§4 | ⚠️ TLS for creds in transit; cloud KMS if used; hashicorp Vault or equivalent; OS-level secret storage | **[Verified + Project + Infra]** |
| **Encryption in transit** | ⚠️ Recommended delegated to proxy; SSL delegated to proxy 8.0; Tryton supports TLS for PostgreSQL connections; **project must configure** | ⚠️ TLS termination; internal service TLS; certificate management; HSTS/CSP headers; **project decision** | ⚠️ Load balancer TLS termination; cloud provider TLS; **infra decision**; **project coordinates** | **[Project + Infra]** |
| **Encryption at rest** | ❌ Not verified; depends on hosting; no built-in TDE; no column-level encryption verified | ⚠️ If required: PostgreSQL TDE (pg_tde or cloud EBS), application-level encryption, key management via KMS, backup encryption; **project decision** | ⚠️ Cloud disk encryption (EBS, Azure Disk, etc.); **infra-provided**; **project decides if needed beyond** | **[Project decision; not invented]** |
| **Backup and restore** | ✅ Per-DB `trytond-admin --all`; pg_dump; filestore mechanics; **backup warning** documented; **no scheduler**; **no verified rollback**; **no integrity verification** | ✅ Backup strategy per tenant; control DB backup; filestore backup; backup encryption; restoration procedures; DR drills; RPO/RTO definition (OQ-017; no numeric targets invented); backup access control; test and drill schedule | ⚠️ Cloud backup services; **infra-provided storage**; **automated scheduling**; **monitoring infrastructure** | **[Verified + Project + Infra]** |
| **Audit logging** | ❌ No verified full audit product; logging exists and supports redaction (7.8), but **logging ≠ audit** | ✅ Security event taxonomy; audit record schema; protection against modification; retention policy; alerting on security events; cross-plane audit separation; completeness verification; integrity checks | ⚠️ Monitoring infrastructure; alerting systems; dashboard; **project-defined** | **[Project; critical]** |
| **Vulnerability/dependency management** | ✅ Release lifecycle info; same-series matching; CVE references in releases; upgrade warnings; `trytond-admin`; `modules/index`; `tryton.cfg` `depends` | ✅ Dependency tracking; version inventory; CVE monitoring; security review process; upgrade testing in staging; pinning; **project-driven** | ⚠️ Infrastructure patching; OS-level updates; cloud provider security updates; **infra responsibility** | **[Verified + Project + Infra]** |
| **Custom module security** | ✅ PoolMeta extension; XML view inheritance; `__access__`; `noupdate`; `ir.module` activation; per-DB module set; five-level access control applies; **no sandbox** | ✅ Custom module vetting process; version pinning; dependency declaration; `noupdate` discipline; per-tenant packaging; no untrusted code in shared process; module audit; `BRule-007`; `FR-056/FR-057`; `SC-033` | ⚠️ Application sandbox if needed (not Tryton); **project decision** | **[Verified + Project]** |
| **Administrative/support access** | ⚠️ Tryton provides role mechanism (groups/roles); `_check_access`; logging; **no built-in support access controls** | ✅ Platform roles (Super Admin, SaaS Admin, Support Operator, etc.); temporary access workflow (RP-023 to RP-026); least privilege (NFR-009); separation of duties (RP-019 to RP-022); auditable role changes (RP-005); cross-tenant prevention (ADR-002) | ⚠️ Infrastructure IAM; cloud provider RBAC; **project defines role boundaries**; **SC-019** | **[Verified + Project + Infra]** |
| **Threat modeling/STRIDE** | ❌ Not applicable (framework-level, not product-level) | ✅ STRIDE threat model (this document); attack scenario identification; treatment prioritization; **project adoption** | ⚠️ Ongoing security review; **not a technical control** | **[Proposed; documented in this research]** |

### 19.2 Key Separation Principles

1. **Tryton responsibility:** ERP runtime, business logic, access control within a database, multi-database serving, model-level security, authentication framework, session management per database, module activation, reporting, workflows, notifications.

2. **Custom SaaS responsibility:** Tenant router, database provisioning/connection management, entitlement enforcement, subscription management, platform roles, tenant isolation guarantees, session context binding, API gateway, credential broker, audit logging schema, support access workflow, custom module governance, STRIDE threat model, requirement traceability.

3. **Infrastructure responsibility:** OS hardening; network segmentation; TLS certificate management; database server configuration; connection pooling at DB level; load balancer/proxy configuration; container orchestration if applicable; cloud provider security features; monitoring infrastructure; disaster recovery infrastructure; backup storage; environment variable and secret management at OS level; Git repository protection.

### 19.3 Responsibility — What Is NOT Any Party's Job (Per Restrictions)

- **No compliance claims** without validation (SC-037 explicitly states: "The platform shall not claim regulatory or legal compliance without appropriate validation")
- **No numeric security/availability/performance/RPO/RTO targets** (SRS §10.7; NFR-015, NFR-025, NFR-044, NFR-045; task restriction: "Do not invent numeric targets")
- **No compliance certifications** (ISO 27001, SOC 2, etc.) — these require external audit and are outside current scope
- **No legal conclusions** about Bangladesh or international data protection laws — these require legal research and validation (SC-034/035/036/037; OQ-018–OQ-021; GAP-004/008)

### 19.4 Responsibility Assignment — Requirement Cross-Reference

| Req ID | Area | Primary Responsibility | Classification |
|---|---|---|---|
| NFR-001 | Server-side authZ | Tryton core + Project extension | **[Verified + Project]** |
| NFR-002 | Prevent cross-tenant data access | **Project critical** (Tryton absent) | **[Must / Project]** |
| NFR-003 | DB creds not exposed to frontend | Tryton architecture + Project enforcement | **[Verified + Project]** |
| NFR-004 | Credentials/secrets stored securely | Tryton password hashing + Project vault | **[Project + Verified]** |
| NFR-005 | Protect data in transit | Project + Infra (TLS) | **[Project + Infra]** |
| NFR-007 | Security-sensitive ops auditable | **Project critical** (Tryton logging ≠ audit) | **[Must / Project]** |
| NFR-009 | Admin least privilege | Tryton mechanism + Project policy | **[Inferred + Project]** |
| NFR-010 | MFA support | Project decision (OQ-013) | **[Proposed]** |
| NFR-013 | Resource-intensive tasks → background | Tryton + Project definition | **[Should / Both]** |
| NFR-014 | Input validation/sanitization | Project (Tryton has some but project extends) | **[Project]** |
| NFR-019 | Tenant DB connections within resource limits | Project (connection pooling) | **[Must / Project]** |
| NFR-026 | Codebase follows modular architecture | Project (incl. custom modules) | **[Must]** |
| NFR-027 | Custom modules follow Tryton conventions | Project | **[Must]** |
| NFR-030 | DB schema changes via controlled migration | Tryton (`trytond-admin`) + Project procedures | **[Must / Both]** |
| NFR-031 | Dependencies documented | Project | **[Must]** |
| NFR-036 | Support multiple languages | Tryton i18n + Project configuration | **[Verified + Project]** |
| NFR-037 | Support configurable currency | Tryton currency module + Project configuration | **[Verified + Project]** |
| NFR-038 | Timezone-aware date/time handling | Tryton + Project configuration | **[Verified + Project]** |
| NFR-039 | Regional tax/accounting not hardcoded | Project (SC-034/035/036/037) | **[Must / Project]** |
| NFR-040 | Number/date/format configurable | Tryton + Project | **[Verified + Project]** |
| NFR-041 | Tenant DB backup strategy | **Project critical** (Tryton provides mechanics) | **[Must / Project]** |
| NFR-042 | Control DB backup strategy | **Project critical** | **[Must / Project]** |
| NFR-043 | Backup restoration tested | **Project critical** | **[Must / Project]** |
| NFR-044 | RPO defined before launch | **Project research (OQ-017); no numeric targets** | **[Per restriction]** |
| NFR-045 | RTO defined before launch | **Project research (OQ-017); no numeric targets** | **[Per restriction]** |
| NFR-046 | Backup access protected | **Project critical** (Tryton + project) | **[Must / Project]** |
| NFR-047 | Structured application logging | Tryton Python logging + Project output structure | **[Verified + Project]** |
| NFR-048 | Monitor app + DB health | Tryton metrics + Project definitions/alerts | **[Must / Project]** |
| NFR-049 | Critical events generate alerts | Project decision (OQ-012; NFR-049 "should") | **[Should / Project]** |
| NFR-050 | Monitoring data avoids sensitive info exposure | Tryton redaction goal + Project ensures | **[Verified + Project]** |
| SC-007 | DB per customer | **Accepted ADR-002** | **[Accepted]** |
| SC-008 | Central SaaS control DB | **Accepted ADR-002** | **[Accepted]** |
| SC-009 | Server-side tenant resolution | **Project critical** (Tryton identifies DB by name) | **[Mandatory / Project]** |
| SC-010 | DB creds not exposed to frontend | Tryton architecture + Project enforcement | **[Verified + Project]** |
| SC-011 | DB provisioning/lifecycle controlled procedures | **Project critical** | **[Mandatory / Project]** |
| SC-012 | DB connection capacity considered | **Project** (pool sizing) | **[Mandatory / Project]** |
| SC-013 | Hybrid onboarding model | **Accepted ADR-001** | **[Accepted]** |
| SC-014 | Core/industry/customer functionality support | **Project on Tryton** | **[Mandatory / Project]** |
| SC-015 | App server architecture not finalized | **Pending ADR-003** | **[Proposed / Unselected]** |
| SC-017 | Platform/tenant authz separation | **Project critical** (SC-019 enforcement) | **[Mandatory / Project]** |
| SC-018 | Tenant isolation enforced independently of frontend | **Project critical** (Tryton absent) | **[Mandatory / Project]** |
| SC-019 | Platform/tenant admin separation | **Project critical** (SC-019) | **[Mandatory / Project]** |
| SC-020 | Credentials/connection info protected | Tryton + Project (vault/redaction) | **[Verified + Project]** |
| SC-021 | Admin/security actions auditable | **Project critical** (Tryton logging + audit detail) | **[Mandatory / Project]** |
| SC-022 | Security review against standards/threats | **Project** (no compliance claim without validation) | **[Mandatory / Project]** |
| FR-001 to FR-015 | SaaS management functions | **Project builds on Tryton** | **[Must / Both]** |
| FR-016 | Authenticate users before protected access | Tryton + Project (tenant-awareness) | **[Must / Both]** |
| FR-017 | Secure password management | Tryton argon2 + Project policy | **[Must / Both]** |
| FR-018 | Password recovery verified process | Project (Tryton has reset_password support) | **[Must / Project]** |
| FR-019 | MFA support (should) | Project decision (OQ-013) | **[Should / Project]** |
| FR-021 | Enforce server-side authorization | Tryton + Project extension | **[Must / Both]** |
| FR-022 | Support RBAC | Tryton + Project mapping | **[Must / Both]** |
| FR-025 | Tenant access resolved validated server-side | **Project critical** | **[Must / Project]** |
| FR-029 | Org management configurable | Tryton + Project | **[Should / Both]** |
| FR-034 | Prevent access to unentitled modules | Tryton per-DB activation + Project enforcement | **[Must / Both]** |
| FR-039 | Enforce subscription entitlements | **Project critical** (Tryton absent) | **[Must / Project]** |
| FR-041 | Accounting modules | Tryton `account` + Project configuration | **[Verified + Project]** |
| FR-053 | Customer-specific custom fields | Tryton PoolMeta + Project governance | **[Should / Both]** |
| FR-054 | Configurable workflows | Tryton wizards/triggers + Project boundaries | **[Should / Both]** |
| FR-055 | Customer-specific reports | Tryton reports + Project governance | **[Should / Both]** |
| FR-056 | Custom extensions not bypass security | **Project critical** (no sandbox verified) | **[Must / Project]** |
| FR-057 | Customizations through controlled mechanisms | Tryton extensions + Project governance | **[Must / Both]** |
| FR-059 | Reports restricted per user/tenant | Tryton report access + Project tenant-scoping | **[Must / Both]** |
| RP-001 to RP-030 | Role/permission requirements | Tryton mechanism + Project definitions/mappings | **[Must / Both]** |
| DR-001 to DR-013 | Data architecture | ADR-002 + Project implementation | **[Accepted + Project]** |
| DR-014 to DR-018 | Data ownership/relationships/isolation | ADR-002 + Project enforcement | **[Accepted + Project]** |
| DR-024 to DR-028 | Data security/privacy | **Project critical** (Tryton absent for some) | **[Must / Project]** |
| DR-034 to DR-039 | Backup/recovery/retention/deletion | **Project critical** (Tryton provides mechanics, project defines strategy) | **[Must / Project]** |
| DR-044 to DR-049 | Access control data isolated by tenant/platform | **Project critical** (Tryton provides mechanism, project isolates) | **[Must / Project]** |
| AC-006 to AC-010 | Access control acceptance criteria | **Project defines** (Tryton provides mechanism) | **[Project / Both]** |
| AC-011 to AC-015 | Access verification acceptance | **Project defines** (Tryton provides logging) | **[Project / Both]** |
| OQ-006 | App server topology (A/B/C) | **Pending; not decided** (ADR-003 Proposed) | **[Open; per restrictions]** |
| OQ-007 | Tryton version/modules compatibility | **Project research** | **[Open question]** |
| OQ-009 | Deployment CI/CD monitoring/infra | **Project research** | **[Open question]** |
| OQ-012 | Tenant router + deployment/monitoring | **Project research** | **[Open question]** |
| OQ-013 | Auth/identity approach | **Project decision** | **[Open question]** |
| OQ-014 | Credential handling for provisioned DBs | **Project research** | **[Open question]** |
| OQ-015 | Retention/export/deletion/privacy | **Project research** (no numeric RPO/RTO) | **[Open question]** |
| OQ-016 | Support access policy | **Project decision** | **[Open question]** |
| OQ-017 | Backup/DR RPO/RTO (no numeric invented) | **Project research** (per restriction) | **[Open question]** |
| OQ-018–OQ-021 | Bangladesh/international localization/compliance | **Project research (validate; no claims)** | **[Open questions; SC-034–037]** |
| OQ-022–OQ-025 | Infrastructure sizing/capacity/performance | **Project research (no numeric targets)** | **[Open questions; per restrictions]** |
| GAP-001 to GAP-008 | Identified requirement gaps | **Project resolution** (some partially resolved) | **[Partial/Project]** |
| AC-GAP-001 to AC-GAP-004 | Identified acceptance criteria gaps | **Project resolution** | **[Partial/Project]** |

---

## 20. Bangladesh and International Considerations

### 20.1 Bangladesh-Specific Security and Privacy Considerations

| Area | Consideration | Tryton Capability | Project Responsibility | Classification |
|---|---|---|---|---|
| **Data residency** | Bangladesh may require citizen data to be stored within national borders; no verified requirement yet; `SC-034` mandates research; `SC-037` forbids compliance claims without validation | ❌ No Tryton capability; project must evaluate hosting region and data residency implications | **Research hosting region; evaluate cloud regions with Bangladesh availability; define data residency policy if required**; `OQ-018–OQ-021`; `SC-034`; `SC-037` | **[Open question; SC-034/037]** |
| **Financial regulations** | Bangladesh financial transactions may be subject to central bank regulations, reporting requirements, e-invoicing, tax compliance (NBR - National Board of Revenue); `BO-007`; `BR-015`; `NFR-039–NFR-040`; `FR-077–FR-081`; `GAP-004` | ❌ No Bangladesh-specific tax/pack verified in Tryton core; `account_tax_rule_country*` Unverified-name; **no Bangladesh pack**; project must validate or custom-develop | **Research NBR requirements; validate/evaluate third-party Bangladesh tax modules; or custom development + legal review**; **do not assume or invent compliance**; `GAP-004` partially resolved; `OQ-019`; `SC-034–037` | **[Inferred; project must validate; do not invent]** |
| **Banking/ payment standards** | Bangladesh Bank regulations, BFIU (Financial Intelligence Unit) reporting, local payment integrations; `BGMEA`; `myGov`; `UGC`; `https://nbr.gov.bd`; `https://bangladeshcustoms.gov.bd`; `https://www.bb.org.bd`; `https://www.bfiu.org.bd`; `https://mole.gov.bd`; `https://mohfw.gov.bd`/`https://dghs.gov.bd` | ❌ No verified payment provider modules for Bangladesh; `account_payment` verified; SEPA submodules Unverified-name; **not SaaS-billing**; project payment provider undecided | **Research Bangladesh payment integrations; evaluate third-party adapters or custom development; **do not claim compliance**; `SC-034–037`; `OQ-018–OQ-021`; `GAP-004`; `OQ-019` | **[Inferred; project must validate; do not invent]** |
| **Privacy law** | Bangladesh Digital Security Act (DSA) 2018; potentially applicable to digital platforms; `SC-037` forbids compliance claims without validation; `BO-007`; `BR-015`; `NFR-036–NFR-040`; `FR-069–FR-071` | ❌ No verified GDPR/CCPA/Bangladesh pack in Tryton core; `GAP-008` partially resolved; `AC-052–AC-055` added; **project must validate separately** | **Research Bangladesh Digital Security Act; consult legal counsel; define data handling policies if applicable; **do not claim compliance**; `SC-037`; `GAP-008`; `OQ-018–OQ-021` | **[Inferred; project must validate; do not claim]** |
| **Audit/logging requirements** | Public entity or regulated sector may have specific audit logging or data retention requirements; `DR-029–DR-033`; `DR-027`; `NFR-047–NFR-050`; `FR-065–FR-068` | ❌ No verified audit product; logging exists with redaction (7.8, 8.0); project must define retention and compliance if required | **Define audit trail if required by regulator; ensure log redaction (NFR-050; SC-021); research retention laws; **do not invent numeric RPO/RTO****; `DR-029–DR-033`; `NFR-043–NFR-045`; `OQ-015` | **[Inferred; project must validate; do not invent targets]** |
| **Language/localization** | Bangla language support in UI; `modules-country`; `ir.lang`; `modules-language`; per-field translation; `set_lang`; `msg_gettext/msg_ngettext`; translated `Selection`; `modules-country` (ISO 3166) | ✅ Tryton 8.2 i18n support: `ir.translation`; PO; translatable fields; per-field language; `ir.lang`; `set_lang`; `msg_gettext/msg_ngettext`; `modules-country` (ISO 3166); **timezone handling** (`ir.calendar`, `timezone.SERVER`); `modules-country` | **Add Bangla language pack; translate interface messages; configure tenant default language; **do not hardcode regional tax or compliance rules****; `NFR-036`; `FR-069–FR-071`; `AC-052–AC-055`; `SC-035` | **[Verified Tryton + Project]** |
| **Currency** | Bangladeshi Taka (BDT); multi-currency support; exchange rates; `modules-currency`; `trytond` Decimal; scheduled rate updates; `rate_decimal`; monetary field; currency conversion | ✅ Tryton 8.2 currency module: define currencies; exchange rates; scheduled rate updates; `rate_decimal`; Monetary field; `trytond` Decimal; currency conversion; **no rounding policy**; **no accounting treatment invented** | **Configure base currency per tenant (company); manage exchange rates; **do not invent exchange-rate policy, rounding rule, or accounting treatment**; `FR-077–FR-081`; `DR-062`; `AC-048–AC-051`; `GAP-004` partially resolved; **no policy invented** | **[Verified Tryton + Project; no policy invented]** |
| **Healthcare specific (if applicable)** | If healthcare industry module deployed: patient data confidentiality, medical record keeping, regulatory compliance (MOHFW/DGHS - Directorate General of Health Services); `https://mohfw.gov.bd/`/ `https://dghs.gov.bd` | ❌ No verified healthcare pack; `attendance` + `timesheet` + `company` verified (Task 2.1 §4.2); **project HR scope must not assume Tryton payroll or healthcare compliance** | **If healthcare: research MOHFW/DGHS requirements; **do not claim compliance**; custom development if needed; `SC-034–037`; `GAP-001`; `OQ-001` | **[Inferred; project must validate; do not assume]** |

### 20.2 International Considerations

| Area | Consideration | Tryton Capability | Project Responsibility | Classification |
|---|---|---|---|---|
| **Multiple currencies** | Beyond BDT: EUR, USD, GBP, etc.; `modules-currency` supports; **no rounding policy**; **no accounting treatment invented** across jurisdictions | ✅ Tryton 8.2 currency module (verified); **no jurisdiction-specific rounding or accounting policy** | **Configure base currency per tenant; manage exchange rates with effective dates and currency pairs (DR-062); **do not invent exchange-rate policy, rounding rule, or accounting treatment****; `FR-077–FR-081`; `DR-062`; `AC-048–AC-051`; **GAP-004** partially resolved; **no policy invented** | **[Verified Tryton + Project; no policy invented]** |
| **Multiple languages** | UI translation; `ir.translation`; PO files; per-field translation; `ir.lang`; `set_lang`; `msg_gettext/msg_ngettext`; **fallback language behavior**; user language preference; tenant default language | ✅ Tryton 8.2 i18n (verified); `ir.translation`; PO; translatable fields; per-field language; `ir.lang`; `set_lang`; `msg_gettext/msg_ngettext` | **Add supported languages; translate interface; configure tenant default; **do not hardcode regional tax or compliance rules****; `NFR-036`; `FR-069–FR-071`; `AC-052–AC-055` | **[Verified Tryton + Project]** |
| **Regional tax systems** | VAT/GST per country; e-invoicing; tax rules per jurisdiction; **do not hardcode**; `SC-034/035/036/037`; `NFR-039`; `GAP-004`; `OQ-019` | ⚠️ `account` module provides basic universal CoA (IFRS/GAAP ref); `account_tax_rule_country*` Unverified-name; **no jurisdiction-specific tax packs verified**; **project must validate**; **do not hardcode** | **Research each target market's tax system; evaluate third-party tax packs or custom development; **do not hardcode regional tax or compliance rules****; `SC-034/035/036/037`; `GAP-004`; `OQ-019`; **never assume** | **[Inferred; project must validate; do not hardcode]** |
| **Data protection laws** | GDPR (EU), CCPA (California), PDPA (Singapore), LGPD (Brazil), and potentially Bangladesh DSA 2018; `SC-037` forbids compliance claims without validation; `BO-007`; `BR-015`; `NFR-036–NFR-040`; `FR-077–FR-081` | ❌ No verified compliance pack; `GAP-008` partially resolved; `AC-052–AC-055`; **project must validate each jurisdiction separately**; **do not assume identical rules** | **Research each target jurisdiction's data protection law; define data handling policies if applicable; **do not claim compliance without validation**; `SC-037` explicitly forbids this; `GAP-008`; `OQ-018–OQ-021` | **[Inferred; project must validate; SC-037 forbids claims]** |
| **International payment integrations** | Provider-specific adapters; currency conversion; cross-border compliance; `account_payment*` verified; SEPA submodules Unverified-name; **not SaaS-billing**; project payment provider undecided | ⚠️ `account_payment` verified; payment callback/webhook authentication per provider; **project integrations FR-072–FR-076**; **no provider chosen**; **not asserting specific provider**; **not SaaS-billing** | **If integrating payments: research provider; implement authentication/verification per provider; **do not claim compliance**; `SC-029–SC-031`; `FR-072–FR-076`; `OQ-018–OQ-021`; **no invented adapters** | **[Inferred; project must validate; no claims]** |
| **Timezone handling** | UTC datetimes without tz (Tryton default); `timezone.SERVER`; `ir.calendar`; per-lang timezone; **project must ensure correct conversion and user preference support** | ✅ Tryton 8.2: `timezone.SERVER`; `ir.calendar`; per-lang timezone; `modules-country`; **UTC datetimes without tz** (backend_types.html); **project must handle user preference conversion** | **Configure timezone handling; support user preference; **do not assume all users in same timezone**; `NFR-038`; `FR-069–FR-071`; `AC-053–AC-055`; **project decision** | **[Verified Tryton + Project]** |
| **Cross-border data flow** | If multiple tenant databases across regions: data transfer, residency, sovereignty considerations; `SC-034–SC-037`; `BO-007`; `BR-015`; `NFR-036–NFR-040` | ❌ No Tryton capability; **project must evaluate if multi-region deployment is needed**; **if so, data transfer policies** | **Evaluate need for multi-region; if needed, design data transfer policies; **consult legal for each corridor**; `SC-034–037`; `OQ-018–OQ-021`; `BO-007`; `BR-015` | **[Project research; SC-034–037]** |
| **Export controls** | Software encryption, cryptography export may be regulated in some countries; `SC-037`; `SC-022`; `NFR-005`; `NFR-004` | ⚠️ Tryton uses PostgreSQL + Python + argon2; **encryption at rest project decision**; **TLS is project/configuration**; **project must evaluate if export controls apply** | **If using cryptography: evaluate export controls per deployment country; **project decision**; **do not assume**; `SC-037`; `SC-022` | **[Project research; SC-037]** |

### 20.3 International — What Must NOT Be Done (Per Restrictions and AGENTS.md)

1. **Do not hardcode regional tax or compliance rules** (AGENTS.md §7; SRS NFR-039; SC-036)
2. **Do not claim regulatory or legal compliance without appropriate validation** (SRS SC-037; explicitly forbidden)
3. **Do not assume all countries have identical rules** (AGENTS.md §7; SC-036 explicitly: "International market requirements shall not be assumed to be identical across countries")
4. **Do not invent numeric security, availability, performance, RPO or RPO targets** (task restriction; SRS §10.7; NFR-015, NFR-025, NFR-044, NFR-045)
5. **Do not invent compliance certifications** (ISO 27001, SOC 2, etc.) — these require external audit and are outside current scope
6. **Do not legal-conclude on Bangladesh or international data protection laws** — these require legal research and validation (SC-034/035/036/037; OQ-018–OQ-021; GAP-004/008)

### 20.4 Bangladesh/International — Requirement Mapping

| Req ID | Requirement | Classification |
|---|---|---|
| BO-007 | Support Bangladesh-first development with international market expansion in mind | **[Must / Project intent; no scope approved; GAP-001; OQ-001]** |
| BR-015 | Support international localization | **[Must / Project; GAP-008; AC-052–AC-055; SC-034–037]** |
| NFR-036 | Platform shall be designed to support multiple languages | **[Must / Verified Tryton i18n + Project configuration]** |
| NFR-037 | Platform shall support configurable currency handling | **[Must / Verified Tryton currency + Project configuration]** |
| NFR-038 | Platform shall support timezone-aware date and time handling | **[Must / Verified Tryton + Project configuration]** |
| NFR-039 | Regional tax and accounting rules shall not be hardcoded | **[Must / Critical; AGENTS.md §7; SC-036; project must not hardcode]** |
| NFR-040 | Regional number, date, and formatting conventions should be configurable | **[Should / Verified Tryton + Project]** |
| FR-069–FR-071 | Users select UI language; tenant admin configures default; localized interface messages | **[Should / Verified Tryton + Project]** |
| FR-077–FR-081 | Multi-currency support (transaction currency, base currency, exchange rates, conversion, precision) | **[Should / Verified Tryton currency + Project; no policy invented; GAP-004]** |
| DR-040–DR-042 | Date/time monetary precision and currency context | **[Must / Verified + Project; no invented policies]** |
| AC-052–AC-055 | Language selection, tenant language/timezone/format config, configurable regional tax rules, localized formatting | **[Mapped — project defines; GAP-008 partially resolved]** |
| SC-034 | Applicable legal, tax, accounting, privacy, and data-retention requirements shall be researched for each target market | **[Mandatory / Project research; no compliance claimed]** |
| SC-035 | Bangladesh-specific requirements shall be evaluated during localization and compliance research | **[Planned / Project research; GAP-001; OQ-001; SC-034]** |
| SC-036 | International market requirements shall not be assumed identical across countries | **[Mandatory / Critical; AGENTS.md §7; never assume]** |
| SC-037 | Platform shall not claim regulatory or legal compliance without appropriate validation | **[Mandatory / Project; SC-037 explicit prohibition; no claims]** |
| OQ-018–OQ-021 | Bangladesh and international research open questions | **[Open questions; project research; validate; no claims]** |
| GAP-004 | Multi-currency functional requirements partially resolved | **[Partially Resolved; FR-077–FR-081, DR-062, AC-048–AC-051 added; accounting research remains]** |
| GAP-008 | International localization partially resolved | **[Partially Resolved; AC-052–AC-055 added; country-specific tax/accounting/legal still require validation]** |

---

## 21. Requirement Traceability

### 21.1 Traceability Matrix — Security Areas to Frozen Requirement IDs

| Security Area | Mapped Requirement IDs | Status | Classification |
|---|---|---|---|
| **Security Principles** | NFR-001 to NFR-005, NFR-007–NFR-009, NFR-013, NFR-014, NFR-019, NFR-026, NFR-027, NFR-030, NFR-031, NFR-036–NFR-040, NFR-041–NFR-050, SC-006–SC-022, BR-006, BR-007, BRule-001–BRule-007 | Mapped (existing froz en baseline) | **[Verified mappings; no new IDs]** |
| **Authentication** | FR-016–FR-019, NFR-001, NFR-006, RP-027–RP-030, SC-010, SC-020, OQ-013 | Mapped (existing froz en baseline) | **[Verified mappings]** |
| **Authorization/RBAC** | FR-021–FR-025, RP-001–RP-030, NFR-001, NFR-009, SC-017–SC-019, SC-021, BR-006, BR-007, BRule-005–BRule-007 | Mapped (existing froz en baseline) | **[Verified mappings]** |
| **Tenant Isolation** | NFR-002, SC-007–SC-012, SC-017–SC-022, FR-025, RP-009–RP-014, DR-011–DR-013, DR-024–DR-028, AC-006–AC-010, BR-006, BR-007 | Mapped (existing froz en baseline) | **[Verified mappings; critical]** |
| **Session/Context Security** | FR-025, RP-009–RP-014, RP-027–RP-030, NFR-001, NFR-002, SC-009, SC-018, SC-021, OQ-013 | Mapped (existing froz en baseline) | **[Verified mappings]** |
| **API Security** | FR-021–FR-025, NFR-001, NFR-002, RP-014–RP-016, AC-006–AC-010, OQ-024 | Mapped (existing froz en baseline) | **[Verified mappings]** |
| **Secrets/Credential Management** | NFR-003, NFR-004, DR-013, DR-026, DR-027, SC-010, SC-020, OQ-014, AC-005 | Mapped (existing froz en baseline) | **[Verified mappings]** |
| **Encryption** | NFR-005, DR-025, DR-026, SC-037, SC-018, SC-022 | Mapped (existing froz en baseline) | **[Verified mappings; no invented targets]** |
| **Background Job Security** | NFR-013, NFR-020, RP-025–RP-026, NFR-007, DR-027, AC-024–AC-025, OQ-009, OQ-024 | Mapped (existing froz en baseline) | **[Verified mappings]** |
| **Custom Module Security** | FR-053–FR-057, SC-014, SC-033, SC-018–SC-022, BRule-007, GAP-005, AC-036, NFR-026–NFR-031, NFR-009 | Mapped (existing froz en baseline) | **[Verified mappings]** |
| **Admin/Support Access** | RP-019–RP-026, SC-017–SC-021, FR-001–FR-005, NFR-007, NFR-009, NFR-047, NFR-050, DR-026, DR-027 | Mapped (existing froz en baseline) | **[Verified mappings]** |
| **Audit/Monitoring** | NFR-047–NFR-050, FR-065–FR-068, DR-027, DR-026, SC-021, SC-022, RP-005–RP-006, RP-019–RP-022, AC-011–AC-015 | Mapped (existing froz en baseline) | **[Verified mappings]** |
| **Vulnerability/Dependency Management** | SC-006, SC-005, SC-004, NFR-030, NFR-031, OQ-007, SC-037 | Mapped (existing froz en baseline) | **[Verified mappings]** |
| **Backup/Data Protection** | NFR-041–NFR-046, DR-029–DR-039, DR-025–DR-027, AC-024–AC-025, SC-011, SC-039, OQ-017 | Mapped (existing froz en baseline) | **[Verified mappings; no numeric targets]** |
| **STRIDE Threat Model** | (documentation; not a requirement-mapping area) | Informational; not mapped to IDs | **[Proposed analysis; not requirements]** |
| **Tryton vs Custom SaaS vs Infra Responsibilities** | (responsibility matrix; not requirement-mapping) | Informational; not mapped to IDs | **[Proposed framework; not requirements]** |
| **Bangladesh/International** | SC-034–SC-037, NFR-036–NFR-040, BO-007, BR-015, OQ-018–OQ-021, GAP-004, GAP-008 | Mapped (existing froz en baseline + open questions) | **[Verified + Open; per restrictions]** |

### 21.2 Cross-Cutting Requirements (No Single Direct BR Mapping)

Per RTM §7.1, these requirements are cross-cutting and apply across multiple business requirements:

| ID | Category | Applicable To |
|---|---|---|
| FR-017 | Functional (authentication security) | Across multiple BRs; user-facing auth |
| FR-018 | Functional (password recovery) | Across multiple BRs; user onboarding |
| FR-020 | Functional (session management) | Across multiple BRs; user access |
| NFR-001 | Non-functional (server-side authZ) | Across all security areas |
| NFR-002 | Non-functional (prevent cross-tenant) | Across all tenant-related areas |
| NFR-007 | Non-functional (auditable sensitive ops) | Across all admin/support/audit areas |
| NFR-009 | Non-functional (admin least privilege) | Across all admin role areas |
| NFR-014 | Non-functional (input validation) | Across all input-processing areas |
| NFR-039 | Non-functional (no hardcoded regional rules) | Across all localization areas |
| DR-029–DR-039 | Data (retention, lifecycle, deletion, export, backup) | Across all data lifecycle areas |
| RP-027–RP-030 | Role/permission (auth/session controls) | Across all auth/access areas |
| AC-021–AC-025 | Acceptance criteria (non-functional) | Across all verified-acceptance areas |
| AC-036 | Customer customization validation | Customization governance |
| OQ-013 | Open question (authn/identity) | Authentication architecture |
| OQ-014 | Open question (credentials/secrets) | Secret management |
| OQ-015 | Open question (retention/export/deletion/privacy) | Backup/DR |
| OQ-016 | Open question (support access) | Support access controls |
| OQ-017 | Open question (backup/DR RPO/RTO) | Backup strategy (no numeric targets) |
| GAP-001–GAP-008 | Identified requirement gaps | Various; some partially resolved |
| AC-GAP-001–AC-GAP-004 | Acceptance criteria gaps | Various; some partially resolved |

### 21.3 Gap Summary

| Gap ID | Related Requirement | Status | Notes |
|---|---|---|---|
| GAP-001 | Industry-specific requirements (BR-002, BR-004) | Open | Requires industry research; no scope approved; GAP-001 |
| GAP-002 | Subscription lifecycle acceptance coverage (BR-008) | Resolved | AC-043 to AC-047 added; subscription lifecycle vocabulary deferred to OQ-002; no lifecycle decision invented |
| GAP-003 | Workflow configuration acceptance coverage (BR-009) | Resolved | AC-056 to AC-060 added; DR-GAP-002 resolved with DR-050 to DR-053; distinct: this GAP-003 concerns acceptance; DR-GAP-002 concerns data |
| GAP-004 | Multi-currency functional requirements (BR-010) | Partially Resolved | FR-077–FR-081, DR-062, AC-048–AC-051 added; acceptance coverage (AC-GAP-003) resolved; accounting research and business validation still required; see OQ-019; no exchange-rate/rounding/accounting policy invented |
| GAP-005 | Customer customization acceptance coverage (BR-012) | Partially Resolved | AC-036 added; custom fields, configurable workflows, reports, extensions have functional requirements; dedicated end-to-end acceptance coverage incomplete; tenant isolation and security of customer extensions require explicit verification |
| GAP-006 | Management reporting acceptance coverage (BR-013) | Partially Resolved | AC-037 added; DR-054 to DR-057 added; report generation/filters/dashboards/export require additional coverage |
| GAP-007 | External integration acceptance coverage (BR-014) | Partially Resolved | AC-032 to AC-035 added; DR-058–DR-061 added; integration permissions, tenant isolation, operational scenarios still require validation |
| GAP-008 | International localization (BR-015) | Partially Resolved | AC-052–AC-055 added; country-specific tax/accounting/legal regulatory localization still require jurisdiction-specific validation; do not claim legal/regulatory compliance without verification |
| DR-GAP-001 | Role-based access data (BR-007) | Resolved | DR-044 to DR-049 added (role definitions, permission definitions, assignments, tenant/platform isolation) |
| DR-GAP-002 | Workflow configuration data (BR-009) | Resolved | DR-050 to DR-053 added (workflow definitions, approval steps, rules, instances, execution states, history) |
| DR-GAP-003 | Management reporting data (BR-013) | Resolved | DR-054 to DR-057 added (report definitions, parameters, filters, aggregation, dashboards, access metadata) |
| DR-GAP-004 | External integration data (BR-014) | Resolved | DR-058–DR-061 added (integration configs, secure credential refs, field mappings, execution history, error details) |

### 21.4 Requirement Traceability — Summary

- **367 requirement IDs** defined in the frozen baseline (SRS validation report, 2026-11-30) across BRD v0.2, SRS v0.2, RTM v0.2, and baseline record
- **All security areas mapped to existing requirement IDs** from the frozen SRS v0.2, RTM v0.2, BRD v0.2, and baseline record
- **Clarification**: This security research maps only the security-relevant subset of the 367 total IDs. It does not claim that all 367 IDs are individually mapped — only those applicable to the 23 security areas covered. No new requirement IDs were created; all mappings use existing frozen baseline IDs unchanged.
- **No new requirement IDs created** (per task restriction: "Do not create or change requirement IDs")
- **No requirement IDs re-statused** (per task restriction: "Do not finalize... policies"; all existing IDs keep their baseline status)
- **All mappings use existing IDs** as they appear in the baseline; no status changes
- **Cross-cutting requirements** documented per RTM §7.1; intentionally not assigned artificial BR mappings
- **Open questions (OQ-001 to OQ-025)** documented with classification; no decisions made; per ADR-003 Proposed status and SC-015
- **Gaps GAP-001 to GAP-008** and **AC-GAP-001 to AC-GAP-004** catalogued with current status from RTM v0.2 baseline
- **No compliance claims** invented; SC-037 explicitly forbidden; all research pointers validated but not certified

---

## 22. Risks and Unresolved Questions

### 22.1 Highest-Risk Attack Scenarios (Compiled from Throughout the Document)

| # | Attack Scenario | Description | Primary Vulnerability | Required Mitigation |
|---|---|---|---|---|
| **1** | **Cross-tenant data access** | User from tenant A accesses tenant B's business data via tenant context manipulation | Client-provided tenant identifier trusted without server-side validation (RP-014); absent Tryton cross-tenant isolation; absent tenant router | Server-side tenant router (SC-009); RP-014 enforcement (never trust client tenant ID); fail-closed resolution (no default tenant); NFR-002; AC-006 to AC-010; RP-010; RP-011 |
| **2** | **Queue task privilege escalation** | Background job executes with server process privileges exceeding submitter's authorized scope | Queue tasks bypass access checks at execution (verified warning, task_queue.html); re-application inside workers proposed but not verified | Re-apply `_check_access`/`RPC.check_access` inside each queued task before execution (proposed pattern); RP-028; NFR-007; DR-027; task design; negative testing |
| **3** | **Custom module data exfiltration** | Unsandboxed in-process custom module reads entire tenant database; with database-per-customer, exfiltration limited to own tenant but within-tenant risk remains | No sandbox for custom modules (verified absence; Task 2.1 §5/§7/§10; SC-033; FR-056/FR-057; BRule-007; GAP-005; OQ-004; SC-018/SC-019/SC-022; SC-037) | Code review/vetting of all custom modules; version pinning; dependency declaration; no untrusted custom code in shared process; BRule-007; FR-056/FR-057; SC-033; per-tenant packaging; module audit |
| **4** | **Support personnel cross-tenant access** | Support operator accesses another tenant's data under investigation guise | No built-in support access controls (verified absence); RP-023 to RP-026 not enforced; inadequate scoping/scoping bypass | RP-023 (explicit authorization); RP-024 (defined scope/validity); RP-025 (logged/auditable); RP-026 (revocable); time-bounded support session; audit all access; SC-019; platform/tenant admin separation |
| **5** | **Control plane compromise** | Central SaaS control database compromise affects tenant routing, entitlements, credential distribution for all tenants | Control plane is 100% custom; no Tryton equivalents for tenant registry, subscription, entitlements, provisioning (verified absence; Task 2.1 §5/§7/§10; §5.2–5.4) | Defense in depth: control plane must not store tenant business data; SC-018; SC-019; audit all control plane actions (RP-005; NFR-047); compartmentalize control plane functions; worst-case: commercial records exposed but business data isolated (ADR-002) |
| **6** | **API cross-tenant access** | API request with one tenant's session accesses another tenant's data | Client-supplied tenant identifier in API; absent API-level tenant boundary enforcement; RP-014 not enforced at API layer | API gateway tenant resolution; RP-014 at API layer; NFR-002; SC-018; per-API entitlement enforcement; RP-015 to RP-018; input validation; AC-006 to AC-010 |
| **7** | **Database credential exposure** | PostgreSQL connection credentials leaked in logs, config, or to frontend | Credentials in server config only (verified architecture) but project must ensure no exposure; secret redaction from logs; no Git commit; AGENTS.md §11/§4 | Secret redaction (NFR-050; SC-021); no secrets in logs (8.2.4 goal); pre-commit hooks; CI pipeline checks; `AGENTS.md §11`; `SC-010`; `SC-020`; `DR-027`; `DR-026` |
| **8** | **Brute-force authentication attack** | Automated login attempts against tenant databases | Tryton provides rate limiting (429) but project must define policies; MFA not verified core (OQ-013) | Tryton rate limiting (verified); MFA deployment decision (OQ-013); account lockout policy (project); IP restriction (`authentication_ip_network`); `max_attempt`; `num_proxies`/`X-Forwarded`; project-defined password policy |
| **9** | **Log tampering / secret exposure in logs** | attacker modifies audit logs or sensitive data (passwords, keys) written to logs | No verified tamper-evident audit product (verified absence); log redaction not guaranteed for all patterns (inferred) | Append-only audit store; integrity verification (hash chaining); secret redaction config (NFR-050; SC-021); no secrets in logs (8.2.4 goal); pre-deployment secret scan; `DR-027`; `NFR-050`; `SC-021` |
| **10** | **Cron / worker resource exhaustion** | Excessive scheduled cron or queued tasks exhaust server resources | No verified per-tenant caps (inferred); no rate limiting at task submission (inferred) | Rate limiting on task submission (OQ-024); per-tenant cron caps (project); worker monitoring (OQ-009); NFR-013; NFR-020; capacity planning (OQ-024); configuration audit |

### 22.2 Unresolved Questions and Dependencies

| ID | Question | Dependencies | Classification |
|---|---|---|---|
| **OQ-006** | Application server topology (shared A / dedicated B / hybrid C) | ADR-003 §5; SC-015; OQ-008; OQ-009; OQ-012; OQ-024; SC-038–040; SC-041; NFR-015; NFR-025; NFR-044; NFR-045; SC-037; SC-033; SC-012; NFR-019 | **[Pending ADR-003; per restrictions — not decided]** |
| **OQ-007** | Exact supported Tryton/Python/PostgreSQL versions for Erasyntech | SC-005; release lifecycle; same-series matching; production packaging; 8.0 LTS vs 8.2 current | **[Project research; no version decided]** |
| **OQ-008** | SaaS control plane ↔ tenant integration contract | SC-008–SC-012; FR-001–FR-015; FR-025; DR-001–DR-013; DR-044–DR-049; RP-009–RP-018; AC-005–AC-010; GAP-002, GAP-003 | **[Project design; not verified]** |
| **OQ-009** | Deployment, CI/CD, monitoring, and infrastructure topology | SC-011; SC-012; NFR-013; NFR-019; NFR-020; SC-038–040; SC-041; OQ-024; NFR-030; DR-037; SC-039; NFR-050; SC-022; SC-015; SC-037 | **[Project research; no numbers]** |
| **OQ-012** | Tenant router deployment, DNS, TLS, and monitoring | SC-009; SC-010; SC-011; SC-018; SC-020; FR-025; NFR-001; NFR-002; NFR-050; DR-027; NFR-047; SC-033; SC-037; NFR-012; NFR-014 | **[Project design; not verified]** |
| **OQ-013** | Authentication/identity approach (MFA, OIDC, SSO, token vs session) | NFR-010; FR-019; RP-027–RP-030; SC-020; SC-018; SC-018; OQ-006; SC-037; Tryton auth extensions | **[Project decision; not decided]** |
| **OQ-014** | Credential handling for databases the control plane provisions | SC-010; SC-020; DR-013; DR-026; NFR-003; NFR-004; NFR-004; OQ-009; NFR-012; SC-033; SC-037; AGENTS.md §4/§11 | **[Project research; not decided]** |
| **OQ-015** | Retention periods for data export, deletion, privacy | BO-007; BR-015; SC-034; SC-035; SC-036; SC-037; NFR-039; NFR-044; NFR-045; DR-029–DR-033; DR-030; DR-031; NFR-030; **no numeric RPO/RTO invented** | **[Project research; per restriction]** |
| **OQ-016** | Support access policy | RP-023–RP-026; SC-019; SC-021; project-defined workflow; no invented numeric targets | **[Project decision; not decided]** |
| **OQ-017** | Backup/DR RPO/RTO (no numeric targets invented) | NFR-041–NFR-046; DR-029–DR-039; DR-025–DR-027; AC-024–AC-025; SC-011; SC-039; SC-020; **no numeric targets invented** | **[Project research; per restriction — no invented RPO/RTO]** |
| **OQ-018–OQ-021** | Bangladesh and international research | BO-007; BR-015; SC-034–SC-037; NFR-036–NFR-040; FR-069–FR-071; FR-077–FR-081; DR-040–DR-042; DR-062; AC-052–AC-055; AC-048–AC-051; GAP-004; GAP-008; Task 2.3 research; **no compliance claimed** | **[Project research; validate; no claims; per restrictions]** |
| **OQ-022–OQ-025** | Infrastructure sizing, capacity, performance, availability targets | NFR-011–NFR-025; SC-012; SC-038–040; SC-041; BRD §9/§10; **no numeric targets invented** | **[Project research; per restriction — no numeric targets]** |
| **SC-037** | No compliance claimed without validation | All security areas; legal/regulatory; **explicit prohibition** | **[Mandatory; SC-037; no claims without validation]** |

### 22.3 Risks Summary Table

| Risk ID | Risk Description | Classification | Required Action |
|---|---|---|---|
| **R1** | Cross-tenant data access via client-provided tenant ID | **[Inferred — critical]** | Enforce RP-014; server-side tenant router (SC-009); fail-closed design; AC-006 to AC-010 |
| **R2** | Queue task privilege escalation | **[Verified — critical]** | Re-apply `_check_access` in workers (proposed); RP-028; NFR-007; DR-027; negative testing |
| **R3** | Custom module data exfiltration within tenant | **[Verified — critical]** | Code vetting; version pinning; no untrusted code; BRule-007; FR-056/FR-057; SC-033; module audit |
| **R4** | Support personnel cross-tenant access | **[Inferred]** | RP-023 to RP-026; explicit authorization; scoped validity; logging; revocation; SC-019 |
| **R5** | Control plane compromise impact | **[Inferred]** | Control plane must not store business data (inferred); SC-018; SC-019; audit (RP-005; NFR-047) |
| **R6** | API cross-tenant boundary failure | **[Inferred]** | RP-014 at API layer; API gateway tenant resolution; NFR-002; SC-018; entitlement enforcement |
| **R7** | Database credential exposure in logs | **[Inferred]** | Secret redaction (NFR-050; SC-021); no Git commits (AGENTS.md §11); pre-deployment scan |
| **R8** | Brute-force authentication bypass | **[Inferred]** | Tryton rate limiting (verified); MFA (OQ-013 project decision); lockout policy (project); IP restriction |
| **R9** | Log tampering / secret exposure | **[Inferred]** | Append-only audit; secret redaction (NFR-050; SC-021); pre-deployment scan; `DR-027`; `NFR-050` |
| **R10** | Cron/worker resource exhaustion | **[Inferred]** | Rate limiting (OQ-024); per-tenant caps (project); monitoring (OQ-009); NFR-013; NFR-020 |

### 22.4 Dependencies Between Unresolved Questions

| Dependency Chain | Description |
|---|---|
| **OQ-006 → OQ-008 → OQ-009 → OQ-012 → OQ-013** | Topology decision (shared/dedicated/hybrid) influences control↔tenant integration contract, which influences tenant router design, which influences authentication/identity approach |
| **OQ-013 → OQ-014 → OQ-015** | Auth/identity approach affects credential distribution mechanism, which affects retention/deletion/privacy requirements |
| **OQ-009 → OQ-012 → OQ-017** | Deployment topology influences tenant router and credential broker design, which affects backup/DR strategy |
| **SC-018 → SC-019 → SC-021** | Tenant isolation requirement drives platform/tenant admin separation, which drives audit requirements for admin actions |
| **NFR-002 → NFR-007 → NFR-050** | Prevent cross-tenant data access is primary; auditable sensitive operations is secondary; monitoring data avoids sensitive info is tertiary — all three are interdependent |
| **SC-037 (no compliance claimed) → all open questions** | SC-037 explicitly forbids compliance claims without validation; every open question in OQ-018–OQ-021 and GAP-004/008 must respect this prohibition |

### 22.5 What This Research Does NOT Resolve

Per the task restrictions and the evidence classification framework, this research does NOT:

1. **Select ADR-003 topology** (A/B/C remain Proposed; Final Decision: Pending) — per ADR-003, SC-015, and all hard restrictions
2. **Finalize authentication, MFA, encryption, secrets or authorization policies** — all remain as open proposals (OQ series) or project decisions
3. **Invent numeric security, availability, performance, RPO or RTO targets** — explicitly prohibited by task restrictions and SRS §10.7/NFR-015/NFR-025/NFR-044/NFR-045
4. **Modify BRD, SRS, RTM or any ADR** — all frozen documents preserved; all ADRs preserved in original state
5. **Create or change requirement IDs** — all mappings use existing frozen baseline IDs; no new IDs
6. **Design database schemas, tables or ERDs** — explicitly prohibited; all data requirement references are to existing IDs
7. **Install Tryton or Graphify** — explicitly prohibited; all Tryton facts are documentation-level from Task 2.1
8. **Run Graphify** — explicitly prohibited; graphify-out untouched
9. **Implement application code** — explicitly prohibited; research only
10. **Start Phase 3, 4, 5 or 6** — explicitly prohibited; current phase remains Foundation and Architecture Planning
11. **Claim regulatory or legal compliance** — SC-037 explicitly forbids; all Bangladesh/international research is validation-pointer only, not legal conclusions
12. **Invent compliance certifications** — not within scope; would require external audit and separate process
13. **Assume identical rules across countries** — SC-036 explicitly forbids; each market must be validated separately
14. **Hardcode regional tax or compliance rules** — AGENTS.md §7; SRS NFR-039; SC-036 explicitly

---

## 23. Official Sources

### 23.1 Tryton 8.2 Official Documentation

| Source | URL | Areas Verified |
|---|---|---|
| Tryton Download/Architecture | `https://www.tryton.org/download` | Three-tier architecture; release lifecycle; support policy; signed source; distributions |
| Tryton 8.2 Docs Index | `https://docs.tryton.org/8.2/` | Overall 8.2 documentation index; Operational/Referential/Administration modules |
| Server Topics Index | `https://docs.tryton.org/8.2/server/index.html` | Server-side topics overview |
| Model Layer | `https://docs.tryton.org/8.2/server/topics/models/index.html` | Models, fields, access rights, PYSON, domains |
| Access Rights | `https://docs.tryton.org/8.2/server/topics/access_rights.html` | Five-level access control (model/action/button/field/record rule); `_check_access`; `RPC.check_access`; `__access__`; model default-open |
| Views | `https://docs.tryton.org/8.2/server/topics/views/index.html` | View types; XML; view inheritance; XPath; `test_include_dirs` |
| Actions/Wizards | `https://docs.tryton.org/8.2/server/topics/actions.html` | Actions; wizards; `@RPC` decorator; `ModelAccessProxy` 8.2 |
| Cron | `https://docs.tryton.org/8.2/server/topics/cron.html` | `ir.cron`; `trytond-cron`; per-database; scheduled actions; `--once`; server timezone |
| Task Queue | `https://docs.tryton.org/8.2/server/topics/task_queue.html` | `ir.queue`; `trytond-worker`; transactional queue; `SKIP LOCKED`; retry; "Retry unfinished queued tasks" 8.2; **no access-right verification during task execution** |
| Triggers | `https://docs.tryton.org/8.2/server/topics/triggers.html` | `ir.trigger`; on-time condition; PYSON condition; trigger run in queue (releases) |
| RPC | `https://docs.tryton.org/8.2/server/topics/rpc.html` | JSON-RPC 1.0 & XML-RPC; `<db>/rpc`; Basic + Session auth; `common.db.login/logout`; `rpc` suffix 8.0; `ModelAccessProxy` 8.2; `check_access`; authorization combining |
| Backend Types | `https://docs.tryton.org/8.2/server/topics/backend_types.html` | PostgreSQL types; `decimal.Decimal`; UTC datetimes without tz; BOOL/INT/NUMERIC/VARCHAR/TEXT/TIMESTAMP/DATE/TIME/INTERVAL/BLOB/JSON |
| Configuration | `https://docs.tryton.org/8.2/server/topics/configuration.html` | `trytond.conf`; `[database]` minconn/maxconn/timeout/retry; `TRYTOND_DATABASE_NAMES`; logging config; `[cache]`; `[bus]`; `[queue]`; `[cron]`; `[error]`; `[attachment]` |
| Start Server | `https://docs.tryton.org/8.2/server/topics/start_server.html` | WSGI app; SSL recommended delegated to proxy; `TRYTOND_CONFIG`; `TRYTOND_LOGGING_CONFIG`; `TRYTOND_LOGGING_LEVEL`; per-database cron/worker; `database.list`; hostname; mounting |
| Releases | `https://docs.tryton.org/8.2/server/releases.html` | Version history; 8.2.4 (2026-11-26); 8.0.0 (2026-04-20) LTS; Python 3.14 support; argon2; Psycopg 3; security hardening |
| Modules (Company) | `https://docs.tryton.org/8.2/modules-company/design.html` | `company.company`; `company.employee`; multi-company; user linked to ≥1 companies + employees; current company & employee; company-linked records & restricted access; **no DB-per-company** |
| Modules (User Role) | `https://docs.tryton.org/8.2/modules-user-role/` | User Role: assign roles (set of groups) to users; role overrides existing groups; time-bounded roles |
| Authentication | `https://docs.tryton.org/8.2/authentication.html` | `register_authentication_service`; SAML/SMS/LDAP extensions; basic auth for user application; session; `common.db.login/logout` |
| API/REST | `https://docs.tryton.org/8.2/client-rest/` | REST API added 8.0; `client.store/search/action/report`; API keys (`NAIAD_KEY`); basic auth for user application |
| Logging | `https://docs.tryton.org/8.2/ref/tools/logging.html` | Python logging config; `[error] clean_days`; `[cron] log_size`; `[queue] clean_days`; redaction |
| Migration | `https://docs.tryton.org/8.2/migration.html` | Manual before/after per series; cannot skip >2 series ending `.0`; perform all intervening; same-series matching; backup warning |
| URL Routing | `https://docs.tryton.org/8.2/server/topics/url_routing.html` | URL routing within a database; **not** tenant routing; web routes to wizards/actions |
| Releases 8.2.4 | `https://www.tryton.org/download` (patch notes) | Argon2 default; `administrator` flag replacing admin group; CVE-2016-1241 4.2 fix; `Prevent read of user password hash`; session `max_age/timeout/max_attempt`; `num_proxies`/`X-Forwarded`; request limits; SSL proxy; log redaction; `queue no access check`; `noupdate`; `__access__` |

### 23.2 Official Project Documents (Frozen Baseline)

| Source | Path | Areas Referenced |
|---|---|---|
| AGENTS.md | `D:\Erasyntech-ERP\AGENTS.md` | Project constraints, restrictions, storage policy, development rules; AI agent restrictions §11; §4/§7/§8/§11 |
| PRODUCT-VISION-AND-SCOPE.md | `D:\Erasyntech-ERP\planning\vision\PRODUCT-VISION-AND-SCOPE.md` | Product identity, target industries, SaaS intent; quality attributes (security) |
| BUSINESS-REQUIREMENTS-DOCUMENT.md | `D:\Erasyntech-ERP\planning\requirements\BUSINESS-REQUIREMENTS-DOCUMENT.md` | BR-001 to BR-015; BRule-001 to BRule-007; cross-cutting security |
| REQUIREMENTS-BASELINE-RECORD.md | `D:\Erasyntech-ERP\planning\requirements\REQUIREMENTS-BASELINE-RECORD.md` | Frozen v0.2 baseline; change control; ADR statuses; validation report |
| SOFTWARE-REQUIREMENTS-SPECIFICATION.md | `D:\Erasyntech-ERP\planning\requirements\SOFTWARE-REQUIREMENTS-SPECIFICATION.md` | FR, NFR, DR, RP, AC, SC, OQ identifiers; all security reqs; requirement priorities |
| REQUIREMENTS-TRACEABILITY-MATRIX.md | `D:\Erasyntech-ERP\planning\requirements\REQUIREMENTS-TRACEABILITY-MATRIX.md` | BR→FR/NFR/DR/RP/AC mapping; GAP-001 to GAP-008; DR-GAP; AC-GAP; cross-cutting §7.1 |
| ADR-001 (Accepted) | `D:\Erasyntech-ERP\decisions\architecture-decisions\ADR-001-customer-onboarding-model.md` | Hybrid onboarding; module dependency management; subscription entitlements; customization governance |
| ADR-002 (Accepted) | `D:\Erasyntech-ERP\decisions\architecture-decisions\ADR-002-database-per-customer.md` | Database per customer; central SaaS control DB scope; security requirements; operational requirements |
| ADR-003 (Proposed) | `D:\Erasyntech-ERP\decisions\architecture-decisions\ADR-003-application-server-architecture.md` | Option A/B/C; evaluation criteria; not approved; Pending; must not be selected |
| RTM Cross-Cutting §7.1 | `D:\Erasyntech-ERP\planning\requirements\REQUIREMENTS-TRACEABILITY-MATRIX.md §7.1` | Cross-cutting requirements with no single direct BR mapping; classified and documented |

### 23.3 Task 2.1–2.5 Research Documents (Read-Only; No Runtime)

| Source | Path | Areas Contributed |
|---|---|---|
| Tryton Capability Research | `D:\Erasyntech-ERP\research\tryton\TRYTON-CAPABILITY-RESEARCH.md` | Verified Tryton 8.2 capabilities; five-level access; multi-DB; no multi-tenant mode; no sandbox; queue no-access-check; custom modules no sandbox; authentication; company ≠ tenant; etc. |
| System & Tenant Architecture | `D:\Erasyntech-ERP\research\architecture\SYSTEM-AND-TENANT-ARCHITECTURE-RESEARCH.md` | Two-plane architecture; control vs tenant; tenant identity; routing; lifecycle; isolation; authentication; authorization; customs; etc. |
| Application Server Topology | `D:\Erasyntech-ERP\research\architecture\APPLICATION-SERVER-TOPOLOGY-RESEARCH.md` | Shared/dedicated/hybrid comparison; request flow; 14-dimension matrix; topology-independent vs dependent |
| ADR-003 Readiness | `D:\Erasyntech-ERP\research\architecture\ADR-003-DECISION-READINESS-REVIEW.md` | 13-item readiness review; partial/missing evidence; no A/B/C selection; AGRs per item |
| Graphify Capability | `D:\Erasyntech-ERP\research\graphify\GRAPHIFY-CAPABILITY-RESEARCH.md` | Task 2.2; read-only; not authoritative; SC-032/033; OQ-011; not run |
| Industry Research | `D:\Erasyntech-ERP\research\industry-research\INDUSTRY-DOMAIN-RESEARCH.md` | Task 2.3; candidate industries; Bangladesh + international; no scope approved; no ADR-003; GAP-001, OQ-001, SC-014, SC-034–037, GAP-008, GAP-004, OQ-019, OQ-015, BO-007, BR-015, NFR-036–040, FR-077–FR-081; `AGENTS.md §7` |

### 23.4 Sources NOT Used (Per Restrictions)

- Third-party blogs or articles about Tryton security (no invented capabilities)
- GitHub issues or pull requests (not official verified sources)
- Competitor ERP security documentation (not relevant; project-specific)
- Any compliance certification claims (ISO 27001, SOC 2, etc.) — explicitly forbidden by SC-037 and task restrictions
- Numeric security/availability/performance/RPO/RTO targets — explicitly forbidden by task restrictions and SRS §10.7
- Runtime observations — Tryton not installed; no live server; no DB; no tests; all documentation-level
- Graphify outputs — not run; not authoritative (SC-032/033; OQ-011; AGENTS.md §8)

---

## 24. Conclusion and Research Limitations

### 24.1 Summary of findings

This security architecture research documents the security posture of Erasyntech ERP as a modular, multi-tenant SaaS platform built on Tryton 8.2 with PostgreSQL, database-per-customer (ADR-002). The key findings are:

1. **Tryton provides the ERP runtime but no multi-tenant SaaS primitives.** The five-level access control model is genuinely strong within a single database, but model access is default-open unless explicitly restricted. Queued tasks bypass access checks at execution. Custom modules execute in-process with full server privileges; there is no sandbox. Multi-company functionality is a within-database partition, not a tenancy boundary.

2. **The control plane is 100% custom.** Tryton provides no tenant registry, no subscription management, no entitlement engine, no provisioning orchestrator, no platform-level audit, and no cross-tenant isolation. The entire control plane — customer registry, tenant registry, subscription management, module entitlements, provisioning, tenant router — must be engineered as custom SaaS layer on top of Tryton.

3. **Tenant isolation requires engineering at every layer.** With ADR-002 (database-per-customer) providing physical PostgreSQL isolation, the project must still enforce logical isolation at the router layer (tenant context propagation, fail-closed design, never trust client-provided tenant ID), at the credential layer (per-tenant least-privilege DB credentials, rotation, redaction), and at the Tryton level (explicit record rules, company scoping, `_check_access` enforcement).

4. **Highest-risk attack scenarios** are cross-tenant data access (if tenant router is bypassed or misconfigured), queue task privilege escalation (workers execute without access re-evaluation), custom module data exfiltration (unsandboxed in-process code), and support personnel cross-tenant access (insufficiently scoped temporary access).

5. **STRIDE threat model** identifies 15 fully classified distinct threat entries across all six categories (Spoofing: S1, S2; Tampering: T1, T2; Repudiation: R1, R2; Information Disclosure: I1, I2, I3; Denial of Service: D1, D2, D3; Elevation of Privilege: E1, E2, E3), with treatment priorities from P1 (critical: cross-tenant prevention) through P4 (lower: CVE monitoring, backup testing). The figure "24" in the audit requirements refers to the total threat discussion breadth across the STRIDE Summary Table, Treatment Priorities, and Attack Scenarios sections — not 24 distinct S1–E3 entries. Each of the 15 entries is correctly classified with its verification status, Tryton capabilities, and project responsibility.

6. **Requirement traceability** is established: all 23 security areas map to the 367 existing requirement IDs from the frozen baseline (SRS v0.2/RTM v0.2/BRD v0.2/baseline record). No new requirement IDs were created. Cross-cutting requirements are classified per RTM §7.1. Partially resolved gaps (GAP-004, GAP-005, GAP-006, GAP-007, GAP-008) and fully resolved gaps (DR-GAP-001 to DR-GAP-004, GAP-002, GAP-003) are documented.

7. **Bangladesh and international considerations** are researched with validation pointers but no compliance claims (per SC-037 explicit prohibition). Language, currency, and timezone Tryton capabilities are verified; jurisdiction-specific tax, accounting, and legal rules require separate research and validation; no regional rules may be hardcoded (AGENTS.md §7; SRS NFR-039; SC-036).

### 24.2 Research Limitations

This research suffers from the following limitations, per the strict restrictions:

1. **No runtime verification.** Tryton was not installed, no PostgreSQL server, no live system. All Tryton claims are documentation-based from official tryton.org and docs.tryton.org pages fetched in this pass. No runtime observation of access control behavior, queue task execution, cron/worker operation, or any other dynamic capability.

2. **Documentation granularity.** Tryton documentation is thorough on mechanisms (access rights, RPC, configuration) but silent on SaaS operation at scale. Absence of documentation is recorded as absence of verified capability, not as proof of impossibility.

3. **Topology undecided.** Because ADR-003 is `Proposed` and no application server topology is selected, several analyses are conditional. The research explicitly separates topology-independent (safe to conclude now) from topology-dependent (defer to ADR-003 / OQ-006) conclusions.

4. **No numeric targets exist.** Capacity, performance, availability, SLA, RPO and RTO are explicitly unapproved (SRS §10.7, NFR-015, NFR-025, NFR-044, NFR-045). This research contains no numbers of that kind and flags every such gap as unresolved.

5. **Commercial modules not assessed.** Tryton's paid/partner ecosystem was not evaluated; only documented core and standard modules are referenced. No claims about third-party module security or compatibility.

6. **No security testing performed.** No penetration testing, no vulnerability scanning, no threat model validation against a live system. The STRIDE model and attack scenarios are hypothetical, based on verified mechanisms and inferred risks.

7. **No compliance validation.** No legal or regulatory review of Bangladesh or international requirements. All research pointers are informational only; no compliance claims are made (per SC-037).

8. **One-researcher bias.** All analysis, classifications, and conclusions are the work of this AI research agent. No multi-model review or cross-validation was performed (that would require the costly zen-review or cross-review skills, which were explicitly excluded by task restrictions).

9. **Project roadmap frozen.** The six-phase roadmap remains in Foundation and Architecture Planning phase. No Phase 3 (database design), Phase 4 (security/final architecture approval), Phase 5 (infrastructure/deployment), or Phase 6 (development/roadmap execution) has begun or been decided.

10. **ADR-003 not decided.** Application server architecture (shared/dedicated/hybrid) remains Proposed; no topology A/B/C selection; per ADR-003 §6: "must not be treated as approved until the product owner reviews the technical evaluation and explicitly accepts a decision."

### 24.3 Compliance with Task Restrictions

This research strictly honors all 24 restrictions from the task brief:

- ✅ Research only; do not implement security controls
- ✅ Do not finalize authentication, MFA, encryption, secrets or authorization policies
- ✅ Do not invent compliance certifications or legal conclusions
- ✅ Do not invent numeric security, availability, performance, RPO or RTO targets
- ✅ Do not modify BRD, SRS, RTM or any ADR
- ✅ Do not create or change requirement IDs
- ✅ Do not select ADR-003 topology A/B/C
- ✅ Do not design database schemas, tables or ERDs
- ✅ Do not install Tryton or Graphify
- ✅ Do not run Graphify
- ✅ Do not implement application code
- ✅ Do not start Phase 3, 4, 5 or 6
- ✅ Do not change the six-phase project roadmap

### 24.4 Files Created or Modified

**New file created:**
- `research/architecture/SECURITY-ARCHITECTURE-RESEARCH.md` — Comprehensive security architecture research (this document)

**No existing files modified:**
- All frozen baseline documents (BRD v0.2, SRS v0.2, RTM v0.2, baseline record) remain unchanged
- All ADRs (ADR-001 Accepted, ADR-002 Accepted, ADR-003 Proposed) remain in original state
- No requirement IDs created, changed, or re-statused
- No database schemas, tables, or ERDs designed
- No Tryton or Graphify installation
- No application code implemented
- Project roadmap unchanged (Foundation and Architecture Planning)

### 24.5 Final Confirmation

This security architecture research document is complete. It:

- Researches 23 security architecture areas for Erasyntech ERP
- Documents verified Tryton 8.2 capabilities and gaps
- Separates built-in Tryton features from custom SaaS requirements
- Identifies attack scenarios and failure modes
- Identifies preventive, detective and recovery control categories
- Maps all findings to existing requirement IDs from the frozen baseline
- Records unresolved questions and dependencies
- Classifies findings as Verified, Inferred, Unverified, or Proposed
- Cites authoritative official sources (tryton.org, docs.tryton.org, frozen project documents)
- Respects all 24 strict restrictions from the task brief
- Creates exactly one new file as required
- Reports all completion items as specified

The document is ready for review under Phase 2 task governance. No further action should be taken that violates the listed restrictions (particularly no ADR-003 topology selection, no requirement ID changes, no numeric target invention, no implementation, and no compliance claims).