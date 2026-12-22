# Erasyntech ERP — Tryton 8.0 Development Environment

**Document Status:** Active Local Development Setup (Phase 2)  
**Date:** 2026-12-04

---

## 1. Isolated Environment & Database Boundaries

| Boundary | Location / Identity | Purpose | Isolation Rule |
|---|---|---|---|
| **Control Plane Python Env** | `D:\Erasyntech-ERP\.venv` | `erasyntech-control` + `pytest` (`143` tests) | Preserved untouched; no `trytond` installed here |
| **Tryton 8.0 LTS Python Env** | `D:\Erasyntech-ERP\.venv-tryton` | `trytond==8.0.15`, `proteus==8.0.0`, `trytond_*` `8.0.*` | Isolated Python 3.11.9 venv on `D:` |
| **Control / Test Databases** | `erasyntech_control_test_*` | Milestones A–C control-plane tests | Separate from Tryton DB |
| **Tryton Dev Role** | `erasyntech_tryton_dev` | `NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT` | Least-privilege role; owns only `erp_dev_tryton_core` |
| **Tryton Dev Database** | `erp_dev_tryton_core` (PostgreSQL `18.6`) | Core Tryton 8.0 runtime (`ir`, `res`, `country`, `currency`, `party`, `company`) | Untracked credentials in `tryton-dev/trytond.conf` (gitignored) |

---

## 2. Architecture Enforcement (`ADR-003`)

- **Strategic Target:** Hybrid (`Topology Option C`).
- **MVP Standard Tenants:** Shared WSGI `trytond` pool behind reverse proxy (`Topology Option A`), strictly prohibiting untrusted per-tenant custom Python modules.
- **Dedicated Tier:** Required for tenants with custom Python modules (`GAP-005`) or stronger process isolation.
- **Tenant Isolation Boundary:** Enforced at the PostgreSQL database level (`ADR-002`) + server-side `TenantResolver`. Tryton `company.company` is strictly intra-tenant multi-entity modeling, never tenant isolation.
