# Erasyntech ERP — Central Control Database (`platform/`)

Foundation of the SaaS control database described by **ADR-002** (Accepted):
database per customer, with one central PostgreSQL database that owns the
customer registry, tenant registry, database connection registry and tenant
lifecycle.

## Implemented in this slice

| Area | Location |
|---|---|
| Schema migration 001 (customer, tenant, database_connection) | `erasyntech_control/sql/001_control_db_core.sql` |
| Migration ledger + checksums | `erasyntech_control/migrations.py` |
| Repositories (parameterised SQL) | `erasyntech_control/repositories.py` |
| Tenant lifecycle state machine | `erasyntech_control/lifecycle.py` |
| Server-side tenant authorization | `erasyntech_control/resolution.py` |
| Domain validation | `erasyntech_control/validation.py` |
| Integration tests | `tests/` |

## Deliberately not implemented

These depend on decisions that are still open and must not be assumed:

- **No application-server enforcement layer** — ADR-003 is Proposed.
- **No row-level security policies** — enforcement location is undecided; tenant
  isolation is enforced by `TenantResolver` for now.
- **No subscription plans, pricing or tiers** — BRD §13 / SRS §9.3 not approved.
- **No module registry or entitlements** — next slice.
- **No plaintext credentials** — only `encrypted_password_ref` (external secret
  store reference) is stored; ADR-002 §5 / DR-013.

Schema note: the conceptual design lists `tenant.db_connection_id` **and**
`database_connection.tenant_id`. That is circular, so this implementation keeps
only `database_connection.tenant_id UNIQUE` (one connection per tenant, which is
what the conceptual model requires).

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
