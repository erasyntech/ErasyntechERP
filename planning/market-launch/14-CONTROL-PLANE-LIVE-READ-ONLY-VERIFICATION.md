# Live Control Plane Read-Only Database Verification

**Date:** 2026-12-14  
**Branch:** `chore/phase7-ci-baseline` | **HEAD:** `3eaa05b`  
**Mode:** Live Read-Only Verification (Stopped at Pre-Check — Credentials Unavailable)

---

## 1. Access & Database Identification Status
- **`ERASYNTECH_CONTROL_DSN`**: **NOT SET** in WSL `Ubuntu-ERP` execution environment (`ERROR: ERASYNTECH_CONTROL_DSN not set`).
- **Control Plane DB Identity**: **NOT VERIFIED** (credentials unavailable).
- **Target Operational / Supabase DB Identity**: **NOT VERIFIED** (credentials unavailable).
- **Workarounds**: None attempted, per strict security rules.

## 2. Verification Matrix

| Item | Status | Evidence / Reason |
|---|---|---|
| **Control Plane DB Access** | **BLOCKED** | `ERASYNTECH_CONTROL_DSN` not set in environment |
| **Tenant Mapping (`ae72cf4b-9aa1-413d-a549-46dbba6945`, `98` vs `1`)** | **NOT VERIFIED** | Control Plane DB credentials unavailable |
| **Target `company.company` Records** | **NOT VERIFIED** | Target operational DB credentials unavailable |
| **MOD-04 Entitlement (`00000000-0000-4000-8000-000000000004`)** | **NOT VERIFIED** | Control Plane DB credentials unavailable |

## 3. Runtime Consumer References
- Tenant/company resolution: `platform/erasyntech_control/resolution.py`
- Entitlements & permissions: `platform/erasyntech_control/entitlements.py`, `bff/erasyntech_bff/platform_permissions.py`

## 4. Remaining Prerequisites
1. Provide authorized `ERASYNTECH_CONTROL_DSN` (and target DB DSN) in the execution environment.
2. Re-run read-only verification (`BEGIN READ ONLY` / `SELECT` / `ROLLBACK`) before any backup or data correction.

## 5. Confirmation
- **Read-only**: Zero database connections, zero SQL writes, zero `pg_dump` runs, and zero source/config/Git modifications were performed. `HEAD` remains `3eaa05b` and all 267 pre-existing changes remain untouched.
