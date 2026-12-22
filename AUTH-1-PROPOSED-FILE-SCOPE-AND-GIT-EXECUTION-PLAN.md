# AUTH-1 — Proposed File Scope and Git Execution Plan

**Date:** 2026-12-11  
**Project:** `D:\Erasyntech-ERP`  
**Current HEAD:** `56ca9f4d03743c5de6c70c8fc8777e3a15e3261f` (`main`, `36` tracked files, `0` staged, `15` modified tracked, `454` untracked prior to this document)  
**Status:** PROPOSAL FOR PROJECT OWNER APPROVAL (`AUTH-1` NOT YET GRANTED — zero Git staging, commits, remotes, or pushes performed)

---

## 1. Remote & Pull-Request Workflow

- **Documented remote status:** Read-only inspection (`git remote -v`, `planning/implementation/GIT-REPOSITORY-INTEGRITY-CLASSIFICATION-REPORT.md:17`, `README.md`, `AGENTS.md`) confirms **no Git remote URL is configured or documented** in the repository. No remote URL has been invented or added.
- **Recommended branch & PR workflow:**
  1. Owner provides the canonical GitHub repository HTTPS/SSH remote URL (`origin`).
  2. Under explicit `AUTH-1` authorization, create a feature branch from `main` (`56ca9f4`): e.g. `chore/phase7-ci-baseline`.
  3. Stage and commit **only** the approved `AUTH-1` scope below (excluding scratch/temporary/Phase-8-design files unless separately authorized).
  4. Push `chore/phase7-ci-baseline` to `origin` and open a Pull Request targeting `main`. Never push directly to `main` or bypass `erasyntech-phase7-ci-protection`.
- **How the 4 required checks execute on the PR:**
  - `.github/workflows/ci.yml` triggers on `pull_request` (line 6) and `push: branches: [main, master]` (lines 4–5).
  - Opening the PR against `main` automatically runs all 4 required checks in `erasyntech-phase7-ci-protection`:
    1. `platform-control-plane` (`ci.yml:10`)
    2. `bff-unit` (`ci.yml:41`)
    3. `proteus-tier` (`ci.yml:72` — now aligned to `${{ secrets.CI_PG_PASSWORD }}` per `P7-R07`)
    4. `frontend` (`ci.yml:183`)

---

## 2. Proposed File Inventory (Grouped for `AUTH-1` Review)

### Group A — Required Phase 7 Implementation Files (**INCLUDE in AUTH-1**)

