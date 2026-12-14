# Erasyntech ERP — GATE-1 AUTH-2 Limited Execution Authorization Record (Proposal — NOT AUTHORIZED)

- Record date (machine): 2026-12-10. **AUTH-2 remains NOT AUTHORIZED until the Owner explicitly signs the relevant block(s) in §9. AUTH-1 remains NOT GRANTED. AUTH-6: OPEN. AUTH-7: OPEN. Phase 8: NOT AUTHORIZED.**
- Purpose: an approval-ready authorization package for the limited AUTH-2 G0 lockfile-generation proof in a disposable D: sandbox — **and nothing beyond it**. This record itself executes nothing, creates no sandbox, accesses no network/index, and installs nothing.
- Inputs: action plan Workstream A; specification §6 (G0/A-L criteria); blocker review U-1/U-2 (hash completeness, dateutil conflict); readiness report (AUTH-2 OPEN); limited-proof proposal §§3/8.1 (blank AUTH-2 block); governance reconciliation (AUTH-1 scope ambiguity — this record therefore seeks *separate* AUTH-2 blocks rather than treating any prior instruction as AUTH-2 coverage); live read-only prerequisite checks (§2).

## 1. Executive recommendation

Approve **Block A (G0 generator proof, platform-first) + Block C (sandbox/network) + Block E (evidence/cleanup)** as the minimum viable first step; approve **Block B (full three-package sandbox lock generation + combined install)** only together with A/C/E (B without A repeats the original find-failure mistake in lock form: generation tooling unproven). Block D (lockfile protection) should be approved alongside A+B — it is zero-risk read-only fingerprinting. Block F (optional Windows cross-check) is genuinely optional and separable. **No block authorizes writing any lockfile into the repository** — proof locks live and die in the sandbox; placing real locks + switching CI to `--require-hashes` is a later step needing its own approval (Block B's follow-up, §5.3).

## 2. Read-only prerequisite evidence (verified today without starting WSL, installing, or network access)

| # | Item | Status | Evidence |
|---|---|---|---|
| 1 | WSL `Ubuntu-ERP` availability | **VERIFIED (exists, stopped)** | `wsl -l -v` (diagnostic only, distro not started): `Ubuntu` (default, stopped, v2), `Ubuntu-ERP` (stopped, v2), `docker-desktop` (stopped, v2) |
| 2 | Python 3.11 inside WSL | **UNVERIFIED** | Cannot be checked without starting the distro (prohibited for this record). Becomes precondition check P-1 at execution start (§4) — if absent, stop-and-report per Block A stop conditions; Windows generation is **not** a silent substitute for canonical Linux generation |
| 3 | Python/pip versions (host) | **VERIFIED** | Windows CPython **3.11.9** (`py -3.11 --version`); existing venvs carry pip 24.0 (bundled) / setuptools 65.5.0 in the two Windows venvs (below D1 floor ≥68 — sandbox venvs must install their own tooling, §8.4 network) |
| 4 | D: free disk space | **VERIFIED ≥ gate** | `Get-PSDrive D` → **73.4 GB free** (gate: ≥15 GB at proof start, re-verified then) |
| 5 | Existing lockfiles (paths/formats/hash counts) | **VERIFIED** | `platform/requirements-lock.txt`: exists, 17 pins, UTF-8 BOM, **0 `--hash=` lines**, sha256 `7D686F46E0AB6EE2…` (16-hex prefix recorded §6). `bff/requirements-lock.txt` + `tryton_integration/requirements-lock.txt`: **absent**. Git-ignored seed `tryton-dev/requirements-tryton-8.0.lock.txt`: 51 pins, UTF-16LE, 0 hashes (prior evidence) |
| 6 | Package manifest state | **VERIFIED** | All three pyprojects exist post-implementation: `platform/pyproject.toml` sha256-prefix `2AC5E71280631D62…`, `bff/pyproject.toml` `87CA9ABE59A59D2B…`, `tryton_integration/pyproject.toml` `E0436A9F0FF5B579…` — prefixes identical to those recorded at implementation time (manifests unchanged since) |
| 7 | Linux-compatible lock generator availability | **VERIFIED capability / NOT INSTALLED** | pip-tools `pip-compile --generate-hashes` documented (official docs, accessed 2026-12-10, blocker U-1) incl. per-environment generation warning; **not present** in any existing venv (dist-info scan: no `pip_tools`/`uv`/`build` in `.venv`, `.venv-tryton`, `.venv-tryton-linux`, `platform/.venv-linux`). Must be installed into the sandbox gen-venv under Block C/D network approval |
| 8 | Package-index/network requirement | **VERIFIED required, NOT accessed for this record** | Generation + installs need PyPI HTTPS (tooling + all resolved distributions + hash metadata). No index was contacted for this record (only prior tasks' approved accesses are on record) |
| 9 | All proof data on D: | **VERIFIED feasible** | Sandbox `D:\Erasyntech-ERP-proof-sandbox\auth2-g0\` (absent today — verified); venvs/caches/temp redirected via `PIP_CACHE_DIR`/`PYTHONPYCACHEPREFIX`/`TMPDIR` into sandbox; interpreter binaries themselves are pre-existing OS tooling (not project data) |
| 10 | Existing environments untouched | **VERIFIED feasible by construction** | Proof uses fresh sandbox venvs + sandbox source copies only; protocol §6 fingerprints repo locks/manifests pre/post and stops on any delta. Existing `.venv*` are never activated for writes in the proposed commands |

## 3. Authorization boundaries (summary — formal blocks in §9)

| Block | Boundary | Grants | Does NOT grant |
|---|---|---|---|
| **A** | G0 generator proof (platform-first, sandbox-only) | Prove generator+hashes+reproducibility on the simplest package in sandbox | BFF/Tryton locks, repo writes |
| **B** | Sandbox lock generation (all 3 packages + combined install) | Generate proof locks for bff/tryton too; combined proteus-tier resolution | Placing locks in repo; CI switches |
| **C** | Shared sandbox/resources | Create/use `auth2-g0` tree, venvs, caches, copies on D: | Any repo/system paths; services |
| **D** | Existing-lockfile protection | Read-only fingerprinting + sandbox backup copies; stop-on-delta | Overwriting/regenerating repo locks |
| **E** | Evidence + cleanup | Capture evidence bundle; delete sandbox subtrees post-acknowledgement | Deleting anything in repo; copying locks into repo |
| **F** (optional) | Windows cross-platform posture check | Informational win_amd64 hash-completeness check from the Linux lock | Windows lock adoption (separate decision) |

Partial approval is supported: A without B proves the generator on platform only (executor must report BFF/Tryton unlocked honestly); B without A is **not** approvable coherently (B presupposes A's generator proof) — the approval form should be rejected as incoherent if so marked, or A+B treated as one combined signature. C/D/E are prerequisites for A/B execution and cleanup respectively; F is independently optional.

## 4. Block A detail — G0 generator proof (platform-first)

**Exact proposed commands (NOT executed; Linux/Python 3.11 canonical env — WSL Ubuntu or Ubuntu-ERP, whichever passes precondition P-1):**
```bash
SANDBOX=/mnt/d/Erasyntech-ERP-proof-sandbox/auth2-g0
export PIP_CACHE_DIR=$SANDBOX/cache/pip PYTHONPYCACHEPREFIX=$SANDBOX/cache/pycache TMPDIR=$SANDBOX/cache/tmp
python3.11 --version   # P-1: must be 3.11.x; record exact patch. Absent => STOP (do not substitute Windows generation as canonical)
df -h /mnt/d | tail -1 # P-2: >=15 GB free
mkdir -p $SANDBOX/{copies,venvs,cache,locks,logs,evidence}
cp -a /mnt/d/Erasyntech-ERP/platform/pyproject.toml $SANDBOX/copies/platform/
python3.11 -m venv $SANDBOX/venvs/gen
$SANDBOX/venvs/gen/bin/python -m pip install 'setuptools>=68' wheel pip-tools   # versions recorded; PyPI only (Block C-network)
cd $SANDBOX/copies/platform && $SANDBOX/venvs/gen/bin/pip-compile --generate-hashes --extra dev --output-file=$SANDBOX/locks/platform.lock.proof.txt pyproject.toml
python3.11 -m venv $SANDBOX/venvs/verify-platform
$SANDBOX/venvs/verify-platform/bin/pip install --require-hashes -r $SANDBOX/locks/platform.lock.proof.txt
# reproducibility: re-run the pip-compile line; diff vs first lock must be empty (documented header exemptions only, if any)
# sdist inventory: grep pip install log for 'Building wheel'/'Preparing metadata' sdist builds of binary deps (psycopg-binary has NO sdist on PyPI — wheel or fail)
```
**Pass criteria (Block A):** G0-1 canonical Linux py3.11 env recorded; G0-2 platform lock complete (all pins hashed, zero internal entries — n/a for platform beyond itself excluded); G0-3 `--require-hashes` install green in fresh venv; G0-4 zero binary-dep sdist builds; G0-5 regeneration diff empty. Any fail ⇒ stop, evidence preserved, Owner decides remediation (generator switch pip-tools→uv-as-generator-only is a *recorded alternate*, not a silent swap).

## 5. Block B detail — sandbox lock generation (all packages + combined)

### 5.1 Inputs prepared in sandbox copies only
- Copies of `bff/` and `tryton_integration/` (incl. the now-real pyprojects, byte-identical — sha256-checked against repo at copy time per §6 protocol).
- `tryton_integration/requirements-test.in` **created inside the sandbox copy only** for generation: exact `trytond_*` module pins seeded from the tryton-dev lock values (spec §6.3 list), plus `trytond==8.0.15`/`proteus==8.0.0` alignment with the pyproject `[dev]` extra. (Placing this file in the repo is a later implementation step, not part of Block B.)
- Generation constraint file (sandbox only): `python-dateutil<3.0.0` for the tryton lock (botocore cap evidence, blocker U-2) so the combined tier resolves one dateutil lineage.

### 5.2 Exact proposed commands (NOT executed)
```bash
# tryton (pyproject[dev] + test-environment inputs + dateutil constraint)
cd $SANDBOX/copies/tryton_integration && $SANDBOX/venvs/gen/bin/pip-compile --generate-hashes --extra dev --constraint $SANDBOX/locks/tryton-constraints.proof.txt --output-file=$SANDBOX/locks/tryton_integration.lock.proof.txt pyproject.toml requirements-test.in
# bff (internal deps must resolve sandbox-locally and MUST NOT enter the lock; PyPI lookup of erasyntech-* = STOP)
cd $SANDBOX/copies/bff && $SANDBOX/venvs/gen/bin/pip-compile --generate-hashes --extra dev --output-file=$SANDBOX/locks/bff.lock.proof.txt pyproject.toml
# standalone verify installs (fresh venvs, --require-hashes) for tryton and bff locks
# combined proteus-tier proof: single pip resolution of BOTH locks + editable sandbox copies in D2 order; log must show zero version overrides/reinstall churn; dateutil must land on 2.x lineage
# reproducibility: regenerate all three; diffs empty
```
- **Internal-entry rule:** grep all proof locks for `erasyntech-` → any hit = FAIL/STOP (D4 externals-only). If the generator cannot resolve BFF internal name-deps without PyPI lookup or lock emission, stop and return to Owner (candidate fallback for a later decision: externals-only `requirements.in` generation inputs — **not** invented inside the proof).

### 5.3 Boundary to later placement (explicitly NOT in Block B)
Proof locks in the sandbox are **temporary evidence artefacts**. Copying/regenerating them into `platform/requirements-lock.txt` (overwrite), `bff/requirements-lock.txt`, `tryton_integration/requirements-lock.txt`, committing `requirements-test.in`, or switching CI to `--require-hashes` each require a *separate* implementation authorization — Block B approval must not be read as covering them, exactly as AUTH-5 approval covered sandbox proof but not repo manifests (governance review lesson).

## 6. Existing-lockfile protection (Block D protocol)

| Path | sha256 (prefix, recorded 2026-12-10) | Protection rule |
|---|---|---|
| `platform/requirements-lock.txt` | `7D686F46E0AB6EE2…` | Read-only copy into sandbox `backup\` at proof start; repo file never opened for writing by any proof command; post-proof hash must match — mismatch = STOP + report (proof contamination) |
| `platform/pyproject.toml` | `2AC5E71280631D62…` | Same fingerprint protocol |
| `bff/pyproject.toml` | `87CA9ABE59A59D2B…` | Same |
| `tryton_integration/pyproject.toml` | `E0436A9F0FF5B579…` | Same |
| `bff/requirements-lock.txt`, `tryton_integration/requirements-lock.txt` | absent today | Must remain absent after proof (existence post-proof = breach unless Owner separately directed placement) |

Executor records full sha256 + `git status --porcelain` snapshot before Block A and after Block B; any delta beyond the sandbox paths = stop-condition breach (§8).

## 7. Technical acceptance criteria (consolidated)

| ID | Criterion |
|---|---|
| G0-1 | Canonical env: Linux, CPython 3.11.x recorded; generation sandbox entirely on D: |
| G0-2 | Completeness/hashes: every external direct+transitive pin present with ≥1 `--hash=sha256:` per distribution file; zero internal entries; no silent omissions (generator comments retained) |
| G0-3 | Hash-verified installs: standalone (×3) + combined tryton+bff single-resolution installs green under `--require-hashes`, zero overrides |
| G0-4 | Sdist inventory: zero sdist builds for binary deps on Linux; any sdist fallback explicitly listed (psycopg-binary must resolve to a manylinux wheel — it has no sdist) |
| G0-5 | Reproducibility: regeneration diff empty (documented exemptions only) |
| G0-6 | Cross-platform posture recorded (Block F if approved; otherwise honestly “unknown”) |
| A-L1 | All three proof locks: UTF-8 no BOM, every entry hashed |
| A-L2 | Platform lock diff vs current freeze lock reviewed pin-by-pin (in Block B evidence; placement later) |
| A-L5 | Regeneration reproduces committed-candidate locks byte-for-byte (header exemptions documented at G0) |
| D4-policy | Hash verification required in CI is *designed* (commands proven) — CI switch itself is a later authorization, not Block B |

## 8. Stop conditions, rollback, cleanup boundaries

- **Stop immediately (preserve evidence, return to Owner):** WSL python3.11 unavailable; D: free <15 GB at start or <5 GB during; PyPI unreachable; generator emits internal entries or queries PyPI for `erasyntech-*`; any hash missing/mismatched; any binary-dep sdist build on Linux; regeneration diff non-empty unexplained; combined resolution conflicts (dateutil or other); any write detected outside sandbox (repo lock/manifest sha delta, repo git-status delta beyond pre-recorded doc edits); generation >45 min/lock or install retry loops; any command requiring DB/AWS/staging/production access (none should).
- **Rollback:** repo side needs none by construction (proof never writes repo). Sandbox-side: failed venvs/locks are disposable within approved scope; a failed G0 conclusion is evidence — do not iterate past criteria silently. Repo-lock placement rollback (future step, not this authorization): revert the placement commit; prior platform freeze lock remains recoverable from git history once committed (until first commit of the new lock, the executing workspace must retain the backup copy per Block D).
- **Cleanup:** only under Block E after evidence return + Owner acknowledgement: delete `auth2-g0\` subtree (verified path), confirm D: recovery + repo git status identical to pre-proof snapshot. **Never** delete/modify anything under `D:\Erasyntech-ERP` as “cleanup”.

## 9. Separate Project Owner approval blocks (ALL BLANK — nothing approved by this record)

### Block A — AUTH-2 G0 generator proof (platform-first)
- **Exact scope:** §4 in full: Linux py3.11 generator proof on sandbox copy of platform — hashed lock generation, fresh-venv `--require-hashes` install, regeneration diff, sdist inventory. Sandbox `auth2-g0` only.
- **Permitted:** Create sandbox tree/venvs/caches; copy platform pyproject read-only into sandbox; install generator tooling (pip-tools primary) into sandbox gen-venv from PyPI (Block C/D network); generate proof lock(s) + install logs **in sandbox**.
- **Prohibited:** Any repo write; bff/tryton generation (Block B); installs into pre-existing/system venvs; uploads; DB/service operations.
- **Preconditions:** P-1 WSL python3.11 present (record patch); P-2 D: ≥15 GB free; P-3 sandbox parent absent-or-empty inventoried; P-4 §6 fingerprints recorded.
- **Stop conditions:** §8 stop list incl. internal-entry/PyPI-lookup, hash failures, sdist builds, timeouts, repo-delta detection.
- **Evidence to return:** §4 evidence bundle: verbatim commands + tool/python versions, proof lock + its sha256, install/regen logs, G0-1…G0-4 verdicts for platform.
- **Decision:** Approved / Rejected / Deferred: **APPROVED**  Scope subset (if any): **Block A — G0 generator proof only**  Owner: **Project Owner (explicit approval in this conversation)**  Date: **2026-12-10**

### Block B — AUTH-2 sandbox lock generation (all packages + combined proof)
- **Exact scope:** §5 in full: sandbox generation for tryton_integration (pyproject[dev] + sandbox-only `requirements-test.in` + `python-dateutil<3` constraint) and bff (internal-deps stop rule), standalone + combined `--require-hashes` installs, regeneration diffs. Sandbox `auth2-g0` only; proof locks never placed in repo under this block.
- **Permitted:** As Block A plus: write sandbox-only generation inputs (test.in/constraints) in copies; create additional sandbox verify venvs; editable installs **from sandbox copies** in D2 order for the combined proof.
- **Prohibited:** Repo lock placement/overwrite; CI changes; pip-compile against repo paths; resolving internal names from PyPI (stop instead); any fallback generation mechanism not listed in §5 without returning to Owner.
- **Preconditions:** Block A PASS (or Owner accepts B-without-A incoherence explicitly); §6 fingerprints recorded; dateutil constraint file present in sandbox.
- **Stop conditions:** §8 stop list incl. internal-entry emission, combined-lock conflicts/overrides, dateutil lineage ≠2.x in combined env.
- **Evidence to return:** §5 evidence: three proof locks + sha256s, combined-install log, dateutil resolution proof, G0-2/G0-3/G0-5 verdicts, A-L2 platform diff analysis.
- **Decision:** Approved / Rejected / Deferred: ______  Scope subset (if any): ______  Owner: ______  Date: ______

### Block C — Shared sandbox & resource approval
- **Exact scope:** Create/use `D:\Erasyntech-ERP-proof-sandbox\auth2-g0\` (and only it) per approved Blocks A/B/F; ≤15 GB-scale local resources; caches/temp redirected into sandbox; single-user local execution, no services/daemons.
- **Permitted:** Directory/venv/cache creation inside the named tree; read-only repo copies *from* `D:\Erasyntech-ERP` into sandbox.
- **Prohibited:** Any created project data on C: (interpreter binaries pre-exist and are not project data); any sandbox path inside the repo; shared/system-wide installs; background services.
- **Preconditions:** Fresh/absent-or-empty sandbox parent inventoried; D: ≥15 GB free recorded.
- **Stop conditions:** Pre-existing non-empty parent (report first); disk below gates; any write escaping the sandbox.
- **Evidence to return:** Pre/post disk + path inventories in evidence.
- **Decision:** Approved / Rejected / Deferred: ______  Scope subset (if any): ______  Owner: ______  Date: ______

### Block D — Existing lockfile protection & backup
- **Exact scope:** §6 protocol: sha256-fingerprint all three manifests + existing platform lock before proof; read-only backup copy of `platform/requirements-lock.txt` into sandbox; post-proof fingerprint + git-status comparison; absence check for bff/tryton locks.
- **Permitted:** Read/hash/copy (into sandbox) of the §6 files only.
- **Prohibited:** Any write to repo lockfiles/manifests; regenerating/overwriting repo locks; moving/deleting repo files.
- **Preconditions:** Fingerprint table recorded before Block A starts.
- **Stop conditions:** Any fingerprint/git-status delta attributable to the proof (stop + report; no auto-cleanup of repo).
- **Evidence to return:** Pre/post fingerprint table + git-status snapshots.
- **Decision:** Approved / Rejected / Deferred: ______  Scope subset (if any): ______  Owner: ______  Date: ______

### Block E — Evidence capture & sandbox cleanup
- **Exact scope:** §8 cleanup: after evidence return + Owner acknowledgement, delete `auth2-g0\` subtree; verify repo git status unchanged + D: space recovered. Evidence *summaries* returned to Owner survive; sandbox artefacts do not.
- **Permitted:** Recursive deletion confined to the verified sandbox subtree; read-only post-checks (git status, disk).
- **Prohibited:** Deleting/modifying anything under `D:\Erasyntech-ERP`; `git clean`; deleting evidence before acknowledgement/return.
- **Preconditions:** Evidence bundle (§§3.4/4.3 equivalents for A/B) delivered; tree inventory taken.
- **Stop conditions:** Path ambiguity or any doubt about tree contents (inventory first, stop if unclear).
- **Evidence to return:** Deletion inventory + post-cleanup git-status/disk snapshots.
- **Decision:** Approved / Rejected / Deferred: ______  Scope subset (if any): ______  Owner: ______  Date: ______

### Block F — OPTIONAL — Windows cross-platform posture check
- **Exact scope:** Informational only: attempt `--require-hashes` install of the Linux-generated proof lock(s) in a fresh Windows py3.11 sandbox venv and record pass/fail per binary package (psycopg-binary, lxml, argon2-cffi-bindings…). No Windows lock is created or adopted under this block.
- **Permitted:** Sandbox Windows venv + PyPI downloads into sandbox cache only.
- **Prohibited:** Treating a Windows pass/fail as authorization to adopt/waive Windows locks (separate decision); any repo write.
- **Preconditions:** Block B complete (Linux proof locks exist in sandbox).
- **Stop conditions:** Windows install failure is *data*, not a stop for A/B verdicts — record and continue.
- **Evidence to return:** Per-package platform-hash table (present/absent in Linux lock) feeding the A-L3 posture record.
- **Decision:** Approved / Rejected / Deferred: ______  Scope subset (if any): ______  Owner: ______  Date: ______

## 10. Out-of-scope activities (explicit)

Actual project lockfile creation/overwrite/regeneration in the repository; CI workflow changes or runs; source/manifest/`.gitignore`/frontend modifications in the repo; import renames; Tryton/Proteus upgrades; database provisioning or any DB operation (neither proof needs a database); AWS/IAM/KMS; staging/production operations; tenant provisioning; git staging/commit/reset/clean/checkout/revert; AUTH-6/AUTH-7 execution; Phase 8. Placing proof locks into the repo and switching CI to `--require-hashes` require a *separate later* authorization (§5.3) — Blocks A/B do not cover them.

## 11. Final authorization statement

**AUTH-2 remains NOT AUTHORIZED.** This record is a proposal package only: no block above is pre-filled as APPROVED, no sandbox exists, no installer/generator was run, and no network/index access was made for this record. AUTH-1 remains NOT GRANTED (this package, if signed, authorizes only the sandbox proofs named — it does not cure the AUTH-1 FAIL for general implementation, and the governance review's ratification items remain separate). AUTH-6 and AUTH-7 remain OPEN and are not advanced by signing Blocks A–F. Phase 8 remains NOT AUTHORIZED.

## Appendix — Evidence inspected & unresolved prerequisites

- Read: action plan (Workstream A/§11/§15 GATE-2), specification (§6 G0, §11 A-L, §12 AUTH-2 line 311), blocker review (U-1/U-2), readiness report (AUTH-2 OPEN), limited-proof proposal (§3 AUTH-2 plan, §8.1 blank block), governance reconciliation (chronology/G-1…G-5), decision record (D4 modified text, D1/D2/D3/D5). Live read-only checks: git status (15M/425??/0 staged at drafting end), `wsl -l -v` distro list (all stopped), Windows py3.11.9, D: free 73.4 GB, lockfile existence/hash counts (platform 0 hashes; bff/tryton absent), manifest sha256 prefixes (§6), pip-tools absence in inventoried venvs, sandbox absence. No WSL distro was started, no index contacted, nothing installed or generated for this record.
- Unresolved until execution: WSL python3.11 presence (P-1); generator behaviour on BFF internal name-deps (stop rule §5.2); cross-platform hash completeness (G0-6/Block F); combined-lock resolution incl. dateutil lineage (G0-3); platform lock pin-drift on hashed regeneration (A-L2 review).
