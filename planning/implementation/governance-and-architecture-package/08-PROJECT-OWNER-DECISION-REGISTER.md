# Document 08 — Phase 7 Project Owner Decision Register

**Date:** 2026-12-05  
**Status:** **`DECISION REGISTER — AWAITING PROJECT OWNER SIGN-OFF`**  
**Phase 7 Verdict:** **`CONDITIONAL PASS`** *(not production launch approval)*  
**Phase 8 Status:** **`NOT APPROVED / NOT AUTHORIZED`**

---

## 1. Purpose and Scope

This register consolidates the **eight** unresolved governance and architecture decisions (`OQ-013`, `OQ-014 / TB-04`, `OQ-015`, `OQ-018`, `OQ-019`, `OQ-021`, `ADR-003`, and `D-01`) that require formal Project Owner resolution before Phase 7 gate closure can be finalized.

**Preserved & Unchanged Approvals (Not Re-Opened Here):**
- **`ADR-001`** (`Accepted`): Hybrid Customer Onboarding Model.
- **`ADR-002`** (`Accepted`): Dedicated Database per Customer.
- **`D-02`–`D-10` & `CFG-01`–`CFG-04`** (`APPROVED`): Provisioning security, naming, `SecretStore` separation, library-only `D-05`, `last_verified_at` `D-06`, locking `D-07`, empty DB `D-08`, inert cleanup `D-09 A1`, append-only ledger `D-10`, and explicit `ERASYNTECH_*` env vars.
- **`OQ-017`** (`APPROVED` recovery objectives): `RPO <= 15 minutes` and `RTO <= 2 hours` remain approved; external Linux staging PITR restore drill (`deploy/staging/run_pitr_drill.sh`) remains **`OPEN`**.
- **`OQ-020`** (`APPROVED` architecture only): `ap-southeast-1` (Singapore Primary) + `ap-south-1` (Mumbai DR) remains approved as architecture only; PDPA cross-border legal sign-off and staging DR validation remain **`OPEN`**.

**Rule:** Implemented code, passing tests, or technical evidence never constitute formal Project Owner approval. Approving a governance decision in this register does **not** automatically authorize implementation, provisioning, or deployment.

---

## 2. Decision Status Legend

- **`APPROVED`**: Formally approved by the Project Owner in an authoritative ADR or signed decision record.
- **`IMPLEMENTED`**: Code, SQL, or configuration exists in the repository (does *not* imply formal approval).
- **`VERIFIED`**: Automated tests or local drills passed in a documented environment.
- **`PROPOSED`**: Documented option awaiting formal Project Owner selection; not approved.
- **`OPEN — NOT APPROVED`**: Formal authorization has not been granted.
- **`REQUIRES PROJECT OWNER DECISION`**: Unresolved or conflicting governance record requiring explicit Project Owner sign-off.

---

## 3. Consolidated Decision Summary

| Decision ID | Title | Current Authoritative Status | Technical / Implementation State | PO Approval Required? | Separate Impl Auth Required? |
|---|---|---|---|---|---|
| **`OQ-013`** | Authentication & MFA Policy | `REQUIRES PROJECT OWNER DECISION` *(conflicting records)* | Backend TOTP MFA `IMPLEMENTED` & `VERIFIED` (`mfa.py`); Frontend MFA UI `OPEN` | **Yes** | Yes (for Frontend MFA UI) |
| **`OQ-014 / TB-04`** | Production `SecretStore` Architecture | `REQUIRES PROJECT OWNER DECISION` *(conflicting records)* | `AwsSecretsManagerStore` (`secretsmanager://`) `IMPLEMENTED` & stub-verified; Live AWS `OPEN` | **Yes** | Yes (for live AWS staging) |
| **`OQ-015`** | Audit & Provisioning Retention Policy | `REQUIRES PROJECT OWNER DECISION` *(conflicting records)* | 7y audit / 90d operational `IMPLEMENTED` & `VERIFIED` (`retention.py`) | **Yes** | No (unless policy changes) |
| **`OQ-018`** | Localization & Currency Matrix | `REQUIRES PROJECT OWNER DECISION` *(conflicting records)* | `en-US` + `bn-BD` & `BDT` + `USD` `IMPLEMENTED` & `VERIFIED` | **Yes** | No |
| **`OQ-019`** | Launch Market (`BD`) & Statutory Sign-Off | `REQUIRES PROJECT OWNER DECISION` *(conflicting records; CA/legal `OPEN`)* | Technical `BD` localization pack `IMPLEMENTED`; CA/legal/PDPA sign-off `OPEN` | **Yes** | No (external CA/legal) |
| **`OQ-021`** | Enterprise / Dedicated Tier Criteria | `PROPOSED` (`REQUIRES PROJECT OWNER DECISION`) | Options A/B documented; Option A is a proposed recommendation only, not approved | **Yes** | Yes (for `TB-03` guard) |
| **`ADR-003`** | Application Server Architecture | `Proposed` in `decisions/` *(conflicting `APPROVED` claim in blocker register)* | Options A/B/C documented; Option C Hybrid is a proposed recommendation only, not approved | **Yes** | Yes (for tier routing) |
| **`D-01`** | Tenant Provisioning Workflow Authorization | `OPEN — NOT APPROVED` | `provisioning.py`, `sql/004`, & `test_phase6_multitenant_platform.py` exist; no formal PO sign-off | **Yes** | Yes (for any real provisioning) |