| Path | Git Status | Why Required | Safe for AUTH-1? |
|---|---|---|---|
| `platform/README.md` | Modified tracked | Control-plane docs updated for Phase 6/7 modules | Yes |
| `platform/erasyntech_control/__init__.py` | Modified tracked | Exports Phase 6/7 control-plane APIs | Yes |
| `platform/erasyntech_control/entitlements.py` | Modified tracked | Fail-closed entitlement & timestamp updates | Yes |
| `platform/erasyntech_control/errors.py` | Modified tracked | `SecretStoreError`, provisioning/admin errors | Yes |
| `platform/erasyntech_control/repositories.py` | Modified tracked | `last_verified_at` & timezone validation | Yes |
| `platform/erasyntech_control/resolution.py` | Modified tracked | `PlatformOperatorPrincipal` & permissions | Yes |
| `platform/erasyntech_control/validation.py` | Modified tracked | `ZoneInfo` & credential-embedding rejection | Yes |
| `platform/tests/conftest.py` | Modified tracked | Disposable control DB test fixture | Yes |
| `platform/tests/test_entitlements.py`, `test_lifecycle.py`, `test_migration_003.py`, `test_migrations.py`, `test_resolution.py` | Modified tracked | Phase 6/7 control-plane test coverage | Yes |
| `platform/erasyntech_control/admin.py`, `localization.py`, `provisioning.py`, `retention.py`, `secrets.py` | Untracked | Core Phase 6/7 tenant provisioning, secrets, retention, BD localization | Yes |
| `platform/tests/test_aws_secrets_manager.py`, `test_disaster_recovery.py`, `test_oq019_bangladesh_localization.py`, `test_oq020_regional_topology.py`, `test_provisioning.py`, `test_retention_policy.py`, `test_secrets.py` | Untracked | Automated tests for Phase 7 platform requirements | Yes |
| `bff/erasyntech_bff/__init__.py`, `app.py`, `control_plane_backend.py`, `mfa.py`, `security.py`, `tryton_adapter.py`, `bff/README.md` | Untracked | FastAPI BFF, TOTP MFA, Tryton 8.0 adapter, security controls | Yes |
| `bff/tests/test_bff_security_and_tryton.py`, `test_oq013_totp_mfa.py`, `test_phase6_multitenant_platform.py`, `test_phase7_closure_security.py`, `test_phase7_security_and_reliability.py`, `test_tb06_multiworker_shared_state.py` | Untracked | BFF unit, security, MFA, TB-06, and multi-tenant DB tests | Yes |
| `tryton_integration/__init__.py`, `dependency_gate.py`, `ir_queue_guard.py`, `queue_context.py`, `tryton_integration/README.md` | Untracked | Tryton 8.0 DAG gate and `ir.queue` tenant-context guard | Yes |
| `tryton_integration/tests/test_oq018_localization_and_currency.py`, `test_oq019_tryton_bd_tax.py`, `test_phase3_core_erp.py`, `test_phase4_operations.py`, `test_tb02_ir_queue_integration.py`, `test_tb02_queue_context.py` | Untracked | Tryton core, operations, localization, BD tax, and TB-02 tests | Yes |
| `frontend/` (`90` untracked source/test/config files, excl. `.next/` & `node_modules/` & `next-env.d.ts` per `.gitignore`) | Untracked | Next.js 16 frontend required by `frontend` CI job | Yes |

### Group B — Required CI Workflow & Configuration Files (**INCLUDE in AUTH-1**)

| Path | Git Status | Why Required | Safe for AUTH-1? |
|---|---|---|---|
| `.gitignore` | Modified tracked | AUTH-8 E1–E3 rules (`next-env.d.ts`, `*.tsbuildinfo`, `!.env.example`) | Yes |
| `.github/workflows/ci.yml` | Untracked | Defines the 4 required CI checks (`P7-R07` fixed) | Yes |
| `bff/.env.example` | Untracked | Non-secret env var template (AUTH-8 E3) | Yes |
| `tryton_integration/trytond.conf.template` | Untracked | Non-secret Tryton config template used by `proteus-tier` | Yes |
| `frontend/.nvmrc` | Untracked | Node 22 pin referenced by `ci.yml:195` | Yes |
| `deploy/aws/iam-secretsmanager-policy-template.json`, `deploy/aws/validate_secretsmanager_nonprod.py` | Untracked | OQ-014 non-prod AWS IAM template & validation script | Yes |
| `deploy/staging/pgbouncer.ini`, `postgresql-pitr.conf`, `run_pitr_drill.sh`, `run_tb06_staging.sh` | Untracked | TB-06 & OQ-017 staging configs/scripts | Yes |
| `scripts/oq017_pitr_drill.py`, `phase7_load_benchmark.py`, `run_gate5_disposable.py`, `tb06_multiworker_benchmark.py`, `extract_tryton_deps.py`, `validate_requirements.py` | Untracked | Phase 7 verification & benchmark scripts | Yes |
| `decisions/architecture-decisions/ADR-001-*.md`, `ADR-002-*.md`, `ADR-003-*.md`, `README.md` | Untracked | Architecture Decision Records | Yes |

### Group C — Required Migrations & Dependencies (**INCLUDE in AUTH-1**)

