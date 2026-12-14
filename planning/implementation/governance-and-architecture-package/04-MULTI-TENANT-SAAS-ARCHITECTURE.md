# Document 04 — Multi-Tenant SaaS Architecture

**Date:** 2026-12-05  
**Status:** **`DESIGN SPECIFICATION — NOT AUTHORIZED FOR PHASE 8 EXECUTION`**  
**Preserved Approvals:** `ADR-001` (Hybrid Onboarding), `ADR-002` (Dedicated DB per Customer), `D-02`–`D-10`, `CFG-01`–`CFG-04`.  
**Unresolved Gate:** `D-01` implementation approval remains unresolved in pre-Phase-6 governance records (see Document 01).

---

## 1. High-Level Multi-Tenant Topology

```mermaid
flowchart TB
    Browser["Next.js 16 Frontend (Public / Portal / ERP / Admin)"]
    BFF["Python FastAPI BFF (CSRF, Session, MFA, RBAC)"]
    ControlDB[("Central Control DB: erasyntech_control")]
    Secrets["SecretStore (AwsSecretsManagerStore / FileSecretStore)"]
    PgBouncer["PgBouncer (pool_mode=session, port 6432)"]
    TrytonA["Tryton 8.0.15 Worker Pool (Tenant A DB)"]
    TrytonB["Tryton 8.0.15 Worker Pool (Tenant B DB)"]
    TenantA[("Tenant A PostgreSQL DB")]
    TenantB[("Tenant B PostgreSQL DB")]

    Browser --> BFF
    BFF --> ControlDB
    BFF --> Secrets
    BFF --> TrytonA
    BFF --> TrytonB
    TrytonA --> PgBouncer --> TenantA
    TrytonB --> PgBouncer --> TenantB
```

---

## 2. Core Architectural Components

### 2.1 Central Control Plane & Tenant Registry
- **Database**: `erasyntech_control` (`platform/erasyntech_control/sql/001`–`004`).
- **Entities**: Customers, Tenants, Tenant Memberships (`user_tenant_grants`), `database_connection`, `tenant_provisioning_attempt`, `module_registry`, `module_entitlements`, `module_activations`.
- **Operator Boundary (`TG-02`)**: `PlatformAdminService` requires `PlatformOperatorPrincipal`; ordinary tenant users are structurally denied.

### 2.2 Dedicated PostgreSQL Database per Company & Credential Isolation
- **Isolation (`ADR-002`)**: Each customer/company tenant runs on an isolated PostgreSQL `18.6` database owned by its dedicated `LOGIN`-only role (`nosuperuser nocreatedb nocreaterole noreplication nobypassrls`, `PUBLIC` revoked).
- **Secret Isolation (`CFG-02`, `OQ-014`)**: `database_connection` stores `encrypted_password_ref` (e.g., `secretsmanager://...` or `file://...` in dev), never plaintext passwords. Credentials are resolved at connect time only via `SecretStore.retrieve()`.

### 2.3 Tenant Identity Resolution & Database Routing
- **Server-Side Resolution**: BFF resolves `tenant_id` exclusively from the authenticated server session (`ServerSessionStore`), verified against `TenantResolver` (`control_plane_backend.py`). Client-supplied DB names, DSNs, or ungranted `tenant_id`s are rejected (`403`).
- **Multi-Worker Session Store (`TB-06`)**: In-memory `ServerSessionStore` must be replaced by a shared PostgreSQL or Redis store (or sticky sessions) before multi-worker horizontal scaling.
- **PgBouncer (`TB-06`)**: Mandatory `pool_mode = session` so Tryton 8.0 session state and advisory locks remain intact.

### 2.4 Tenant Provisioning Lifecycle (Preserving `D-05`–`D-10` & `CFG-01`–`CFG-04`)
- **`D-05`**: Initial operator entry point is library-based `TenantProvisioningService` only — **no HTTP provisioning endpoint or CLI** in initial scope.
- **`D-06`**: `database_connection` is inserted **only after** `PostgresAdminAdapter.verify_tenant_connection()` succeeds; `TenantRepository.transition()` requires `last_verified_at IS NOT NULL` before `ACTIVE`.
- **`D-07`**: Partial unique index + PostgreSQL session-level `pg_try_advisory_lock` held across provisioning & cleanup (no `xact`-lock substitution).
- **`D-08`**: New tenant databases start **empty**; no automatic Tryton schema installation during DB provisioning.
- **`D-09` & `Choice A1`**: Narrowly scoped compensating cleanup (`DROP DATABASE` without `FORCE` -> `DROP ROLE`) retaining failed `file://` secrets as inert evidence.
- **`D-10`**: Append-only `tenant_provisioning_attempt` ledger with no automatic purge (`OQ-015` 7-year audit retention).
- **`CFG-01`–`CFG-04`**: `ERASYNTECH_TENANT_DB_PREFIX` (`erp_prod_`), `ERASYNTECH_TENANT_ADMIN_PASSWORD_REF`, `ERASYNTECH_SECRET_FILE_DIR`, and explicit `ERASYNTECH_TENANT_DB_HOST`/`PORT`/`SSL_MODE` with zero silent defaults.

### 2.5 Activation, Suspension & Company ERP Workspace
- **Lifecycle**: `PROVISIONING -> VERIFIED -> ACTIVE <-> SUSPENDED -> DECOMMISSIONED`.
- **Workspace**: Authenticated users select from server-authorized `allowed_tenant_ids` (`/api/v1/context/tenant`) and `allowed_company_ids` (`/api/v1/context/company`).
- **Entitlements & Dynamic ERP Tiles**: `EntitlementService` computes active `MOD-*` entitlements per tenant (`status = active`, within validity window). BFF exposes entitled modules so the frontend renders only entitled modules as active and marks unentitled/add-on modules as locked/available.
- **Custom Solutions & Dedicated Tier (`TB-03`, `OQ-021`)**: Standard SaaS add-ons activate verified Tryton `8.0.15` modules; tenants requiring custom Python modules route to the Dedicated tier (`ADR-003` Option C) to prevent in-process `trytond` privilege escalation.

### 2.6 Tenant Module Migrations, Backup/DR & Observability
- **Migrations**: Version-locked Tryton `8.0.15` (`OQ-007`) module activation follows the cycle-free `TRYTON-MODULE-ACTIVATION-DAG.md` (`29` verified modules) per tenant DB under maintenance lock.
- **Backup & DR (`OQ-017`, `OQ-020`)**: Continuous WAL archiving (`archive_timeout = 300s`) supporting `RPO <= 15m` and `RTO <= 2h` across `ap-southeast-1` (Primary) and `ap-south-1` (DR).
- **Observability**: Correlation IDs on all BFF/Tryton requests, structured JSON logs (secrets redacted), and tenant usage counters (seats, storage, API volume) sourced from Control DB / telemetry.