---

## 4. Individual Decision Records

### 4.1 `OQ-013` — Authentication and MFA Policy
- **Current Authoritative Status:** Unresolved (`REQUIRES PROJECT OWNER DECISION`); formal approval status requires reconciliation.
- **Technically Implemented / Verified:** TOTP MFA (`bff/erasyntech_bff/mfa.py`, `app.py`, `test_oq013_totp_mfa.py`) implemented and verified in backend tests.
- **What Remains Unresolved:** Conflicting governance records (`PRODUCTION-READINESS-GOVERNANCE-DECISION-PACKAGE.md` §OQ-013 & `IMPLEMENTATION-BLOCKER-REGISTER.md` say `APPROVED & IMPLEMENTED`, whereas `PRODUCTION-READINESS-GATE-CLOSURE-REPORT.md`, `PRODUCTION-READINESS-REMAINING-BLOCKERS.md`, `DECISION-EVIDENCE-REGISTER.md`, and `GOVERNANCE-DECISION-PACKAGE` header list it as `AWAITING PO DECISION` / `PROPOSED`); Frontend MFA UI is unimplemented.
- **Available Options (per existing records):** Option A — Admin/Operator TOTP MFA enforcement (implemented in BFF). *(No other formal option recorded in `GOVERNANCE-DECISION-PACKAGE` §OQ-013.)*
- **Evidence Required for Closure:** Signed Project Owner decision reconciling governance records; Frontend MFA UI (`05-FRONTEND-REMEDIATION-SPECIFICATION.md` §2) implemented and tested prior to feature release.
- **Explicit PO Approval Required:** Yes. **Separate Implementation Authorization Required:** Yes (for Frontend MFA UI).
- **Dependencies:** `OQ-014` (secret storage), Frontend `LoginForm.tsx` / `bff-client.ts`.
- **Source References:** `PRODUCTION-READINESS-GATE-CLOSURE-REPORT.md`, `PRODUCTION-READINESS-GOVERNANCE-DECISION-PACKAGE.md`, `DECISION-EVIDENCE-REGISTER.md`, `IMPLEMENTATION-BLOCKER-REGISTER.md`, `bff/tests/test_oq013_totp_mfa.py`.
- **Project Owner Decision:** `[ ] Approve  [ ] Reject  [ ] Defer` — Decision / Notes: `______________________________` | Date: `__________`

