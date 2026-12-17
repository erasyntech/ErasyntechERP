# Erasyntech ERP — Limited Dependency Implementation Authorization Proposal (AUTH-2 & AUTH-5 Proofs Only)

- Proposal date (machine): 2026-12-10
- **Document type: Project Owner Authorization Proposal. Authorization update (2026-12-10): AUTH-5 execution, shared sandbox/resources, network/package-index, and cleanup blocks (§§8.2–8.5) are APPROVED by explicit Project Owner approval for the AUTH-5 proof only. AUTH-2 (§8.1) remains NOT GRANTED. This does not authorize general dependency implementation and does not grant AUTH-1.**
- Inputs read (latest versions): `DEPENDENCY-ARCHITECTURE-IMPLEMENTATION-SPECIFICATION.md` (AUTH-2 line 311, AUTH-5 line 314, §§5–7, §11; AUTH-3/AUTH-8 now recorded APPROVED there), `DEPENDENCY-ARCHITECTURE-TECHNICAL-BLOCKER-REVIEW.md` (U-1 §3, U-3 §5, U-2 §4), `DEPENDENCY-IMPLEMENTATION-AUTHORIZATION-READINESS-REPORT.md` (AUTH-2/AUTH-5 audit sections), `DEPENDENCY-AUTH-3-AUTH-8-PROJECT-OWNER-DECISION-BRIEF.md` (decisions since recorded), `BFF-TRYTON-DEPENDENCY-PROJECT-OWNER-DECISION-RECORD.md` (D1–D10 APPROVED as policy; D4 modified hash-verified).
- Evidence method for this proposal: read-only inspection only (git status, manifest absence checks, dist-info metadata in existing venvs, disk/interpreter/WSL inventory queries). **No proof was executed, no sandbox was created, nothing was installed or generated for this proposal.**

## 1. Executive summary

