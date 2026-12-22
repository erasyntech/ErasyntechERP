# Erasyntech ERP — Dependency Implementation Authorization Readiness Report (AUTH-1…AUTH-9)

- Report date (machine): 2026-12-10
- Companion updates: U-7 decision recorded in `planning/implementation/DEPENDENCY-ARCHITECTURE-TECHNICAL-BLOCKER-REVIEW.md` §9 (this report's Part A confirmation below).
- Inputs: `BFF-TRYTON-DEPENDENCY-PROJECT-OWNER-DECISION-RECORD.md` (D1–D10 all APPROVED 2026-12-10; D4 modified hash-verified), `BFF-TRYTON-DEPENDENCY-READINESS-DESIGN.md`, `DEPENDENCY-ARCHITECTURE-IMPLEMENTATION-SPECIFICATION.md` (AUTH checklist §12, lines 310–318), `DEPENDENCY-ARCHITECTURE-TECHNICAL-BLOCKER-REVIEW.md` (U-1…U-8 + U-7 decision record), `GIT-REPOSITORY-INTEGRITY-CLASSIFICATION-REPORT.md`, `GIT-STAGING-READINESS-REVIEW.md`.
- **Documentation only. No authorization item is marked PASS without cited supporting evidence. This report grants nothing; Phase 8 remains NOT AUTHORIZED.**

## Part A — U-7 decision confirmation

The blocker review (`DEPENDENCY-ARCHITECTURE-TECHNICAL-BLOCKER-REVIEW.md` §9, executive matrix, §12 verdict, §13 steps, and remaining-decisions list) now records, verbatim in substance:

- **Decision: U-7 Option B — APPROVED** (Project Owner, 2026-12-10).
- **Policy:** `frontend/next-env.d.ts` is a generated file and should be excluded from Git; on a clean checkout, Next.js type generation must run before pre-build typecheck (i.e. the future frontend CI job inserts `next typegen` before `tsc --noEmit`).
- **Approval scope: documentation/architecture decision only. Implementation authorization: NOT GRANTED.**
- Distinction preserved: the pre-decision evidence, analysis, alternatives, and recommendation in §9 are unchanged historical audit record. The Owner's designation “Option B” is recorded verbatim; its approved substance (exclude + typegen-before-typecheck) corresponds to Alternative A as analysed in that section — labelling was not silently rewritten. `next-env.d.ts` was not deleted/renamed, `.gitignore` was not modified, and no CI change was made by recording this decision.
- Status consequence: U-7 moves from `OWNER DECISION REQUIRED` to `APPROVED — PROJECT OWNER APPROVED (2026-12-10)` as a *decision*; its implementation (gitignore rule, CI typegen step, clean-checkout trial) remains gated under AUTH-1/AUTH-7/AUTH-8 below.

## Part B — AUTH-1…AUTH-9 readiness audit

| Item | Verdict | Gate type |
|---|---|---|
| AUTH-1 Implementation authorization | **FAIL** | Documentation gate |
| AUTH-2 Generator proof (G0) outcome | **OPEN** | Local implementation gate (proof execution; PyPI network prerequisite) |
| AUTH-3 PG service image pin | **PASS** (decision recorded 2026-12-10; application pending AUTH-1) | Documentation gate |
| AUTH-4 Import-rename scope | **PASS** (scope confirmed; execution pending AUTH-1) | Documentation gate |
| AUTH-5 `package-dir` fallback / proof-first | **OPEN** | Local implementation gate (proof; documentation decision on failure) |
| AUTH-6 D8 re-verification work package | **OPEN** | External operational gate (disposable DB fixture) + documentation (extract-script question) |
| AUTH-7 Frontend pin files + U-7 + check renames | **OPEN** (decisions done; coordination/implementation pending) | External operational gate (CI/branch protection), decisions documented |
| AUTH-8 `.gitignore` adjuncts | **PASS** (elections recorded 2026-12-10; application pending AUTH-1) | Documentation gate |
| AUTH-9 Phase 8 explicitly excluded | **PASS** (statement evidenced; charter carry-over at AUTH-1) | Documentation gate |

### AUTH-1 — Implementation authorization — **FAIL**
- **Exact requirement (spec §12):** “explicit go-ahead to create/modify the §9 files (or a scoped subset, recorded), including commit/staging authority and target branch/PR shape.”
- **Current evidence:** No such go-ahead exists in any governing document. The decision record (all D1–D10 APPROVED) states in every approval that approval is *not* implementation authorization; the design, specification, and blocker review each repeat “implementation authorization: NOT GRANTED”; every tasking instruction in this chain to date has prohibited implementation. No branch/PR/commit authority for this work is recorded anywhere.
- **Missing prerequisite:** the explicit authorization itself (scope subset, staging/commit authority, branch/PR shape). This is the master gate — AUTH-2/5/6 executions and all §9 file changes depend on it.
- **Project Owner approval required:** Yes — this item *is* the required approval. Until recorded, verdict remains FAIL (not merely OPEN: the requirement is affirmatively unmet and currently prohibited).
- **Gate type:** Documentation gate.

### AUTH-2 — Generator proof (G0) outcome accepted — **OPEN**
- **Exact requirement:** “tool + exact commands + generation environment (Linux py3.11) recorded; cross-platform hash posture (A-L3) understood.”
- **Current evidence:** Capability evidence is strong but proof is unexecuted — pip-tools docs (accessed 2026-12-10, blocker review U-1) document `pip-compile --generate-hashes` from `pyproject.toml`/`[dev]` extras and warn per-environment generation is required; PyPI inventories confirm wheels for binary deps on Linux/Windows. No lockfile has been generated (generation was prohibited in all tasks to date), so no tool/command/environment record and no A-L3 outcome exist.
- **Missing prerequisite:** executed G0 proof in an authorized sandbox (Linux py3.11 venv/container) and transcription of proven commands into package READMEs (future F-18).
- **Project Owner approval required:** Acceptance of the G0 outcome record when produced (tool choice if uv-as-generator is proposed; Windows-dev hash posture deviation acknowledgement per blocker-review U-1 alternative 1).
- **Gate type:** Local implementation gate (proof execution), with an external prerequisite (PyPI network access in the generation environment).

### AUTH-3 — PG service image pin — **PASS** (decision recorded 2026-12-10)
- **Exact requirement:** “exact CI postgres image/version (18.6-line vs `postgres:18`) chosen and recorded (U-5).”
- **Current evidence:** Recommendation and facts are ready — blocker review U-5 verified `postgres:18.6` exists (Docker Hub API, accessed 2026-12-10; digest `sha256:e3d24f69…` captured there) vs floating `18` (updated 2026-11-26); local baseline evidence is PG 18.6. Current CI still declares floating `postgres:18` in both Python jobs (`.github/workflows/ci.yml:13,43`; values not reproduced here).
- **Missing prerequisite:** Owner records the choice (recommended: `postgres:18.6` patch-line pin, digest noted, refresh procedure recorded).
- **Project Owner approval required:** Recorded 2026-12-10 — **Option A APPROVED** (`postgres:18.6@sha256:<verified-digest>`, both jobs, digest re-verified/captured at implementation, floating `postgres:18` rejected, monthly + security-incident digest reviews). See `DEPENDENCY-AUTH-3-AUTH-8-PROJECT-OWNER-DECISION-BRIEF.md`. Application (CI edit) still requires AUTH-1; decision approval is not implementation authorization.
- **Gate type:** Documentation gate.

### AUTH-4 — Import-rename scope confirmed — **PASS**
- **Exact requirement:** “canonical `erasyntech_bff` switch incl. scripts (F-14/F-17) approved as one revertible unit, or D2 fallback (namespace retention) freshly decided.”
- **Current evidence:** D2 is APPROVED (Option A: canonical `erasyntech_bff`, separately installable packages) in the decision record — that approval *is* the scope confirmation. Blocker review U-4 supplies the complete execution mapping (28 import lines / 8 files, no dynamic entrypoints, false-positive DB-name line flagged, sys.path-removal sequence gated on clean-path import proof).
- **Missing prerequisite:** None for the *scope* gate. Execution (the rename itself) remains pending AUTH-1 and must land as one revertible unit per spec §10.
- **Project Owner approval required:** None further (already given via D2).
- **Gate type:** Documentation gate — **PASS** (execution explicitly not claimed).

### AUTH-5 — `package-dir` fallback pre-approved or proof-first accepted — **OPEN**
- **Exact requirement:** “if proof fails, agreed fallback (root pyproject vs src-layout move) — no silent source moves.”
- **Current evidence:** Static discovery simulation + setuptools docs (blocker review U-3) support the `package-dir` mapping with `namespaces=false` refinement; no build/discovery proof has been executed (builds were outside every task's permitted operations). No record accepts the proof-first sequence or pre-selects a fallback.
- **Missing prerequisite:** Owner either (a) records acceptance of proof-first with fallback escalation on failure, or (b) pre-selects the fallback now. Default recommendation: (a).
- **Project Owner approval required:** Yes, for (a) acceptance or (b) fallback selection; mandatory before any source-layout decision could be taken.
- **Gate type:** Local implementation gate (proof execution), guarded by a documentation decision.

### AUTH-6 — D8 re-verification work package authorized — **OPEN**
- **Exact requirement:** “scope (§9.3), incl. whether `scripts/extract_tryton_deps.py` (J-classified) may be used/staged for the comparison, and F-21 output path.”
- **Current evidence:** Scope is fully specified (spec §9.3; blocker review U-6 static diff already executed read-only: 0/20 EVD rows raw-identical, 3/15 normalised-same, 5 modules absent, API/queue premises verified in 8.0.15 source). D8 (APPROVED) mandates re-verification *before runtime reliance*. Remaining runtime portion needs a provisioned disposable DB (spec §7.4 fixture) — which needs AUTH-1. The extract-script question is explicitly undecided: that script remains Category J from the classification audit (its staging/use was never approved; blocker-review J-3 COMPANION analysis stands). F-21 output path was proposed in spec §9 (`planning/implementation/TRYTON-82-EVIDENCE-80-REVERIFICATION.md`) without recorded Owner confirmation.
- **Missing prerequisites:** work-package execution authorization (via AUTH-1 scope); extract-script use/stage decision; F-21 path confirmation.
- **Project Owner approval required:** Yes — for the J-script question and work-package execution; the technical scope itself needs no further decision.
- **Gate type:** External operational gate (disposable PostgreSQL/Tryton fixture), plus a documentation sub-decision (extract script).

### AUTH-7 — Frontend pin files, U-7, CI required-check renames — **OPEN** (decision components complete)
- **Exact requirement:** “`.nvmrc` + `packageManager` (F-11/F-12) and `next-env.d.ts` track-vs-ignore (U-7) decided; CI required-check renames (M-5) coordinated with branch protection owner.”
- **Current evidence:** Decision components are now complete — D9 APPROVED (Node 22/pnpm 11 project-level pins, same locally/CI, lockfile preserved) and U-7 APPROVED today (Option B: exclude `next-env.d.ts` from Git + `next typegen` before typecheck; Part A above). Implementation artefacts do not exist (`.nvmrc`, `packageManager` field, CI typegen step — all correctly absent, as implementation is unauthorized). No evidence exists of coordination with whoever owns branch-protection required-check names for the future CI job split (spec M-5).
- **Missing prerequisite:** branch-protection/required-check coordination confirmation; file/CI implementation itself (gated by AUTH-1).
- **Project Owner approval required:** Confirmation of coordination (or explicit acceptance of required-check rename risk) recorded at authorization time.
- **Gate type:** External operational gate (GitHub CI/branch-protection settings), with its documentation-decision components already PASS.

### AUTH-8 — `.gitignore` adjuncts if elected — **PASS** (elections recorded 2026-12-10)
- **Exact requirement:** “`!.env.example` negation (with F-19) and any tryton-template exceptions — separate recorded approval (none assumed).”
- **Current evidence:** No adjunct elections are recorded. Current `.gitignore` (working-copy, itself a pre-existing modified tracked file) contains no `next-env.d.ts` rule, no `*.tsbuildinfo` rule, and no `!.env.example` negation (verified via `git check-ignore` rc=1 for next-env/tsbuildinfo in prior reviews). Note: the U-7 decision *mandates* a future `next-env.d.ts` exclusion rule as implementation — but that edit still requires AUTH-1 scope, and AUTH-8's elections (tsbuildinfo, `!.env.example` if F-19 is elected, template exceptions) remain undecided.
- **Missing prerequisite:** recorded elections for each adjunct (elect/defer), separate from U-7/D9 policy approvals.
- **Project Owner approval required:** Recorded 2026-12-10 (AUTH-8 APPROVED): E1 preserve U-7 Option B (ignore generated `frontend/next-env.d.ts`; typegen before typecheck); E2 ignore `*.tsbuildinfo`; E3 add `!.env.example` when the first safe `.env.example` template is created (placeholders only, never secrets); E4 no additional Tryton template exception (existing approved ignore behavior preserved). Applications (any `.gitignore` edit) still require AUTH-1; this recording changed no `.gitignore`.
- **Gate type:** Documentation gate.

### AUTH-9 — Phase 8 explicitly excluded — **PASS**
- **Exact requirement:** “implementation phase charter states Phase 8 is not authorized, not started, and not a dependency of this work.”
- **Current evidence:** The exclusion is stated consistently in every governing artefact — decision record (non-authorization statement), design doc, implementation spec (§12 + safety appendix), blocker review (Part A confirmation + safety appendix), and this report. No artefact authorizes, starts, or depends on Phase 8.
- **Missing prerequisite:** None for the statement. Mechanical carry-over: the future implementation charter created under AUTH-1 must reproduce the exclusion verbatim (that charter does not exist yet *because* AUTH-1 is unmet — a pending artifact, not a missing decision).
- **Project Owner approval required:** None further; reaffirmation rides along with AUTH-1.
- **Gate type:** Documentation gate — **PASS** (statement evidenced; charter instantiation follows AUTH-1).

## Part C — Readiness report

### Remaining technical prerequisites (execution-gated, in dependency order)
1. **G0 generator proof** (AUTH-2): Linux py3.11 hashed-lock generation + clean `--require-hashes` installs + sdist-fallback inventory + Windows-dev behaviour record. Unblocks all lock work.
2. **Discovery build proof** (AUTH-5/U-3): scratch-copy builds with `namespaces=false`; exact package/wheel assertions.
3. **Combined-lock proof** (U-2): same-session generation with `python-dateutil<3` generation constraint; single-resolution proteus-tier install (A-L4).
4. **Disposable fixture trial** (spec §7.4): template-rendered conf, DB creation, trytond-admin module activation via `dependency_gate` lists; zero-silent-skip assertion demonstrated.
5. **D8 runtime re-verification** (AUTH-6/U-6): gate-order/pool/queue runtime checks on the fixture → F-21 note. Blocks *evidence reliance*, not packaging.
6. **Frontend trial** (AUTH-7/U-7): clean-checkout install → typegen → typecheck → lint → test → build green with `next-env.d.ts` excluded.

### Safe implementation boundary proposal
- **Tier 0 — allowed now (documentation):** decision records, specifications, audits, static analysis. (This report lives here.)
- **Tier 1 — allowed only inside the future AUTH-1-authorized phase, local/sandbox:** create pyprojects/locks via G0-proven procedure, discovery builds, editable installs in D2 order, import rename as one revertible commit, local test runs against disposable local DBs. No shared/production state.
- **Tier 2 — separate explicit approvals required within/after Tier 1:** CI workflow changes and required-check renames (GitHub settings, AUTH-7 coordination); PG service-image pin application (AUTH-3); `.gitignore` adjunct edits (AUTH-8); any staging/production/AWS/database operation (**none proposed or authorized by this report**).
- **Never in scope:** Phase 8; editing applied migrations/checksums; public PyPI publication (D10); silent source-layout moves (AUTH-5 fallback needs its own approval).

### Separate approval requirements (consolidated)
- AUTH-1 master implementation authorization (scope, staging/commit authority, branch/PR shape) — **the blocker for everything below**.
- AUTH-3 PG pin — **recorded APPROVED 2026-12-10** (Option A, digest-pinned `postgres:18.6@sha256:<verified-digest>`; application pending AUTH-1).
- AUTH-5 proof-first acceptance or fallback pre-selection.
- AUTH-6 extract-script use/stage decision + F-21 path confirmation + work-package execution (inside AUTH-1 scope).
- AUTH-7 branch-protection coordination confirmation.
- AUTH-8 `.gitignore` adjunct elections — **recorded APPROVED 2026-12-10** (E1 per U-7; E2 tsbuildinfo ignore; E3 paired `!.env.example`; E4 no template exception; applications pending AUTH-1).
- AUTH-2 outcome acceptance *after* G0 proof executes (cannot be granted usefully before evidence exists).

### Final readiness verdict

**NOT READY to authorize implementation start — decision-complete, execution-gated.** Architecture/policy readiness is complete: D1–D10 APPROVED, U-7 APPROVED (Option B), U-8 VERIFIED, AUTH-3/AUTH-4/AUTH-8/AUTH-9 PASS (AUTH-3/AUTH-8 recorded 2026-12-10). Authorization readiness is not: **AUTH-1 FAIL** (no implementation authorization exists — by design of every prior task boundary) plus AUTH-2/5/6/7 OPEN. The fastest safe path to READY is: record AUTH-5 + AUTH-6 sub-decisions (documentation, ~one sitting; AUTH-3/AUTH-8 elections now recorded), confirm AUTH-7 branch-protection coordination, then grant AUTH-1 with a Tier-1-scoped charter (carrying AUTH-9 verbatim, excluding Phase 8) inside which G0/discovery/combined-lock proofs execute first. No technical blocker forces any change to the approved architecture.

## Appendix — Method and safety statement

- Method: read of the five mandatory documents; per-item evidence check against repository state (git status/diff, `git check-ignore` results from prior recorded evidence, presence/absence of manifests/locks/pin files, decision-record fields). No code, tests, builds, installs, databases, or CI were executed; no new technical evidence was generated beyond this audit synthesis and the Part A recording.
- Baseline Git state at drafting: 15 modified tracked, 412 untracked, 0 staged (Part A edited one already-untracked document in place; this report is the second created file — post-completion counts reported to the requester).
- **Safety:** documentation only. Only two files were changed/created: the U-7 decision recording inside `DEPENDENCY-ARCHITECTURE-TECHNICAL-BLOCKER-REVIEW.md` and this report. `.gitignore` was not modified; `next-env.d.ts` was not deleted/renamed; no source/manifest/lockfile/CI/frontend file was edited; nothing was installed/upgraded; no tests/staging/production/AWS/database/infrastructure operations ran; no git add/commit/reset/clean/checkout/delete/rename occurred; no secret values were read or printed; Phase 8 was not begun or treated as authorized; U-7 approval was not treated as implementation authorization.
