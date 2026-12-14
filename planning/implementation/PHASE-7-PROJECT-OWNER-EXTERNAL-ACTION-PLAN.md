# Erasyntech ERP — Phase 7 Project Owner External Action Plan

**Date:** 2026-12-11  
**Project:** `D:\Erasyntech-ERP`  
**Audience:** Project Owner (beginner-friendly, non-destructive action guide)  
**Scope:** ONLY the remaining external Phase 7 gates that require Project Owner action, external infrastructure, accounts, or professional sign-offs. All local Phase 7 technical work (`AUTH-2` Blocks A–F, `GATE-5` 24/24 DB tests, `AUTH-6`/`D8` runtime checks, local PG 18.6 PITR RPO/RTO drill, and backend/frontend suites) is already complete.

---

## 1. Executive Summary

Phase 7 currently stands at **CONDITIONAL PASS**. Every technical check that can run locally on `D:\Erasyntech-ERP` has passed. To move from **CONDITIONAL PASS** to a genuine, evidence-backed **FULL PASS**, 8 external gates remain open because they require external accounts, a Linux staging host, GitHub repository settings, or independent human/professional reviewers.

You do **not** need to write code or run complex database commands yourself. Your role is to:
1. Provision or grant access to the required non-production accounts/servers.
2. Provide safe, non-production test references (never paste real passwords or secret keys into chat or source files).
3. Engage the required independent reviewers (accessibility, Bangladesh CA, legal counsel, Bengali reviewer).
4. Authorize Antigravity to execute the prepared verification scripts once a prerequisite is ready.

---

## 2. Prioritized Categories & Safest Execution Order

### Category A — No-Cost or Already Available Prerequisites
1. **AUTH-7** (GitHub Actions `CI_PG_PASSWORD`, branch protection, clean-checkout CI) — uses your existing GitHub repository (free GitHub Actions minutes for standard runners, or existing org plan).

### Category B — Prerequisites Requiring an Account or Access
2. **OQ-014** (Non-production AWS account, AWS CLI, Secrets Manager, KMS, IAM) — requires a non-production AWS account and an IAM user/role with scoped permissions.

### Category C — Prerequisites Potentially Requiring Paid Infrastructure
3. **TB-06** (External Linux staging server + PgBouncer) — requires a dedicated Linux host (can share the same temporary staging host as OQ-017).
4. **OQ-017** (External Linux PostgreSQL 18.6 PITR, RPO, and RTO validation) — runs on the same Linux staging host as TB-06.
5. **OQ-020** (Singapore `ap-southeast-1` to Mumbai `ap-south-1` DR validation) — requires non-prod AWS resources across two regions (can be torn down immediately after the synthetic drill to minimize cost).

### Category D — Professional Review and Sign-Off
6. **G-06 / G-07** (Bengali localization and currency professional review).
7. **WCAG** (Independent WCAG 2.1 AA live-browser and assistive-technology audit).
8. **OQ-019** (Bangladesh Chartered Accountant and legal review — also feeds PDPA 2026 cross-border approval for OQ-020).

### Recommended Safest Execution Order & Dependencies
1. **Start First: AUTH-7 (GitHub CI)** — zero cost, immediately proves clean-checkout reproducibility on GitHub Actions, and validates all unit/DB/frontend tests in a clean Linux runner. *(Depends on your `AUTH-1` authorization to stage/commit the working tree.)*
2. **Second: TB-06 + OQ-017 (Single Linux Staging Host)** — one temporary Ubuntu/Debian Linux VM with PostgreSQL 18.6 + PgBouncer satisfies both gates.
3. **Third: OQ-014 (Non-Prod AWS Account + KMS/Secrets Manager)** — establishes AWS CLI + IAM + KMS in `ap-southeast-1`.
4. **Fourth: OQ-020 (Regional DR `ap-southeast-1` → `ap-south-1`)** — depends on OQ-014's AWS account/KMS setup **and** OQ-019's PDPA 2026 legal opinion for cross-border data transfer.
5. **Parallel Track (Start Anytime): G-06/G-07, WCAG Live Audit, and OQ-019 CA/Legal Review** — human/professional reviews can run in parallel with infrastructure setup because they take calendar time to schedule.

