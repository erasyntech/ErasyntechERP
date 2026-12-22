# TB-06 — Final Staging Readiness Package (Shared State & PgBouncer)

**Date:** 2026-12-05  
**Status:**
- **Local code complete:** YES (`SessionStoreProtocol`, `RateLimiterProtocol`, `MfaRecordStoreProtocol`, `sessions.save()` hooks, and fail-closed `production`/`staging` prohibition against in-memory stores in `create_bff_app` and `MfaService`)
- **Local tests passed:** YES (`bff/tests/test_tb06_multiworker_shared_state.py` — 2 simulated BFF workers sharing state + fail-closed prod/staging in-memory guard)
- **Linux staging prepared:** YES (`deploy/staging/pgbouncer.ini`, `deploy/staging/run_tb06_staging.sh`)
- **Linux staging validated:** **NO — OPEN / BLOCKED** (`WSL: E_ACCESSDENIED`, `Docker: unavailable`, `PgBouncer: not installed`)
- **Production readiness approved:** **NO**

---

## 1. Process-Local State Inventory & Shared-State Abstractions

| Component | Default Single-Process Class | Shared-State Abstraction | Multi-Worker Risk if Unbacked |
|---|---|---|---|
| HTTP Sessions | `ServerSessionStore` (`bff/erasyntech_bff/security.py`) | `SessionStoreProtocol` (`create`, `get`, `save`, `revoke`, `revoke_subject`) | Worker 2 rejects sessions/MFA/tenant switches created on Worker 1 |
| MFA Enrollment & Replay State | `InMemoryMfaRecordStore` (`bff/erasyntech_bff/mfa.py`) | `MfaRecordStoreProtocol` (`get`, `put`, `delete`) | TOTP replay protection (`last_used_step`), recovery-code consumption, and `mfa_reset` diverge across workers |
| Login & MFA Rate Limiters | `SlidingWindowRateLimiter` (`bff/erasyntech_bff/security.py`) | `RateLimiterProtocol` (`allow`) | Per-worker counters multiply effective brute-force allowance by `N` workers |

`create_bff_app(...)` in `bff/erasyntech_bff/app.py` accepts `session_store`, `rate_limiter`, and `mfa_rate_limiter`, and persists mutations via `sessions.save(...)` on MFA confirmation/verification/recovery, company switch, and tenant switch.

---

## 2. PgBouncer Requirements (`deploy/staging/pgbouncer.ini`)

- **`pool_mode = session` (MANDATORY):** Transaction pooling breaks Tryton 8.0 session state and `TenantProvisioningService` session-level `pg_advisory_lock()`.
- **Auth:** `auth_type = scram-sha-256` with `/etc/pgbouncer/userlist.txt` (never committed to Git).
- **Pool Sizing:** `max_client_conn = 300`, `default_pool_size = 10`, `max_db_connections = 80`, `max_user_connections = 80` (within PostgreSQL `max_connections >= 100`).
- **Session Hygiene:** `server_reset_query = DISCARD ALL`.

---

## 3. Linux Staging Execution Runbook (Do NOT Execute Without Explicit Authorization)

1. Provision disposable Linux staging host with PostgreSQL 18.6, PgBouncer, and `.venv-tryton`.
2. Configure `/etc/pgbouncer/userlist.txt` with SCRAM-SHA-256 verifiers.
3. Run `bash deploy/staging/run_tb06_staging.sh` (verifies `max_connections`, starts PgBouncer `pool_mode=session`, runs `test_phase6_multitenant_platform.py`, executes `scripts/tb06_multiworker_benchmark.py` with 4 workers / 1–200 concurrent users, and captures `SHOW POOLS; SHOW STATS;`).
4. **Rollback:** Stop staging `pgbouncer` (`pkill pgbouncer` / `systemctl stop pgbouncer`) and drop disposable test databases.

---

## 4. Evidence Collection Template

- Staging Host / OS / PostgreSQL / PgBouncer Versions: `____________________`
- `SHOW CONFIG;` (`pool_mode = session`) Output Attached?: `____________________`
- Multi-Worker Shared Session/MFA/Rate-Limit Backend Used: `____________________`
- 4-Worker Benchmark (1–200 Concurrent Users) Error Rate & p95 Latency: `____________________`
- Operator & Date: `____________________`
