# Erasyntech ERP — BFF & Tryton Dependency Readiness Design (DESIGN ONLY)

- Design date (machine): 2026-12-10
- Scope: dependency/packaging design for `bff/` and `tryton_integration/`, plus a unified CI installation strategy across `platform/`, `bff/`, `tryton_integration/`, `frontend/`.
- **DESIGN ONLY. This document is not implementation authorization, does not approve Phase 8, and must not be treated as approval to create manifests, lockfiles, or CI changes.** §11 lists files a *future, separately authorized* implementation phase would modify.
- Evidence base (inspected directly, not only prior summaries): `planning/implementation/GIT-REPOSITORY-INTEGRITY-CLASSIFICATION-REPORT.md`, `planning/implementation/GIT-STAGING-READINESS-REVIEW.md`, `platform/pyproject.toml`, `platform/requirements-lock.txt`, `.github/workflows/ci.yml`, `planning/implementation/TRYTON-8.0-VERSION-AND-PACKAGE-LOCK.md`, AST import analysis of every `.py` under `bff/`, `tryton_integration/`, `platform/`, package metadata (`.dist-info/METADATA`) inside the existing local virtualenvs (read-only), and a full-text Tryton-version reference scan (§5/App. A). No code was executed, nothing installed, no tests run.
- Approved baseline preserved throughout: **Python 3.11 · Tryton 8.0 LTS · `trytond==8.0.15` · `proteus==8.0.0`** (per tasking and `TRYTON-8.0-VERSION-AND-PACKAGE-LOCK.md`, which records this as the OQ-007-approved runtime baseline with Python 3.11.9 / PostgreSQL 18.6 locally).

## 1. Executive summary

