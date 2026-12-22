# Phase 7 — Performance and Load Test Report

**Date:** 2026-12-04  
**Benchmark Script:** [`scripts/phase7_load_benchmark.py`](file:///d:/Erasyntech-ERP/scripts/phase7_load_benchmark.py)  
**Target Stack:** Single-process Uvicorn + FastAPI BFF + `PostgresControlPlaneBackend` (`ConnectionPool` min=4, max=30) + Tryton `8.0.15` (`erp_dev_tryton_core`) + PostgreSQL `18.6` (Windows 11 dev host)

---

## 1. Measured Empirical Results (1 to 200 Concurrent Users)

Workload: Mixed `GET` requests across `/api/v1/dashboard/summary`, `/api/v1/organization/parties`, `/api/v1/products`, `/api/v1/sales/orders`, `/api/v1/purchases/orders`, `/api/v1/accounting/invoices`, `/api/v1/inventory/locations`, and `/api/v1/auth/me`.

| Concurrency | Total Reqs | Errors | Timeouts | Error Rate | Elapsed (s) | RPS | Avg (ms) | p50 (ms) | p95 (ms) | p99 (ms) | PG Conns |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **1** | 10 | 0 | 0 | `0.0%` | 0.407 | 24.58 | 40.67 | 9.45 | 309.48 | 309.48 | 6 |
| **10** | 50 | 0 | 0 | `0.0%` | 0.816 | 61.30 | 146.09 | 78.18 | 402.03 | 450.65 | 8 |
| **25** | 100 | 0 | 0 | `0.0%` | 1.492 | 67.04 | 317.78 | 260.92 | 604.08 | 710.19 | 11 |
| **50** | 150 | 0 | 0 | `0.0%` | 2.474 | 60.64 | 650.27 | 677.82 | 1191.02 | 1467.75 | 17 |
| **100** | 300 | 0 | 0 | `0.0%` | 6.934 | 43.27 | 1833.12 | 1557.08 | 4473.46 | 5140.62 | 28 |
| **200** | 400 | 0 | 0 | `0.0%` | 5.040 | 79.36 | 2287.91 | 2265.92 | 2733.20 | 2815.06 | 51 |

## 2. Optimization Implemented & Capacity Assessment

- **Implemented**: Replaced per-request `psycopg.connect()` in `PostgresControlPlaneBackend` with `psycopg_pool.ConnectionPool` (`min_size=2, max_size=20` default; `4..30` in benchmark) without caching tenant authorization or entitlement decisions.
- **Assessment**: The platform handled **200 concurrent users with 0.0% error rate and 0 timeouts** (`79.36 RPS`). However, single-process dev p95 latency (`2,733.20 ms` at 200 users) demonstrates that **multi-worker WSGI + PgBouncer** (per `ADR-003` and `TB-06`) must be benchmarked in a Linux staging environment before production SLA sign-off.
