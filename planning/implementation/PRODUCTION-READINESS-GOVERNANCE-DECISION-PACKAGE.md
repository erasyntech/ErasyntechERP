# Production Readiness Governance Decision Package

**Date:** 2026-12-04  
**Status:** **`AWAITING PROJECT OWNER DECISION`**  
**Scope:** Formal decision options and recommendations for `OQ-013`, `OQ-014 / TB-04`, `OQ-015`, `OQ-017`, `OQ-018`, `OQ-019`, `OQ-020`, `OQ-021`.

> [!IMPORTANT]
> No option below has been silently approved. All 8 OQs remain `PROPOSED` until explicit Project Owner sign-off.

---

## OQ-013 — Authentication and MFA Policy *(APPROVED — Option A Implemented 2026-12-04)*
1. **Status:** **`APPROVED & IMPLEMENTED`** (Option A: Admin/Operator TOTP MFA via `bff/erasyntech_bff/mfa.py` + `app.py`, verified by `test_oq013_totp_mfa.py`).
2. **Note:** `OQ-014` production `SecretStore` remains unapproved (`FileSecretStore` used for dev/bootstrap only).

## OQ-014 / TB-04 — Production SecretStore *(APPROVED — Option A Implemented 2026-12-04)*
1. **Status:** **`APPROVED & IMPLEMENTED`** (Option A: `AwsSecretsManagerStore` with `secretsmanager://` in `platform/erasyntech_control/secrets.py`; verified via `botocore.stub.Stubber` in `test_aws_secrets_manager.py` and `test_oq013_totp_mfa.py`; no live AWS resources created).
2. **Unresolved Production Values:** AWS Account/Region (`OQ-020`), IAM Role, KMS Key, rotation interval, VPC endpoint, and billing alerts remain pending Phase 8 infrastructure authorization.

## OQ-015 — Audit and Provisioning Retention & Purge Policy *(APPROVED & IMPLEMENTED 2026-12-04)*
1. **Status:** **`APPROVED & IMPLEMENTED`** (7-year / 2555-day audit retention; 90-day operational retention in `platform/erasyntech_control/retention.py`; `D-10` and `D-09 A1` preserved as immutable; automatic purge disabled by default; verified by `test_retention_policy.py`).

## OQ-017 — Disaster Recovery & Numeric RPO/RTO *(APPROVED & LOCALLY DRILLED; LINUX STAGING DRILL OPEN)*
1. **Status:** **`APPROVED`** (RPO `<= 15 minutes`, RTO `<= 2 hours`).
2. **Evidence:** [`deploy/staging/postgresql-pitr.conf`](file:///d:/Erasyntech-ERP/deploy/staging/postgresql-pitr.conf) (`archive_timeout = 300s`), [`deploy/staging/run_pitr_drill.sh`](file:///d:/Erasyntech-ERP/deploy/staging/run_pitr_drill.sh), and local disposable PostgreSQL `18.6` PITR drill [`scripts/oq017_pitr_drill.py`](file:///d:/Erasyntech-ERP/scripts/oq017_pitr_drill.py) (`measured_rto_s = 7.392s`, `5` WAL segments archived, `T1` data & two tenants restored).
3. **Remaining Action:** Execute `run_pitr_drill.sh` on external Linux staging alongside `TB-06` prior to Phase 8.

## OQ-018 — Localization Matrix *(APPROVED & IMPLEMENTED 2026-12-04)*
1. **Status:** **`APPROVED & IMPLEMENTED`** (Option A: `en-US` + `bn-BD` UI localization in `frontend/src/i18n/` + `LocaleProvider`; `BDT` + `USD` verified with `Decimal` precision in Tryton `8.0.15`).

## OQ-019 — Launch Countries *(APPROVED & IMPLEMENTED — Technical Foundation 2026-12-04)*
1. **Status:** **`APPROVED & IMPLEMENTED`** (Option A: Bangladesh `BD` initial launch market via `COUNTRY_LOCALIZATION_PACKS["BD"]`, `CountryTaxRuleService`, and Tryton `BD` country/`account.tax`; statutory Mushak/VDS/TDS/BAS-BFRS templates and PDPA 2026 legal sign-off documented as explicit pre-launch blockers; `OQ-020` data residency remains separate).

## OQ-020 — Hosting Region & Data Residency *(APPROVED — Architecture Prepared 2026-12-04)*
1. **Status:** **`APPROVED (Architecture & DR Design Complete; Infra Unprovisioned)`** — Primary `ap-southeast-1` (Singapore) + DR `ap-south-1` (Mumbai), reconciled with `OQ-017` (RPO `<= 15m`, RTO `<= 2h`) and `OQ-014` (`AwsSecretsManagerStore`).
2. **Remaining Action:** Qualified legal review of PDPA 2026 cross-border transfers (`OQ-020-DATA-RESIDENCY-LEGAL-CHECKLIST.md`) and cross-region DR test in authorized staging prior to Phase 8.

## OQ-021 — Enterprise Tier Criteria
1. **Existing Decision & Evidence:** `ADR-003` hybrid topology (Shared WSGI MVP + Dedicated tier).
2. **Options:** (A) Route tenants requiring custom Python modules, >500 concurrent users, or dedicated DB/residency isolation to the `ADR-003` Dedicated tier; (B) Shared tier only.
3. **Recommended Option:** **Option A** (preserving `ADR-003` & `TB-03`).
4. **Exact Decision Wording:** *"Approve OQ-021 Option A: Enforce Dedicated-tier placement under ADR-003 for any tenant requiring custom Python modules (`TB-03`), dedicated network/compute isolation, or custom RPO/RTO SLAs."*
