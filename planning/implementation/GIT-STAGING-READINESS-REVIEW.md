# Erasyntech ERP — Git Staging Readiness Review (Second-Level, READ-ONLY)

- Review date (machine): 2026-12-10
- Input reviewed: `planning/implementation/GIT-REPOSITORY-INTEGRITY-CLASSIFICATION-REPORT.md` (Category counts: A94 B30 C8 D48 E133 F13 G74 H1 I0 J5 = 406 baseline untracked; 407 with that report itself).
- Repository state at review: branch `main`, HEAD `56ca9f4`, 15 modified tracked files, 0 staged, 407 untracked (15 ` M` lines unchanged from baseline).
- **This review is READ-ONLY.** It does not stage, commit, apply `.gitignore` changes, create dependency manifests, or approve any phase. **Phase 8 is not approved by, and is not treated as approved in, this review.**

## Executive verdict

**CONDITIONALLY READY — in sequenced batches only. NOT ready for bulk staging (`git add -A`-style) and NOT ready to stage `.github/workflows/ci.yml` first.**

- The code surface is internally complete as a set: all 330 checked frontend internal imports resolve; all Python A/B/C files AST-parse; platform `__init__` re-exports exactly the 5 new untracked platform modules; SQL migration discovery is glob-based so `004` is picked up automatically.
- It is **not** staging-ready as an undifferentiated working tree because 74 G files, 1 H file, and 5 J files sit alongside mandatory code, and because staging the CI workflow before `platform/`, `bff/`, `tryton_integration/` and `frontend/` exist in the commit will break CI (pytest targets and `frontend/pnpm-lock.yaml` would be missing).
- Safe path: land **Batch 1 → Batch 2 → Batch 3 → Batch 4 (CI/deploy last)** for code, with Batches 0/5/6 (docs/evidence) and Batch 7 (conditional tooling) only on explicit Project Owner approval per §8. Two Owner decisions gate Batch 3/4 quality: (i) `frontend/next-env.d.ts` track-vs-ignore, (ii) accept-or-fix missing `bff/`/`tryton_integration/` dependency manifests (no manifest files exist to stage today).
- No secret values are printed in this review. Dependency/CI credential literals from the prior report §6 are deliberately not reproduced.

## 1. Category J decisions required (all 5)

Each file was re-inspected read-only (structure, imports, entrypoint, hard-coded paths, and inbound references from other files).

### J-1 `python_investigate.py` — one-off read-only analysis script
- Evidence: top-level script, no functions, no `__main__` guard, executes on import; reads five `planning/module-planning/*.md` files via hard-coded `D:/Erasyntech-ERP/...` paths; **prints only, writes no files** (verified: no write calls); purpose is a one-time D-02/decision-package investigation whose findings are embedded as comments/prints in the script itself.
- Referenced by: no other file except the prior classification report. Imported by: nothing.
- Why Owner review: it is neither application source nor a maintained tool — either preserve it outside Git as drafting evidence, or (with approval) delete it. Staging it at repo root would advertise a machine-specific script as project tooling.
- **Recommendation: DO NOT STAGE. Preserve outside Git (offline archive) or dispose only on explicit Owner instruction.**

### J-2 `verify_proposal.py` — one-off read-only verification script
- Evidence: same shape as J-1 — top-level, no functions/guard, executes on import; hard-coded absolute path to `planning/module-planning/TASK-4.4-STEP3-SPECIFICATION-PROPOSAL.md`; string-presence checks printed as PASS/FAIL; writes no files.
- Referenced by: no other file except the prior classification report. Imported by: nothing.
- Why Owner review: the checks encode a one-time approval review of a specific proposal document; if that proposal is superseded, the script is stale evidence, not a gate. Nobody should re-run it as a CI check without Owner redesign.
- **Recommendation: DO NOT STAGE. Preserve outside Git or dispose only on explicit Owner instruction.**

### J-3 `scripts/extract_tryton_deps.py` — reusable Tryton metadata extractor (promotable)
- Evidence: proper `main()` + guard; stdlib only (`configparser`, `importlib.metadata`, `pathlib`, `json`, …); locates the *installed* `trytond` distribution in the active environment's `site-packages` — results therefore depend on environment, which is its purpose (extract verified `tryton.cfg` metadata / activation DAG).
- Referenced by (evidence chain): `planning/implementation/PHASE-2-IMPLEMENTATION-REPORT.md`, `PHASE-2-TEST-AND-VERIFICATION-REPORT.md`, `TRYTON-8.0-VERSION-AND-PACKAGE-LOCK.md`, `TRYTON-DEPENDS-VERIFIED.md`, `TRYTON-MODULE-ACTIVATION-DAG.md`.
- Why Owner review: staging the E-reports without it leaves their central extraction step irreproducible from the repo; staging it obliges the Owner to accept it as maintained tooling (document which venv/Tryton version it was run against). It breaks nothing if omitted — no code imports it and CI does not run it.
- **Recommendation: CONDITIONAL Batch 7 — stage only together with the Tryton evidence docs in Batch 6, on Owner approval to promote J→tooling.**

### J-4 `scripts/validate_requirements.py` — reusable requirements validator (promotable)
- Evidence: proper shebang/`main()`/exit-code contract (0 PASS / 1 FAIL); stdlib only; paths derived from `__file__` (portable, no hard-coded drive); validates BRD/SRS/RTM/ADR ID integrity, gap registers, table columns and MoSCoW vocabulary across `planning/requirements/` + `decisions/`.
- Referenced by: `planning/requirements/REQUIREMENTS-BASELINE-RECORD.md`, `scripts/AUDIT-RESULTS.md`, `research/tryton/TRYTON-CAPABILITY-RESEARCH.md` (tracked), `research/architecture/APPLICATION-SERVER-TOPOLOGY-RESEARCH.md`, `research/graphify/GRAPHIFY-CAPABILITY-RESEARCH.md`.
- Why Owner review: if the Batch 5 requirements documents are staged as the canonical baseline, this validator is the only in-repo means to re-check them; conversely `scripts/AUDIT-RESULTS.md` (Category E) is effectively its output narrative — staging one without the other strands evidence. Owner must decide whether requirements validation is a maintained gate (then it also deserves a CI job — future work, not in CI today) or a one-time audit aid to preserve outside Git.
- **Recommendation: CONDITIONAL Batch 7 — pair with Batch 5 requirements docs + `scripts/AUDIT-RESULTS.md`, only on Owner approval.**

### J-5 `scripts/phase7_load_benchmark.py` — live load benchmark (promotable, environment-heavy)
- Evidence: proper `main()`; imports the live stack (`bff.erasyntech_bff.app`, `control_plane_backend`, `tryton_adapter`, `erasyntech_control`, `httpx`, `uvicorn`, `psycopg`); starts an in-process Uvicorn server and requires PostgreSQL + Tryton; inserts repo-root and `platform/` into `sys.path` itself. Same family as the two Category C staging scripts (`oq017_pitr_drill.py`, `tb06_multiworker_benchmark.py`).
- Referenced by: `planning/implementation/PHASE-7-IMPLEMENTATION-REPORT.md`, `PHASE-7-PERFORMANCE-AND-LOAD-TEST-REPORT.md`. CI does not run it.
- Why Owner review: Phase 7 performance claims in Batch 6 evidence are not reproducible from the repo without it, but it is unrunnable without the full BFF/platform/Tryton/Postgres environment and env-var contract (§3) — staging it without that context invites misuse. Owner must decide: maintained benchmark (Batch 7, with run prerequisites documented) or preserve outside Git with the Phase 7 reports.
- **Recommendation: CONDITIONAL Batch 7 — stage only with Phase 7 evidence, on Owner approval.**

