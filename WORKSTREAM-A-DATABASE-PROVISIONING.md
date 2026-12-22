# Workstream A — Database Provisioning and Tenant Isolation

## Status: BLOCKED — AWAITING AUTHORIZATION

### 1. Executive Summary
The 24 database-provisioning tests remain not-run. The D7 disposable-fixture template exists in the repository (`tryton_integration/trytond.conf.template`) but execution requires a disposable DB server authority (GATE-5) that has not been granted. No disposable DB was created by this task, and no PostgreSQL operations were performed.

### 2. Existing Inventory (from prior reports)
Per `PHASE-7-REMAINING-TECHNICAL-AND-EXTERNAL-READINESS-ACTION-PLAN.md` §4:

| # | Test ID | Status |
|---|---|---|
| 1-4 | `test_phase3_core_erp.py` cycle-free, fails_closed, entitlement_gate | EXECUTED (green, Phase-3 gate subset) |
| 5-24 | 20 tests across phase3, phase4, OQ-018, OQ-019, phase6 multitenant | NOT RUN — needs disposable fixture |

Total: 24 enumerated (4 executed + 20 not-run).

### 3. D7 Disposable-Environment Design (read-only review)
Per §4.2 of the action plan:
- **Server**: PostgreSQL 18.6 with `max_connections` ≥100 (only for TB-06, not these per-file tests)
- **Naming**: Every DB named `erasyntech_d7_<6-hex-random>[_<purpose>]` (e.g., `..._core`, `..._ctrl`)
- **Never**: `erp_dev_tryton_core` or any pre-existing/shared DB
- **Conf handling**: Render `tryton-dev/trytond.conf` from `tryton_integration/trytond.conf.template` with per-run role/password/host/port/data-path
- **Roles**: Least-privilege per run: generated `erasyntech_d7_<rand>` login role (NOSUPERUSER/NOCREATEDB/NOCREATEROLE)
- **Schema/migration state**: Control DB: apply_migrations 001–004 asserted by platform conftest
- **Cleanup**: Mandatory verification before any DROP — pattern match + manifest-listed names only

### 4. Autonomous Authorized Work (within existing authorization)
I may:
- Inspect the D7 template: `tryton_integration/trytond.conf.template` (placeholders only, no secrets)
- Review the 24-test enumeration from AST analysis of current files
- Document the fixture design (already written in the action plan)
- Prepare a test execution runbook (documentation only)
- Document expected results and failure conditions

I may NOT:
- Create real tenant databases
- Create PostgreSQL roles
- Run the 24 gated database tests
- Execute migrations
- Modify production-like databases
- Delete databases or tenant records

### 5. Blocked Work Package (documentation only)
Prepare complete DB test authorization package containing:
- **Test inventory**: 24 tests (4 already-executed + 20 not-run)
- **Disposable fixture architecture**: As described in action plan §4.2
- **Isolation guarantees**: Per-tenant DB naming discipline, RLS as secondary boundary, never `erp_dev_tryton_core`
- **Unique database and role naming**: `erasyntech_d7_<6-hex-random>[_<purpose>]` pattern
- **Cleanup procedure**: Mandatory pattern verification + manifest-listed names only; never force-drop by pattern alone
- **Failure cleanup strategy**: Preserve failing DBs for inspection, report — never force-drop
- **Required permissions**: PostgreSQL superuser for `trytond-admin --all` + `-u` activation; separate role for per-run DBs
- **Expected resource consumption**: Disposable DB spin-up ~2-5 min per test; teardown ~30 sec
- **Test commands**: `pytest test_phase3_core_erp.py -k "dependency_dag or fails_closed or entitlement"` etc.
- **Evidence collection**: JUnit XML per cluster; verbatim command logs; fixture provisioning log (DB names, role names — never passwords); `trytond-admin` exit codes
- **Pass/fail criteria**: 20/20 not-run tests pass (4 gate tests re-confirmed); 0 skipped in proteus tier; cleanup verification shows zero residual `erasyntech_d7_%` DBs/roles; shared DBs untouched

### 6. Authorization Gate
**BLOCKED** — GATE-5: DB-provisioning authorization requiring explicit authority to create/drop disposable databases+roles on a named server with naming discipline `erasyntech_d7_<6-hex-random>`.

**Not authorized in this task.** No PostgreSQL operations were performed. No disposable DBs created. No roles created.

### 7. Residual Risk (if unblocked)
- Cross-tenant data exposure if RLS misconfigured
- Shared-dev-DB misuse if shortcuts taken
- Incomplete cleanup leaving orphaned DBs
- These are design-time risks; mitigation documented in the fixture design

### 7. Status Summary
**Workstream A**: BLOCKED — 20 of 24 DB-provisioning tests not-run. D7 fixture design prepared but execution authorization (GATE-5) not granted. No PostgreSQL operations performed. No tenant databases created. Report only.

---
*End of WORKSTREAM-A-DATABASE-PROVISIONING.md*