| Path | Git Status | Why Required | Safe for AUTH-1? |
|---|---|---|---|
| `platform/erasyntech_control/sql/004_tenant_provisioning_attempts.sql` | Untracked | Control DB migration 004 asserted by `platform/tests` | Yes |
| `platform/pyproject.toml` | Modified tracked | `tzdata` & package metadata | Yes |
| `platform/requirements-lock.txt` | Untracked | Pre-existing platform lock (hashed locks await separate placement auth) | Yes |
| `bff/pyproject.toml` | Untracked | Needed by `.venv-ci-bff/bin/pip install -e "./bff[dev]"` | Yes |
| `tryton_integration/pyproject.toml` | Untracked | Needed by `.venv-ci-tryton/bin/pip install -e "./tryton_integration[dev]"` | Yes |
| `frontend/package.json`, `frontend/pnpm-lock.yaml` | Untracked | Needed by `pnpm install --frozen-lockfile` in `frontend` CI job | Yes |

### Group D — Phase 7 Evidence & Documentation (**INCLUDE selectively or in companion PR**)

| Path | Git Status | Why Required | Safe for AUTH-1? |
|---|---|---|---|
| `planning/implementation/PHASE-7-*.md`, `OQ-013..020-*.md`, `TB-06-*.md`, `AUTH-*.md`, `GATE-1-*.md` (canonical Phase 1–7 docs) | Untracked | Audit trail, gate closure matrix, remediation register, test evidence | Yes (verify no secrets before staging) |
| `README.md`, `AGENTS.md`, `CLAUDE.md` | Untracked | Project identity and AI/developer governance rules | Yes |

### Group E — Unrelated, Scratch, or Design-Only Untracked Files (**EXCLUDE from AUTH-1**)

| Path / Pattern | Git Status | Reason to Exclude | Safe for AUTH-1? |
|---|---|---|---|
| Root `temp_*.txt`, `sec*.txt`, `conf*.txt`, `edu_conf.txt`, `hea_conf.txt`, `ngo_conf.txt`, `ret_conf.txt`, `exec*.txt`, `mod_*.txt`, `industry_tables.txt`, `mfg_head.txt`, `phases_task42_*.txt`, `task41_*.txt`, `completion-report-phase2-*.txt`, `python_investigate.py`, `verify_proposal.py` | Untracked | Temporary investigation scratch artifacts | **No — exclude** |
| Root `PHASE_4_TASK42_*.md`, `AUDIT-FINDINGS*.md/.txt`, `WORKSTREAM-*.md`, `CONSOLIDATED-PHASE7-REMEDIATION-REPORT.md`, `FINAL-*.md/.txt`, `TERMINAL3-SUMMARY.md`, `AUDIT-TERMINAL3-PHASE7-REMEDIATION.md` | Untracked | Intermediate/root audit summaries (superseded by `planning/implementation/` canonical reports) | **No — exclude** |
| `planning/module-planning/*.txt`, `planning/module-planning/*.py` | Untracked | Module-planning scratch outputs/scripts | **No — exclude** |
| `planning/implementation/phase-8-design/` (`7` files) | Untracked | Design-only Phase 8 specs (`Phase 8 NOT AUTHORIZED` — keep out of Phase 7 CI commit) | **No — exclude** |

---

## 3. Risks & Explicit Project Owner Approval Points

### Risks
1. **Large untracked surface:** Staging by directory (`git add .`) would accidentally commit scratch `.txt` files and `phase-8-design/`. Explicit path-scoped `git add` is mandatory.
2. **Secret scan before staging:** Although prior static scans were clean, a final check must confirm zero `.env` or `tryton-dev/` files are staged.
3. **CI `tryton_integration` editable install:** `ci.yml:96` installs `./platform`, `./tryton_integration[dev]`, `./bff[dev]` on Ubuntu; first PR run will verify Linux clean-checkout behavior.

### Explicit Owner Approval Points (`AUTH-1`)
1. Provide the **GitHub `origin` remote URL** (HTTPS or SSH).
2. Approve creating branch **`chore/phase7-ci-baseline`** from `main` (`56ca9f4`).
3. Approve staging & committing **Groups A + B + C** (and optionally **Group D** canonical docs), while **excluding Group E**.
4. Approve pushing `chore/phase7-ci-baseline` and opening a PR to `main` to trigger the 4 required checks in `erasyntech-phase7-ci-protection`.
