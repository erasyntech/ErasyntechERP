# Erasyntech ERP — AUTH-3 & AUTH-8 Project Owner Decision Brief

- Brief date (machine): 2026-12-10. External registry evidence accessed 2026-12-10 (Docker Hub API).
- Inputs read: `DEPENDENCY-ARCHITECTURE-IMPLEMENTATION-SPECIFICATION.md` (AUTH-3 spec §12 line 312; AUTH-8 line 317; F-07/F-19 §9), `DEPENDENCY-ARCHITECTURE-TECHNICAL-BLOCKER-REVIEW.md` (U-5 §7, U-7 §9 as amended by the recorded U-7 decision), `DEPENDENCY-IMPLEMENTATION-AUTHORIZATION-READINESS-REPORT.md` (AUTH-3/AUTH-8 audit sections), `BFF-TRYTON-DEPENDENCY-PROJECT-OWNER-DECISION-RECORD.md` (D5/D9 APPROVED; all other decisions APPROVED as policy — none is implementation authorization), `GIT-REPOSITORY-INTEGRITY-CLASSIFICATION-REPORT.md` (§8 gitignore baseline).
- **Status: PROJECT OWNER DECISIONS RECORDED 2026-12-10 (AUTH-3 Option A; AUTH-8 E1–E4 as recorded in the table and §§1–2). These are policy approvals only — NOT implementation authorization. This recording changes no `.gitignore`, CI, image, or file status; implementation authorization remains NOT GRANTED (AUTH-1 FAIL in the readiness audit) and Phase 8 remains NOT AUTHORIZED. No credential values are reproduced (CI password literals exist at `ci.yml:16,36,47,64` — cited by line only).**

## Decision table (concise — recommendations, not approvals)

