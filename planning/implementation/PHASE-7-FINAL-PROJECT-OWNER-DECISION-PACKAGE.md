# Phase 7 — Final Project Owner Decision Package

**Date:** 2026-12-05  
**Canonical Source:** `planning/implementation/governance-and-architecture-package/08-PROJECT-OWNER-DECISION-REGISTER.md`  
**Governance Notice:** Every approval, decision date, and comment field below is intentionally **BLANK**. No option has been preselected. Neutral technical recommendations do **not** constitute approval.

---

## 1. D-01 — Provisioning Schema & Control-DB DDL Ratification

- **Exact Question:** Does the Project Owner formally ratify the Control Database provisioning schema (`001`–`004`, including `tenant_provisioning_attempts`) for Phase 8 tenant provisioning?
- **Existing Status:** `OPEN — NOT APPROVED`
- **Historical Source References:** `01-PHASE-7-GOVERNANCE-RECONCILIATION.md`, `08-PROJECT-OWNER-DECISION-REGISTER.md`, `platform/erasyntech_control/sql/004_tenant_provisioning_attempts.sql`
- **Contradictions:** Technical migrations and tests (`platform/tests/test_migrations.py`, `test_migration_003.py`) exist locally, which some earlier summaries conflated with formal ratification.
- **Available Options:**
  - **Option A — Ratify D-01:** Approve the current Control DB provisioning schema for Phase 8 (still subject to separate Phase 8 authorization).
  - **Option B — Request Schema Revisions:** Require specific DDL/constraint changes before ratification.
- **Advantages & Disadvantages:** Option A unblocks Phase 8 schema readiness; Option B delays provisioning but allows schema changes before production data exists.
- **Security & Operational Impact:** Governs tenant registry, module entitlements, and idempotent provisioning lock/retry state.
- **Dependencies:** Prerequisite for real tenant provisioning (Phase 8).
- **Consequence of Deferring:** Real tenant provisioning and Phase 8 remain blocked.
- **Neutral Recommendation:** Ratify Option A only after reviewing `004_tenant_provisioning_attempts.sql` and `platform/tests/test_provisioning.py`.
- **Approval:** `____________________`
- **Decision Date:** `____________________`
- **Project Owner Comments:** `____________________`

---

## 2. ADR-003 — Dedicated-Tier Placement Architecture

- **Exact Question:** Which placement architecture is approved for dedicated-tier customer deployments (`TB-03`)?
- **Existing Status:** `UNRESOLVED` (no option selected)
- **Historical Source References:** `decisions/ADR-003-*.md`, `07-PHASE-7-REMEDIATION-PRIORITY-AND-AUTHORIZATION-BRIEF.md`, `TB-03-DEDICATED-TIER-PLACEMENT-DESIGN-AND-TEST-PLAN.md`
- **Contradictions:** Earlier design briefs proposed Option C as a candidate recommendation; no formal PO approval exists.
- **Available Options:** Option A, Option B, or Option C as documented in `TB-03-DEDICATED-TIER-PLACEMENT-DESIGN-AND-TEST-PLAN.md` and `08-PROJECT-OWNER-DECISION-REGISTER.md`.
- **Security & Operational Impact:** Determines compute/network/DB isolation boundaries, operational cost, and PgBouncer/pool routing for dedicated-tier tenants.
- **Dependencies:** `TB-03` implementation and `OQ-021`.
- **Consequence of Deferring:** `TB-03` remains `BLOCKED`; dedicated-tier onboarding cannot be implemented.
- **Approval:** `____________________`
- **Decision Date:** `____________________`
- **Project Owner Comments:** `____________________`

---

## 3. OQ-021 — Dedicated-Tier vs Shared-Tier Placement Policy

- **Exact Question:** Which customer tier placement policy (Option A vs Option B) is approved?
- **Existing Status:** `UNRESOLVED` (no option selected)
- **Historical Source References:** `08-PROJECT-OWNER-DECISION-REGISTER.md`, `TB-03-DEDICATED-TIER-PLACEMENT-DESIGN-AND-TEST-PLAN.md`
- **Contradictions:** Option A was proposed in design drafts, not approved.
- **Available Options:** Option A / Option B per `08-PROJECT-OWNER-DECISION-REGISTER.md`.
- **Dependencies:** Coupled with `ADR-003` and `TB-03`.
- **Consequence of Deferring:** `TB-03` remains `BLOCKED`.
- **Approval:** `____________________`
- **Decision Date:** `____________________`
- **Project Owner Comments:** `____________________`

---

## 4. OQ-013 — Multi-Factor Authentication (MFA) Policy

