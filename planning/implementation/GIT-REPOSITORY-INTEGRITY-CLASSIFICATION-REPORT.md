# Erasyntech ERP — Git Repository Integrity and File Classification Report

- **Audit date (machine):** 2026-12-10
- **Project root:** `D:\Erasyntech-ERP`
- **Audit type:** READ-ONLY. No `git add/commit/reset/clean`, no delete/move/rename/overwrite, no `.gitignore` modification, no staging, no deployment/staging scripts were run by this audit. The only repository file created by this audit is this report itself.
- **Baseline moment:** counts below are the pre-report `git status` snapshot. Creating this report adds exactly one further untracked file (`planning/implementation/GIT-REPOSITORY-INTEGRITY-CLASSIFICATION-REPORT.md`), which is therefore not in Appendix A and must be classified/staged only under a future approved staging group.

## 1. Repository baseline

- Branch: `main`
- HEAD: `56ca9f4d03743c5de6c70c8fc8777e3a15e3261f`
- Recent history:
  - `56ca9f4 (HEAD -> main) fix(platform): correct nine MOD-ID registry mappings in migration 003`
  - `8dcb487 docs(module-planning): correct nine MOD-ID identities against canonical catalog`
  - `c157591 feat(platform): module registry and fail-closed tenant entitlements`
  - `31c05ad feat(platform): control database foundation with tenant registry and lifecycle`
- Remotes (`git remote -v`): (none)
- Tracked files (`git ls-files`): **36**
- Modified tracked files (unstaged): **15**
- Staged files (`git diff --cached --stat`): **none** — '(empty)'
- Untracked files (`git status --porcelain --untracked-files=all`): **406** (pre-report baseline; see note above)

`git diff --stat` (unstaged, pre-report):
```
.gitignore                                  |  8 +++
 platform/README.md                          | 20 ++++--
 platform/erasyntech_control/__init__.py     | 96 ++++++++++++++++++++++++++++-
 platform/erasyntech_control/entitlements.py | 12 +++-
 platform/erasyntech_control/errors.py       | 20 ++++++
 platform/erasyntech_control/repositories.py | 12 +++-
 platform/erasyntech_control/resolution.py   | 42 +++++++++++++
 platform/erasyntech_control/validation.py   | 63 +++++++++++++++++++
 platform/pyproject.toml                     |  1 +
 platform/tests/conftest.py                  |  5 +-
 platform/tests/test_entitlements.py         | 27 ++++++++
 platform/tests/test_lifecycle.py            | 14 +++++
 platform/tests/test_migration_003.py        | 11 +++-
 platform/tests/test_migrations.py           |  4 ++
 platform/tests/test_resolution.py           |  1 +
 15 files changed, 324 insertions(+), 12 deletions(-)
```

Modified tracked files:
- `.gitignore`
- `platform/README.md`
- `platform/erasyntech_control/__init__.py`
- `platform/erasyntech_control/entitlements.py`
- `platform/erasyntech_control/errors.py`
- `platform/erasyntech_control/repositories.py`
- `platform/erasyntech_control/resolution.py`
- `platform/erasyntech_control/validation.py`
- `platform/pyproject.toml`
- `platform/tests/conftest.py`
- `platform/tests/test_entitlements.py`
- `platform/tests/test_lifecycle.py`
- `platform/tests/test_migration_003.py`
- `platform/tests/test_migrations.py`
- `platform/tests/test_resolution.py`

Tracked files at baseline (`git ls-files`, 36):
- `.gitignore`
- `planning/module-planning/ACTIVATION-DEPENDENCY-GRAPH-V2.md`
- `planning/module-planning/COMMON-ERP-MODULE-CATALOG-AND-CLASSIFICATION.md`
- `planning/module-planning/MOD-ID-CLASSIFICATION-RECONCILIATION.REPORT.md`
- `planning/module-planning/MOD-ID-DEPENDENCY-VIEW.md`
- `planning/module-planning/MOD-ID-TRYTON-MAPPING.md`
- `planning/module-planning/MODULE-ACTIVATION-RULES-V2.md`
- `planning/module-planning/TASK-4.4-STEP3-CLOSURE-RECORD.md`
- `planning/module-planning/TRYTON-DEPENDS-EVIDENCE-LOG.md`
- `platform/README.md`
- `platform/erasyntech_control/__init__.py`
- `platform/erasyntech_control/config.py`
- `platform/erasyntech_control/entitlements.py`
- `platform/erasyntech_control/errors.py`
- `platform/erasyntech_control/lifecycle.py`
- `platform/erasyntech_control/migrations.py`
- `platform/erasyntech_control/models.py`
- `platform/erasyntech_control/modules.py`
- `platform/erasyntech_control/repositories.py`
- `platform/erasyntech_control/resolution.py`
- `platform/erasyntech_control/sql/001_control_db_core.sql`
- `platform/erasyntech_control/sql/002_module_registry_and_entitlements.sql`
- `platform/erasyntech_control/sql/003_correct_module_mapping_status.sql`
- `platform/erasyntech_control/validation.py`
- `platform/pyproject.toml`
- `platform/tests/conftest.py`
- `platform/tests/test_connections.py`
- `platform/tests/test_customers.py`
- `platform/tests/test_entitlements.py`
- `platform/tests/test_lifecycle.py`
- `platform/tests/test_migration_003.py`
- `platform/tests/test_migrations.py`
- `platform/tests/test_module_registry.py`
- `platform/tests/test_resolution.py`
- `platform/tests/test_tenants.py`
- `research/tryton/TRYTON-CAPABILITY-RESEARCH.md`

## 2. File counts

| Population | Count |
|---|---:|
| Tracked | 36 |
| Modified tracked | 15 |
| Staged | 0 |
| Untracked (pre-report baseline) | 406 |
| Untracked + this report (post-audit working tree) | 407 |
| Ignored entries, collapsed (`git status --ignored=matching`, `!!` lines) | 28 |
| Ignored individual files (`git ls-files --others --ignored --exclude-standard`) | 57786 (dominated by virtualenv/site-packages and `frontend/node_modules` internals; not enumerated file-by-file) |

Untracked by top-level directory:
- `(root)`: 78
- `.github`: 1
- `bff`: 12
- `decisions`: 4
- `deploy`: 5
- `frontend`: 12
- `frontend/src`: 79
- `planning/archive`: 1
- `planning/database-design`: 4
- `planning/implementation`: 121
- `planning/module-planning`: 41
- `planning/requirements`: 4
- `planning/vision`: 1
- `platform`: 14
- `research/architecture`: 10
- `research/graphify`: 1
- `research/industry-research`: 1
- `scripts`: 7
- `tryton_integration`: 10

Untracked by classification (must sum to untracked total):
- A. Essential application source code: **94**
- B. Automated tests: **30**
- C. Deployment/staging configuration: **8**
- D. Architecture/governance documentation: **48**
- E. Phase evidence and reports: **133**
- F. Research/reference material: **13**
- G. Temporary/generated output: **74**
- H. Build/cache artifacts: **1**
- I. Potentially sensitive or secret-bearing files: **0**
- J. Unknown — requires Project Owner review: **5**
- **Total: 406** (check: True)

Ignored paths collapsed (from `git status --ignored=matching`):
- `.pytest_cache/`
- `.venv-tryton-linux/.gitignore`
- `.venv-tryton-linux/.lock`
- `.venv-tryton-linux/CACHEDIR.TAG`
- `.venv-tryton-linux/bin/`
- `.venv-tryton-linux/lib/`
- `.venv-tryton-linux/lib64`
- `.venv-tryton-linux/pyvenv.cfg`
- `.venv-tryton/`
- `.venv/`
- `bff/erasyntech_bff/__pycache__/`
- `bff/tests/__pycache__/`
- `frontend/.next/`
- `frontend/node_modules/`
- `platform/.pytest_cache/`
- `platform/.venv-linux/.gitignore`
- `platform/.venv-linux/.lock`
- `platform/.venv-linux/CACHEDIR.TAG`
- `platform/.venv-linux/bin/`
- `platform/.venv-linux/lib/`
- `platform/.venv-linux/lib64`
- `platform/.venv-linux/pyvenv.cfg`
- `platform/erasyntech_control.egg-info/`
- `platform/erasyntech_control/__pycache__/`
- `platform/tests/__pycache__/`
- `tryton-dev/`
- `tryton_integration/__pycache__/`
- `tryton_integration/tests/__pycache__/`

Notes on ignored populations: `.venv/`, `.venv-tryton/`, `tryton-dev/`, `frontend/node_modules/`, `frontend/.next/`, `__pycache__/`, `.pytest_cache/`, `platform/erasyntech_control.egg-info/` are matched by the (working-copy) `.gitignore`. `.venv-tryton-linux/` and `platform/.venv-linux/` are ignored in practice only because each virtualenv directory contains its own `.gitignore` (`*`); they are **not** matched by a root `.gitignore` pattern — see §8 proposal. Empty directories `docs/`, `graphify-out/`, `tryton-modules/` exist on disk with 0 files and are invisible to Git.

## 3. Directory-wise classification

Rows = directory groups (untracked only); columns = category counts. Full per-file list: Appendix A.

| Directory | Total | A | B | C | D | E | F | G | H | I | J |
|---|---:||---:||---:||---:||---:||---:||---:||---:||---:||---:||---:|
| `(root)` | 78 | 0 | 0 | 0 | 3 | 19 | 0 | 54 | 0 | 0 | 2 |
| `.github` | 1 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| `bff` | 12 | 6 | 6 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| `decisions` | 4 | 0 | 0 | 0 | 4 | 0 | 0 | 0 | 0 | 0 | 0 |
| `deploy` | 5 | 0 | 0 | 5 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| `frontend` | 12 | 7 | 2 | 0 | 1 | 0 | 0 | 1 | 1 | 0 | 0 |
| `frontend/src` | 79 | 70 | 9 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| `planning/archive` | 1 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 0 |
| `planning/database-design` | 4 | 0 | 0 | 0 | 4 | 0 | 0 | 0 | 0 | 0 | 0 |
| `planning/implementation` | 121 | 0 | 0 | 0 | 17 | 104 | 0 | 0 | 0 | 0 | 0 |
| `planning/module-planning` | 41 | 0 | 0 | 0 | 14 | 9 | 0 | 18 | 0 | 0 | 0 |
| `planning/requirements` | 4 | 0 | 0 | 0 | 4 | 0 | 0 | 0 | 0 | 0 | 0 |
| `planning/vision` | 1 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 |
| `platform` | 14 | 7 | 7 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| `research/architecture` | 10 | 0 | 0 | 0 | 0 | 0 | 10 | 0 | 0 | 0 | 0 |
| `research/graphify` | 1 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 0 |
| `research/industry-research` | 1 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 0 |
| `scripts` | 7 | 0 | 0 | 2 | 0 | 1 | 0 | 1 | 0 | 0 | 3 |
| `tryton_integration` | 10 | 4 | 6 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |

Classification rules applied (evidence-based; content sampled read-only where filename alone was insufficient):
- **A** — `bff/erasyntech_bff/*.py`, `tryton_integration/*.py` (non-test), untracked `platform/erasyntech_control/*.py` + `sql/004_*.sql` + `platform/requirements-lock.txt`, `frontend/src/**` (non-test) and frontend build config (`package.json`, `pnpm-lock.yaml`, `pnpm-workspace.yaml`, `next.config.ts`, `tsconfig.json`, `postcss.config.mjs`, `eslint.config.mjs`).
- **B** — any path under `*/tests/`, `frontend/src/__tests__/`, plus `frontend/vitest.config.ts`/`vitest.setup.ts` (test harness support).
- **C** — `deploy/**`, `.github/**`, and the two staging drill/benchmark runners `scripts/oq017_pitr_drill.py`, `scripts/tb06_multiworker_benchmark.py` (staging certification tooling).
- **D** — `decisions/**`, root `AGENTS.md`/`CLAUDE.md`/`README.md`, `frontend/AGENTS.md`, `planning/database-design/**`, `planning/requirements/**`, `planning/vision/**`, `planning/implementation/governance-and-architecture-package/**`, 8 named design/architecture/strategy documents directly under `planning/implementation/` (listed in Appendix A), and non-report `planning/module-planning/*.md` planning/specification/matrix documents.
- **E** — remaining `planning/implementation/*.md` phase reports, audit/closure/verification reports under `planning/module-planning/`, root `PHASE_4_TASK42_*.md`, `phases_task42_*.txt`, `completion-report-*.txt`, `AUDIT-FINDINGS.txt`, `FINAL-*.txt`, `scripts/AUDIT-RESULTS.md`.
- **F** — `research/**` and `planning/archive/**` (reference/archive material).
- **G** — sampled fragment/excerpt files: root `temp_*.txt` and other root `*.txt` excerpts (section/table/confidence fragments, several starting mid-sentence or capped at 500/1000/3000/10000 bytes), `planning/module-planning/` non-Markdown `.txt` extracts and one-off correction scripts (`apply_corrections*.py`, `audit_corrections.py`, `final_corrections.py`, `fix_compat.py` — sampled: hard-coded `D:\Erasyntech-ERP\...` mutation of `MODULE-DEPENDENCY-MATRIX.md`), `scripts/validation-report.txt` (generated output), and generated `frontend/next-env.d.ts`. **G means 'candidate for Owner-approved disposition', not 'safe to delete' — nothing was deleted.**
- **H** — `frontend/tsconfig.tsbuildinfo` (TypeScript incremental build info; the only build/cache artifact currently visible as untracked rather than ignored).
- **I** — none assigned; see §6 for the sensitive-topic files that were reviewed and why they are not classified I.
- **J** — `python_investigate.py`, `verify_proposal.py` (root one-off investigation scripts; sampled imports show ad-hoc filesystem scanning, not package source), `scripts/extract_tryton_deps.py`, `scripts/validate_requirements.py`, `scripts/phase7_load_benchmark.py` (potentially reusable utilities/benchmarks whose intended long-term home and maintenance owner are not evident from the files alone).

Special-attention areas — findings:
- **`bff/` (12 untracked):** 6 source files (A) + 6 test files (B). No `pyproject.toml`, `requirements*.txt`, `README.md`, `.env.example`, or `tests/__init__.py` exists. Imports include `fastapi`, `pydantic`, `psycopg`, `boto3`/`botocore`, `trytond`/`proteus`, `httpx` (via tests/scripts) — dependency declaration is currently compensated in `.github/workflows/ci.yml` by ad-hoc `pip install` lines. Missing packaging is a tracking/completeness gap (§7), not a reason to exclude the source.
- **`frontend/` (91 untracked):** 79 under `frontend/src` (70 A + 9 B in `__tests__`), 12 directly under `frontend/` (7 A config/lockfile, 2 B vitest harness, 1 D `AGENTS.md`, 1 G `next-env.d.ts`, 1 H `tsconfig.tsbuildinfo`). `package.json` and `pnpm-lock.yaml` (193,879 bytes) **are present untracked and must be tracked together**. No `frontend/README.md`, `.env.example`, `.nvmrc`, or `public/` directory exists.
- **`tryton_integration/` (10 untracked):** 4 source files (A) + 6 test files (B). No `pyproject.toml`/`requirements*.txt`/`README.md`/`tests/__init__.py`. Imports `trytond`/`proteus` — dependency declaration missing (§7).
- **`platform/` (14 untracked + 14 of the 15 modified tracked are here or `.gitignore`):** untracked = 5 source modules + `sql/004_tenant_provisioning_attempts.sql` + `requirements-lock.txt` (A, 7) and 7 test files (B). Modified tracked platform files are listed in §1 — they form a coherent uncommitted change set (324 insertions, 12 deletions across all 15 modified files) and should be reviewed as one group before any staging.
- **`deploy/` (5 untracked, all C):** `deploy/aws/iam-secretsmanager-policy-template.json` (verified: placeholder values only — `<AWS_REGION>`, `<AWS_ACCOUNT_ID>`, `<SECRET_PREFIX>`, `<KMS_KEY_ID>`), `deploy/staging/pgbouncer.ini` (references external server-side `auth_file=/etc/pgbouncer/userlist.txt`, correctly not present in repo), `postgresql-pitr.conf`, `run_pitr_drill.sh`, `run_tb06_staging.sh`. No `deploy/README.md` runbook exists.
- **`planning/implementation/` (121 untracked pre-report; 122 after this report is created):** predominantly E (phase evidence), with the D governance package and named design documents noted above.
- **`decisions/` (4 untracked, all D):** `ADR-001`, `ADR-002`, `ADR-003` + `decisions/architecture-decisions/README.md`. Note: `AGENTS.md` states application-server architecture is not finalized pending an accepted ADR — Owner to confirm ADR-003 status wording before tracking.
- **`research/` (12 untracked, all F):** `architecture/` (10), `graphify/` (1), `industry-research/` (1). One further research file (`research/tryton/TRYTON-CAPABILITY-RESEARCH.md`) is already tracked.
- **`.github/` (1 untracked, C):** `.github/workflows/ci.yml` only.
- **Root-level `*.txt` (66 untracked `.txt` at root):** split by sampled content — 12 are E (named completion/final/audit reports: `AUDIT-FINDINGS.txt`, `FINAL-COMPLETION-REPORT.txt`, `FINAL-TASK2.8-STATUS.txt`, 5x `completion-report-phase2-*.txt`, 4x `phases_task42_*.txt`), the remainder (54) are G fragments/excerpts (`temp_*`, `sec*`, `section9.txt`, `conf*`, `*_conf.txt`, `mod_*`, `mfg_head.txt`, `industry_tables.txt`, `task41_*.txt`, `exec*.txt`). Exact per-file category in Appendix A. `hea_conf.txt` is empty (0 bytes).

Possible duplicates / stale / generated (identified, **not** acted on):
- Byte-identical pairs/triples (SHA-256): `exec.txt` = `exec_full.txt`; `sec83.txt` = `sec83_final.txt` = `sec83_full.txt`; `temp_gap.txt` = `temp_gap2.txt`.
- Same-size but **not** identical pair: `python_investigate.py` (9,482 bytes) vs `scripts/oq017_pitr_drill.py` (9,482 bytes) — different hashes; do not assume duplication without Owner diff review.
- `planning/module-planning/debug_content.txt` (310,626 bytes, UTF-16LE encoded full document dump) — generated debug artefact, G.
- `planning/archive/requirements/REQUIREMENTS-TRACEABILITY-MATRIX-v0.1-stale-backup.md` — self-described stale backup of a document that also exists untracked at `planning/requirements/REQUIREMENTS-TRACEABILITY-MATRIX.md` (F; Owner disposition needed).
- `frontend/next-env.d.ts` (G, generated by Next.js) and `frontend/tsconfig.tsbuildinfo` (H) — see §8.
- Largest untracked files include legitimate references/sources, e.g. `research/architecture/SECURITY-ARCHITECTURE-RESEARCH.md` (224,910 bytes), `frontend/pnpm-lock.yaml` (193,879), `frontend/tsconfig.tsbuildinfo` (190,567, H).

## 4. Essential files requiring future tracking

These untracked files are a complete, coherent implementation surface that is currently **not in Git at all**, except where noted. Nothing here was staged by this audit:

### A — source (94 files)
- `bff/erasyntech_bff/__init__.py`
- `bff/erasyntech_bff/app.py`
- `bff/erasyntech_bff/control_plane_backend.py`
- `bff/erasyntech_bff/mfa.py`
- `bff/erasyntech_bff/security.py`
- `bff/erasyntech_bff/tryton_adapter.py`
- `frontend/eslint.config.mjs`
- `frontend/next.config.ts`
- `frontend/package.json`
- `frontend/pnpm-lock.yaml`
- `frontend/pnpm-workspace.yaml`
- `frontend/postcss.config.mjs`
- `frontend/src/app/(admin)/admin/page.tsx`
- `frontend/src/app/(app)/[module]/page.tsx`
- `frontend/src/app/(app)/erp/page.tsx`
- `frontend/src/app/(app)/layout.tsx`
- `frontend/src/app/(app)/portal/billing/page.tsx`
- `frontend/src/app/(app)/portal/custom-services/page.tsx`
- `frontend/src/app/(app)/portal/explore/page.tsx`
- `frontend/src/app/(app)/portal/modules/page.tsx`
- `frontend/src/app/(app)/portal/page.tsx`
- `frontend/src/app/(app)/portal/subscription/page.tsx`
- `frontend/src/app/(app)/portal/team/page.tsx`
- `frontend/src/app/(app)/portal/usage/page.tsx`
- `frontend/src/app/(app)/portal/workspace/page.tsx`
- `frontend/src/app/(app)/services/completed/page.tsx`
- `frontend/src/app/(app)/services/page.tsx`
- `frontend/src/app/(app)/services/progress/page.tsx`
- `frontend/src/app/(app)/services/quotations/page.tsx`
- `frontend/src/app/(app)/services/request/page.tsx`
- `frontend/src/app/(app)/services/requests/page.tsx`
- `frontend/src/app/(app)/settings/page.tsx`
- `frontend/src/app/(auth)/forgot-password/page.tsx`
- `frontend/src/app/(auth)/login/page.tsx`
- `frontend/src/app/(public)/layout.tsx`
- `frontend/src/app/(public)/marketplace/[slug]/page.tsx`
- `frontend/src/app/(public)/marketplace/page.tsx`
- `frontend/src/app/(public)/onboarding/page.tsx`
- `frontend/src/app/(public)/pricing/page.tsx`
- `frontend/src/app/(public)/register/page.tsx`
- `frontend/src/app/globals.css`
- `frontend/src/app/layout.tsx`
- `frontend/src/app/page.tsx`
- `frontend/src/components/admin/AdminDashboardClient.tsx`
- `frontend/src/components/auth/AuthContext.tsx`
- `frontend/src/components/auth/ForgotPasswordForm.tsx`
- `frontend/src/components/auth/LoginForm.tsx`
- `frontend/src/components/dashboard/DashboardWidgets.tsx`
- `frontend/src/components/erp/ModuleFoundationView.tsx`
- `frontend/src/components/i18n/LocaleProvider.tsx`
- `frontend/src/components/i18n/LocaleSwitcher.tsx`
- `frontend/src/components/layout/AppShell.tsx`
- `frontend/src/components/layout/Breadcrumbs.tsx`
- `frontend/src/components/layout/PageHeader.tsx`
- `frontend/src/components/layout/PublicShell.tsx`
- `frontend/src/components/layout/Sidebar.tsx`
- `frontend/src/components/layout/Topbar.tsx`
- `frontend/src/components/services/CustomServicesView.tsx`
- `frontend/src/components/theme/ThemeProvider.tsx`
- `frontend/src/components/theme/ThemeToggle.tsx`
- `frontend/src/components/ui/Badge.tsx`
- `frontend/src/components/ui/Button.tsx`
- `frontend/src/components/ui/Card.tsx`
- `frontend/src/components/ui/DataTable.tsx`
- `frontend/src/components/ui/DemoBanner.tsx`
- `frontend/src/components/ui/Dialog.tsx`
- `frontend/src/components/ui/Input.tsx`
- `frontend/src/components/ui/Select.tsx`
- `frontend/src/components/ui/SquareDashboardTile.tsx`
- `frontend/src/components/ui/StatCard.tsx`
- `frontend/src/components/ui/States.tsx`
- `frontend/src/components/ui/Tabs.tsx`
- `frontend/src/i18n/formatters.ts`
- `frontend/src/i18n/messages.ts`
- `frontend/src/lib/bff-client.ts`
- `frontend/src/lib/demo-data.ts`
- `frontend/src/lib/erp-boundary.ts`
- `frontend/src/lib/module-dashboards.ts`
- `frontend/src/lib/navigation.ts`
- `frontend/src/lib/utils.ts`
- `frontend/src/proxy.ts`
- `frontend/src/types/erp.ts`
- `frontend/tsconfig.json`
- `platform/erasyntech_control/admin.py`
- `platform/erasyntech_control/localization.py`
- `platform/erasyntech_control/provisioning.py`
- `platform/erasyntech_control/retention.py`
- `platform/erasyntech_control/secrets.py`
- `platform/erasyntech_control/sql/004_tenant_provisioning_attempts.sql`
- `platform/requirements-lock.txt`
- `tryton_integration/__init__.py`
- `tryton_integration/dependency_gate.py`
- `tryton_integration/ir_queue_guard.py`
- `tryton_integration/queue_context.py`