---

## 3. Master Project Owner Action Checklist

- [ ] **1. AUTH-7:** Authorize Git staging/commit (`AUTH-1`), add `CI_PG_PASSWORD` to GitHub Repository Secrets, and confirm branch-protection required check names (`platform-control-plane`, `bff-unit`, `proteus-tier`, `frontend`).
- [ ] **2. TB-06:** Provision (or provide SSH access to) a temporary non-production Linux staging host with PostgreSQL 18.6 and PgBouncer (`pool_mode = session`).
- [ ] **3. OQ-017:** On that same Linux staging host, authorize Antigravity to run `deploy/staging/run_pitr_drill.sh` (disposable cluster, zero production data).
- [ ] **4. OQ-014:** Create/identify a non-production AWS account, install/configure AWS CLI locally with a scoped non-prod IAM profile, create 1 KMS key + 1 test secret in `ap-southeast-1`, and provide only the `secretsmanager://...` reference name.
- [ ] **5. OQ-020:** Authorize temporary non-prod `ap-southeast-1` → `ap-south-1` backup/DR validation resources (or approve estimated cost) and obtain PDPA 2026 cross-border legal sign-off.
- [ ] **6. G-06 / G-07:** Engage a native Bengali reviewer to verify `bn-BD` UI strings, Bangla numerals/dates, and `৳` / `$` currency rendering.
- [ ] **7. WCAG:** Engage an independent accessibility reviewer to run live-browser `axe` + keyboard + screen-reader (NVDA/JAWS/VoiceOver) checks.
- [ ] **8. OQ-019:** Engage a Bangladesh Chartered Accountant and legal counsel to review and sign the BD statutory pack (Mushak 6.3/9.1, VDS/TDS, ICAB BAS/BFRS, PDPA 2026).

---

## 4. Detailed Requirements per External Task

### Task 1: AUTH-7 — GitHub Actions `CI_PG_PASSWORD`, Branch Protection & Clean-Checkout CI *(Start Here)*
- **Why required:** Local tests ran on your Windows machine, not on a clean GitHub checkout. `AUTH-7` proves that a fresh clone builds and passes all 4 CI jobs (`platform-control-plane`, `bff-unit`, `proteus-tier`, `frontend`).
- **Account / Service needed:** Your GitHub repository (`Settings` admin access).
- **Minimum technical specs:** GitHub Actions Ubuntu runner (configured in `.github/workflows/ci.yml`), PostgreSQL 18.6 digest-pinned service container, Node 22 (`.nvmrc`), pnpm 11.
- **Payment required?** No (standard GitHub Actions free tier / existing repo plan).
- **Estimated cost:** \$0 on public repos or within free monthly private-repo minutes (quotation/plan check only if org minutes are exhausted).
- **Access / permission you must provide:** Authorization (`AUTH-1`) for Antigravity to stage/commit or push to a branch, plus your confirmation of GitHub secret + branch-protection setup.
- **Step-by-step setup (beginner-friendly):**
  1. Open your GitHub repository in a browser → click **Settings** → **Secrets and variables** → **Actions**.
  2. Click **New repository secret**. Name it **`CI_PG_PASSWORD`**, enter a strong random password (e.g., 24+ characters), and click **Add secret**.
  3. Go to **Settings** → **Branches** → edit your `main` branch protection rule and ensure the required status checks match the 4 CI job names: `platform-control-plane`, `bff-unit`, `proteus-tier`, `frontend`.
  4. Tell Antigravity you are ready and grant `AUTH-1` staging/commit authorization on a feature/PR branch.