- **AUTH-2 (G0 generator proof)** would demonstrate, inside a disposable D:-drive sandbox, that the approved per-package lockfiles can be generated from the proposed pyproject metadata on canonical Linux/Python 3.11, carry SHA-256 hashes for every applicable external artifact, contain zero internal editable entries, reproduce byte-identically on regeneration, and install hash-verified (`pip install --require-hashes`) — including the combined BFF+Tryton proteus-tier resolution with the `python-dateutil<3` generation constraint identified in blocker-review U-2.
- **AUTH-5 (discovery proof)** would demonstrate, on sandbox *copies* with temporary proof manifests, that setuptools discovery (with `namespaces=false`) finds exactly the intended packages for the approved layouts — including the `tryton_integration` `package-dir` mapping — builds wheels with exact contents/metadata, excludes `tests/`, and imports correctly from built/editable artifacts with no repository on `sys.path`.
- Both proofs are **local, isolated, and disposable**: all writes occur under `D:\Erasyntech-ERP-proof-sandbox\` (outside the repository); the repository is read-only input (copied, never installed-from in place). No production/staging/AWS/database service is needed — neither proof requires PostgreSQL or any running service. Network need is limited to HTTPS downloads from the public package index (generator tooling, setuptools>=68/wheel, and the packages being locked) — a separately-approved block (§8.4); offline execution is a stop condition, not a silent fallback.
- **Partial approval is supported:** AUTH-2 and AUTH-5 are independently approvable/rejectable (§8.5 matrix). Approving either or both grants **only** the listed proof steps in the sandbox — not AUTH-1, not any §9 implementation file, not CI changes, not Phase 8.

## 2. Current authorization status (exact requirements)

| Item | Exact requirement (spec §12) | Readiness verdict (current) |
|---|---|---|
| AUTH-2 | “Generator proof (G0) outcome accepted: tool + exact commands + generation environment (Linux py3.11) recorded; cross-platform hash posture (A-L3) understood.” | **OPEN** — capability evidenced (pip-tools `--generate-hashes`, per-env generation per official docs); proof unexecuted |
| AUTH-5 | “`package-dir` fallback pre-approved or proof-first accepted: if proof fails, agreed fallback (root pyproject vs src-layout move) — no silent source moves.” | **OPEN** — static simulation + setuptools docs support the mapping; no build proof; no recorded proof-first/fallback acceptance |
| AUTH-1 | Explicit implementation go-ahead | **FAIL** — unchanged by this proposal; AUTH-2/AUTH-5 proof approvals are *scoped exceptions requested*, not AUTH-1 |
| AUTH-3, AUTH-4, AUTH-8, AUTH-9 | — | PASS (recorded/approved; applications pending AUTH-1) |
| AUTH-6, AUTH-7 | — | OPEN (out of scope here; unaffected by this proposal) |

Preconditions already evidenced (2026-12-10): D: free space **73.4 GB** (C: only 5.0 GB free — reinforcing the D:-only sandbox rule); Windows Python 3.11.9 present (`py -V:3.11` → `C:\Users\…\Python311\python.exe`; existing venvs are 3.11.9); WSL2 distros exist (Ubuntu default, Ubuntu-ERP, docker-desktop — all stopped); **no** `pip-tools`/`uv`/`build` distribution was found in inventoried venv metadata, and the Windows venvs carry setuptools **65.5.0 (< the approved `>=68` floor)** — sandbox venvs must therefore install generator tooling from the index (hence §8.4 network approval). WSL-internal `python3.11` availability is **unverified** (distro not started for this proposal) and is a start-of-proof precondition check (§3.2), not an assumption.

## 3. AUTH-2 proof plan — G0 hash-verified lockfile generator proof

### 3.1 Disposable workspace and resource checks
- **Exact location:** `D:\Erasyntech-ERP-proof-sandbox\auth2-g0\` (WSL view: `/mnt/d/Erasyntech-ERP-proof-sandbox/auth2-g0/`). Sibling to, **outside**, the repository — proof artefacts can never enter git status of `D:\Erasyntech-ERP`.
- Layout: `copies\{platform,bff,tryton_integration}` (read-only source copies, §3.3 step 1), `venvs\{gen,verify-platform,verify-bff,verify-proteus}`, `cache\pip` (via `PIP_CACHE_DIR`), `locks\` (proof locks), `logs\`, `evidence\` (returned bundle).
- **Preconditions (all verified at proof start; any failure = stop, §3.6):** D: free ≥ **15 GB** (current 73.4 GB observed; budget: ≤4 venvs incl. full Tryton stack, pip cache, copies ≪ 10 GB); CPython **3.11.x** in the generation environment (WSL `python3.11` checked first; record exact patch); PyPI HTTPS reachable; sandbox parent absent-or-empty (create fresh; never reuse a pre-existing tree blindly — executor records `DIR` listing first).
- **C: drive rule:** interpreter/WSL binaries are pre-existing OS tooling (unavoidable, not project data). All *created* project data — venvs, pip cache (`PIP_CACHE_DIR` redirected), downloads, copies, locks, logs — lives under the D: sandbox. Executor sets `PIP_CACHE_DIR`, `PYTHONPYCACHEPREFIX` (to sandbox), and temp dirs (`TMPDIR`/`TEMP`) inside the sandbox for every command.

### 3.2 Generation environment
- **Canonical:** WSL2 Ubuntu, CPython 3.11.x, Linux x86_64 (matches CI target per spec §6.2). Generator tool: **pip-tools `pip-compile --generate-hashes`** (primary; official docs accessed 2026-12-10 in blocker review U-1). `uv pip compile --generate-hashes` is the alternate *only* if pip-tools fails a G0 step — switching generator mid-proof requires recording the reason in evidence (tool choice is AUTH-2's to prove, not silently swap).
- If WSL python3.11 is unavailable: **stop condition** — return to Owner (options: approve Windows generation as non-canonical evidence-only, or approve provisioning python3.11 in WSL as an expanded scope). Windows-side generation is *not* silently substituted as canonical.

### 3.3 Exact proposed commands (NOT executed; executor records verbatim + versions)
WSL/bash form (canonical). Windows PowerShell equivalents may be used only for the informational Windows comparison in step 6, with `PIP_CACHE_DIR` etc. set in-session.
```bash
# 0. Preconditions (record output into evidence/)
python3.11 --version && df -h /mnt/d | tail -1 && echo $PIP_CACHE_DIR
export SANDBOX=/mnt/d/Erasyntech-ERP-proof-sandbox/auth2-g0
export PIP_CACHE_DIR=$SANDBOX/cache/pip PYTHONPYCACHEPREFIX=$SANDBOX/cache/pycache TMPDIR=$SANDBOX/cache/tmp
mkdir -p $SANDBOX/{copies,venvs,cache,locks,logs,evidence}