### B — tests (30 files)
- `bff/tests/test_bff_security_and_tryton.py`
- `bff/tests/test_oq013_totp_mfa.py`
- `bff/tests/test_phase6_multitenant_platform.py`
- `bff/tests/test_phase7_closure_security.py`
- `bff/tests/test_phase7_security_and_reliability.py`
- `bff/tests/test_tb06_multiworker_shared_state.py`
- `frontend/src/__tests__/admin-security.test.tsx`
- `frontend/src/__tests__/localization.test.tsx`
- `frontend/src/__tests__/navigation.test.ts`
- `frontend/src/__tests__/portal-pages.test.tsx`
- `frontend/src/__tests__/square-tile-dashboards.test.tsx`
- `frontend/src/__tests__/stage-d-auth-tenant.test.tsx`
- `frontend/src/__tests__/ui-components.test.tsx`
- `frontend/src/__tests__/ux-navigation-services.test.tsx`
- `frontend/src/__tests__/wcag-accessibility.test.tsx`
- `frontend/vitest.config.ts`
- `frontend/vitest.setup.ts`
- `platform/tests/test_aws_secrets_manager.py`
- `platform/tests/test_disaster_recovery.py`
- `platform/tests/test_oq019_bangladesh_localization.py`
- `platform/tests/test_oq020_regional_topology.py`
- `platform/tests/test_provisioning.py`
- `platform/tests/test_retention_policy.py`
- `platform/tests/test_secrets.py`
- `tryton_integration/tests/test_oq018_localization_and_currency.py`
- `tryton_integration/tests/test_oq019_tryton_bd_tax.py`
- `tryton_integration/tests/test_phase3_core_erp.py`
- `tryton_integration/tests/test_phase4_operations.py`
- `tryton_integration/tests/test_tb02_ir_queue_integration.py`
- `tryton_integration/tests/test_tb02_queue_context.py`

### C — deployment/staging/CI (8 files)
- `.github/workflows/ci.yml`
- `deploy/aws/iam-secretsmanager-policy-template.json`
- `deploy/staging/pgbouncer.ini`
- `deploy/staging/postgresql-pitr.conf`
- `deploy/staging/run_pitr_drill.sh`
- `deploy/staging/run_tb06_staging.sh`
- `scripts/oq017_pitr_drill.py`
- `scripts/tb06_multiworker_benchmark.py`

### D — governance/architecture entry documents (48 files)
- `AGENTS.md`
- `CLAUDE.md`
- `README.md`
- `decisions/architecture-decisions/ADR-001-customer-onboarding-model.md`
- `decisions/architecture-decisions/ADR-002-database-per-customer.md`
- `decisions/architecture-decisions/ADR-003-application-server-architecture.md`
- `decisions/architecture-decisions/README.md`
- `frontend/AGENTS.md`
- `planning/database-design/DATABASE-DESIGN-FOUNDATION-AND-DATA-OWNERSHIP.md`
- `planning/database-design/DATABASE-DOMAIN-AND-ENTITY-CLASSIFICATION.md`
- `planning/database-design/DATABASE-VERSION-COMPATIBILITY-ANALYSIS.md`
- `planning/database-design/ENTITY-RELATIONSHIP-AND-DATA-INTEGRITY-ANALYSIS.md`
- `planning/implementation/CUSTOM-WEBSITE-INFORMATION-ARCHITECTURE.md`
- `planning/implementation/ERASYNTECH-NATIVE-TRYTON-AND-CUSTOM-WEBSITE-DEVELOPMENT-ROADMAP.md`
- `planning/implementation/FRONTEND-ARCHITECTURE-FOUNDATION.md`
- `planning/implementation/SECURITY-AND-TENANT-ISOLATION-DESIGN.md`
- `planning/implementation/TB-03-DEDICATED-TIER-PLACEMENT-DESIGN-AND-TEST-PLAN.md`
- `planning/implementation/TENANT-PROVISIONING-IMPLEMENTATION-BLUEPRINT.md`
- `planning/implementation/TESTING-AND-ACCEPTANCE-STRATEGY.md`
- `planning/implementation/TRYTON-INTEGRATION-AND-API-ARCHITECTURE.md`
- `planning/implementation/governance-and-architecture-package/01-PHASE-7-GOVERNANCE-RECONCILIATION.md`
- `planning/implementation/governance-and-architecture-package/02-AUDITED-SUPER-ADMIN-SUPPORT-ACCESS-DESIGN.md`
- `planning/implementation/governance-and-architecture-package/03-CMS-ARCHITECTURE-AND-CONTENT-MODEL.md`
- `planning/implementation/governance-and-architecture-package/04-MULTI-TENANT-SAAS-ARCHITECTURE.md`
- `planning/implementation/governance-and-architecture-package/05-FRONTEND-REMEDIATION-SPECIFICATION.md`
- `planning/implementation/governance-and-architecture-package/06-PHASE-7-REMEDIATION-CHECKLIST.md`
- `planning/implementation/governance-and-architecture-package/07-PHASE-7-REMEDIATION-PRIORITY-AND-AUTHORIZATION-BRIEF.md`
- `planning/implementation/governance-and-architecture-package/08-PROJECT-OWNER-DECISION-REGISTER.md`
- `planning/implementation/governance-and-architecture-package/README.md`
- `planning/module-planning/ACTIVATION-DEPENDENCY-GRAPH.md`
- `planning/module-planning/ACTIVATION-LIFECYCLE-STATE-MACHINE.md`
- `planning/module-planning/CENTRAL-CONTROL-DB-ENTITLEMENT-SCHEMA.md`
- `planning/module-planning/ENTITLEMENT-MATRIX.md`
- `planning/module-planning/EVIDENCE-STANDARDS.md`
- `planning/module-planning/EVIDENCE-TRACEABILITY-MATRIX.md`
- `planning/module-planning/INDUSTRY-PACKAGE-DEFINITIONS.md`
- `planning/module-planning/INDUSTRY-SPECIFIC-MODULE-PLANNING.md`
- `planning/module-planning/MODULE-ACTIVATION-RULES.md`
- `planning/module-planning/MODULE-DEPENDENCY-MATRIX.md`
- `planning/module-planning/PROJECT-OWNER-DECISION-PACKAGE.md`
- `planning/module-planning/RESEARCH-SCOPE-DEFINITION.md`
- `planning/module-planning/TASK-4.4-STEP3-SPECIFICATION-PROPOSAL.md`
- `planning/module-planning/VALIDATION-CATALOGUE.md`
- `planning/requirements/BUSINESS-REQUIREMENTS-DOCUMENT.md`
- `planning/requirements/REQUIREMENTS-BASELINE-RECORD.md`
- `planning/requirements/REQUIREMENTS-TRACEABILITY-MATRIX.md`
- `planning/requirements/SOFTWARE-REQUIREMENTS-SPECIFICATION.md`
- `planning/vision/PRODUCT-VISION-AND-SCOPE.md`

### F — research/reference (13 files)
- `planning/archive/requirements/REQUIREMENTS-TRACEABILITY-MATRIX-v0.1-stale-backup.md`
- `research/architecture/ADR-003-DECISION-READINESS-REVIEW.md`
- `research/architecture/API-AND-INTEGRATION-ARCHITECTURE-RESEARCH.md`
- `research/architecture/APPLICATION-SERVER-TOPOLOGY-RESEARCH.md`
- `research/architecture/ARCHITECTURE-CONSOLIDATION-AND-CONSISTENCY-REVIEW.md`
- `research/architecture/HIGH-AVAILABILITY-AND-DISASTER-RECOVERY-RESEARCH.md`
- `research/architecture/PHASE-2-INDEPENDENT-ARCHITECTURE-AUDIT.md`
- `research/architecture/PHASE-2-RESEARCH-FREEZE-RECORD.md`
- `research/architecture/SCALABILITY-AND-PERFORMANCE-ARCHITECTURE-RESEARCH.md`
- `research/architecture/SECURITY-ARCHITECTURE-RESEARCH.md`
- `research/architecture/SYSTEM-AND-TENANT-ARCHITECTURE-RESEARCH.md`
- `research/graphify/GRAPHIFY-CAPABILITY-RESEARCH.md`
- `research/industry-research/INDUSTRY-DOMAIN-RESEARCH.md`

Also requiring a future decision as one uncommitted unit: the 15 modified tracked files in §1 (including the working-copy `.gitignore` additions) and this report.

## 5. Temporary/generated candidates

### G — temporary/generated output (74 files)
- `conf.txt` (285 bytes)
- `conf_totals.txt` (2957 bytes)
- `edu_conf.txt` (598 bytes)
- `exec.txt` (8312 bytes)
- `exec_full.txt` (8312 bytes)
- `frontend/next-env.d.ts` (295 bytes)
- `hea_conf.txt` (0 bytes)
- `industry_tables.txt` (36940 bytes)
- `mfg_head.txt` (3000 bytes)
- `mod_class_table.txt` (3568 bytes)
- `mod_detail.txt` (700 bytes)
- `mod_details.txt` (32210 bytes)
- `mod_table.txt` (5000 bytes)
- `ngo_conf.txt` (550 bytes)
- `planning/module-planning/apply_corrections.py` (7129 bytes)
- `planning/module-planning/apply_corrections2.py` (7550 bytes)
- `planning/module-planning/apply_corrections3.py` (2109 bytes)
- `planning/module-planning/audit_corrections.py` (9956 bytes)
- `planning/module-planning/debug_content.txt` (310626 bytes)
- `planning/module-planning/dedup_section.txt` (1000 bytes)
- `planning/module-planning/edu_table.txt` (2543 bytes)
- `planning/module-planning/final_corrections.py` (2520 bytes)
- `planning/module-planning/fix_compat.py` (984 bytes)
- `planning/module-planning/gen_table.txt` (1747 bytes)
- `planning/module-planning/hea_table.txt` (2223 bytes)
- `planning/module-planning/manu_table.txt` (3011 bytes)
- `planning/module-planning/mod_class.txt` (3468 bytes)
- `planning/module-planning/ngo_table.txt` (2236 bytes)
- `planning/module-planning/ret_table.txt` (2997 bytes)
- `planning/module-planning/section83.txt` (2071 bytes)
- `planning/module-planning/ser_table.txt` (2103 bytes)
- `planning/module-planning/val_section.txt` (1000 bytes)
- `ret_conf.txt` (653 bytes)
- `scripts/validation-report.txt` (1484 bytes)
- `sec72.txt` (542 bytes)
- `sec73.txt` (3914 bytes)
- `sec81.txt` (1652 bytes)
- `sec83.txt` (2070 bytes)
- `sec83_final.txt` (2070 bytes)
- `sec83_full.txt` (2070 bytes)
- `section9.txt` (5077 bytes)
- `task41_modules.txt` (8000 bytes)
- `task41_summary.txt` (3000 bytes)
- `temp_common.txt` (10000 bytes)
- `temp_common2.txt` (10000 bytes)
- `temp_common3.txt` (10000 bytes)
- `temp_common4.txt` (10000 bytes)
- `temp_common5.txt` (10000 bytes)
- `temp_common6.txt` (10000 bytes)
- `temp_gap.txt` (500 bytes)
- `temp_gap2.txt` (500 bytes)
- `temp_gap3.txt` (500 bytes)
- `temp_gap4.txt` (500 bytes)
- `temp_industry.txt` (10000 bytes)
- `temp_industry10.txt` (10000 bytes)
- `temp_industry11.txt` (10000 bytes)
- `temp_industry12.txt` (10000 bytes)
- `temp_industry2.txt` (10000 bytes)
- `temp_industry3.txt` (10000 bytes)
- `temp_industry4.txt` (10000 bytes)
- `temp_industry5.txt` (10000 bytes)
- `temp_industry6.txt` (10000 bytes)
- `temp_industry7.txt` (10000 bytes)
- `temp_industry8.txt` (10000 bytes)
- `temp_industry9.txt` (10000 bytes)
- `temp_industry_83.txt` (11129 bytes)
- `temp_matrix.txt` (9245 bytes)
- `temp_oq.txt` (3000 bytes)
- `temp_tryton.txt` (10000 bytes)
- `temp_tryton2.txt` (10000 bytes)
- `temp_tryton3.txt` (10000 bytes)
- `temp_tryton_depends.txt` (3500 bytes)
- `temp_tryton_module.txt` (8000 bytes)
- `temp_tryton_s5.txt` (9699 bytes)