- **NEVER paste into chat or source files:** The value of `CI_PG_PASSWORD`, GitHub Personal Access Tokens (PATs), or SSH private keys.
- **What Antigravity will do next:** Stage/commit the authorized files, trigger `.github/workflows/ci.yml`, inspect the workflow run logs, and verify 0 skipped tests.
- **Completion verification:** Green GitHub Actions workflow run URL + JUnit/step logs showing all 4 jobs passed on a clean checkout.
- **Gate closed:** **AUTH-7**.

---

### Task 2: TB-06 — External Linux Staging Server & PgBouncer
- **Why required:** Tryton 8.0 and `TenantProvisioningService` rely on session-level PostgreSQL advisory locks (`pg_advisory_lock`). We must prove 4-worker BFF + Tryton concurrency works through PgBouncer (`pool_mode = session`) on Linux, not just Windows.
- **Account / Server needed:** A disposable Linux staging VM (Ubuntu 22.04/24.04 or Debian 12) with SSH access.
- **Minimum technical specs:** Linux x86_64, 4 vCPU, 8 GB RAM, 40 GB SSD, Python 3.11, PostgreSQL 18.6 (`max_connections >= 100`), PgBouncer (`pool_mode = session`, `max_client_conn = 300`, per `deploy/staging/pgbouncer.ini`).
- **Payment required?** Potentially yes (unless you already have an unused Linux VM).
- **Estimated cost:** Quotation needed for your chosen VPS/cloud provider (short-lived hourly VM torn down after testing typically costs a few dollars; exact quote depends on provider).
- **Access / permission you must provide:** Non-production SSH access (or you can run the single command yourself and share the sanitized output log).
- **Step-by-step setup:**
  1. Provision a fresh non-production Ubuntu 24.04 VM.
  2. Install PostgreSQL 18.6, PgBouncer, and Python 3.11.
  3. Apply `deploy/staging/pgbouncer.ini` (ensuring `pool_mode = session` and `auth_type = scram-sha-256` with `/etc/pgbouncer/userlist.txt`).
  4. Clone the repo (no production data) and create `.venv-tryton`.
- **NEVER paste into chat or source files:** Root SSH passwords, SSH private keys (`.pem`/`.key`), or `/etc/pgbouncer/userlist.txt` password hashes.
- **What Antigravity will do next:** Run `bash deploy/staging/run_tb06_staging.sh` (which executes `test_phase6_multitenant_platform.py` and `scripts/tb06_multiworker_benchmark.py` through PgBouncer on port `6432`).
- **Completion verification:** Exit code `0`, `SHOW POOLS; SHOW STATS;` output, and 1..200 concurrent user benchmark passing with 0 pool exhaustion errors.
- **Gate closed:** **TB-06**.

---

### Task 3: OQ-017 — External Linux PostgreSQL 18.6 PITR, RPO & RTO Validation
- **Why required:** Although Antigravity already proved PITR locally on Windows PG 18.6 (`2.476s` RPO window, `7.543s` RTO), Phase 7 requires a measured PITR drill on a **Linux staging host** matching production tooling.
- **Account / Server needed:** Same Linux staging VM from Task 2 (TB-06).
- **Minimum technical specs:** PostgreSQL 18.6 server binaries (`initdb`, `pg_ctl`, `pg_basebackup`, `psql`), `wal_level = replica`, `archive_mode = on`, `archive_timeout = 300` (per `deploy/staging/postgresql-pitr.conf`), ~5 GB free disk space.
- **Payment required?** No additional cost if reusing the Task 2 Linux staging VM.
- **Estimated cost:** Included in Task 2 VM cost.
- **Access / permission you must provide:** Permission to run the disposable drill script on the staging VM (ports `55432`/`55433`, `/tmp/erasyntech_pitr_drill_*`).
- **Step-by-step setup:**
  1. Ensure PostgreSQL 18.6 binaries are on `PATH` on the Task 2 Linux staging VM.
  2. Confirm no production database is hosted on that VM.