| Item | Question | Recommended choice | Owner decision (blank) |
|---|---|---|---|
| AUTH-3 | CI PostgreSQL image pin | **Option A — `postgres:18.6@sha256:<digest>`** pin patch-line tag **and** immutable digest (digest captured/verified at implementation time; today's registry evidence in §1) | **Selected: A · APPROVED · 2026-12-10** |
| AUTH-8-E1 | `frontend/next-env.d.ts` gitignore rule | **Already decided by U-7 Option B (exclude from Git)** — this brief asks only to confirm the AUTH-8 application record when implementation is authorized; no new policy choice | (recorded via U-7, 2026-12-10) |
| AUTH-8-E2 | `*.tsbuildinfo` ignore rule | **Approve `*.tsbuildinfo`** (ignore generated incremental TS cache) | **Selected: Approve · APPROVED · 2026-12-10** |
| AUTH-8-E3 | `!.env.example` negation | **Approve, conditional on/paired with any future `.env.example` creation** (F-19); template placeholders only, never secrets; adding the negation alone is a harmless no-op until then | **Selected: Approve (paired) · APPROVED · 2026-12-10** |
| AUTH-8-E4 | Tryton template exception | **Approve NO exception** — keep template at spec path `tryton_integration/trytond.conf.template` (verified not ignored); rendered conf/pass already covered by `tryton-dev/`; existing approved ignore behavior preserved | **Selected: Approve (no exception) · APPROVED · 2026-12-10** |

## 1. AUTH-3 — PostgreSQL CI image policy

### 1.1 Existing evidence for PostgreSQL 18.6
- Runtime baseline documents consistently evidence **PostgreSQL 18.6**: the Tryton 8.0 lock document's approved-baseline table (`PostgreSQL 18.6`, “Minimum supported baseline; PG 16/17 untested/unsupported”), Phase-2/3 implementation reports (18.6 on the dev host; database `erp_dev_tryton_core`), and the readiness/specification chain (D5 Python 3.11 + PG 18.6 local evidence). The compatibility-analysis document deliberately marks *other* PG-major/Tryton combinations unverified — 18.6 is the only evidenced line.
- Current CI declares the floating major tag **twice**: `image: postgres:18` at `.github/workflows/ci.yml:13` (platform job) and `:44` (BFF/Tryton job). Both jobs must move together to any new pin (readiness/spec require identical refs).

### 1.2 Image-tag and digest evidence (verified, accessed 2026-12-10)
- Docker Hub tags API (`https://hub.docker.com/v2/repositories/library/postgres/tags/<tag>`):
  - `postgres:18.6` — **exists**; digest `sha256:e3d24f6906d0760bf4da0dae872415391ededefad23fd471c47dc53b0ddf3c42`; last updated **2026-11-06**; multi-arch manifest (incl. linux/amd64). Identical digest was captured in the blocker review (U-5) — the 18.6 tag has not moved between the two accesses.
  - `postgres:18` — exists; digest `sha256:64c8b0d31e4ab6ea665e8426ea406a94bf52de3c05b3a4a8bf713704eefa9328`; last updated **2026-11-26** — i.e. the floating tag already points at a *different, newer* image than `18.6` today, proving it moves without any repo change.
  - `postgres:18.6-alpine` — exists (digest `sha256:9ba53c7d…`, updated 2026-11-11) but is a musl variant with **zero** local evidence in this project (all evidenced runs are the standard Debian-based line / Windows native PG 18.6); not recommended (§1.3 Option D).
- **Tag vs digest — the distinction the decision turns on:** a *tag* (`18.6`, `18`) is a mutable, human-readable label that registry rebuilds can repoint (base-OS/security rebuilds move the digest under the same patch tag; the floating major tag additionally advances to newer patch/minor content). A *digest* (`@sha256:…`) is the immutable content address of a specific manifest — pulling by digest is bit-exact regardless of later tag moves, at the cost of manual updates when a newer build is wanted. Neither is secret or environment-specific; both are public registry metadata.

### 1.3 Options and trade-offs
- **Option A (recommended) — `postgres:18.6@sha256:<digest>`:** patch-line tag **and** immutable digest in both CI jobs. Reproducibility: maximal — CI runs the exact image bytes reviewed. Security updates: none automatic — rebuilds/security fixes landing under `18.6` are adopted only via a deliberate digest-refresh (documented procedure below). Maintenance: one digest value to refresh per job-pair (identical ref, single edit). Risk if mishandled: stale digest could pin a pre-fix base image — mitigated by the refresh cadence in acceptance criteria.
- **Option B — `postgres:18.6` tag only (digest recorded in a comment/PR description):** reproducible *server version* (18.6 line), simpler diffs, automatic receipt of 18.6 rebuilds (including security fixes). Cost: the actual bytes can change under the tag without any repo diff — CI is reproducible by version line, not by content; a bad rebuild can break CI with no repo change to revert.
- **Option C — status quo `postgres:18` (rejected):** floats across patch content today and patch/minor content over time (evidence §1.2); contradicts the evidenced 18.6 baseline and D5-style discipline. No maintenance benefit outweighs silent drift for a test database whose exact version the test evidence depends on.
- **Option D — `postgres:18.6-alpine`:** exists and would pin similarly, but introduces an unevidenced musl variant for the whole Tryton/proteus stack (dynamic linking, locale bits in trytond/psycopg-binary musl wheels exist per PyPI, but no local evidence). Rejected for this decision; revisit only with trial evidence.

### 1.4 Recommended policy (AUTH-3 Option A) and acceptance criteria
**Policy:** Both CI PostgreSQL services use the identical reference `postgres:18.6@sha256:<digest>`, where `<digest>` is captured from the registry **at implementation time** (today's verified evidence digest is `sha256:e3d24f69…c42`, accessed 2026-12-10 — re-verify at implementation; if `18.6` has been rebuilt since, the new digest is captured and recorded, never copied blindly). Record a one-line refresh procedure at the definition site (workflow comment): check registry digest for `18.6` monthly and on security advisories; bump via a reviewed PR changing only the digest; full tier trial after each bump.

**Project Owner decision recorded (2026-12-10): AUTH-3 Option A — APPROVED.** Pin both CI PostgreSQL jobs to PostgreSQL 18.6 using a verified immutable image digest in the format `postgres:18.6@sha256:<verified-digest>`; re-verify and capture the actual digest at implementation time; never invent or reuse an unverified digest; floating `postgres:18` is rejected; monthly and security-incident digest review procedures are established (procedure recorded at the definition site during implementation). Decision approval does not equal implementation authorization — no CI change is made by this recording.

**Project Owner decision recorded (2026-12-10): AUTH-3 Option A — APPROVED.** Pin both CI PostgreSQL jobs to PostgreSQL 18.6 using a verified immutable image digest in the format `postgres:18.6@sha256:<verified-digest>`; re-verify and capture the actual digest at implementation time; never invent or reuse an unverified digest; floating `postgres:18` is rejected; monthly and security-incident digest review procedures are established (procedure recorded at the definition site during implementation). Decision approval does not equal implementation authorization — no CI change is made by this recording.

**Acceptance criteria (implementation phase):**
- A3-1 Both jobs reference the identical `postgres:18.6@sha256:…` image; no floating `postgres:18` remains anywhere in CI (grep-zero).
- A3-2 Digest in the workflow equals the registry digest for `18.6` on the implementation date (evidence: registry-inspect output captured in the PR/run log — digest `sha256:e3d24f69…` was current on 2026-12-10).
- A3-3 First trial run logs PostgreSQL server version in the 18.6 line; platform + proteus tiers green against it.
- A3-4 Refresh procedure (cadence, owner, PR shape) written at the definition site; rollback = revert digest bump PR (previous digest remains pullable).
- **Owner decision required:** Record Option A (recommended), B, C, or D in the table above. No technical unknowns remain — tag existence, digest stability window, and floating-tag drift are all evidenced.

## 2. AUTH-8 — .gitignore adjunct decisions

Scope discipline: only the adjunct elections documented in the specification (AUTH-8 line 317: `!.env.example` negation with F-19, tryton-template exceptions) and the readiness report (AUTH-8 audit: tsbuildinfo, `!.env.example`, template exceptions), plus the `next-env.d.ts` rule whose policy U-7 has already decided (application pending). One adjacent paragraph (§2.6) notes prior proposals outside AUTH-8 scope for awareness — no decision is requested on them here. Current `.gitignore` (working copy; itself a pre-existing modified tracked file, 35 lines) was verified line-by-line plus `git check-ignore -v` per candidate (evidence per item).

### 2.1 E1 — `frontend/next-env.d.ts` ignore rule — **policy DECIDED (U-7 Option B); application pending AUTH-1**
- **Exact path:** `frontend/next-env.d.ts` (rule form proposed at implementation: `next-env.d.ts` or `frontend/next-env.d.ts` — either matches; the file is unique in the tree).
- **Current status:** exists locally (288 bytes, purely generated Next 16 route-type refs), **untracked, not ignored** (`git check-ignore` rc=1; today it appears as `??` noise exactly as the classification audit flagged).
- **Evidence:** U-7 decision recorded 2026-12-10 (Option B: generated file excluded from Git + `next typegen` before pre-build typecheck); upstream Next.js docs concur (blocker review §9). Generated types it imports (`frontend/.next/types/*`) are already ignored via `.next/` (verified).
- **Risks:** ignoring without the typegen step would break clean-checkout pre-build `tsc` (unverified behaviour — hence typegen is part of the approved policy, not optional); tracking instead would create generated-file churn against upstream guidance (rejected by U-7).
- **Recommended policy:** apply the ignore rule **inside the future authorized implementation** together with the CI `next typegen` step and clean-checkout trial (spec F-09/F-11/F-12 scope). **Owner decision required now:** none on policy (already decided); AUTH-8 recording should simply note E1 as decided-by-U-7 so the implementation checklist carries it.

### 2.2 E2 — `*.tsbuildinfo` ignore rule — **unresolved election**
- **Exact path/category:** `frontend/tsconfig.tsbuildinfo` today; proposed rule `*.tsbuildinfo` (any level — matches the TypeScript incremental cache wherever tsc runs).
- **Current status:** exists locally (190,567 bytes at classification time), **untracked, not ignored** (`git check-ignore` rc=1); `frontend/tsconfig.json` sets `"incremental": true`, so every local/CI `tsc` run rewrites it.
- **Evidence:** classification report §5 (H-classified sole build artifact visible as untracked) and staging review §4 (approve) both recommend ignoring; no counter-evidence exists — the file is a compiler cache with no semantic content, regenerated deterministically from sources+tsconfig.
- **Risks:** ignoring — none material (cache loss = one slower first typecheck; CI runners are ephemeral anyway). Tracking — perpetual dirty-tree churn and merge conflicts on a binary-adjacent cache file, plus accidental-commit risk in bulk staging (the exact failure mode prior audits flagged for `git add frontend/`).
- **Recommended policy:** **approve `*.tsbuildinfo` ignore** at implementation time (with E1's rule in the same `.gitignore` change). **Project Owner decision recorded (2026-12-10): APPROVED** — ignore `*.tsbuildinfo` in the future authorized `.gitignore` change; this recording itself changes no `.gitignore`.

### 2.3 E3 — `!.env.example` negation — **unresolved election (conditional on F-19)**
- **Exact paths:** any future `.env.example` (spec F-19 proposes `bff/.env.example`; root/frontend variants use the same mechanic).
- **Current status:** **no `.env*` file exists anywhere in the tree** (verified walk excluding venvs); all three hypothetical example paths (`.env.example`, `bff/.env.example`, `frontend/.env.example`) are **already ignored today** by `.gitignore:19` (`.env.*`) — verified via `git check-ignore -v` on the non-existent paths. The negation does not exist.
- **Evidence:** spec AUTH-8/F-19 and readiness AUTH-8 both flag this pairing; the mechanic is proven by the check-ignore output above (the pattern that would swallow a future example file is identified by line number).
- **Risks:** creating an example file *without* the negation → silently untracked developer template (confusion + secret-template loss — the failure this election prevents). Adding the negation alone today → harmless no-op (matches nothing) but creates a standing exception reviewers must remember; if the negation is ever broadened carelessly it could un-ignore real env files — mitigated by scoping it to exactly `.env.example` (no wildcards beyond the literal name).
- **Recommended policy:** **approve the negation, to be added in the same future change that creates the first safe `.env.example`** (paired change, placeholders only — never secrets). **Project Owner decision recorded (2026-12-10): APPROVED (paired)** — add `!.env.example` when the first safe `.env.example` template is created; the template must contain placeholders only, never secrets. No `.env.example` is created by this recording, and no `.gitignore` change is made yet.

### 2.4 E4 — Tryton template exceptions — **unresolved election (no exception needed under spec placement)**
- **Exact paths:** future template `tryton_integration/trytond.conf.template` (spec F-07; does not exist yet) vs rendered `tryton-dev/trytond.conf` + `tryton-dev/.admin_pass` (exist locally; contents never inspected).
- **Current status (verified):** template path is **not ignored** (`check-ignore` rc=1) → trackable as spec'd with no exception. Rendered conf/pass **are ignored** via `.gitignore:4` (`tryton-dev/`) → correctly untrackable today.
- **Evidence:** spec §7.4/§9 places the template at `tryton_integration/trytond.conf.template` precisely so it committable while render outputs stay in ignored `tryton-dev/`; readiness AUTH-8 lists “tryton-template exceptions” as undecided because placement was not yet ratified.
- **Risks:** placing the template under `tryton-dev/` would require fragile negation gymnastics (un-ignoring a file inside an ignored directory needs parent re-include patterns) and risks a credentials-adjacent file path becoming committable — avoided entirely by the spec placement. Ignoring the template at its spec path would hide a needed fixture input — no proposal does this.
- **Recommended policy:** **approve “no exception”** — template lives at `tryton_integration/trytond.conf.template` (tracked when created under AUTH-1), rendered artifacts stay ignored under `tryton-dev/`. **Project Owner decision recorded (2026-12-10): APPROVED (no exception)** — no additional Tryton template exception; existing approved ignore behavior is preserved (rendered conf/pass remain ignored under `tryton-dev/`; template at its spec path needs no exception).

### 2.5 Adjacent proposals outside AUTH-8 scope (awareness only — no decision requested here)
Prior audits proposed `.venv-*/` root patterns (root-level `.venv-linux/x` verified **not ignored** today; existing venvs are covered only by their internal `.gitignore`s) and dump/backup patterns (`*.dump` verified not ignored). These are **not** AUTH-8 elections as documented in the specification/readiness report and are deliberately excluded from the decision table above; the Owner may commission them as a separate `.gitignore` decision block later. Silence here is not approval.

## 3. Consolidated recommendation & recording instructions

| Item | Recommended choice | If Owner prefers otherwise |
|---|---|---|
| AUTH-3 | Option A: `postgres:18.6@sha256:<digest-at-implementation>` both jobs + refresh procedure | Option B (`18.6` tag only) is acceptable fallback; floating `:18` (C) and Alpine (D) not recommended |
| AUTH-8-E1 | (Already decided) Apply U-7 exclusion rule + CI typegen in authorized implementation | n/a — policy decided 2026-12-10 |
| AUTH-8-E2 | Approve `*.tsbuildinfo` ignore | Deferring leaves permanent untracked noise + bulk-stage accident risk |
| AUTH-8-E3 | Approve `!.env.example` negation paired with first `.env.example` creation | Deferral is safe only while no `.env.example` exists |
| AUTH-8-E4 | Approve no-exception (spec template placement) | Any other placement reopens E4 negotiation |

Recording status: the Owner selections are now recorded in the §Decision-table fields above (all APPROVED, 2026-12-10; AUTH-3 Option A, AUTH-8 E1–E4 as specified), closing AUTH-3/AUTH-8 as *decisions*. They do not authorize the edits themselves — applying the PG pin (AUTH-3 implementation) and any `.gitignore` change remain gated by AUTH-1 (master implementation authorization, currently FAIL per the readiness audit) and, for CI changes, AUTH-7 coordination. Decision approval does not equal implementation authorization. Phase 8 remains NOT AUTHORIZED throughout.

## Appendix — Method and safety statement

- Method: re-read of the five mandatory documents' relevant sections; live verification of `.gitignore` contents, `git check-ignore -v` for every candidate path, tracked/untracked status, CI PG declarations by line (credential values not reproduced), Docker Hub tags API for `18.6`/`18`/`18.6-alpine` (accessed 2026-12-10; digests above are public registry metadata, re-verification required at implementation). No files were moved, ignored, unignored, or edited for this brief.
- **Safety:** read-only investigation and documentation only. The sole created file is this brief. `.gitignore` and CI were not modified; no tracking status was changed; no packages were installed; no tests or lockfiles were created/run; nothing was staged or committed; implementation was not begun; the AUTH-3/AUTH-8 recommendations herein were recorded as Project Owner approvals on 2026-12-10 (policy decisions only — not implementation authorization; AUTH-1 remains the master gate).