### 4.2 `OQ-014 / TB-04` — Production `SecretStore` Architecture
- **Current Authoritative Status:** Unresolved (`REQUIRES PROJECT OWNER DECISION`); formal approval and live AWS verification must remain distinct.
- **Technically Implemented / Verified:** `AwsSecretsManagerStore` (`secretsmanager://`) in `platform/erasyntech_control/secrets.py`, verified only with `botocore.stub.Stubber` in `test_aws_secrets_manager.py` and `test_oq013_totp_mfa.py`. `FileSecretStore` (`D-04`) preserved for dev/bootstrap.
- **What Remains Unresolved:** Conflicting PO approval status across `GOVERNANCE-DECISION-PACKAGE` vs `GATE-CLOSURE-REPORT` / `DECISION-EVIDENCE-REGISTER`; live AWS Account, IAM Role, KMS Key, rotation interval, and Secrets Manager staging verification remain open.
- **Available Options (per existing records):** `secretsmanager://` (AWS Secrets Manager — `AwsSecretsManagerStore`) or `vault://` (HashiCorp Vault — cited as alternative in `GATE-CLOSURE-REPORT` & `PHASE-7-READINESS-ASSESSMENT`).
- **Evidence Required for Closure:** Signed PO selection/reconciliation of `SecretStore` backend + live staging verification log (`secretsmanager://` round-trip) without creating production AWS resources prematurely.
- **Explicit PO Approval Required:** Yes. **Separate Implementation Authorization Required:** Yes (for staging AWS verification).
- **Dependencies:** `OQ-020` (`ap-southeast-1` region), `D-04`, `CFG-02`, `CFG-03`.
- **Source References:** `PRODUCTION-READINESS-GATE-CLOSURE-REPORT.md`, `PRODUCTION-READINESS-GOVERNANCE-DECISION-PACKAGE.md`, `DECISION-EVIDENCE-REGISTER.md`, `platform/tests/test_aws_secrets_manager.py`.
- **Project Owner Decision:** `[ ] secretsmanager://  [ ] vault://  [ ] Defer` — Decision / Notes: `______________________________` | Date: `__________`

### 4.3 `OQ-015` — Audit and Provisioning Retention & Purge Policy
- **Current Authoritative Status:** Unresolved (`REQUIRES PROJECT OWNER DECISION`); formal retention approval must not be inferred from implementation.
- **Technically Implemented / Verified:** `platform/erasyntech_control/retention.py` (`7-year` / `2555-day` audit retention, `90-day` operational retention, `D-10` & `D-09 A1` preserved, auto-purge disabled), verified by `test_retention_policy.py`.
- **What Remains Unresolved:** Conflicting PO approval status across `GOVERNANCE-DECISION-PACKAGE` vs `GATE-CLOSURE-REPORT` / `REMAINING-BLOCKERS` / `DECISION-EVIDENCE-REGISTER`.
- **Available Options (per existing records):** 7-year (`2555-day`) audit retention + 90-day operational retention with legal holds (`retention.py`).
- **Evidence Required for Closure:** Signed Project Owner decision confirming retention windows.
- **Explicit PO Approval Required:** Yes. **Separate Implementation Authorization Required:** No (unless policy windows change).
- **Dependencies:** `D-10`, `D-09 A1`, `OQ-019` (PDPA 2026).
- **Source References:** `PRODUCTION-READINESS-GATE-CLOSURE-REPORT.md`, `PRODUCTION-READINESS-GOVERNANCE-DECISION-PACKAGE.md`, `DECISION-EVIDENCE-REGISTER.md`, `platform/tests/test_retention_policy.py`.
- **Project Owner Decision:** `[ ] Approve  [ ] Reject  [ ] Defer` — Decision / Notes: `______________________________` | Date: `__________`

### 4.4 `OQ-018` — Localization and Currency Matrix
- **Current Authoritative Status:** Unresolved (`REQUIRES PROJECT OWNER DECISION`); formal sign-off must be distinguished from technical implementation.
- **Technically Implemented / Verified:** `en-US` and `bn-BD` UI localization (`frontend/src/i18n/` + `LocaleProvider`) and `BDT` + `USD` `Decimal` precision in Tryton `8.0.15`, verified by `localization.test.tsx` and `test_oq018_localization_and_currency.py`.
- **What Remains Unresolved:** Conflicting PO approval status across `GOVERNANCE-DECISION-PACKAGE` vs `GATE-CLOSURE-REPORT` / `REMAINING-BLOCKERS` / `DECISION-EVIDENCE-REGISTER`.
- **Available Options (per existing records):** Option A — `en-US` + `bn-BD` UI localization and `BDT` + `USD` currency support.
- **Evidence Required for Closure:** Signed Project Owner decision confirming initial localization and currency scope.
- **Explicit PO Approval Required:** Yes. **Separate Implementation Authorization Required:** No.
- **Dependencies:** `AGENTS.md` §7, `OQ-019`, CMS localization (`03-CMS-ARCHITECTURE-AND-CONTENT-MODEL.md`).
- **Source References:** `PRODUCTION-READINESS-GATE-CLOSURE-REPORT.md`, `PRODUCTION-READINESS-GOVERNANCE-DECISION-PACKAGE.md`, `DECISION-EVIDENCE-REGISTER.md`, `frontend/src/__tests__/localization.test.tsx`.
- **Project Owner Decision:** `[ ] Approve  [ ] Reject  [ ] Defer` — Decision / Notes: `______________________________` | Date: `__________`

