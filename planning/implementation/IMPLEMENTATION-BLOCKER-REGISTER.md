# Erasyntech ERP — Implementation Blocker Register

**Document Status:** Active Governance & Technical Register  
**Date:** 2026-12-04  
**Phase:** Phase 7 — Testing, Security & Performance (`CONDITIONAL PASS`)

---

## 1. Governance & Project Owner Decision Blockers

| Blocker ID | Category | Description | Current Status | Blocks | Owner | Unblocking Criteria |
|---|---|---|---|---|---|---|
| **OQ-007** | Version Strategy | Tryton `8.0 LTS` + Python `3.11` + PostgreSQL `18.6` | **`APPROVED`** *(2026-12-04)* | *(Unblocked)* | Project Owner | Approved & verified in `.venv-tryton` (`trytond==8.0.15`) |
| **PG-COMPAT** | DB Support Policy | PostgreSQL `18.6` minimum supported baseline (PG 16/17 untested/unsupported) | **`APPROVED`** *(2026-12-04)* | *(Unblocked)* | Project Owner | Approved & verified on `PostgreSQL 18.6` |
| **ADR-003** | Infrastructure Topology | Hybrid strategic architecture; Shared WSGI MVP; Dedicated tier for custom modules/isolation | **`APPROVED`** *(2026-12-04)* | *(Unblocked for Phase 2–5; numeric capacity deferred to Phase 7 load test)* | Project Owner | Approved; capacity certification in Phase 7 |
| **GAP-009** | Legacy Claim | Historical `stock_account` claim refuted/superseded by `account_stock` | **`APPROVED`** *(Closed 2026-12-04)* | *(Closed)* | Project Owner | Formally closed |
| **GAP-001** | Module Dependencies | Machine-extracted `tryton.cfg` DAG from pinned Tryton `8.0.15` packages | **`APPROVED`** *(Resolved in Phase 2)* | *(Unblocked)* | Engineering | Verified in `TRYTON-DEPENDS-VERIFIED.md` & `TRYTON-MODULE-ACTIVATION-DAG.md` (`29` modules, `0` cycles) |
| **OQ-013** | Auth & MFA | Admin/Operator TOTP MFA (`Option A`), recovery codes, replay defense, and fail-closed BFF enforcement | **`APPROVED & IMPLEMENTED`** *(2026-12-04)* | *(Closed)* | Project Owner | Implemented in `bff/erasyntech_bff/mfa.py` + `app.py`; verified by `test_oq013_totp_mfa.py` |
| **SEC-GAP-02** | Tryton Model AC | `party.party` has `0` `ir.model.access` records (default-open) | **`MITIGATED` (Phase 5 BFF)** | *(Mitigated at BFF boundary)* | Engineering | Enforced explicit deny-by-default `require_access(Permission)` guards in `bff/erasyntech_bff/app.py`; verified by `test_sec_gap_02_denies_party_access_for_viewer_despite_open_tryton_model` |
| **MOD-08-LEAVE** | Attendance Scope | Native `trytond_attendance==8.0.0` covers arrive/leave only; Leave Management is Custom SaaS | **`INFERRED` (Preserved)** | Leave Management | Project Owner | Authorize Custom SaaS Leave module if required beyond native arrive/leave |
| **OQ-014 / TB-04** | Secrets Management | `AwsSecretsManagerStore` (`secretsmanager://`, `boto3`) implemented behind `SecretStore` | **`APPROVED & IMPLEMENTED`** *(2026-12-04; mock/stub verified)* | *(Adapter complete; live AWS account/KMS/IAM pending Phase 8)* | Project Owner | `test_aws_secrets_manager.py` & `test_oq013_totp_mfa.py` passing; `FileSecretStore` preserved for dev |
| **OQ-015** | Retention & Purge | 7y audit / 90d operational retention policy (`retention.py`), preserving `D-10` & `D-09 A1`, legal holds, and automatic purge disabled | **`APPROVED & IMPLEMENTED`** *(2026-12-04)* | *(Closed)* | Project Owner | Implemented in `platform/erasyntech_control/retention.py`; verified by `test_retention_policy.py` |
| **OQ-017** | DR & PITR | RPO `<= 15m`, RTO `<= 2h` (`postgresql-pitr.conf` + local PG 18.6 PITR drill `7.392s` RTO) | **`APPROVED & LOCALLY DRILLED; STAGING DRILL OPEN`** *(2026-12-04)* | External Linux staging PITR drill pending (`run_pitr_drill.sh`) | Project Owner / Ops | Execute `deploy/staging/run_pitr_drill.sh` on Linux staging alongside `TB-06` |
| **OQ-018** | Localization | `en-US` + `bn-BD` UI i18n (`frontend/src/i18n/`) & Tryton `BDT`+`USD` `Decimal` multi-currency | **`APPROVED & IMPLEMENTED`** *(2026-12-04)* | *(Closed)* | Project Owner | `localization.test.tsx` (13/13) & `test_oq018_localization_and_currency.py` passing |
| **OQ-019** | Launch Country (`BD`) | `COUNTRY_LOCALIZATION_PACKS["BD"]`, `CountryTaxRuleService`, Tryton `BD` + `account.tax`, and PDPA 2026 assessment | **`APPROVED & IMPLEMENTED (Tech); STATUTORY SIGN-OFF OPEN`** *(2026-12-04)* | Mushak 6.3/9.1, VDS/TDS, BAS/BFRS CA review, PDPA DSAR/DPO pending | Project Owner / Legal / CA | Obtain Bangladesh CA/legal sign-off on Mushak/TDS/PDPA before commercial launch |
| **OQ-020** | Hosting & Residency | AWS `ap-southeast-1` (Primary) + `ap-south-1` (DR) topology, CRR PITR design, and latency/cost plan | **`APPROVED (Arch Complete); LEGAL & DR DRILL OPEN`** *(2026-12-04)* | PDPA 2026 cross-border legal sign-off & cross-region DR test pending | Project Owner / Legal | Complete PDPA cross-border legal checklist and staging DR test before Phase 8 |
| **OQ-021** | Enterprise Tier | Dedicated enterprise-tier criteria (`ADR-003`) | **`PROPOSED`** | Phase 8 | Project Owner | Confirm enterprise tier criteria |
| **MOD-09** | Governance Status | Payroll capability (`hr_payroll` absent in Tryton core/addons) | **`BLOCKED`** | Payroll features | Governance / PO | Remains `BLOCKED` (`status = 'blocked'`, `classification = 'unresolved'`) unless a separate Project Owner decision authorizes a custom/third-party Payroll module |
| **HEALTHCARE** | Governance Status | Healthcare industry capabilities | **`BLOCKED`** (`RESEARCH_ONLY`) | Healthcare features | Governance / PO | Remains `RESEARCH_ONLY / BLOCKED` outside `MOD-01..MOD-20` unless a separate Project Owner & regulatory decision authorizes Healthcare scope |