## 2. Category G disposition (all 74)

Method: byte-hash duplicate detection, snippet-overlap check of each `.txt` excerpt against every other tracked/untracked document, reference scan (which other files name each G file), and header inspection of the 6 `.py` files. **Result: only 1 of 74 G files (`scripts/validation-report.txt`) is referenced by any other file; omitting all other G files breaks no build, import, CI job, or document link.** Subgroups (each file in exactly one):

### G-A Duplicate artifacts — byte-identical groups (7 files, 3 groups)
- `exec.txt` = `exec_full.txt`
- `sec83.txt` = `sec83_final.txt` = `sec83_full.txt`
- `temp_gap.txt` = `temp_gap2.txt`
Disposition: **exclude from staging.** Keep at most one copy outside Git if the Owner wants the drafting trail; the surviving content already lives in the canonical documents (`planning/module-planning/INDUSTRY-SPECIFIC-MODULE-PLANNING.md`, `COMMON-ERP-MODULE-CATALOG-AND-CLASSIFICATION.md`).

### G-B Temporary logs/output — derivative excerpts superseded by canonical docs (56 files)
Every file below is a fragment (several capped at exactly 500/1000/3000/10000 bytes, many starting mid-sentence) whose sampled content was found verbatim in a canonical document that is tracked or in Batch 5/6: `planning/module-planning/INDUSTRY-SPECIFIC-MODULE-PLANNING.md`, `COMMON-ERP-MODULE-CATALOG-AND-CLASSIFICATION.md` (tracked), `MODULE-DEPENDENCY-MATRIX.md`, or `research/tryton/TRYTON-CAPABILITY-RESEARCH.md` (tracked).
Disposition: **exclude from staging; preserve outside Git only if the Owner wants a drafting archive, otherwise Owner-approved disposal.** Do not delete on the basis of this review alone.

- `conf.txt`
- `edu_conf.txt`
- `industry_tables.txt`
- `mfg_head.txt`
- `mod_class_table.txt`
- `mod_detail.txt`
- `mod_details.txt`
- `mod_table.txt`
- `ngo_conf.txt`
- `planning/module-planning/dedup_section.txt`
- `planning/module-planning/edu_table.txt`
- `planning/module-planning/gen_table.txt`
- `planning/module-planning/hea_table.txt`
- `planning/module-planning/manu_table.txt`
- `planning/module-planning/mod_class.txt`
- `planning/module-planning/ngo_table.txt`
- `planning/module-planning/ret_table.txt`
- `planning/module-planning/section83.txt`
- `planning/module-planning/ser_table.txt`
- `planning/module-planning/val_section.txt`
- `ret_conf.txt`
- `sec72.txt`
- `sec73.txt`
- `sec81.txt`
- `section9.txt`
- `task41_modules.txt`
- `task41_summary.txt`
- `temp_common.txt`
- `temp_common2.txt`
- `temp_common3.txt`
- `temp_common4.txt`
- `temp_common5.txt`
- `temp_common6.txt`
- `temp_gap3.txt`
- `temp_gap4.txt`
- `temp_industry.txt`
- `temp_industry10.txt`
- `temp_industry11.txt`
- `temp_industry12.txt`
- `temp_industry2.txt`
- `temp_industry3.txt`
- `temp_industry4.txt`
- `temp_industry5.txt`
- `temp_industry6.txt`
- `temp_industry7.txt`
- `temp_industry8.txt`
- `temp_industry9.txt`
- `temp_industry_83.txt`
- `temp_matrix.txt`
- `temp_oq.txt`
- `temp_tryton.txt`
- `temp_tryton2.txt`
- `temp_tryton3.txt`
- `temp_tryton_depends.txt`
- `temp_tryton_module.txt`
- `temp_tryton_s5.txt`

### G-C Potentially useful evidence — unique generated/process outputs (3 files) — preserve outside Git
- `conf_totals.txt` — per-industry confidence/provenance totals not found verbatim in any other document; potentially useful audit arithmetic. Archive outside Git or have the Owner fold it into the canonical planning doc (future edit, not done here).
- `scripts/validation-report.txt` — UTF-16LE generated output of `validate_requirements.py` (367 defined IDs, 0 errors, 0 warnings, RESULT: VALIDATION PASSED) and the **only G file referenced elsewhere** (`REQUIREMENTS-BASELINE-RECORD.md`, `ADR-003-DECISION-READINESS-REVIEW.md`, `APPLICATION-SERVER-TOPOLOGY-RESEARCH.md`, `scripts/AUDIT-RESULTS.md`). If Batch 5/6 docs are staged without it, those references dangle. Prefer regenerating it as UTF-8 from the validator (future approved change) or preserving this copy outside Git as frozen evidence.
- `planning/module-planning/debug_content.txt` — 309,932-byte UTF-16LE dump of the industry-planning document (debug artefact from correction work). Preserve outside Git if process evidence is wanted; no staging value (encoding defeats diff/review).

### G-D Preserve outside Git — one-off in-place mutation scripts (6 files) — DO NOT STAGE AS-IS
All six are top-level scripts with **no `__main__` guard** that read `planning/module-planning/MODULE-DEPENDENCY-MATRIX.md` via hard-coded `D:\Erasyntech-ERP\...` paths and rewrite it in place (`apply_corrections.py`, `apply_corrections2.py`, `apply_corrections3.py`, `audit_corrections.py`, `final_corrections.py`, `fix_compat.py`). Importing any of them mutates the document. They are evidence of *how* corrections were applied, not reusable tooling.
- `planning/module-planning/apply_corrections.py`
- `planning/module-planning/apply_corrections2.py`
- `planning/module-planning/apply_corrections3.py`
- `planning/module-planning/audit_corrections.py`
- `planning/module-planning/final_corrections.py`
- `planning/module-planning/fix_compat.py`
Disposition: **preserve outside Git** (offline archive) if the transformation history matters; never stage in current form.

### G-E Generated/empty (2 files)
- `frontend/next-env.d.ts` — Next.js-generated type entrypoint (288 bytes). **Special case:** `frontend/tsconfig.json` includes it and CI runs `typecheck` before `build` (build regenerates it). Owner decision in §6 — either stage it as a generated-but-tracked exception with Batch 3 (common Next.js practice) or ignore it only after a CI trial proves typecheck passes without it.
- `hea_conf.txt` — empty (0 bytes). Exclude; disposal on Owner instruction.

## 3. Dependency and packaging gaps (Categories A/B/C)

### `platform/` — manifest complete; lockfile/CI drift is the gap
- `platform/pyproject.toml` (tracked, modified — stage in Batch 1): `requires-python >=3.11`, deps `boto3>=1.34`, `psycopg[binary]>=3.1`, `tzdata`, dev extra `pytest>=8`, setuptools package-data `sql/*.sql` (so `004_tenant_provisioning_attempts.sql` ships automatically).
- `platform/requirements-lock.txt` (untracked, Batch 1): 17 pinned packages (incl. `pytest==9.2.0`, `boto3==1.44.18`, `psycopg==3.3.9`).
- Gap: CI Job 1 ignores both the dev extra and the lockfile (`pip install -e ./platform pytest`, unpinned). Local/CI divergence risk — Owner may later align CI to the lockfile; not a staging blocker.
- Runtime env contract (names only, no values in repo): `ERASYNTECH_CONTROL_DSN`, `ERASYNTECH_TENANT_ADMIN_DSN`, tenant-DB host/port/prefix/ssl names, `ERASYNTECH_AWS_REGION`, `ERASYNTECH_AWS_KMS_KEY_ID`, `ERASYNTECH_AWS_SECRET_PREFIX`, `ERASYNTECH_SECRET_BACKEND`, `ERASYNTECH_SECRET_FILE_DIR`, plus `ERASYNTECH_TEST_PG_DSN` for tests. No `.env.example` exists — recommend Owner-approved creation (names + placeholders only) as follow-up; it cannot be staged today because it does not exist.

