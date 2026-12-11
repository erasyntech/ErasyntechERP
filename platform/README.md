# Erasyntech ERP — Central Control Database (`platform/`)

Foundation of the SaaS control database described by **ADR-002** (Accepted):
database per customer, with one central PostgreSQL database that owns the
customer registry, tenant registry, database connection registry, tenant
lifecycle, module registry and per-tenant module entitlements.

## Implemented

| Area | Location |
|---|---|
| Migration 001 (customer, tenant, database_connection) | `erasyntech_control/sql/001_control_db_core.sql` |
| Migration 002 (module_registry, module_entitlement, module_activation_sync) | `erasyntech_control/sql/002_module_registry_and_entitlements.sql` |
| Migration 003 (corrected MOD-ID mappings, follow-up F-1) | `erasyntech_control/sql/003_correct_module_mapping_status.sql` |
| Migration 004 (tenant provisioning attempt ledger) | `erasyntech_control/sql/004_tenant_provisioning_attempts.sql` |
| Migration ledger + checksums | `erasyntech_control/migrations.py` |
| Control repositories (parameterised SQL, `last_verified_at` gate) | `erasyntech_control/repositories.py` |
| Tenant lifecycle state machine | `erasyntech_control/lifecycle.py` |
| Server-side tenant & platform-operator authorization | `erasyntech_control/resolution.py` |
| Bootstrap `file://` secret store (`SecretStore`, `FileSecretStore`) | `erasyntech_control/secrets.py` |
| Tenant database provisioning (`TenantProvisioningService`, `PostgresAdminAdapter`) | `erasyntech_control/provisioning.py` |
| Module registry reader | `erasyntech_control/modules.py` |
| Entitlements, activation mirror, fail-closed access evaluation | `erasyntech_control/entitlements.py` |
| Domain validation | `erasyntech_control/validation.py` |
| Integration tests | `tests/` |

## Deliberately not implemented

These depend on decisions that are still open and must not be assumed:

- **No application-server enforcement layer** — ADR-003 is Proposed.
- **No row-level security policies** — enforcement location is undecided; tenant
  isolation is enforced by `TenantResolver` / `EntitlementService` for now.
- **No subscription plans, pricing or tiers** — BRD §13 / SRS §9.3 not approved.
  There is no plan-to-entitlement derivation; every grant is explicit.
- **No Tryton schema, dependency graph, or activation ordering** — `OQ-007` and `GAP-001` are OPEN. Provisioned tenant databases are empty (`D-08`) and every seeded module keeps `activation_priority = 100`.
- **No HTTP endpoint or CLI wrapper for provisioning** — `D-05` restricts the initial interface to the library-based `TenantProvisioningService`.
- **No automatic secret deletion or attempt purge** — `D-09` Choice A1 retains `file://` secret files inert on cleanup; `D-10` retains failed attempt rows pending `OQ-015`.
- **No production secrets backend (`OQ-014`)** — `file://` (`FileSecretStore`) is bootstrap/development only; no encryption-at-rest, backup encryption, or secret-read auditing claims are made (`D-04`).
- **No plaintext credentials** — only `encrypted_password_ref` (external secret
  store reference) is stored; ADR-002 §5 / DR-013.

Schema notes:

- The conceptual design lists `tenant.db_connection_id` **and**
  `database_connection.tenant_id`. That is circular, so this implementation keeps
  only `database_connection.tenant_id UNIQUE` (one connection per tenant).
- `module_registry.tryton_module_name` stores the **primary** Tryton module only.
  The full 1:many mapping stays in `planning/module-planning/MOD-ID-TRYTON-MAPPING.md`
  and is not duplicated here.
- `module_entitlement.granted_by` stores the authenticated platform principal
  subject. Platform user accounts are not part of this slice, so no FK is used.

## Module registry status

Migration 002 seeds MOD-01..MOD-20 from the Task 4.1 catalog
(`COMMON-ERP-MODULE-CATALOG-AND-CLASSIFICATION.md` §6.1).

- **MOD-09 Payroll** is `status = 'blocked'`, `classification = 'unresolved'`
  and cannot be granted or activated.