- **NEVER paste into chat or source files:** Any real database credentials or customer data.
- **What Antigravity will do next:** Execute `bash deploy/staging/run_pitr_drill.sh`, which creates a disposable primary, takes `pg_basebackup`, records `T1`, simulates a `T2` incident, replays WAL to `T_TARGET`, verifies row restoration, and measures RPO (`<= 900s`) and RTO (`<= 7200s`).
- **Completion verification:** Output showing `1|t1_committed` restored, `t2_post_target` excluded, `RPO <= 900s`, and `RTO <= 7200s`.
- **Gate closed:** **OQ-017**.

---

### Task 4: OQ-014 — Non-Production AWS Account, AWS CLI, Secrets Manager, KMS & IAM
- **Why required:** Local tests use a mock/stub AWS client. Before production, we must prove `AwsSecretsManagerStore` retrieves a real secret encrypted with a Customer Managed KMS Key (`CMK`) under a least-privilege IAM policy, and fails closed when a secret is missing.
- **Account / Service needed:** A **non-production** AWS account (never production) + AWS CLI v2 installed on your workstation or staging host.
- **Minimum technical specs:** Region `ap-southeast-1` (Singapore), 1 KMS CMK, 1 IAM role/user scoped to `deploy/aws/iam-secretsmanager-policy-template.json`, 1 dummy test secret (`erasyntech/nonprod-validation/test-secret`).
- **Payment required?** Yes (AWS account required; KMS CMK is ~\$1/month + ~\$0.40/secret/month, or free-tier eligible for API calls).
- **Estimated cost:** Approximately **\$1.50 – \$5.00/month** while the test KMS key and 1 secret exist (per standard AWS KMS/Secrets Manager pricing; exact bill depends on AWS account tier).
- **Access / permission you must provide:** A temporary non-production AWS CLI profile (`AWS_PROFILE`) configured on the machine, plus the non-prod secret reference (`secretsmanager://ap-southeast-1/...`).
- **Step-by-step setup:**
  1. Log into your **non-production** AWS Console and select region **`ap-southeast-1` (Singapore)**.
  2. Go to **KMS** → **Create key** (Symmetric) → note the Key ARN.
  3. Go to **Secrets Manager** → **Store a new secret** → Other type of secret → put a dummy test value (e.g. `dummy-oq014-test-only`) → select your KMS key → name it `erasyntech/nonprod-validation/test-secret`.
  4. Go to **IAM** → create a least-privilege role/policy using `deploy/aws/iam-secretsmanager-policy-template.json` (replacing `<AWS_REGION>`, `<AWS_ACCOUNT_ID>`, `<SECRET_PREFIX>`, `<KMS_KEY_ID>`).
  5. Install AWS CLI v2 locally (`aws configure --profile erasyntech-nonprod`).
- **NEVER paste into chat or source files:** `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`, `AWS_SESSION_TOKEN`, or the test secret's plaintext value.
- **What Antigravity will do next:** Run `python deploy/aws/validate_secretsmanager_nonprod.py --secret-ref secretsmanager://ap-southeast-1/erasyntech/nonprod-validation/test-secret` (which never prints secret values) and verify retrieval + fail-closed missing-secret handling.
- **Completion verification:** Script exit code `0` (`RETRIEVED OK ... value=<REDACTED>` and `MISSING-SECRET FAIL-CLOSED OK`).
- **Gate closed:** **OQ-014**.

---

