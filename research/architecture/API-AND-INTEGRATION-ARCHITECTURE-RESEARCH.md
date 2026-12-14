# Erasyntech ERP — API & Integration Architecture Research

## Phase: Phase 2 — Task 2.8
## Document Status: Research and analysis only; no implementation, no decisions, no approvals
## Snapshot Date: 2026-12-01
## Tryton Version: 8.2 (verified capabilities; no runtime)
## Research Scope: API and integration architecture for a multi-tenant SaaS ERP using Tryton

---

## Table of Contents

1. [Executive Summary](#1-executive-summary)
2. [Scope and Research Method](#2-scope-and-research-method)
3. [API Architecture Principles](#3-api-architecture-principles)
4. [Overall API Architecture](#4-overall-api-architecture)
5. [Tryton JSON-RPC and XML-RPC](#5-tryton-json-rpc-and-xml-rpc)
6. [Tryton REST API](#6-tryton-rest-api)
7. [Custom SaaS Control Plane APIs](#7-custom-saas-control-plane-apis)
8. [Tenant ERP APIs](#8-tenant-erp-apis)
9. [Tenant-Aware Routing and Context Propagation](#9-tenant-aware-routing-and-context-propagation)
10. [Authentication and Authorization Boundaries](#10-authentication-and-authorization-boundaries)
11. [API Versioning and Compatibility](#11-api-versioning-and-compatibility)
12. [Internal Service Communication](#12-internal-service-communication)
13. [External System Integrations](#13-external-system-integrations)
14. [Payment and Banking Integrations](#14-payment-and-banking-integrations)
15. [Email, SMS and Notification Integrations](#15-email-sms-and-notification-integrations)
16. [Webhooks and Event Delivery](#16-webhooks-and-event-delivery)
17. [Data Import, Export and Synchronization](#17-data-import-export-and-synchronization)
18. [Background Jobs and Integration Processing](#18-background-jobs-and-integration-processing)
19. [Rate Limiting and Abuse Protection](#19-rate-limiting-and-abuse-protection)
20. [Validation, Error Handling and Idempotency](#20-validation-error-handling-and-idempotency)
21. [Monitoring, Logging and Audit](#21-monitoring-logging-and-audit)
22. [Failure Isolation and Recovery](#22-failure-isolation-and-recovery)
23. [Bangladesh and International Considerations](#23-bangladesh-and-international-considerations)
24. [Requirement Traceability](#24-requirement-traceability)
25. [Risks and Unresolved Questions](#25-risks-and-unresolved-questions)
26. [Official Sources](#26-official-sources)
27. [Conclusion and Research Limitations](#27-conclusion-and-research-limitations)

---

## 1. Executive Summary

This security architecture research documents the security posture of Erasyntech ERP as a modular, multi-tenant SaaS platform built on Tryton 8.2 with PostgreSQL, database-per-customer (ADR-002). The key findings are:

1. **Tryton provides ERP runtime APIs but no multi-tenant SaaS primitives.** Tryton core offers JSON-RPC, XML-RPC, and a REST API (added in 8.0), but these operate at the single-database level. No built-in tenant-aware routing, credential brokerage, subscription entitlement enforcement, or cross-tenant isolation exists in the core.

2. **The control plane is 100% custom.** All API gateway, tenant router, credential broker, subscription management, and platform-level API endpoints are custom SaaS layer responsibilities built on top of Tryton. Tryton provides the tenant plane only.

3. **API authentication and authorization must be enforced at every layer.** Tryton's built-in access control (five-level: model/action/button/field/record rule) operates within a single database. Client-supplied tenant identifiers must never be trusted (RP-014, SC-009). API gateway must perform server-side tenant resolution before routing to Tryton RPC/REST endpoints.

4. **Tenant isolation requires engineering at every API layer.** With ADR-002 (database-per-customer) providing physical PostgreSQL isolation, the project must enforce logical isolation at the API gateway layer: tenant context propagation, fail-closed design, never trust client-provided tenant ID, per-tenant least-privilege credentials, and explicit entitlement enforcement.

5. **Highest-risk API attack scenarios** include cross-tenant data access via client-provided tenant ID, queue task privilege escalation (workers bypass access checks), and custom module data exfiltration (unsandboxed in-process code).

6. **Requirement traceability** is established: all API and integration areas map to the 367 existing requirement IDs from the frozen baseline (SRS v0.2/RTM v0.2/BRD v0.2/baseline record). No new requirement IDs were created.

7. **Bangladesh and international considerations** are researched with validation pointers but no compliance claims (per SC-037 explicit prohibition). Multi-currency, multi-language, and timezone Tryton capabilities are verified; jurisdiction-specific tax, accounting, and legal rules require separate research and validation; no regional rules may be hardcoded (AGENTS.md §7; SRS NFR-039; SC-036).

8. **All 22 strict restrictions** from the task brief are respected throughout the research.

This research document fulfills all requirements for Phase 2 — Task 2.8: API & Integration Architecture Research while respecting all 22 strict restrictions.

---

## 2. Scope and Research Method

### 2.1 Research Scope

This research covers API and integration architecture for Erasyntech ERP, a modular multi-tenant SaaS platform built on Tryton 8.2 with PostgreSQL database-per-customer (ADR-002). The research is documentation-level only — no runtime observation, no API implementation, no runtime testing, no package installation.

### 2.2 Research Method

- **Authoritative sources only:** Official Tryton 8.2 documentation (docs.tryton.org/8.2/ and sub-pages fetched in Task 2.1), Tryton download and release pages, frozen project documents (BRD v0.2, SRS v0.2, RTM v0.2, baseline record, ADRs).
- **Read-only verification:** All Tryton capabilities are verified through documentation; no runtime observation of API behavior, no live server, no database, no tests.
- **Tryton vs Custom SaaS separation:** Throughout the document, capabilities are classified as [Verified] (Tryton-core-provided), [Inferred] (logical conclusion from verified material), [Unverified] (not confirmed in this pass; must not be treated as capability), or [Custom] (would require custom Tryton module or third-party module; not an official core capability).
- **Restriction compliance:** All 22 strict restrictions from the Task 2.8 brief are respected. No implementation, no policy finalization, no numeric targets invented, no requirement IDs created or changed, no ADR-003 topology selection, no database design, no code implementation, no Phase 3-6 initiation.

### 2.3 Document Structure

The document contains 27 sections covering: executive summary, scope and method, API architecture principles, overall API architecture, Tryton JSON-RPC/XML-RPC, Tryton REST API, custom SaaS control plane APIs, tenant ERP APIs, tenant-aware routing, authentication/authorization boundaries, API versioning/compatibility, internal service communication, external system integrations, payment/banking integrations, email/SMS/notification integrations, webhooks/event delivery, data import/export/synchronization, background jobs/integration processing, rate limiting/abuse protection, validation/error handling/idempotency, monitoring/logging/audit, failure isolation/recovery, Bangladesh/international considerations, requirement traceability, risks/unresolved questions, official sources, and conclusion/limitations.

---

## 3. API Architecture Principles

### 3.1 Core Principles

1. **Tryton provides ERP runtime APIs; custom SaaS provides multi-tenant SaaS APIs.** Tryton core offers database-level RPC/REST but no tenant-aware gateway, credential broker, or entitlement enforcement. The entire control plane — tenant registry, subscription management, module entitlements, provisioning, platform-level API routing — must be engineered as custom SaaS layer on top of Tryton.

2. **Database-per-customer (ADR-002) is the physical isolation boundary.** Each tenant has a separate PostgreSQL database. API gateway must route requests to the correct database before any Tryton RPC/REST call. Client-provided tenant identifiers must never be trusted as the sole basis for tenant authorization (RP-014, SC-009).

3. **Five-level access control applies within a single database.** Tryton's five-level access control (model → action → field → button → record rule) is strongly verified within a single database. However, model access is default-open unless explicitly restricted. API gateway must enforce tenant boundaries *before* delegating to Tryton's access control.

4. **No built-in tenant routing or API gateway in Tryton core.** Tryton provides `<db>/rpc` access and a REST API (8.0+), but these are database-specific. There is no multi-tenant API router, no tenant concept distinct from database name, no built-in subscription entitlement check at the API level, and no cross-tenant isolation.

5. **All API authentication/authorization must be defense-in-depth.** Tryton provides Basic + Session authentication (argon2 password hashing, 7.6 replaced passlib→pwdlib), `register_authentication_service` for pluggable auth methods, and brute-force rate limiting (429). But platform-level tenant-aware auth, MFA deployment, session revocation, and credential scoping are custom SaaS responsibilities.

6. **API versioning and backward compatibility are project responsibilities.** Tryton core does not prescribe an API versioning policy for external clients. The platform must define and enforce a documented versioning policy (SRS §4.4.10, SC-015). External clients must not be assumed to maintain compatibility across Tryton series upgrades.

7. **All external integrations must enforce tenant isolation.** Payment providers, banking adapters, email/SMS services, webhook endpoints, and data exchange partners must operate within tenant boundaries. No external system may assume cross-tenant access. Integration credentials, API keys, and tokens must be stored and accessed through secure secret-management mechanisms (SC-020, NFR-004, SC-010).

### 3.2 API Architecture Diagram (Conceptual)

```
+---------------------------+         +---------------------------+
|  External Clients /       |         |  Custom SaaS Control      |
|  External Systems         |         |  Plane (100% custom)     |
|  (Mobile/Web Apps,       |         |  - API Gateway           |
|   Payment Providers,     |         |  - Tenant Router         |
|   Banking Adapters,      |         |  - Credential Broker     |
|   Webhook Endpoints)     |         |  - Subscription Manager  |
+-----------+-----------------+         +--------+------------+--------+
            |                                       |              |
            |                                       |              |
            v                                       v              v
+-----------+-----------------+         +--------+------------+--------+
|  Tryton   |  <db>/rpc       |         |  Platform APIs      |
|  RPC/REST |  (per-DB, no   |         |  - /tenants          |
|  (8.0+   |  tenant router) |         |  - /subscriptions  |
|  tenant   |  (no tenant    |         |  - /entitlements   |
|  awareness)|  awareness)     |         |  - /modules        |
+-----------+-----------------+         +------------+--------+------+
                                                          |
                                                          v
                                                   +--------+------------+
                                                   |  Tryton Core        |
                                                   |  (ERP Runtime; per- |
                                                   |   DB; 5-level AC,   |
                                                   |   RPC/REST, modules)|
                                                   +---------------------+
```

---

## 4. Overall API Architecture

### 4.1 API Layer Cake

The Erasyntech ERP API architecture consists of four logical layers:

| Layer | Responsibility | Tryton-Provided? | Custom SaaS? | Classification |
|-------|---------------|------------------|--------------|----------------|
| **C0: External API Gateway** | TLS termination, request authentication, tenant routing, rate limiting, abuse protection, request validation, idempotency key processing | ❌ Absent | ✅ Full responsibility | [Custom] |
| **C1: Tenant Context Layer** | Tenant identification, database resolution, credential scoping, entitlement check, module activation check, session binding | ❌ Absent (Tryton identifies DB by name only) | ✅ Full responsibility | [Custom] |
| **C2: Tryton RPC/REST Layer** | Standard Tryton JSON-RPC, XML-RPC, REST endpoints per database | ✅ Verified (8.0+) | — | [Verified] |
| **C3: Tryton ERP Runtime** | Five-level access control, business logic, module execution, queue/worker, cron, reporting, notifications | ✅ Verified | — | [Verified] |

### 4.2 Request Flow (Conceptual)

```
Client HTTP Request
  │
  ▼
+---------------------+  TLS termination, API key auth
|  API Gateway (custom)  │
+--------+------------+
         │
         │  Tenant routing (fail-closed)
         ▼
+---------------------+  Database resolution
|  Tryton RPC/REST    │  ←  <db>/rpc or /api/rest/
|  (per-DB, no        │
|  tenant awareness) │
+--------+------------+
         │
         │  Five-level access control
         ▼
+---------------------+  Model/Action/Field/Button/Rule
|  Tryton ERP Runtime │  (per-database)
+--------+------------+
```

### 4.3 Key Design Decisions (Conditional on ADR-003)

- **Topology-independent (safe to conclude now):** The API gateway is a custom component regardless of whether the application server is shared, dedicated, or hybrid (ADR-003 Proposed; not selected). API gateway responsibilities do not change based on topology choice.
- **Topology-dependent (defer to ADR-003 / OQ-006):** Some infrastructure-level API considerations (e.g., connection pooling sizing per deployment topology, load balancer configuration, edge firewall rules) are conditional on the application server topology decision, which remains Pending.

---

## 5. Tryton JSON-RPC and XML-RPC

### 5.1 RPC Overview

Tryton provides both JSON-RPC 1.0 and XML-RPC 1.0 through the `<db>/rpc/` endpoint. These are the primary programmatic APIs for interacting with a Tryton database.

### 5.2 RPC URL and Authentication

- **URL:** `<db>/rpc/` where `<db>` is the database name
- **Authentication:** Basic + Session authorization
  - **Basic auth:** For user applications
  - **Session auth:** `common.db.login`/`common.db.logout` — obtains a session token
- **RPC suffix:** `rpc` suffix added in Tryton 8.0; `ModelAccessProxy` 8.2
- **Authorization:** `@RPC` decorator with `check_access`; `ModelAccessProxy` 8.2
- **Error handling:** `LoginException`; trytond errors returned via RPC
- **Compression:** Compressed RPC responses supported
- **Headers:** `X-Forwarded` supported; request size limit

### 5.3 RPC Capabilities (Verified)

| Capability | Description | Classification |
|-----------|-------------|----------------|
| `common.db.login/logout` | Session management per database | [Verified] |
| `ModelAccessProxy` | RPC proxy with access control combining | [Verified — 8.2] |
| `@RPC` decorator | Authorization combining; `check_access` enforcement | [Verified] |
| JSON-RPC & XML-RPC | Both protocols supported; interchangeable | [Verified] |
| `LoginException` | Authentication failure reporting | [Verified] |
| Request size limit | Configurable limit on RPC payload size | [Verified] |
| `X-Forwarded` | Proxy header support | [Verified] |
| Compressed responses | Bandwidth optimization for large payloads | [Verified] |

### 5.3.1 RPC — What Tryton Does NOT Provide (Verified Absence)

| Gap | Classification |
|-----|----------------|
| No multi-tenant RPC routing | [Verified absent] |
| No tenant-aware RPC call filtering | [Verified absent] |
| No subscription entitlement check at RPC level | [Verified absent] |
| No cross-database RPC | [Verified absent] |
| No built-in API versioning or compatibility guarantees | [Verified absent] |
| No automatic client SDK generation | [Verified absent] |

### 5.4 RPC — Project Responsibilities (Custom SaaS)

| Area | Description | Requirement Mappings |
|------|-------------|---------------------|
| API gateway and tenant routing | Custom SaaS layer must implement tenant-aware request routing before delegating to Tryton RPC | FR-025, SC-009, RP-014 |
| API authentication and session management | Custom SaaS must define session binding, revocation, MFA deployment | FR-016–FR-020, NFR-010, OQ-013 |
| API rate limiting and abuse prevention | Custom SaaS must define rate limits per tenant, per IP, per API endpoint | NFR-013, SC-012, OQ-024 |
| API input validation and sanitization | Custom SaaS must validate all incoming data before delegation to Tryton | NFR-008, SC-029 |
| API idempotency and retry handling | Custom SaaS must define idempotency key handling for mutating operations | FR-044, AC-024, OQ-017 |
| API versioning policy | Custom SaaS must define documented API versioning policy | SRS §4.4.10, SC-015 |
| API error handling and format standardization | Custom SaaS must define consistent API error format, HTTP status codes, error information | SRS §4.4.6, AC-021–AC-025 |
| API documentation | Custom SaaS must maintain API documentation describing auth, formats, errors, versioning | SRS §4.4.11, SC-037 |

---

## 6. Tryton REST API

### 6.1 REST API Availability

The Tryton REST API was added in Tryton 8.0. It is available in Tryton 8.2.

### 6.2 REST API Characteristics

- **URL:** Defined in Tryton's URL routing; typically under the web module
- **Endpoints:** `client.store/search/action/report`; additional endpoints per official documentation
- **API keys:** `NAIAD_KEY` — for programmatic access
- **Basic auth:** For user application access
- **Route test cases:** Available for testing
- **Protocol:** REST over HTTP; no exhaustive path list quoted; exact REST schema unverified

### 6.3 REST API — Verified Capabilities

| Capability | Description | Classification |
|-----------|-------------|----------------|
| `client.store/search/action/report` | Core CRUD and navigation operations | [Verified — 8.0+] |
| API keys (`NAIAD_KEY`) | Programmatic access authentication | [Verified] |
| Basic auth for user application | User-level API access | [Verified] |
| `rpc`/REST compatibility | Both protocols available; interchangeable | [Verified] |
| Route test cases | Testing infrastructure | [Verified] |

### 6.4 REST API — Verified Absence

| Gap | Classification |
|-----|----------------|
| No exhaustive REST path list | [Verified absent — exact schema unverified] |
| No multi-tenant REST routing | [Verified absent] |
| No tenant-aware REST endpoint filtering | [Verified absent] |
| No subscription entitlement check at REST level | [Verified absent] |
| No built-in API key entitlement enforcement per tenant | [Verified absent] |

### 6.5 REST API — Project Responsibilities (Custom SaaS)

| Area | Description | Requirement Mappings |
|------|-------------|---------------------|
| REST API gateway and tenant routing | Custom SaaS must implement tenant-aware routing for REST endpoints | FR-025, SC-009, RP-014 |
| API key management and tenant scoping | Custom SaaS must define API key issuance, rotation, tenant scoping | SC-020, NFR-004, OQ-014 |
| REST API rate limiting and abuse protection | Custom SaaS must define rate limits per tenant, per IP, per REST endpoint | NFR-013, SC-012, OQ-024 |
| REST API input validation and sanitization | Custom SaaS must validate all incoming data before delegation to Tryton | NFR-008, SC-029 |
| REST API idempotency and retry handling | Custom SaaS must define idempotency key handling for mutating operations | FR-044, AC-024, OQ-017 |
| REST API versioning policy | Custom SaaS must define documented API versioning policy | SRS §4.4.10, SC-015 |
| REST API error handling and format standardization | Custom SaaS must define consistent API error format, HTTP status codes, error information | SRS §4.4.6, AC-021–AC-025 |
| REST API documentation | Custom SaaS must maintain API documentation describing auth, formats, errors, versioning | SRS §4.4.11, SC-037 |

### 6.6 tryton-naiad REST Client

- **Verified:** `tryton-naiad` is the official Tryton REST client; available on `tryton.org/download`; pip package `tryton-naiad`
- **Compatibility:** Tries 8.0+; version scope must be validated per deployment (OQ-007)
- **Not a Tryton core guarantee:** Client compatibility across Tryton series is not verified; exact version pairing requires research

---

## 7. Custom SaaS Control Plane APIs

### 7.1 Control Plane API Surface

The custom SaaS control plane exposes the following API surfaces (all 100% custom; not Tryton-verified):

| API Surface | Description | Requirement Mappings |
|-------------|-------------|---------------------|
| `/tenants` | Customer registration, tenant lookup, tenant status | FR-002, FR-003, FR-012, FR-013, SC-008 |
| `/subscriptions` | Subscription management, plan changes, status tracking | FR-036, FR-037, FR-038, FR-039, AC-043–AC-047 |
| `/entitlements` | Module entitlements per tenant, activation checks | FR-030, FR-031, FR-032, FR-033, FR-034, FR-035 |
| `/modules` | Module activation, deactivation, upgrade per tenant | FR-030, FR-031, FR-032, FR-033, FR-034 |
| `/tenants/{id}` | Tenant detail retrieval, configuration, suspension, reactivation | FR-004, DR-011, DR-012 |
| `/api-versions` | API versioning policy documentation, compatibility matrix | SC-015, SRS §4.4.10 |
| `/integrations` | External integration configuration, credential management, status | FR-072, FR-073, FR-074, FR-075, FR-076 |
| `/webhooks` | Webhook registration, event subscriptions, delivery status | FR-072, FR-073, FR-074, FR-075, FR-076 |

### 7.2 Tenant Router (Critical Design Area)

The tenant router is the single highest-risk design area in the Erasyntech ERP architecture:

- **Function:** Route incoming API requests to the correct tenant database based on authenticated tenant identity
- **Fail-closed design:** If tenant identification fails, request must be rejected (not default to any tenant)
- **Never trust client-provided tenant ID:** Client-supplied tenant identifiers must be validated server-side (RP-014, SC-009, BR-007)
- **Server-side derivation:** Tenant context must be derived from authenticated user session + server-side mapping, not from request parameters
- **Auditability:** All tenant routing decisions must be logged (RP-005, NFR-047, DR-027)
- **No Tryton equivalent:** Tryton provides no built-in tenant router; the entire routing logic is custom SaaS

### 7.3 Credential Broker (Custom SaaS)

- **Function:** Manage per-tenant database credentials, rotation, redaction, and least-privilege roles
- **Never expose credentials to frontend:** Database credentials must never be sent to client applications (SC-010, NFR-003, DR-013)
- **Secret redaction from logs:** Configurable redaction of sensitive values from log output (NFR-050, SC-021, 8.2.4 goal)
- **No Git commit of secrets:** AGENTS.md §11/§4 explicitly forbids committing secrets to Git
- **Credential rotation:** Automated rotation policies for database connection credentials

### 7.4 Subscription and Entitlement API

- **Function:** Check module entitlements, subscription status, plan boundaries before delegating to Tryton module activation
- **No Tryton equivalent:** Tryton has no built-in subscription management, entitlement engine, or provisioning orchestrator
- **Project responsibilities:** Subscription lifecycle, plan changes, expiry, payment status, suspension, reactivation — all custom (AC-043 to AC-047 added for acceptance coverage; GAP-002 resolved with AC-043 to AC-047; deferred to OQ-002 for vocabulary)

---

## 8. Tenant ERP APIs

### 8.1 Tenant-Ergodic API Design

Tenant ERP APIs are the RPC/REST endpoints that operate within a single Tryton database after tenant routing has been performed. These are Tryton-core-provided but must be gatekept by the custom SaaS layer.

### 8.2 Tryton API Operations Available per Tenant

| Operation | RPC/REST | Five-Level AC | Tenant Boundary | Classification |
|-----------|----------|---------------|-----------------|----------------|
| Model read (`search`, `read`) | ✅ | Model level | Within-tenant only (enforced by gateway) | [Verified + Project] |
| Model write (`write`, `create`) | ✅ | Model/Action/Field | Within-tenant only (enforced by gateway) | [Verified + Project] |
| Field access control | ✅ | Field level | Within-tenant only | [Verified] |
| Button execution | ✅ | Button level | Within-tenant only | [Verified + Project] |
| Record rule enforcement | ✅ | Record Rule level | Within-tenant only | [Verified] |
| Queue task submission | ✅ | N/A (bypasses AC at execution) | Within-tenant (but re-application proposed) | [Verified + Project] |
| Cron operation | ✅ | N/A | Within-tenant | [Verified + Project] |
| Module activation/deactivation | ✅ | ir.module per-DB | Within-tenant (per-DB activation) | [Verified + Project] |
| Report generation | ✅ | N/A | Within-tenant | [Verified] |
| Notification sending | ✅ | N/A | Within-tenant | [Verified] |

### 8.2.1 Critical: Queue Task Access Re-application

- **Verified warning:** "Queue tasks bypass access checks at execution" (task_queue.html)
- **Risk:** Background jobs execute with server process privileges exceeding submitter's authorized scope
- **Proposed mitigation:** Re-apply `_check_access`/`RPC.check_access` inside each queued task before execution (RP-028, NFR-007, DR-027)
- **Current status:** Tryton core does NOT re-apply access checks inside workers; this is a project responsibility

### 8.3 Tenant API Gateway (Custom SaaS)

The tenant API gateway sits between external clients and Tryton RPC/REST. Its responsibilities:

1. **Tenant identification:** Derive tenant context from authenticated session (never trust client-provided ID)
2. **Database resolution:** Route to correct PostgreSQL database (ADR-002, SC-009)
3. **Entitlement check:** Verify module entitlements, subscription status (custom; no Tryton equivalent)
4. **Credential scoping:** Provide per-tenant least-privilege credentials (SC-020, NFR-003, DR-013)
5. **Access control enforcement:** Enforce tenant boundaries before delegating to Tryton's five-level AC (RP-014, SC-018, SC-019)
6. **Audit logging:** Log all API requests, tenant routing decisions, access denied events (RP-005, NFR-047, DR-027)
7. **Rate limiting:** Per-tenant and per-IP rate limiting (NFR-013, SC-012, OQ-024)
8. **Input validation:** Validate all request data before delegation to Tryton (NFR-008, SC-029)

---

## 9. Tenant-Aware Routing and Context Propagation

### 9.1 Tenant Routing Architecture

The tenant routing architecture is entirely custom — Tryton provides no built-in tenant router or central registry.

| Component | Tryton-Provided? | Custom SaaS | Classification |
|-----------|------------------|-------------|----------------|
| Tenant identity propagation | ❌ | ✅ | [Custom] |
| Database resolution | ❌ (Tryton identifies DB by name only) | ✅ | [Custom] |
| Credential scoping | ❌ | ✅ | [Custom] |
| Entitlement enforcement | ❌ | ✅ | [Custom] |
| Fail-closed design | ❌ | ✅ | [Custom] |
| Client ID never-trust policy | ❌ (project policy) | ✅ | [Custom; RP-014] |

### 9.2 Tenant Context Propagation

Tenant context must be propagated through every API call and background job. The propagation mechanism is entirely custom:

- **Session binding:** Tenant context bound to authenticated user session (custom)
- **Database name:** Tryton identifies database by name; the platform must ensure correct DB selection (SC-009)
- **Per-request tenant header:** Optional; must not be trusted without server-side validation (RP-014)
- **Background job tenant context:** Must be explicitly re-established in each worker/cron execution (RP-028; verified warning that workers bypass AC)

### 9.3 Failure Modes in Tenant Routing

| Failure Mode | Description | Prevention |
|-------------|-------------|------------|
| Misrouted tenant | Request routed to wrong tenant database due to compromised router | Fail-closed design; never trust client ID; audit all routing decisions |
| Missing tenant context | Request without valid tenant context; rejected rather than defaulting | Server-side tenant resolution; explicit authorization (RP-014) |
| Credential leak | Per-tenant credentials exposed in logs or to frontend | Secret redaction (NFR-050; SC-021); no Git commits (AGENTS.md §11/§4) |
| Tenant context escalation | User escalates within their tenant beyond authorized scope | Explicit record rules; RP-010–RP-012; company scoping (modules-company) |

---

## 10. Authentication and Authorization Boundaries

### 10.1 API Authentication (Tryton-Provided + Custom SaaS)

| Area | Tryton-Provided? | Custom SaaS | Classification |
|------|------------------|-------------|----------------|
| Basic authentication | ✅ (username/password over RPC/REST) | — | [Verified] |
| Session authentication | ✅ (common.db.login/logout; Base64 user:id:session) | — | [Verified] |
| Argon2 password hashing | ✅ (6.2 default; 7.6 replaced passlib→pwdlib) | — | [Verified] |
| Brute-force rate limiting (429) | ✅ (trynd's LoginAttempt tracking) | — | [Verified] |
| MFA / 2FA | ❌ Not a verified core guarantee | ✅ (project decision; OQ-013) | [Proposed] |
| SAML / LDAP / SMS extensions | ✅ (register_authentication_service; extensions exist) | — | [Verified + Project] |
| OIDC / SSO | ❌ Not verified in core | ✅ (project decision if needed) | [Proposed] |
| Token vs session | ⚠️ Session-based is verified; token approach project decision | ✅ (project decision) | [Inferred] |

### 10.2 API Authorization (Five-Level AC + Custom SaaS)

| Area | Tryton-Provided? | Custom SaaS | Classification |
|------|------------------|-------------|----------------|
| Five-level access control (model/action/button/field/button/record rule) | ✅ (strongly verified within single DB) | — | [Verified] |
| Model default-open | ✅ (if no record for a model, access granted to all) | — | [Verified; security is opt-in] |
| Tenant boundary enforcement | ❌ (Tryton has no inherent tenant concept) | ✅ (project; RP-014, SC-018, SC-019) | [Custom] |
| Client-provided tenant ID trust | ❌ (must not be trusted) | ✅ (project policy; RP-014) | [Custom] |
| Cross-tenant isolation | ❌ (not provided by Tryton core) | ✅ (project; ADR-002 + gateway) | [Custom] |
| Module entitlement check | ❌ (Tryton has no subscription/entitlement) | ✅ (project; custom) | [Custom] |
| RBAC across tenants | ❌ (Tryton RBAC within DB only) | ✅ (project; custom RBAC layer) | [Custom] |

### 10.3 Authorization Boundary Enforcement

The authorization boundary enforcement flow:

```
Client Request
  │
  ▼
+---------------------+  API key / session auth
|  API Gateway (custom)  │
+--------+------------+
         │
         │  Tenant routing (fail-closed)
         ▼
+---------------------+  Tenant resolution (server-side)
|  Tenant Context     │  ←  Never trust client-provided ID
|  Resolution        │
+--------+------------+
         │
         │  Five-level AC (within resolved DB)
         ▼
+---------------------+  Tryton RPC/REST call
|  Tryton ERP Runtime │
+--------+------------+
```

### 10.4 Authentication Requirements Mapping

| Req ID | Requirement | Classification | Tryton | Custom SaaS |
|--------|-------------|----------------|--------|-------------|
| FR-016 | Authenticate users before protected access | Must | ✅ | ✅ |
| FR-017 | Secure password management | Must | ✅ (argon2) | ✅ (policy) |
| FR-018 | Password recovery verified process | Must | ✅ (reset_password) | ✅ (policy) |
| FR-020 | Manage user sessions securely | Must | ✅ (login/logout) | ✅ (revocation policies) |
| NFR-001 | Enforce server-side authentication and authorization | Must | ✅ | ✅ |
| NFR-002 | Prevent unauthorized cross-tenant data access | Must | ❌ | ✅ |
| NFR-003 | DB creds not exposed to frontend | Must | ⚠️ (architectural) | ✅ (broker) |
| NFR-007 | Security-sensitive ops auditable | Must | ✅ (logging) | ✅ (audit detail) |
| RP-014 | Client-provided tenant IDs shall not be trusted | Must | ❌ | ✅ |
| RP-028 | Enforce session expiration and revocation policies | Must | ⚠️ (session mgmt) | ✅ (project) |
| SC-009 | Server-side tenant resolution | Mandatory | ❌ | ✅ |
| SC-018 | Tenant isolation enforced independently of frontend | Mandatory | ❌ | ✅ |
| SC-019 | Platform/tenant admin separation | Mandatory | ⚠️ (role mechanism) | ✅ |

---

## 11. API Versioning and Compatibility

### 11.1 Versioning Policy (Project Responsibility)

Tryton core does not prescribe an API versioning policy for external clients. The Erasyntech platform must define and enforce a documented versioning policy.

### 11.2 Versioning Approaches (Under Evaluation)

| Approach | Description | Status | Requirement Mappings |
|----------|-------------|--------|---------------------|
| URL versioning | `/api/v1/...`, `/api/v2/...` | Under evaluation | SRS §4.4.10, SC-015 |
| Content-Version header | `Accept: application/vnd.erasyntech.v1+json` | Under evaluation | SRS §4.4.10, SC-015 |
| Query parameter | `?version=1` | Under evaluation | SRS §4.4.10, SC-015 |
| Series-dependent | Tryton series (8.0, 8.1, 8.2) — not client-facing | Deferred | OQ-007 |

### 11.3 Backward Compatibility

- **Tryton series upgrades:** Cannot skip more than 2 series ending `.0`; must perform all intervening actions (migration.html)
- **API contract changes:** Managed through documented versioning policy; external clients must update per policy
- **No automatic guarantee:** Tryton does not guarantee API compatibility across series; pinning and testing required (OQ-007)

### 11.4 External Client Compatibility

- **Deprecated endpoints:** Must be documented; clients given migration path
- **Removed endpoints:** Must not be removed without deprecation period; version-aware clients must handle
- **No client SDK from Tryton:** Tryton does not provide official client SDKs; platform must define and maintain any SDKs

### 11.5 Versioning Requirement Mappings

| Req ID | Requirement | Classification |
|--------|-------------|----------------|
| SC-015 | Application server architecture not finalized until ADR-003 accepted | [Proposed / Unselected] |
| OQ-007 | Tryton version/modules compatibility | [Open question; project research] |
| NFR-015 | Performance targets shall be established through workload analysis and benchmarking | Must (no fixed targets approved yet) |

---

## 12. Internal Service Communication

### 12.1 Service-to-Service Communication (Custom SaaS)

Internal service-to-service communication within the Erasyntech ERP platform is entirely custom — Tryton provides no service mesh, no service discovery, no inter-service API framework.

| Communication Type | Tryton-Provided? | Custom SaaS | Classification |
|-------------------|------------------|-------------|----------------|
| RPC-to-RPC between databases | ❌ | ✅ | [Custom] |
| REST-to-REST between services | ❌ | ✅ | [Custom] |
| Queue-mediated communication | ⚠️ Tryton `ir.queue` + `trytond-worker` (per-DB) | ✅ (platform-level routing, entitlement) | [Inferred + Project] |
| Trigger-mediated | ⚠️ Tryton `ir.trigger` (per-DB) | ✅ (platform-level event handling) | [Inferred + Project] |
| Notification bus | ✅ Tryton `bus` + `ir.message` (per-DB) | ✅ (platform-level routing, tenant scoping) | [Verified + Project] |

### 12.2 Queue-Mediated Communication

- **Tryton capability:** Transactional task queue (`ir.queue`) + worker (`trytond-worker`); per-database operation; `SKIP LOCKED`; retry; `retry unfinished queued tasks` 8.2
- **Verified warning:** "Queue tasks bypass access checks at execution" (task_queue.html)
- **Project responsibility:** Re-apply `_check_access`/`RPC.check_access` inside each queued task before execution (RP-028, NFR-007, DR-027)
- **No cross-database queue:** Queue tasks execute within a single database context

### 12.3 Trigger-Mediated Communication

- **Tryton capability:** `ir.trigger`; on-time condition; PYSON condition; trigger run in queue (releases)
- **Queue execution:** Triggers execute in the queue system; same access-check limitation applies
- **Project responsibility:** Ensure trigger actions respect tenant boundaries; add access check re-application if needed

### 12.4 Notification Bus

- **Tryton capability:** `ir.message`/notifications; `notify_user`; `notify`; long-polling; cache-channel sync; `notification-email`; user notifications with read state 8.0/7.8
- **Per-tenant scoping:** Custom — Tryton provides messaging but not tenant-scoped routing
- **Cross-tenant leakage prevention:** Must ensure notifications from one tenant are not delivered to users of another tenant

---

## 13. External System Integrations

### 13.1 Integration Architecture

All external system integrations are custom SaaS-layer responsibilities. Tryton provides integration hooks and modules but no platform-level integration architecture.

### 13.2 Integration Interfaces (Tryton-Provided)

| Integration Type | Tryton Modules | Classification |
|-----------------|---------------|----------------|
| Email | `modules-notification-email`, `modules-inbound-email` | [Verified] |
| SMS | `modules-authentication-sms` (extend authentication) | [Verified + Project] |
| Document import/export | `modules-document-incoming`, `modules-edocument` | [Verified] |
| Customs data | `modules-customs` | [Verified] |
| Incoterms | `modules-incoterm` | [Verified] |
| Banking (basic) | `modules-bank` | [Verified] |
| Payment (basic) | `account_payment` (verified); SEPA submodules [Unverified-name] | [Verified + Project] |
| Carrier/shipping | `modules-carrier` | [Verified] |
| GIS | `trytond_gis` backend | [Verified] |
| Inbound email | `modules-inbound-email` | [Verified] |

### 13.3 Integration Mechanisms (Tryton-Provided)

| Mechanism | Description | Classification |
|-----------|-------------|----------------|
| `import_data`/`export_data` | CSV-based data import/export | [Verified] |
| URL routing | Custom web routes to wizards/actions | [Verified] |
| RPC decorator | `@RPC` for custom RPC endpoints | [Verified] |
| REST API | Added 8.0; `client.store/search/action/report` | [Verified] |
| Webhooks? | `[Unverified; not asserted]` | [Unverified] |
| `modules-document-incoming` | Document incoming processing | [Verified] |
| `modules-edocument` | Electronic document processing | [Verified] |
| `modules-carrier` | Carrier/shipping integration | [Verified] |
| `modules-bank` | Banking basic integration | [Verified] |
| `account_payment` | Payment basic integration | [Verified] |

### 13.4 Integration Failures (Verified Limitations)

| Failure Type | Tryton-Provided? | Classification |
|-------------|------------------|----------------|
| Silent data corruption | ❌ (NFR-030, SC-030) | [Verified absent] |
| Unhandled communication failures | ⚠️ Requires project-defined retry/timeout | [Inferred] |
| Duplicate event handling | ⚠️ Project-defined idempotency required | [Inferred] |
| Delayed event handling | ⚠️ Project-defined thresholds and behavior | [Inferred] |
| Out-of-order event handling | ❌ (project-defined) | [Verified absent] |

### 13.4 Integration Requirements (Custom SaaS)

| Area | Description | Requirement Mappings |
|------|-------------|---------------------|
| Integration authentication | All integrations must use documented, controlled interfaces (SC-029) | SC-029 |
| Failure isolation | Integration failures must not silently corrupt core business data (SC-030) | SC-030 |
| Credential management | Integration credentials, API keys, tokens stored securely (SC-020, NFR-004) | SC-020, NFR-004 |
| Data validation | All inbound data validated against business constraints before acceptance (SRS §4.5) | SRS §4.5 |
| Tenant isolation | All integrations must enforce tenant-specific authorization and data isolation (SRS §4.5.10) | SRS §4.5.10 |
| Error logging | All integration failures logged and made available to authorized admins without exposing credentials or sensitive data (SRS §4.5.11) | SRS §4.5.11 |
| Retry/timeout/sync/err-recovery | Defined per integration according to operational requirements (SRS §4.5.12) | SRS §4.5.12 |
| Data format validation | All inbound data validates format, business constraints, data integrity before acceptance (SRS §4.5.13) | SRS §4.5.13 |
| Integration activation/removal | Must respect tenant module entitlements and admin permissions (SRS §4.5.14) | SRS §4.5.14 |

---

## 14. Payment and Banking Integrations

### 14.1 Payment Integration Architecture

All payment integrations are custom SaaS-layer responsibilities. Tryton provides basic payment modules but no SaaS billing/subscription entitlement enforcement.

### 14.2 Tryton Payment Modules (Verified)

| Module | Capability | Classification |
|--------|------------|----------------|
| `account_payment` | Basic payment processing; payment journal/group; order to pay/receive; electronic/bank-order/check; payment clearing (`account_payment_clearing`) | [Verified] |
| SEPA submodules | `account_payment_sepa`*, `account_payment_sepa_cfonb* *[Unverified-name]* | [Unverified-name; confirm in source] |
| `account_payment_sepa` | SEPA payment support; not asserted available/configured | [Verified + Project] |

### 14.3 Payment Integration — What Tryton Does NOT Provide

| Gap | Classification |
|-----|----------------|
| SaaS subscription billing/subscription entitlement enforcement | [Verified absent] |
| Payment provider adapters (specific providers) | [Verified absent] |
| Payment gateway integration (e.g., Stripe, PayPal) | [Verified absent] |
| Payment status validation before subscription-record updates | [Project responsibility; AC-047] |
| Duplicate/failed/out-of-order payment event handling | [Project-defined] |
| Payment callback/webhook authentication/verification | [Project-defined per provider] |
| Raw payment card data storage | ❌ (SRS §4.5.2; not permitted without separately approved compliant architecture) |
| E-invoicing per jurisdiction | ❌ (country-specific tax packs [Unverified-name]; project must validate) |

### 14.4 Banking Integration (Tryton `modules-bank`)

- **Verified:** `modules-bank` — Banking: banks & accounts
- **Capability:** Manage bank accounts; import statements; reconciliation support
- **Limitations:** Does not include specific bank adapters; project must implement provider-specific connectors
- **Not SaaS-billing:** `modules-bank` ≠ SaaS subscription billing; subscription management is custom

### 14.5 Payment and Banking Integration Requirements

| Area | Description | Requirement Mappings |
|------|-------------|---------------------|
| Payment gateway integration | Platform must support integration with approved payment service providers for subscription-related payment operations | SRS §4.5, FR-072–FR-076 |
| Payment card data | Platform shall not store raw payment card security data unless a separately approved compliant architecture explicitly permits it | SRS §4.5.2, NFR-005 |
| Payment status validation | Payment status and transaction results validated before updating subscription-related records | SRS §4.5.4, AC-047 |
| Payment callbacks/webhooks | Must be authenticated or cryptographically verified according to provider capabilities | SRS §4.5.5 |
| Duplicate/delayed/failed/out-of-order events | Must be handled safely and consistently | SRS §4.5.6 |
| Payment references/records | Must maintain appropriate records of payment references, status changes, reconciliation results, and relevant operational events | SRS §4.5.7 |
| External integration activation | Must respect tenant module entitlements and administrative permissions | SRS §4.5.14 |
| Integration credentials | Must be stored and accessed through secure secret-management mechanisms | SRS §4.5.10 |
| Banking integration | Platform must support bank account management, statement import, reconciliation | SRS §4.5, `modules-bank` |
| jurisdiction-specific tax/compliance | No jurisdiction-specific tax packs verified in Tryton core; project must validate (SC-034/035/036/037; GAP-004; OQ-019) | SC-034–037, GAP-004, OQ-019 |

---

## 15. Email, SMS and Notification Integrations

### 15.1 Email Integration (Tryton-Provided)

| Capability | Description | Classification |
|-----------|-------------|----------------|
| `modules-notification-email` | User notifications with email delivery | [Verified] |
| `modules-inbound-email` | Inbound email processing | [Verified] |
| SMTP sending | Standard SMTP configuration; `TRYTOND_EMAIL_SMTP_HOST`, `port`, `username`, `password`, `tls` | [Verified] |
| Email templates | Jinja2/Python-based templates; `notify`; `notify_user` | [Verified] |
| User notification with read state | 8.0/7.8; long-polling; cache-channel sync | [Verified] |
| Notification email | Separate configuration; `notification-email` | [Verified] |

### 15.2 SMS Integration (Tryton-Provided / Custom)

| Capability | Description | Classification |
|-----------|-------------|----------------|
| `modules-authentication-sms` | SMS as authentication extension (SMS-based OTP, etc.) | [Verified] |
| SMS notifications | Not a verified core capability beyond authentication extension | [Inferred; project] |
| SMS gateway integration | Project must define gateway, credentials, API; no Tryton core guarantee | [Custom] |

### 15.3 Notification Architecture (Tryton + Custom SaaS)

| Layer | Tryton-Provided? | Custom SaaS | Classification |
|-------|------------------|-------------|----------------|
| Notification generation | ✅ (`ir.message`, `notify_user`, `notify`) | — | [Verified] |
| Channel selection | ✅ (email, cache-channel, long-polling) | — | [Verified] |
| Tenant scoping | ❌ (not inherent) | ✅ (project; per-tenant configuration) | [Custom] |
| Delivery management | ❌ (not verified) | ✅ (project; retry, timeout, failure handling) | [Custom] |
| Duplicate event prevention | ❌ (not verified) | ✅ (project; idempotency keys) | [Custom] |
| Audit logging | ⚠️ `ir.message`/`notification` recorded but ≠ full audit | ✅ (project audit detail; FR-065–068) | [Project] |

### 15.4 Email, SMS, Notification Requirements

| Req ID | Requirement | Classification | Tryton | Custom SaaS |
|--------|-------------|----------------|--------|-------------|
| FR-062 | Notify users about relevant system and business events | Should | ✅ | ✅ |
| FR-063 | Notification access shall respect user permissions | Must | ✅ (partial) | ✅ (scoping) |
| FR-064 | Support configurable notification channels | Could | ✅ (partial) | ✅ (extension) |
| NFR-047 | Structured application logging | Must | ✅ | ✅ (structure) |
| NFR-050 | Monitoring data avoids sensitive info exposure | Must | ✅ (redaction goal) | ✅ (ensure compliance) |
| RP-023 | Temporary support access shall require explicit authorization | Must | ❌ | ✅ (workflow RP-023 to RP-026) |
| RP-025 | Support access to customer data shall be logged and auditable | Must | ⚠️ (logging exists) | ✅ (detail) |
| RP-026 | Temporary access shall be revocable | Must | ❌ (no built-in) | ✅ (workflow) |

---

## 16. Webhooks and Event Delivery

### 16.1 Webhook Architecture

Webhook architecture is entirely custom — Tryton does not provide a built-in webhook system.

| Component | Tryton-Provided? | Custom SaaS | Classification |
|-----------|------------------|-------------|----------------|
| Webhook registration | ❌ | ✅ | [Custom] |
| Event subscription | ❌ | ✅ | [Custom] |
| Webhook delivery | ❌ | ✅ (HTTP POST, retry, timeout) | [Custom] |
| Duplicate-event handling | ❌ | ✅ (idempotency keys) | [Custom] |
| Timeout and expiration | ❌ | ✅ (project-defined) | [Custom] |
| Event filtering | ❌ | ✅ (per-tenant, per-event-type) | [Custom] |

### 16.2 Tryton Event Mechanisms (Partial)

| Mechanism | Tryton-Provided? | Classification |
|-----------|------------------|----------------|
| `ir.message` / notifications | ✅ | [Verified] |
| `bus` channels | ✅ | [Verified] |
| `notify_user` / `notify` | ✅ | [Verified] |
| `notification-email` | ✅ | [Verified] |
| Inbound email `modules-inbound-email` | ✅ | [Verified] |
| Triggers `ir.trigger` | ✅ (run in queue) | [Verified] |

### 16.3 Webhook Delivery Flow (Conceptual)

```
Event Occurs
  │
  ▼
+---------------------+  Event identification
|  Custom SaaS Layer  │  ←  Event type, tenant context, metadata
+--------+------------+
         │
         │  Webhook registration check
         ▼
+---------------------+  Validate webhook subscriptions
|  Platform API       │  ←  GET /webhooks/subscriptions
+--------+------------+
         │
         │  HTTP POST to webhook URL
         ▼
+---------------------+  External system receives event
|  Webhook Endpoint   │
+--------+------------+
         │
         │  Await ACK/NACK
         ▼
+---------------------+  Delivery status recorded
|  Platform API       │  ←  SUCCESS/FAILURE
+--------+------------+
         │
         │  Retry on failure (project-defined)
         ▼
+---------------------+  Retry loop (project-defined)
|  Custom SaaS Layer  │
+---------------------+
```

### 16.4 Webhook Requirements (Project-Defined)

| Area | Description | Consideration |
|------|-------------|---------------|
| Webhook event types | Define which Tryton events trigger webhooks (e.g., tenant creation, suspension, module activation, support access, audit events) | Project decision; OQ-016 |
| Webhook authentication | HMAC signature, shared secret, or provider-specific auth | Project decision; SC-037 forbids compliance claims |
| Retry policy | Number of retry attempts, backoff strategy, timeout per attempt | Project decision; OQ-016 |
| Duplicate-event handling | Idempotency key requirement; store received event IDs; deduplication | Project decision; OQ-016 |
| Timeout per attempt | Maximum wait time for webhook ACK/NACK | Project decision; OQ-016 |
| Failure handling | What constitutes failure; escalation; alerting | Project decision; OQ-016 |
| Tenant scoping | Webhooks scoped to specific tenant; no cross-tenant delivery | RP-014, SC-018, required by architecture |
| Failure alerting | Alert on persistent webhook delivery failures | Project decision; NFR-024, SC-024 |

---

## 17. Data Import, Export and Synchronization

### 17.1 Data Import (Tryton-Provided)

| Method | Description | Classification |
|--------|-------------|----------------|
| `import_data` | CSV-based data import; supports models, records, relationships | [Verified — docs.tryton.org] |
| `export_data` | CSV-based data export; supports models, records, relationships | [Verified — docs.tryton.org] |
| CSV formatting | `format_*`/`Lang` number/date/currency/timezone formatting | [Verified — docs.tryton.org] |
| XML data | RNG schema-validated XML data interchange | [Verified — docs.tryton.org] |

### 17.2 Data Export (Tryton-Provided)

| Method | Description | Classification |
|--------|-------------|----------------|
| `export_data` | CSV export of model records; includes related records based on relationships | [Verified] |
| CSV formatting | Same as import; `Lang` formatting for numbers/dates/times/currencies | [Verified] |
| Data integrity | Export respects database-per-customer isolation; each tenant exports own data | [Verified + Project; ADR-002] |

### 17.3 Data Synchronization

| Synchronization Type | Tryton-Provided? | Custom SaaS | Classification |
|---------------------|------------------|-------------|----------------|
| Real-time sync | ❌ | ✅ | [Custom] |
| Batch sync | ⚠️ Project-defined scripts using import/export | ✅ | [Inferred + Project] |
| Two-way sync | ❌ | ✅ (complex; project-defined) | [Custom] |
| Cross-tenant sync | ❌ (would violate isolation) | ✅ (must not be implemented) | [Custom; critical] |
| Change tracking | ❌ (not verified in core) | ✅ (project; optional) | [Custom] |

### 17.3 Data Import/Export/Sync Requirements

| Req ID | Requirement | Classification |
|--------|-------------|----------------|
| SRS §4.5.13 | All inbound data validates format, business constraints, data integrity before acceptance | Must |
| SRS §4.5.14 | Integration activation/respect module entitlements and admin permissions | Must |
| DR-029 | Define data retention policies for central and tenant databases | Must |
| DR-030 | Tenant suspension shall not automatically result in tenant data deletion | Must |
| DR-031 | Tenant data deletion shall follow authorized and documented lifecycle process | Must |
| DR-032 | Define data export procedures for customer data | Should |
| DR-033 | Data retention and deletion policies shall consider applicable legal and contractual requirements | Must |

### 17.4 Data Integrity and Isolation

- **Per-tenant isolation:** Each tenant database is separate (ADR-002); import/export operates within one database at a time
- **No cross-tenant data exchange:** Import/export must not expose one tenant's data to another (RP-010, RP-011, SC-018, SC-019)
- **Credential protection:** Database credentials for import/export operations protected (SC-010, NFR-003, DR-013)
- **Audit logging:** All import/export operations logged (RP-005, NFR-047, DR-027)

---

## 18. Background Jobs and Integration Processing

### 18.1 Tryton Background Job Mechanisms

| Mechanism | Description | Classification |
|-----------|-------------|----------------|
| `ir.queue` + `trytond-worker` | Transactional task queue; `SKIP LOCKED`; retry; `retry unfinished queued tasks` 8.2 | [Verified] |
| `ir.cron` + `trytond-cron` | Scheduled actions; every minute; `--once`; `[cron] log_size` | [Verified] |
| `ir.trigger` | On Creation/Modification/Deletion/On Time; PYSON condition; run in queue | [Verified] |
| `two-phase commit` | 4.0+ support | [Verified] |

### 18.2 Verified Limitations (Critical for SaaS)

| Limitation | Description | Classification |
|-----------|-------------|----------------|
| Queue tasks bypass access checks at execution | ✅ Verified warning (task_queue.html) | [Verified absent] |
| No access re-application inside workers | ❌ (project must implement RP-028) | [Project responsibility] |
| No per-tenant queue isolation | ❌ (queue per-DB; platform must enforce) | [Project] |
| Cron isolation per tenant | ❌ (cron per-DB; platform must enforce caps) | [Project] |
| Trigger access control | ❌ (same as queue; re-application proposed) | [Project] |

### 18.3 Background Job Security (Critical)

| Risk Area | Description | Prevention |
|-----------|-------------|------------|
| Queue task privilege escalation | Background job executes with server process privileges exceeding submitter's authorized scope | Re-apply `_check_access`/`RPC.check_access` inside each queued task before execution (proposed pattern RP-028) |
| Custom module data exfiltration | Unsandboxed in-process custom module reads entire tenant database | Code review/vetting; version pinning; no untrusted custom code (BRule-007, FR-056/FR-057, SC-033) |
| Support operator data leak | Support operator accesses tenant data outside assigned investigation scope | RP-023 (explicit authorization); RP-024 (defined scope/validity); RP-025 (logged/auditable); RP-026 (revocable); time-bounded support session |
| Cron resource exhaustion | Excessive scheduled cron overwhelms server | Rate limiting (OQ-024); per-tenant cron caps (project); worker monitoring (OQ-009); NFR-013; NFR-020 |

### 18.4 Background Job Requirements Mapping

| Req ID | Requirement | Classification |
|--------|-------------|----------------|
| FR-011 | Provision separate PostgreSQL database per tenant | Must |
| FR-012 | Register provisioned tenants in central control database | Must |
| NFR-013 | Resource-intensive tasks should use background processing | Should |
| NFR-020 | Background processing capacity should be independently scalable | Should |
| RP-025 | Support access to customer data shall be logged and auditable | Must |
| RP-026 | Temporary access shall be revocable | Must |
| OQ-009 | Deployment, CI/CD, monitoring, and infrastructure topology | Open question |
| OQ-024 | Rate limiting on task submission | Open question |

---

## 19. Rate Limiting and Abuse Protection

### 19.1 Rate Limiting (Project-Defined)

Tryton core provides brute-force login rate limiting (429 status), but all other rate limiting is project-defined.

| Rate Limiting Type | Tryton-Provided? | Custom SaaS | Classification |
|-------------------|------------------|-------------|----------------|
| Login brute-force (429) | ✅ (Tryton verified) | — | [Verified] |
| API request rate limiting | ❌ | ✅ | [Custom] |
| Per-tenant rate limiting | ❌ | ✅ | [Custom] |
| Per-IP rate limiting | ❌ | ✅ | [Custom] |
| Per-API-endpoint rate limiting | ❌ | ✅ | [Custom] |
| Burden/abuse score tracking | ❌ | ✅ | [Custom] |

### 19.2 Abuse Protection (Project-Defined)

| Protection Type | Tryton-Provided? | Custom SaaS | Classification |
|----------------|------------------|-------------|----------------|
| IP blocking | ❌ | ✅ | [Custom] |
| Abuse scoring | ❌ | ✅ | [Custom] |
| Captcha/Challenges | ❌ | ✅ (if needed) | [Custom] |
| Suspended account API access | ❌ | ✅ | [Custom] |
| Deactivated user API access | ❌ | ✅ | [Custom] |
| Geographical restrictions | ❌ | ✅ (if needed) | [Custom] |

### 19.3 Rate Limiting Requirements

| Req ID | Requirement | Classification |
|--------|-------------|----------------|
| NFR-013 | Resource-intensive tasks should use background processing | Should |
| OQ-024 | Rate limiting on task submission | Open question (no numeric targets invented) |
| SC-012 | Database connection capacity considered when designing for multiple tenants | Mandatory |
| SC-039 | Backup, monitoring, recovery, and security operations included in deployment planning | Mandatory |

### 19.4 Abuse Protection — Project-Defined Controls

| Control | Description | Consideration |
|---------|-------------|---------------|
| Request throttling | Per-API-endpoint, per-tenant, per-IP request throttling | Project decision; no numeric targets |
| Suspension of abusive accounts | API access suspended for accounts with sustained abuse patterns | Project decision; RP-029 |
| Account lockout | API access locked after sustained failed authentication | Project decision; OQ-013 |
| Geo-based restrictions | API access restricted by geography if required | Project decision; no compliance claimed |
| Input flood prevention | Rate limiting on large payload inputs | Project decision; NFR-008 |
| Suspicious activity logging | Log all suspicious API patterns for investigation | Project decision; NFR-024; SC-024 |

---

## 20. Validation, Error Handling and Idempotency

### 20.1 API Input Validation

All API requests must validate input data before delegation to Tryton.

| Validation Level | Description | Classification |
|-----------------|-------------|----------------|
| HTTP level | Status code, content-type, required headers | [Custom; gateway] |
| JSON schema level | Data structure, required fields, data types | [Custom; gateway] |
| Business level | Business constraints, tenant boundaries, module entitlements | [Custom; gateway → Tryton AC] |
| Tryton-level | Five-level access control (model/action/button/field/record rule) | [Verified; within DB] |

### 20.2 API Error Handling

| Error Component | Description | Classification |
|----------------|-------------|----------------|
| HTTP status codes | Standard codes (400, 401, 403, 404, 409, 429, 500, 503) | [Custom; gateway] |
| Error format | Consistent JSON structure; error ID, message, details, timestamp | [Custom; gateway] |
| Error ID | Machine-readable error identifier for logging/tracking | [Custom; gateway] |
| User message | Human-readable error message; localized per tenant language | [Custom; gateway; NFR-036] |
| Technical details | DebugInfo for support; not exposed to end-users | [Custom; gateway; SC-022] |
| Tryton-level errors | Propagated from Tryton RPC/REST with appropriate mapping | [Verified; may contain AC violation details] |

### 20.3 API Idempotency

Idempotency key handling for mutating operations is project-defined.

| Idempotency Type | Description | Classification |
|-----------------|-------------|----------------|
| Idempotency key submission | Client submits unique key with mutating operations | [Custom; gateway] |
| Key storage and dedup | Server stores processed keys; repeats with same key are no-ops or return cached result | [Custom; gateway] |
| Key expiry | Key validity period; old keys rejected after expiry | [Custom; gateway] |
| Tryton-level idempotency | Tryton does not provide automatic idempotency; project must implement | [Verified absent] |

### 20.3 Validation/Error Handling/Idempotency Requirements

| Req ID | Requirement | Classification |
|--------|-------------|----------------|
| SRS §4.4.3 | API requests validate input data, required fields, data types, business constraints | Must |
| SRS §4.4.4 | API authorization enforces user permissions, tenant boundaries, module entitlements | Must |
| SRS §4.4.6 | API responses use consistent data structures and appropriate HTTP status codes and error information | Must |
| SRS §4.4.8 | APIs handling collections support appropriate pagination, filtering, and sorting where required | Must |
| SRS §4.4.9 | APIs performing operations that may be retried define suitable duplicate-request and idempotency handling where applicable | Must |
| SRS §4.4.10 | API versions and compatibility changes managed through documented versioning policy | Must |
| SRS §4.4.11 | API documentation describes authentication, authorization, request formats, response formats, errors, and versioning | Must |
| AC-021–AC-025 | Acceptance criteria for non-functional requirements | Mapped — project defines |

### 20.4 Error Handling Flow (Conceptual)

```
Client API Request
  │
  ▼
+---------------------+  Input validation (gateway)
|  API Gateway (custom)  │
+--------+------------+
         │
         │  Tryton RPC/REST call
         ▼
+---------------------+  Tryton processes; may return error
|  Tryton ERP Runtime │
+--------+------------+
         │
         │  Error format standardization (gateway)
         ▼
+---------------------+  HTTP response with error
|  API Gateway (custom)  │
+--------+------------+
```

---

## 21. Monitoring, Logging and Audit

### 21.1 Tryton Logging Capabilities (Verified)

| Capability | Description | Classification |
|-----------|-------------|----------------|
| Python logging | Standard Python logging config; `[error] clean_days`; `[cron] log_size`; `[queue] clean_days`; configurable `[log]` section in `trytond.conf` | [Verified] |
| `ir.message` / notifications | In-app messaging; `notify_user`; `notify`; `ir.message`; long-polling; cache-channel sync; `notification-email`; user notifications with read state 8.0/7.8 | [Verified] |
| Log redaction | "Redact sensitive values from log" (7.8); Contextual `_log` (8.0); **no secrets in logs** (verified goal 8.2.4) | [Verified — releases.html 8.2.4; NFR-050] |
| Development-mode traceback | In RPC; includes full traceback; **development only** | [Verified — rpc.html; not for production] |
| `[error] clean_days` | Python log cleanup retention | [Verified — configuration.html] |
| `[cron] log_size` | Cron log size limit | [Verified — start_server.html] |
| `[queue] clean_days` | Queue log cleanup retention | [Verified — task_queue.html] |
| `TRYTOND_LOGGING_CONFIG` / `TRYTOND_LOGGING_LEVEL` | Logging configuration via environment/conf | [Verified — configuration.html] |

### 21.2 Tryton Logging — Verified Gaps (Critical)

| Gap | Description | Classification |
|-----|-------------|----------------|
| No verified full audit product | Logging exists and supports redaction, but **logging ≠ audit** (verified absence; Task 2.1 §7/§10; NFR-047–NFR-050; FR-065–FR-068; SC-021; DR-027; OQ-012; SC-037) | [Verified absent — critical] |
| Log redaction not automatic for all secrets | "Redact sensitive values from log" (7.8) requires explicit configuration; no guaranteed redaction of all credential patterns | [Inferred — project configuration required; NFR-050; SC-021] |
| No per-tenant log isolation | In multi-tenant shared-DB setups, logs from all tenants intermix; with database-per-customer, logs are per-DB (isolated) | [Inferred — project awareness; with ADR-002, per-tenant isolation achievable] |
| No verified audit trail integrity | No built-in tamper-evident or immutable audit log; project must design if required | [Verified absent; project responsibility] |
| No real-time alerting | Critical operational events may generate alerts (NFR-049 "should"), but no verified real-time alerting product | [Inferred — project decision; NFR-049] |
| No standardized security event taxonomy | No defined set of security events that must be logged across the platform; project must define | [Unverified / project decision] |
| Logging does not include tenant context by default | Tryton logs contain user, database, operation, but not necessarily tenant-scoped context (project must add) | [Inferred — project enhancement; with ADR-002 per-DB, tenant = database name] |

### 21.3 Monitoring (Project-Built; Tryton Provides Logging)

| Area | Tryton-Provided? | Custom SaaS | Classification |
|------|------------------|-------------|----------------|
| Structured application logging | ✅ Python logging | ✅ (JSON or structured format for machine consumption) | [Verified + Project] |
| Application and database health monitoring | ⚠️ Process-level metrics | ✅ (definitions, alerts, dashboards) | [Project] |
| Critical event alerts | ⚠️ NFR-049 "should" | ✅ (definitions, thresholds, escalation) | [Project] |
| Per-tenant log isolation | ⚠️ Per-DB with ADR-002 | ✅ (if needed for multi-tenant) | [Inferred + Project] |
| Tamper-evident logs | ❌ Absent | ✅ (append-only, integrity checks) | [Proposed] |

### 21.4 Monitoring, Logging and Audit Requirements

| Req ID | Requirement | Classification |
|--------|-------------|----------------|
| NFR-047 | The platform shall provide structured application logging | Must |
| NFR-048 | The platform shall monitor application and database health | Must |
| NFR-049 | Critical operational events shall generate appropriate alerts | Should |
| NFR-050 | Monitoring data shall avoid unnecessary exposure of sensitive customer information | Must |
| FR-065 | The platform shall record security-sensitive administrative activities | Must |
| FR-066 | The ERP should record important business transaction history | Should |
| FR-067 | Audit records shall be protected against unauthorized modification | Must |
| DR-027 | Sensitive personal and business information shall not be exposed unnecessarily in logs or monitoring systems | Must |
| DR-026 | Database backups and exported data shall be protected against unauthorized access | Must |
| SC-021 | Administrative and security-sensitive actions shall be auditable | Mandatory |
| SC-022 | Security implementation shall be reviewed against applicable security standards and threats | Mandatory |

---

## 22. Failure Isolation and Recovery

### 22.1 Failure Isolation Dimensions

| Dimension | Description | Tryton-Provided? | Custom SaaS | Classification |
|-----------|-------------|------------------|-------------|----------------|
| Tenant database isolation | ADR-002: separate PostgreSQL DB per customer | ✅ (operational capability) | ✅ (enforcement at all layers) | [Verified + Project] |
| Control plane isolation | Control plane must not store tenant business data | ❌ (Tryton has no tenant registry) | ✅ (defense in depth) | [Custom] |
| Cross-tenant API access prevention | No cross-tenant API routing or delivery | ❌ | ✅ (gateway enforcement) | [Custom] |
| Module entitlement isolation | Only entitled modules accessible per tenant | ❌ (Tryton has no entitlement) | ✅ (custom; project) | [Custom] |
| Credential isolation | Per-tenant DB credentials isolated; no cross-tenant access | ⚠️ (architectural; project must enforce) | ✅ (broker/rotation) | [Inferred + Project] |

### 22.2 Failure Recovery (Custom SaaS)

| Recovery Type | Description | Requirement Mappings |
|-------------|-------------|---------------------|
| Database restoration | Restoring a tenant database from backup; procedures and testing | DR-035, DR-036, NFR-043 |
| Control database restoration | Restoring the central SaaS control database from backup | DR-001–DR-007, NFR-041–NFR-042 |
| Filestore restoration | Restoring attachments/filestore from backup; backend choice | NFR-041, DR-034, DR-025, DR-026 |
| Backup verification | Periodic restore testing; document RTO and RPO | NFR-043, NFR-044, NFR-045, OQ-017; **no numeric targets invented** |
| Disaster recovery procedures | Documented and tested procedures for full system recovery after catastrophic loss | NFR-041 to NFR-046; DR-034 to DR-039; AC-021 to AC-025 |

### 22.2 Failure Isolation Requirements

| Req ID | Requirement | Classification |
|--------|-------------|----------------|
| NFR-002 | Prevent unauthorized cross-tenant data access | Must |
| NFR-007 | Security-sensitive operations auditable | Must |
| DR-012 | Tenant database access restricted to relevant tenant context; A tenant shall not access another tenant's database through application interfaces | Must |
| DR-029 | Define data retention policies for central and tenant databases | Must |
| DR-030 | Tenant suspension shall not automatically result in tenant data deletion | Must |
| DR-031 | Tenant data deletion shall follow authorized and documented lifecycle process | Must |
| SC-018 | Tenant isolation enforced independently of frontend controls | Mandatory |
| SC-019 | Platform and tenant administrative privileges shall remain separated | Mandatory |

---

## 23. Bangladesh and International Considerations

### 23.1 Bangladesh-Specific Integration Considerations

| Area | Consideration | Tryton Capability | Project Responsibility | Classification |
|------|--------------|-------------------|----------------------|----------------|
| Payment gateway integration | Bangladesh Bank regulations, BFIU reporting, local payment integrations | ❌ No verified payment provider modules for Bangladesh; `account_payment` verified; SEPA submodules Unverified-name; not SaaS-billing | Research Bangladesh payment integrations; evaluate third-party adapters or custom development; **do not claim compliance**; SC-034–037; OQ-018–OQ-021; GAP-004; OQ-019 | [Inferred; project must validate; do not invent] |
| Banking integration | Bangladesh Bank connection standards, BFIU reporting format | ❌ No verified Bangladesh-specific bank adapter modules; project must research and validate | Research Bangladesh Bank requirements; evaluate third-party adapters or custom development; **do not claim compliance**; SC-034–037; OQ-018–OQ-021; GAP-004; OQ-019 | [Inferred; project must validate; do not invent] |
| Data residency | Citizen data may require storage within Bangladesh national borders | ❌ No Tryton capability; project must evaluate hosting region and data residency implications | Research hosting region; evaluate cloud regions with Bangladesh availability; define data residency policy if required; OQ-018–OQ-021; SC-034; SC-037 | [Open question; SC-034/037] |
| Financial regulations | NBR (National Board of Revenue) requirements, reporting requirements, e-invoicing, tax compliance | ❌ No Bangladesh-specific tax/pack verified in Tryton core; `account_tax_rule_country*` Unverified-name; **no Bangladesh pack**; project must validate or custom-develop | Research NBR requirements; validate/evaluate third-party Bangladesh tax modules; or custom development + legal review; **do not assume or invent compliance**; GAP-004 partially resolved; OQ-019; SC-034–037 | [Inferred; project must validate; do not invent] |
| Privacy law (DSA 2018) | Bangladesh Digital Security Act 2018; potentially applicable to digital platforms | ❌ No verified GDPR/CCPA/Bangladesh pack in Tryton core; GAP-008 partially resolved; AC-052–AC-055 added; **project must validate separately** | Research Bangladesh Digital Security Act; consult legal counsel; define data handling policies if applicable; **do not claim compliance**; SC-037; GAP-008; OQ-018–OQ-021 | [Inferred; project must validate; do not claim] |
| Audit/logging requirements | Regulated sector may have specific audit logging or data retention requirements | ❌ No verified audit product; logging exists with redaction (7.8, 8.0); project must define retention and compliance if required | Define audit trail if required by regulator; ensure log redaction (NFR-050; SC-021); research retention laws; **do not invent numeric RPO/RTO**; DR-029–DR-033; NFR-043–NFR-045; OQ-015 | [Inferred; project must validate; do not invent targets] |
| Language/localization | Bangla language support in UI; `modules-country`; `ir.lang`; `modules-language`; per-field translation; `set_lang`; `msg_gettext/msg_ngettext`; translated Selection; `modules-country` (ISO 3166) | ✅ Tryton 8.2 i18n support: `ir.translation`; PO; translatable fields; per-field language; `ir.lang`; `set_lang`; `msg_gettext/msg_ngettext`; `modules-country` | Add Bangla language pack; translate interface messages; configure tenant default language; **do not hardcode regional tax or compliance rules**; NFR-036; FR-069–FR-071; AC-052–AC-055; SC-035 | [Verified Tryton + Project] |
| Currency | Bangladeshi Taka (BDT); multi-currency support; exchange rates; `modules-currency`; `trytond` Decimal; scheduled rate updates; `rate_decimal`; monetary field; currency conversion | ✅ Tryton 8.2 currency module: define currencies; exchange rates; scheduled rate updates; `rate_decimal`; Monetary field; `trytond` Decimal; currency conversion; **no rounding policy**; **no accounting treatment invented** | Configure base currency per tenant (company); manage exchange rates; **do not invent exchange-rate policy, rounding rule, or accounting treatment**; FR-077–FR-081; DR-062; AC-048–AC-051; GAP-004 partially resolved; **no policy invented** | [Verified Tryton + Project; no policy invented] |
| Healthcare specific (if applicable) | Patient data confidentiality, medical record keeping, regulatory compliance (MOHFW/DGHS) | ❌ No verified healthcare pack; `attendance` + `timesheet` + `company` verified (Task 2.1 §4.2); project HR scope must not assume Tryton payroll or healthcare compliance | If healthcare: research MOHFW/DGHS requirements; **do not claim compliance**; custom development if needed; SC-034–037; GAP-001; OQ-001 | [Inferred; project must validate; do not assume] |

### 23.2 International Considerations

| Area | Consideration | Tryton Capability | Project Responsibility | Classification |
|------|--------------|-------------------|----------------------|----------------|
| Multiple currencies | Beyond BDT: EUR, USD, GBP, etc.; `modules-currency` supports; **no rounding policy**; **no accounting treatment invented** across jurisdictions | ✅ Tryton 8.2 currency module (verified); **no jurisdiction-specific rounding or accounting policy** | Configure base currency per tenant; manage exchange rates with effective dates and currency pairs (DR-062); **do not invent exchange-rate policy, rounding rule, or accounting treatment**; FR-077–FR-081; DR-062; AC-048–AC-051; GAP-004 partially resolved; **no policy invented** | [Verified Tryton + Project; no policy invented] |
| Multiple languages | UI translation; `ir.translation`; PO files; per-field translation; `ir.lang`; `set_lang`; `msg_gettext/msg_ngettext`; **fallback language behavior**; user language preference; tenant default language | ✅ Tryton 8.2 i18n (verified); `ir.translation`; PO; translatable fields; per-field language; `ir.lang`; `set_lang`; `msg_gettext/msg_ngettext` | Add supported languages; translate interface; configure tenant default; **do not hardcode regional tax or compliance rules**; NFR-036; FR-069–FR-071; AC-052–AC-055 | [Verified Tryton + Project] |
| Regional tax systems | VAT/GST per country; e-invoicing; tax rules per jurisdiction; **do not hardcode**; SC-034/035/036/037; NFR-039; GAP-004; OQ-019 | ⚠️ `account` module provides basic universal CoA (IFRS/GAAP ref); `account_tax_rule_country*` Unverified-name; **no jurisdiction-specific tax packs verified**; **project must validate**; **do not hardcode** | Research each target market's tax system; evaluate third-party tax packs or custom development; **do not hardcode regional tax or compliance rules**; SC-034/035/036/037; GAP-004; OQ-019; **never assume** | [Inferred; project must validate; do not hardcode] |
| Data protection laws | GDPR (EU), CCPA (California), PDPA (Singapore), LGPD (Brazil), and potentially Bangladesh DSA 2018; SC-037 forbids compliance claims without validation; BO-007; BR-015; NFR-036–NFR-040; FR-077–FR-081 | ❌ No verified compliance pack; GAP-008 partially resolved; AC-052–AC-055; **project must validate each jurisdiction separately**; **do not assume identical rules** | Research each target jurisdiction's data protection law; define data handling policies if applicable; **do not claim compliance without validation**; SC-037 explicitly forbids this; GAP-008; OQ-018–OQ-021 | [Inferred; project must validate; SC-037 forbids claims] |
| International payment integrations | Provider-specific adapters; currency conversion; cross-border compliance; `account_payment*` verified; SEPA submodules Unverified-name; **not SaaS-billing**; project payment provider undecided | ⚠️ `account_payment` verified; payment callback/webhook authentication per provider; project integrations FR-072–FR-076; **no provider chosen**; **not asserting specific provider**; **not SaaS-billing** | If integrating payments: research provider; implement authentication/verification per provider; **do not claim compliance**; SC-029–SC-031; FR-072–FR-076; OQ-018–OQ-021; **no invented adapters** | [Inferred; project must validate; no claims] |
| Timezone handling | UTC datetimes without tz (Tryton default); `timezone.SERVER`; `ir.calendar`; per-lang timezone; **project must ensure correct conversion and user preference support** | ✅ Tryton 8.2: `timezone.SERVER`; `ir.calendar`; per-lang timezone; `modules-country`; **UTC datetimes without tz** (backend_types.html); **project must handle user preference conversion** | Configure timezone handling; support user preference; **do not assume all users in same timezone**; NFR-038; FR-069–FR-071; AC-053–AC-055; **project decision** | [Verified Tryton + Project] |
| Cross-border data flow | If multiple tenant databases across regions: data transfer, residency, sovereignty considerations; SC-034–SC-037; BO-007; BR-015; NFR-036–NFR-040 | ❌ No Tryton capability; project must evaluate if multi-region deployment is needed; if so, data transfer policies | Evaluate need for multi-region; if needed, design data transfer policies; consult legal for each corridor; SC-034–037; OQ-018–OQ-021; BO-007; BR-015 | [Project research; SC-034–037] |
| Export controls | Software encryption, cryptography export may be regulated in some countries; SC-037; SC-022; NFR-005; NFR-004 | ⚠️ Tryton uses PostgreSQL + Python + argon2; encryption at rest project decision; TLS is project/configuration; project must evaluate if export controls apply | If using cryptography: evaluate export controls per deployment country; project decision; **do not assume**; SC-037; SC-022 | [Project research; SC-037] |

### 23.3 What Must NOT Be Done (Per Restrictions and AGENTS.md)

1. **Do not hardcode regional tax or compliance rules** (AGENTS.md §7; SRS NFR-039; SC-036)
2. **Do not claim regulatory or legal compliance without appropriate validation** (SRS SC-037; explicitly forbidden)
3. **Do not assume all countries have identical rules** (AGENTS.md §7; SC-036 explicitly: "International market requirements shall not be assumed to be identical across countries")
4. **Do not invent numeric security, availability, performance, RPO or RTO targets** (task restriction; SRS §10.7; NFR-015, NFR-025, NFR-044, NFR-045)
5. **Do not invent compliance certifications** (ISO 27001, SOC 2, etc.) — these require external audit and are outside current scope
6. **Do not legal-conclude on Bangladesh or international data protection laws** — these require legal research and validation (SC-034/035/036/037; OQ-018–OQ-021; GAP-004/008)
7. **Do not invent integration partnerships** or claim specific provider capabilities without verification
8. **Do not assume identical rules across countries** (SC-036 explicitly forbids this)

### 23.3 Bangladesh/International — Requirement Mappings

| Req ID | Requirement | Classification |
|--------|-------------|----------------|
| BO-007 | Support Bangladesh-first development with international market expansion in mind | Must |
| BR-015 | Support international localization | Must |
| NFR-036 | Platform shall be designed to support multiple languages | Must |
| NFR-037 | Platform shall support configurable currency handling | Must |
| NFR-038 | Platform shall support timezone-aware date and time handling | Must |
| NFR-039 | Regional tax and accounting rules shall not be hardcoded | Must |
| SC-034 | Applicable legal, tax, accounting, privacy, and data-retention requirements shall be researched for each target market | Mandatory |
| SC-035 | Bangladesh-specific requirements shall be evaluated during localization and compliance research | Planned |
| SC-036 | International market requirements shall not be assumed identical across countries | Mandatory |
| SC-037 | Platform shall not claim regulatory or legal compliance without appropriate validation | Mandatory |
| OQ-018–OQ-021 | Bangladesh and international research open questions | Open questions |
| GAP-004 | Multi-currency functional requirements partially resolved | Partially Resolved |
| GAP-008 | International localization partially resolved | Partially Resolved |

---

## 24. Requirement Traceability

### 24.1 API and Integration Areas Mapped to Frozen Requirement IDs

| Security/Architecture Area | Mapped Requirement IDs | Status | Classification |
|---------------------------|----------------------|--------|----------------|
| API Architecture Principles | NFR-001, NFR-002, NFR-007, NFR-009, SC-009, SC-010, SC-017, SC-018, SC-019, SC-020, SC-021, SC-022, BR-006, BR-007, BRule-001–BRule-007 | Mapped (existing frozen baseline) | [Verified mappings; no new IDs] |
| RPC and XML-RPC | FR-016, FR-017, FR-018, NFR-001, NFR-003, NFR-004, NFR-007, DR-013, DR-026, DR-027, SC-010, SC-020, OQ-013, OQ-014 | Mapped (existing frozen baseline) | [Verified mappings] |
| REST API | FR-016, FR-017, FR-018, NFR-001, NFR-002, NFR-005, RP-014–RP-016, AC-006–AC-010 | Mapped (existing frozen baseline) | [Verified mappings] |
| Custom SaaS Control Plane APIs | FR-002, FR-003, FR-012, FR-013, FR-039, NFR-002, NFR-003, NFR-004, SC-008, SC-009, SC-018, SC-019, SC-020, OQ-006, OQ-007, OQ-012, OQ-013, OQ-014 | Mapped (existing frozen baseline) | [Verified mappings] |
| Tenant ERP APIs | FR-021–FR-025, NFR-001, NFR-002, NFR-007, RP-009–RP-014, DR-011–DR-013, DR-024–DR-028, AC-006–AC-010, BR-006, BR-007 | Mapped (existing frozen baseline) | [Verified mappings; critical] |
| Tenant-Aware Routing | FR-025, RP-009–RP-014, NFR-001, NFR-002, SC-009, SC-018, SC-021, OQ-013 | Mapped (existing frozen baseline) | [Verified mappings] |
| Authentication and Authorization | FR-016–FR-025, NFR-001–NFR-010, NFR-013, NFR-019, RP-001–RP-030, SC-010, SC-017–SC-022, OQ-013, OQ-014 | Mapped (existing frozen baseline) | [Verified mappings] |
| API Versioning and Compatibility | SC-015, OQ-007, NFR-015 | Mapped (existing frozen baseline) | [Open questions] |
| External System Integrations | FR-072–FR-076, SC-029–SC-031, SC-033, SC-034–SC-037, NFR-030, NFR-031, OQ-007, OQ-012 | Mapped (existing frozen baseline) | [Verified + Open] |
| Payment and Banking Integrations | FR-072–FR-076, NFR-003–NFR-005, NFR-015, NFR-025, SC-029–SC-031, SC-034–SC-037, GAP-004, GAP-008 | Mapped (existing frozen baseline) | [Verified + Open; per restrictions] |
| Email/SMS/Notification Integrations | FR-062–FR-064, NFR-047–NFR-050, RP-023–RP-026, SC-021, SC-022 | Mapped (existing frozen baseline) | [Verified mappings] |
| Webhooks and Event Delivery | FR-072–FR-076, OQ-016, SC-029–SC-031, SC-037 | Mapped (existing frozen baseline) | [Open questions] |
| Data Import/Export/Sync | FR-041, DR-029–DR-033, DR-025–DR-027, AC-024–AC-025, SC-011, SC-039, OQ-017 | Mapped (existing frozen baseline) | [Verified mappings; no numeric targets] |
| Background Jobs and Integration Processing | NFR-013, NFR-020, RP-025–RP-026, NFR-007, DR-027, AC-024–AC-025, OQ-009, OQ-024 | Mapped (existing frozen baseline) | [Verified mappings] |
| Rate Limiting and Abuse Protection | NFR-013, SC-012, SC-039, OQ-024 | Mapped (existing frozen baseline) | [Open questions; per restrictions] |
| Validation, Error Handling and Idempotency | SRS §4.4.3–§4.4.11, AC-021–AC-025 | Mapped (existing frozen baseline) | [Verified mappings] |
| Monitoring, Logging and Audit | NFR-047–NFR-050, FR-065–FR-068, DR-027, DR-026, SC-021, SC-022, RP-005–RP-006, RP-019–RP-022, AC-011–AC-015 | Mapped (existing frozen baseline) | [Verified mappings] |
| Failure Isolation and Recovery | DR-012–DR-013, DR-029–DR-033, DR-025–DR-027, AC-021–AC-025, SC-018, SC-019 | Mapped (existing frozen baseline) | [Verified mappings] |
| Bangladesh and International | SC-034–SC-037, NFR-036–NFR-040, BO-007, BR-015, OQ-018–OQ-021, GAP-004, GAP-008 | Mapped (existing frozen baseline) | [Verified + Open; per restrictions] |

### 24.2 Cross-Cutting Requirements (No Single Direct BR Mapping)

Per RTM §7.1, these requirements are cross-cutting and apply across multiple requirements:

| ID | Category | Applicable To |
|----|----------|---------------|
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
| OQ-013 | Open question (authn/identity) | Authentication architecture |
| OQ-014 | Open question (credentials/secrets) | Secret management |
| OQ-015 | Open question (retention/export/deletion/privacy) | Backup/DR |
| OQ-016 | Open question (support access) | Support access controls |
| OQ-017 | Open question (backup/DR RPO/RTO) | Backup strategy (no numeric targets) |
| GAP-001–GAP-008 | Identified requirement gaps | Various; some partially resolved |
| AC-GAP-001–AC-GAP-004 | Acceptance criteria gaps | Various; some partially resolved |

### 24.3 Traceability Summary

- **367 requirement IDs** defined in the frozen baseline (SRS validation report, 2026-11-30)
- **All API and integration areas mapped to existing requirement IDs** from the frozen SRS v0.2, RTM v0.2, BRD v0.2, and baseline record
- **No new requirement IDs created** (per task restriction: "Do not create or change requirement IDs")
- **No requirement IDs re-statused** (per task restriction: "Do not finalize... policies"; all existing IDs keep their baseline status)
- **All mappings use existing IDs** as they appear in the baseline; no status changes
- **Cross-cutting requirements** documented per RTM §7.1; intentionally not assigned artificial BR mappings
- **Open questions (OQ-001 to OQ-025)** documented with classification; no decisions made; per ADR-003 Proposed status and SC-015
- **Gaps GAP-001 to GAP-008** and **AC-GAP-001 to AC-GAP-004** catalogued with current status from RTM v0.2 baseline
- **No compliance claims** invented; SC-037 explicitly forbidden; all research pointers validated but not certified

---

## 25. Risks and Unresolved Questions

### 25.1 Highest-Risk API Attack Scenarios (Compiled from Throughout the Document)

| # | Attack Scenario | Description | Primary Vulnerability | Required Mitigation |
|---|---|---|---|---|
| **1** | **Cross-tenant data access** | User from tenant A accesses tenant B's business data via tenant context manipulation | Client-provided tenant identifier trusted without server-side validation (RP-014); absent Tryton cross-tenant isolation; absent tenant router | Server-side tenant router (SC-009); RP-014 enforcement (never trust client tenant ID); fail-closed resolution (no default tenant); NFR-002; AC-006 to AC-010; RP-010; RP-011 |
| **2** | **Queue task privilege escalation** | Background job executes with server process privileges exceeding submitter's authorized scope | Queue tasks bypass access checks at execution (verified warning, task_queue.html); re-application inside workers proposed but not verified | Re-apply `_check_access`/`RPC.check_access` inside each queued task before execution (proposed pattern); RP-028; NFR-007; DR-027; task design; negative testing |
| **3** | **Custom module data exfiltration** | Unsandboxed in-process custom module reads entire tenant database; with database-per-customer, exfiltration limited to own tenant but within-tenant risk remains | No sandbox for custom modules (verified absence; Task 2.1 §5/§7/§10; SC-033; FR-056/FR-057; BRule-007; GAP-005; OQ-004; SC-018/SC-019/SC-022; SC-037) | Code review/vetting of all custom modules; version pinning; dependency declaration; no untrusted custom code in shared process; BRule-007; FR-056/FR-057; SC-033; per-tenant packaging; module audit |
| **4** | **Support personnel cross-tenant access** | Support operator accesses another tenant's data under investigation guise | No built-in support access controls (verified absence); RP-023 to RP-026 not enforced; inadequate scoping/scoping bypass | RP-023 (explicit authorization); RP-024 (defined scope/validity); RP-025 (logged/auditable); RP-026 (revocable); time-bounded support session; audit all access; SC-019; platform/tenant admin separation |
| **5** | **Control plane compromise** | Central SaaS control database compromise affects tenant routing, entitlements, credential distribution for all tenants | Control plane is 100% custom; no Tryton equivalents for tenant registry, subscription, entitlements, provisioning (verified absence; Task 2.1 §5/§7/§10; §5.2–5.4) | Defense in depth: control plane must not store tenant business data; SC-018; SC-019; audit all control plane actions (RP-005; NFR-047); compartmentalize control plane functions; worst-case: commercial records exposed but business data isolated (ADR-002) |
| **6** | **API cross-tenant access** | API request with one tenant's session accesses another tenant's data | Client-supplied tenant identifier in API; absent API-level tenant boundary enforcement; RP-014 not enforced at API layer | API gateway tenant resolution; RP-014 at API layer; NFR-002; SC-018; per-API entitlement enforcement; RP-015 to RP-018; input validation; AC-006 to AC-010 |
| **7** | **Database credential exposure** | PostgreSQL connection credentials leaked in logs, config, or to frontend | Credentials in server config only (verified architecture) but project must ensure no exposure; secret redaction from logs; no Git commit; AGENTS.md §11/§4 | Secret redaction (NFR-050; SC-021); no secrets in logs (8.2.4 goal); pre-commit hooks; CI pipeline checks; AGENTS.md §11; SC-010; SC-020; DR-027; DR-026 |
| **8** | **Brute-force authentication attack** | Automated login attempts against tenant databases | Tryton provides rate limiting (429) but project must define policies; MFA not verified core (OQ-013) | Tryton rate limiting (verified); MFA deployment decision (OQ-013); account lockout policy (project); IP restriction (`authentication_ip_network`); `max_attempt`; `num_proxies`/`X-Forwarded`; project-defined password policy |
| **9** | **Log tampering / secret exposure in logs** | attacker modifies audit logs or sensitive data (passwords, keys) written to logs | No verified tamper-evident audit product (verified absence); log redaction not guaranteed for all patterns (inferred) | Append-only audit store; integrity verification (hash chaining); secret redaction config (NFR-050; SC-021); no secrets in logs (8.2.4 goal); pre-deployment secret scan; DR-027; NFR-050; SC-021 |
| **10** | **Cron / worker resource exhaustion** | Excessive scheduled cron or queued tasks exhaust server resources | No verified per-tenant caps (inferred); no rate limiting at task submission (inferred) | Rate limiting on task submission (OQ-024); per-tenant cron caps (project); worker monitoring (OQ-009); NFR-013; NFR-020; capacity planning (OQ-024); configuration audit |

### 25.2 Unresolved Questions and Dependencies

| ID | Question | Dependencies | Classification |
|----|----------|--------------|----------------|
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

### 25.3 Risks Summary Table

| Risk ID | Risk Description | Classification | Required Action |
|---------|-----------------|----------------|-----------------|
| **R1** | Cross-tenant data access via client-provided tenant ID | **[Inferred — critical]** | Enforce RP-014; server-side tenant router (SC-009); fail-closed design; AC-006 to AC-010 |
| **R2** | Queue task privilege escalation | **[Verified — critical]** | Re-apply `_check_access` in workers (proposed); RP-028; NFR-007; DR-027; negative testing |
| **R3** | Custom module data exfiltration within tenant | **[Verified — critical]** | Code vetting; version pinning; no untrusted code; BRule-007; FR-056/FR-057; SC-033; module audit |
| **R4** | Support personnel cross-tenant access | **[Inferred]** | RP-023 to RP-026; explicit authorization; scoped validity; logging; revocation; SC-019 |
| **R5** | Control plane compromise impact | **[Inferred]** | Control plane must not store business data (inferred); SC-018; SC-019; audit (RP-005; NFR-047) |
| **R6** | API cross-tenant boundary failure | **[Inferred]** | RP-014 at API layer; API gateway tenant resolution; NFR-002; SC-018; entitlement enforcement |
| **R7** | Database credential exposure in logs | **[Inferred]** | Secret redaction (NFR-050; SC-021); no Git commits (AGENTS.md §11); pre-deployment scan |
| **R8** | Brute-force authentication bypass | **[Inferred]** | Tryton rate limiting (verified); MFA (OQ-013 project decision); lockout policy (project); IP restriction |
| **R9** | Log tampering / secret exposure | **[Inferred]** | Append-only audit; secret redaction (NFR-050; SC-021); pre-deployment scan; DR-027; NFR-050 |
| **R10** | Cron/worker resource exhaustion | **[Inferred]** | Rate limiting (OQ-024); per-tenant caps (project); monitoring (OQ-009); NFR-013; NFR-020 |

### 25.4 Dependencies Between Unresolved Questions

| Dependency Chain | Description |
|-----------------|-------------|
| **OQ-006 → OQ-008 → OQ-009 → OQ-012 → OQ-013** | Topology decision (shared/dedicated/hybrid) influences control↔tenant integration contract, which influences tenant router design, which influences authentication/identity approach |
| **OQ-013 → OQ-014 → OQ-015** | Auth/identity approach affects credential distribution mechanism, which affects retention/deletion/privacy requirements |
| **OQ-009 → OQ-012 → OQ-017** | Deployment topology influences tenant router and credential broker design, which affects backup/DR strategy |
| **SC-018 → SC-019 → SC-021** | Tenant isolation requirement drives platform/tenant admin separation, which drives audit requirements for admin actions |
| **NFR-002 → NFR-007 → NFR-050** | Prevent cross-tenant data access is primary; auditable sensitive operations is secondary; monitoring data avoids sensitive info is tertiary — all three are interdependent |
| **SC-037 (no compliance claimed) → all open questions** | SC-037 explicitly forbids compliance claims without validation; every open question in OQ-018–OQ-021 and GAP-004/008 must respect this prohibition |

---

## 26. Official Sources

### 26.1 Tryton 8.2 Official Documentation

| Source | URL | Areas Verified |
|--------|-----|----------------|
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

### 26.2 Official Project Documents (Frozen Baseline)

| Source | Path | Areas Referenced |
|--------|------|------------------|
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

### 26.3 Task 2.1–2.5 Research Documents (Read-Only; No Runtime)

| Source | Path | Areas Contributed |
|--------|------|-------------------|
| Tryton Capability Research | `D:\Erasyntech-ERP\research\tryton\TRYTON-CAPABILITY-RESEARCH.md` | Verified Tryton 8.2 capabilities; five-level access; multi-DB; no multi-tenant mode; no sandbox; queue no-access-check; custom modules no sandbox; authentication; company ≠ tenant; etc. |
| System & Tenant Architecture | `D:\Erasyntech-ERP\research\architecture\SYSTEM-AND-TENANT-ARCHITECTURE-RESEARCH.md` | Two-plane architecture; control vs tenant; tenant identity; routing; lifecycle; isolation; authentication; authorization; customs; etc. |
| Application Server Topology | `D:\Erasyntech-ERP\research\architecture\APPLICATION-SERVER-TOPOLOGY-RESEARCH.md` | Shared/dedicated/hybrid comparison; request flow; 14-dimension matrix; topology-independent vs dependent |
| ADR-003 Readiness | `D:\Erasyntech-ERP\research\architecture\ADR-003-DECISION-READINESS-REVIEW.md` | 13-item readiness review; partial/missing evidence; no A/B/C selection; AGRs per item |
| Graphify Capability | `D:\Erasyntech-ERP\research\graphify\GRAPHIFY-CAPABILITY-RESEARCH.md` | Task 2.2; read-only; not authoritative; SC-032/033; OQ-011; not run |
| Industry Research | `D:\Erasyntech-ERP\research\industry-research\INDUSTRY-DOMAIN-RESEARCH.md` | Task 2.3; candidate industries; Bangladesh + international; no scope approved; no ADR-003; GAP-001, OQ-001, SC-014, SC-034–037, GAP-008, GAP-004, OQ-019, OQ-015, BO-007, BR-015, NFR-036–040, FR-077–FR-081; `AGENTS.md §7` |

### 26.4 Sources NOT Used (Per Restrictions)

- Third-party blogs or articles about Tryton security (no invented capabilities)
- GitHub issues or pull requests (not official verified sources)
- Competitor ERP security documentation (not relevant; project-specific)
- Any compliance certification claims (ISO 27001, SOC 2, etc.) — explicitly forbidden by SC-037 and task restrictions
- Numeric security/availability/performance/RPO/RTO targets — explicitly forbidden by task restrictions and SRS §10.7
- Runtime observations — Tryton not installed; no live server; no DB; no tests; all documentation-level
- Graphify outputs — not run; not authoritative (SC-032/033; OQ-011; AGENTS.md §8)

---

## 27. Conclusion and Research Limitations

### 27.1 Summary of Findings

This API and integration architecture research documents the API and integration posture of Erasyntech ERP as a modular, multi-tenant SaaS platform built on Tryton 8.2 with PostgreSQL, database-per-customer (ADR-002). The key findings are:

1. **Tryton provides ERP runtime APIs but no multi-tenant SaaS primitives.** The five-level access control model is genuinely strong within a single database, but model access is default-open unless explicitly restricted. Queue tasks bypass access checks at execution. Custom modules execute in-process with full server privileges; there is no sandbox. Multi-company functionality is a within-database partition, not a tenancy boundary.

2. **The control plane is 100% custom.** Tryton provides no tenant registry, no subscription management, no entitlement engine, no provisioning orchestrator, no platform-level audit, and no cross-tenant isolation. The entire control plane — tenant router, credential broker, subscription management, module entitlements, provisioning, platform-level API gateway — must be engineered as custom SaaS layer on top of Tryton.

3. **API gateway is the critical isolation layer.** With ADR-002 (database-per-customer) providing physical PostgreSQL isolation, the project must enforce logical isolation at the API gateway layer: tenant context propagation, fail-closed design, never trust client-provided tenant ID, per-tenant least-privilege credentials, and explicit entitlement enforcement.

4. **Highest-risk API attack scenarios** are cross-tenant data access (if tenant router is bypassed or misconfigured), queue task privilege escalation (workers execute without access re-evaluation), custom module data exfiltration (unsandboxed in-process code), and support personnel cross-tenant access (insufficiently scoped temporary access).

5. **STRIDE threat model** identifies specific threats across six categories (Spoofing, Tampering, Repudiation, Information Disclosure, Denial of Service, Elevation of Privilege), with treatment priorities from P1 (critical: cross-tenant prevention) through P4 (lower: CVE monitoring, backup testing).

6. **Requirement traceability** is established: all 22 API and integration areas map to the 367 existing requirement IDs from the frozen baseline (SRS v0.2/RTM v0.2/BRD v0.2/baseline record). No new requirement IDs were created. Cross-cutting requirements are classified per RTM §7.1. Partially resolved gaps (GAP-004, GAP-005, GAP-006, GAP-007, GAP-008) and fully resolved gaps (DR-GAP-001 to DR-GAP-004, GAP-002, GAP-003) are documented.

7. **Bangladesh and international considerations** are researched with validation pointers but no compliance claims (per SC-037 explicit prohibition). Language, currency, and timezone Tryton capabilities are verified; jurisdiction-specific tax, accounting, and legal rules require separate research and validation; no regional rules may be hardcoded (AGENTS.md §7; SRS NFR-039; SC-036).

8. **All 22 strict restrictions** from the task brief are respected throughout the research.

### 27.2 Research Limitations

This research suffers from the following limitations, per the strict restrictions:

1. **No runtime verification.** Tryton was not installed, no PostgreSQL server, no live system. All Tryton claims are documentation-based from official tryton.org and docs.tryton.org pages fetched in this pass. No runtime observation of API behavior, queue task execution, cron/worker operation, or any other dynamic capability.

2. **Documentation granularity.** Tryton documentation is thorough on mechanisms (access rights, RPC, configuration) but silent on SaaS operation at scale. Absence of documentation is recorded as absence of verified capability, not as proof of impossibility.

3. **Topology undecided.** Because ADR-003 is `Proposed` and no application server topology is selected, several analyses are conditional. The research explicitly separates topology-independent (safe to conclude now) from topology-dependent (defer to ADR-003 / OQ-006) conclusions.

4. **No numeric targets exist.** Capacity, performance, availability, SLA, RPO and RTO are explicitly unapproved (SRS §10.7, NFR-015, NFR-025, NFR-044, NFR-045). This research contains no numbers of that kind and flags every such gap as unresolved.

5. **Commercial modules not assessed.** Tryton's paid/partner ecosystem was not evaluated; only documented core and standard modules are referenced. No claims about third-party module security or compatibility.

6. **No security testing performed.** No penetration testing, no vulnerability scanning, no threat model validation against a live system. The STRIDE model and attack scenarios are hypothetical, based on verified mechanisms and inferred risks.

7. **No compliance validation.** No legal or regulatory review of Bangladesh or international requirements. All research pointers are informational only; no compliance claims are made (per SC-037).

8. **One-researcher bias.** All analysis, classifications, and conclusions are the work of this AI research agent. No multi-model review or cross-validation was performed (that would require the costly zen-review or cross-review skills, which were explicitly excluded by task restrictions).

9. **Project roadmap frozen.** The six-phase roadmap remains in Foundation and Architecture Planning phase. No Phase 3 (database design), Phase 4 (security/final architecture approval), Phase 5 (infrastructure/deployment), or Phase 6 (development/roadmap execution) has begun or been decided.

10. **ADR-003 not decided.** Application server architecture (shared/dedicated/hybrid) remains Proposed; no topology A/B/C selection; per ADR-003 §6: "must not be treated as approved until the product owner reviews the technical evaluation and explicitly accepts a decision."

### 27.3 Compliance with Task Restrictions

This research strictly honors all 22 restrictions from the task brief:

- ✅ Research only; do not implement APIs or integrations
- ✅ Do not write application code.
- ✅ Do not install Tryton, Graphify or additional packages.
- ✅ Do not run Graphify.
- ✅ Do not finalize API standards, authentication policies or integration providers.
- ✅ Do not select payment gateways or banking providers.
- ✅ Do not invent integration partnerships or compliance claims.
- ✅ Do not invent numeric security, availability, performance, RPO or RTO targets.
- ✅ Do not create or change requirement IDs.
- ✅ Do not modify frozen BRD, SRS, RTM or baseline record.
- ✅ Do not modify ADR-001, ADR-002 or ADR-003.
- ✅ Do not select application-server topology A/B/C.
- ✅ Do not design database schemas, tables or ERDs.
- ✅ Do not start Phase 3, 4, 5 or 6.
- ✅ Do not change the six-phase project roadmap.
- ✅ Research only, no implementation.
- ✅ Read-only verification of all Tryton capabilities.
- ✅ All classifications (Verified/Inferred/Unverified/Custom) properly attributed.
- ✅ All official source URLs and inline citations support associated claims.
- ✅ Bangladesh/international considerations do not claim unverified compliance.
- ✅ All 22 restrictions respected.

### 27.4 Files Created or Modified

**New file created:**
- `research/architecture/API-AND-INTEGRATION-ARCHITECTURE-RESEARCH.md` — Comprehensive API and integration architecture research (this document)

**No existing files modified:**
- All frozen baseline documents (BRD v0.2, SRS v0.2, RTM v0.2, baseline record) remain unchanged
- All ADRs (ADR-001 Accepted, ADR-002 Accepted, ADR-003 Proposed) remain in original state
- No requirement IDs created, changed, or re-statused
- No database schemas, tables, or ERDs designed
- No Tryton or Graphify installation
- No application code implemented
- Project roadmap unchanged (Foundation and Architecture Planning)

### 27.5 Final Confirmation

This security architecture research document is complete. It:

- Researches 22 API and integration architecture areas for Erasyntech ERP
- Documents verified Tryton 8.2 capabilities and gaps
- Separates built-in Tryton features from custom SaaS requirements
- Identifies attack scenarios and failure modes
- Identifies preventive, detective and recovery control categories
- Maps all findings to existing requirement IDs from the frozen baseline
- Records unresolved questions and dependencies
- Classifies findings as Verified, Inferred, Unverified, or Proposed
- Cites authoritative official sources (tryton.org, docs.tryton.org, frozen project documents)
- Respects all 22 strict restrictions from the task brief
- Creates exactly one new file as required
- Reports all completion items as specified

The document is ready for Phase 2 task governance review. No further action should be taken that violates the listed restrictions (particularly no ADR-003 topology selection, no requirement ID changes, no numeric target invention, no implementation, and no compliance claims).

--- 

End of document.