# 1. Read-only source copies (exclude venvs/caches/artifacts; repo never written)
cp -a /mnt/d/Erasyntech-ERP/platform/pyproject.toml $SANDBOX/copies/platform/
cp -a /mnt/d/Erasyntech-ERP/bff $SANDBOX/copies/bff-src   # then prune: rm -rf */__pycache__ */.pytest_cache (sandbox copies only)
cp -a /mnt/d/Erasyntech-ERP/tryton_integration $SANDBOX/copies/tryton_integration-src
# Write PROOF pyprojects into sandbox copies ONLY (contents = spec §5.2/§5.3 + namespaces=false refinement from blocker U-3)
# Write tryton generation input $SANDBOX/copies/tryton_integration-src/requirements-test.in (exact module pins, spec §6.3/§3.3 of this proposal)

# 2. Generator venv (tool versions recorded into evidence/)
python3.11 -m venv $SANDBOX/venvs/gen
$SANDBOX/venvs/gen/bin/python -m pip install --upgrade pip 'setuptools>=68' wheel pip-tools
$SANDBOX/venvs/gen/bin/pip --version; $SANDBOX/venvs/gen/bin/pip-compile --version

# 3. Generate proof locks (externals only; internal editables supplied sandbox-locally and must NOT appear in outputs)
cd $SANDBOX/copies/platform && $SANDBOX/venvs/gen/bin/pip-compile --generate-hashes --extra dev --output-file=$SANDBOX/locks/platform.lock.proof.txt pyproject.toml
# tryton: pyproject[dev] + test-environment inputs; dateutil generation constraint for combined-tier compatibility (U-2)
printf 'python-dateutil<3.0.0\n' > $SANDBOX/locks/tryton-constraints.proof.txt
cd $SANDBOX/copies/tryton_integration-src && $SANDBOX/venvs/gen/bin/pip-compile --generate-hashes --extra dev --constraint $SANDBOX/locks/tryton-constraints.proof.txt --output-file=$SANDBOX/locks/tryton_integration.lock.proof.txt pyproject.toml requirements-test.in
# bff: internal deps (erasyntech-control/-tryton-integration) must resolve to sandbox copies WITHOUT entering the lock; if the generator tries the public index for them or emits entries -> STOP (see 3.6)
cd $SANDBOX/copies/bff-src && $SANDBOX/venvs/gen/bin/pip-compile --generate-hashes --extra dev --output-file=$SANDBOX/locks/bff.lock.proof.txt pyproject.toml

# 4. Hash-verified installs in FRESH venvs (one joint resolution for the proteus tier)
python3.11 -m venv $SANDBOX/venvs/verify-platform && $SANDBOX/venvs/verify-platform/bin/pip install --require-hashes -r $SANDBOX/locks/platform.lock.proof.txt
python3.11 -m venv $SANDBOX/venvs/verify-bff && $SANDBOX/venvs/verify-bff/bin/pip install --require-hashes -r $SANDBOX/locks/bff.lock.proof.txt
python3.11 -m venv $SANDBOX/venvs/verify-proteus && $SANDBOX/venvs/verify-proteus/bin/pip install --require-hashes -r $SANDBOX/locks/tryton_integration.lock.proof.txt -r $SANDBOX/locks/bff.lock.proof.txt
# then editable internal installs FROM SANDBOX COPIES in D2 order into verify-* venvs (see AUTH-5 proof for discovery-gated installs; if AUTH-5 not approved, record install of externals only and mark editable step BLOCKED-BY-AUTH5)