### Task 5: OQ-020 — Singapore (`ap-southeast-1`) to Mumbai (`ap-south-1`) DR Prerequisites & Validation
- **Why required:** Approved architecture designates Singapore (`ap-southeast-1`) as primary and Mumbai (`ap-south-1`) as DR. Cross-region backup/failover must be validated with synthetic data, and cross-border transfer must be legally cleared under Bangladesh PDPA 2026.
- **Account / Service needed:** Same non-prod AWS account from Task 4 + Bangladesh legal counsel (from Task 8).
- **Minimum technical specs:** S3 bucket in `ap-southeast-1` with Cross-Region Replication (CRR) to `ap-south-1` (KMS-encrypted), temporary non-prod PG 18.6 restore test in `ap-south-1` (synthetic data only).
- **Payment required?** Yes (short-lived AWS S3/EC2/RDS test resources).
- **Estimated cost:** Full production-like multi-AZ + DR is estimated at **\$415 – \$1,000/month** in `OQ-020-LATENCY-AND-COST-ASSESSMENT.md`; for a **1-day temporary synthetic DR drill** torn down immediately afterward, a quotation/cost cap should be approved separately before provisioning.
- **Access / permission you must provide:** Explicit cost approval for temporary DR drill resources + signed PDPA 2026 cross-border legal opinion.
- **Step-by-step setup:**
  1. Obtain PDPA 2026 cross-border legal sign-off (Task 8) before any non-synthetic data leaves Bangladesh/Singapore.
  2. Create two temporary KMS-encrypted S3 buckets (`ap-southeast-1` primary, `ap-south-1` replica) and enable CRR.
  3. Upload a synthetic `pg_basebackup` + WAL archive to `ap-southeast-1`, verify replication to `ap-south-1`, and restore on a temporary `ap-south-1` instance.
- **NEVER paste into chat or source files:** AWS credentials, bucket keys, or any real customer data.
- **What Antigravity will do next:** Document the measured CRR lag, `ap-south-1` restore RTO/RPO, and attach the legal sign-off to `OQ-020-REGIONAL-DR-FINAL-VALIDATION-PACKAGE.md`.
- **Completion verification:** Synthetic restore log from `ap-south-1` + signed PDPA 2026 legal checklist.
- **Gate closed:** **OQ-020**.

---

### Task 6: G-06 / G-07 — Bengali Localization & Currency Professional Review
- **Why required:** Automated tests verify code logic, but a native Bengali speaker must verify that `bn-BD` translations are natural/accurate and that Bangla numerals, dates, and `৳` / `$` currency symbols render cleanly in the UI.
- **Professional needed:** Native Bengali (Bangla) language / localization reviewer.
- **Minimum technical specs:** Access to the running local frontend (`pnpm dev` / `pnpm start` in `frontend/`) or screenshots/message bundles (`frontend/src/i18n/`).
- **Payment required?** Potentially yes (if hiring an external reviewer; \$0 if handled by an internal native-speaking team member).
- **Estimated cost:** Quotation needed if external; \$0 if internal.
- **Access / permission you must provide:** Reviewer assignment and written sign-off.
- **Step-by-step setup:**
  1. Assign a native Bengali reviewer.
  2. Have Antigravity start the local frontend preview (`http://localhost:3000`) or export the `bn-BD` string table.
  3. Reviewer checks `en-US` ↔ `bn-BD` toggle, date formats, Bangla numerals, and `৳` (BDT) / `$` (USD) display across public, onboarding, portal, and ERP screens.
- **NEVER paste into chat or source files:** Real user accounts or production API tokens.
- **What Antigravity will do next:** Fix any reported translation/formatting typos locally and re-run `pnpm test` + `pnpm build`.
- **Completion verification:** Signed reviewer checklist recorded in `OQ-018-LOCALIZATION-AND-TRANSLATION-MATRIX.md`.
- **Gates closed:** **G-06** and **G-07**.

---

