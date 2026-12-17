# Erasyntech ERP — Dependency Architecture Implementation Specification

- Specification date (machine): 2026-12-10
- Status: **SPECIFICATION ONLY — read-only research and documentation. This document is not implementation authorization. Approved architecture decisions (D1–D10) are policy approvals only; implementation requires the separate explicit authorization in §12. Phase 8 is NOT authorized and is not started by this specification.**
- Inputs read in full: `planning/implementation/BFF-TRYTON-DEPENDENCY-PROJECT-OWNER-DECISION-RECORD.md` (all ten decisions APPROVED 2026-12-10; D4 as modified hash-verified variant), `planning/implementation/BFF-TRYTON-DEPENDENCY-READINESS-DESIGN.md` (§§1–11, Appendices A/B), `planning/implementation/GIT-REPOSITORY-INTEGRITY-CLASSIFICATION-REPORT.md`, `planning/implementation/GIT-STAGING-READINESS-REVIEW.md`, `planning/implementation/TRYTON-8.0-VERSION-AND-PACKAGE-LOCK.md`.
- Method: static inspection only — AST import analysis (refresh), package-metadata parsing (`.dist-info/METADATA`, `pyvenv.cfg`) of existing local venvs, lockfile encoding/hash inspection, test-fixture source reading. **No code executed, nothing installed/upgraded/removed, no tests run, no database/AWS/infrastructure touched, no secret values read or printed** (credential-bearing config files such as `trytond.conf`/`.admin_pass` were not opened; DSN/password handling is specified by env-var *names* and generation patterns only).

## 1. Executive summary

This specification converts the ten APPROVED dependency-architecture decisions into an implementation-ready plan for a *future, separately authorized* phase. No manifest, lockfile, CI, or source change is made by this document.

- **Target architecture:** three separately installable internal packages (`erasyntech-control` in `platform/`, `erasyntech-tryton-integration` in `tryton_integration/`, `erasyntech-bff` in `bff/`) built with setuptools from PEP 621 `pyproject.toml` files on Python 3.11; internal packages installed editable from the working tree in the order **platform → tryton_integration → bff**; all external dependencies resolved per-package into hash-carrying lockfiles that CI installs with hash verification; frontend keeps its independent pnpm frozen-lockfile workflow with Node 22/pnpm 11 pinned in-repo (D9).
- **Current state in one line:** only `platform/` has a manifest+lock (hash-less freeze lock, UTF-8 BOM); `bff/` and `tryton_integration/` have neither, run on `sys.path` inserts, and are provisioned in CI by one ad-hoc unpinned pip line plus silent test skips; the only Tryton lock in existence is a hash-less UTF-16 file inside git-ignored `tryton-dev/` (§3).
- **Implementation shape (§§5–10):** create two pyprojects (`bff/`, `tryton_integration/`) with the exact contents specified in §5; regenerate all three locks through a proven hash-generating procedure (§6, generator proof gate G0); rewrite CI into four Python tiers (platform / bff-unit / proteus / frontend-unchanged) with per-cluster pytest processes and a disposable in-runner Tryton fixture (§7); then clean up import paths (§9) only after the layered installs pass.
- **Hard gates:** nothing in §§5–9 may start until the §12 authorization checklist is signed (implementation authorization itself, generator proof, PG service-image pin, import-rename scope, D8 re-verification work package). D8 re-verification (§9.3) must complete before any 8.2.4-collected evidence is relied on for runtime claims; it does not block packaging for the 8.0.15 baseline.

## 2. Approved decision mapping (D1–D10)

Source of truth: `BFF-TRYTON-DEPENDENCY-PROJECT-OWNER-DECISION-RECORD.md` (verified at spec time: 10× `APPROVED — PROJECT OWNER APPROVED`, 0× OPEN). This specification implements *exactly* these records; where the design's recommendation differed from the approved text (D4), the approved text governs.

| ID | Approved decision (summary) | Where implemented in this spec |
|---|---|---|
| D1 | Setuptools (>=68) build backend; PEP 621 metadata in `pyproject.toml` for all packages | §5 (all three pyprojects) |
| D2 | Separately installable internal packages; order platform → tryton_integration → bff; canonical BFF import `erasyntech_bff`; Tryton `package-dir` mapping; internal-only | §5.2–5.4, §7 install steps, §9 import cleanup |
| D3 | Evidence floors + justified caps; exact versions in lockfiles; no invented/widened compatibility claims | §5 dependency tables, §8 matrix |
| D4 (**MODIFIED**) | Per-package fully-resolved locks **with hashes, hash verification required in CI**, generated from pyproject metadata, internals separate from lock entries, documented generation/update procedure — superseding the design's no-hashes v1 | §6 (entire) |
| D5 | Python 3.11 only supported/tested baseline; wider support deferred pending research+testing+approval | §5 `requires-python`, §7 (single-version CI), §8 |
| D6 | Uvicorn in optional `[server]` extra only, outside minimum runtime set | §5.3 |
| D7 | Separate CI tiers + isolated pytest processes; disposable in-runner Tryton environment; no silent-skip false greens; intentional skips reported | §7 |
| D8 | Preserve Tryton 8.0.15 + Python 3.11 baselines; re-evaluate 8.2.4 evidence before runtime use; never alter applied migrations/checksums; preserve historical research, record limitations | §5.4, §9.3, §10 risks |
| D9 | Node 22 + pnpm 11 pinned at project level, same locally/CI; `pnpm-lock.yaml` remains frontend source of truth; frontend separate from Python packaging | §7.5 (frontend tier; files in §9) |
| D10 | Internal-only distribution; no public PyPI; installable via documented repository/workspace workflow | §5.1, §6.4, §7 install model |

## 3. Current-state inventory (re-verified at spec time)