- **Exact Question:** Does the Project Owner formally approve TOTP MFA (`RFC 6238`) with mandatory enforcement for `tenant_admin` and `platform_operator` roles and optional/deferred enforcement for standard operators?
- **Existing Status:** `UNRESOLVED` (implementation locally tested; formal PO approval status requires reconciliation)
- **Historical Source References:** `bff/erasyntech_bff/mfa.py`, `bff/tests/test_oq013_totp_mfa.py`, `08-PROJECT-OWNER-DECISION-REGISTER.md`
- **Contradictions:** Technical implementation exists (`test_oq013_totp_mfa.py` passes locally), while formal PO sign-off in governance records remains unresolved.
- **Available Options:** Approve TOTP MFA scope for privileged roles (Option A) or require MFA for all roles / alternative IdP.
- **Security & Operational Impact:** Protects privileged admin/operator access; requires `TB-06` shared persistent MFA store before multi-worker production.
- **Dependencies:** `TB-06` (multi-worker state), `OQ-014` (TOTP secret storage).
- **Consequence of Deferring:** Privileged MFA policy remains formally unapproved.
- **Approval:** `____________________`
- **Decision Date:** `____________________`
- **Project Owner Comments:** `____________________`

---

## 5. OQ-014 — Production SecretStore Selection

- **Exact Question:** Does the Project Owner approve `AwsSecretsManagerStore` (`secretsmanager://`) with IAM workload identity and KMS CMK encryption for production, replacing bootstrap `FileSecretStore` (`file://`)?
- **Existing Status:** `UNRESOLVED` (locally tested with `botocore.stub`; production approval & AWS validation `OPEN`)
- **Historical Source References:** `platform/erasyntech_control/secrets.py`, `deploy/aws/iam-secretsmanager-policy-template.json`, `OQ-014-PRODUCTION-SECRETSTORE-READINESS-PACKAGE.md`
- **Contradictions:** `AwsSecretsManagerStore` is implemented and stub-tested locally, but no AWS account/IAM/KMS validation or PO sign-off exists.
- **Available Options:** Approve `AwsSecretsManagerStore` (Option A) or specify an alternative secret manager.
- **Security & Operational Impact:** `build_secret_store("production")` fails closed and prohibits `FileSecretStore`.
- **Dependencies:** `OQ-020` (AWS Singapore/Mumbai KMS keys), `OQ-013` (TOTP secret storage).
- **Consequence of Deferring:** Production credential and TOTP secret management cannot be activated.
- **Approval:** `____________________`
- **Decision Date:** `____________________`
- **Project Owner Comments:** `____________________`

---

## 6. OQ-015 — Governance Reconciliation Item

- **Exact Question:** Reconcile and formally confirm the Project Owner decision for `OQ-015` per `08-PROJECT-OWNER-DECISION-REGISTER.md`.
- **Existing Status:** `UNRESOLVED` (formal approval status requires reconciliation)
- **Historical Source References:** `01-PHASE-7-GOVERNANCE-RECONCILIATION.md`, `08-PROJECT-OWNER-DECISION-REGISTER.md`
- **Consequence of Deferring:** Governance register remains open.
- **Approval:** `____________________`
- **Decision Date:** `____________________`
- **Project Owner Comments:** `____________________`

---

## 7. OQ-018 — Localization (`en-US` / `bn-BD`) & Currency Decision

- **Exact Question:** Formally confirm the Project Owner decision for `OQ-018` (`en-US` / `bn-BD` UI localization and `BDT` / `USD` multi-currency scope) per `08-PROJECT-OWNER-DECISION-REGISTER.md`.
- **Existing Status:** `UNRESOLVED` (locally implemented/tested in `localization.test.tsx`; formal PO approval requires reconciliation)
- **Historical Source References:** `08-PROJECT-OWNER-DECISION-REGISTER.md`, `frontend/src/__tests__/localization.test.tsx`
- **Consequence of Deferring:** Formal governance closure for OQ-018 remains open.
- **Approval:** `____________________`
- **Decision Date:** `____________________`
- **Project Owner Comments:** `____________________`

---

## 8. OQ-019 — Bangladesh Statutory, Tax & Privacy Sign-Off

- **Exact Question:** Does the Project Owner accept the Bangladesh CA and Legal Counsel review scope and authorize engaging qualified external professionals to sign off on `OQ-019-BANGLADESH-CA-LEGAL-FINAL-SIGNOFF-PACKAGE.md`?
- **Existing Status:** `OPEN` (awaiting qualified Bangladesh CA and legal sign-off)
- **Historical Source References:** `OQ-019-BANGLADESH-CA-LEGAL-FINAL-SIGNOFF-PACKAGE.md`, `platform/tests/test_oq019_bangladesh_localization.py`
- **Consequence of Deferring:** Commercial launch in Bangladesh cannot claim statutory VAT/Mushak/VDS/PDPA compliance.
- **Approval:** `____________________`
- **Decision Date:** `____________________`
- **Project Owner Comments:** `____________________`