- **Healthcare flag**: no MOD-01..MOD-20 entry is healthcare-specific. Per
  `MODULE-ACTIVATION-RULES-V2` Rule B-03 and `MOD-ID-TRYTON-MAPPING.md` §5.3,
  Healthcare industry capabilities are RESEARCH_ONLY and outside this catalog.
  `is_healthcare_research_only` and its enforcement remain in place for a future
  authorized Healthcare module. No flag is invented for existing modules.
- **Mapping correction (2026-12-04)**: Migration 002 originally seeded nine
  MOD-IDs (MOD-05, 07, 08, 10, 16, 17, 18, 19, 20) as
  `mapping_status = 'conflict'` because `MOD-ID-TRYTON-MAPPING.md` used a
  superseded capability set. Migration 003 forward-corrects those rows against
  the canonical Task 4.1 catalog and the corrected mapping document, without
  touching Migration 001/002:
  - MOD-05 → `product` (verified), MOD-10 → `account_asset` (verified),
    MOD-08 → `attendance` (inferred, documented only)
  - MOD-18 verified as base framework (no activatable module);
    MOD-07/16/19/20 inferred with no module name; MOD-17 unverified
  - `conflict` now means genuinely unresolved, so no MOD-01..MOD-20 row uses it
  - `module_id` values are unchanged, so existing entitlements and activation
    mirrors keep pointing at the same modules
  The migration is idempotent and fails closed: if any corrected row, the
  MOD-09 block or the healthcare flag invariant does not hold, it raises and
  rolls back with no partial data. See `MOD-ID-TRYTON-MAPPING.md` §10, F-1.

## Entitlement rules

`EntitlementService.evaluate()` allows access only when all of the following are
true, and denies otherwise:

1. The module is registered, `status = 'available'`, not `unresolved`, and not
   healthcare research-only.
2. The tenant is `active` and its customer is `active`.
3. An entitlement exists for `(tenant, module)` with `entitled = true`, and the
   current time is inside `[valid_from, valid_until)`.
4. An activation mirror row exists with `activation_state = 'active'`.

`EntitlementService.evaluate_for(principal, ...)` additionally requires the
tenant to be in the authenticated principal's grants; tenants outside the grant
set return `access_denied`, indistinguishable from a missing tenant.

## Local development

The virtual environment and all dependencies live on `D:`:

```powershell
cd D:\Erasyntech-ERP
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e "platform[dev]"
```

Configuration is environment-only (never committed):

| Variable | Purpose |
|---|---|
| `ERASYNTECH_CONTROL_DSN` | Control database connection string used by the application |
| `ERASYNTECH_TEST_PG_DSN` | Admin DSN used to create/drop disposable test databases (default: `host=localhost dbname=postgres user=postgres`) |
| `ERASYNTECH_TENANT_ADMIN_DSN` | Password-free admin DDL DSN for provisioning (`D-02`) |
| `ERASYNTECH_TENANT_ADMIN_PASSWORD_REF` | Secret-store reference for the provisioning admin role (`CFG-02`) |
| `ERASYNTECH_TENANT_DB_PREFIX` | Tenant database/role naming prefix (`erp_prod_` in production; `CFG-01`) |
| `ERASYNTECH_SECRET_FILE_DIR` | External absolute directory for `file://` secrets outside the repo (`CFG-03`) |
| `ERASYNTECH_TENANT_DB_HOST` | Tenant database connection host (`CFG-04`) |
| `ERASYNTECH_TENANT_DB_PORT` | Tenant database connection port (`CFG-04`) |
| `ERASYNTECH_TENANT_DB_SSL_MODE` | Tenant database SSL mode (`require`/`verify-full`/`verify-ca`/`disable`; `CFG-04`) |

## Run migrations

```python
from erasyntech_control import ControlDatabaseConfig, apply_migrations

with ControlDatabaseConfig.from_env().connect(autocommit=True) as connection:
    print(apply_migrations(connection))
```

## Run tests

Integration tests create a temporary database, apply the real migrations, and
drop the database afterwards. They are skipped when PostgreSQL is unavailable.

```powershell
cd D:\Erasyntech-ERP\platform
..\.venv\Scripts\python.exe -m pytest
```