### 3.1 Package structure and manifests
| Area | Layout | Manifest/lock today | Import model today |
|---|---|---|---|
| `platform/` | `erasyntech_control/` package (modules + `sql/*.sql`), `tests/` (no `__init__.py` needed by pytest rootdir), `pyproject.toml`, `requirements-lock.txt` | pyproject ✅ (setuptools, `[dev]=pytest>=8`, package-data `sql/*.sql`); lock ✅ 17 pins — **UTF-8 BOM, zero `--hash=` entries**; README ✅ | Proper package; CI Job 1 editable-installs it. Package `__init__` imports all 5 newer modules (`admin`, `localization`, `provisioning`, `retention`, `secrets`) — staging coherence constraint retained from prior audits. |
| `bff/` | `erasyntech_bff/` package (`__init__` docstring-only; `app`, `security`, `mfa`, `control_plane_backend`, `tryton_adapter`), `tests/` 6 files (no `__init__`, no conftest) | **None** (no pyproject/requirements/lock/README/.env.example/pytest config) | Dual-name imports: tests/scripts use `bff.erasyntech_bff.*` (namespace pkg, no `bff/__init__.py`); runtime code inserts `platform/` (`app.py:25-28` etc.) and repo root (`tryton_adapter.py:95-98`) into `sys.path`; every BFF test self-inserts repo root + `platform/`. One cross-test import (`test_tb06…` → `bff.tests.…phase7_closure_security`) makes the test set atomic. |
| `tryton_integration/` | Package *is* the directory (`__init__.py` empty; `dependency_gate`, `queue_context`, `ir_queue_guard`), `tests/` 6 files | **None in repo.** Sole Tryton lock: `tryton-dev/requirements-tryton-8.0.lock.txt` — 51 lines, **UTF-16LE, git-ignored (`tryton-dev/`), zero hashes** | Tests insert repo root (phase3/4) or rely on cwd; runtime needs only `trytond` (`ir_queue_guard.py:18-19`); `dependency_gate` is stdlib + installed-distribution metadata (`:110`), enforcing series `8.0` (`:16,181`). |
| `frontend/` | Next.js app, `package.json`, `pnpm-lock.yaml`, `pnpm-workspace.yaml`, configs, `src/` (79 files), vitest harness | pnpm lock ✅ (source of truth per D9); Node/pnpm pins exist **only in CI YAML** (22 / 11) | `@/*` alias via tsconfig+vitest; `next-env.d.ts` generated (U-7 decided 2026-12-10: excluded from Git + `next typegen` before typecheck — §12 AUTH-8 E1; application pending AUTH-1). |
| repo root / CI | `.github/workflows/ci.yml` (untracked), no root pyproject/pytest config | Job 1 `pip install -e ./platform pytest` (unpinned pytest, lock ignored); Job 2 one ad-hoc line: `fastapi httpx uvicorn psycopg[binary] psycopg_pool boto3 pytest trytond==8.0.15 proteus==8.0.0` + single combined pytest; Job 3 frontend frozen-lockfile | No hashes anywhere; Job 2 Tryton tests silently skip in CI (guarded on git-ignored `tryton-dev/trytond.conf` + `.admin_pass`). |

### 3.2 Internal dependency graph (AST-verified; unchanged from design §3)
- `erasyntech_bff.app` → `erasyntech_control.errors`, `.resolution` (module level), `.mfa`/`.security`/`.tryton_adapter` (relative); `control_plane_backend` → `erasyntech_control` (package), `.resolution`, relative `.tryton_adapter`; `mfa` → `erasyntech_control.secrets.SecretStore` (after sys.path insert); `tryton_adapter` → (lazy, in `ensure_started`) `trytond.config/pool` + `tryton_integration.ir_queue_guard` (`:98`), and (lazy in `_tx`) `trytond.exceptions/modelstorage/transaction` (`:126-128`).
- `tryton_integration.ir_queue_guard` → `trytond.pool/transaction` + internal `queue_context`; `dependency_gate`/`queue_context` → stdlib only.
- Install order therefore forced: **platform → tryton_integration → bff** (D2). No circular edges.

### 3.3 Runtime/version evidence (read-only metadata inspection)
- Interpreter evidence: every local venv (`pyvenv.cfg`) is **Python 3.11.9** (`.venv`, `.venv-tryton`, `.venv-tryton-linux`, `platform/.venv-linux`) — consistent with D5 and the lock document. No other interpreter is evidenced anywhere.
- Installed distribution evidence (`.dist-info/METADATA`, deduplicated): trytond 8.0.15 (`Requires-Python>=3.10`), proteus 8.0.0 (`>=3.10`; trytond link extra-only `<8.1,>=8.0`), fastapi 0.165.1 (`>=3.11`; requires pydantic>=2.9.0, starlette>=1.6.0, anyio>=4.1.0), pydantic 2.14.4, starlette 1.10.0, httpx 0.29.0, uvicorn 0.55.0 (`>=3.11`), psycopg 3.3.9 + psycopg-binary 3.3.9 + psycopg-pool 3.3.3 (psycopg extras: `binary`, `pool`, `c`), boto3/botocore 1.44.18, pytest 9.2.0, tzdata 2026.6. Full rationale mapping in §8.
- Lock evidence: platform lock = 17 exact pins, **no hashes**, UTF-8 BOM; tryton-dev lock = 51 exact pins (incl. `trytond_*` 8.0.x module dists), **no hashes**, UTF-16LE. Neither lock is installable under D4's hash-verification requirement without regeneration (§6).
- Test-fixture evidence (source-read): Phase 3/4 pool fixture assumes pre-initialised DB `erp_dev_tryton_core` via `tryton-dev/trytond.conf` (`test_phase3_core_erp.py:29-30,83-96`); proteus tests bind via `proteus_config.set_trytond(database, config_file=TRYTON_CONF)` (oq018/q019, phase6 tenant DBs); phase6 `_init_tryton_db` generates per-DB conf/pass files and shells `trytond-admin --all` then `-u country currency party company --activate-dependencies`; Phase-2 verification report evidences the same commands against the core DB (initial 6 modules) and Phase-3 report evidences all 17 core modules activated. TB-02 mutates trytond global config to sqlite and restores it.

### 3.4 Missing / conflicting declarations (gap list)
1. `bff/`: no manifest of any kind; runtime deps (fastapi/pydantic/psycopg+pool/trytond-via-internal/platform) undeclared; test deps (pytest/boto3-stub/httpx-transitive/proteus-lazy) undeclared; uvicorn undeclared (scripts only).
2. `tryton_integration/`: no manifest; `trytond==8.0.15` runtime + proteus/pytest test deps undeclared; `trytond_*` module dists (required by proteus-tier tests at *runtime of Pool.init*, not by imports) exist only in the git-ignored lock.
3. `platform/`: manifest complete for its own deps, but lock is hash-less/BOM'd and CI ignores both lock and `[dev]` extra (installs unpinned pytest). `psycopg[binary]` (manifest) vs `psycopg[binary,pool]` (Tryton lock document + BFF need) — harmonise to `[binary,pool]>=3.1` in BFF/Tryton manifests; platform change only if D3/D4 implementation elects alignment (recorded in §9 as conditional, not assumed).
4. CI: seven unpinned names (Job 2); standalone `psycopg_pool` name instead of the `pool` extra; no hash verification; combined BFF+Tryton pytest process (global-state sharing); silent skips mask missing fixture; PG service `postgres:18` unpinned to 18.6-line evidence (§10 R-4).
5. Frontend (D9 scope): Node/pnpm majors pinned only in CI YAML; no `.nvmrc`/`packageManager`.

