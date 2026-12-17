# Production Readiness Remaining Blockers

**Date:** 2026-12-04  
**Phase 8 Status:** **BLOCKED PENDING ITEMS BELOW**

---

## 1. Technical Blockers

1. **`TB-06` (`OPEN`) — Live PgBouncer & Multi-Worker Session Store**:
   - 4-worker BFF+Tryton benchmark passed up to 200 users (`0.0%` errors, `105.65 RPS`, `p95=2253.07 ms`), consuming `72` PG connections.
   - Windows host probe confirmed no Linux staging environment is available (`wsl -l -q` → `Wsl/E_ACCESSDENIED`; `docker info` → daemon not running; `pgbouncer` absent).
   - Execute [`deploy/staging/run_tb06_staging.sh`](file:///d:/Erasyntech-ERP/deploy/staging/run_tb06_staging.sh) with [`deploy/staging/pgbouncer.ini`](file:///d:/Erasyntech-ERP/deploy/staging/pgbouncer.ini) (`pool_mode = session`) on Linux staging, and configure sticky sessions or a shared Redis/PostgreSQL session store for multi-worker BFF.
2. **`TB-04` (`OPEN` / `OQ-014`) — Production SecretStore**:
   - Replace bootstrap `FileSecretStore` with approved `SecretStore` adapter (`secretsmanager://` or `vault://`).
3. **`TB-02` & `TB-03` (`OPEN` Architectural Controls)**:
   - `ir.queue` background-worker context wrapper (`TB-02`) and dedicated-tier routing for custom Python modules (`TB-03` / `ADR-003`).

## 2. Governance Blockers (`AWAITING PROJECT OWNER DECISION`)

- `OQ-013` (Auth & MFA), `OQ-014` (SecretStore), `OQ-015` (Retention), `OQ-017` (DR RPO/RTO & restore drill), `OQ-018` (Localization), `OQ-019` (Launch countries), `OQ-020` (Hosting/residency), `OQ-021` (Enterprise tier criteria).

## 3. Excluded Scope (`BLOCKED`)

- `MOD-09` Payroll (`BLOCKED`) and Healthcare (`RESEARCH_ONLY / BLOCKED`).
