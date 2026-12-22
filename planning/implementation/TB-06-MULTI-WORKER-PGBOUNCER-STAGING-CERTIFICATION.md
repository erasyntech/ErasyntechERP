# TB-06 — Multi-Worker WSGI + PgBouncer Staging Certification

**Date:** 2026-12-04  
**Gate:** `TB-06`  
**Status:** **`OPEN`** *(4-worker multi-process BFF+Tryton benchmark & connection budget verified; live PgBouncer daemon certification deferred to Linux staging because `pgbouncer` is absent on this Windows host)*

---

## 1. Architecture & Configuration Findings

1. **PgBouncer Pool Mode (`deploy/staging/pgbouncer.ini`)**:
   - **`pool_mode = session` is mandatory**. `transaction` pooling breaks Tryton 8.0 session-level state and `TenantProvisioningService` session-level advisory locks (`pg_advisory_lock`).
   - Created [`deploy/staging/pgbouncer.ini`](file:///d:/Erasyntech-ERP/deploy/staging/pgbouncer.ini) (`max_client_conn = 300`, `default_pool_size = 10`, `max_db_connections = 80`, `erasyntech_control` `pool_size = 25`).
2. **Multi-Worker BFF Session Store Constraint**:
   - `ServerSessionStore` in `bff/erasyntech_bff/security.py` is currently an **in-memory per-process dictionary**. Multi-worker BFF deployments require **sticky session routing** at the reverse proxy OR a shared PostgreSQL/Redis session store before stateless round-robin load balancing.

## 2. Documented Connection Budget (4 Workers + PgBouncer)

| Pool / Consumer | Max Connections | Notes |
|---|---:|---|
| Control DB (`erasyntech_control`) via PgBouncer | 25 | Shared across 4 BFF workers (`min=2, max=10` per worker) |
| Tenant DBs (via PgBouncer `default_pool_size=10`, cap `max_db_connections=80`) | 50 | Active tenant Tryton worker connections |
| Admin / Provisioning / Monitoring | 5 | `TenantProvisioningService` + `pg_stat_activity` |
| PostgreSQL Reserved (`superuser_reserved_connections`) | 5 | Safety reserve |
| **Total PostgreSQL Budget** | **85** | Fits safely within PostgreSQL default `max_connections = 100` (15 headroom) |

## 3. Empirical 4-Worker Benchmark vs Phase 7 Single-Worker Baseline

Script: [`scripts/tb06_multiworker_benchmark.py`](file:///d:/Erasyntech-ERP/scripts/tb06_multiworker_benchmark.py) (4 independent Uvicorn/FastAPI/Tryton OS processes, PostgreSQL `18.6`):

| Concurrency | 1-Worker RPS | 4-Worker RPS | 1-Worker p95 (ms) | 4-Worker p95 (ms) | 4-Worker Avg (ms) | 4-Worker Errors | 4-Worker PG Conns |
|---:|---:|---:|---:|---:|---:|---:|---:|
| **1** | 24.58 | **65.49** | 309.48 | **59.54** | 15.26 | 0 | 16 |
| **10** | 61.30 | **143.00** | 402.03 | **133.15** | 58.28 | 0 | 19 |
| **25** | 67.04 | **158.19** | 604.08 | **266.62** | 133.61 | 0 | 25 |
| **50** | 60.64 | **125.69** | 1191.02 | **675.73** | 314.94 | 0 | 36 |
| **100** | 43.27 | **107.94** | 4473.46 | **1547.78** | 698.15 | 0 | 51 |
| **200** | 79.36 | **105.65** | 2733.20 | **2253.07** | 1369.28 | 0 | 72 |

## 4. Linux Staging Availability & Reproducible Procedure

- **Host Probe (2026-12-04):**
  - `wsl -l -q` → `Wsl/E_ACCESSDENIED` (`WSL_RC=-1`)
  - `docker info` → Docker Engine pipe unavailable (`DOCKER_RC=1`)
  - `pgbouncer` → Not installed natively on Windows host.
- **Reproducible Staging Runbook:** [`deploy/staging/run_tb06_staging.sh`](file:///d:/Erasyntech-ERP/deploy/staging/run_tb06_staging.sh) + [`deploy/staging/pgbouncer.ini`](file:///d:/Erasyntech-ERP/deploy/staging/pgbouncer.ini) (`pool_mode = session`).

## 5. Remaining Action to Close `TB-06`

1. Execute [`deploy/staging/run_tb06_staging.sh`](file:///d:/Erasyntech-ERP/deploy/staging/run_tb06_staging.sh) on a Linux staging host with PostgreSQL `18.6` and `pgbouncer` (`pool_mode = session`) on port `6432`.
2. Verify `SHOW POOLS; SHOW STATS;` and 4-worker BFF+Tryton multi-tenant isolation through port `6432`.
3. Decide between reverse-proxy sticky sessions or shared Redis/PostgreSQL session storage for multi-worker BFF horizontal scaling.