## 4. Proposed package architecture (overview)

- **Three editable internal packages, one external lock each.** PEP 621/setuptools (D1) ×3; distribution names `erasyntech-control` (exists), `erasyntech-tryton-integration`, `erasyntech-bff`; import names unchanged (`erasyntech_control`, `tryton_integration`, canonical `erasyntech_bff` per D2). No source moves; `tryton_integration/` stays the package directory via `package-dir` mapping (proof gate in §11 step 2 — fallback root-pyproject or src-layout requires fresh Owner approval, never silent).
- **Dependency direction (acyclic):** `bff` → (`erasyntech-control`, `erasyntech-tryton-integration`); `tryton_integration` → (`trytond==8.0.15` only); `platform` → externals only. Exactly one owner of each exact Tryton pin (`tryton_integration`); BFF reaches trytond transitively and must not redeclare it.
- **Extras idiom (platform precedent):** core `[project].dependencies` = runtime imports only; `[dev]` = test needs (pytest + test-only libs); BFF-only `[server]` = uvicorn (D6). No `[test]`/`[all]` invention.
- **Distribution (D10):** internal-only working-tree editables; pyprojects name internal distributions (`>=0.1.0`) for resolver ordering, but no index ever hosts them and locks contain externals only (§6).

## 5. Package-by-package pyproject specifications

Conventions for all three files: `[build-system] requires=["setuptools>=68"]`, `build-backend="setuptools.build_meta"`, `version="0.1.0"` (platform precedent), `requires-python=">=3.11"` (D5; supported/tested = 3.11 only), `[tool.pytest.ini_options] testpaths=["tests"]`, `addopts="-q"`. Floor/cap rationale per dependency is in §8; nothing below widens support beyond evidence (D3).

### 5.1 `platform/pyproject.toml` — MODIFY ONLY IF §9 P-1 is elected (default: unchanged)
- Current content stands (boto3>=1.34, psycopg[binary]>=3.1, tzdata; dev pytest>=8; package-data `sql/*.sql`). The implementation must **not** assume a change: harmonising `psycopg[binary]`→`psycopg[binary,pool]` is recorded as conditional file P-1b in §9, decided by whether the regenerated platform lock/CI tier needs the pool extra independently of BFF/Tryton tiers (platform runtime code imports no `psycopg_pool` today — AST evidence — so default is *no change*).

### 5.2 `tryton_integration/pyproject.toml` — CREATE (future phase)
```toml
[build-system]
requires = ["setuptools>=68"]
build-backend = "setuptools.build_meta"

[project]
name = "erasyntech-tryton-integration"
version = "0.1.0"
description = "Erasyntech Tryton 8.0 integration guards (ir.queue context, dependency gate)"
requires-python = ">=3.11"
dependencies = [
    "trytond==8.0.15",
]

[project.optional-dependencies]
dev = [
    "pytest>=8",
    "proteus==8.0.0",
    "psycopg[binary,pool]>=3.1",
]

[tool.setuptools.package-dir]
tryton_integration = "."

[tool.setuptools.packages.find]
where = ["."]
include = ["tryton_integration*"]

[tool.pytest.ini_options]
testpaths = ["tests"]
pythonpath = [".."]
addopts = "-q"
```
- Notes: `proteus==8.0.0` plain (not `proteus[trytond]` — single owner of the trytond pin, design §5.1). `trytond_*` module distributions are **not** runtime deps; they enter only via the lock-generation input in §6.3. `pythonpath=[".."]` preserves current test imports during transition; after editable install is proven it becomes redundant-but-harmless (removal is cleanup §9, not a gate).