### H — build/cache artifacts visible as untracked (1 files)
- `frontend/tsconfig.tsbuildinfo` (190567 bytes)

In addition, the ignored build/cache/virtualenv populations listed in §2 (tens of thousands of individual files under `.venv*`, `platform/.venv-linux`, `frontend/node_modules` (30,337 files by `git ls-files --others --ignored`), `frontend/.next` (1,824), `__pycache__`, `.pytest_cache`, `*.egg-info`) are correctly out of Git and must remain so. **Candidate ≠ authorised for deletion.** Any removal/ignore change needs explicit Project Owner approval (§10).

## 6. Potentially sensitive files (security review)

Method: filename scan across the working tree (excluding `.git`, virtualenvs, `node_modules`, `.next`, caches) for `.env*`, `*.pem`, `*.key`, `*.p12/.pfx`, credential/secret-named files, database dumps and backup archives; plus content pattern scan of all tracked+untracked text files for private-key headers, AWS key shapes, credential-bearing connection URIs, and password/token assignments. **No secret values are printed in this report; only paths and risk categories.**

- **Category I assigned: 0 files.** No `.env` files, private keys, keystores, local database dumps (`.dump`/`.sql.gz`), or backup archives were found by filename outside ignored virtualenvs.
- **Sensitive-topic files reviewed and NOT classified I (with reason):**
  - `deploy/aws/iam-secretsmanager-policy-template.json` (C) — IAM policy *template*; all values are `<PLACEHOLDER>` tokens (verified by inspection). Risk: ensure placeholders are substituted only server-side at deploy time.
  - `platform/erasyntech_control/secrets.py` (A) and `platform/tests/test_secrets.py`, `platform/tests/test_aws_secrets_manager.py` (B) — code/tests implementing Secrets Manager access; no credential values found (pattern hits below are dummy-shaped).
  - `planning/implementation/OQ-014-AWS-SECRETS-MANAGER-ARCHITECTURE.md`, `planning/implementation/OQ-014-PRODUCTION-SECRETSTORE-READINESS-PACKAGE.md` (E) — architecture/readiness documents about secrets handling; filename-triggered review only.
  - `.github/workflows/ci.yml` (C) — contains an ephemeral CI service credential (`POSTGRES_PASSWORD` for the throwaway `postgres:18` service container; value redacted in this report). Conventional, low risk, no production secret; retain Owner awareness because a literal credential is in-tree.
  - `deploy/staging/pgbouncer.ini` (C) — references an external `auth_file` path; the referenced userlist correctly does not exist in the repo.
- **Content pattern hits (9 files) — all assessed dummy/test-shaped; values never printed:**
  - `platform/tests/test_aws_secrets_manager.py`, `bff/tests/test_oq013_totp_mfa.py` — `aws_secret_access_key=` assignments: short dummy-like stub values (lengths 8/11), no AWS key-id shape (`AKIA...` regex: no matches anywhere).
  - `platform/tests/test_provisioning.py`, `platform/tests/test_connections.py` (tracked), `bff/tests/test_phase6_multitenant_platform.py` — credential-bearing test DSN/URI shapes using test/dummy values (includes a classic dummy reference value in the already-tracked `test_connections.py`; value redacted in this report).
  - `planning/database-design/DATABASE-VERSION-COMPATIBILITY-ANALYSIS.md` — connection-URI *syntax* examples in documentation tables, no host credential identified.
  - `frontend/src/app/(public)/register/page.tsx` — false positive: `password` form-field validation code, not a credential assignment.
  - `platform/erasyntech_control/validation.py` (modified tracked) — false positive: validation code that *rejects* embedded `password=` references.
- **Residual risk / caveats:** pattern scanning cannot prove the absence of secrets (e.g. encoded/obfuscated values, secrets inside ignored venvs were out of scope). Before any future staging of groups containing test fixtures or CI/deploy files (§9), Owner should run the project's own secret-scanning gate and confirm the dummy values above. `.env*`, `*.pem`, `*.key`, `secrets/` are already covered by the working-copy `.gitignore`.

## 7. Missing files or dependencies

- **`bff/` packaging missing:** no `pyproject.toml`/`requirements*.txt`/`README.md`/`.env.example`. External imports observed: `fastapi`, `pydantic`, `psycopg`/`psycopg_pool`, `boto3`/`botocore`, `trytond`/`proteus`, `httpx`, `uvicorn` (scripts). CI currently compensates with ad-hoc `pip install` commands in `.github/workflows/ci.yml` — fragile and not reproducible from the repo alone.
- **`tryton_integration/` packaging missing:** same pattern (`trytond`/`proteus` imports; no dependency declaration, README, or `tests/__init__.py`).
- **`scripts/` tooling:** no `requirements.txt`; scripts import `httpx`, `psycopg`, `uvicorn`, `bff`, `erasyntech_control` — runnable only inside an environment provisioned by other means.
- **`frontend/`:** lockfile present (`pnpm-lock.yaml`, A) but no `.env.example` (frontend env-var contract undocumented in-tree), no `.nvmrc`/Node version pin, no `README.md`, no `public/` assets directory. `frontend/.next` and `node_modules` correctly ignored.
- **Root:** no `.env.example`, no `LICENSE`, no editorconfig. `docs/`, `graphify-out/`, `tryton-modules/` are empty directories (Git-invisible) — Owner to confirm whether they are intended placeholders.
- **`deploy/`:** no README/runbook tying `pgbouncer.ini`, `postgresql-pitr.conf` and the two shell runners together; `pgbouncer.ini` depends on a server-side userlist file that must be provisioned out-of-band (by design).
- **Test fixtures:** no dedicated fixture-data directories were found; tests construct fixtures inline (consistent with the dummy-credential pattern hits in §6). No missing-fixture breakage is asserted by this audit — tests were not run (read-only audit).
- **`platform/`** is the exception: `pyproject.toml` (tracked, modified) plus untracked `requirements-lock.txt` (A) — the lockfile must be tracked with the code if reproducible installs are required.

## 8. Recommended `.gitignore` improvements (PROPOSAL ONLY — not applied)

Current working-copy `.gitignore` (35 lines, itself a modified tracked file) already avoids committing `.venv/`, `.venv-tryton/`, `venv/`, `tryton-dev/`, `__pycache__/`, `.env*`, `*.pem`, `*.key`, `secrets/`, `node_modules/`, `.next/`, `frontend/out/`, `frontend/coverage/`.

Proposed additions for Owner approval (none applied by this audit):
```gitignore
# Virtualenvs created by tooling/CI under variant names
.venv-*/
platform/.venv-*/
platform/.venv/
.venv-ci-*/

# Frontend generated files currently visible as untracked
*.tsbuildinfo
frontend/next-env.d.ts   # only if Owner decides next-env.d.ts is generated-only; many Next.js projects track it

# Local databases, dumps and backups (defence in depth)
*.dump
*.sql.gz
*.bak
backups/

# Tryton local development artefacts
tryton-dev/
# (already present) — review before adding tryton-modules/ or graphify-out/: both are currently empty, intent unclear
```

Explicitly **not** proposed: ignoring root `*.txt` fragments, `planning/module-planning/*.txt`, or `scripts/*.py` utilities — those are G/J classification candidates whose disposition is an Owner content decision, not an ignore-rule decision.

## 9. Safe future staging groups (proposal only — nothing staged)

Order matters: review each group as a unit; run the project's secret-scanning and test gates before staging groups 2–5.

1. **Governance/entry docs:** `.gitignore` (modified), `AGENTS.md`, `CLAUDE.md`, `README.md`, `frontend/AGENTS.md`, `decisions/**`, `planning/database-design/**`, `planning/requirements/**`, `planning/vision/**`, D-classified `planning/module-planning/*.md` (Appendix A). Plus the non-report D documents under `planning/implementation/`.
2. **Platform control plane (modified tracked + new A/B):** the 14 modified `platform/**` tracked files from §1 together with untracked A (`admin.py`, `localization.py`, `provisioning.py`, `retention.py`, `secrets.py`, `sql/004_*.sql`, `requirements-lock.txt`) and untracked B tests. Do not split modified tracked files from their new-module/test counterparts.
3. **BFF + Tryton integration:** all of `bff/**` and `tryton_integration/**` (A+B), conditional on first resolving §7 packaging (dependency declarations) or explicitly accepting the CI ad-hoc installs.
4. **Frontend:** `frontend/**` A+B+C-adjacent config in one group including `package.json` + `pnpm-lock.yaml` + `pnpm-workspace.yaml`; **exclude** `frontend/tsconfig.tsbuildinfo` (H) and make an explicit decision on `frontend/next-env.d.ts` (G).
5. **Deploy/CI:** `deploy/**` + `.github/workflows/ci.yml` (C), after confirming placeholder-only values (§6).
6. **Evidence/reports:** E files (`planning/implementation/**` remainder, root E reports, `scripts/AUDIT-RESULTS.md`) — stage by phase so history stays reviewable; consider whether root-level reports should be relocated under `planning/` first (Owner decision, not done here).
7. **Research/reference:** F files (`research/**`, `planning/archive/**`), after resolving the stale-backup duplicate noted in §3.

**Never stage without separate explicit approval:** any G or H file, any J file, anything under ignored virtualenv/`node_modules`/cache paths, and any file newly matching §6 patterns with non-dummy values (none found at audit time).

## 10. Items requiring Project Owner approval