### `bff/` — NO dependency manifest (highest packaging gap)
- Present: 6 source + 6 test files. Absent: `pyproject.toml` / `requirements*.txt` / `README.md` / `.env.example` / `tests/__init__.py`. No `__main__` entrypoint; run model is implied (uvicorn against `bff.erasyntech_bff.app`).
- External imports (non-test): `fastapi`, `pydantic`, `psycopg`, `psycopg_pool`, `trytond`. Tests additionally exercise `boto3`/`botocore`, `proteus`, `pytest`.
- How it runs today: CI Job 2 ad-hoc installs `fastapi httpx uvicorn psycopg[binary] psycopg_pool boto3 pytest trytond==8.0.15 proteus==8.0.0` (mostly **unpinned**), and each BFF test file self-inserts repo-root + `platform/` into `sys.path`. Reproducibility relies on `python -m pytest` cwd semantics and test-file path hacks — fragile outside CI.
- Internal edges forcing co-staging: `app.py`→`erasyntech_control.errors/resolution`; `control_plane_backend.py`→`erasyntech_control` (package init); `mfa.py`→`erasyntech_control.secrets` (new Batch 1 file); `tryton_adapter.py`→`tryton_integration.ir_queue_guard`→`queue_context`. One BFF test also imports `bff.tests.test_phase7_closure_security` — the BFF test set is atomic.
- Recommendation: Owner-approved follow-up to add a `bff` manifest (future file creation + review), or formally accept the CI ad-hoc list as interim. Either way Batch 2 can stage now; do not claim reproducible BFF installs from the repo alone.

### `tryton_integration/` — NO dependency manifest; version-pin discrepancy
- Present: 4 source + 6 tests. Absent: manifest, README, `tests/__init__.py`. Non-test external import: `trytond` only (tests add `proteus`, `pytest`).
- CI pins `trytond==8.0.15` / `proteus==8.0.0`, while research/planning documents discuss Tryton 8.2 — Owner should confirm the intended pin before treating Batch 2+4 as the reproducible baseline.
- Edges: `ir_queue_guard`→`queue_context`; tests import `dependency_gate`, `queue_context`, `ir_queue_guard`. Stage all 10 together (Batch 2), and never without Batch 1 platform (BFF adapter sits on top).

### `frontend/` — manifests complete; version pinning lives only in CI
- Present and mutually consistent: `package.json` (next/react 19/lucide-react/clsx/tailwind-merge; dev: vitest, testing-library, eslint 9, typescript, tailwindcss v4, …), `pnpm-lock.yaml` (193,879 bytes), `pnpm-workspace.yaml` (esbuild build allowance), `next.config.ts`, `tsconfig.json`, `postcss.config.mjs`, `eslint.config.mjs`, `vitest.config.ts`, `vitest.setup.ts`.
- Verified: every external package imported under `frontend/src` is declared in `package.json` (undeclared: none); all 330 internal (`@/`/relative) imports resolve to files in the untracked set. Remaining declared deps serve config/test/build (`react-dom`, `typescript`, `eslint`, `jsdom`, types, …).
- Gaps: no `.nvmrc` (Node 22 and pnpm 11 are pinned only inside CI Job 3), no `frontend/README.md`, no `.env.example`. `next.config.ts` needs only optional `BFF_INTERNAL_URL` (has a localhost default), so builds do not require env secrets.
- `tsconfig.json` has `incremental: true` and includes `next-env.d.ts` — see §2 G-E / §6 for the two generated-file decisions.

### CI `.github/workflows/ci.yml` (Category C) — path assumptions
- Job 1 `platform-control-plane`: `pip install -e ./platform pytest` → `pytest platform/tests`. Assumes Batch 1 paths exist.
- Job 2 `bff-and-tryton-integration`: ad-hoc pip list (above) → `pytest bff/tests tryton_integration/tests`. Assumes Batch 2 paths exist; also transitively assumes Batch 1 (`erasyntech_control.secrets` etc. via BFF test self-inserted `platform/` path).
- Job 3 `frontend`: pnpm 11 / Node 22, `cache-dependency-path: frontend/pnpm-lock.yaml`, `pnpm install --frozen-lockfile`, audit, typecheck, lint, test, build. Assumes Batch 3 paths exist; `--frozen-lockfile` fails if `package.json`/`pnpm-lock.yaml` are out of sync or absent.
- No job runs `deploy/staging/*.sh`, the C scripts, the J scripts, or `validate_requirements.py` — omitting those never breaks CI, only evidence reproducibility.

## 4. `.gitignore` recommendations (review of prior proposal — NOT applied)

Verified with read-only `git check-ignore` against the current working-copy `.gitignore` (35 lines; itself a modified tracked file adding `.venv-tryton/`, `tryton-dev/`, and the frontend block):

| Proposal | Verdict | Evidence |
|---|---|---|
| `.venv-*/` (covers `.venv-tryton-linux/`, `.venv-linux/`, `.venv-ci-*/`; explicit `platform/.venv-*/` redundant but harmless) | **Approve** | `git check-ignore .venv-linux/x` → not ignored today; `.venv-tryton-linux/x` ignored only by that venv's internal `.gitignore:1:*` |
| `platform/.venv/` | Redundant (`.venv/` already matches at any depth) — harmless if added for readability | pattern without slash matches basename at any level |
| `*.tsbuildinfo` | **Approve** | `frontend/tsconfig.tsbuildinfo` → not ignored (rc=1); `tsconfig` `incremental:true`; CI typecheck regenerates it. This is the one H file. |
| `frontend/next-env.d.ts` | **Defer — Owner fork (see §2 G-E)** | not ignored today; tracked-next-env is Next.js convention and CI typechecks before building. Do not add to `.gitignore` in the same breath as `*.tsbuildinfo` without a CI trial. |
| `*.dump`, `*.sql.gz`, `*.bak`, `backups/` | **Approve as defence-in-depth** | `x.dump` → not ignored today; no such files currently untracked; `*.bak` breadth is acceptable given none exist in-tree |
| `tryton-dev/` | Already in working-copy `.gitignore` — no new action | — |
| (new) `!.env.example` negation | **Approve when/if an example file is created** | current `.env.*` would also ignore a future `.env.example` — add the negation in the same future change that creates it |
| Ignore `temp_*.txt` / root `*.txt` fragments by pattern | **Do not approve** | Ignoring hides G evidence before Owner disposition (§2); decide file disposition first, patterns second |

Current working-copy `.gitignore` additions themselves (`.venv-tryton/`, `tryton-dev/`, `node_modules/`, `.next/`, `frontend/out/`, `frontend/coverage/`) are sound and are staged only as part of Batch 0 on Owner approval. **This review modifies `.gitignore` in no way.**

## 5. Risks of incomplete staging (build / dependency / CI breakage)

