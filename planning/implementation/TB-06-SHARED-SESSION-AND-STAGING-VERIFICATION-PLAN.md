# TB-06 — Shared Session Store & Linux Staging PgBouncer Plan

**Date:** 2026-12-05  
**Status:** **`OPEN — BLOCKED BY EXTERNAL STAGING VALIDATION`**

---

## 1. Environment Probe (2026-12-05)
- `wsl -l -q` → `Wsl/E_ACCESSDENIED` (`WSL:-1`)
- `docker info` → Docker Engine unavailable (`DOCKER:1`)
- `pgbouncer` → Not installed (`PGB:False`)
- Therefore, `deploy/staging/run_tb06_staging.sh` was **not** executed and `TB-06` remains **`OPEN`**.

## 2. Multi-Worker Session Store Findings
- `ServerSessionStore` in `bff/erasyntech_bff/security.py` stores `SessionRecord` objects in a per-process dictionary (`self._sessions`).
- In a 4-worker Uvicorn/Gunicorn deployment without sticky sessions, a login on Worker 1 fails with `401` on Worker 2, and `logout()` / `mfa_reset()` revocations only clear the handling worker's dictionary.
- **Required Remediation**: Implement a shared PostgreSQL-backed (in `erasyntech_control`) or Redis-backed `SessionStore` before multi-worker round-robin load balancing, OR enforce reverse-proxy sticky sessions with documented session-loss behavior on worker restart.

## 3. Linux Staging Verification Procedure (When Authorized & Provisioned)
1. Provision a non-production Linux staging host with PostgreSQL `18.6` (`max_connections >= 100`) and `pgbouncer` (`deploy/staging/pgbouncer.ini`, `pool_mode = session`, port `6432`).
2. Populate `/etc/pgbouncer/userlist.txt` with SCRAM-SHA-256 verifiers for staging roles.
3. Execute `deploy/staging/run_tb06_staging.sh` and record worker count, RPS, p95 latency, error rate, `SHOW POOLS; SHOW STATS;`, and cross-worker login/logout/tenant-isolation verification.
