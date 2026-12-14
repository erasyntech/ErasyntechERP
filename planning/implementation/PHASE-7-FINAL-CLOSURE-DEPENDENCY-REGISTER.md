# Phase 7 — Final Closure Cross-Workstream Dependency Register

**Date:** 2026-12-05  
**Program Scope:** Erasyntech ERP Phase 7 Production Readiness Closure  
**Governance Rule:** No workstream may silently approve or unblock another. All Project Owner decisions and external validations require explicit evidence.

---

## 1. Dependency Register

| Upstream Item | Downstream Item | Blocking Condition | Required Evidence | Decision Owner | External Participant | Closure Criteria |
|---|---|---|---|---|---|---|
| **D-01** (`OPEN — NOT APPROVED`) | Tenant Provisioning Schema & Phase 8 | Provisioning DDL (`001`–`004` + `tenant_provisioning_attempts`) cannot be treated as ratified for production | Formal PO ratification record in `08-PROJECT-OWNER-DECISION-REGISTER.md` / `PHASE-7-FINAL-PROJECT-OWNER-DECISION-PACKAGE.md` | Project Owner | None | Explicit PO approval of D-01 |
| **ADR-003** (`UNRESOLVED`) | **TB-03** Dedicated-Tier Placement | Dedicated-tier runtime placement architecture (Options A/B/C) is not selected | Explicit PO selection of ADR-003 option | Project Owner | None | Signed ADR-003 decision + TB-03 implementation & tests |
| **OQ-021** (`UNRESOLVED`) | **TB-03** & Dedicated-Tier Placement | Dedicated-tier vs shared-tier customer isolation/placement policy is not selected | Explicit PO selection of OQ-021 Option A or B | Project Owner | None | Signed OQ-021 decision |
| **OQ-013** (`UNRESOLVED`) | MFA Production Rollout | Formal PO approval of MFA scope/policy & recovery governance is unrecorded | Formal PO reconciliation/approval + `TB-06` shared MFA store validation | Project Owner | None | Signed OQ-013 decision + staging multi-worker MFA validation |
| **OQ-014** (`UNRESOLVED`) | Production `SecretStore` Activation | Production secret backend (`AwsSecretsManagerStore` vs alternative) lacks PO approval & live AWS IAM validation | Formal PO selection + IAM/KMS staging test (`secretsmanager://`) | Project Owner | Cloud/IAM Admin | Signed OQ-014 decision + staging retrieval/rotation evidence |
| **TB-06** (`OPEN`) | Multi-Worker Production BFF / MFA | In-memory `ServerSessionStore`, `MfaService`, and rate-limiters fail across >1 worker; PgBouncer `pool_mode=session` not staging-tested | Linux staging PgBouncer run (`run_tb06_staging.sh`) + persistent shared store | Engineering / SRE | Linux Staging Host | Shared store + PgBouncer 200-user benchmark evidence |
| **OQ-017** (`Targets APPROVED; Drill OPEN`) | Production Backup / PITR Readiness | Recovery objectives (`RPO <= 15m`, `RTO <= 2h`) approved, but staging PITR restore drill has not been executed | Executed `run_pitr_drill.sh` on isolated Linux staging with measured RPO/RTO | Engineering / DBRE | Linux Staging Host | Timestamped PITR drill report meeting RPO <= 15m and RTO <= 2h |
| **OQ-020** (`Arch APPROVED; DR & Legal OPEN`) | Cross-Region DR & Cross-Border Launch | Singapore primary (`ap-southeast-1`) & Mumbai DR (`ap-south-1`) architecture approved, but DR failover & PDPA legal sign-off are open | Authorized AWS DR failover drill + Bangladesh legal cross-border sign-off | Project Owner | Qualified BD Legal Counsel + AWS | Both staging DR evidence and legal sign-off recorded |
| **OQ-019** (`OPEN`) | Bangladesh Commercial Launch / VAT | Technical tax/localization code exists locally, but statutory Mushak/VDS/BAS/BFRS/PDPA compliance lacks professional sign-off | Signed Bangladesh Chartered Accountant & Legal Counsel review | Project Owner | Qualified BD CA & Legal Counsel | Signed OQ-019 sign-off package |
| **OQ-015** (`UNRESOLVED`) | Governance Baseline Completeness | Formal PO reconciliation of historical OQ-015 status required | Explicit PO reconciliation in decision package | Project Owner | None | Signed OQ-015 decision |
| **OQ-018** (`UNRESOLVED`) | Localization (`en-US` / `bn-BD`) Sign-off | Local tests pass, but formal PO reconciliation of OQ-018 status required | Explicit PO reconciliation in decision package | Project Owner | None | Signed OQ-018 decision |
| **WCAG 2.1 AA** (`OPEN`) | Frontend Production Release | Vitest/JSDOM semantic/ARIA checks pass locally, but live browser/AT audit has not run | Live-browser axe-core + keyboard + screen-reader audit report | QA / Frontend Lead | Accessibility Reviewer | Live browser audit with 0 critical/serious WCAG 2.1 AA failures |

---

## 2. Readiness Classification Key

- **Implemented**: Code or runbook exists in the repository.
- **Locally tested**: Automated unit/integration tests pass in local Windows workspace.
- **Locally simulated**: Multi-worker or AWS behavior verified with local test doubles / `botocore.stub`.
- **Staging validated**: Executed and verified on Linux staging / AWS staging (**NOT YET MET** for `TB-06`, `OQ-017`, `OQ-020`, `OQ-014`).
- **Project Owner approved**: Formal decision recorded by Project Owner.
- **External professional sign-off obtained**: Qualified CA / legal / accessibility sign-off recorded.