1. Approve the classification in Appendix A, in particular every **G** file (74 files), every **H** file (1 files), and the **J** files (5: `python_investigate.py`, `verify_proposal.py`, `scripts/extract_tryton_deps.py`, `scripts/validate_requirements.py`, `scripts/phase7_load_benchmark.py`).
2. Disposition of duplicates: `exec.txt`/`exec_full.txt`, `sec83*` triple, `temp_gap*` pair; and the stale-backup traceability matrix under `planning/archive/` vs `planning/requirements/`.
3. Adopt (or amend) the §8 `.gitignore` proposal — especially `.venv-*/`, `*.tsbuildinfo`, dump/backup patterns, and the `next-env.d.ts` decision. This audit did not modify `.gitignore`.
4. Confirm dummy/test-shaped credential values in §6 (CI service password and test fixtures) and authorise the secret-scanning gate before staging groups 2–5.
5. Resolve missing packaging (§7) for `bff/`, `tryton_integration/`, `scripts/` — or formally accept CI ad-hoc installs as interim state.
6. Confirm status wording of `decisions/architecture-decisions/ADR-003-*.md` against `AGENTS.md` ('not finalized until ADR accepted').
7. Decide/document intent for empty directories `docs/`, `graphify-out/`, `tryton-modules/`, and for root-level report placement (E txt files at repo root vs under `planning/`).
8. Approve the §9 staging groups and order. No staging/commit was performed by this audit.
9. Classification and tracking decision for this report itself (post-audit untracked file; assign to the evidence/docs group).

## Appendix A — Per-file classification of every untracked file (pre-report baseline)

Total rows: 406. Categories defined in §1 of the tasking (A–J) and summarised in §3 above.