### Task 7: WCAG — Independent WCAG 2.1 AA Live-Browser & Assistive-Technology Audit
- **Why required:** JSDOM/Vitest (`37/37` passed) cannot test real browser focus rings, color contrast rendering, zoom reflow, or screen-reader announcements.
- **Professional needed:** Independent accessibility auditor (or QA specialist using `axe DevTools`, keyboard-only navigation, and NVDA/JAWS/VoiceOver).
- **Minimum technical specs:** Chrome/Edge/Firefox + `axe` browser extension + NVDA (Windows) or VoiceOver (macOS) testing against `frontend/`.
- **Payment required?** Potentially yes (quotation needed for an external auditor; \$0 if internal QA).
- **Estimated cost:** Quotation needed.
- **Access / permission you must provide:** Auditor engagement and written audit report.
- **Step-by-step setup:**
  1. Engage an independent accessibility reviewer.
  2. Reviewer tests public routes (`/`, `/pricing`, `/login`, `/register`, `/onboarding`), `/portal/*`, `/erp`, and `/admin` using `axe`, keyboard (`Tab`/`Shift+Tab`/`Enter`/`Esc`), 200% zoom, and screen reader.
- **NEVER paste into chat or source files:** Admin passwords or session cookies.
- **What Antigravity will do next:** Remediate any reported contrast/ARIA/focus defects and re-run `pnpm test` + `pnpm build`.
- **Completion verification:** Audit report showing **0 critical and 0 serious** WCAG 2.1 AA violations.
- **Gate closed:** **WCAG**.

---

### Task 8: OQ-019 — Bangladesh Chartered Accountant & Legal Review
- **Why required:** Technical BD tax rules (`Decimal`, `Mushak` fields, `VAT`/`SD`/`VDS`/`TDS`) and PDPA 2026 controls are implemented, but only a licensed Bangladesh Chartered Accountant (CA) and legal counsel can certify statutory compliance.
- **Professional needed:** Bangladesh Chartered Accountant (ICAB) + Bangladesh legal counsel.
- **Minimum technical specs:** Review of `planning/implementation/OQ-019-BANGLADESH-CA-LEGAL-FINAL-SIGNOFF-PACKAGE.md`, `OQ-019-PDPA-2026-DATA-PROTECTION-ASSESSMENT.md`, and `OQ-020-DATA-RESIDENCY-LEGAL-CHECKLIST.md`.
- **Payment required?** Yes (professional engagement fees).
- **Estimated cost:** Quotation needed from your CA firm and legal counsel.
- **Access / permission you must provide:** Engage professionals and provide their signed review letters/checklists.
- **Step-by-step setup:**
  1. Share the `OQ-019` and `OQ-020` review packages with your CA and legal counsel.
  2. Obtain written sign-off on: (a) VAT/SD Act 2012, Income Tax Act 2023, Mushak 6.3/9.1, and ICAB BAS/BFRS; (b) PDPA 2026 controller/processor duties and cross-border Singapore/Mumbai transfer legality.
- **NEVER paste into chat or source files:** Company TIN/BIN certificates, private legal retainers, or client tax records.
- **What Antigravity will do next:** Record the signed approval references in `PHASE-7-GATE-CLOSURE-MATRIX.md` and unblock `OQ-020` legal clearance.
- **Completion verification:** Signed CA review letter + signed legal opinion/checklist.
- **Gate closed:** **OQ-019** (and legal prerequisite for **OQ-020**).

---

## 5. Explicitly Unresolved Questions (Requiring Owner Decision)
1. **AUTH-1 / Git Strategy:** Which branch/PR should Antigravity use when staging and committing the working tree for `AUTH-7` CI verification?
2. **Staging Hosting Provider:** Which cloud/VPS provider will host the temporary Linux staging VM for `TB-06` and `OQ-017`?
3. **AWS Non-Prod Account & Cost Cap:** Confirm the non-production AWS account ID and maximum budget cap for `OQ-014` and `OQ-020` synthetic drills.
4. **Reviewer Assignments:** Who will perform the `G-06`/`G-07` Bengali review, `WCAG` live audit, and `OQ-019` CA/legal sign-offs?