| If you stage… but omit… | Consequence |
|---|---|
| `.github/workflows/ci.yml` (Batch 4) before Batches 1–3 | Job 2 `pytest bff/tests tryton_integration/tests` errors on missing paths; Job 3 `pnpm install --frozen-lockfile` fails without `frontend/package.json`+lockfile. **CI red on first push.** |
| Modified `platform/erasyntech_control/__init__.py` without the 5 new platform modules | `ImportError` (`admin`, `localization`, `provisioning`, `retention`, `secrets` are imported by package init) — platform tests, BFF, and scripts all fail. |
| New platform modules / `sql/004` without modified `__init__.py`, `pyproject.toml`, tests | Partial exports; `test_migrations.py`/`test_migration_003.py` reference `004`; migration glob would still discover 004 for old code, but provisioning tests import `erasyntech_control.provisioning` directly. Incoherent half-state. |
| `bff/` without `platform/` Batch 1 | `mfa.py`→`erasyntech_control.secrets` and `control_plane_backend`→package init fail; 4+ BFF tests fail at collection. |
| `bff/` without `tryton_integration/` | `tryton_adapter`→`ir_queue_guard`→`queue_context` ImportError; TB-02 tests gone. |
| Any single BFF test file alone | `test_tb06_multiworker_shared_state.py` imports `bff.tests.test_phase7_closure_security` — collection error. |
| `frontend/src` without `package.json`+`pnpm-lock.yaml`+`pnpm-workspace.yaml`+configs | Frozen-lockfile install fails or resolves different versions; `@/*` alias (tsconfig/vitest) undefined. |
| `frontend` tests without `vitest.setup.ts`/`vitest.config.ts` | Test harness breaks (jsdom env + setup file + `@` alias live there). |
| Docs (Batch 6) without J-3/J-4/J-5 scripts | **No build/CI break** — but cited extraction/validation/benchmark steps become irreproducible; dangling evidence references (also for `scripts/validation-report.txt`, §2 G-C). |
| `deploy/` configs without Batch 4 shell runners (or vice versa) | No CI break (CI never runs them); staging runbook story incomplete. `run_tb06_staging.sh` explicitly invokes `scripts/tb06_multiworker_benchmark.py`. |
| Bulk-staging the whole tree (`git add -A` equivalent) | Commits 74 G files (incl. 6 import-mutating scripts and exact duplicates), `tsconfig.tsbuildinfo`, and unreviewed J scripts; `.env`-adjacent mistakes become likely. **Prohibited by this review's recommendation.** |

Residual risks even with correct batches: unpinned CI pip installs (Job 2) and ignored `platform/requirements-lock.txt` in Job 1 (version drift); Tryton 8.0.15 pin vs 8.2 docs; Node/pnpm versions pinned only in CI; BFF path setup via `python -m pytest` + in-test `sys.path` inserts (works in CI shape, fragile for IDEs/other runners).

## 6. Proposed staging batches (exact paths — proposal only, nothing staged)

Sequencing rule: **Batches 1→2→3→4 in that order** (CI last) keeps every landing CI-equivalent to today's no-CI baseline until Batch 4 flips CI on with all paths present. Batches 0/5/6 may land any time; Batch 7 only per-file on Owner approval (see §1). Stage by exact paths below — never by directory glob that would sweep in G/H files (notably `frontend/`, `planning/module-planning/`, repo root).

### Batch 0 — Governance foundation (Owner approval; no code impact) (9 paths)
- ``.gitignore` (MODIFIED tracked — stage its working-copy version only if Owner approves current content; §4 additions are NOT in this batch)`
- ``AGENTS.md``
- ``CLAUDE.md``
- ``README.md``
- ``decisions/architecture-decisions/ADR-001-customer-onboarding-model.md``
- ``decisions/architecture-decisions/ADR-002-database-per-customer.md``
- ``decisions/architecture-decisions/ADR-003-application-server-architecture.md``
- ``decisions/architecture-decisions/README.md``
- ``frontend/AGENTS.md``

### Batch 1 — Platform control plane MANDATORY ATOMIC (28) (28 paths)
- ``platform/README.md` (modified tracked)`
- ``platform/erasyntech_control/__init__.py` (modified tracked)`
- ``platform/erasyntech_control/entitlements.py` (modified tracked)`
- ``platform/erasyntech_control/errors.py` (modified tracked)`
- ``platform/erasyntech_control/repositories.py` (modified tracked)`
- ``platform/erasyntech_control/resolution.py` (modified tracked)`
- ``platform/erasyntech_control/validation.py` (modified tracked)`
- ``platform/pyproject.toml` (modified tracked)`
- ``platform/tests/conftest.py` (modified tracked)`
- ``platform/tests/test_entitlements.py` (modified tracked)`
- ``platform/tests/test_lifecycle.py` (modified tracked)`
- ``platform/tests/test_migration_003.py` (modified tracked)`
- ``platform/tests/test_migrations.py` (modified tracked)`
- ``platform/tests/test_resolution.py` (modified tracked)`
- ``platform/erasyntech_control/admin.py``
- ``platform/erasyntech_control/localization.py``
- ``platform/erasyntech_control/provisioning.py``
- ``platform/erasyntech_control/retention.py``
- ``platform/erasyntech_control/secrets.py``
- ``platform/erasyntech_control/sql/004_tenant_provisioning_attempts.sql``
- ``platform/requirements-lock.txt``
- ``platform/tests/test_aws_secrets_manager.py``
- ``platform/tests/test_disaster_recovery.py``
- ``platform/tests/test_oq019_bangladesh_localization.py``
- ``platform/tests/test_oq020_regional_topology.py``
- ``platform/tests/test_provisioning.py``
- ``platform/tests/test_retention_policy.py``
- ``platform/tests/test_secrets.py``

Includes `sql/004_*.sql` (glob-discovered; referenced by migration tests) and `requirements-lock.txt`. Do not split.
### Batch 2 — BFF + Tryton integration MANDATORY ATOMIC (22; requires Batch 1 landed or same commit) (22 paths)
- ``bff/erasyntech_bff/__init__.py``
- ``bff/erasyntech_bff/app.py``
- ``bff/erasyntech_bff/control_plane_backend.py``
- ``bff/erasyntech_bff/mfa.py``
- ``bff/erasyntech_bff/security.py``
- ``bff/erasyntech_bff/tryton_adapter.py``
- ``bff/tests/test_bff_security_and_tryton.py``
- ``bff/tests/test_oq013_totp_mfa.py``
- ``bff/tests/test_phase6_multitenant_platform.py``
- ``bff/tests/test_phase7_closure_security.py``
- ``bff/tests/test_phase7_security_and_reliability.py``
- ``bff/tests/test_tb06_multiworker_shared_state.py``
- ``tryton_integration/__init__.py``
- ``tryton_integration/dependency_gate.py``
- ``tryton_integration/ir_queue_guard.py``
- ``tryton_integration/queue_context.py``
- ``tryton_integration/tests/test_oq018_localization_and_currency.py``
- ``tryton_integration/tests/test_oq019_tryton_bd_tax.py``
- ``tryton_integration/tests/test_phase3_core_erp.py``
- ``tryton_integration/tests/test_phase4_operations.py``
- ``tryton_integration/tests/test_tb02_ir_queue_integration.py``
- ``tryton_integration/tests/test_tb02_queue_context.py``