# 5. Reproducibility: regenerate all three locks; diff must be empty (generator header exempted only if documented at G0)
# 6. Platform-artifact inventory: for every pin, classify wheel(s) present in lock hashes by platform tag (linux x86_64 required; win_amd64 recorded informationally via PyPI JSON comparison script written in sandbox/evidence)
```
- **Internal-entry rule:** grep each proof lock for `erasyntech-` (distribution names) — any hit = FAIL (D4 externals-only). If pip-compile cannot resolve the BFF's internal name-deps without emitting them or consulting PyPI, that is a **stop-and-report** outcome for Owner decision (fallback candidates for a later decision: sandbox-local `requirements.in` externals-only generation inputs mirroring pyproject — spec §6.2 already anticipates documenting whichever mechanism G0 proves).

### 3.4 Expected output files (sandbox only)
- `locks/{platform,tryton_integration,bff}.lock.proof.txt` (hashed, UTF-8 no BOM); `locks/tryton-constraints.proof.txt`; per-command `logs/`; `evidence/g0-evidence.md` (executor-written: verbatim commands, tool/python versions, pass/fail per criterion, sdist-fallback inventory, cross-platform hash table, sha256 *of the lock files themselves*). **No lock is copied into the repository by this proof** — archival/copying is a separate instruction.

### 3.5 Pass/fail criteria
| # | Criterion | Pass | Fail |
|---|---|---|---|
| G0-1 | Generation env | Linux CPython 3.11.x recorded; D:-sandbox only | wrong env / C:-resident project data created |
| G0-2 | Completeness | Every external direct+transitive pin present with ≥1 `--hash=sha256:`; zero internal entries; no silent omission (generator “via” comments retained) | any unpinned/unhashed/internal entry |
| G0-3 | Hash-verified install | `--require-hashes` installs succeed: platform alone, bff alone, tryton+bff combined (single resolution, dateutil 2.x lineage, zero overrides in pip log) | mismatch, missing-hash platform wheel, or override churn |
| G0-4 | Sdist inventory | Zero sdist *builds* for binary deps on Linux (psycopg-binary/lxml/argon2-cffi-bindings resolve to manylinux wheels); any sdist fallback listed explicitly | unlisted sdist build of a binary package |
| G0-5 | Reproducibility | Regeneration diff empty (documented header exemptions only) | unexplained diff |
| G0-6 | Cross-platform posture | A-L3 table produced: which pins have win_amd64 wheel hashes in the Linux-generated lock (informational; determines Windows-dev deviation note) | posture unrecorded |

### 3.6 Stop conditions, rollback, cleanup (AUTH-2)
- **Stop immediately** (preserve logs/evidence, return to Owner, no improvisation): WSL python3.11 unavailable; PyPI unreachable; generator resolves internal names from PyPI or emits internal entries; disk free < 15 GB at start or < 5 GB during; any command attempts a write outside the sandbox (repo egg-info/__pycache__ creation ⇒ stop and report — do **not** `git clean`); generation exceeds 45 min/lock or install retries loop.
- **Rollback:** none needed outside sandbox (repo untouched by construction). Inside sandbox, failed venvs/locks are disposable — delete and recreate only within the same approved scope; a failed G0 *conclusion* is evidence, not something to retry past criteria silently.
- **Cleanup:** per §8.5 block — after evidence is returned and Owner acknowledges, delete `auth2-g0\` tree entirely; verify repo `git status` identical to pre-proof snapshot.

## 4. AUTH-5 proof plan — package discovery & package-dir proof

### 4.1 Disposable workspace
- **Exact location:** `D:\Erasyntech-ERP-proof-sandbox\auth5-discovery\` (WSL: `/mnt/d/Erasyntech-ERP-proof-sandbox/auth5-discovery/`), layout mirrors AUTH-2 (`copies/`, `venvs/`, `wheels/`, `logs/`, `evidence/`). Same D:-only/C:-free-space (73.4 GB observed) and `PIP_CACHE_DIR` rules as §3.1. No database/service/network-index need beyond setuptools/wheel installation into the sandbox venv (falls under the same §8.4 network block if indices are needed; `--no-build-isolation` with pre-installed `setuptools>=68`+`wheel` in the sandbox venv avoids per-build downloads).

### 4.2 Exact proposed commands (NOT executed)
```bash
export SANDBOX=/mnt/d/Erasyntech-ERP-proof-sandbox/auth5-discovery
export PIP_CACHE_DIR=$SANDBOX/cache/pip PYTHONPYCACHEPREFIX=$SANDBOX/cache/pycache TMPDIR=$SANDBOX/cache/tmp
mkdir -p $SANDBOX/{copies,venvs,wheels,logs,evidence,neutral}
# Read-only copies (prune __pycache__/.pytest_cache/*.egg-info in COPIES only)
cp -a /mnt/d/Erasyntech-ERP/platform $SANDBOX/copies/platform
cp -a /mnt/d/Erasyntech-ERP/bff $SANDBOX/copies/bff
cp -a /mnt/d/Erasyntech-ERP/tryton_integration $SANDBOX/copies/tryton_integration
# Write PROOF pyprojects into sandbox copies only, from spec §5 (+ namespaces=false refinement, blocker U-3):
#   platform: use the repo pyproject as-is (already present in copy)
#   bff/tryton_integration: proposed contents per spec §§5.2-5.3 with [tool.setuptools.packages.find] namespaces=false added
find $SANDBOX/copies -name __pycache__ -type d -prune -exec rm -rf {} + 2>/dev/null; find $SANDBOX/copies -name '*.egg-info' -maxdepth 3 -exec rm -rf {} + 2>/dev/null; true