---

## 2. Technical Blockers

| Blocker ID | Component | Technical Issue | Impact | Required Remediation |
|---|---|---|---|---|
| **TB-01** | `TRYTON-DEPENDS-EVIDENCE-LOG.md` | Contains circular edges (`product`↔`stock`, `currency`↔`company`, `timesheet`↔`project`) and `commit SHA pending` | Cannot compute valid Tryton module activation order | Programmatic `tryton.cfg` parser against pinned `OQ-007` Tryton wheels/source |
| **TB-02** | Tryton `ir.queue` / `trytond-worker` | Verified upstream behavior: queue tasks bypass `_check_access` at execution | Privilege escalation risk in background jobs | Backend wrapper must serialize caller/tenant/company context and re-apply `_check_access` inside tasks |
| **TB-03** | Custom Module Sandboxing (`GAP-005`) | Tryton custom Python modules run in-process with full server privileges | Unsafe to run untrusted per-tenant Python code in shared `trytond` workers | Prohibit arbitrary custom Python in shared tier; route custom-code tenants to Dedicated tier under `ADR-003` |
| **TB-04** | `AwsSecretsManagerStore` (`OQ-014`) | Production adapter implemented & stub-verified (`secretsmanager://`); live AWS account/KMS/IAM unprovisioned | **`MITIGATED` (Code Complete; Infra Pending)** | Provision AWS IAM/KMS/Secrets Manager in authorized staging/Phase 8 |
| **TB-05** | Backend BFF & Multi-Tenant Platform | Historical missing BFF/Frontend | **`RESOLVED` (Phase 1, 5, 6)** | Custom Next.js frontend (`frontend/`), FastAPI BFF (`bff/erasyntech_bff/`), Tryton 8.0.15 integration (`tryton_integration/`), and Phase 6 multi-tenant platform verified |
| **TB-06** | Multi-Worker WSGI + PgBouncer Staging (`OPEN`) | 4-worker BFF+Tryton benchmark passed 200 users (`0.0%` errors, `105.65 RPS`, `p95=2253.07 ms`, `72` PG conns); `pgbouncer.ini` & budget (`85` conns) authored | Live PgBouncer daemon test & shared/sticky session store pending on Linux staging | Run live PgBouncer (`pool_mode=session`) + 4-worker test on Linux staging |
| **SEC-P7-01** | Frontend Lockfile & Dependency Audit | **`CLOSED`** *(2026-12-04)* — `pnpm` (`11.17.0`) + `pnpm-lock.yaml` verified via `pnpm install --frozen-lockfile`; `pnpm audit --prod` returned `0` vulnerabilities (5 dev-only `vitest` advisories documented) | *(Closed)* | Schedule optional `vitest` `3.x -> 4.x` major upgrade |
