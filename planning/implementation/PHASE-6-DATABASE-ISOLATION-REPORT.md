# Phase 6 — Database Isolation Report

**Date:** 2026-12-04  
**Architecture Decision:** Database per Customer (`D-02`, `ADR-003`)  
**Verification Tests:** `test_01_*`, `test_02_*`, `test_03_*` in `bff/tests/test_phase6_multitenant_platform.py`

---

## 1. PostgreSQL-Level Isolation

- Tenant A (`alpha-mfg`) and Tenant B (`beta-trade`) were provisioned into separate PostgreSQL `18.6` databases with distinct least-privilege login roles and `PUBLIC` revoked.
- Direct connection attempts from Tenant A's role to Tenant B's database (and vice versa) failed with `psycopg.OperationalError`.

## 2. Application & BFF-Level Isolation

- Tenant A admin created a unique `party.party` record via `POST /api/v1/organization/parties`; Tenant B admin created a distinct `party.party` record.
- `GET /api/v1/organization/parties` confirmed zero cross-tenant visibility in either direction.
- Tenant spoofing (`admin-a@alpha.example` attempting `POST /api/v1/context/tenant` with Tenant B's UUID) was rejected with HTTP `403`.
- An authorized multi-tenant principal (`multi-ops@group.example`) successfully switched `Tenant A -> Tenant B` via `POST /api/v1/context/tenant`, immediately resolving Tenant B's isolated Tryton pool.

## 3. Concurrent Request Isolation

- Under `ThreadPoolExecutor(max_workers=8)` executing 20 interleaved `GET /api/v1/organization/parties` requests across Tenant A and Tenant B sessions against the live FastAPI BFF and `TrytonAdapter`, 100% of responses returned only their respective tenant's records with zero `Pool(db_name)` or session leakage.