### 4.5 `OQ-019` — Launch Countries & Bangladesh Statutory Compliance
- **Current Authoritative Status:** Unresolved (`REQUIRES PROJECT OWNER DECISION`); technical Bangladesh compliance pack exists, while CA/legal/statutory sign-off remains open.
- **Technically Implemented / Verified:** `COUNTRY_LOCALIZATION_PACKS["BD"]`, `CountryTaxRuleService`, Tryton `BD` country/`account.tax`, and `OQ-019-PDPA-2026-DATA-PROTECTION-ASSESSMENT.md`.
- **What Remains Unresolved:** Conflicting PO approval status on initial launch market; statutory Mushak 6.3/9.1, VDS/TDS, BAS/BFRS CA review, and PDPA 2026 DSAR/DPO legal sign-off remain open.
- **Available Options (per existing records):** Option A — Bangladesh (`BD`) as initial launch market.
- **Evidence Required for Closure:** Signed Project Owner launch-market decision + signed Bangladesh CA/legal statutory and PDPA 2026 compliance review.
- **Explicit PO Approval Required:** Yes. **Separate Implementation Authorization Required:** No (external CA/legal review; separate auth required if statutory template changes are needed).
- **Dependencies:** `OQ-018`, `OQ-020` (PDPA cross-border residency).
- **Source References:** `PRODUCTION-READINESS-GATE-CLOSURE-REPORT.md`, `PRODUCTION-READINESS-GOVERNANCE-DECISION-PACKAGE.md`, `IMPLEMENTATION-BLOCKER-REGISTER.md`, `OQ-019-PDPA-2026-DATA-PROTECTION-ASSESSMENT.md`.
- **Project Owner Decision:** `[ ] Approve BD Launch  [ ] Defer` — Decision / Notes: `______________________________` | Date: `__________`

### 4.6 `OQ-021` — Enterprise / Dedicated Tier Criteria
- **Current Authoritative Status:** `PROPOSED` (`REQUIRES PROJECT OWNER DECISION`); Options A/B remain open; Option A is a proposed recommendation only, not approved.
- **Technically Implemented / Verified:** None (no automated tier-placement enforcement implemented).
- **What Remains Unresolved:** Selection between Option A and Option B; required to unblock `TB-03` custom-module placement enforcement.
- **Available Options (per `GOVERNANCE-DECISION-PACKAGE` §OQ-021):**
  - **Option A** *(Proposed Recommendation Only)*: Enforce Dedicated-tier placement under `ADR-003` for any tenant requiring custom Python modules (`TB-03`), >500 concurrent users, dedicated network/compute isolation, or custom RPO/RTO SLAs.
  - **Option B**: Shared tier only.
- **Evidence Required for Closure:** Signed Project Owner selection between Option A and Option B.
- **Explicit PO Approval Required:** Yes. **Separate Implementation Authorization Required:** Yes (for `TB-03` placement guard).
- **Dependencies:** `ADR-003`, `TB-03`.
- **Source References:** `PRODUCTION-READINESS-GOVERNANCE-DECISION-PACKAGE.md` §OQ-021, `IMPLEMENTATION-BLOCKER-REGISTER.md`, `PRODUCTION-READINESS-GATE-CLOSURE-REPORT.md`.
- **Project Owner Decision:** `[ ] Option A  [ ] Option B  [ ] Defer` — Decision / Notes: `______________________________` | Date: `__________`