Caveat: no manifests exist for either package (§3) — stage as-is only with Owner acceptance of the CI ad-hoc install list, or after a separately approved manifest-creation change.
### Batch 3 — Frontend MANDATORY ATOMIC (88 core paths) (88 paths)
- ``frontend/eslint.config.mjs``
- ``frontend/next.config.ts``
- ``frontend/package.json``
- ``frontend/pnpm-lock.yaml``
- ``frontend/pnpm-workspace.yaml``
- ``frontend/postcss.config.mjs``
- ``frontend/src/__tests__/admin-security.test.tsx``
- ``frontend/src/__tests__/localization.test.tsx``
- ``frontend/src/__tests__/navigation.test.ts``
- ``frontend/src/__tests__/portal-pages.test.tsx``
- ``frontend/src/__tests__/square-tile-dashboards.test.tsx``
- ``frontend/src/__tests__/stage-d-auth-tenant.test.tsx``
- ``frontend/src/__tests__/ui-components.test.tsx``
- ``frontend/src/__tests__/ux-navigation-services.test.tsx``
- ``frontend/src/__tests__/wcag-accessibility.test.tsx``
- ``frontend/src/app/(admin)/admin/page.tsx``
- ``frontend/src/app/(app)/[module]/page.tsx``
- ``frontend/src/app/(app)/erp/page.tsx``
- ``frontend/src/app/(app)/layout.tsx``
- ``frontend/src/app/(app)/portal/billing/page.tsx``
- ``frontend/src/app/(app)/portal/custom-services/page.tsx``
- ``frontend/src/app/(app)/portal/explore/page.tsx``
- ``frontend/src/app/(app)/portal/modules/page.tsx``
- ``frontend/src/app/(app)/portal/page.tsx``
- ``frontend/src/app/(app)/portal/subscription/page.tsx``
- ``frontend/src/app/(app)/portal/team/page.tsx``
- ``frontend/src/app/(app)/portal/usage/page.tsx``
- ``frontend/src/app/(app)/portal/workspace/page.tsx``
- ``frontend/src/app/(app)/services/completed/page.tsx``
- ``frontend/src/app/(app)/services/page.tsx``
- ``frontend/src/app/(app)/services/progress/page.tsx``
- ``frontend/src/app/(app)/services/quotations/page.tsx``
- ``frontend/src/app/(app)/services/request/page.tsx``
- ``frontend/src/app/(app)/services/requests/page.tsx``
- ``frontend/src/app/(app)/settings/page.tsx``
- ``frontend/src/app/(auth)/forgot-password/page.tsx``
- ``frontend/src/app/(auth)/login/page.tsx``
- ``frontend/src/app/(public)/layout.tsx``
- ``frontend/src/app/(public)/marketplace/[slug]/page.tsx``
- ``frontend/src/app/(public)/marketplace/page.tsx``
- ``frontend/src/app/(public)/onboarding/page.tsx``
- ``frontend/src/app/(public)/pricing/page.tsx``
- ``frontend/src/app/(public)/register/page.tsx``
- ``frontend/src/app/globals.css``
- ``frontend/src/app/layout.tsx``
- ``frontend/src/app/page.tsx``
- ``frontend/src/components/admin/AdminDashboardClient.tsx``
- ``frontend/src/components/auth/AuthContext.tsx``
- ``frontend/src/components/auth/ForgotPasswordForm.tsx``
- ``frontend/src/components/auth/LoginForm.tsx``
- ``frontend/src/components/dashboard/DashboardWidgets.tsx``
- ``frontend/src/components/erp/ModuleFoundationView.tsx``
- ``frontend/src/components/i18n/LocaleProvider.tsx``
- ``frontend/src/components/i18n/LocaleSwitcher.tsx``
- ``frontend/src/components/layout/AppShell.tsx``
- ``frontend/src/components/layout/Breadcrumbs.tsx``
- ``frontend/src/components/layout/PageHeader.tsx``
- ``frontend/src/components/layout/PublicShell.tsx``
- ``frontend/src/components/layout/Sidebar.tsx``
- ``frontend/src/components/layout/Topbar.tsx``
- ``frontend/src/components/services/CustomServicesView.tsx``
- ``frontend/src/components/theme/ThemeProvider.tsx``
- ``frontend/src/components/theme/ThemeToggle.tsx``
- ``frontend/src/components/ui/Badge.tsx``
- ``frontend/src/components/ui/Button.tsx``
- ``frontend/src/components/ui/Card.tsx``
- ``frontend/src/components/ui/DataTable.tsx``
- ``frontend/src/components/ui/DemoBanner.tsx``
- ``frontend/src/components/ui/Dialog.tsx``
- ``frontend/src/components/ui/Input.tsx``
- ``frontend/src/components/ui/Select.tsx``
- ``frontend/src/components/ui/SquareDashboardTile.tsx``
- ``frontend/src/components/ui/StatCard.tsx``
- ``frontend/src/components/ui/States.tsx``
- ``frontend/src/components/ui/Tabs.tsx``
- ``frontend/src/i18n/formatters.ts``
- ``frontend/src/i18n/messages.ts``
- ``frontend/src/lib/bff-client.ts``
- ``frontend/src/lib/demo-data.ts``
- ``frontend/src/lib/erp-boundary.ts``
- ``frontend/src/lib/module-dashboards.ts``
- ``frontend/src/lib/navigation.ts``
- ``frontend/src/lib/utils.ts``
- ``frontend/src/proxy.ts``
- ``frontend/src/types/erp.ts``
- ``frontend/tsconfig.json``
- ``frontend/vitest.config.ts``
- ``frontend/vitest.setup.ts``

### Batch 3 CONDITIONAL — generated file decision (Owner fork, pick one) (1 paths)
Option 3a (recommended for deterministic CI typecheck): stage `frontend/next-env.d.ts` in Batch 3 as generated-but-tracked. Option 3b: exclude it and add the §4 ignore only after a CI trial proves `tsc --noEmit` passes on a clean checkout. **Never stage `frontend/tsconfig.tsbuildinfo` (H).**
- ``frontend/next-env.d.ts``

### Batch 4 — CI + deploy/staging MANDATORY LAST (8) (8 paths)
- ``.github/workflows/ci.yml``
- ``deploy/aws/iam-secretsmanager-policy-template.json``
- ``deploy/staging/pgbouncer.ini``
- ``deploy/staging/postgresql-pitr.conf``
- ``deploy/staging/run_pitr_drill.sh``
- ``deploy/staging/run_tb06_staging.sh``
- ``scripts/oq017_pitr_drill.py``
- ``scripts/tb06_multiworker_benchmark.py``

