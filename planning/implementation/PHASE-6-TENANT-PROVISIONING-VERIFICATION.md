# Phase 6 — Tenant Provisioning Verification

**Date:** 2026-12-04  
**Module:** `platform/erasyntech_control/provisioning.py`, `secrets.py`  
**Verification Tests:** `phase6_env` fixture + `test_01_*` + `test_07_*` in `bff/tests/test_phase6_multitenant_platform.py`

---

## 1. Real PostgreSQL 18.6 Provisioning Evidence

Two independent tenants (`alpha-mfg` and `beta-trade`) were provisioned on PostgreSQL `18.6` using a non-superuser role (`CREATEDB` + `CREATEROLE`, `D-02`):
- Each tenant received its own PostgreSQL role (`nosuperuser nocreatedb nocreaterole noreplication nobypassrls`) and database (`UTF8`, `template0`, `PUBLIC` revoked).
- Each tenant's generated DB password was stored in `FileSecretStore` outside the Git repository (`D-04`, `CFG-03`).
- `PostgresAdminAdapter.verify_tenant_connection` verified identity, non-privileged role flags, and temp-table probe, updating `last_verified_at`.
- Each provisioned least-privilege tenant role initialized Tryton `8.0.15` (`ir`, `res`, `country`, `currency`, `party`, `company`) inside its own tenant database.

## 2. Provisioning Safety & Governance Controls (`D-02`–`D-10`)

| Control | Verification | Result |
|---|---|---|
| `D-05` No HTTP/CLI provisioning endpoints | Inspected `app.routes` in BFF FastAPI app; zero provisioning routes | `PASS` |
| `D-03` >63-byte derived identifier rejection | Provisioning with `db_prefix="erasyntech_longpfx_"` + 48-char `tenant_code` raised `ValidationError` | `PASS` |
| PostgreSQL advisory lock concurrency guard | Holding `pg_advisory_lock` caused concurrent `provision()` to raise `ProvisioningConflictError` | `PASS` |
| `D-10` Append-only `tenant_provisioning_attempt` | Failed attempt recorded `state='failed'`, `cleanup_status='succeeded'`; retry appended a second row (`COMPLETED`) without overwriting attempt 1 | `PASS` |
| `D-09` Cleanup without `FORCE` & completed guard | `cleanup()` on completed attempt raised `ProvisioningCleanupError` | `PASS` |
| `D-09 A1` Inert secret retention | Secret file from failed attempt remained retrievable via `FileSecretStore` after cleanup | `PASS` |
| Secret redaction | `repr(ProvisioningConfig)` and `repr(DatabaseConnection)` never expose plaintext credentials | `PASS` |