- `platform/` is the only package with a manifest (`platform/pyproject.toml`, PEP 621/setuptools) and a lock (`platform/requirements-lock.txt`, 17 pins). `bff/` and `tryton_integration/` have **no manifest, no lock, no README, no pytest configuration** — their environments exist only as (a) an ad-hoc unpinned `pip install` line in CI Job 2, and (b) local virtualenvs (`.venv-tryton`, `.venv-tryton-linux`) plus a Tryton lockfile that lives in the **git-ignored** `tryton-dev/requirements-tryton-8.0.lock.txt` (51 lines) and is therefore not in Git at all.
- Recommendation: **PEP 621 `pyproject.toml` per package** (mirroring the established `platform/` precedent — setuptools backend, `dev` extra for test dependencies, floor ranges in the manifest), **one `requirements-lock.txt` per package directory** generated in the future implementation phase and used by CI with `pip install -r <lock>` followed by editable installs of the internal packages in dependency order (`platform` → `tryton_integration` → `bff`). Internal packages are referenced by distribution name in manifests and resolved from the working tree in CI/dev (editable), never from PyPI.
- `bff` runtime needs are small and now precisely inventoried (§3): FastAPI + Pydantic v2 (direct), `psycopg[binary,pool]` (direct), `erasyntech-control` (internal platform), `erasyntech-tryton-integration` (internal, lazy at runtime), with `trytond==8.0.15` arriving transitively through it. `boto3` is **not** a BFF runtime import (it is platform's, via `secrets.py`); in BFF it is test-only. `httpx` and `uvicorn` are test/server-runner needs, not library runtime imports.
- `tryton_integration` runtime is a single external dep, `trytond==8.0.15` (only `ir_queue_guard.py:18-19` imports it at module level; `dependency_gate.py` is stdlib-only but reads installed distribution metadata, so it needs a Tryton-bearing environment). Tests need `proteus==8.0.0` plus the `trytond_*` module distributions captured in the existing tryton-dev lock.
- CI must stop installing unpinned names (current Job 2 line) and must **separate pytest invocations**: platform (own job, unchanged shape), BFF unit tests, Tryton-bound BFF tests, and `tryton_integration` proteus tests **one process per test file/cluster** — because proteus `config.set_trytond(...)`, `trytond.config` mutation and `Pool.start()` are process-global, and multiple test files bind different databases/configs in-process today. CI must also provision an ephemeral `trytond.conf` + admin-pass file + disposable PostgreSQL databases in the runner: today every Tryton-bound test silently `pytest.skip`s when `tryton-dev/` is absent (always true in a fresh CI checkout), so Job 2's Tryton coverage is largely illusory.
- Tryton **8.2 appears in 79 files / 1,151 lines** (Appendix A). Almost all of it is Phase-1/2 *research* conducted against a provisional 8.2.4 baseline while OQ-007 was open, plus `docs.tryton.org/8.2/` citations. The runtime/code baseline is 8.0 (code enforces series `8.0` in `dependency_gate.py:16,181`; CI and local envs pin 8.0.15). Two load-bearing exceptions need Owner awareness: the tracked migration comment `platform/erasyntech_control/sql/002_*.sql:8` (“Tryton 8.2.4 scope”) — which must **not** be edited in place (applied-migration checksum) — and research evidence (module `depends` edges) collected on 8.2.4 whose transfer to 8.0.x must be re-verified at runtime, which `dependency_gate` already does fail-closed.

## 2. Current-state findings

### 2.1 Manifests and config that exist / do not exist
| Location | pyproject | requirements* | lock | pytest config | README | .env.example |
|---|---|---|---|---|---|---|
| `platform/` | ✅ `pyproject.toml` (tracked, modified) | — | ✅ `requirements-lock.txt` (untracked, 17 pins, UTF-8 BOM) | ✅ in pyproject (`testpaths`, `-q`) | ✅ `README.md` | ❌ |
| `bff/` | ❌ | ❌ | ❌ | ❌ (no ini/conftest anywhere) | ❌ | ❌ |
| `tryton_integration/` | ❌ | ❌ | ❌ in repo (⚠ exists only as git-ignored `tryton-dev/requirements-tryton-8.0.lock.txt`, 51 lines) | ❌ | ❌ | ❌ |
| repo root | ❌ | ❌ | ❌ | ❌ | ✅ `README.md` (untracked) | ❌ |
| `frontend/` | n/a (`package.json` ✅) | n/a | ✅ `pnpm-lock.yaml` | `vitest.config.ts` ✅ | ❌ (has `AGENTS.md`) | ❌ |

### 2.2 How code runs today (evidence)
- **Import path hacks instead of installation.** `bff/erasyntech_bff/app.py:25-28`, `control_plane_backend.py:13-16`, `mfa.py:25-28` insert `platform/` into `sys.path`; `tryton_adapter.py:95-98` inserts repo root; every BFF test inserts repo root + `platform/` (`test_*.py` sys.path blocks); `tryton_integration/tests/test_phase3_core_erp.py:15-18` and `test_phase4_operations.py:15-16` insert repo root. Nothing is pip-installed except in CI Job 1 (`-e ./platform`) and Job 2's ad-hoc list.
- **Two import names for the BFF package.** Tests/scripts import `bff.erasyntech_bff.*` (repo-root namespace package; there is no `bff/__init__.py` and no `bff/tests/__init__.py`), while the installable package inside is `erasyntech_bff` (`bff/erasyntech_bff/__init__.py`, docstring-only). Relative imports inside `app.py` (`.mfa` :37, `.security` :42, `.tryton_adapter` :52) work under either name, but uvicorn entrypoints and script imports (`scripts/tb06_multiworker_benchmark.py`, `phase7_load_benchmark.py` import `bff.erasyntech_bff.app`) depend on repo root being on `sys.path`. Any packaging must pick one canonical name (§4, decision D2).
- **CI Job 2 is the only BFF/Tryton environment definition** (`.github/workflows/ci.yml:67`): `pip install fastapi httpx uvicorn psycopg[binary] psycopg_pool boto3 pytest trytond==8.0.15 proteus==8.0.0` — seven unpinned names, then a single combined `pytest bff/tests tryton_integration/tests` (:68). Job 1 installs `-e ./platform pytest` (also unpinned pytest; ignores both the `dev` extra and `requirements-lock.txt`).
- **Silent skips mask missing Tryton config in CI.** BFF tests guard on `tryton-dev/trytond.conf` + `tryton-dev/.admin_pass` (e.g. `test_bff_security_and_tryton.py:40,46-47`; `test_phase6_multitenant_platform.py:79-80,185-186`; `test_oq013_totp_mfa.py:48-49,111-112`; `test_phase7_security_and_reliability.py:45-46,54-55`) and on PostgreSQL availability; `tryton_integration` tests guard on `tryton-dev/trytond.conf` (`test_phase3_core_erp.py:29,85-86`, `test_phase4_operations.py:25,45-46`, `test_oq018…:14,20-21`, `test_oq019…:12,18-19`). `tryton-dev/` is git-ignored local state, so in CI every guarded test skips — Job 2 can be green while exercising no Tryton code path. (This design does not read `trytond.conf`/`.admin_pass` contents.)
- **Process-global Tryton state in tests.** Proteus tests call `proteus_config.set_trytond(database=…, config_file=TRYTON_CONF)` (`test_oq018…:23-25` DB `erp_dev_tryton_core`; `test_oq019…:21-23`; `test_phase6…:155-157` per-tenant DBs created on the fly); Phase 3/4 call `trytond.config.update_etc(...)`, `Pool(TRYTON_DB)`, `Transaction().start(...)` (`test_phase3_core_erp.py:88-103`); TB-02 mutates global config to `sqlite://` and restores it (`test_tb02_ir_queue_integration.py:42-43,118`). The BFF adapter lazily calls `config.update_etc`, `Pool.start()`, `install_ir_queue_guard()` once per process (`tryton_adapter.py:87-103`). All of these are process-global bindings — the factual basis for separate pytest processes in §6.
- **Local evidence environments** (read-only metadata inspection): `.venv-tryton` / `.venv-tryton-linux` contain trytond 8.0.15, proteus 8.0.0, fastapi 0.165.1, pydantic 2.14.4, psycopg 3.3.9 (+binary/pool), httpx 0.29.0, uvicorn 0.55.0, boto3/botocore 1.44.18, pytest 9.2.0; `.venv` (platform) contains boto3 1.44.18, psycopg 3.3.9, pytest 9.2.0, tzdata 2026.6 (§7 table). These are *evidence of what the code was developed against*, not a substitute for declared manifests.

## 3. Actual dependency inventory (AST-verified, with file:line references)

### 3.1 `bff/` — runtime (non-test)
| Import | Kind | Source references | Notes |
|---|---|---|---|
| `fastapi` (`FastAPI`, `Depends`, `Cookie/Header/Request/Response`, `HTTPException`, `CORSMiddleware`, `JSONResponse`) | direct | `erasyntech_bff/app.py:20-22`; app factory `app.py:148`; routes/deps `app.py:171,323,496,540,575` | Title docstring `app.py:5-9` states authoritative Tryton 8.0.15 delegation. |
| `pydantic` (`BaseModel`, `Field`) | direct | `app.py:23`; models `app.py:91-97` (`LoginRequest`, `CompanySwitchRequest`, `Field(min_length/max_length/gt)`) | Pydantic **v2** API usage. |
| `psycopg`, `psycopg.rows.dict_row` | direct | `control_plane_backend.py:9-10` | |
| `psycopg_pool.ConnectionPool` | direct | `control_plane_backend.py:11`; pool created `:46` | Canonical distribution is `psycopg[pool]` (psycopg 3.3.9 metadata: extra `pool` → `Requires-Dist: psycopg-pool`); CI's standalone `psycopg_pool` name installs the same dist (3.3.3 present locally). Design uses the extra (§4). |
| `trytond` (`config`, `pool.Pool`, `exceptions.TrytonException`, `model.modelstorage.AccessError`, `transaction.Transaction/_TransactionLockError`) | direct, **lazy** (inside methods) | `tryton_adapter.py:92-93,108,126-128,159` | BFF imports/starts an app without trytond present; adapter operations require it. Still a runtime dependency — lazy import is a startup-resilience choice, not optionality. |
| `tryton_integration.ir_queue_guard.install_ir_queue_guard` | internal, lazy | `tryton_adapter.py:98` (inside `ensure_started`, after repo-root sys.path insert :96-97) | The only BFF→tryton_integration runtime edge. |
| `erasyntech_control` (+ `.errors`, `.resolution`) | internal | `app.py:29-35`; `control_plane_backend.py:18-25` (package init imports); `mfa.py:30` (`erasyntech_control.secrets.SecretStore`, inside function-level import block after sys.path insert :25-28) | Platform package **must** be installed (or path-present) for BFF to import at all. |
| stdlib only | — | `security.py:9-18`; `mfa.py:12-23` (base64/hashlib/hmac/secrets/struct/urllib); `__init__.py` (empty/docstring) | No other runtime deps. `zoneinfo`/`tzdata` not imported by BFF directly (platform localization owns tz handling). |

Not runtime imports (common assumptions corrected): `boto3` — **never imported by BFF runtime code** (only via platform `secrets.py:346`, lazy); `httpx` — not imported by `bff/` at all (scripts only; tests reach it transitively via Starlette `TestClient`); `uvicorn` — imported only by `scripts/*benchmark*.py`, not by the BFF package; `proteus` — tests only.

### 3.2 `bff/` — tests (6 files)
| Import | References | Notes |
|---|---|---|
| `pytest` | all 6 test files (e.g. `test_bff_security_and_tryton.py:16`) | test-only |
| `fastapi` (`TestClient` etc.) | all 6 (`test_…:11-14` heads) | runtime dep already declared; test usage same package |
| `psycopg` (+ `.rows`, `.conninfo`, `sql`) | 4 files (`test_bff_security_and_tryton.py:12-15`, `test_oq013…:14-17`, `test_phase6…:35-38`, `test_phase7_security…:12-15`) | provisioning/DB fixtures |
| `trytond` (`pool.Pool`, `transaction.Transaction`) | lazy `test_bff_security_and_tryton.py:131-132` | Tryton-bound tests; skip-guarded (§2.2) |
| `proteus` (`Model`, `config.set_trytond`) | lazy `test_phase6_multitenant_platform.py:155-157` | creates Company in per-tenant DB; needs tryton module dists installed (§5) |
| `boto3`, `botocore.stub.Stubber/ANY` | lazy `test_oq013_totp_mfa.py:364-365` | stubs Secrets Manager in MFA tests; dummy-shaped stub values only |
| internal: `bff.erasyntech_bff.*`, `bff.tests.test_phase7_closure_security`, `erasyntech_control(.provisioning/.secrets/.resolution/.errors)` | all 6 files (heads + `test_tb06…` imports `bff.tests.test_phase7_closure_security`) | cross-test import makes the BFF test set atomic (§2.2/§6) |

### 3.3 `tryton_integration/` — runtime (4 files)
| File | External imports | Role |
|---|---|---|
| `ir_queue_guard.py:18-19` | `trytond.pool.Pool/PoolMeta`, `trytond.transaction.Transaction` (module level) | **Only module-level trytond runtime import in the package**; plus internal `queue_context` (:21) |
| `queue_context.py:10-12` | stdlib only (dataclasses/typing/uuid) | pure context (de)serialisation |
| `dependency_gate.py:3-13` | stdlib only (`configparser`, `importlib.metadata`, `hashlib`, `pathlib`, `sys`) | Reads *installed* distribution metadata + `tryton.cfg` from site-packages (`:110`); enforces `APPROVED_TRYTON_SERIES = "8.0"` (`:16`, checked `:181`) |
| `__init__.py` | — (empty) | package marker |

### 3.4 `tryton_integration/` — tests (6 files)
| Import | References | Notes |
|---|---|---|
| `pytest` | all 6 | test-only |
| `trytond` (`config`, `pool.Pool`, `transaction.Transaction`, `exceptions.UserError`, `model.modelstorage.AccessError`) | lazy in `test_phase3_core_erp.py:88-101,145,258`, `test_phase4_operations.py:48-61,750`, `test_oq018…:61-62`, `test_oq019…:35-36`; module-level in `test_tb02_ir_queue_integration.py:13-18` | all skip-guarded on missing `tryton-dev/trytond.conf` except TB-02 (sqlite-config based, `:42-43`) |
| `proteus` (`Model`, `config.set_trytond`) | `test_oq018…:23-25`, `test_oq019…:21-23` | binds DB `erp_dev_tryton_core` via global proteus config |
| internal `tryton_integration.dependency_gate/queue_context/ir_queue_guard` | phase3/4, tb02 tests | runtime package under test |

### 3.5 `platform/` (context) and `frontend/` (context)
- Platform runtime externals (AST): `psycopg` (8 modules), `boto3` (`secrets.py:346`, lazy — the Secrets Manager store), stdlib otherwise; its `pyproject.toml` already declares `boto3>=1.34`, `psycopg[binary]>=3.1`, `tzdata`, dev `pytest>=8`. This is the precedent the BFF/Tryton designs mirror.
- Frontend: unchanged by this design — `pnpm install --frozen-lockfile` with `pnpm-lock.yaml`, Node 22 / pnpm 11 currently pinned only in CI Job 3. Python-side changes must not touch the pnpm workflow (§6).

## 4. Proposed BFF packaging design

### 4.1 Format decision: `pyproject.toml` (PEP 621) as canonical declaration
- **`pyproject.toml` — recommended.** It is the established project precedent (`platform/pyproject.toml`: setuptools backend, `[project]` metadata, optional-dependencies extras, `[tool.pytest.ini_options]`). One file carries build system, runtime deps, dev/test extras, package discovery and pytest config — no parallel `requirements.txt` to drift. Extras give the runtime/dev separation CI needs (`pip install -e ./bff[dev]`).
- **`requirements.txt` — rejected as the primary declaration.** It cannot express package metadata, extras, or build config; using it for `bff/` while `platform/` uses pyproject splits the project into two dependency idioms and repeats the current ad-hoc-list problem in file form. A *generated* requirements-format **lockfile** is still recommended (§8) because the project already uses that idiom (`platform/requirements-lock.txt`) and `pip install -r` is tool-agnostic.
- No move/rename of sources: package stays `bff/erasyntech_bff/` (flat layout inside `bff/`). Build backend mirrors platform: setuptools (`setuptools>=68`, `setuptools.build_meta`) — same backend already trusted in-repo; alternative backends (hatchling/uv) are an Owner decision (D1) with no current in-repo precedent.

### 4.2 Proposed `bff/pyproject.toml` content (DESIGN — file does not exist; §11 lists its creation)
```toml
[build-system]
requires = ["setuptools>=68"]
build-backend = "setuptools.build_meta"

[project]
name = "erasyntech-bff"          # proposed distribution name (D2)
version = "0.1.0"               # mirrors platform 0.1.0 precedent
description = "Erasyntech ERP Backend-for-Frontend (FastAPI BFF)"
requires-python = ">=3.11"      # mirrors platform; §7 matrix
dependencies = [
    "fastapi>=0.165.1,<1.0",    # §7: installed-evidence floor; v1 guard
    "pydantic>=2.9.0,<3",       # §7: FastAPI metadata floor; v2 API used
    "psycopg[binary,pool]>=3.1",# §7: platform + Tryton-lock-doc precedent
    "erasyntech-control>=0.1.0",# internal: app.py/control_plane_backend/mfa imports
    "erasyntech-tryton-integration>=0.1.0", # internal: tryton_adapter lazy import
]

[project.optional-dependencies]
dev = [                         # mirrors platform [dev] precedent
    "pytest>=8",
    "boto3>=1.34",              # test-only here (test_oq013 stubber); runtime boto3 comes from platform
    "httpx>=0.23.0,<1.0",       # Starlette TestClient runtime need (all BFF tests)
    "proteus==8.0.0",           # test-only, lazy (test_phase6); exact baseline pin
]
server = ["uvicorn>=0.55.0"]    # OPTIONAL extra (D6): imported only by scripts/*, needed to serve the app

[tool.setuptools.packages.find]
where = ["."]
include = ["erasyntech_bff*"]

[tool.pytest.ini_options]
testpaths = ["tests"]
# pythonpath entries are relative to rootdir (bff/): replaces in-test sys.path inserts during transition (§4.4)
pythonpath = ["..", "../platform"]
addopts = "-q"                  # mirrors platform precedent
```
- **Why these ranges (no invented versions):** every floor is an evidence artefact — installed distribution metadata in `.venv-tryton`, the platform manifest/lock, FastAPI's own `Requires-Dist`, or the Tryton 8.0 lock document (§7 gives the per-package rationale table). Caps (`<1.0`, `<3`) are *policy* guards against untested major APIs (FastAPI pre-1.0; Pydantic v2 semantics used at `app.py:91-97`), not evidence claims — they are Owner decision D3. Exact reproducibility comes from the lockfile (§8), consistent with platform's floor-in-manifest + pin-in-lock idiom.
- **Explicitly not BFF runtime deps:** `boto3` (platform-owned; test extra only), `uvicorn` (server extra only), `httpx` (dev extra only), `tzdata` (arrives via platform; BFF imports no tz database directly), `trytond` (arrives via `erasyntech-tryton-integration`; listing it directly too is rejected — one owner for the Tryton pin, §5).
- **Internal deps in PEP 621** can only name distributions (`erasyntech-control>=0.1.0`), not paths. Resolution model (design): dev/CI installs the three internal packages **editable from the working tree in order** (§6), so the name resolves locally; the lockfile records externals only (§8). Publishing internal packages to PyPI is out of scope.

### 4.3 Package boundary / import-name decision (D2 — Owner approval required)
- **Recommended: canonical import name `erasyntech_bff`** (the installed package). Runtime entrypoint becomes unambiguous (`uvicorn erasyntech_bff.app:app`), editable install makes `platform/` sys.path inserts in `app.py:25-28` etc. removable in the implementation phase, and `bff.erasyntech_bff.*` namespace imports in tests/scripts are updated to `erasyntech_bff.*`. Files touched are listed in §11.
- Alternative (keep `bff.erasyntech_bff.*` as canonical): requires repo root on `sys.path` forever (pytest `pythonpath=[".."]` + runtime PYTHONPATH), i.e. the current hack becomes designed-in. Rejected as recommendation because production serving then depends on checkout layout, not installation.
- Either way: `bff/tests/` stays unpackaged (no `__init__.py` added by this design), and the cross-test import (`test_tb06…` → `bff.tests.test_phase7_closure_security`) is preserved by keeping repo root on pytest's `pythonpath` for the test run (the existing `pythonpath` proposal above includes `".."`).

## 5. Proposed Tryton integration packaging design

### 5.1 Baseline (preserved verbatim)
- Python **3.11** (`platform` precedent + CI `python-version: "3.11"` + lock-doc Python 3.11.9). Trytond/proteus metadata floors are `>=3.10`, FastAPI/uvicorn floors are `>=3.11` — 3.11 is the intersection that is actually exercised (§7).
- **`trytond==8.0.15`** and **`proteus==8.0.0`** exact pins (tasking baseline; CI Job 2 line 67; installed metadata in both tryton venvs; `TRYTON-8.0-VERSION-AND-PACKAGE-LOCK.md` §1). Proteus 8.0.0 metadata declares its trytond link as extra-only (`trytond<8.1,>=8.0; extra == 'trytond'`) — design declares plain `proteus==8.0.0` in the test extra and pins `trytond==8.0.15` explicitly once, rather than `proteus[trytond]`, so the exact baseline has a single owner.

### 5.2 Proposed `tryton_integration/pyproject.toml` (DESIGN — file does not exist)
```toml
[build-system]
requires = ["setuptools>=68"]
build-backend = "setuptools.build_meta"

[project]
name = "erasyntech-tryton-integration"   # proposed distribution name (D2)
version = "0.1.0"
description = "Erasyntech Tryton 8.0 integration guards (ir.queue context, dependency gate)"
requires-python = ">=3.11"
dependencies = [
    "trytond==8.0.15",       # exact baseline; ir_queue_guard.py:18-19
]

[project.optional-dependencies]
dev = [
    "pytest>=8",
    "proteus==8.0.0",        # exact baseline; test_oq018/oq019 (+ BFF test_phase6 via env §6)
    "psycopg[binary,pool]>=3.1",  # test DB access (trytond postgresql extra needs psycopg[pool]>=3.2 — §7 note)
]

[tool.setuptools.package-dir]
tryton_integration = "."     # the directory IS the package; no source move (see risk note)

[tool.setuptools.packages.find]
where = ["."]
include = ["tryton_integration*"]

[tool.pytest.ini_options]
testpaths = ["tests"]
pythonpath = [".."]
addopts = "-q"
```
- **Layout risk (must be proven in the implementation phase, not assumed):** `tryton_integration/` is itself the import package (tests import `tryton_integration.*` with repo root on the path) and contains no nested package dir. The `package-dir` mapping above is the no-move design; if setuptools discovery misbehaves (e.g. sweeping `tests/` — it has no `__init__.py`, so default discovery should exclude it), the fallback options are (a) a root-level pyproject for this package only, or (b) an Owner-approved source move to `src/` layout. **This design recommends trying (package-dir) first and forbids silently moving sources.** Decision D2 records the choice.
- **Module distributions (`trytond_account==8.0.6`, `trytond_sale==8.0.5`, …):** the runtime package needs only core `trytond`, but the Phase 3/4/OQ tests initialise real module pools (`Pool(TRYTON_DB)`, `Transaction().start`) — the existing tryton-dev lock (51 lines) evidences the full module set the test environment was built with, incl. `trytond_company`, `party`, `product`, `account*`, `sale`, `purchase`, `production*`, `project`, `stock*`, `timesheet`, `user_role`, `attendance`, `country`, `currency`, `bank`. Design: those exact module distributions live in **`tryton_integration/requirements-lock.txt`** (test-environment lock, §8), *not* as `[project] dependencies` (the integration package must stay installable without the whole ERP module set). Whether BFF's Tryton-bound tests reuse this lock in CI is decision D7 (§6 gives the recommended sequence).
- `dependency_gate.py` stays stdlib + installed-metadata based by design — no new deps; its runtime environment requirement (a venv where trytond distributions are installed) must be documented in the future README (§11).

### 5.3 Tryton 8.2 references — full inventory and disposition (baseline NOT changed)
- Scan method: every tracked + untracked text file (excl. lockfiles/venv/node_modules) searched for lines containing both `8.2` and `Tryton` (case-insensitive): **1151 lines in 79 files** (955 Markdown, 194 txt, 1 SQL, 1 `.py` — the `.py` hit is `verify_proposal.py:36`, a J-classified excluded script's check-string, not shipped code). Appendix A lists every file with its occurrence count, first line number, and class — i.e. every reference is located; verbatim republication of all 1151 lines is omitted because the overwhelming majority are `docs.tryton.org/8.2/…` citation URLs and evidence-log rows (representative file:line examples in §5.3.1).
- **Class A/B — provisional research baseline (bulk):** Phase-1/2 research was conducted on Tryton 8.2/8.2.4 while OQ-007 was open. Load-bearing statements: `research/tryton/TRYTON-CAPABILITY-RESEARCH.md:7` (“Primary researched Tryton version/series: Tryton 8.2 … 8.2.4”), `:56-60` (Current = 8.2; LTS major = 8.0; exact supported versions unresolved/OQ-007); tracked `planning/module-planning/ACTIVATION-DEPENDENCY-GRAPH-V2.md:56,271` (“Tryton 8.2.4 … valid only for Tryton 8.2.4 (provisional baseline)”); `MOD-ID-TRYTON-MAPPING.md:8-9,212` (“8.2.4 provisional; OQ-007 remains OPEN”); `TRYTON-DEPENDS-EVIDENCE-LOG.md:1,13-16` (Tier-1 `depends` evidence collected at tag 8.2.4).
- **Class D — decision-open / superseded-for-runtime statements:** `planning/database-design/DATABASE-VERSION-COMPATIBILITY-ANALYSIS.md:25,260,277,326` (researches 8.2, recommends *keeping the version decision open* under OQ-007 — predates the lock document); `planning/implementation/MASTER-PROJECT-OWNER-DECISION-PACKAGE.md:63,71-72` (Option 1 = 8.0 LTS vs Option 2 = 8.2, presented for decision); `MASTER-IMPLEMENTATION-STATUS.md:27` (Python 3.11.9/PG 18.6 active locally; mapping used 8.2.4 provisionally); `NATIVE-TRYTON-MODULE-INVENTORY-AND-EVIDENCE-MATRIX.md:5,35-47` (“Provisional (8.0 LTS / 8.2)” per module).
- **Class C — load-bearing code/config exceptions (only two):** (1) `platform/erasyntech_control/sql/002_module_registry_and_entitlements.sql:8` — tracked migration comment “(… Tryton 8.2.4 scope)”. **Must not be edited**: applied migrations are checksum-ledgered (`platform/erasyntech_control/migrations.py`); changing a comment changes the checksum and breaks existing databases. Record the discrepancy in documentation instead (future phase, §11). (2) `verify_proposal.py:36` check-string (excluded J file; no runtime effect).
- **Runtime/code baseline is uniformly 8.0:** `dependency_gate.py:16,181` enforces series `8.0` fail-closed; `app.py:5-9` docstring (Tryton 8.0.15 delegation); CI pins (line 67); `TRYTON-8.0-VERSION-AND-PACKAGE-LOCK.md` (OQ-007 Approved baseline table). **Disposition: preserve the 8.0 baseline; do not silently reconcile.** Open Owner risk (D8): module-mapping/`depends` evidence collected on 8.2.4 is being applied to an 8.0.15 runtime — `dependency_gate` re-verifies against installed 8.0 distributions at runtime, but docs that assert “valid only for 8.2.4” remain unreconciled until the Owner commissions re-verification.

#### 5.3.1 Representative 8.2 references (file:line)
- `research/tryton/TRYTON-CAPABILITY-RESEARCH.md:7,18-56` — researched version + `docs.tryton.org/8.2/…` source list (110 lines in file).
- `planning/module-planning/TRYTON-DEPENDS-EVIDENCE-LOG.md:15-16,41-57,83,109` — 8.2.4 tag provenance + EVD rows (33 lines).
- `planning/module-planning/TASK-4.4-STEP3-CLOSURE-RECORD.md:151,207` — “Tryton versions other than 8.2.4 … OQ-007 unresolved; provisional baseline only” / OQ-007 OPEN.
- `planning/database-design/DATABASE-VERSION-COMPATIBILITY-ANALYSIS.md:23-28,44-56,237-277` — 8.2 compatibility research, PG/Python matrices (60 lines).
- `platform/erasyntech_control/sql/002_module_registry_and_entitlements.sql:8` — sole SQL occurrence (Class C above).

## 6. Unified CI installation sequence (DESIGN — ci.yml not modified by this design)

Principles: install **only** from declared manifests + locks (no ad-hoc names); editable internal packages in dependency order; **separate pytest processes where Tryton global binding requires it**; frontend pnpm workflow untouched; no credentials in dependency config (CI secrets/fixture files are generated ephemeral in-runner, never committed; DSN/password env values are injected by CI secret/vars mechanisms — names only in this design).

Proposed job/step sequence (future implementation phase edits `.github/workflows/ci.yml` accordingly; §11):
1. **`platform` job** (shape preserved): Python 3.11 → `pip install -r platform/requirements-lock.txt` → `pip install -e ./platform` → `python -m pytest platform/tests` (real PG service as today; name-only env `ERASYNTECH_TEST_PG_DSN`). *Note for implementers:* lock generation must exclude the editable local package line or CI must install lock-then-editable as shown — pick one and document it (D4).
2. **`bff` job — unit tier (new split):** Python 3.11 → `pip install -r bff/requirements-lock.txt` → `pip install -e ./platform -e ./tryton_integration -e ./bff[dev]` (order = dependency order) → `python -m pytest bff/tests` with Tryton-bound tests handled per step 3 (either deselected by marker in this tier, or run here with step-3 provisioning — Owner choice D7; silent skip must become *reported* skip/deselect).
3. **`bff-tryton` / `tryton-integration` job(s) — proteus tier (new split):** Python 3.11 → `pip install -r tryton_integration/requirements-lock.txt` (includes trytond module dists, §5.2) → editable installs as in step 2 → **provision ephemeral Tryton fixture in-runner**: generate `trytond.conf` from a committed *template* (future file, §11) with runner-local DB endpoints, create disposable tenant/core databases on the PG service, write the admin-pass file to the runner-local path the tests expect (values generated in-runner, never committed) → then **one pytest process per cluster**: `test_phase3_core_erp.py`, `test_phase4_operations.py`, `test_oq018…`, `test_oq019…`, `test_tb02…` (pair), and the Tryton-bound BFF files (`test_bff_security_and_tryton.py`, `test_oq013…`, `test_phase6…`, `test_phase7_security…`) as separate processes — because proteus `set_trytond`, `trytond.config` mutation and `Pool.start()` are process-global (§2.2). No new test-runner dependency is introduced; process isolation is by invocation, per the tasking requirement.
4. **`frontend` job — unchanged:** Node 22 + pnpm 11, `pnpm install --frozen-lockfile`, audit, typecheck, lint, test, build. Python packaging changes must not alter `frontend/pnpm-lock.yaml` handling. (Optional future hardening: pin Node/pnpm also in-repo via `.nvmrc`/`packageManager` — decision D9, out of Python scope.)
5. **Cache keys** keyed on each job's lockfile path (platform/bff/tryton-integration locks; pnpm lock already keyed) so lock changes invalidate the right cache only.

- **Why split the current combined Job 2:** (a) one venv cannot honestly serve both the BFF unit tier (no Tryton DB) and proteus tier (full module set + real DBs); (b) combined single-process runs share global proteus/Pool/config state across files that bind different databases (evidence §2.2); (c) silent skips hide missing provisioning — split tiers make provisioning explicit and countable.
- **Failure behaviour designed-in:** missing lockfile → install step fails fast (no fallback to unpinned names); Tryton fixture provisioning failure → proteus tier fails (not skips); unit tier must pass with no Tryton present.

## 7. Version compatibility matrix (evidence-anchored)

| Package | Role | Evidence (source) | Proposed declaration | Rationale |
|---|---|---|---|---|
| Python | runtime | platform `requires-python>=3.11`; lock-doc Python 3.11.9; CI 3.11; fastapi/uvicorn metadata `>=3.11`; trytond/proteus `>=3.10` | `>=3.11` (tested: 3.11 only) | Intersection actually exercised; upper bound = D5. |
| `trytond` | runtime (tryton_integration; BFF via internal dep) | baseline doc + CI pin + installed 8.0.15 (`.venv-tryton*` METADATA, `Requires-Python>=3.10`, core deps incl. `python-sql>=1.8`, `werkzeug>=0.12`, `lxml>=2.0`) | `==8.0.15` exact (tryton_integration only) | Approved baseline; single owner of the pin. `trytond[postgresql]` extra → `psycopg[pool]>=3.2` if that extra is ever used (next row). |
| `proteus` | test | baseline + CI + installed 8.0.0 (metadata: `trytond<8.1,>=8.0` under `trytond` extra) | `==8.0.0` exact (test extras) | Exact baseline; plain name (trytond pinned separately). |
| `fastapi` | BFF runtime (direct) | installed 0.165.1 (`.venv-tryton`, `Requires-Python>=3.11`); imports `app.py:20-22` | `>=0.165.1,<1.0` | Floor = evidenced version; <1.0 guard is policy (D3). |
| `pydantic` | BFF runtime (direct) | installed 2.14.4; FastAPI 0.165.1 metadata requires `pydantic>=2.9.0`; v2 usage `app.py:23,91-97` | `>=2.9.0,<3` | Floor from FastAPI's own requirement; <3 protects v2 API semantics. Declared directly because imported directly. |
| `psycopg` (+`psycopg-binary`, `psycopg-pool`) | BFF/platform runtime; Tryton PG driver | platform `psycopg[binary]>=3.1`; lock-doc `psycopg[binary,pool]>=3.1`; installed 3.3.9/3.3.3; psycopg metadata extras `binary/pool` | `psycopg[binary,pool]>=3.1` | Established project floor; pool extra replaces CI's standalone `psycopg_pool` name. If `trytond[postgresql]` is adopted, resolver floor becomes `>=3.2` (trytond metadata) — noted, not adopted here. |
| `boto3`/`botocore` | platform runtime; BFF **test** | platform `boto3>=1.34`; installed 1.44.18; lazy stub use `test_oq013…:364-365` | platform: unchanged `>=1.34`; BFF dev: `boto3>=1.34` | BFF runtime imports it zero times — declaring it runtime there would misstate the boundary. |
| `httpx` | BFF test (transitive via Starlette TestClient) | installed 0.29.0; FastAPI `standard` extra: `httpx>=0.23.0,<1.0` (metadata); scripts import it directly | `>=0.23.0,<1.0` in BFF dev | Floor/cap taken from FastAPI metadata evidence, not invented. Tests must still pass if Starlette changes its TestClient transport (implementation-phase check). |
| `uvicorn` | server runner (scripts only) | installed 0.55.0 (`Requires-Python>=3.11`); imports only in `scripts/tb06…`, `phase7_load_benchmark.py` | optional `server` extra: `>=0.55.0` | Not a library runtime dep; serving choice is D6. |
| `pytest` | test (all packages) | platform dev `>=8`; installed/lock 9.2.0 | `>=8` in dev extras; exact via locks | Platform precedent; lock pins 9.2.0-line. `pythonpath` ini option (§4) requires pytest ≥7 behaviour — covered by `>=8` floor; implementation phase must verify against locked version. |
| `tzdata` | platform runtime (Windows tz) | platform manifest (unpinned); installed 2026.6; psycopg metadata `tzdata; sys_platform=="win32"` | platform: unchanged; not added to BFF/Tryton | No direct tz import in bff/tryton_integration. |
| `trytond_*` module dists (account, sale, stock, …) | Tryton test **environment** | tryton-dev lock (51 lines) + lock-doc §2 list (e.g. `trytond_account==8.0.6`, `trytond_sale==8.0.5`) | exact pins in `tryton_integration/requirements-lock.txt` only | Runtime package must not hard-require the whole ERP module set; test pools need them installed (§5.2). |
| Internal: `erasyntech-control`, `erasyntech-tryton-integration`, `erasyntech-bff` | internal | platform dist name precedent (`erasyntech-control`); import names in code | `>=0.1.0` by name; editable working-tree installs in CI/dev | PEP 621 cannot express path deps; local resolution model §4.2/§6. No PyPI publication in scope. |

Compatibility notes: (1) `trytond==8.0.15` requires Python `>=3.10` and ships its own dep tree (lxml, genshi, relatorio, werkzeug, python-sql, pwdlib[argon2], … per installed METADATA) — do not redeclare those in Erasyntech manifests. (2) FastAPI 0.165.1 requires `starlette>=1.6.0`, `pydantic>=2.9.0`, `anyio>=4.1.0` (metadata) — all transitive, not declared. (3) No version above is asserted compatible beyond its evidence source; the future lock generation + CI trial (§10) is the verification step.

## 8. Lockfile and reproducibility policy

- **Ownership:** one lock per package directory, mirroring platform precedent: `platform/requirements-lock.txt` (exists), future `bff/requirements-lock.txt`, future `tryton_integration/requirements-lock.txt`. Frontend keeps `pnpm-lock.yaml` (owner: frontend toolchain, unchanged).
- **What a lock is here:** exact pins (`name==version`) for the full resolved environment of that package's `[dev]` install on Python 3.11 — generated in the implementation phase from a fresh venv built *from the new pyproject* (never hand-edited). The tryton-integration lock is seeded from the existing tryton-dev lock content (51 lines, incl. module dists §5.2) and then regenerated/verified, because that file today lives in git-ignored `tryton-dev/` and would vanish from any fresh clone/CI.
- **CI contract:** `pip install -r <lock>` then editable internal installs (§6). No fallback to unpinned names if a lock is missing/stale — fail fast. Cache keys include the lock path.
- **Update policy:** regenerate a package's lock in the same change that edits its pyproject; review the lock diff like code; never edit pins by hand; security updates = deliberate lock regeneration + CI trial. Whether hashes (`--require-hashes`) and which generator tool (pip-tools vs uv vs `pip freeze` snapshot — platform's current lock has the fingerprints of a freeze, incl. UTF-8 BOM) is Owner decision D4. Recommendation: follow the platform freeze-style precedent for consistency, normalize encoding (no BOM) in regenerated locks, and revisit tooling once, project-wide, rather than per-package.
- **Local editable lines:** locks must not pin the internal editable packages by version from an index; implementation phase documents whether the generated lock excludes `-e` lines (recommended: externals only, editables installed explicitly in CI/dev per §6).
- **Secrets:** locks/manifests contain only package names/versions — no indices with credentials, no URLs with tokens. Any private index (future) is configured via CI environment, never committed values.

## 9. Open decisions and risks

### Established project decisions (not re-opened by this design)
- S1. PEP 621 `pyproject.toml` + setuptools is the manifest format (platform precedent, `setuptools>=68`).
- S2. Python 3.11 floor; `requires-python = ">=3.11"` wording (platform).
- S3. Runtime/dev separation via `[project.optional-dependencies] dev = ["pytest>=8"]` (platform).
- S4. `psycopg[binary]>=3.1` floor (platform) — extended here to `[binary,pool]` per the Tryton 8.0 lock document's own baseline row.
- S5. Tryton runtime baseline `trytond==8.0.15`, `proteus==8.0.0`, Python 3.11 (lock document + CI pins + tasking).
- S6. Frontend: pnpm frozen-lockfile workflow (CI Job 3) — untouched.
- S7. Applied SQL migrations are checksum-immutable (`migrations.py` ledger) — the 8.2.4 comment in `sql/002` stays as-is (§5.3).

### Recommendations requiring Project Owner approval (decisions)
- **D1 — Build backend/long-term tooling:** keep setuptools for all three packages (recommended, precedent) vs adopting uv/hatch project-wide. Affects lock generation tooling (D4).
- **D2 — Package boundaries & canonical import names:** distribution names `erasyntech-bff` / `erasyntech-tryton-integration`; canonical BFF import `erasyntech_bff` (recommended, §4.3) vs keeping `bff.erasyntech_bff`; `package-dir` mapping for `tryton_integration` vs root pyproject vs src-layout move (forbidden without approval). Also: should BFF and Tryton integration be **separately installable packages**? Recommendation: **yes** — tryton_integration has a single external runtime dep and clean edges; BFF depends on it by name. Separate installability is what makes the layered CI (§6) and the unit/proteus split possible.
- **D3 — Range policy:** platform-style floors + lock pins (recommended) with major-version caps only where API evidence demands (`pydantic<3`, `fastapi<1.0`) vs caps everywhere vs exact pins in pyproject.
- **D4 — Lockfile generator & hashing:** freeze-style (precedent) vs pip-tools/uv; `--require-hashes` yes/no; handling of editable-internal lines; BOM normalization.
- **D5 — Supported Python matrix:** 3.11 only (recommended initially; CI today tests only 3.11) vs adding 3.12+ (trytond/fastapi metadata allow ≥3.10/≥3.11; DATABASE-VERSION doc marks Python/Tryton combos unverified). Upper bound `<3.12` vs open `>=3.11`.
- **D6 — Server extra:** `uvicorn` as BFF `[server]` extra (recommended) vs runtime dep vs deployment-image-only concern.
- **D7 — CI pytest topology:** split jobs/invocations per §6 (recommended) incl. whether BFF Tryton-bound tests run in the bff job (with provisioning) or only in the proteus tier; marker/deselect vs skip reporting so Job 2 can never be silently green on skips; ephemeral `trytond.conf` template location (proposed new `tryton_integration/trytond.conf.template` or CI-generated — §11).
- **D8 — Tryton 8.2 evidence vs 8.0 runtime:** commission re-verification of 8.2.4-collected module/depends evidence against 8.0.15 (dependency_gate already checks at runtime), and documentation-only reconciliation of Class-D statements (§5.3). No baseline change is proposed here.
- **D9 — Frontend pinning hygiene (adjacent):** add `.nvmrc` / `packageManager` so Node 22/pnpm 11 are in-repo, not CI-only. Optional; does not affect Python design.
- **D10 — Internal-package distribution:** confirm internal packages are never published to a public index under these names; if a private index is ever introduced, its credential handling is a separate security design.

### Risks
- R1. **False-green CI today:** Tryton-bound tests skip without `tryton-dev/` (§2.2) — mitigated only by D7 provisioning + reported skips.
- R2. **Lock creation is unverified until implemented:** ranges in §4/§5 are evidence-anchored proposals; only the future fresh-venv generation + CI trial (§10) proves resolvability (e.g. psycopg pool/binary wheel availability on the CI platform, `package-dir` discovery §5.2).
- R3. **Import-name migration (D2)** touches tests/scripts; a missed `bff.erasyntech_bff` import breaks collection — implementation phase must grep-switch exhaustively (§11 lists candidate files; grep is the check, not this list alone).
- R4. **8.2.4 evidence applied to 8.0.15** (§5.3/D8): module existence/depends may differ per series; dependency_gate mitigates at runtime, docs remain provisional.
- R5. **Process-global Tryton state:** combined-process proteus runs can pass locally yet interfere in CI (or vice versa) — §6 isolation is the mitigation; per-file processes increase CI time (accepted trade-off, Owner-visible in D7).
- R6. **Unpinned drift until implementation lands:** current CI Job 2 can break or silently change behavior on any upstream release; nothing in this design changes that until §10 executes.

## 10. Recommended implementation sequence (future, separately authorized phase)

1. Owner decisions D1–D10 (recorded in a decision record; D2/D7 first — they shape file layout and CI topology).
2. Create `tryton_integration/pyproject.toml` + seed `tryton_integration/requirements-lock.txt` from `tryton-dev/requirements-tryton-8.0.lock.txt`; prove editable install + `package-dir` discovery in a scratch venv (no repo code execution beyond import smoke of the package itself).
3. Create `bff/pyproject.toml`; prove editable install resolves `erasyntech-control`/`erasyntech-tryton-integration` from the working tree in dependency order.
4. Generate both new locks from fresh Python 3.11 venvs built from the pyprojects ([dev] included); normalize encoding; review diffs (incl. tryton module dists) like code.
5. Add ephemeral Tryton fixture provisioning (template + CI-generated admin pass/DBs) and split CI jobs/invocations per §6; make skips reported, never silent-green.
6. Optional cleanup in same or follow-up change: remove `sys.path` inserts (§2.2 list), switch canonical BFF imports if D2 so decides, add package READMEs + `.env.example` (names/placeholders only, with `!.env.example` gitignore negation if adopted).
7. Trial: full CI run from a clean checkout using only locks + editables; confirm proteus tier actually executes (skip count zero for provisioned tests) and frontend job unchanged.
8. Documentation-only follow-ups: 8.2-evidence applicability note (D8) — **no edits to applied SQL** (§5.3/S7).

## 11. Files that would need modification in a future implementation phase (explicit list)

Creation of this design authorizes none of the following. Paths are exact; “candidate” = grep-verify during implementation.

**New files (would be created):**
- `bff/pyproject.toml`
- `bff/requirements-lock.txt`
- `tryton_integration/pyproject.toml`
- `tryton_integration/requirements-lock.txt`
- `bff/README.md`
- `tryton_integration/README.md`
- `bff/.env.example`
- `tryton_integration/trytond.conf.template`
- `frontend/.nvmrc`

**Modified files (would be edited):**
- `.github/workflows/ci.yml`
- `platform/requirements-lock.txt`
- `bff/erasyntech_bff/app.py`
- `bff/erasyntech_bff/control_plane_backend.py`
- `bff/erasyntech_bff/mfa.py`
- `bff/erasyntech_bff/tryton_adapter.py`
- `bff/tests/test_bff_security_and_tryton.py`
- `bff/tests/test_oq013_totp_mfa.py`
- `bff/tests/test_phase6_multitenant_platform.py`
- `bff/tests/test_phase7_closure_security.py`
- `bff/tests/test_phase7_security_and_reliability.py`
- `bff/tests/test_tb06_multiworker_shared_state.py`
- `tryton_integration/tests/test_phase3_core_erp.py`
- `tryton_integration/tests/test_phase4_operations.py`
- `tryton_integration/tests/test_oq018_localization_and_currency.py`
- `tryton_integration/tests/test_oq019_tryton_bd_tax.py`
- `tryton_integration/tests/test_tb02_ir_queue_integration.py`
- `scripts/tb06_multiworker_benchmark.py`
- `scripts/phase7_load_benchmark.py`
- `scripts/oq017_pitr_drill.py`
- `planning/implementation/TRYTON-8.0-VERSION-AND-PACKAGE-LOCK.md`
- Possibly `platform/pyproject.toml` **only if** D1/D3/D4 decisions change the dev-extra/lock relationship — otherwise unchanged (design mirrors it).
- Possibly `.gitignore` (only for the `!.env.example` negation if `.env.example` files are created, and/or `tryton-dev` template exceptions) — requires its own approval; **not** modified by this design.

**Explicitly NOT to be modified in that phase (without separate security/migration approval):** `platform/erasyntech_control/sql/*.sql` applied migrations (checksum ledger, §5.3) — including the 8.2.4 comment in `sql/002`; Tryton 8.2 research documents (annotate by new doc, don't rewrite history); `frontend/package.json` / `frontend/pnpm-lock.yaml` (pnpm workflow preserved).

## Appendix A — Every Tryton 8.2 reference: per-file inventory

Scan: lines containing both `8.2` and `Tryton` (case-insensitive) across tracked + untracked text files at design time, excluding lockfiles, `node_modules`, venvs and caches: **1151 lines in 79 files**. Every file is listed below with occurrence count and first line number, so each reference is locatable; classes per §5.3 (A/B provisional research + docs URLs · C load-bearing code/config · D decision-open/status docs).

| File | Lines | First | Class |
|---|---:|---:|---|
| `AUDIT-FINDINGS.txt` | 6 | 177 | B — derivative/evidence report references (incl. G excerpts) |
| `FINAL-TASK2.8-STATUS.txt` | 1 | 9 | B — derivative/evidence report references (incl. G excerpts) |
| `completion-report-phase2-task2.10.txt` | 13 | 42 | B — derivative/evidence report references (incl. G excerpts) |
| `completion-report-phase2-task2.7.2.txt` | 3 | 95 | B — derivative/evidence report references (incl. G excerpts) |
| `completion-report-phase2-task2.8.txt` | 27 | 37 | B — derivative/evidence report references (incl. G excerpts) |
| `exec.txt` | 2 | 48 | B — derivative/evidence report references (incl. G excerpts) |
| `exec_full.txt` | 2 | 48 | B — derivative/evidence report references (incl. G excerpts) |
| `industry_tables.txt` | 1 | 199 | B — derivative/evidence report references (incl. G excerpts) |
| `mod_detail.txt` | 1 | 2 | B — derivative/evidence report references (incl. G excerpts) |
| `mod_details.txt` | 3 | 153 | B — derivative/evidence report references (incl. G excerpts) |
| `planning/database-design/DATABASE-DESIGN-FOUNDATION-AND-DATA-OWNERSHIP.md` | 35 | 8 | D — compatibility research; keeps version decision open (OQ-007) |
| `planning/database-design/DATABASE-DOMAIN-AND-ENTITY-CLASSIFICATION.md` | 23 | 7 | D — compatibility research; keeps version decision open (OQ-007) |
| `planning/database-design/DATABASE-VERSION-COMPATIBILITY-ANALYSIS.md` | 60 | 7 | D — compatibility research; keeps version decision open (OQ-007) |
| `planning/database-design/ENTITY-RELATIONSHIP-AND-DATA-INTEGRITY-ANALYSIS.md` | 14 | 9 | D — compatibility research; keeps version decision open (OQ-007) |
| `planning/implementation/ERASYNTECH-NATIVE-TRYTON-AND-CUSTOM-WEBSITE-DEVELOPMENT-ROADMAP.md` | 1 | 43 | D — status/decision docs (OQ-007 history / provisional wording) |
| `planning/implementation/GIT-STAGING-READINESS-REVIEW.md` | 3 | 158 | D — status/decision docs (OQ-007 history / provisional wording) |
| `planning/implementation/MASTER-IMPLEMENTATION-STATUS.md` | 1 | 27 | D — status/decision docs (OQ-007 history / provisional wording) |
| `planning/implementation/MASTER-PROJECT-OWNER-DECISION-PACKAGE.md` | 6 | 63 | D — status/decision docs (OQ-007 history / provisional wording) |
| `planning/implementation/NATIVE-TRYTON-MODULE-INVENTORY-AND-EVIDENCE-MATRIX.md` | 30 | 5 | D — status/decision docs (OQ-007 history / provisional wording) |
| `planning/implementation/PHASE-3-DEPENDENCY-AND-ACTIVATION-REPORT.md` | 1 | 33 | D — status/decision docs (OQ-007 history / provisional wording) |
| `planning/implementation/TRYTON-INTEGRATION-AND-API-ARCHITECTURE.md` | 1 | 22 | D — status/decision docs (OQ-007 history / provisional wording) |
| `planning/module-planning/ACTIVATION-DEPENDENCY-GRAPH-V2.md` | 45 | 56 | A/B — provisional 8.2/8.2.4 research baseline + docs.tryton.org/8.2 references |
| `planning/module-planning/ACTIVATION-DEPENDENCY-GRAPH.md` | 4 | 54 | A/B — provisional 8.2/8.2.4 research baseline + docs.tryton.org/8.2 references |
| `planning/module-planning/CENTRAL-CONTROL-DB-ENTITLEMENT-SCHEMA.md` | 2 | 111 | A/B — provisional 8.2/8.2.4 research baseline + docs.tryton.org/8.2 references |
| `planning/module-planning/COMMON-ERP-MODULE-CATALOG-AND-CLASSIFICATION.md` | 45 | 39 | A/B — provisional 8.2/8.2.4 research baseline + docs.tryton.org/8.2 references |
| `planning/module-planning/EVIDENCE-STANDARDS.md` | 6 | 26 | A/B — provisional 8.2/8.2.4 research baseline + docs.tryton.org/8.2 references |
| `planning/module-planning/EVIDENCE-TRACEABILITY-MATRIX.md` | 47 | 13 | A/B — provisional 8.2/8.2.4 research baseline + docs.tryton.org/8.2 references |
| `planning/module-planning/INDEPENDENT-AUDIT-REPORT.md` | 30 | 9 | A/B — provisional 8.2/8.2.4 research baseline + docs.tryton.org/8.2 references |
| `planning/module-planning/INDUSTRY-PACKAGE-DEFINITIONS.md` | 1 | 222 | A/B — provisional 8.2/8.2.4 research baseline + docs.tryton.org/8.2 references |
| `planning/module-planning/INDUSTRY-SPECIFIC-MODULE-PLANNING.md` | 28 | 83 | A/B — provisional 8.2/8.2.4 research baseline + docs.tryton.org/8.2 references |
| `planning/module-planning/MOD-ID-CLASSIFICATION-RECONCILIATION.REPORT.md` | 3 | 105 | A/B — provisional 8.2/8.2.4 research baseline + docs.tryton.org/8.2 references |
| `planning/module-planning/MOD-ID-DEPENDENCY-VIEW.md` | 9 | 117 | A/B — provisional 8.2/8.2.4 research baseline + docs.tryton.org/8.2 references |
| `planning/module-planning/MOD-ID-TRYTON-MAPPING.md` | 3 | 8 | A/B — provisional 8.2/8.2.4 research baseline + docs.tryton.org/8.2 references |
| `planning/module-planning/MODULE-ACTIVATION-RULES-V2.md` | 21 | 42 | A/B — provisional 8.2/8.2.4 research baseline + docs.tryton.org/8.2 references |
| `planning/module-planning/MODULE-DEPENDENCY-MATRIX.md` | 1 | 31 | A/B — provisional 8.2/8.2.4 research baseline + docs.tryton.org/8.2 references |
| `planning/module-planning/PHASE-4-NEXT-TASK.REPORT.md` | 2 | 8 | A/B — provisional 8.2/8.2.4 research baseline + docs.tryton.org/8.2 references |
| `planning/module-planning/PROJECT-OWNER-DECISION-BRIEFING-FINAL-VERIFICATION.md` | 9 | 6 | A/B — provisional 8.2/8.2.4 research baseline + docs.tryton.org/8.2 references |
| `planning/module-planning/PROJECT-OWNER-DECISION-BRIEFING-FINAL.md` | 27 | 12 | A/B — provisional 8.2/8.2.4 research baseline + docs.tryton.org/8.2 references |
| `planning/module-planning/PROJECT-OWNER-DECISION-PACKAGE-REVISION-REPORT.md` | 21 | 113 | A/B — provisional 8.2/8.2.4 research baseline + docs.tryton.org/8.2 references |
| `planning/module-planning/PROJECT-OWNER-DECISION-PACKAGE.md` | 26 | 13 | A/B — provisional 8.2/8.2.4 research baseline + docs.tryton.org/8.2 references |
| `planning/module-planning/RESEARCH-SCOPE-DEFINITION.md` | 6 | 19 | A/B — provisional 8.2/8.2.4 research baseline + docs.tryton.org/8.2 references |
| `planning/module-planning/TASK-4.4-STEP1-INVESTIGATION-REPORT.md` | 2 | 116 | A/B — provisional 8.2/8.2.4 research baseline + docs.tryton.org/8.2 references |
| `planning/module-planning/TASK-4.4-STEP3-CLOSURE-RECORD.md` | 13 | 56 | A/B — provisional 8.2/8.2.4 research baseline + docs.tryton.org/8.2 references |
| `planning/module-planning/TASK-4.4-STEP3-SPECIFICATION-PROPOSAL.md` | 18 | 8 | A/B — provisional 8.2/8.2.4 research baseline + docs.tryton.org/8.2 references |
| `planning/module-planning/TRYTON-DEPENDS-EVIDENCE-LOG.md` | 33 | 1 | A/B — provisional 8.2/8.2.4 research baseline + docs.tryton.org/8.2 references |
| `planning/module-planning/VALIDATION-CATALOGUE.md` | 5 | 26 | A/B — provisional 8.2/8.2.4 research baseline + docs.tryton.org/8.2 references |
| `platform/erasyntech_control/sql/002_module_registry_and_entitlements.sql` | 1 | 8 | C — load-bearing SQL comment (tracked migration) |
| `research/architecture/ADR-003-DECISION-READINESS-REVIEW.md` | 4 | 46 | A/B — provisional 8.2/8.2.4 research baseline + docs.tryton.org/8.2 references |
| `research/architecture/API-AND-INTEGRATION-ARCHITECTURE-RESEARCH.md` | 42 | 6 | A/B — provisional 8.2/8.2.4 research baseline + docs.tryton.org/8.2 references |
| `research/architecture/APPLICATION-SERVER-TOPOLOGY-RESEARCH.md` | 19 | 47 | A/B — provisional 8.2/8.2.4 research baseline + docs.tryton.org/8.2 references |
| `research/architecture/ARCHITECTURE-CONSOLIDATION-AND-CONSISTENCY-REVIEW.md` | 8 | 77 | A/B — provisional 8.2/8.2.4 research baseline + docs.tryton.org/8.2 references |
| `research/architecture/HIGH-AVAILABILITY-AND-DISASTER-RECOVERY-RESEARCH.md` | 23 | 6 | A/B — provisional 8.2/8.2.4 research baseline + docs.tryton.org/8.2 references |
| `research/architecture/PHASE-2-INDEPENDENT-ARCHITECTURE-AUDIT.md` | 34 | 88 | A/B — provisional 8.2/8.2.4 research baseline + docs.tryton.org/8.2 references |
| `research/architecture/PHASE-2-RESEARCH-FREEZE-RECORD.md` | 2 | 21 | A/B — provisional 8.2/8.2.4 research baseline + docs.tryton.org/8.2 references |
| `research/architecture/SCALABILITY-AND-PERFORMANCE-ARCHITECTURE-RESEARCH.md` | 35 | 6 | A/B — provisional 8.2/8.2.4 research baseline + docs.tryton.org/8.2 references |
| `research/architecture/SECURITY-ARCHITECTURE-RESEARCH.md` | 63 | 6 | A/B — provisional 8.2/8.2.4 research baseline + docs.tryton.org/8.2 references |
| `research/architecture/SYSTEM-AND-TENANT-ARCHITECTURE-RESEARCH.md` | 30 | 99 | A/B — provisional 8.2/8.2.4 research baseline + docs.tryton.org/8.2 references |
| `research/graphify/GRAPHIFY-CAPABILITY-RESEARCH.md` | 3 | 81 | A/B — provisional 8.2/8.2.4 research baseline + docs.tryton.org/8.2 references |
| `research/tryton/TRYTON-CAPABILITY-RESEARCH.md` | 110 | 7 | A/B — provisional 8.2/8.2.4 research baseline + docs.tryton.org/8.2 references |
| `sec73.txt` | 2 | 5 | B — derivative/evidence report references (incl. G excerpts) |
| `sec81.txt` | 1 | 1 | B — derivative/evidence report references (incl. G excerpts) |
| `section9.txt` | 1 | 38 | B — derivative/evidence report references (incl. G excerpts) |
| `task41_summary.txt` | 4 | 2 | B — derivative/evidence report references (incl. G excerpts) |
| `temp_common.txt` | 6 | 39 | B — derivative/evidence report references (incl. G excerpts) |
| `temp_common2.txt` | 8 | 27 | B — derivative/evidence report references (incl. G excerpts) |
| `temp_common4.txt` | 1 | 43 | B — derivative/evidence report references (incl. G excerpts) |
| `temp_common6.txt` | 5 | 10 | B — derivative/evidence report references (incl. G excerpts) |
| `temp_industry.txt` | 2 | 83 | B — derivative/evidence report references (incl. G excerpts) |
| `temp_industry12.txt` | 3 | 85 | B — derivative/evidence report references (incl. G excerpts) |
| `temp_industry2.txt` | 3 | 59 | B — derivative/evidence report references (incl. G excerpts) |
| `temp_industry3.txt` | 3 | 34 | B — derivative/evidence report references (incl. G excerpts) |
| `temp_oq.txt` | 4 | 17 | B — derivative/evidence report references (incl. G excerpts) |
| `temp_tryton.txt` | 32 | 7 | A/B — provisional 8.2/8.2.4 research baseline + docs.tryton.org/8.2 references |
| `temp_tryton2.txt` | 3 | 20 | A/B — provisional 8.2/8.2.4 research baseline + docs.tryton.org/8.2 references |
| `temp_tryton3.txt` | 20 | 1 | A/B — provisional 8.2/8.2.4 research baseline + docs.tryton.org/8.2 references |
| `temp_tryton_depends.txt` | 21 | 2 | A/B — provisional 8.2/8.2.4 research baseline + docs.tryton.org/8.2 references |
| `temp_tryton_module.txt` | 12 | 13 | A/B — provisional 8.2/8.2.4 research baseline + docs.tryton.org/8.2 references |
| `temp_tryton_s5.txt` | 4 | 16 | A/B — provisional 8.2/8.2.4 research baseline + docs.tryton.org/8.2 references |
| `verify_proposal.py` | 1 | 36 | C — check-string in excluded J script |

## Appendix B — Method, verification and safety statement

- Method: AST import analysis (top-level and lazy, with line numbers) of all `.py` under `bff/`, `tryton_integration/`, `platform/`; read-only parsing of `.dist-info/METADATA` in existing venvs for version/dependency evidence; full-text scans for Tryton 8.0/8.2 references; `git check-ignore` for the tryton-dev lock location. No project code, tests, scripts, pip, or database was executed.
- This design is expected to be the only new untracked file from this task (`planning/implementation/BFF-TRYTON-DEPENDENCY-READINESS-DESIGN.md`); post-creation Git counts are reported to the requester (baseline at design start: 15 modified, 408 untracked, 0 staged).
- **Safety:** design/documentation only. No source, manifest, lockfile, CI, frontend, or `.gitignore` file was created or modified by this task other than this document; nothing was installed/upgraded/uninstalled; no deployment/staging/database/AWS/infrastructure script was run; no Git add/commit/reset/clean/checkout/delete was performed; no secret/credential/DSN values are printed (CI credential literals and local admin-pass contents were not reproduced — the latter not even read); Phase 8 is not approved; this design is not implementation authorization.