### 4.7 `ADR-003` — Application Server Architecture
- **Current Authoritative Status:** `Proposed` in `decisions/architecture-decisions/` (`REQUIRES PROJECT OWNER DECISION`); Options A/B/C remain open; Option C (Hybrid) is a proposed recommendation only, not approved.
- **Technically Implemented / Verified:** Benchmark (`scripts/tb06_multiworker_benchmark.py`) and `deploy/staging/pgbouncer.ini` authored, but `ADR-003` remains `Proposed` in `decisions/` and `TB-06` Linux staging certification remains `OPEN`.
- **What Remains Unresolved:** Conflicting `APPROVED` claim in `IMPLEMENTATION-BLOCKER-REGISTER.md` / `PHASE-6-IMPLEMENTATION-REPORT.md` vs `Proposed` / `Pending` in `decisions/architecture-decisions/ADR-003-application-server-architecture.md` and `README.md`.
- **Available Options (per `ADR-003-application-server-architecture.md`):**
  - **Option A**: Shared Application Infrastructure.
  - **Option B**: Dedicated Application Infrastructure.
  - **Option C** *(Proposed Recommendation Only)*: Hybrid Application Infrastructure (shared for standard customers, dedicated for enterprise/custom-module customers).
- **Evidence Required for Closure:** Explicit Project Owner selection of Option A, B, or C recorded in `decisions/architecture-decisions/ADR-003-application-server-architecture.md` (with `TB-06` staging certification for multi-worker topology).
- **Explicit PO Approval Required:** Yes. **Separate Implementation Authorization Required:** Yes (for dedicated-tier routing & `TB-06` session store).
- **Dependencies:** `TB-06`, `TB-03`, `OQ-021`.
- **Source References:** `decisions/architecture-decisions/ADR-003-application-server-architecture.md`, `decisions/architecture-decisions/README.md`, `IMPLEMENTATION-BLOCKER-REGISTER.md`, `PHASE-6-IMPLEMENTATION-REPORT.md`.
- **Project Owner Decision:** `[ ] Option A  [ ] Option B  [ ] Option C  [ ] Defer` — Decision / Notes: `______________________________` | Date: `__________`

### 4.8 `D-01` — Tenant Provisioning Workflow Implementation Authorization
- **Current Authoritative Status:** `OPEN — NOT APPROVED` (`REQUIRES PROJECT OWNER DECISION`); implementation evidence does not constitute Project Owner authorization.
- **Technically Implemented / Verified:** `TenantProvisioningService`, `PostgresAdminAdapter`, `sql/004_tenant_provisioning_attempts.sql`, and `test_phase6_multitenant_platform.py` exist and pass on PostgreSQL `18.6` (`TG-01`, `TG-02`, `TG-03` verified in Phase 6).
- **What Remains Unresolved:** `PHASE-6-TASK-TENANT-PROVISIONING.md` and `TENANT-PROVISIONING-CONFIGURATION-DECISION-ANALYSIS.md` explicitly mark `D-01` `OPEN — NOT APPROVED`. No formal signed PO authorization or retroactive ratification exists.
- **Available Options (per `PHASE-6-TASK-TENANT-PROVISIONING.md` §11.1):** Approve/ratify Tenant Provisioning Workflow (`D-01`) or keep `OPEN — NOT APPROVED` (blocking any real tenant provisioning).
- **Evidence Required for Closure:** Explicit signed Project Owner ratification of `D-01` (preserving `D-02`–`D-10`, `CFG-01`–`CFG-04`) AND separate explicit authorization before any real tenant provisioning is executed.
- **Explicit PO Approval Required:** Yes. **Separate Implementation Authorization Required:** Yes (ratification does not authorize real tenant provisioning or Phase 8).
- **Dependencies:** `D-02`–`D-10`, `CFG-01`–`CFG-04`, `TG-01`–`TG-03`, `OQ-014`.
- **Source References:** `PHASE-6-TASK-TENANT-PROVISIONING.md` §11.1, `TENANT-PROVISIONING-CONFIGURATION-DECISION-ANALYSIS.md`, `PHASE-6-IMPLEMENTATION-REPORT.md`, `PHASE-6-TENANT-PROVISIONING-VERIFICATION.md`.
- **Project Owner Decision:** `[ ] Ratify D-01  [ ] Keep Open / Reject` — Decision / Notes: `______________________________` | Date: `__________`

---

## 5. Dependency and Sequencing Matrix

