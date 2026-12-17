# Erasyntech ERP — AUTH-5 Package Discovery Proof Report

## Authorization reference

- **Authorization:** Explicit Project Owner approval received 2026-12-10 for **AUTH-5 only** (package discovery / `package-dir` proof), recorded *before execution* in `planning/implementation/LIMITED-DEPENDENCY-PROOF-AUTHORIZATION-PROPOSAL.md` §8.2 (AUTH-5 execution — APPROVED, fallback election: **proof-first only**), §8.3 (shared sandbox/resources — APPROVED for the auth5-discovery subtree), §8.4 (network/package-index — APPROVED for sandbox environments), §8.5 (cleanup — APPROVED for the auth5-discovery subtree after evidence collection).
- **Not authorized:** AUTH-2 (§8.1 remained blank — no G0/lock-generation/pip-compile activity occurred), AUTH-1 (master implementation authorization still NOT GRANTED), Phase 8 (NOT AUTHORIZED). No fallback layout was pre-authorized or executed.
- **Sandbox used (exact):** `D:\Erasyntech-ERP-proof-sandbox\auth5-discovery\` — created for this proof, removed at cleanup (§Cleanup). The shared parent `D:\Erasyntech-ERP-proof-sandbox\` remains as an empty directory (only the authorized `auth5-discovery` subtree was deleted).

## Verdict summary

| Criterion | Platform | BFF | Tryton integration | Overall |
|---|---|---|---|---|
| D-1 Discovery exactness | **PASS** | NOT RUN (stopped) | **FAIL** | **FAIL** |
| D-2 Wheel contents | **PASS** | NOT RUN (stopped) | **FAIL** (empty wheel) | **FAIL** |
| D-3 Wheel metadata | PASS | NOT RUN | PASS (fields correct; empty `top_level.txt` counted under D-1/D-2) | PASS* |
| D-4 Import from artifacts | NOT EXECUTED (stop rule) | NOT EXECUTED | NOT EXECUTED | **FAIL** (unproven) |
| D-5 Repo purity | PASS | PASS | PASS | **PASS** |

**Overall AUTH-5 verdict: FAIL (proof-first negative result).** The approved `package-dir` mapping as specified (spec §5.2 + `namespaces=false`) does **not** produce a non-empty `tryton_integration` distribution: setuptools resolves `packages=[]` and builds a metadata-only wheel. Platform discovery/build fully passes. Per the approved fallback policy the proof **stopped at the failure point** — no alternative mapping was tried, no BFF wheel was built, and no import verification was executed. A fallback now requires a new Project Owner decision (§Fallback requirements).

## Environment and tool versions

- Host: Windows, CPython **3.11.9** (`py -3.11 --version`; interpreter binary is pre-existing OS tooling — all created proof data lived under the D: sandbox: venvs, pip cache (`PIP_CACHE_DIR`), pycache prefix, temp, copies, wheels).
- Sandbox discovery venv: Python 3.11.9, pip 24.0 (bundled; not upgraded), **setuptools 84.2.1**, **wheel 0.48.0** (installed from PyPI into the sandbox venv only, under the §8.4 network approval; bundled setuptools 65.5.0 was replaced *inside the sandbox venv only*).
- **Recorded deviation from proposal §4.2:** the proposal's command block was written in WSL/bash form with canonical `python3.11` in WSL. WSL Ubuntu distros exist but their Python 3.11 availability was unverified, and starting a distro was unnecessary: commands were executed as faithful PowerShell equivalents on Windows CPython 3.11.9 (same interpreter line as all evidenced venvs). Setuptools discovery/`package-dir` semantics and pure-wheel (`py3-none-any`) contents are platform-independent, so this does not affect the verdict; it is recorded here for audit completeness. No AUTH-2 (Linux-canonical lock generation) claim is made or affected.
- Preconditions verified before execution: D: free **73.4 GB** (gate ≥15 GB); sandbox path absent (fresh tree); no pre-existing project venv touched or reused.

## Commands executed (verbatim semantics; PowerShell session env `PIP_CACHE_DIR`/`PYTHONPYCACHEPREFIX`/`TEMP`/`TMP` all redirected into `auth5-discovery\cache\` for every command)

1. Recorded approvals in the proposal (§§8.2–8.5 filled; §8.1 left blank) — *before* any proof step.
2. `New-Item` sandbox tree (`copies\`, `venvs\`, `wheels\`, `evidence\`, `neutral\`, `cache\{pip,pycache,tmp}`) on D:.
3. `py -3.11 <sandbox>\evidence\setup_copies.py` — read-only copies of repo `platform/`, `bff/`, `tryton_integration/` into sandbox (excluding `__pycache__`, `.pytest_cache`, `*.egg-info`, `.venv*`, `*.pyc`); wrote **proof pyprojects into sandbox copies only**: bff and tryton_integration from spec §5.3/§5.2 with `namespaces = false` added under `[tool.setuptools.packages.find]`; platform copy kept the repo pyproject as-is. Repo verified untouched immediately after (15 M / 415 ??, no `bff/pyproject.toml`, no `tryton_integration/pyproject.toml` in repo).
4. `py -3.11 -m venv <sandbox>\venvs\discovery`; `<venv>\python.exe -m pip install --upgrade "setuptools>=68" wheel` → setuptools 84.2.1, wheel 0.48.0 (+packaging 26.4).
5. `<venv>\python.exe <sandbox>\evidence\probe_discovery.py` (Setuptools `PackageFinder`/`PEP420PackageFinder` static probe).
6. `<venv>\python.exe -m pip wheel --no-deps --no-build-isolation -w <sandbox>\wheels <sandbox>\copies\platform` → **success** (exit 0).
7. `<venv>\python.exe -m pip wheel --no-deps --no-build-isolation -w <sandbox>\wheels <sandbox>\copies\tryton_integration` → **build exit 0 but empty wheel** (see evidence) → **STOP per fallback policy** (step 8–9 below not executed).
8. Read-only evidence inspections: `zipfile -l` listings for both wheels; METADATA/`top_level.txt`/`WHEEL` extraction; `setuptools.config.pyprojecttoml.read_configuration` parse of the sandbox tryton proof pyproject; `PackageFinder.find(where=<tryton copy>, include=('tryton_integration*',))` re-check (= `[]`).
9. **Not executed (stop rule):** BFF wheel build; editable installs; wheel installs into an import-check venv; neutral-cwd import smoke; any alternative `package-dir`/layout configuration.
10. Cleanup: inventory (2,116 files, 31.3 MB), path-verified `Remove-Item -Recurse -Force` of exactly `D:\Erasyntech-ERP-proof-sandbox\auth5-discovery`, post-checks (path absent, D: free back to 73.4 GB, repo git status unchanged).

**No AUTH-2 activity occurred at any point:** no `pip-compile`, no lockfile generation, no generator tooling installed.

## Package discovery results

Static probe (step 5, sandbox copies):

- platform `PackageFinder` → `['erasyntech_control']` ✅; `PEP420PackageFinder` → `['erasyntech_control', 'erasyntech_control.sql']` (sql dir has no `__init__.py` — namespace-scan artefact; harmless for platform whose existing config already builds correctly, see wheel below).
- bff `PackageFinder` → `['erasyntech_bff']` ✅; PEP420 → `['erasyntech_bff']` ✅; `tests/` has no `__init__.py` in all copies ✅.
- tryton_integration `PackageFinder` → **`[]`**; `PEP420PackageFinder` → **`[]`**; copy root *does* contain `__init__.py` (`root_has_init=True`), `tests` does not. The finders scan *subdirectories* of `where`; the package **is** `where` itself, so nothing matches `include=['tryton_integration*']`.

Config-layer root cause (step 8): `read_configuration` on the sandbox tryton proof pyproject resolves to `{'package-dir': {'tryton_integration': '.'}, 'packages': [], ...}` — with the specified find config, setuptools computes an **empty package list**; the `{"tryton_integration": "."}` mapping alone does not make the finder return the root package. The wheel build faithfully produced a metadata-only distribution from that empty list.

## Wheel contents and metadata

**Platform wheel** `erasyntech_control-0.1.0-py3-none-any.whl` (51,182 bytes) — exact intended contents, no `tests/`, no caches:

- Files: `erasyntech_control/` — `__init__.py`, `admin.py`, `config.py`, `entitlements.py`, `errors.py`, `lifecycle.py`, `localization.py`, `migrations.py`, `models.py`, `modules.py`, `provisioning.py`, `repositories.py`, `resolution.py`, `retention.py`, `secrets.py`, `validation.py`, plus `sql/001…sql`, `002…sql`, `003…sql`, `004…sql` (package-data works) + dist-info (METADATA/WHEEL/top_level.txt/RECORD).
- METADATA: `Name: erasyntech-control`, `Version: 0.1.0`, `Requires-Python: >=3.11`, `Requires-Dist: boto3>=1.34`, `psycopg[binary]>=3.1`, `tzdata`, extra `dev` (`pytest>=8`). `top_level.txt` = `erasyntech_control`.

**Tryton wheel** `erasyntech_tryton_integration-0.1.0-py3-none-any.whl` (**1,301 bytes — empty**) — contains *only* dist-info (`METADATA`, `WHEEL`, `top_level.txt` = `'\n'`/empty, `RECORD`); **zero module files**. METADATA fields themselves are correct (`Name: erasyntech-tryton-integration`, `Version: 0.1.0`, `Requires-Python: >=3.11`, `Requires-Dist: trytond==8.0.15`, dev extra `pytest>=8`, `proteus==8.0.0`, `psycopg[binary,pool]>=3.1`) — the failure is purely package discovery (`packages=[]`), not metadata transcription.

**BFF wheel:** not built (stop rule, §4.5 of the proposal). Static probe indicated `['erasyntech_bff']` would be discovered, but this report makes **no** build claim for BFF.

## Import verification

**Not executed** for any package: the stop rule (§4.5) halted the proof at the tryton discovery failure before editable/wheel installs and neutral-cwd imports. Installed-artifact importability is therefore **unproven** (D-4 FAIL), including for platform whose wheel contents are correct. No import was attempted from repo paths at any point.

## D-1 … D-5 acceptance criteria — PASS/FAIL

- **D-1 Discovery exactness — FAIL.** Platform `['erasyntech_control']` ✅; BFF static probe `['erasyntech_bff']` (build not run); **tryton `[]` ≠ `['tryton_integration']`** ❌.
- **D-2 Wheel contents — FAIL.** Platform wheel exact (modules + sql package-data, no tests/caches) ✅; **tryton wheel contains no package files at all** ❌; BFF not built.
- **D-3 Wheel metadata — PASS\*.** Both built wheels' METADATA match spec §5 (names, 0.1.0, `>=3.11`, requires-dist/extras). Asterisk: tryton `top_level.txt` is empty — counted as part of the D-1/D-2 failure, not double-counted here.
- **D-4 Import from artifacts — FAIL (not executed).** Stop rule pre-empted editable/wheel installs and neutral-cwd imports; no claim made.
- **D-5 Repo purity — PASS.** Repo copies were read-only sources; proof manifests existed only in sandbox copies; `git status` identical before/after proof steps (15 modified / 415 untracked at proof start and end; no `bff/pyproject.toml` or `tryton_integration/pyproject.toml` created in repo); no repo egg-info/pycache writes attributable to the proof (all builds/installs ran from sandbox copies with caches redirected into the sandbox).

## Full error evidence for the failure

No exception was raised by the build (exit 0) — the failure is a silent empty discovery, evidenced by: (1) probe output `tryton_integration(where=.) PackageFinder… = []` and `PEP420PackageFinder… = []` with `root_has_init=True`; (2) parsed config `{'package-dir': {'tryton_integration': '.'}, 'packages': [], 'include-package-data': True, 'py-modules': None}`; (3) direct re-check `PackageFinder.find(where=<tryton copy>, include=('tryton_integration*',)) = []`; (4) wheel listing showing only the 4 dist-info files (1,301 bytes) vs platform wheel's 20 package/data files (51,182 bytes). Full pip build log tail: `Successfully built erasyntech-tryton-integration` / `Created wheel … size=1301` — a green build of an empty distribution, which is precisely why content inspection (D-2) is a criterion.

## Fallback requirements (separate Project Owner approval required — none executed)

The proof-first election means the following need a **new** Owner decision before any retry; none was attempted here:

1. **Explicit package list** — e.g. `[tool.setuptools] packages = ["tryton_integration"]` alongside the existing `package-dir` mapping (smallest change; still no source move).
2. **Root-level pyproject** for tryton_integration only (recipe in design §5.2 fallback (a)).
3. **Src-layout move** of `tryton_integration/` sources (largest blast radius; touches import paths everywhere — design §5.2 fallback (b)).

Root-cause note for that decision: the specified combination (find `where=["."]` + `include=["tryton_integration*"]` + `package-dir={"tryton_integration": "."}`) resolves to `packages=[]` because the finder enumerates *subdirectories* of `where` while the package directory **is** `where`. Any fallback must be proven with the same D-1…D-5 criteria in a fresh sandbox under fresh authorization.

## Cleanup result

- Pre-cleanup inventory: `auth5-discovery\` = 2,116 files, 31.3 MB (copies, 2 venvs, wheels, caches, logs/scripts in `evidence\`).
- Path resolved and verified equal to the exact authorized target, then `Remove-Item -Recurse -Force` executed: **removed successfully**; `Test-Path` = False; parent `D:\Erasyntech-ERP-proof-sandbox\` remains as an empty directory (outside the authorized subtree — left in place, disclosed here); D: free space back to **73.4 GB**.
- No file outside the exact sandbox path was deleted or modified. Evidence necessary for audit is preserved in this report (commands, listings, metadata, verdicts); sandbox artefacts themselves were disposable by design.

## Confirmation — actual project files not modified

- Repository source, manifests, lockfiles, CI, `.gitignore`, frontend, and migrations: **not modified** by the proof (all builds ran on sandbox copies; caches/temp redirected into the sandbox; repo pyprojects for bff/tryton_integration still do not exist — verified).
- The only repository changes in this task are documentation: the §8 approval recording in `LIMITED-DEPENDENCY-PROOF-AUTHORIZATION-PROPOSAL.md` (before execution) and this report. No import rename, no AUTH-2 activity, no Tryton upgrade, no DB/AWS/staging/production operation occurred.

## Git status before and after

- Before proof execution: **15 modified tracked, 415 untracked, 0 staged** (`git diff --cached` empty; HEAD `56ca9f4`).
- After proof + cleanup (this report being the only new file): **15 modified, 416 untracked, 0 staged** — tracked diff identical to baseline (324 insertions / 12 deletions, all pre-existing); the only changes are the two documentation files above. **Phase 8 remains NOT AUTHORIZED; AUTH-1 remains NOT GRANTED; AUTH-2 remains NOT AUTHORIZED.**
