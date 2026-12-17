# Phase 7 — Database Integrity Report

**Date:** 2026-12-04  
**Database:** PostgreSQL `18.6` (`PG-COMPAT` minimum supported baseline)  
**Test Suites:** `platform/tests/` (`143 passed`), `bff/tests/test_phase6_multitenant_platform.py`

---

## 1. Migration & Schema Integrity

- Controlled SQL migrations (`001_control_db_core.sql` through `004_tenant_provisioning_attempts.sql`) apply deterministically via `apply_migrations(conn)` across fresh disposable databases in `platform/tests` and `bff/tests`.
- Unique constraints, foreign keys, `tenant_status_valid` lifecycle constraints, `MOD-09` blocked status, and `tenant_provisioning_attempt` append-only immutability triggers (`D-10`) are enforced at the PostgreSQL layer.

## 2. Database Security & Isolation

- Provisioned tenant roles (`nosuperuser nocreatedb nocreaterole noreplication nobypassrls`) own only their dedicated UTF-8 database (`PUBLIC` revoked).
- All SQL in `erasyntech_control` uses `psycopg` parameterized queries and `psycopg.sql.Identifier` / `sql.Literal` for DDL.
- Existing `erp_dev_tryton_core` and production-like data were never destructively modified; all migration and provisioning tests ran against disposable databases cleaned up in fixture teardown.
