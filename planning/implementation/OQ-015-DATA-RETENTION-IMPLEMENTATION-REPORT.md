# OQ-015 — Data Retention Policy Implementation & Verification Report

**Date:** 2026-12-04  
**Decision:** `OQ-015` (Approved by Project Owner: 7-year audit retention, 90-day operational retention)  
**Status:** **`IMPLEMENTED & VERIFIED`** *(Automatic purge remains disabled; no production data modified)*

---

## 1. Record-Classification and Retention Mapping

Implemented in [`platform/erasyntech_control/retention.py`](file:///d:/Erasyntech-ERP/platform/erasyntech_control/retention.py) (`RETENTION_MATRIX`):

| Record Class | Scope / Examples | Retention | Immutable / Protected | Purge Allowed |
|---|---|---:|---|---|
| `PROVISIONING_ATTEMPT` | `tenant_provisioning_attempt` ledger (`D-10`) | **7 years** (`2555d`) | **Yes (`D-10`)** | **Never** |
| `INERT_SECRET_EVIDENCE` | Retained `file://` secret refs from failed attempts (`D-09 A1`) | **7 years** (`2555d`) | **Yes (`D-09 A1`)** | **Never** |
| `SECURITY_AUDIT_EVENT` | `erasyntech.bff.audit` auth, MFA, RBAC, tenant-switch events | **7 years** (`2555d`) | No | Guarded only |
| `TENANT_LIFECYCLE_HISTORY` | Tenant registration, activation, suspension, decommission | **7 years** (`2555d`) | No | Guarded only |
| `OPERATIONAL_RECORD` | Ephemeral BFF operational logs, expired sessions, rate-limiter buckets | **90 days** | No | Guarded only |

## 2. Safety Controls & Safeguards Verified (`test_retention_policy.py`)

- **Automatic Purge Disabled by Default**: `RetentionGovernanceService.automatic_purge_enabled = False`; `run_automatic_purge()` raises `RetentionPolicyError`.
- **D-10 & D-09 A1 Immutability**: `PROVISIONING_ATTEMPT` and `INERT_SECRET_EVIDENCE` are denied purge regardless of age or `backup_verified`.
- **Legal Holds**: `place_legal_hold` (global or per-tenant) blocks purge (`DENIED_LEGAL_HOLD`) even past retention thresholds.
- **Backup/Restore Prerequisite**: `backup_verified=False` blocks purge (`DENIED_BACKUP_UNVERIFIED`).
- **Operator Authorization**: Requires `PlatformOperatorPrincipal` with `PlatformPermission.MANAGE_RETENTION`; tenant principals and unprivileged operators are denied (`PlatformAccessDenied`).
- **Dry-Run & Audit Summary**: `execute_guarded_purge(..., dry_run=True)` evaluates eligibility without deleting and emits `PurgeAuditSummary`.

## 3. Unresolved Legal & Policy Questions Surfaced

- Jurisdictional statutory tax/accounting archive requirements depend on `OQ-019` (Launch Countries) and `OQ-020` (Data Residency).
- Cold-archive storage tiering (e.g., encrypted S3 Glacier vs hot PostgreSQL) and `OQ-017` backup/restore drill remain pending.