| Decision | Blocks / Unblocks | Independent of Other Governance Decisions? |
|---|---|---|
| **`ADR-003`** | Unblocks `OQ-021`, `TB-03` enforcement, and multi-worker/dedicated routing | Yes (can be decided first) |
| **`OQ-021`** | Unblocks `TB-03` Dedicated-tier custom-module placement | Depends on `ADR-003` |
| **`OQ-013`** | Unblocks formal closure of auth policy & Frontend MFA UI release | Yes |
| **`OQ-014 / TB-04`** | Unblocks live AWS Secrets Manager staging verification | Aligns with `OQ-020` (`ap-southeast-1`) |
| **`OQ-015`** | Unblocks formal closure of audit/retention compliance | Aligns with `OQ-019` (PDPA 2026) |
| **`OQ-018`** | Unblocks formal closure of localization scope & CMS `en-US`/`bn-BD` | Yes |
| **`OQ-019`** | Unblocks `BD` commercial compliance review & PDPA cross-border context (`OQ-020`) | Aligns with `OQ-018`, `OQ-020` |
| **`D-01`** | Reconciles existing provisioning code; required before any authorized provisioning | Preserves `D-02`–`D-10`, `CFG-01`–`CFG-04` |

---

## 6. Evidence Required for Closure

1. **Signed Project Owner Decision Record** resolving `OQ-013`, `OQ-014`, `OQ-015`, `OQ-018`, `OQ-019`, `OQ-021`, `ADR-003`, and `D-01`.
2. **Updated `decisions/architecture-decisions/ADR-003-application-server-architecture.md`** reflecting the Project Owner's selected option.
3. **External Statutory & Legal Evidence**: Bangladesh CA/legal sign-off (`OQ-019`) and PDPA 2026 cross-border legal checklist (`OQ-020`).
4. **Authorized Staging Evidence** *(requires separate staging authorization)*: `TB-06` (`run_tb06_staging.sh` + shared session store), `OQ-017` (`run_pitr_drill.sh`), `OQ-014` live AWS Secrets Manager test, and `OQ-020` cross-region DR test.

---

## 7. Project Owner Decision Log

| Decision ID | Selected Option / Resolution | Project Owner Signature / Approval Ref | Date |
|---|---|---|---|
| `OQ-013` | `______________________________` | `______________________________` | `__________` |
| `OQ-014 / TB-04` | `______________________________` | `______________________________` | `__________` |
| `OQ-015` | `______________________________` | `______________________________` | `__________` |
| `OQ-018` | `______________________________` | `______________________________` | `__________` |
| `OQ-019` | `______________________________` | `______________________________` | `__________` |
| `OQ-021` | `______________________________` | `______________________________` | `__________` |
| `ADR-003` | `______________________________` | `______________________________` | `__________` |
| `D-01` | `______________________________` | `______________________________` | `__________` |

---

## 8. Authorization Boundaries

- Approving a governance decision in this register **resolves policy/architecture ambiguity only**. It does **not** automatically authorize code implementation, staging script execution, or production deployment.
- **Explicitly Prohibited Without Separate Explicit Authorization:**
  - Phase 8 implementation.
  - Real tenant provisioning.
  - Production deployment or production infrastructure changes.
  - AWS resource creation.
  - Staging PITR/DR execution (`deploy/staging/run_tb06_staging.sh`, `deploy/staging/run_pitr_drill.sh`).
  - Customer onboarding or commercial launch.
- **`MOD-09` Payroll** (`BLOCKED`) and **Healthcare** (`RESEARCH_ONLY / BLOCKED`) remain excluded unless separately authorized.

---

## 9. Source References

- `AGENTS.md`
- `decisions/architecture-decisions/README.md`, `ADR-001`, `ADR-002`, `ADR-003`
- `planning/implementation/PRODUCTION-READINESS-GATE-CLOSURE-REPORT.md`
- `planning/implementation/PRODUCTION-READINESS-REMAINING-BLOCKERS.md`
- `planning/implementation/PRODUCTION-READINESS-GOVERNANCE-DECISION-PACKAGE.md`
- `planning/implementation/DECISION-EVIDENCE-REGISTER.md`
- `planning/implementation/IMPLEMENTATION-BLOCKER-REGISTER.md`
- `planning/implementation/PHASE-6-TASK-TENANT-PROVISIONING.md`
- `planning/implementation/PHASE-6-IMPLEMENTATION-REPORT.md`
- `planning/implementation/PHASE-6-TENANT-PROVISIONING-VERIFICATION.md`
- `planning/implementation/TENANT-PROVISIONING-CONFIGURATION-DECISION-ANALYSIS.md`
- `planning/implementation/governance-and-architecture-package/` (`README.md`, `01`–`07`)