`deploy/staging/run_tb06_staging.sh` invokes `scripts/tb06_multiworker_benchmark.py` — both included. Placeholder-only IAM template (prior report §6). Land only after Batches 1–3.
### Batch 5 — Architecture/governance & requirements docs OPTIONAL DOCS (40) (40 paths)
- ``planning/database-design/DATABASE-DESIGN-FOUNDATION-AND-DATA-OWNERSHIP.md``
- ``planning/database-design/DATABASE-DOMAIN-AND-ENTITY-CLASSIFICATION.md``
- ``planning/database-design/DATABASE-VERSION-COMPATIBILITY-ANALYSIS.md``
- ``planning/database-design/ENTITY-RELATIONSHIP-AND-DATA-INTEGRITY-ANALYSIS.md``
- ``planning/implementation/CUSTOM-WEBSITE-INFORMATION-ARCHITECTURE.md``
- ``planning/implementation/ERASYNTECH-NATIVE-TRYTON-AND-CUSTOM-WEBSITE-DEVELOPMENT-ROADMAP.md``
- ``planning/implementation/FRONTEND-ARCHITECTURE-FOUNDATION.md``
- ``planning/implementation/SECURITY-AND-TENANT-ISOLATION-DESIGN.md``
- ``planning/implementation/TB-03-DEDICATED-TIER-PLACEMENT-DESIGN-AND-TEST-PLAN.md``
- ``planning/implementation/TENANT-PROVISIONING-IMPLEMENTATION-BLUEPRINT.md``
- ``planning/implementation/TESTING-AND-ACCEPTANCE-STRATEGY.md``
- ``planning/implementation/TRYTON-INTEGRATION-AND-API-ARCHITECTURE.md``
- ``planning/implementation/governance-and-architecture-package/01-PHASE-7-GOVERNANCE-RECONCILIATION.md``
- ``planning/implementation/governance-and-architecture-package/02-AUDITED-SUPER-ADMIN-SUPPORT-ACCESS-DESIGN.md``
- ``planning/implementation/governance-and-architecture-package/03-CMS-ARCHITECTURE-AND-CONTENT-MODEL.md``
- ``planning/implementation/governance-and-architecture-package/04-MULTI-TENANT-SAAS-ARCHITECTURE.md``
- ``planning/implementation/governance-and-architecture-package/05-FRONTEND-REMEDIATION-SPECIFICATION.md``
- ``planning/implementation/governance-and-architecture-package/06-PHASE-7-REMEDIATION-CHECKLIST.md``
- ``planning/implementation/governance-and-architecture-package/07-PHASE-7-REMEDIATION-PRIORITY-AND-AUTHORIZATION-BRIEF.md``
- ``planning/implementation/governance-and-architecture-package/08-PROJECT-OWNER-DECISION-REGISTER.md``
- ``planning/implementation/governance-and-architecture-package/README.md``
- ``planning/module-planning/ACTIVATION-DEPENDENCY-GRAPH.md``
- ``planning/module-planning/ACTIVATION-LIFECYCLE-STATE-MACHINE.md``
- ``planning/module-planning/CENTRAL-CONTROL-DB-ENTITLEMENT-SCHEMA.md``
- ``planning/module-planning/ENTITLEMENT-MATRIX.md``
- ``planning/module-planning/EVIDENCE-STANDARDS.md``
- ``planning/module-planning/EVIDENCE-TRACEABILITY-MATRIX.md``
- ``planning/module-planning/INDUSTRY-PACKAGE-DEFINITIONS.md``
- ``planning/module-planning/INDUSTRY-SPECIFIC-MODULE-PLANNING.md``
- ``planning/module-planning/MODULE-ACTIVATION-RULES.md``
- ``planning/module-planning/MODULE-DEPENDENCY-MATRIX.md``
- ``planning/module-planning/PROJECT-OWNER-DECISION-PACKAGE.md``
- ``planning/module-planning/RESEARCH-SCOPE-DEFINITION.md``
- ``planning/module-planning/TASK-4.4-STEP3-SPECIFICATION-PROPOSAL.md``
- ``planning/module-planning/VALIDATION-CATALOGUE.md``
- ``planning/requirements/BUSINESS-REQUIREMENTS-DOCUMENT.md``
- ``planning/requirements/REQUIREMENTS-BASELINE-RECORD.md``
- ``planning/requirements/REQUIREMENTS-TRACEABILITY-MATRIX.md``
- ``planning/requirements/SOFTWARE-REQUIREMENTS-SPECIFICATION.md``
- ``planning/vision/PRODUCT-VISION-AND-SCOPE.md``