### 5.3 `bff/pyproject.toml` — CREATE (future phase)
```toml
[build-system]
requires = ["setuptools>=68"]
build-backend = "setuptools.build_meta"

[project]
name = "erasyntech-bff"
version = "0.1.0"
description = "Erasyntech ERP Backend-for-Frontend (FastAPI BFF)"
requires-python = ">=3.11"
dependencies = [
    "fastapi>=0.165.1,<1.0",
    "pydantic>=2.9.0,<3",
    "psycopg[binary,pool]>=3.1",
    "erasyntech-control>=0.1.0",
    "erasyntech-tryton-integration>=0.1.0",
]

[project.optional-dependencies]
dev = [
    "pytest>=8",
    "boto3>=1.34",
    "httpx>=0.23.0,<1.0",
    "proteus==8.0.0",
]
server = ["uvicorn>=0.55.0"]

[tool.setuptools.packages.find]
where = ["."]
include = ["erasyntech_bff*"]

[tool.pytest.ini_options]
testpaths = ["tests"]
pythonpath = ["..", "../platform"]
addopts = "-q"
```
- Notes: direct-imports-declared-directly rule (fastapi `app.py:20-22`, pydantic `:23`, psycopg/pool `control_plane_backend.py:9-11`); lazy trytond imports (`tryton_adapter.py:92-159`) still make trytond a runtime requirement, satisfied transitively via `erasyntech-tryton-integration` — do not add a second direct `trytond` pin. `boto3` dev-only (runtime owner is platform). `httpx` dev-only (Starlette TestClient need; scripts' direct use is tooling, §9). Canonical import `erasyntech_bff` (D2): implementation updates tests/scripts imports and may then drop `pythonpath` entries for `../platform` (keep `".."` only while `bff.tests.*` cross-import lives — §9).

## 6. Lockfile and hash-verification design (D4 as MODIFIED — hashes mandatory)

### 6.1 Ownership and contents
- One lock per package directory, externals only: `platform/requirements-lock.txt` (regenerate), `bff/requirements-lock.txt` (create), `tryton_integration/requirements-lock.txt` (create). Frontend `pnpm-lock.yaml` is outside this system (D9, §7.5).
- Each lock fully resolves that package's `[dev]` environment (runtime + dev transitive closure) on **Python 3.11 / Linux** (canonical generation platform, §6.2), every entry pinned `name==version` **with `--hash=sha256:…` for every distribution file**, UTF-8 without BOM, LF endings. Internal editable packages never appear as lock entries (installed explicitly per §7 order).
- `tryton_integration` lock additionally resolves the Tryton *test-environment* module distributions (§6.3) — the only lock with non-pyproject inputs, by design.

### 6.2 Generation procedure (proof-gated; exact tool chosen at gate G0)
- **Gate G0 (before any lock is accepted):** in a scratch Linux Python 3.11 environment, prove the chosen generator can (a) read PEP 621 `[project]` + `[dev]` from each pyproject, (b) emit complete hashes usable by `pip install --require-hashes` on ubuntu-latest for *all* packages incl. binary wheels (psycopg-binary, lxml/relatorio deps via trytond), (c) exclude editable internal lines. Candidate order: (1) pip-tools `pip-compile --generate-hashes` (pip-native, CI stays pip-only per D1-A); (2) `uv pip compile --generate-hashes` used **as generation tool only** (uv is not the build backend and not a runtime/CI dependency — adoption requires recording the exception in the G0 outcome). The proven command lines are then transcribed verbatim into each package README (§9) — this spec deliberately does not assert unverified CLI behaviour.
- **Canonical generation environment:** Linux, Python 3.11.x (matching the only evidenced interpreter, §3.3), fresh venv, no inherited site-packages. Rationale: CI installs on ubuntu-latest; hashes generated/resolved on Windows risk missing Linux wheel hashes (and vice versa) — cross-platform hash completeness is an acceptance test (§11 A-L3), not an assumption. If G0 proves the generator emits universal (all-platform) hashes, generation may additionally run on Windows dev hosts; until proven, Linux generation (container or CI `lockfile` job) is the rule.
- **Per-package generation inputs:** `platform` ← its pyproject `[dev]`; `bff` ← its pyproject `[dev]` (the `[server]` extra is *not* in the default lock — serving environments regenerate/include explicitly per D6 note in README, never silently); `tryton_integration` ← its pyproject `[dev]` **plus** §6.3 input file. Outputs overwrite the three lock paths above; generation is always from-scratch resolution (no hand edits, no `--upgrade` surprises without diff review).
- **Seed discipline (tryton):** the git-ignored UTF-16 `tryton-dev/requirements-tryton-8.0.lock.txt` (51 pins, zero hashes) is a *seed for values*, never copied as a lock: its `trytond_*` module pins become the checked-in generation input (§6.3), and the regenerated hashed lock must reproduce-or-explain every seeded pin in diff review.

### 6.3 Tryton test-environment inputs (future checked-in file)
- Create `tryton_integration/requirements-test.in` (generation input, not a manifest): exact pins for the module distributions the proteus tier's `Pool.init()` needs, seeded from the tryton-dev lock / lock-document §2 — `trytond==8.0.15`, `proteus==8.0.0`, and `trytond_account==8.0.6`, `trytond_account_asset==8.0.0`, `trytond_account_invoice==8.0.2`, `trytond_account_invoice_stock==8.0.0`, `trytond_account_payment==8.0.2`, `trytond_account_product==8.0.1`, `trytond_account_stock_anglo_saxon==8.0.0`, `trytond_account_stock_continental==8.0.0`, `trytond_attendance==8.0.0`, `trytond_bank==8.0.0`, `trytond_company==8.0.1`, `trytond_company_work_time==8.0.0`, `trytond_country==8.0.0`, `trytond_currency==8.0.0`, `trytond_party==8.0.5`, `trytond_product==8.0.2`, `trytond_production==8.0.4`, `trytond_production_routing==8.0.0`, `trytond_production_work==8.0.0`, `trytond_production_work_timesheet==8.0.1`, `trytond_project==8.0.4`, `trytond_purchase==8.0.3`, `trytond_sale==8.0.5`, `trytond_stock==8.0.6`, `trytond_stock_lot==8.0.3`, `trytond_timesheet==8.0.0`, `trytond_user_role==8.0.3` (final list verified against the seeded lock at generation time; additions/removals require diff justification). Consumer note: constraints alone would not pull these in — the file is a *requirements* input to the compiler, not a constraints file.
- BFF's proteus-bound tests reuse this same environment (§7 proteus tier installs the tryton lock) rather than duplicating module pins into the BFF lock; the BFF unit-tier lock therefore contains proteus (lazy import) but no `trytond_*` modules — accepted because unit-tier tests must not initialise Tryton pools (acceptance A-T2 checks this).

### 6.4 Update, review, and CI contract
- **Update rule:** any pyproject dependency edit (or §6.3 input edit) lands in the same change as its regenerated lock; lock diffs are reviewed like code (pin additions/removals/version moves justified in the change description); hand-edited pins are forbidden (CI check A-L5 detects hash/format drift by regenerating in check mode where the G0-proven tool supports it — otherwise diff review + install trial). Security updates = deliberate regeneration + full tier trial, never silent float.
- **CI contract (every Python job):** `pip install --require-hashes -r <package-lock>` first (fail fast on missing lock, hash mismatch, or platform-missing hashes), *then* editable internal installs in D2 order (`-e` lines are never in locks). No unpinned fallback name may remain in CI. Cache keys include the lockfile hash per job.
- **Secrets:** locks/pyprojects contain names/versions/hashes only — no credentialed index URLs. Any future private index (D10-B, not approved) is environment-injected and would require its own design; hash verification under D4 currently assumes the public index is the source, with hashes as the integrity anchor.
- **Combined-environment check:** proteus tier installs tryton lock + bff `[dev]`-resolved env together (§7.3); §11 A-L4 requires a single `pip install --require-hashes` resolution of both locks + editables with zero version overrides — if the two locks pin the same transitive package differently, generation (not CI) must align them by regenerating in the same environment/session and recording the constraint that caused alignment.

## 7. CI/test architecture (D7 + D9)

### 7.1 Tier topology (target)
| Tier/job | Python | Install (in order) | Test invocation(s) | PG/Tryton fixture |
|---|---|---|---|---|
| 1 `platform` | 3.11 | platform lock (hashes) → `-e ./platform` | `python -m pytest platform/tests` (single process, as today) | PG service; disposable DBs per existing conftest pattern |
| 2 `bff-unit` | 3.11 | bff lock (hashes) → `-e ./platform -e ./tryton_integration -e ./bff[dev]` | `python -m pytest bff/tests` **minus** Tryton-bound files (deselected by explicit node-id list recorded in the workflow, reported in job summary) | none required; must pass with no Tryton fixture present |
| 3 `proteus` | 3.11 | tryton lock (hashes) **and** bff lock (hashes, single resolution per §6.4) → editables as tier 2 | **One pytest process per cluster** (§7.3), sequentially | §7.4 disposable fixture, provisioned before any test in the tier |
| 4 `frontend` | Node 22 / pnpm 11 | `pnpm install --frozen-lockfile` (unchanged) | typecheck, lint, test, build (unchanged) | n/a |

Job 2 (current combined bff+tryton job with ad-hoc installs) is retired by this topology. Tiers 1–3 are separate jobs (parallel-safe, cache-keyed per lock); tier 3 is one job with sequential per-cluster steps so fixture provisioning happens once.

### 7.2 Platform tier notes
- Keeps today's shape (PG service, real-DB conftest, skip-if-no-DSN behaviour for *local* runs) but installs hashed lock + editable instead of `-e` + unpinned pytest. Local-dev skip behaviour is unchanged (conftest-owned); CI always sets the test DSN env (name only here) so skips cannot occur silently in CI — job summary must surface the conftest skip count (A-T5).

### 7.3 Proteus tier: process isolation (normative)
- One `python -m pytest <cluster>` process per cluster, in this order: `tryton_integration/tests/test_tb02_ir_queue_integration.py` + `test_tb02_queue_context.py` (pair, sqlite-config based) → `test_phase3_core_erp.py` (module-scoped pool fixture) → `test_phase4_operations.py` → `test_oq018_localization_and_currency.py` → `test_oq019_tryton_bd_tax.py` → BFF Tryton-bound files individually: `bff/tests/test_bff_security_and_tryton.py`, `test_oq013_totp_mfa.py`, `test_phase6_multitenant_platform.py`, `test_phase7_security_and_reliability.py`. Rationale (evidence): proteus `set_trytond`, `trytond.config.update_etc`/`.set`, `Pool.start()` and the adapter's once-per-process `ensure_started` are process-global; clusters bind different databases (core DB vs per-tenant DBs vs sqlite) — design §2.2/§6.
- BFF files with no Tryton fixture need (`test_phase7_closure_security.py`, `test_tb06_multiworker_shared_state.py`) run in tier 2. The tier-2 deselection list is exactly the four Tryton-bound BFF files above; tier 2 job summary prints deselected node-ids so coverage union (tier2 ∪ tier3) is auditable (A-T2).
- A failing cluster fails the job immediately (no continue-on-error); later clusters do not run against half-provisioned state.

### 7.4 Disposable Tryton fixture (CI-only, normative steps)
Provisioned once per proteus-tier job, in the runner workspace, before any tier-3 pytest process. Values are generated in-runner (secrets via CI secret mechanisms / ephemeral generation); **nothing credential-bearing is committed** — the only committed artifact is the placeholder template (F-07 in §9).
1. **PostgreSQL service** attached (existing pattern); record service version in job log (§10 R-4: today floating `postgres:18`; **AUTH-3 approved pin `postgres:18.6@sha256:<verified-digest>` applies at implementation — §12**).
2. **Render `tryton-dev/trytond.conf`** at the exact path tests hardcode (`REPO_ROOT/tryton-dev/trytond.conf`) from committed template `tryton_integration/trytond.conf.template`, substituting runner-local host/port/role/passfile-path/data-path (structure follows the test-generated conf pattern in `test_phase6…:100-107`: `[database] uri=…`, `path=…`, `[session] super_pwd=`). `tryton-dev/` is already git-ignored, so the rendered file can never be committed accidentally.
3. **Admin-pass file** `tryton-dev/.admin_pass` written with a runner-generated password; exported to `trytond-admin` invocations via `TRYTONPASSFILE` env (pattern `test_phase6…:112`). Tests reading `ADMIN_PASS_FILE` then work unmodified.
4. **Core DB:** create disposable `erp_dev_tryton_core`; initialise exactly as the evidenced local procedure: `trytond-admin -c <conf> -d erp_dev_tryton_core --all --email admin@erasyntech.test` then `-u country currency party company --activate-dependencies`, and additionally activate the Phase 3/4 module sets — the provisioning step imports `PHASE3_CORE_MODULES`/`PHASE4_OPERATIONS_MODULES` from `tryton_integration.dependency_gate` (single source of truth, no duplicated lists) and passes them to `-u … --activate-dependencies` in gate-resolved order.
5. **Tenant DBs:** none pre-created — phase6 tests provision their own via `TenantProvisioningService` + `_init_tryton_db` (subprocess `trytond-admin` from the tier venv; Linux binary name handled by the test). CI must guarantee `trytond-admin` is on PATH (venv bin) — acceptance A-T4.
6. **Failure semantics:** any provisioning step failing exits the job non-zero *before* pytest (fail, never skip). Post-run, tests' own guards (`TRYTON_CONF.exists()`, PG connect) must therefore never trigger; tier job asserts skipped==0 in the proteus tier via JUnit XML parse (allowlist only for pre-existing, explicitly-reported intentional skips documented in the workflow — none are sanctioned by this spec initially) (A-T3).
7. **Teardown:** runner disposal is the teardown (ephemeral VM/container + service). No shared state touches any non-disposable database; default test DB names are created fresh each run.

### 7.5 Frontend tier (D9)
- Unchanged workflow shape (pnpm frozen-lockfile is the source of truth — D9). Implementation adds in-repo pins (§9 F-11/F-12: `frontend/.nvmrc`, `packageManager` in `frontend/package.json`) and aligns Job 4 to them (setup-node from `.nvmrc` / pnpm setup honouring `packageManager`), with the majors (Node 22 / pnpm 11) asserted equal between local pin files and CI. Recording D9 approval changed none of this yet — it is implementation work (§9), deliberately separate from Python tiers.

## 8. Compatibility evidence matrix and unresolved risks

### 8.1 Dependency matrix (approved declarations ← evidence)
| Package | Declaration (where) | Evidence anchor (no invention) | Tier(s) consuming |
|---|---|---|---|
| Python 3.11 | `requires-python>=3.11` (all) | platform manifest; CI 3.11; lock-doc 3.11.9; all venvs 3.11.9; fastapi/uvicorn floors ≥3.11 | all |
| trytond 8.0.15 | `==8.0.15` (tryton runtime) | baseline doc; CI pin; installed metadata ≥3.10 + own dep tree | proteus (+BFF via internal) |
| proteus 8.0.0 | `==8.0.0` (dev extras) | baseline; CI; installed metadata (trytond extra `<8.1,>=8.0` not used — direct pin owns it) | proteus, bff-unit (lazy import present) |
| fastapi | `>=0.165.1,<1.0` (bff runtime) | installed 0.165.1; imports app.py:20-22 | bff tiers |
| pydantic | `>=2.9.0,<3` (bff runtime) | FastAPI metadata floor 2.9.0; installed 2.14.4; v2 usage app.py:91-97 | bff tiers |
| psycopg[binary,pool] | `>=3.1` (bff runtime, tryton dev; platform conditional §5.1) | platform floor; lock-doc baseline row; installed 3.3.9/3.3.3; Phase-2 report evidences `psycopg_pool` requirement for trytond-admin PG backend (`psycopg[pool]>=3.1` installed then) | all Python tiers |
| pytest | `>=8` (dev) | platform dev precedent; installed/lock 9.2.0 | all test tiers |
| boto3 | `>=1.34` (platform runtime; bff dev) | platform manifest; installed 1.44.18; stub use test_oq013:364 | platform, bff tiers |
| httpx | `>=0.23.0,<1.0` (bff dev) | FastAPI metadata (standard extra); installed 0.29.0; TestClient need | bff tiers |
| uvicorn | `>=0.55.0` ([server] only) | installed 0.55.0; scripts-only imports | serving/benchmarks (not CI test tiers unless §9 elects) |
| tzdata | platform only (unchanged, unpinned there) | platform manifest; installed 2026.6 | platform (+transitive win32 via psycopg) |
| trytond_* modules | exact pins in tryton **lock input** (§6.3), not pyproject runtime | tryton-dev lock (51) + lock-doc §2 | proteus tier |

### 8.2 Unresolved risks / open technical questions (for §12 checklist)
- **U-1 Hash completeness across platforms (D4):** whether G0's generator emits hashes for every wheel CI (Linux) needs when generated in the canonical Linux env — and whether Windows-dev installs from the same lock verify. Proof gate, not assumption (§6.2, A-L3).
- **U-2 Combined-lock compatibility:** bff lock vs tryton lock pinning shared transitives (psycopg, pytest, boto3-lineage) identically when installed together in the proteus tier (§6.4, A-L4).
- **U-3 `package-dir` discovery:** setuptools mapping for `tryton_integration` proving editable install + `tests/` exclusion (§5.2). Fallbacks need fresh approval.
- **U-4 Import-rename completeness:** exhaustive `bff.erasyntech_bff` → `erasyntech_bff` switch incl. scripts/dead references (grep is the acceptance, design R3).
- **U-5 PG service version:** CI `postgres:18` (floating major) vs local 18.6 evidence — **AUTH-3 recorded APPROVED 2026-12-10: Option A `postgres:18.6@sha256:<verified-digest>`** (digest captured at implementation; §12).
- **U-6 8.2→8.0 evidence transfer (D8):** module existence/`depends`/compatibility claims re-verification scope (§9.3) — packaging for 8.0.15 is unaffected; runtime/activation claims are gated on it.
- **U-7 `next-env.d.ts`** (frontend): **decided 2026-12-10 (U-7 Option B / AUTH-8 E1): excluded from Git; `next typegen` before pre-build typecheck**, with clean-checkout trial at implementation (§12).
- **U-8 `trytond[postgresql]` extra:** deliberately not adopted (would raise psycopg floor to ≥3.2 per trytond metadata); proteus-tier DB access uses Erasyntech's own `psycopg[binary,pool]` — Phase-2 report evidences the pool module being required by trytond-admin regardless, hence pool extra is in dev deps (§5.2). Revisit only with evidence.

## 9. File-by-file implementation plan (future phase; nothing here is authorized by this spec)

Legend: **C**reate / **M**odify / **R**egenerate / **—** explicitly untouched. Each row cites the governing decision(s).

| # | File | Action | Change | Decisions |
|---|---|---|---|---|
| F-01 | `bff/pyproject.toml` | C | Exact content §5.3 (setuptools, dev+server extras, pytest pythonpath) | D1 D2 D3 D5 D6 |
| F-02 | `tryton_integration/pyproject.toml` | C | Exact content §5.2 (package-dir mapping) | D1 D2 D3 D5 |
| F-03 | `platform/pyproject.toml` | — (default) / M conditional (P-1b) | Only if Owner directs psycopg `[binary]`→`[binary,pool]` alignment at implementation; otherwise untouched | D3 |
| F-04 | `bff/requirements-lock.txt` | C (generated §6) | Hashed lock of bff `[dev]` externals, Linux/py3.11 | D4 |
| F-05 | `tryton_integration/requirements-lock.txt` | C (generated §6) | Hashed lock of tryton `[dev]` + §6.3 module inputs | D4 |
| F-06 | `tryton_integration/requirements-test.in` | C | Exact module-dist pins seeded from tryton-dev lock (§6.3 list, verified at generation) | D4 D8 |
| F-07 | `tryton_integration/trytond.conf.template` | C | Placeholder template for §7.4 step 2 (no secret values) | D7 |
| F-08 | `platform/requirements-lock.txt` | R | Regenerate hashed from platform pyproject `[dev]`; BOM removed; pin-level diff vs freeze lock reviewed (expected: same pins ± resolver moves, each explained) | D4 |
| F-09 | `.github/workflows/ci.yml` | M | §§7.1–7.4: lock+hash installs, split tiers, per-cluster processes, fixture provisioning, skip assertions, per-lock caches; frontend job per F-11/F-12 alignment | D4 D7 D9 |
| F-10 | `bff/erasyntech_bff/app.py`, `control_plane_backend.py`, `mfa.py` | M | Remove `platform/` sys.path inserts (editable platform makes them redundant); canonical-import tidy | D2 |
| F-11 | `frontend/.nvmrc` | C | Node 22 pin (D9) | D9 |
| F-12 | `frontend/package.json` | M | `packageManager` pnpm-11 field only (lockfile untouched) | D9 |
| F-13 | `bff/erasyntech_bff/tryton_adapter.py` | M | Remove repo-root sys.path insert (lines ~95-98) after editable tryton_integration proven | D2 |
| F-14 | `bff/tests/test_bff_security_and_tryton.py`, `test_oq013_totp_mfa.py`, `test_phase6_multitenant_platform.py`, `test_phase7_closure_security.py`, `test_phase7_security_and_reliability.py`, `test_tb06_multiworker_shared_state.py` | M | Canonical `erasyntech_bff.*` imports; drop per-file sys.path inserts (pytest `pythonpath` covers transition); no assertion changes | D2 D7 |
| F-15 | `tryton_integration/tests/test_phase3_core_erp.py`, `test_phase4_operations.py` | M | Drop repo-root sys.path inserts after editable proof; fixture/skip logic otherwise unchanged (skip reporting handled by CI tier assertions, §7.4.6) | D2 D7 |
| F-16 | `tryton_integration/tests/test_oq018_localization_and_currency.py`, `test_oq019_tryton_bd_tax.py`, `test_tb02_ir_queue_integration.py`, `test_tb02_queue_context.py` | M only if import/path proof requires | Default untouched (imports already canonical `tryton_integration.*`) | D2 |
| F-17 | `scripts/tb06_multiworker_benchmark.py`, `scripts/phase7_load_benchmark.py`, `scripts/oq017_pitr_drill.py` | M | Canonical import names (`erasyntech_bff.*`/`erasyntech_control.*`), drop manual sys.path seeding where editable installs supersede it; uvicorn via `[server]` env note | D2 D6 |
| F-18 | `bff/README.md`, `tryton_integration/README.md` | C | Install order, lock generation commands (G0-proven), serve command (`[server]`), supported Python 3.11 statement, env-var *names* only | D1 D4 D5 D6 D10 |
| F-19 | `bff/.env.example` | C | Env-var names + placeholders only (BFF/platform/tryton names inventoried in design); requires `!.env.example` negation per AUTH-8 E3 (APPROVED 2026-12-10, paired with first safe template, placeholders only — §12) | D10 |
| F-20 | `planning/implementation/TRYTON-8.0-VERSION-AND-PACKAGE-LOCK.md` | M (annotation only) | Reference new hashed locks + D8 applicability note pointer; historical content preserved | D4 D8 |
| F-21 | New D8 re-verification note (path chosen at authorization, e.g. `planning/implementation/TRYTON-82-EVIDENCE-80-REVERIFICATION.md`) | C | §9.3 work package output | D8 |
| — | `platform/erasyntech_control/sql/*.sql` (all applied migrations incl. `002…:8` comment) | **DO NOT MODIFY** | Checksum-immutable (S7/D8) | D8 |
| — | `frontend/pnpm-lock.yaml`, `frontend/package.json` deps/scripts | **DO NOT MODIFY** beyond F-12 field | D9 source-of-truth preservation | D9 |
| — | 8.2 research/planning documents (App. A of design) | **DO NOT REWRITE** | Annotate via F-20/F-21 only | D8 |

### 9.3 D8 re-verification work package (scoped; output = F-21)
Compare, against a 8.0.15-provisioned environment (the §7.4 fixture): (1) module existence for Phase3-core + Phase4-operations lists (`dependency_gate` constants); (2) `tryton.cfg` `depends`/`extras_depend` per EVD row in `TRYTON-DEPENDS-EVIDENCE-LOG.md` vs installed 8.0.15 distributions (script-assisted diff using the same extraction approach as `scripts/extract_tryton_deps.py` — J-classified, inclusion needs its own approval, §12); (3) `sql/002` registry seed scope vs installed module set (documentation note only); (4) Python/PG/psycopg matrix claims in `DATABASE-VERSION-COMPATIBILITY-ANALYSIS.md` marked unverified — disposition each as confirmed-8.0.15 / refuted / still-unverified. Output: per-claim table with 8.0.15 verdicts; no research-file edits, no migration edits.

## 10. Migration, compatibility and rollback risks

- **M-1 Import-name migration (D2):** `bff.erasyntech_bff.*` → `erasyntech_bff.*` across F-10/F-14/F-17; risk of missed references (dynamic imports, string entrypoints in scripts/docs). Mitigation: grep-acceptance A-P2; keep cross-test import working via pytest `pythonpath` during transition; single-commit rename for clean revert.
- **M-2 Lock regeneration drift (D4):** regenerating platform's freeze lock hashed may move pins (resolver differences). Mitigation: diff review gate A-L2; platform tier trial before BFF/Tryton lock acceptance; freeze lock remains in git history for rollback.
- **M-3 psycopg pool/binary wheels:** hashed locks must contain hashes for the CI platform's wheels; generation on Linux (§6.2) is the control. Windows-dev hash completeness is tested (A-L3), not assumed — if it fails, generation stays Linux-only by documented rule.
- **M-4 `package-dir` discovery (tryton_integration):** proof-gated (U-3); fallback paths require fresh approval and may reorder §9 steps 2–3.
- **M-5 CI topology cutover (D7):** split jobs change cache keys and required-check names (branch protection may reference old job names — Owner/CI-admincoordination item in §12); rollback = restore prior `ci.yml` from git history (single file) while locks/pyprojects remain harmlessly in-tree.
- **M-6 Test-fixture fidelity (§7.4):** template-rendered conf must match test expectations (paths, DB name, admin-pass path, `trytond-admin` invocation shape evidenced in phase6 helper); drift = tier fails loud at provisioning (by design), never silent skip.
- **M-7 `next-env.d.ts` (U-7, decided):** excluded from Git per U-7 Option B / AUTH-8 E1; clean-checkout `typecheck` (precedes `build` in CI) must be trial-proven with `next typegen` inserted before it. No Python-tier impact.
- **Rollback plan (per unit, in dependency order):** (1) CI: revert F-09 commit → previous combined job restored (ad-hoc installs return — accepted temporary risk, logged). (2) Locks: revert F-04/F-05/F-08 commits → prior lock state (platform freeze lock; bff/tryton locks removed) — pyprojects may remain (harmless metadata) or revert with them. (3) Manifests: revert F-01/F-02 (+F-03 if taken) → pre-implementation tree; editable installs no longer referenced by reverted CI. (4) Import rename: revert the single rename commit (F-10/F-13/F-14/F-17) as one unit — never partial. (5) Fixture: F-07 template is additive; removal with tier revert. **No database/schema rollback exists or is needed:** this architecture changes no migrations, no SQL, no tenant data; disposable CI databases are discarded with runners. Git history is the rollback mechanism for every unit — no destructive git operations are part of the plan.

## 11. Acceptance criteria (implementation phase exit gates)

All criteria are checkable from a clean clone + CI logs; “pass” requires evidence artefacts (lock diffs, junit summaries), not assertions.

**Packages/installs**
- A-P1 `pip install -e ./platform -e ./tryton_integration -e ./bff[dev]` succeeds in D2 order in a fresh Linux py3.11 venv **without** any `sys.path` manipulation or PYTHONPATH; `import erasyntech_bff.app, tryton_integration.ir_queue_guard, erasyntech_control` succeeds (docker/CI evidence).
- A-P2 Grep for `bff.erasyntech_bff` and for `sys.path.insert` under `bff/` returns no surviving runtime/test references (scripts/docs historical mentions allowlisted explicitly).
- A-P3 `tryton_integration` editable install exposes exactly the `tryton_integration` package (tests subpackage not shipped) — U-3 proof recorded.
**Locks/hashes (D4)**
- A-L1 All three locks exist, are UTF-8-no-BOM, every external entry carries `--hash=`; `pip install --require-hashes -r <lock>` succeeds standalone per package.
- A-L2 Platform lock pin-diff vs prior freeze lock reviewed item-by-item; every move explained in the change description.
- A-L3 Hash completeness: proteus-tier combined install (A-L4) verifies hashes for Linux wheels of psycopg-binary/lxml-class packages; Windows-dev install behaviour recorded (pass or documented Linux-only generation rule).
- A-L4 Single-resolution install of tryton lock + bff lock + editables succeeds with `--require-hashes` and zero version overrides/reinstall churn in the pip log.
- A-L5 Lock regeneration (check mode or documented re-run in scratch env) reproduces committed locks byte-for-byte (modulo generator header/date lines if any, documented at G0).
**Tests/CI (D7)**
- A-T1 Tier 1 platform: green with hashed lock; job summary shows 0 unexpected skips.
- A-T2 Tier 2 bff-unit: green with **no** Tryton fixture present; summary lists the four deselected Tryton-bound files; union with tier 3 covers all 6 BFF + 6 tryton_integration test files exactly once (tb02 pair counted in tier 3).
- A-T3 Tier 3 proteus: fixture provisioning steps all executed (logs show conf render, DB create, trytond-admin activation of gate-listed modules); JUnit aggregates show **skipped=0** (no allowlisted skips initially) and every cluster ran as its own process (step logs).
- A-T4 `trytond-admin` resolvable from tier venv PATH on Linux; phase6 tenant-provisioning tests exercise it successfully in tier 3.
- A-T5 No CI step installs any bare unpinned distribution name (workflow grep audit); cache keys derive from lock contents.
**Frontend (D9) / governance**
- A-F1 Clean checkout: Node/pnpm majors from `.nvmrc`/`packageManager` equal CI's (22/11); `pnpm install --frozen-lockfile` + audit/typecheck/lint/test/build green; `pnpm-lock.yaml` byte-identical before/after (source of truth preserved).
- A-G1 `git diff` of the implementation phase touches only §9-listed files; applied SQL migrations untouched (checksum ledger intact — platform migration tests green is the evidence).
- A-G2 D8 note (F-21) exists with per-claim 8.0.15 verdicts for the scoped EVD/module/compat claims; 8.2 research files show no diff.

## 12. Explicit authorization checklist (all items required before implementation starts)

This specification does not satisfy any item. Each needs an explicit, recorded Project Owner (or delegated) sign-off; “approved architecture” (D1–D10) alone is **not** implementation authorization.

- [ ] **AUTH-1 Implementation authorization:** explicit go-ahead to create/modify the §9 files (or a scoped subset, recorded), including commit/staging authority and target branch/PR shape.
- [ ] **AUTH-2 Generator proof (G0) outcome accepted:** tool + exact commands + generation environment (Linux py3.11) recorded; cross-platform hash posture (A-L3) understood.
- [x] **AUTH-3 PG service image pin — RECORDED APPROVED 2026-12-10 (Option A):** both CI jobs pinned to `postgres:18.6@sha256:<verified-digest>`; digest re-verified/captured at implementation time (never invented/reused unverified); floating `postgres:18` rejected; monthly + security-incident digest review procedures established. Application (CI edit) still requires AUTH-1 — approval is not implementation authorization. (Evidence/policy: AUTH-3/AUTH-8 brief §1.)
- [ ] **AUTH-4 Import-rename scope confirmed:** canonical `erasyntech_bff` switch incl. scripts (F-14/F-17) approved as one revertible unit, or D2 fallback (namespace retention) freshly decided.
- [ ] **AUTH-5 `package-dir` fallback pre-approved or proof-first accepted:** if proof fails, agreed fallback (root pyproject vs src-layout move) — no silent source moves.
- [ ] **AUTH-6 D8 re-verification work package authorized:** scope (§9.3), incl. whether `scripts/extract_tryton_deps.py` (J-classified) may be used/staged for the comparison, and F-21 output path.
- [ ] **AUTH-7 Frontend pin files:** `.nvmrc` + `packageManager` (F-11/F-12) implementation and CI required-check renames (M-5) coordinated with branch protection owner remain open; the `next-env.d.ts` component is **decided** (U-7 Option B, 2026-12-10: exclude from Git + typegen before typecheck — see AUTH-8 E1).
- [x] **AUTH-8 `.gitignore` adjuncts — RECORDED APPROVED 2026-12-10:** E1 preserve U-7 Option B (ignore generated `frontend/next-env.d.ts`; `next typegen` before pre-build typecheck); E2 ignore `*.tsbuildinfo`; E3 add `!.env.example` when the first safe `.env.example` template is created (placeholders only, never secrets); E4 no additional Tryton template exception (existing approved ignore behavior preserved). Applications (any `.gitignore` edit) still require AUTH-1. (Evidence/policy: AUTH-3/AUTH-8 brief §2.)
- [ ] **AUTH-9 Phase 8 explicitly excluded:** implementation phase charter states Phase 8 is not authorized, not started, and not a dependency of this work.

## Appendix — Method, evidence index, and safety statement

- Evidence re-verified for this spec (read-only): decision record (10× APPROVED, 0 OPEN at spec time; D4 modified variant present), design doc §§1–11/App.A–B, classification + staging-readiness reports, platform pyproject (unchanged content) + lock (BOM, 0 hashes), tryton-dev lock (UTF-16LE, 51 pins, 0 hashes, git-ignored), CI workflow (jobs/install lines), AST imports for `bff`/`tryton_integration`/`platform` runtime+tests, dist-info metadata + `pyvenv.cfg` (all py3.11.9) across four local venvs, and test-fixture sources (`test_phase3_core_erp.py:83-96`, `test_phase6…:86-157`, phase2/3 implementation reports' trytond-admin commands). No project code was executed.
- Baseline Git state at spec drafting: 15 modified tracked, 410 untracked, 0 staged, HEAD `56ca9f4` (post-creation counts reported to the requester; the only new file is this specification).
- **Safety:** read-only research and documentation only. No source, manifest, lockfile, CI, frontend, `.gitignore`, or governance file was created or modified other than this document; nothing was installed/upgraded/removed; no tests, staging/production, AWS, database, or infrastructure operations were run; no git add/commit/reset/clean/delete/rename/checkout was performed; no secret/credential/DSN values were read or printed (credential-bearing local config contents were not opened); Phase 8 was not started or treated as authorized; approved architecture decisions were not treated as implementation authorization (§12 remains unsatisfied by this document).