python3.11 -m venv $SANDBOX/venvs/discovery
$SANDBOX/venvs/discovery/bin/python -m pip install 'setuptools>=68' wheel

# (1) Discovery assertions (executor writes sandbox/evidence/probe_discovery.py implementing exactly these checks via setuptools APIs / pyproject config read)
$SANDBOX/venvs/discovery/bin/python $SANDBOX/evidence/probe_discovery.py  # asserts: platform==[erasyntech_control], bff==[erasyntech_bff], tryton==[tryton_integration]; tests/ absent from all

# (2) Wheel builds from COPIES + content/metadata inspection
$SANDBOX/venvs/discovery/bin/python -m pip wheel --no-deps --no-build-isolation -w $SANDBOX/wheels $SANDBOX/copies/platform
$SANDBOX/venvs/discovery/bin/python -m pip wheel --no-deps --no-build-isolation -w $SANDBOX/wheels $SANDBOX/copies/tryton_integration
$SANDBOX/venvs/discovery/bin/python -m pip wheel --no-deps --no-build-isolation -w $SANDBOX/wheels $SANDBOX/copies/bff
$SANDBOX/venvs/discovery/bin/python -m zipfile -l $SANDBOX/wheels/*.whl  # per wheel: exact package files, no tests/, no __pycache__, top_level.txt + METADATA(dist name/version/requires-dist) captured to evidence/

# (3) Editable installs from COPIES in D2 order + neutral-cwd import verification (repo NOT on path)
python3.11 -m venv $SANDBOX/venvs/importcheck
$SANDBOX/venvs/importcheck/bin/python -m pip install -e $SANDBOX/copies/platform -e $SANDBOX/copies/tryton_integration -e $SANDBOX/copies/bff
cd $SANDBOX/neutral && env -u PYTHONPATH $SANDBOX/venvs/importcheck/bin/python -c "import erasyntech_control, tryton_integration, erasyntech_bff.app as a; print(erasyntech_control.__file__, tryton_integration.__file__, a.__file__)"  # __file__ paths must be inside sandbox copies/editable pointers, never the repo
```
- Note: step (3)'s bff import will transitively require bff's external deps present in that venv — if AUTH-2 is not also approved, the executor installs only setuptools/wheel and records import-smoke of `erasyntech_bff` package init + `tryton_integration` + `erasyntech_control` submodules that need no third-party deps, explicitly marking full-app import as blocked-by-AUTH-2 (partial-approval semantics, §8.5).

### 4.3 Expected evidence
- `evidence/discovery.txt` (asserted package lists), wheel inventory listings + extracted `METADATA`/`top_level.txt` per wheel, editable-install logs, neutral-cwd import log with `__file__` paths, `evidence/auth5-evidence.md` (verbatim commands/versions/verdicts). No wheel is copied into the repository by this proof.

### 4.4 Pass/fail criteria
| # | Criterion | Pass | Fail |
|---|---|---|---|
| D-1 | Discovery exactness | platform=`[erasyntech_control]`, bff=`[erasyntech_bff]`, tryton=`[tryton_integration]`; `tests` excluded everywhere (namespaces=false effective) | any extra/missing package, tests swept in |
| D-2 | Wheel contents | each wheel contains exactly its package's modules (+dist-info); no tests/__pycache__/stray top-level files | any stray/missing file |
| D-3 | Metadata | dist names `erasyntech-control/-tryton-integration/-bff`, version 0.1.0, requires-python >=3.11, requires-dist matches spec §5 (tryton lock deps not in metadata) | mismatch |
| D-4 | Import from artifacts | neutral-cwd imports resolve to sandbox copies/installed locations with PYTHONPATH unset and repo not on sys.path | import only works via repo path hacks |
| D-5 | Repo purity | repo `git status` + manifest checksums identical pre/post (copies-only writes) | any repo write (egg-info/pycache in repo from proof) ⇒ stop+report |

### 4.5 Fallback behavior (no silent alternatives)
- If `package-dir` discovery **fails** (D-1/D-2): **stop**, preserve evidence, return to Owner with the failure artefact. Candidate fallbacks requiring *new* Owner decision (not executed under AUTH-5 approval): (i) explicit `packages=[...]` list in the same layout; (ii) root-level pyproject for tryton_integration only; (iii) src-layout move (largest blast radius — touches every import path assumption). AUTH-5 approval as proposed here is **proof-first**: it authorizes trying the approved mapping and reporting, not pre-authorizing any fallback. If the Owner prefers pre-authorized fallback, they must name the ordered fallback(s) in the AUTH-5 block (§8.2) before execution.
- **Condition requiring a new Owner decision:** any D-1…D-5 failure; any need to move sources; any discovery result differing from spec §5 expectations. Rollback: delete sandbox copies/wheels/venvs (§8.5 cleanup); repository was never written, so no repo rollback exists or is needed.

## 5. Sandbox and resource plan (shared)

- **Location:** `D:\Erasyntech-ERP-proof-sandbox\` with per-proof subtrees `auth2-g0\`, `auth5-discovery\` (exact paths in §§3.1/4.1). Outside the repository — git status of `D:\Erasyntech-ERP` is the purity check (D-5/G0 stop rules).
- **Disk:** gate ≥15 GB free on D: at start (observed 73.4 GB free, 2026-12-10 — executor re-verifies); estimated consumption ≤10 GB total (≤4 venvs incl. Tryton stack, pip cache, copies, wheels). C: project-data creation prohibited (OS interpreter/WSL binaries pre-exist; all created data redirected to sandbox via `PIP_CACHE_DIR`/`PYTHONPYCACHEPREFIX`/`TMPDIR`).
- **CPU/time:** single-user local execution; generation timeouts 45 min/lock, wheel builds 10 min/package — timeout = stop-and-report, not retry-looping. No daemons/services started (no PostgreSQL, no Docker, no WSL service beyond the distro's own python invocation if WSL path is used).
- **Network:** HTTPS to public PyPI only (index downloads + PyPI JSON metadata reads for the hash-completeness table), under §8.4. No uploads, no private-index credentials, no other hosts. If offline: stop (AUTH-2 cannot complete; AUTH-5 may still complete with locally-available setuptools>=68 only if already present — none is evidenced in existing venvs (setuptools 65.5.0), so AUTH-5 also realistically needs the index for `setuptools>=68`+`wheel`).

## 6. Acceptance criteria (consolidated)

- AUTH-2 accepted when G0-1…G0-6 (§3.5) all pass on evidence (verbatim commands/logs/locks retained in sandbox evidence bundle, hashes of lock files reported). Partial subsets (e.g. platform lock only) are reported as partial, never rounded up.
- AUTH-5 accepted when D-1…D-5 (§4.4) all pass on evidence (discovery lists, wheel listings, metadata, neutral-cwd imports, repo-purity diff).
- Either proof failing its criteria is a *successful execution with negative result* — evidence returned, Owner decides next step; executor does not iterate beyond the approved scope to force a pass.

## 7. Rollback and cleanup (both proofs)

- **Repo rollback:** none required by construction (read-only repo access; copies-only writes). Pre/post `git status --porcelain` snapshots are taken by the executor into evidence; any delta attributable to the proof = stop-condition breach reported to Owner (cleanup of repo artefacts only on Owner instruction — executors must not `git clean`/delete repo files on their own authority).
- **Sandbox rollback:** failed venvs/locks/wheels inside the sandbox may be deleted/recreated freely *within* an approved proof; conclusions may not be retried past criteria (§6).
- **Final cleanup (separate §8.5 approval):** delete the relevant `auth2-g0\` and/or `auth5-discovery\` tree (or the shared parent if both approved+done) **after** evidence return + Owner acknowledgement; verify D: free space recovered and repo status unchanged. Evidence *summaries* returned to the Owner survive cleanup; sandbox artefacts themselves do not (by design).

## 8. Explicit approval blocks (§8.1 blank/not granted; §§8.2–8.5 APPROVED 2026-12-10 for AUTH-5 only)

### 8.1 AUTH-2 execution approval (G0 generator proof)
- **Exact scope:** §3 in full — Linux py3.11 hashed-lock generation ×3 packages (+tryton test inputs/dateutil constraint), hash-verified standalone + combined installs, regeneration diff, sdist/platform inventory. Sandbox `auth2-g0` only.
- **Permitted:** create sandbox tree/venvs; copy repo sources read-only into sandbox; write proof pyprojects/inputs **in sandbox copies only**; install tooling/packages **into sandbox venvs only** (PyPI downloads per §8.4); generate proof locks/wheels-inspection artefacts in sandbox.
- **Prohibited:** any write to `D:\Erasyntech-ERP` (incl. editable installs *from repo paths*, egg-info/pycache creation there); creating/overwriting real project lockfiles; CI/.gitignore/source edits; installs into any pre-existing venv or system Python; uploads/publishing; DB/service operations.
- **Preconditions:** §3.1 gates (disk, python3.11, network, fresh sandbox) recorded in evidence before generation.
- **Stop conditions:** §3.6 list (incl. internal-entry emission, sdist fallback on binary deps, timeouts, repo-write detection).
- **Evidence to return:** §3.4 bundle + G0-1…G0-6 verdict table with verbatim commands/versions.
- **Decision:** Approved / Rejected / Deferred: ______  Scope subset (if any): ______  Owner: ______  Date: ______

### 8.2 AUTH-5 execution approval (discovery proof)
- **Exact scope:** §4 in full — sandbox-copy proof manifests (spec §5 contents + `namespaces=false`), discovery assertions, wheel builds + content/metadata inspection, editable imports from neutral cwd. Sandbox `auth5-discovery` only. **Fallback handling elected:** ☑ proof-first only (any failure returns to Owner — recommended) ☐ fallback pre-authorized: ______ (name ordered fallback(s)).
- **Permitted:** as §8.1 mutatis mutandis (sandbox copies/venvs/wheels only). **Prohibited:** modifying actual manifests/sources; executing fallbacks not named above; installing into pre-existing venvs; any repo write.
- **Preconditions:** §4.1 gates; proof pyprojects transcribed from spec §5 (+namespaces refinement) into copies, transcription diff-shown in evidence.
- **Stop conditions:** §4.5 (any D-criterion failure ⇒ preserve evidence, stop, Owner decides fallback — no silent alternatives).
- **Evidence to return:** §4.3 bundle + D-1…D-5 verdict table.
- **Decision:** Approved / Rejected / Deferred: **APPROVED**  Fallback election (above): **proof-first only**  Owner: **Project Owner**  Date: **2026-12-10**

### 8.3 Shared sandbox & resource approval
- **Exact scope:** create/use `D:\Erasyntech-ERP-proof-sandbox\{auth2-g0,auth5-discovery}` per approved proof(s) only; ≤15 GB-scale local resources; caches/temp redirected into sandbox; single-user local execution, no services.
- **Permitted:** directory/venv/cache creation inside the named trees; read-only repo copies *from* `D:\Erasyntech-ERP`. **Prohibited:** any created project data on C:; any sandbox path inside the repo; shared/system-wide installs; background daemons.
- **Preconditions/stop:** disk gate each proof start; stop if sandbox parent pre-exists non-empty (report first). **Evidence:** pre/post disk + path inventory in each proof's evidence.
- **Decision:** Approved / Rejected / Deferred: **APPROVED (AUTH-5 sandbox subtree only)**  Owner: **Project Owner**  Date: **2026-12-10**

### 8.4 Network / package-index access approval
- **Exact scope:** HTTPS GET/download access to the public Python Package Index (PyPI) from the sandbox environments, solely for: generator tooling (pip-tools or recorded alternate), `setuptools>=68`/`wheel`, and the packages enumerated by the proof pyprojects/locks. PyPI JSON metadata reads for hash-completeness tables included.
- **Permitted:** anonymous index downloads into sandbox caches/venvs. **Prohibited:** any upload/publish; any other host; credentialed/private indexes; index access from pre-existing venvs or system Python pip.
- **Preconditions/stop:** none beyond §§8.1/8.2 approvals; offline or index-unreachable = stop condition for the affected proof (partial evidence returned).
- **Evidence to return:** index hosts contacted + tool/package versions acquired (from pip logs in evidence).
- **Decision:** Approved / Rejected / Deferred: **APPROVED (AUTH-5 sandbox environments only)**  Owner: **Project Owner**  Date: **2026-12-10**

### 8.5 Cleanup approval
- **Exact scope:** after evidence return + Owner acknowledgement, delete the approved proof subtree(s) under `D:\Erasyntech-ERP-proof-sandbox\` and verify repo `git status` unchanged + D: space recovered.
- **Permitted:** recursive deletion *confined to* the named sandbox subtrees. **Prohibited:** deleting anything under `D:\Erasyntech-ERP`, any `git clean`, deleting evidence before acknowledgement.
- **Preconditions:** executor's evidence bundle delivered (§§3.4/4.3) and Owner acknowledgement recorded. **Stop:** any doubt about tree contents (inventory first).
- **Evidence to return:** deletion inventory + post-cleanup git-status/disk snapshots.
- **Decision:** Approved / Rejected / Deferred: **APPROVED (auth5-discovery subtree, after evidence collection)**  Owner: **Project Owner**  Date: **2026-12-10**

### 8.6 Partial-approval semantics
| Owner approves | Authorized | Explicitly NOT authorized |
|---|---|---|
| AUTH-2 only (+§§8.3–8.5 as needed) | G0 generation/installs in sandbox; editable-install step only to the extent it uses sandbox copies *without* discovery proof claims — recorded as provisional | AUTH-5 discovery claims; any repo manifest/lock creation |
| AUTH-5 only (+§§8.3–8.5) | Discovery/wheel/import proofs (import smoke limited per §4.2 note if bff externals absent) | Lock generation claims; combined installs |
| AUTH-2 + AUTH-5 | Both proofs; combined-install step may consume AUTH-5-proven editables | Still **not** AUTH-1: no §9 implementation files, no CI, no repo lockfiles/manifests |
| Neither | Nothing executes; this proposal remains a record | Sandbox creation itself (parent dir must not be created) |

## 9. Out-of-scope activities (explicit)

General dependency implementation of any kind; creating/modifying actual `bff/`/`platform/`/`tryton_integration/` source or manifests in the repository; generating/overwriting actual project lockfiles; CI workflow or branch-protection changes; `.gitignore` changes; Node/pnpm changes or pin-file creation; import renaming in the repository; Tryton/Proteus upgrades; PostgreSQL or any database provisioning/operation (neither proof needs a database); staging/production/AWS/infrastructure activity; git add/commit/reset/clean/checkout/delete/rename; Phase 8 (not authorized, not a dependency, not started). Copying proof artefacts (locks/wheels/evidence files) into the repository is itself a subsequent, separately instructed step — not part of either proof approval.

## 10. Final authorization statement

**This proposal grants nothing.** AUTH-1 remains FAIL until the Project Owner explicitly grants narrowly-defined authorization; the §8 blocks above are the *only* mechanism by which AUTH-2/AUTH-5 proof execution could become authorized, each independently, with the sandbox/network/cleanup blocks as applicable. Approving any block authorizes only its stated sandbox scope — it is not AUTH-1, not general dependency implementation authorization, and not Phase 8 authorization (Phase 8 remains NOT AUTHORIZED). Until the relevant blocks are signed, the correct execution state for both proofs is: **do not execute, do not create the sandbox, do not install, do not generate — this document only.**

## Appendix — Evidence inspected and unresolved prerequisites

- Inspected (read-only): the five mandatory documents (latest versions incl. AUTH-3/AUTH-8 recordings); spec §§5–7/§9/§11/§12 (AUTH-2 line 311, AUTH-5 line 314 exact texts); blocker review U-1/U-2/U-3/U-4; readiness AUTH-2/AUTH-5 sections (now PASS/FAIL-updated for AUTH-3/8); decision record D1/D2/D4 texts; live environment inventory (git status 15M/413/0-staged at drafting, D: 73.4 GB free, C: 5.0 GB free, WSL2 Ubuntu distros present-but-stopped (python3.11 inside WSL unverified), Windows py3.11.9 present, no pip-tools/uv/build found in inventoried venv metadata, setuptools 65.5.0 in Windows venvs).
- Unresolved prerequisites carried into the proofs (by design): WSL python3.11 availability (stop-check §3.2); generator internal-deps behaviour (G0 stop rule §3.3); cross-platform hash completeness (G0-6); `package-dir` build behaviour (D-1…D-5); combined-lock resolution incl. dateutil constraint (G0-3).
- Safety: documentation only — sole created file is this proposal; no sandbox/proof/install/generation/build was executed or created; no repository, CI, `.gitignore`, manifest, lockfile, or infrastructure file was modified; nothing staged/committed; Phase 8 not started.