| # | File | Category |
|---:|---|---|
| 1 | `.github/workflows/ci.yml` | C — Deployment/staging configuration |
| 2 | `AGENTS.md` | D — Architecture/governance documentation |
| 3 | `AUDIT-FINDINGS.txt` | E — Phase evidence and reports |
| 4 | `CLAUDE.md` | D — Architecture/governance documentation |
| 5 | `FINAL-COMPLETION-REPORT.txt` | E — Phase evidence and reports |
| 6 | `FINAL-TASK2.8-STATUS.txt` | E — Phase evidence and reports |
| 7 | `PHASE_4_TASK42_MANUFACTURING_33SOURCE_INVENTORY.md` | E — Phase evidence and reports |
| 8 | `PHASE_4_TASK42_MANUFACTURING_AUDIT_FINAL.md` | E — Phase evidence and reports |
| 9 | `PHASE_4_TASK42_MANUFACTURING_AUDIT_REPORT.md` | E — Phase evidence and reports |
| 10 | `PHASE_4_TASK42_MANUFACTURING_AUDIT_SCOPE.md` | E — Phase evidence and reports |
| 11 | `PHASE_4_TASK42_NGO_AUDIT_REPORT.md` | E — Phase evidence and reports |
| 12 | `PHASE_4_TASK42_NGO_CORRECTION_REPORT.md` | E — Phase evidence and reports |
| 13 | `PHASE_4_TASK42_SERVICES_AUDIT_REPORT.md` | E — Phase evidence and reports |
| 14 | `README.md` | D — Architecture/governance documentation |
| 15 | `bff/erasyntech_bff/__init__.py` | A — Essential application source code |
| 16 | `bff/erasyntech_bff/app.py` | A — Essential application source code |
| 17 | `bff/erasyntech_bff/control_plane_backend.py` | A — Essential application source code |
| 18 | `bff/erasyntech_bff/mfa.py` | A — Essential application source code |
| 19 | `bff/erasyntech_bff/security.py` | A — Essential application source code |
| 20 | `bff/erasyntech_bff/tryton_adapter.py` | A — Essential application source code |
| 21 | `bff/tests/test_bff_security_and_tryton.py` | B — Automated tests |
| 22 | `bff/tests/test_oq013_totp_mfa.py` | B — Automated tests |
| 23 | `bff/tests/test_phase6_multitenant_platform.py` | B — Automated tests |
| 24 | `bff/tests/test_phase7_closure_security.py` | B — Automated tests |
| 25 | `bff/tests/test_phase7_security_and_reliability.py` | B — Automated tests |
| 26 | `bff/tests/test_tb06_multiworker_shared_state.py` | B — Automated tests |
| 27 | `completion-report-phase2-task2.10.txt` | E — Phase evidence and reports |
| 28 | `completion-report-phase2-task2.11.txt` | E — Phase evidence and reports |
| 29 | `completion-report-phase2-task2.7.1.txt` | E — Phase evidence and reports |
| 30 | `completion-report-phase2-task2.7.2.txt` | E — Phase evidence and reports |
| 31 | `completion-report-phase2-task2.8.txt` | E — Phase evidence and reports |
| 32 | `conf.txt` | G — Temporary/generated output |
| 33 | `conf_totals.txt` | G — Temporary/generated output |
| 34 | `decisions/architecture-decisions/ADR-001-customer-onboarding-model.md` | D — Architecture/governance documentation |
| 35 | `decisions/architecture-decisions/ADR-002-database-per-customer.md` | D — Architecture/governance documentation |
| 36 | `decisions/architecture-decisions/ADR-003-application-server-architecture.md` | D — Architecture/governance documentation |
| 37 | `decisions/architecture-decisions/README.md` | D — Architecture/governance documentation |
| 38 | `deploy/aws/iam-secretsmanager-policy-template.json` | C — Deployment/staging configuration |
| 39 | `deploy/staging/pgbouncer.ini` | C — Deployment/staging configuration |
| 40 | `deploy/staging/postgresql-pitr.conf` | C — Deployment/staging configuration |
| 41 | `deploy/staging/run_pitr_drill.sh` | C — Deployment/staging configuration |
| 42 | `deploy/staging/run_tb06_staging.sh` | C — Deployment/staging configuration |
| 43 | `edu_conf.txt` | G — Temporary/generated output |
| 44 | `exec.txt` | G — Temporary/generated output |
| 45 | `exec_full.txt` | G — Temporary/generated output |
| 46 | `frontend/AGENTS.md` | D — Architecture/governance documentation |
| 47 | `frontend/eslint.config.mjs` | A — Essential application source code |
| 48 | `frontend/next-env.d.ts` | G — Temporary/generated output |
| 49 | `frontend/next.config.ts` | A — Essential application source code |
| 50 | `frontend/package.json` | A — Essential application source code |
| 51 | `frontend/pnpm-lock.yaml` | A — Essential application source code |
| 52 | `frontend/pnpm-workspace.yaml` | A — Essential application source code |
| 53 | `frontend/postcss.config.mjs` | A — Essential application source code |
| 54 | `frontend/src/__tests__/admin-security.test.tsx` | B — Automated tests |
| 55 | `frontend/src/__tests__/localization.test.tsx` | B — Automated tests |
| 56 | `frontend/src/__tests__/navigation.test.ts` | B — Automated tests |
| 57 | `frontend/src/__tests__/portal-pages.test.tsx` | B — Automated tests |
| 58 | `frontend/src/__tests__/square-tile-dashboards.test.tsx` | B — Automated tests |
| 59 | `frontend/src/__tests__/stage-d-auth-tenant.test.tsx` | B — Automated tests |
| 60 | `frontend/src/__tests__/ui-components.test.tsx` | B — Automated tests |
| 61 | `frontend/src/__tests__/ux-navigation-services.test.tsx` | B — Automated tests |
| 62 | `frontend/src/__tests__/wcag-accessibility.test.tsx` | B — Automated tests |
| 63 | `frontend/src/app/(admin)/admin/page.tsx` | A — Essential application source code |
| 64 | `frontend/src/app/(app)/[module]/page.tsx` | A — Essential application source code |
| 65 | `frontend/src/app/(app)/erp/page.tsx` | A — Essential application source code |
| 66 | `frontend/src/app/(app)/layout.tsx` | A — Essential application source code |
| 67 | `frontend/src/app/(app)/portal/billing/page.tsx` | A — Essential application source code |
| 68 | `frontend/src/app/(app)/portal/custom-services/page.tsx` | A — Essential application source code |
| 69 | `frontend/src/app/(app)/portal/explore/page.tsx` | A — Essential application source code |
| 70 | `frontend/src/app/(app)/portal/modules/page.tsx` | A — Essential application source code |
| 71 | `frontend/src/app/(app)/portal/page.tsx` | A — Essential application source code |
| 72 | `frontend/src/app/(app)/portal/subscription/page.tsx` | A — Essential application source code |
| 73 | `frontend/src/app/(app)/portal/team/page.tsx` | A — Essential application source code |
| 74 | `frontend/src/app/(app)/portal/usage/page.tsx` | A — Essential application source code |
| 75 | `frontend/src/app/(app)/portal/workspace/page.tsx` | A — Essential application source code |
| 76 | `frontend/src/app/(app)/services/completed/page.tsx` | A — Essential application source code |
| 77 | `frontend/src/app/(app)/services/page.tsx` | A — Essential application source code |
| 78 | `frontend/src/app/(app)/services/progress/page.tsx` | A — Essential application source code |
| 79 | `frontend/src/app/(app)/services/quotations/page.tsx` | A — Essential application source code |
| 80 | `frontend/src/app/(app)/services/request/page.tsx` | A — Essential application source code |
| 81 | `frontend/src/app/(app)/services/requests/page.tsx` | A — Essential application source code |
| 82 | `frontend/src/app/(app)/settings/page.tsx` | A — Essential application source code |
| 83 | `frontend/src/app/(auth)/forgot-password/page.tsx` | A — Essential application source code |
| 84 | `frontend/src/app/(auth)/login/page.tsx` | A — Essential application source code |
| 85 | `frontend/src/app/(public)/layout.tsx` | A — Essential application source code |
| 86 | `frontend/src/app/(public)/marketplace/[slug]/page.tsx` | A — Essential application source code |
| 87 | `frontend/src/app/(public)/marketplace/page.tsx` | A — Essential application source code |
| 88 | `frontend/src/app/(public)/onboarding/page.tsx` | A — Essential application source code |
| 89 | `frontend/src/app/(public)/pricing/page.tsx` | A — Essential application source code |
| 90 | `frontend/src/app/(public)/register/page.tsx` | A — Essential application source code |
| 91 | `frontend/src/app/globals.css` | A — Essential application source code |
| 92 | `frontend/src/app/layout.tsx` | A — Essential application source code |
| 93 | `frontend/src/app/page.tsx` | A — Essential application source code |
| 94 | `frontend/src/components/admin/AdminDashboardClient.tsx` | A — Essential application source code |
| 95 | `frontend/src/components/auth/AuthContext.tsx` | A — Essential application source code |
| 96 | `frontend/src/components/auth/ForgotPasswordForm.tsx` | A — Essential application source code |
| 97 | `frontend/src/components/auth/LoginForm.tsx` | A — Essential application source code |
| 98 | `frontend/src/components/dashboard/DashboardWidgets.tsx` | A — Essential application source code |
| 99 | `frontend/src/components/erp/ModuleFoundationView.tsx` | A — Essential application source code |
| 100 | `frontend/src/components/i18n/LocaleProvider.tsx` | A — Essential application source code |
| 101 | `frontend/src/components/i18n/LocaleSwitcher.tsx` | A — Essential application source code |
| 102 | `frontend/src/components/layout/AppShell.tsx` | A — Essential application source code |
| 103 | `frontend/src/components/layout/Breadcrumbs.tsx` | A — Essential application source code |
| 104 | `frontend/src/components/layout/PageHeader.tsx` | A — Essential application source code |
| 105 | `frontend/src/components/layout/PublicShell.tsx` | A — Essential application source code |
| 106 | `frontend/src/components/layout/Sidebar.tsx` | A — Essential application source code |
| 107 | `frontend/src/components/layout/Topbar.tsx` | A — Essential application source code |
| 108 | `frontend/src/components/services/CustomServicesView.tsx` | A — Essential application source code |
| 109 | `frontend/src/components/theme/ThemeProvider.tsx` | A — Essential application source code |
| 110 | `frontend/src/components/theme/ThemeToggle.tsx` | A — Essential application source code |
| 111 | `frontend/src/components/ui/Badge.tsx` | A — Essential application source code |
| 112 | `frontend/src/components/ui/Button.tsx` | A — Essential application source code |
| 113 | `frontend/src/components/ui/Card.tsx` | A — Essential application source code |
| 114 | `frontend/src/components/ui/DataTable.tsx` | A — Essential application source code |
| 115 | `frontend/src/components/ui/DemoBanner.tsx` | A — Essential application source code |
| 116 | `frontend/src/components/ui/Dialog.tsx` | A — Essential application source code |
| 117 | `frontend/src/components/ui/Input.tsx` | A — Essential application source code |
| 118 | `frontend/src/components/ui/Select.tsx` | A — Essential application source code |
| 119 | `frontend/src/components/ui/SquareDashboardTile.tsx` | A — Essential application source code |
| 120 | `frontend/src/components/ui/StatCard.tsx` | A — Essential application source code |
| 121 | `frontend/src/components/ui/States.tsx` | A — Essential application source code |
| 122 | `frontend/src/components/ui/Tabs.tsx` | A — Essential application source code |
| 123 | `frontend/src/i18n/formatters.ts` | A — Essential application source code |
| 124 | `frontend/src/i18n/messages.ts` | A — Essential application source code |
| 125 | `frontend/src/lib/bff-client.ts` | A — Essential application source code |
| 126 | `frontend/src/lib/demo-data.ts` | A — Essential application source code |
| 127 | `frontend/src/lib/erp-boundary.ts` | A — Essential application source code |
| 128 | `frontend/src/lib/module-dashboards.ts` | A — Essential application source code |
| 129 | `frontend/src/lib/navigation.ts` | A — Essential application source code |
| 130 | `frontend/src/lib/utils.ts` | A — Essential application source code |
| 131 | `frontend/src/proxy.ts` | A — Essential application source code |
| 132 | `frontend/src/types/erp.ts` | A — Essential application source code |
| 133 | `frontend/tsconfig.json` | A — Essential application source code |
| 134 | `frontend/tsconfig.tsbuildinfo` | H — Build/cache artifacts |
| 135 | `frontend/vitest.config.ts` | B — Automated tests |
| 136 | `frontend/vitest.setup.ts` | B — Automated tests |
| 137 | `hea_conf.txt` | G — Temporary/generated output |
| 138 | `industry_tables.txt` | G — Temporary/generated output |
| 139 | `mfg_head.txt` | G — Temporary/generated output |
| 140 | `mod_class_table.txt` | G — Temporary/generated output |
| 141 | `mod_detail.txt` | G — Temporary/generated output |
| 142 | `mod_details.txt` | G — Temporary/generated output |
| 143 | `mod_table.txt` | G — Temporary/generated output |
| 144 | `ngo_conf.txt` | G — Temporary/generated output |
| 145 | `phases_task42_cu1415_verification.txt` | E — Phase evidence and reports |
| 146 | `phases_task42_ngo_audit.txt` | E — Phase evidence and reports |
| 147 | `phases_task42_retail_audit.txt` | E — Phase evidence and reports |
| 148 | `phases_task42_retail_verification.txt` | E — Phase evidence and reports |
| 149 | `planning/archive/requirements/REQUIREMENTS-TRACEABILITY-MATRIX-v0.1-stale-backup.md` | F — Research/reference material |
| 150 | `planning/database-design/DATABASE-DESIGN-FOUNDATION-AND-DATA-OWNERSHIP.md` | D — Architecture/governance documentation |
| 151 | `planning/database-design/DATABASE-DOMAIN-AND-ENTITY-CLASSIFICATION.md` | D — Architecture/governance documentation |
| 152 | `planning/database-design/DATABASE-VERSION-COMPATIBILITY-ANALYSIS.md` | D — Architecture/governance documentation |
| 153 | `planning/database-design/ENTITY-RELATIONSHIP-AND-DATA-INTEGRITY-ANALYSIS.md` | D — Architecture/governance documentation |
| 154 | `planning/implementation/CUSTOM-WEBSITE-INFORMATION-ARCHITECTURE.md` | D — Architecture/governance documentation |
| 155 | `planning/implementation/DECISION-EVIDENCE-REGISTER.md` | E — Phase evidence and reports |
| 156 | `planning/implementation/ERASYNTECH-NATIVE-TRYTON-AND-CUSTOM-WEBSITE-DEVELOPMENT-ROADMAP.md` | D — Architecture/governance documentation |
| 157 | `planning/implementation/FRONTEND-ARCHITECTURE-FOUNDATION.md` | D — Architecture/governance documentation |
| 158 | `planning/implementation/GOVERNANCE-CONSISTENCY-VERIFICATION.md` | E — Phase evidence and reports |
| 159 | `planning/implementation/IMPLEMENTATION-BLOCKER-REGISTER.md` | E — Phase evidence and reports |
| 160 | `planning/implementation/MASTER-IMPLEMENTATION-STATUS.md` | E — Phase evidence and reports |
| 161 | `planning/implementation/MASTER-PROJECT-OWNER-DECISION-PACKAGE.md` | E — Phase evidence and reports |
| 162 | `planning/implementation/NATIVE-TRYTON-MODULE-INVENTORY-AND-EVIDENCE-MATRIX.md` | E — Phase evidence and reports |
| 163 | `planning/implementation/OQ-013-MFA-SECURITY-VERIFICATION-REPORT.md` | E — Phase evidence and reports |
| 164 | `planning/implementation/OQ-013-TEST-AND-REGRESSION-REPORT.md` | E — Phase evidence and reports |
| 165 | `planning/implementation/OQ-013-TOTP-MFA-IMPLEMENTATION-REPORT.md` | E — Phase evidence and reports |
| 166 | `planning/implementation/OQ-014-AWS-SECRETS-MANAGER-ARCHITECTURE.md` | E — Phase evidence and reports |
| 167 | `planning/implementation/OQ-014-PRODUCTION-SECRETSTORE-READINESS-PACKAGE.md` | E — Phase evidence and reports |
| 168 | `planning/implementation/OQ-015-DATA-RETENTION-IMPLEMENTATION-REPORT.md` | E — Phase evidence and reports |
| 169 | `planning/implementation/OQ-017-AND-OQ-020-STAGING-VALIDATION-PLAN.md` | E — Phase evidence and reports |
| 170 | `planning/implementation/OQ-017-DISASTER-RECOVERY-IMPLEMENTATION-REPORT.md` | E — Phase evidence and reports |
| 171 | `planning/implementation/OQ-017-PITR-FINAL-VALIDATION-PACKAGE.md` | E — Phase evidence and reports |
| 172 | `planning/implementation/OQ-018-CURRENCY-VERIFICATION-REPORT.md` | E — Phase evidence and reports |
| 173 | `planning/implementation/OQ-018-LOCALIZATION-AND-TRANSLATION-MATRIX.md` | E — Phase evidence and reports |
| 174 | `planning/implementation/OQ-018-LOCALIZATION-IMPLEMENTATION-REPORT.md` | E — Phase evidence and reports |
| 175 | `planning/implementation/OQ-018-TEST-AND-REGRESSION-REPORT.md` | E — Phase evidence and reports |
| 176 | `planning/implementation/OQ-019-ACCOUNTING-LOCALIZATION-GAP-REPORT.md` | E — Phase evidence and reports |
| 177 | `planning/implementation/OQ-019-BANGLADESH-CA-LEGAL-FINAL-SIGNOFF-PACKAGE.md` | E — Phase evidence and reports |
| 178 | `planning/implementation/OQ-019-BANGLADESH-IMPLEMENTATION-REPORT.md` | E — Phase evidence and reports |
| 179 | `planning/implementation/OQ-019-BANGLADESH-STATUTORY-COMPLIANCE-MATRIX.md` | E — Phase evidence and reports |
| 180 | `planning/implementation/OQ-019-CA-AND-LEGAL-REVIEW-PACKAGE.md` | E — Phase evidence and reports |
| 181 | `planning/implementation/OQ-019-PDPA-2026-DATA-PROTECTION-ASSESSMENT.md` | E — Phase evidence and reports |
| 182 | `planning/implementation/OQ-019-TEST-AND-REGRESSION-REPORT.md` | E — Phase evidence and reports |
| 183 | `planning/implementation/OQ-019-VAT-SD-AND-INCOME-TAX-VERIFICATION.md` | E — Phase evidence and reports |
| 184 | `planning/implementation/OQ-020-ARCHITECTURE-IMPLEMENTATION-REPORT.md` | E — Phase evidence and reports |
| 185 | `planning/implementation/OQ-020-AWS-REGIONAL-SERVICE-MATRIX.md` | E — Phase evidence and reports |
| 186 | `planning/implementation/OQ-020-CROSS-REGION-DR-DESIGN.md` | E — Phase evidence and reports |
| 187 | `planning/implementation/OQ-020-DATA-RESIDENCY-LEGAL-CHECKLIST.md` | E — Phase evidence and reports |
| 188 | `planning/implementation/OQ-020-LATENCY-AND-COST-ASSESSMENT.md` | E — Phase evidence and reports |
| 189 | `planning/implementation/OQ-020-REGIONAL-DR-FINAL-VALIDATION-PACKAGE.md` | E — Phase evidence and reports |
| 190 | `planning/implementation/PHASE-1-IMPLEMENTATION-AND-VERIFICATION-REPORT.md` | E — Phase evidence and reports |
| 191 | `planning/implementation/PHASE-2-ENTRY-CRITERIA.md` | E — Phase evidence and reports |
| 192 | `planning/implementation/PHASE-2-IMPLEMENTATION-REPORT.md` | E — Phase evidence and reports |
| 193 | `planning/implementation/PHASE-2-TEST-AND-VERIFICATION-REPORT.md` | E — Phase evidence and reports |
| 194 | `planning/implementation/PHASE-3-ACCOUNTING-AND-INVENTORY-VALIDATION.md` | E — Phase evidence and reports |
| 195 | `planning/implementation/PHASE-3-DEPENDENCY-AND-ACTIVATION-REPORT.md` | E — Phase evidence and reports |
| 196 | `planning/implementation/PHASE-3-IMPLEMENTATION-REPORT.md` | E — Phase evidence and reports |
| 197 | `planning/implementation/PHASE-3-MODULE-INTEGRATION-MATRIX.md` | E — Phase evidence and reports |
| 198 | `planning/implementation/PHASE-3-SECURITY-AND-ACCESS-VERIFICATION.md` | E — Phase evidence and reports |
| 199 | `planning/implementation/PHASE-3-TEST-AND-REGRESSION-REPORT.md` | E — Phase evidence and reports |
| 200 | `planning/implementation/PHASE-3-TRYTON-MODULE-VERIFICATION.md` | E — Phase evidence and reports |
| 201 | `planning/implementation/PHASE-4-ACCOUNTING-STOCK-INTEGRATION-VALIDATION.md` | E — Phase evidence and reports |
| 202 | `planning/implementation/PHASE-4-IMPLEMENTATION-REPORT.md` | E — Phase evidence and reports |
| 203 | `planning/implementation/PHASE-4-MODULE-INTEGRATION-MATRIX.md` | E — Phase evidence and reports |
| 204 | `planning/implementation/PHASE-4-PRODUCTION-WORKFLOW-VALIDATION.md` | E — Phase evidence and reports |
| 205 | `planning/implementation/PHASE-4-PROJECT-TIMESHEET-ATTENDANCE-VALIDATION.md` | E — Phase evidence and reports |
| 206 | `planning/implementation/PHASE-4-PURCHASE-WORKFLOW-VALIDATION.md` | E — Phase evidence and reports |
| 207 | `planning/implementation/PHASE-4-SALES-WORKFLOW-VALIDATION.md` | E — Phase evidence and reports |
| 208 | `planning/implementation/PHASE-4-SECURITY-AND-ACCESS-VERIFICATION.md` | E — Phase evidence and reports |
| 209 | `planning/implementation/PHASE-4-TEST-AND-REGRESSION-REPORT.md` | E — Phase evidence and reports |
| 210 | `planning/implementation/PHASE-4-TRYTON-PACKAGE-AND-DEPENDENCY-VERIFICATION.md` | E — Phase evidence and reports |
| 211 | `planning/implementation/PHASE-5-API-ROUTE-AND-PERMISSION-MATRIX.md` | E — Phase evidence and reports |
| 212 | `planning/implementation/PHASE-5-AUTHENTICATION-AND-SESSION-VERIFICATION.md` | E — Phase evidence and reports |
| 213 | `planning/implementation/PHASE-5-BFF-ARCHITECTURE.md` | E — Phase evidence and reports |
| 214 | `planning/implementation/PHASE-5-FRONTEND-INTEGRATION-REPORT.md` | E — Phase evidence and reports |
| 215 | `planning/implementation/PHASE-5-IMPLEMENTATION-REPORT.md` | E — Phase evidence and reports |
| 216 | `planning/implementation/PHASE-5-SECURITY-AND-AUTHORIZATION-REPORT.md` | E — Phase evidence and reports |
| 217 | `planning/implementation/PHASE-5-TENANT-ISOLATION-VERIFICATION.md` | E — Phase evidence and reports |
| 218 | `planning/implementation/PHASE-5-TEST-AND-REGRESSION-REPORT.md` | E — Phase evidence and reports |
| 219 | `planning/implementation/PHASE-5-TRYTON-INTEGRATION-REPORT.md` | E — Phase evidence and reports |
| 220 | `planning/implementation/PHASE-6-DATABASE-ISOLATION-REPORT.md` | E — Phase evidence and reports |
| 221 | `planning/implementation/PHASE-6-ENTITLEMENT-AND-SUBSCRIPTION-REPORT.md` | E — Phase evidence and reports |
| 222 | `planning/implementation/PHASE-6-IMPLEMENTATION-REPORT.md` | E — Phase evidence and reports |
| 223 | `planning/implementation/PHASE-6-PLATFORM-ADMINISTRATION-REPORT.md` | E — Phase evidence and reports |
| 224 | `planning/implementation/PHASE-6-SECURITY-AND-RECOVERY-VERIFICATION.md` | E — Phase evidence and reports |
| 225 | `planning/implementation/PHASE-6-TASK-TENANT-PROVISIONING.md` | E — Phase evidence and reports |
| 226 | `planning/implementation/PHASE-6-TENANT-LIFECYCLE-VERIFICATION.md` | E — Phase evidence and reports |
| 227 | `planning/implementation/PHASE-6-TENANT-PROVISIONING-VERIFICATION.md` | E — Phase evidence and reports |
| 228 | `planning/implementation/PHASE-6-TEST-AND-REGRESSION-REPORT.md` | E — Phase evidence and reports |
| 229 | `planning/implementation/PHASE-7-DATABASE-INTEGRITY-REPORT.md` | E — Phase evidence and reports |
| 230 | `planning/implementation/PHASE-7-END-TO-END-TEST-REPORT.md` | E — Phase evidence and reports |
| 231 | `planning/implementation/PHASE-7-FINAL-CLOSURE-DEPENDENCY-REGISTER.md` | E — Phase evidence and reports |
| 232 | `planning/implementation/PHASE-7-FINAL-EVIDENCE-INDEX.md` | E — Phase evidence and reports |
| 233 | `planning/implementation/PHASE-7-FINAL-PROJECT-OWNER-DECISION-PACKAGE.md` | E — Phase evidence and reports |
| 234 | `planning/implementation/PHASE-7-FINAL-READINESS-ASSESSMENT.md` | E — Phase evidence and reports |
| 235 | `planning/implementation/PHASE-7-FRONTEND-QUALITY-AND-ACCESSIBILITY-REPORT.md` | E — Phase evidence and reports |
| 236 | `planning/implementation/PHASE-7-IMPLEMENTATION-REPORT.md` | E — Phase evidence and reports |
| 237 | `planning/implementation/PHASE-7-MULTI-TENANT-SECURITY-REPORT.md` | E — Phase evidence and reports |
| 238 | `planning/implementation/PHASE-7-OPERATIONAL-APPROVAL-CHECKLIST.md` | E — Phase evidence and reports |
| 239 | `planning/implementation/PHASE-7-OWASP-AND-API-SECURITY-REPORT.md` | E — Phase evidence and reports |
| 240 | `planning/implementation/PHASE-7-PERFORMANCE-AND-LOAD-TEST-REPORT.md` | E — Phase evidence and reports |
| 241 | `planning/implementation/PHASE-7-READINESS-ASSESSMENT.md` | E — Phase evidence and reports |
| 242 | `planning/implementation/PHASE-7-RELIABILITY-AND-RECOVERY-REPORT.md` | E — Phase evidence and reports |
| 243 | `planning/implementation/PHASE-7-REMEDIATION-EXECUTION-AND-REASSESSMENT-REPORT.md` | E — Phase evidence and reports |
| 244 | `planning/implementation/PHASE-7-SECURITY-ASSESSMENT-REPORT.md` | E — Phase evidence and reports |
| 245 | `planning/implementation/PHASE-7-TEST-AUTOMATION-AND-REGRESSION-REPORT.md` | E — Phase evidence and reports |
| 246 | `planning/implementation/PHASE-7-WCAG-2.1-AA-ACCESSIBILITY-AUDIT.md` | E — Phase evidence and reports |
| 247 | `planning/implementation/PRODUCTION-READINESS-GATE-CLOSURE-REPORT.md` | E — Phase evidence and reports |
| 248 | `planning/implementation/PRODUCTION-READINESS-GOVERNANCE-DECISION-PACKAGE.md` | E — Phase evidence and reports |
| 249 | `planning/implementation/PRODUCTION-READINESS-REMAINING-BLOCKERS.md` | E — Phase evidence and reports |
| 250 | `planning/implementation/SEC-P7-01-DEPENDENCY-LOCKFILE-AND-AUDIT-REPORT.md` | E — Phase evidence and reports |
| 251 | `planning/implementation/SECURITY-AND-TENANT-ISOLATION-DESIGN.md` | D — Architecture/governance documentation |
| 252 | `planning/implementation/TB-03-DEDICATED-TIER-PLACEMENT-DESIGN-AND-TEST-PLAN.md` | D — Architecture/governance documentation |
| 253 | `planning/implementation/TB-06-FINAL-STAGING-READINESS-PACKAGE.md` | E — Phase evidence and reports |
| 254 | `planning/implementation/TB-06-MULTI-WORKER-PGBOUNCER-STAGING-CERTIFICATION.md` | E — Phase evidence and reports |
| 255 | `planning/implementation/TB-06-SHARED-SESSION-AND-STAGING-VERIFICATION-PLAN.md` | E — Phase evidence and reports |
| 256 | `planning/implementation/TENANT-PROVISIONING-CONFIGURATION-DECISION-ANALYSIS.md` | E — Phase evidence and reports |
| 257 | `planning/implementation/TENANT-PROVISIONING-DECISION-BRIEFING.md` | E — Phase evidence and reports |
| 258 | `planning/implementation/TENANT-PROVISIONING-IMPLEMENTATION-BLUEPRINT.md` | D — Architecture/governance documentation |
| 259 | `planning/implementation/TENANT-PROVISIONING-TECHNICAL-READINESS-REPORT.md` | E — Phase evidence and reports |
| 260 | `planning/implementation/TESTING-AND-ACCEPTANCE-STRATEGY.md` | D — Architecture/governance documentation |
| 261 | `planning/implementation/TRYTON-8.0-VERSION-AND-PACKAGE-LOCK.md` | E — Phase evidence and reports |
| 262 | `planning/implementation/TRYTON-DEPENDS-VERIFIED.md` | E — Phase evidence and reports |
| 263 | `planning/implementation/TRYTON-DEVELOPMENT-ENVIRONMENT.md` | E — Phase evidence and reports |
| 264 | `planning/implementation/TRYTON-INTEGRATION-AND-API-ARCHITECTURE.md` | D — Architecture/governance documentation |
| 265 | `planning/implementation/TRYTON-MODULE-ACTIVATION-DAG.md` | E — Phase evidence and reports |
| 266 | `planning/implementation/governance-and-architecture-package/01-PHASE-7-GOVERNANCE-RECONCILIATION.md` | D — Architecture/governance documentation |
| 267 | `planning/implementation/governance-and-architecture-package/02-AUDITED-SUPER-ADMIN-SUPPORT-ACCESS-DESIGN.md` | D — Architecture/governance documentation |
| 268 | `planning/implementation/governance-and-architecture-package/03-CMS-ARCHITECTURE-AND-CONTENT-MODEL.md` | D — Architecture/governance documentation |
| 269 | `planning/implementation/governance-and-architecture-package/04-MULTI-TENANT-SAAS-ARCHITECTURE.md` | D — Architecture/governance documentation |
| 270 | `planning/implementation/governance-and-architecture-package/05-FRONTEND-REMEDIATION-SPECIFICATION.md` | D — Architecture/governance documentation |
| 271 | `planning/implementation/governance-and-architecture-package/06-PHASE-7-REMEDIATION-CHECKLIST.md` | D — Architecture/governance documentation |
| 272 | `planning/implementation/governance-and-architecture-package/07-PHASE-7-REMEDIATION-PRIORITY-AND-AUTHORIZATION-BRIEF.md` | D — Architecture/governance documentation |
| 273 | `planning/implementation/governance-and-architecture-package/08-PROJECT-OWNER-DECISION-REGISTER.md` | D — Architecture/governance documentation |
| 274 | `planning/implementation/governance-and-architecture-package/README.md` | D — Architecture/governance documentation |
| 275 | `planning/module-planning/ACTIVATION-DEPENDENCY-GRAPH.md` | D — Architecture/governance documentation |
| 276 | `planning/module-planning/ACTIVATION-LIFECYCLE-STATE-MACHINE.md` | D — Architecture/governance documentation |
| 277 | `planning/module-planning/AUDIT_REPORT_CONTINUATION.md` | E — Phase evidence and reports |
| 278 | `planning/module-planning/CENTRAL-CONTROL-DB-ENTITLEMENT-SCHEMA.md` | D — Architecture/governance documentation |
| 279 | `planning/module-planning/ENTITLEMENT-MATRIX.md` | D — Architecture/governance documentation |
| 280 | `planning/module-planning/EVIDENCE-STANDARDS.md` | D — Architecture/governance documentation |
| 281 | `planning/module-planning/EVIDENCE-TRACEABILITY-MATRIX.md` | D — Architecture/governance documentation |
| 282 | `planning/module-planning/INDEPENDENT-AUDIT-REPORT.md` | E — Phase evidence and reports |
| 283 | `planning/module-planning/INDUSTRY-PACKAGE-DEFINITIONS.md` | D — Architecture/governance documentation |
| 284 | `planning/module-planning/INDUSTRY-SPECIFIC-MODULE-PLANNING.md` | D — Architecture/governance documentation |
| 285 | `planning/module-planning/MODULE-ACTIVATION-RULES.md` | D — Architecture/governance documentation |
| 286 | `planning/module-planning/MODULE-DEPENDENCY-MATRIX.md` | D — Architecture/governance documentation |
| 287 | `planning/module-planning/PHASE-4-NEXT-TASK.REPORT.md` | E — Phase evidence and reports |
| 288 | `planning/module-planning/PROJECT-OWNER-DECISION-BRIEFING-FINAL-VERIFICATION.md` | E — Phase evidence and reports |
| 289 | `planning/module-planning/PROJECT-OWNER-DECISION-BRIEFING-FINAL.md` | E — Phase evidence and reports |
| 290 | `planning/module-planning/PROJECT-OWNER-DECISION-PACKAGE-REVISION-REPORT.md` | E — Phase evidence and reports |
| 291 | `planning/module-planning/PROJECT-OWNER-DECISION-PACKAGE.md` | D — Architecture/governance documentation |
| 292 | `planning/module-planning/RESEARCH-SCOPE-DEFINITION.md` | D — Architecture/governance documentation |
| 293 | `planning/module-planning/TASK-4.3-CLOSURE-RECORD.md` | E — Phase evidence and reports |
| 294 | `planning/module-planning/TASK-4.4-STEP1-INVESTIGATION-REPORT.md` | E — Phase evidence and reports |
| 295 | `planning/module-planning/TASK-4.4-STEP1-RECONCILIATION-REPORT.md` | E — Phase evidence and reports |
| 296 | `planning/module-planning/TASK-4.4-STEP3-SPECIFICATION-PROPOSAL.md` | D — Architecture/governance documentation |
| 297 | `planning/module-planning/VALIDATION-CATALOGUE.md` | D — Architecture/governance documentation |
| 298 | `planning/module-planning/apply_corrections.py` | G — Temporary/generated output |
| 299 | `planning/module-planning/apply_corrections2.py` | G — Temporary/generated output |
| 300 | `planning/module-planning/apply_corrections3.py` | G — Temporary/generated output |
| 301 | `planning/module-planning/audit_corrections.py` | G — Temporary/generated output |
| 302 | `planning/module-planning/debug_content.txt` | G — Temporary/generated output |
| 303 | `planning/module-planning/dedup_section.txt` | G — Temporary/generated output |
| 304 | `planning/module-planning/edu_table.txt` | G — Temporary/generated output |
| 305 | `planning/module-planning/final_corrections.py` | G — Temporary/generated output |
| 306 | `planning/module-planning/fix_compat.py` | G — Temporary/generated output |
| 307 | `planning/module-planning/gen_table.txt` | G — Temporary/generated output |
| 308 | `planning/module-planning/hea_table.txt` | G — Temporary/generated output |
| 309 | `planning/module-planning/manu_table.txt` | G — Temporary/generated output |
| 310 | `planning/module-planning/mod_class.txt` | G — Temporary/generated output |
| 311 | `planning/module-planning/ngo_table.txt` | G — Temporary/generated output |
| 312 | `planning/module-planning/ret_table.txt` | G — Temporary/generated output |
| 313 | `planning/module-planning/section83.txt` | G — Temporary/generated output |
| 314 | `planning/module-planning/ser_table.txt` | G — Temporary/generated output |
| 315 | `planning/module-planning/val_section.txt` | G — Temporary/generated output |
| 316 | `planning/requirements/BUSINESS-REQUIREMENTS-DOCUMENT.md` | D — Architecture/governance documentation |
| 317 | `planning/requirements/REQUIREMENTS-BASELINE-RECORD.md` | D — Architecture/governance documentation |
| 318 | `planning/requirements/REQUIREMENTS-TRACEABILITY-MATRIX.md` | D — Architecture/governance documentation |
| 319 | `planning/requirements/SOFTWARE-REQUIREMENTS-SPECIFICATION.md` | D — Architecture/governance documentation |
| 320 | `planning/vision/PRODUCT-VISION-AND-SCOPE.md` | D — Architecture/governance documentation |
| 321 | `platform/erasyntech_control/admin.py` | A — Essential application source code |
| 322 | `platform/erasyntech_control/localization.py` | A — Essential application source code |
| 323 | `platform/erasyntech_control/provisioning.py` | A — Essential application source code |
| 324 | `platform/erasyntech_control/retention.py` | A — Essential application source code |
| 325 | `platform/erasyntech_control/secrets.py` | A — Essential application source code |
| 326 | `platform/erasyntech_control/sql/004_tenant_provisioning_attempts.sql` | A — Essential application source code |
| 327 | `platform/requirements-lock.txt` | A — Essential application source code |
| 328 | `platform/tests/test_aws_secrets_manager.py` | B — Automated tests |
| 329 | `platform/tests/test_disaster_recovery.py` | B — Automated tests |
| 330 | `platform/tests/test_oq019_bangladesh_localization.py` | B — Automated tests |
| 331 | `platform/tests/test_oq020_regional_topology.py` | B — Automated tests |
| 332 | `platform/tests/test_provisioning.py` | B — Automated tests |
| 333 | `platform/tests/test_retention_policy.py` | B — Automated tests |
| 334 | `platform/tests/test_secrets.py` | B — Automated tests |
| 335 | `python_investigate.py` | J — Unknown — requires Project Owner review |
| 336 | `research/architecture/ADR-003-DECISION-READINESS-REVIEW.md` | F — Research/reference material |
| 337 | `research/architecture/API-AND-INTEGRATION-ARCHITECTURE-RESEARCH.md` | F — Research/reference material |
| 338 | `research/architecture/APPLICATION-SERVER-TOPOLOGY-RESEARCH.md` | F — Research/reference material |
| 339 | `research/architecture/ARCHITECTURE-CONSOLIDATION-AND-CONSISTENCY-REVIEW.md` | F — Research/reference material |
| 340 | `research/architecture/HIGH-AVAILABILITY-AND-DISASTER-RECOVERY-RESEARCH.md` | F — Research/reference material |
| 341 | `research/architecture/PHASE-2-INDEPENDENT-ARCHITECTURE-AUDIT.md` | F — Research/reference material |
| 342 | `research/architecture/PHASE-2-RESEARCH-FREEZE-RECORD.md` | F — Research/reference material |
| 343 | `research/architecture/SCALABILITY-AND-PERFORMANCE-ARCHITECTURE-RESEARCH.md` | F — Research/reference material |
| 344 | `research/architecture/SECURITY-ARCHITECTURE-RESEARCH.md` | F — Research/reference material |
| 345 | `research/architecture/SYSTEM-AND-TENANT-ARCHITECTURE-RESEARCH.md` | F — Research/reference material |
| 346 | `research/graphify/GRAPHIFY-CAPABILITY-RESEARCH.md` | F — Research/reference material |
| 347 | `research/industry-research/INDUSTRY-DOMAIN-RESEARCH.md` | F — Research/reference material |
| 348 | `ret_conf.txt` | G — Temporary/generated output |
| 349 | `scripts/AUDIT-RESULTS.md` | E — Phase evidence and reports |
| 350 | `scripts/extract_tryton_deps.py` | J — Unknown — requires Project Owner review |
| 351 | `scripts/oq017_pitr_drill.py` | C — Deployment/staging configuration |
| 352 | `scripts/phase7_load_benchmark.py` | J — Unknown — requires Project Owner review |
| 353 | `scripts/tb06_multiworker_benchmark.py` | C — Deployment/staging configuration |
| 354 | `scripts/validate_requirements.py` | J — Unknown — requires Project Owner review |
| 355 | `scripts/validation-report.txt` | G — Temporary/generated output |
| 356 | `sec72.txt` | G — Temporary/generated output |
| 357 | `sec73.txt` | G — Temporary/generated output |
| 358 | `sec81.txt` | G — Temporary/generated output |
| 359 | `sec83.txt` | G — Temporary/generated output |
| 360 | `sec83_final.txt` | G — Temporary/generated output |
| 361 | `sec83_full.txt` | G — Temporary/generated output |
| 362 | `section9.txt` | G — Temporary/generated output |
| 363 | `task41_modules.txt` | G — Temporary/generated output |
| 364 | `task41_summary.txt` | G — Temporary/generated output |
| 365 | `temp_common.txt` | G — Temporary/generated output |
| 366 | `temp_common2.txt` | G — Temporary/generated output |
| 367 | `temp_common3.txt` | G — Temporary/generated output |
| 368 | `temp_common4.txt` | G — Temporary/generated output |
| 369 | `temp_common5.txt` | G — Temporary/generated output |
| 370 | `temp_common6.txt` | G — Temporary/generated output |
| 371 | `temp_gap.txt` | G — Temporary/generated output |
| 372 | `temp_gap2.txt` | G — Temporary/generated output |
| 373 | `temp_gap3.txt` | G — Temporary/generated output |
| 374 | `temp_gap4.txt` | G — Temporary/generated output |
| 375 | `temp_industry.txt` | G — Temporary/generated output |
| 376 | `temp_industry10.txt` | G — Temporary/generated output |
| 377 | `temp_industry11.txt` | G — Temporary/generated output |
| 378 | `temp_industry12.txt` | G — Temporary/generated output |
| 379 | `temp_industry2.txt` | G — Temporary/generated output |
| 380 | `temp_industry3.txt` | G — Temporary/generated output |
| 381 | `temp_industry4.txt` | G — Temporary/generated output |
| 382 | `temp_industry5.txt` | G — Temporary/generated output |
| 383 | `temp_industry6.txt` | G — Temporary/generated output |
| 384 | `temp_industry7.txt` | G — Temporary/generated output |
| 385 | `temp_industry8.txt` | G — Temporary/generated output |
| 386 | `temp_industry9.txt` | G — Temporary/generated output |
| 387 | `temp_industry_83.txt` | G — Temporary/generated output |
| 388 | `temp_matrix.txt` | G — Temporary/generated output |
| 389 | `temp_oq.txt` | G — Temporary/generated output |
| 390 | `temp_tryton.txt` | G — Temporary/generated output |
| 391 | `temp_tryton2.txt` | G — Temporary/generated output |
| 392 | `temp_tryton3.txt` | G — Temporary/generated output |
| 393 | `temp_tryton_depends.txt` | G — Temporary/generated output |
| 394 | `temp_tryton_module.txt` | G — Temporary/generated output |
| 395 | `temp_tryton_s5.txt` | G — Temporary/generated output |
| 396 | `tryton_integration/__init__.py` | A — Essential application source code |
| 397 | `tryton_integration/dependency_gate.py` | A — Essential application source code |
| 398 | `tryton_integration/ir_queue_guard.py` | A — Essential application source code |
| 399 | `tryton_integration/queue_context.py` | A — Essential application source code |
| 400 | `tryton_integration/tests/test_oq018_localization_and_currency.py` | B — Automated tests |
| 401 | `tryton_integration/tests/test_oq019_tryton_bd_tax.py` | B — Automated tests |
| 402 | `tryton_integration/tests/test_phase3_core_erp.py` | B — Automated tests |
| 403 | `tryton_integration/tests/test_phase4_operations.py` | B — Automated tests |
| 404 | `tryton_integration/tests/test_tb02_ir_queue_integration.py` | B — Automated tests |
| 405 | `tryton_integration/tests/test_tb02_queue_context.py` | B — Automated tests |
| 406 | `verify_proposal.py` | J — Unknown — requires Project Owner review |

## Appendix B — Audit method and verification

- `git status --porcelain --untracked-files=all`, `git diff --stat`, `git diff --cached --stat`, `git ls-files`, `git branch`/`git log`, `git ls-files --others --ignored --exclude-standard`, and `git status --porcelain --ignored=matching` were executed read-only.
- Every untracked file was sampled (first meaningful line, size; SHA-256 for duplicate detection on files < 5 MB). Root `*.txt`, `scripts/`, `deploy/`, `.github/`, `planning/module-planning/` non-Markdown files, and all pattern-hit files in §6 were content-inspected with secret values redacted/never printed.
- Category counts in §2 sum to the pre-report untracked total; the directory cross-tab in §3 was computed from the same per-file assignments as Appendix A.
- Post-audit exact Git status is returned to the requester with the audit response (it will differ from the baseline by exactly one line: this report as a new untracked file).

