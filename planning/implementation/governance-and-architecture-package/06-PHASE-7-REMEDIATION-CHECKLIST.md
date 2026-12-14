# Document 06 — Phase 7 Remediation Checklist

**Date:** 2026-12-05  
**Rule:** Do **not** execute `deploy/staging/run_tb06_staging.sh` or any staging/production script during design/audit tasks. Execution occurs only in an authorized Linux staging environment.

---

## Phase 7 Closure & Pre-Phase-8 Checklist

| # | Item | Exact Acceptance Criteria | Required Evidence Artifact |
|---|---|---|---|
| 1 | **`TB-06` Linux Staging PgBouncer & Shared Session Store** | 4-worker BFF+Tryton passes load test through PgBouncer (`pool_mode = session`, port `6432`) with `0.0%` errors, `<= 85` PG conns; `ServerSessionStore` replaced by shared Redis/PostgreSQL store (or sticky sessions certified) | Linux staging execution log of `run_tb06_staging.sh`, `SHOW POOLS; SHOW STATS;` output, shared session store test results |
| 2 | **`TB-02` `ir.queue` Tenant/Access Context** | Backend wrapper serializes `caller`, `tenant_id`, and `company_id` into queued jobs and re-applies `_check_access` at execution | Wrapper module + automated negative privilege-escalation test |
| 3 | **`TB-03` Dedicated-Tier Custom Module Placement** | Automated placement guard prevents custom Python modules from loading in shared `trytond` workers; routes custom-code tenants to Dedicated tier | Placement/routing policy test + `ADR-003` / `OQ-021` alignment |
| 4 | **`OQ-017` Linux Staging PITR Drill** | External Linux staging PITR drill restores tenant DBs within `RPO <= 15m` and `RTO <= 2h` | Execution log of `deploy/staging/run_pitr_drill.sh` with measured RTO/RPO |
| 5 | **`OQ-019` Bangladesh Statutory & Legal Review** | Qualified Bangladesh CA/legal sign-off on Mushak 6.3/9.1, VDS/TDS, BAS/BFRS, and PDPA 2026 DSAR/DPO controls | Signed compliance/legal review record |
| 6 | **`OQ-020` Cross-Border Legal & Staging DR Drill** | PDPA 2026 cross-border transfer checklist signed off; `ap-southeast-1` -> `ap-south-1` DR restore drill verified in staging | Signed `OQ-020-DATA-RESIDENCY-LEGAL-CHECKLIST.md` + DR drill log |
| 7 | **`OQ-021` Decision Status** | Formal Project Owner sign-off on Dedicated-tier criteria (`Option A`) | Signed governance decision record |
| 8 | **Frontend `/admin` Security Gap** | `/admin` enforces route-level `authenticated` + admin role/permission check, failing closed to `403` / redirect | Updated `/admin` page + automated Vitest unauthorized-access test |
| 9 | **Frontend MFA Integration (`OQ-013`)** | `LoginForm` + `bff-client.ts` support TOTP MFA verification & recovery codes against `/api/v1/auth/mfa/*` | Updated `LoginForm.tsx` / `bff-client.ts` + Vitest MFA flow tests |
| 10 | **Blocked Module Catalog Cleanup** | `MOD-09` Payroll and `Healthcare` removed from active frontend launch/marketplace/industry catalogs | Updated `demo-data.ts` + Vitest catalog exclusion test |