### Batch 6a — Phase evidence: planning/implementation OPTIONAL DOCS (104 paths)
- ``planning/implementation/DECISION-EVIDENCE-REGISTER.md``
- ``planning/implementation/GOVERNANCE-CONSISTENCY-VERIFICATION.md``
- ``planning/implementation/IMPLEMENTATION-BLOCKER-REGISTER.md``
- ``planning/implementation/MASTER-IMPLEMENTATION-STATUS.md``
- ``planning/implementation/MASTER-PROJECT-OWNER-DECISION-PACKAGE.md``
- ``planning/implementation/NATIVE-TRYTON-MODULE-INVENTORY-AND-EVIDENCE-MATRIX.md``
- ``planning/implementation/OQ-013-MFA-SECURITY-VERIFICATION-REPORT.md``
- ``planning/implementation/OQ-013-TEST-AND-REGRESSION-REPORT.md``
- ``planning/implementation/OQ-013-TOTP-MFA-IMPLEMENTATION-REPORT.md``
- ``planning/implementation/OQ-014-AWS-SECRETS-MANAGER-ARCHITECTURE.md``
- ``planning/implementation/OQ-014-PRODUCTION-SECRETSTORE-READINESS-PACKAGE.md``
- ``planning/implementation/OQ-015-DATA-RETENTION-IMPLEMENTATION-REPORT.md``
- ``planning/implementation/OQ-017-AND-OQ-020-STAGING-VALIDATION-PLAN.md``
- ``planning/implementation/OQ-017-DISASTER-RECOVERY-IMPLEMENTATION-REPORT.md``
- ``planning/implementation/OQ-017-PITR-FINAL-VALIDATION-PACKAGE.md``
- ``planning/implementation/OQ-018-CURRENCY-VERIFICATION-REPORT.md``
- ``planning/implementation/OQ-018-LOCALIZATION-AND-TRANSLATION-MATRIX.md``
- ``planning/implementation/OQ-018-LOCALIZATION-IMPLEMENTATION-REPORT.md``
- ``planning/implementation/OQ-018-TEST-AND-REGRESSION-REPORT.md``
- ``planning/implementation/OQ-019-ACCOUNTING-LOCALIZATION-GAP-REPORT.md``
- ``planning/implementation/OQ-019-BANGLADESH-CA-LEGAL-FINAL-SIGNOFF-PACKAGE.md``
- ``planning/implementation/OQ-019-BANGLADESH-IMPLEMENTATION-REPORT.md``
- ``planning/implementation/OQ-019-BANGLADESH-STATUTORY-COMPLIANCE-MATRIX.md``
- ``planning/implementation/OQ-019-CA-AND-LEGAL-REVIEW-PACKAGE.md``
- ``planning/implementation/OQ-019-PDPA-2026-DATA-PROTECTION-ASSESSMENT.md``
- ``planning/implementation/OQ-019-TEST-AND-REGRESSION-REPORT.md``
- ``planning/implementation/OQ-019-VAT-SD-AND-INCOME-TAX-VERIFICATION.md``
- ``planning/implementation/OQ-020-ARCHITECTURE-IMPLEMENTATION-REPORT.md``
- ``planning/implementation/OQ-020-AWS-REGIONAL-SERVICE-MATRIX.md``
- ``planning/implementation/OQ-020-CROSS-REGION-DR-DESIGN.md``
- ``planning/implementation/OQ-020-DATA-RESIDENCY-LEGAL-CHECKLIST.md``
- ``planning/implementation/OQ-020-LATENCY-AND-COST-ASSESSMENT.md``
- ``planning/implementation/OQ-020-REGIONAL-DR-FINAL-VALIDATION-PACKAGE.md``
- ``planning/implementation/PHASE-1-IMPLEMENTATION-AND-VERIFICATION-REPORT.md``
- ``planning/implementation/PHASE-2-ENTRY-CRITERIA.md``
- ``planning/implementation/PHASE-2-IMPLEMENTATION-REPORT.md``
- ``planning/implementation/PHASE-2-TEST-AND-VERIFICATION-REPORT.md``
- ``planning/implementation/PHASE-3-ACCOUNTING-AND-INVENTORY-VALIDATION.md``
- ``planning/implementation/PHASE-3-DEPENDENCY-AND-ACTIVATION-REPORT.md``
- ``planning/implementation/PHASE-3-IMPLEMENTATION-REPORT.md``
- ``planning/implementation/PHASE-3-MODULE-INTEGRATION-MATRIX.md``
- ``planning/implementation/PHASE-3-SECURITY-AND-ACCESS-VERIFICATION.md``
- ``planning/implementation/PHASE-3-TEST-AND-REGRESSION-REPORT.md``
- ``planning/implementation/PHASE-3-TRYTON-MODULE-VERIFICATION.md``
- ``planning/implementation/PHASE-4-ACCOUNTING-STOCK-INTEGRATION-VALIDATION.md``
- ``planning/implementation/PHASE-4-IMPLEMENTATION-REPORT.md``
- ``planning/implementation/PHASE-4-MODULE-INTEGRATION-MATRIX.md``
- ``planning/implementation/PHASE-4-PRODUCTION-WORKFLOW-VALIDATION.md``
- ``planning/implementation/PHASE-4-PROJECT-TIMESHEET-ATTENDANCE-VALIDATION.md``
- ``planning/implementation/PHASE-4-PURCHASE-WORKFLOW-VALIDATION.md``
- ``planning/implementation/PHASE-4-SALES-WORKFLOW-VALIDATION.md``
- ``planning/implementation/PHASE-4-SECURITY-AND-ACCESS-VERIFICATION.md``
- ``planning/implementation/PHASE-4-TEST-AND-REGRESSION-REPORT.md``
- ``planning/implementation/PHASE-4-TRYTON-PACKAGE-AND-DEPENDENCY-VERIFICATION.md``
- ``planning/implementation/PHASE-5-API-ROUTE-AND-PERMISSION-MATRIX.md``
- ``planning/implementation/PHASE-5-AUTHENTICATION-AND-SESSION-VERIFICATION.md``
- ``planning/implementation/PHASE-5-BFF-ARCHITECTURE.md``
- ``planning/implementation/PHASE-5-FRONTEND-INTEGRATION-REPORT.md``
- ``planning/implementation/PHASE-5-IMPLEMENTATION-REPORT.md``
- ``planning/implementation/PHASE-5-SECURITY-AND-AUTHORIZATION-REPORT.md``
- ``planning/implementation/PHASE-5-TENANT-ISOLATION-VERIFICATION.md``
- ``planning/implementation/PHASE-5-TEST-AND-REGRESSION-REPORT.md``
- ``planning/implementation/PHASE-5-TRYTON-INTEGRATION-REPORT.md``
- ``planning/implementation/PHASE-6-DATABASE-ISOLATION-REPORT.md``
- ``planning/implementation/PHASE-6-ENTITLEMENT-AND-SUBSCRIPTION-REPORT.md``
- ``planning/implementation/PHASE-6-IMPLEMENTATION-REPORT.md``
- ``planning/implementation/PHASE-6-PLATFORM-ADMINISTRATION-REPORT.md``
- ``planning/implementation/PHASE-6-SECURITY-AND-RECOVERY-VERIFICATION.md``
- ``planning/implementation/PHASE-6-TASK-TENANT-PROVISIONING.md``
- ``planning/implementation/PHASE-6-TENANT-LIFECYCLE-VERIFICATION.md``
- ``planning/implementation/PHASE-6-TENANT-PROVISIONING-VERIFICATION.md``
- ``planning/implementation/PHASE-6-TEST-AND-REGRESSION-REPORT.md``
- ``planning/implementation/PHASE-7-DATABASE-INTEGRITY-REPORT.md``
- ``planning/implementation/PHASE-7-END-TO-END-TEST-REPORT.md``
- ``planning/implementation/PHASE-7-FINAL-CLOSURE-DEPENDENCY-REGISTER.md``
- ``planning/implementation/PHASE-7-FINAL-EVIDENCE-INDEX.md``
- ``planning/implementation/PHASE-7-FINAL-PROJECT-OWNER-DECISION-PACKAGE.md``
- ``planning/implementation/PHASE-7-FINAL-READINESS-ASSESSMENT.md``
- ``planning/implementation/PHASE-7-FRONTEND-QUALITY-AND-ACCESSIBILITY-REPORT.md``
- ``planning/implementation/PHASE-7-IMPLEMENTATION-REPORT.md``
- ``planning/implementation/PHASE-7-MULTI-TENANT-SECURITY-REPORT.md``
- ``planning/implementation/PHASE-7-OPERATIONAL-APPROVAL-CHECKLIST.md``
- ``planning/implementation/PHASE-7-OWASP-AND-API-SECURITY-REPORT.md``
- ``planning/implementation/PHASE-7-PERFORMANCE-AND-LOAD-TEST-REPORT.md``
- ``planning/implementation/PHASE-7-READINESS-ASSESSMENT.md``
- ``planning/implementation/PHASE-7-RELIABILITY-AND-RECOVERY-REPORT.md``
- ``planning/implementation/PHASE-7-REMEDIATION-EXECUTION-AND-REASSESSMENT-REPORT.md``
- ``planning/implementation/PHASE-7-SECURITY-ASSESSMENT-REPORT.md``
- ``planning/implementation/PHASE-7-TEST-AUTOMATION-AND-REGRESSION-REPORT.md``
- ``planning/implementation/PHASE-7-WCAG-2.1-AA-ACCESSIBILITY-AUDIT.md``
- ``planning/implementation/PRODUCTION-READINESS-GATE-CLOSURE-REPORT.md``
- ``planning/implementation/PRODUCTION-READINESS-GOVERNANCE-DECISION-PACKAGE.md``
- ``planning/implementation/PRODUCTION-READINESS-REMAINING-BLOCKERS.md``
- ``planning/implementation/SEC-P7-01-DEPENDENCY-LOCKFILE-AND-AUDIT-REPORT.md``
- ``planning/implementation/TB-06-FINAL-STAGING-READINESS-PACKAGE.md``
- ``planning/implementation/TB-06-MULTI-WORKER-PGBOUNCER-STAGING-CERTIFICATION.md``
- ``planning/implementation/TB-06-SHARED-SESSION-AND-STAGING-VERIFICATION-PLAN.md``
- ``planning/implementation/TENANT-PROVISIONING-CONFIGURATION-DECISION-ANALYSIS.md``
- ``planning/implementation/TENANT-PROVISIONING-DECISION-BRIEFING.md``
- ``planning/implementation/TENANT-PROVISIONING-TECHNICAL-READINESS-REPORT.md``
- ``planning/implementation/TRYTON-8.0-VERSION-AND-PACKAGE-LOCK.md``
- ``planning/implementation/TRYTON-DEPENDS-VERIFIED.md``
- ``planning/implementation/TRYTON-DEVELOPMENT-ENVIRONMENT.md``
- ``planning/implementation/TRYTON-MODULE-ACTIVATION-DAG.md``

### Batch 6b — Phase evidence: module-planning reports + root reports + audit results OPTIONAL DOCS (29 paths)
- ``AUDIT-FINDINGS.txt``
- ``FINAL-COMPLETION-REPORT.txt``
- ``FINAL-TASK2.8-STATUS.txt``
- ``PHASE_4_TASK42_MANUFACTURING_33SOURCE_INVENTORY.md``
- ``PHASE_4_TASK42_MANUFACTURING_AUDIT_FINAL.md``
- ``PHASE_4_TASK42_MANUFACTURING_AUDIT_REPORT.md``
- ``PHASE_4_TASK42_MANUFACTURING_AUDIT_SCOPE.md``
- ``PHASE_4_TASK42_NGO_AUDIT_REPORT.md``
- ``PHASE_4_TASK42_NGO_CORRECTION_REPORT.md``
- ``PHASE_4_TASK42_SERVICES_AUDIT_REPORT.md``
- ``completion-report-phase2-task2.10.txt``
- ``completion-report-phase2-task2.11.txt``
- ``completion-report-phase2-task2.7.1.txt``
- ``completion-report-phase2-task2.7.2.txt``
- ``completion-report-phase2-task2.8.txt``
- ``phases_task42_cu1415_verification.txt``
- ``phases_task42_ngo_audit.txt``
- ``phases_task42_retail_audit.txt``
- ``phases_task42_retail_verification.txt``
- ``planning/module-planning/AUDIT_REPORT_CONTINUATION.md``
- ``planning/module-planning/INDEPENDENT-AUDIT-REPORT.md``
- ``planning/module-planning/PHASE-4-NEXT-TASK.REPORT.md``
- ``planning/module-planning/PROJECT-OWNER-DECISION-BRIEFING-FINAL-VERIFICATION.md``
- ``planning/module-planning/PROJECT-OWNER-DECISION-BRIEFING-FINAL.md``
- ``planning/module-planning/PROJECT-OWNER-DECISION-PACKAGE-REVISION-REPORT.md``
- ``planning/module-planning/TASK-4.3-CLOSURE-RECORD.md``
- ``planning/module-planning/TASK-4.4-STEP1-INVESTIGATION-REPORT.md``
- ``planning/module-planning/TASK-4.4-STEP1-RECONCILIATION-REPORT.md``
- ``scripts/AUDIT-RESULTS.md``

### Batch 6c — Research/reference OPTIONAL DOCS (archive file conditional, see §7) (13 paths)
- ``planning/archive/requirements/REQUIREMENTS-TRACEABILITY-MATRIX-v0.1-stale-backup.md``
- ``research/architecture/ADR-003-DECISION-READINESS-REVIEW.md``
- ``research/architecture/API-AND-INTEGRATION-ARCHITECTURE-RESEARCH.md``
- ``research/architecture/APPLICATION-SERVER-TOPOLOGY-RESEARCH.md``
- ``research/architecture/ARCHITECTURE-CONSOLIDATION-AND-CONSISTENCY-REVIEW.md``
- ``research/architecture/HIGH-AVAILABILITY-AND-DISASTER-RECOVERY-RESEARCH.md``
- ``research/architecture/PHASE-2-INDEPENDENT-ARCHITECTURE-AUDIT.md``
- ``research/architecture/PHASE-2-RESEARCH-FREEZE-RECORD.md``
- ``research/architecture/SCALABILITY-AND-PERFORMANCE-ARCHITECTURE-RESEARCH.md``
- ``research/architecture/SECURITY-ARCHITECTURE-RESEARCH.md``
- ``research/architecture/SYSTEM-AND-TENANT-ARCHITECTURE-RESEARCH.md``
- ``research/graphify/GRAPHIFY-CAPABILITY-RESEARCH.md``
- ``research/industry-research/INDUSTRY-DOMAIN-RESEARCH.md``

### Batch 6d — Prior audit deliverables OPTIONAL DOCS (1 paths)
- ``planning/implementation/GIT-REPOSITORY-INTEGRITY-CLASSIFICATION-REPORT.md``

(This review file, `planning/implementation/GIT-STAGING-READINESS-REVIEW.md`, belongs in Batch 6d once created by a future approved staging — it is the post-review untracked addition and is not counted in the 407 baseline.)
### Batch 7 CONDITIONAL — promoted J tooling (only files Owner approves, with pairings in §1) (3 paths)
- ``scripts/extract_tryton_deps.py``
- ``scripts/validate_requirements.py``
- ``scripts/phase7_load_benchmark.py``

Excluded from every batch: all G files (§2 lists), `frontend/tsconfig.tsbuildinfo` (H), and `python_investigate.py` / `verify_proposal.py` (J-1/J-2). Accounting check: Batch 0 untracked 8 + Batch 1 untracked 14 + Batch 2 22 + Batch 3 core 88 + Batch 4 8 + Batch 5 40 + Batch 6 147 (E133+F13+prior report 1) + Batch 7 candidates 3 = 330; excluded J-root 2 + G 73 + H 1 = 76; conditional `next-env.d.ts` (1 of the G74) accounted separately; 330+76+1 = 407 current untracked. Modified tracked: Batch 0 `.gitignore` 1 + Batch 1 platform 14 = 15.

## 7. Mandatory vs optional vs Owner-approval

**Mandatory for a working build/CI (must stage together as sequenced above):** Batch 1 (all 28), Batch 2 (all 22), Batch 3 core (88), Batch 4 (8). Within-batch splits break imports, migration tests, frozen-lockfile installs, or CI path assumptions (§5).

**Optional documentation/evidence (no build/CI dependency; stage for record, in any order):** Batch 0 docs portion (8 untracked), Batch 5 (40), Batch 6a–d (147). Caveats: Batch 6 evidence referencing J-3/J-4/J-5 or `validation-report.txt` is fully reproducible only with those Batch 7/G-C companions; the `planning/archive/…stale-backup.md` file in Batch 6c needs an explicit keep-vs-supersede decision.

**Requiring explicit Project Owner approval (nothing here is pre-approved):**
1. Every J disposition (§1): J-1/J-2 preserve-outside/dispose; J-3/J-4/J-5 promote-and-stage (Batch 7) vs preserve outside.
2. Every G subgroup disposition (§2), including the 6 mutation scripts (preserve outside Git — never stage as-is) and byte-identical duplicates.
3. Batch 3 fork for `frontend/next-env.d.ts`, and the standing exclusion of `frontend/tsconfig.tsbuildinfo`.
4. The §4 `.gitignore` additions (this review applies none; Batch 0 stages only the current working-copy `.gitignore` if approved as-is).
5. Accepting missing `bff/`/`tryton_integration/` manifests as interim (CI ad-hoc installs), or commissioning manifest creation as a future reviewed change; likewise a future `.env.example` set (with `!.env.example` negation) and possible CI alignment to `platform/requirements-lock.txt`.
6. Confirming the Tryton pin (CI `trytond==8.0.15`/`proteus==8.0.0` vs 8.2-oriented docs) and the ADR-003 status wording in `decisions/`.
7. Staging/committing anything at all, in any batch — this review recommends groupings only. **Phase 8 is not approved.**

## 8. Final safety statement

- This review was READ-ONLY inspection: `git status/diff/log/ls-files/check-ignore`, file reads, AST parsing, hashing and import/reference analysis only.
- **No repository changes were made except creating this review file:** `planning/implementation/GIT-STAGING-READINESS-REVIEW.md`.
- Specifically NOT done: no `git add`, `git commit`, `git reset`, `git clean`, or checkout; no delete/move/rename/overwrite of any existing file; no `.gitignore` modification; no application/test/CI/deploy/doc modification; no staging, deployment, AWS, database or infrastructure script execution; no secret/credential/DSN values printed.
- Post-review Git state should therefore be: 15 modified tracked, 0 staged, 408 untracked (407 baseline-at-review + this review file).
