# Erasyntech ERP — BFF & Tryton Dependency Project Owner Decision Record

- Record date (machine): 2026-12-10
- Source document (read in full, §§1–11 and Appendices A/B): `planning/implementation/BFF-TRYTON-DEPENDENCY-READINESS-DESIGN.md`
- Prior inputs: `planning/implementation/GIT-REPOSITORY-INTEGRITY-CLASSIFICATION-REPORT.md`; `planning/implementation/GIT-STAGING-READINESS-REVIEW.md`.
- **Status of this record: documentation only. All ten decisions D1–D10 are `APPROVED` (Option A, 2026-12-10 — D4 as a MODIFIED owner-approved hash-verified variant; see each decision field). Approvals are policy decisions only and are not implementation authorization.**
- **Non-authorization:** this record does not authorize implementation, staging, commit, dependency changes, CI changes, Phase 8, or any other work. The recorded D1–D10 approvals (Option A, 2026-12-10; D4 modified hash-verified variant) are policy decisions only and are not implementation authorization. See §Final sections — Non-authorization statement.
- Approved baseline referenced but not re-decided here: Python 3.11 · Tryton 8.0 LTS · `trytond==8.0.15` · `proteus==8.0.0` (per TRYTON-8.0-VERSION-AND-PACKAGE-LOCK.md / OQ-007 record). Decisions D5/D8 preserve it; they do not reopen it.

## Decision records (exactly 10)

## D1 — Build Backend and Tooling

1. **Decision ID and title:** D1 — Build Backend and Tooling
2. **Current state:** Only `platform/pyproject.toml` exists as a manifest, using setuptools (`requires=["setuptools>=68"]`, `setuptools.build_meta`) with PEP 621 metadata, a `[dev]` extra, setuptools package discovery and `[tool.pytest.ini_options]` (design §§2.1, 4.1, S1). `bff/` and `tryton_integration/` have no build backend at all. CI installs platform editable (Job 1) and everything else ad-hoc (Job 2). No uv/hatch configuration exists anywhere in the repo.
3. **Options considered:**
   - Option A — Setuptools for all three packages (`setuptools>=68`, `setuptools.build_meta`, PEP 621) (design §4.1 recommended).
   - Option B — uv project-wide (uv build backend + uv lock/resolution workflow): replace platform backend, adopt uv-managed environments/locks for all packages.
   - Option C — Hatchling/Hatch for all/new packages: new manifests on Hatch PEP 517 backend, platform migrated or left on setuptools (mixed backends).
4. **Recommended option (recommendation only — not an approved decision):** Option A — setuptools for `platform/`, `bff/`, `tryton_integration/` (retain the established precedent; no backend migration in the dependency-implementation phase).
5. **Technical rationale:** Precedent and consistency: one backend idiom across three packages minimises reviewer/CI variance; setuptools ≥68 is already the declared, evidently-working path for `platform/` including `package-data` SQL and editable installs. Reproducibility: backend choice does not itself provide reproducibility — the lockfiles under D4 do — so changing backend now buys little while adding migration risk (platform is the only working example today). CI compatibility: existing Job 1 (`pip install -e ./platform`) works unchanged under A; B/C require CI toolchain changes (uv/hatch installation and caching) before any benefit is testable. Maintenance: setuptools is universally available in pip/CI images with no extra tool pinning.
6. **Alternatives and trade-offs:** Option B (uv): fastest resolution and unified lock/environment tooling, but replaces the only working manifest, changes lock format project-wide, and couples D1+D4+D7 into a bigger migration; justified only if the Owner wants uv as the long-term toolchain and accepts re-validating platform first. Option C (Hatch): clean PEP 517 backend, but no in-repo precedent, mixed-backend risk if platform is not migrated simultaneously, and the same lock-tooling questions as B without uv's resolver benefits. Deferring any backend migration until after D2–D4 land keeps the dependency phase about *declaring* dependencies, not re-platforming builds.
7. **Risks and mitigations:**
   - Risk: setuptools deprecations/behaviour drift over time — mitigated by the D4 lockfiles (build backend version is effectively pinned by the generated environment) and CI trial in the implementation sequence.
   - Risk: choosing A now may make a later uv migration a second change — mitigated by isolating backend choice to `[build-system]` per package (PEP 517 swap is mechanical) and recording the revisit trigger (resolver pain, lock pain) in Owner comments.
   - Risk: `package-dir` discovery for `tryton_integration` (D2) behaves differently per backend — mitigated by proving editable install early in the implementation sequence before CI work.
8. **Dependencies on other decisions:** D1 ↔ D2 (package boundaries/discovery are backend-expressed) ↔ D4 (generator/lock idiom follows backend/tooling). D1 → D7 (CI installs the chosen backend toolchain).
9. **Exact implementation files affected (future phase only; none changed by this record):**
   - ``platform/pyproject.toml` (unchanged under Option A; `[build-system]` only if B/C chosen)`
   - ``bff/pyproject.toml` (future creation, backend per this decision)`
   - ``tryton_integration/pyproject.toml` (future creation, backend per this decision)`
   - ``.github/workflows/ci.yml` (future: toolchain setup/caching if B/C; unchanged pattern if A)`
10. **Project Owner decision field:**
    - Selected option: A
    - Approved / Rejected / Deferred: APPROVED
    - Owner comments: Approved based on the recommended architecture and documented safeguards.
    - Decision date: 2026-12-10
11. **Approval status:** APPROVED — PROJECT OWNER APPROVED (2026-12-10)
    - **Approved policy:** Setuptools build backend for all internal packages, using standard PEP 621 project metadata in `pyproject.toml`.

## D2 — Package Boundaries

1. **Decision ID and title:** D2 — Package Boundaries
2. **Current state:** Three code areas, one manifest. `platform/` = installable `erasyntech-control`/`erasyntech_control`. `bff/` = package `erasyntech_bff` inside `bff/`, but imported everywhere as `bff.erasyntech_bff.*` via repo-root namespace + `sys.path` inserts (`app.py:25-28`, `control_plane_backend.py:13-16`, `mfa.py:25-28`, `tryton_adapter.py:95-98`, all BFF tests); no `bff/__init__.py`, no `bff/tests/__init__.py`. `tryton_integration/` is itself the import package (repo root on path; tests insert it), with no nested package directory. Edges: BFF → platform (hard), BFF → tryton_integration.ir_queue_guard (lazy, `tryton_adapter.py:98`), tryton_integration → trytond only (design §§2.2, 3, 4.3, 5.2).
3. **Options considered:**
   - Option A — Separately installable packages for BFF and Tryton integration; canonical BFF import name `erasyntech_bff`; tryton_integration via setuptools `package-dir` mapping (`tryton_integration = "."`, no source move); distribution names `erasyntech-bff` / `erasyntech-tryton-integration`; internal installs editable in order platform → tryton_integration → bff (design §§4.3, 5.2, 6 recommended).
   - Option B — Separately installable packages; keep `bff.erasyntech_bff` as canonical BFF import name (repo root permanently on sys.path / pytest `pythonpath`).
   - Option C — Single combined package/manifest for BFF+Tryton (one pyproject covering both, trytond as direct BFF dep); tryton_integration layout via Option A mapping or src move.
   - Option D — No installation model: keep sys.path inserts as the designed mechanism, manifests declare external deps only.
4. **Recommended option (recommendation only — not an approved decision):** Option A — separately installable `erasyntech-bff` (canonical import `erasyntech_bff`) and `erasyntech-tryton-integration` (package-dir mapping, no move), BFF declaring internal deps `erasyntech-control` + `erasyntech-tryton-integration` by name, editable installs in dependency order.
5. **Technical rationale:** Boundaries match the real import graph (design §3): tryton_integration has one external runtime dep (`trytond`, `ir_queue_guard.py:18-19`) and stdlib-only siblings, so separate installability is cheap and is what enables the layered CI and unit/proteus split (D7). One owner for the exact Tryton pin (tryton_integration) prevents BFF/CI divergence. Canonical installed import name makes production serving (`uvicorn erasyntech_bff.app:app`) independent of checkout layout and lets the implementation phase delete sys.path hacks. The package-dir mapping avoids moving sources (which would break every existing import/path assumption) while keeping the package installable.
6. **Alternatives and trade-offs:** Option B preserves current test imports short-term but permanently couples runtime to repo-root-on-path and leaves two import names for one module (double-import hazards in scripts/benchmarks). Option C simplifies install count but fuses a single-dep guard package to the FastAPI app, forces trytond into every BFF-only environment, and contradicts the layered CI design. Option D is the status quo formalised: works locally/CI-by-accident, not installable, not production-servable from a wheel/venv alone. Fallback within A: if package-dir discovery misbehaves in the implementation proof step, escalate to Owner — root-level pyproject or src-layout move both require fresh approval (design forbids silent moves).
7. **Risks and mitigations:**
   - Risk: import-name switch (B → `erasyntech_bff.*`) misses a reference and breaks collection (design R3) — mitigated by exhaustive grep-switch in implementation, keeping repo root on pytest `pythonpath` during transition so `bff.tests.test_phase7_closure_security` cross-import still resolves.
   - Risk: package-dir mapping sweeps `tests/` into the distribution — mitigated by discovery proof step and `tests/` having no `__init__.py` (default discovery excludes it; verify, don't assume).
   - Risk: internal name-only deps fail resolution outside the working tree — mitigated by D10 (internal-only distribution; editable installs are the resolution model).
8. **Dependencies on other decisions:** D2 ↔ D1 (discovery/backend expression) ↔ D4 (locks exclude editable internals). D6 depends on D2 (server extra lives on the BFF package). D7 depends on D2 (install order + tier split). D10 depends on D2 (what the internal packages are).
9. **Exact implementation files affected (future phase only; none changed by this record):**
   - ``bff/pyproject.toml` (future creation)`
   - ``tryton_integration/pyproject.toml` (future creation, package-dir mapping)`
   - ``bff/erasyntech_bff/app.py``
   - ``bff/erasyntech_bff/control_plane_backend.py``
   - ``bff/erasyntech_bff/mfa.py``
   - ``bff/erasyntech_bff/tryton_adapter.py``
   - ``bff/tests/test_bff_security_and_tryton.py``
   - ``bff/tests/test_oq013_totp_mfa.py``
   - ``bff/tests/test_phase6_multitenant_platform.py``
   - ``bff/tests/test_phase7_closure_security.py``
   - ``bff/tests/test_phase7_security_and_reliability.py``
   - ``bff/tests/test_tb06_multiworker_shared_state.py``
   - ``scripts/tb06_multiworker_benchmark.py``
   - ``scripts/phase7_load_benchmark.py``
   - ``.github/workflows/ci.yml` (future install-order steps)`
10. **Project Owner decision field:**
    - Selected option: A
    - Approved / Rejected / Deferred: APPROVED
    - Owner comments: Approved based on the recommended architecture and documented safeguards.
    - Decision date: 2026-12-10
11. **Approval status:** APPROVED — PROJECT OWNER APPROVED (2026-12-10)
    - **Approved policy:** Separately installable internal Python packages in canonical order platform → tryton_integration → bff; the documented canonical BFF package name (`erasyntech_bff`) and Tryton `package-dir` mapping are preserved; internal packages remain internal and are not published publicly.

## D3 — Dependency Version Range Policy

1. **Decision ID and title:** D3 — Dependency Version Range Policy
2. **Current state:** Established idiom (platform, S3/S4): floors in pyproject (`boto3>=1.34`, `psycopg[binary]>=3.1`, `pytest>=8`, `tzdata` unpinned), exactness reserved to the lock. Design §7 anchors every proposed BFF/Tryton range in evidence (installed metadata, FastAPI's own `Requires-Dist`, platform lock, Tryton lock document): fastapi installed 0.165.1 (requires-python ≥3.11), pydantic installed 2.14.4 with FastAPI floor `>=2.9.0` and v2 API usage (`app.py:23,91-97`), psycopg installed 3.3.9 (pool extra → `psycopg-pool` 3.3.3), httpx installed 0.29.0 (FastAPI standard extra `>=0.23.0,<1.0`), uvicorn installed 0.55.0, pytest installed/locked 9.2.0. CI today is mostly unpinned (Job 2).
3. **Options considered:**
   - Option A — Evidence-anchored floors + major-version caps where API evidence demands them + exact lock resolution: `fastapi>=0.165.1,<1.0`, `pydantic>=2.9.0,<3`, `psycopg[binary,pool]>=3.1`, `httpx>=0.23.0,<1.0` (dev), `pytest>=8` (dev), `boto3>=1.34` (platform runtime / BFF dev), exact pins only for the approved Tryton baseline `trytond==8.0.15` / `proteus==8.0.0` (design §§4.2, 7 recommended).
   - Option B — Platform-style floors only, no caps (exactness solely via D4 locks).
   - Option C — Exact pins (`==`) directly in pyproject for all dependencies (no ranges).
4. **Recommended option (recommendation only — not an approved decision):** Option A — floors anchored to evidence, caps only at evidenced major-API boundaries (`pydantic<3` for the v2 API actually used, `fastapi<1.0` while FastAPI is pre-1.0), exact resolution delegated to lockfiles (D4), exact pins reserved for the approved Tryton baseline.
5. **Technical rationale:** FastAPI/Pydantic compatibility is the crux: the BFF uses Pydantic v2 semantics (`BaseModel`/`Field(min_length,max_length,gt)` at `app.py:91-97`) and FastAPI's Depends/middleware/testclient surface — a future Pydantic 3 or FastAPI 1.0 is precisely the untested-breaking-change scenario caps exist for, while floors keep the manifest honest about the minimum evidenced version. Floors (not exact pins) preserve the platform idiom (S3) and let locks (D4) carry reproducibility; exact pins in pyproject (C) would duplicate the lock, fight the resolver when platform/BFF/Tryton ranges interact (e.g. psycopg floor `>=3.1` vs trytond[postgresql] `>=3.2` note, design §7), and make every security bump a manifest edit. httpx range is taken verbatim from FastAPI's own metadata evidence, not invented.
6. **Alternatives and trade-offs:** Option B (no caps) is simpler and precedent-pure for platform (which has no caps today), but leaves the two fastest-moving APIs (FastAPI pre-1.0 minors, hypothetical Pydantic 3) guarded only by lock regeneration discipline — acceptable only if D4 review rigor is high. Option C maximises manifest-level determinism but creates two sources of truth (pyproject pins vs locks) and brittle cross-package resolution; rejected in design §4.1/§8 logic. Any cap choice must be re-checked when locks are first generated (implementation proof step).
7. **Risks and mitigations:**
   - Risk: caps block a needed security/minor update — mitigated by lock-regeneration policy (cap bumps are deliberate, reviewed manifest changes).
   - Risk: floors anchored to *installed* versions (fastapi 0.165.1) may be higher than the true minimum the code needs — accepted: they are the minimum *evidenced*, and lowering a floor requires test evidence, not preference.
   - Risk: resolver conflict psycopg `>=3.1` (Erasyntech) vs `>=3.2` (only if `trytond[postgresql]` extra is ever adopted) — mitigated by not adopting that extra in this design (design §7 note).
8. **Dependencies on other decisions:** D3 ↔ D4 (ranges are meaningless without the lock contract; lock generation validates ranges). D5 → D3 (Python floor bounds usable dependency versions). D7 consumes D3 via locks (no unpinned installs).
9. **Exact implementation files affected (future phase only; none changed by this record):**
   - ``bff/pyproject.toml` (future creation; ranges per §§4.2/7)`
   - ``tryton_integration/pyproject.toml` (future creation; exact Tryton pins)`
   - ``platform/pyproject.toml` (only if Owner elects to add caps/floors adjustments — otherwise unchanged)`
   - ``platform/requirements-lock.txt` (future regeneration under D4)`
10. **Project Owner decision field:**
    - Selected option: A
    - Approved / Rejected / Deferred: APPROVED
    - Owner comments: Approved based on the recommended architecture and documented safeguards.
    - Decision date: 2026-12-10
11. **Approval status:** APPROVED — PROJECT OWNER APPROVED (2026-12-10)
    - **Approved policy:** Evidence-based minimum version floors with explicit compatibility upper bounds where justified; exact resolved versions captured in lockfiles (D4); no invented compatibility claims and no widening of supported versions without evidence.

## D4 — Lockfile Strategy

1. **Decision ID and title:** D4 — Lockfile Strategy
2. **Current state:** One lock exists: `platform/requirements-lock.txt` (17 pins, UTF-8 BOM, freeze-style fingerprints, includes pytest 9.2.0 the CI ignores). No BFF/Tryton locks in-repo; the Tryton lock (51 lines incl. `trytond_*` module dists) sits in git-ignored `tryton-dev/` and vanishes on fresh clone/CI. Design §8 proposes per-package locks, fresh-venv generation from the new pyprojects, CI `pip install -r <lock>` + editable internals, externals-only locks, fail-fast on missing lock — with generator/hash choices explicitly left to this decision (D4).
3. **Options considered:**
   - Option A — Freeze-style generation per package (mirrors platform precedent): build fresh Python 3.11 venv from pyproject `[dev]`, capture exact pins to `requirements-lock.txt` (UTF-8, no BOM), externals only (editable internal lines excluded); tryton lock seeded from tryton-dev lock then regenerated/verified; no hash requirement in v1; regenerate lock in same change as any pyproject edit; review lock diffs like code; CI installs lock-then-editables and fails fast if lock missing (design §8 recommended).
   - Option B — pip-tools (`pip-compile` with hashes): hashed locks, `pip install --require-hashes`.
   - Option C — uv lock/resolution project-wide (uv.lock + `uv sync`): requires D1 Option B.
4. **Recommended option (recommendation only — not an approved decision):** Option A — freeze-style per-package locks following the platform precedent, externals-only, no BOM, no hash requirement in the first implementation; update = regenerate in the same reviewed change as the pyproject edit; CI contract = install from lock, fail fast if absent (hashes/tool revisit as a single future project-wide decision).
5. **Technical rationale:** Consistency: platform, BFF and Tryton locks share one human-reviewable idiom (`name==version` lists) that reviewers already understand; `pip install -r` works with the existing CI pip toolchain (D1 Option A) on all three jobs. Externals-only locks avoid pinning internal packages to an index that must never host them (D10) and keep editable-install order (D2) explicit in CI. Seeding the Tryton lock from the evidenced tryton-dev lock preserves the module-distribution pins the proteus tests actually ran against (design §5.2) instead of re-resolving blind. Hashes (B) add supply-chain strength but also hash-maintenance across platforms (binary wheels for psycopg/lxml per-OS) — a project-wide policy choice, not a per-package one; deferring it keeps v1 shippable while recording the residual risk. Option C only coheres with D1-B.
6. **Alternatives and trade-offs:** Option B (pip-tools+hashes): strongest integrity, generated from pyproject inputs (cleaner provenance than freeze), but introduces a new tool to pin/maintain, hash churn across platforms, and diverges from platform's existing lock until platform is also converted — viable as the *revisit* project-wide once D1's long-term toolchain is settled. Option C: best-in-class resolution/locking but is a toolchain migration (D1-B), not a lock-format tweak. Status quo (no BFF/Tryton locks; CI unpinned) rejected: it is the false-green/drift risk the whole design addresses (design R2/R6).
7. **Risks and mitigations:**
   - Risk: freeze captures whatever the generating environment resolved (non-determinism if pyproject ranges are loose) — mitigated by fresh-venv-from-pyproject generation, Python 3.11 pin, capped ranges (D3), and diff review.
   - Risk: no hashes = index compromise not detected by pip — mitigated partially by CI cache keys on lock paths and recorded residual risk; Owner may elect B hashes inside this decision field instead.
   - Risk: lock without `-e` lines diverges from local editable dev envs — mitigated by documenting the two-step install (lock externals, then editables) in READMEs/CI (design §6).
   - Risk: BOM/encoding drift — mitigated by UTF-8-no-BOM generation rule.
8. **Dependencies on other decisions:** D4 ↔ D1 (generator follows backend/toolchain choice) ↔ D2 (externals-only depends on internal-package model) ↔ D3 (lock validates ranges). D7 is the consumer: no D4 contract, no D7 install steps.
9. **Exact implementation files affected (future phase only; none changed by this record):**
   - ``platform/requirements-lock.txt` (future regeneration/normalisation)`
   - ``bff/requirements-lock.txt` (future creation)`
   - ``tryton_integration/requirements-lock.txt` (future creation, seeded from git-ignored `tryton-dev/requirements-tryton-8.0.lock.txt`)`
   - ``bff/pyproject.toml` / `tryton_integration/pyproject.toml` (future creation; lock inputs)`
   - ``.github/workflows/ci.yml` (future: `pip install -r <lock>` steps + lock-keyed caches)`
10. **Project Owner decision field:**
    - Selected option: A (MODIFIED — OWNER-APPROVED hash-verified variant)
    - Approved / Rejected / Deferred: APPROVED
    - Owner comments: Approved based on the recommended architecture and documented safeguards.
    - Decision date: 2026-12-10
11. **Approval status:** APPROVED — PROJECT OWNER APPROVED (2026-12-10)
    - **Approved policy (MODIFIED / OWNER-APPROVED variant of Option A):** Per-package, fully resolved dependency lockfiles generated from the corresponding `pyproject.toml` metadata; all external direct and transitive dependencies pinned **with package hashes**, and hash verification required during CI installation; internal editable packages kept separate from external dependency lock entries; lock-generation and update procedure to be documented (regenerate with any pyproject change, review lock diffs like code, CI fails fast on missing/stale lock). **Modification rationale:** this hash-verified policy expressly supersedes the design's weaker "freeze-style, no hashes in v1" recommendation for D4 — Owner requires supply-chain hash verification from the first generated locks rather than deferring it; the per-package freeze-style lock ownership/format precedent is otherwise retained. The weaker no-hashes proposal is not preserved.

## D5 — Python Version Matrix

1. **Decision ID and title:** D5 — Python Version Matrix
2. **Current state:** Approved baseline is Python 3.11 (platform `requires-python>=3.11`, CI `python-version: "3.11"`, lock-document Python 3.11.9/PG 18.6). Evidence floors: trytond/proteus metadata `>=3.10`, fastapi 0.165.1 and uvicorn 0.55.0 `>=3.11`, psycopg/pytest `>=3.10`. No CI job tests any other Python; `DATABASE-VERSION-COMPATIBILITY-ANALYSIS.md` (§4.2/§10.4, design §5.3) marks Python 3.10–3.12 vs Tryton compatibility unverified/inferred and keeps the version decision open (OQ-007 at its writing). Code uses `from __future__ import annotations` + `X | None` annotations and `slots=True` dataclasses (3.10+ constructs) — compatible with, but not evidence for, other interpreters.
3. **Options considered:**
   - Option A — Supported/tested = Python 3.11 only. Manifests declare `requires-python = ">=3.11"` (platform precedent, S2); support claims cover 3.11 only; wider testing deferred until a dedicated matrix decision with CI evidence.
   - Option B — Strict declaration `>=3.11,<3.12` in all manifests (installer-enforced single-version support).
   - Option C — Wider matrix now: test/support 3.11 + 3.12 (and/or 3.10) via CI matrix jobs in the implementation phase.
4. **Recommended option (recommendation only — not an approved decision):** Option A — preserve the approved 3.11 baseline as the only supported/tested version; manifests keep `>=3.11` (platform precedent); no claim is made for any other version; wider support is deferred to a future evidence-based decision.
5. **Technical rationale:** D5 must not claim untested versions are supported (tasking): only 3.11 has CI, lockfile, Tryton-lock, and local-env evidence. Option A keeps the declaration consistent with the existing platform manifest (changing platform to `<3.12` would itself be an unreviewed behaviour change) while the *support statement* in README/CI is honestly 3.11-only. Tryton 8.0.15's own floor (≥3.10) and FastAPI's (≥3.11) make 3.11 the exercised intersection (design §§5.1, 7). Deferral is not rejection: metadata floors show 3.12 is plausible, but plausibility is not support.
6. **Alternatives and trade-offs:** Option B gives installer-level honesty but diverges from platform's existing `>=3.11` (would need a platform manifest change + rationale for why platform packages differ) and hard-blocks developers on 3.12 from even installing to experiment. Option C spends implementation-phase effort on matrix CI before the single-version locks (D4) even exist — sequencing waste; 3.12 verification also interacts with D8 (8.2-era Python claims) and psycopg/trytond wheel availability, which only a trial can settle.
7. **Risks and mitigations:**
   - Risk: `>=3.11` lets users install on untested 3.12+ and file spurious bug reports — mitigated by explicit supported-version statement (README/CI) and by locks generated/served for 3.11.
   - Risk: 3.11 EOL pressure later forces a rushed matrix expansion — mitigated by recording the trigger (CI matrix addition) as future work in the implementation sequence.
8. **Dependencies on other decisions:** D5 → D3 (Python floor bounds dependency floors, esp. FastAPI/uvicorn ≥3.11). D5 → D7 (CI matrix shape). D8 ↔ D5 (Python/Tryton compatibility evidence is 8.2-era research; baseline remains 3.11+8.0.x).
9. **Exact implementation files affected (future phase only; none changed by this record):**
   - ``bff/pyproject.toml` (future creation; `requires-python`)`
   - ``tryton_integration/pyproject.toml` (future creation; `requires-python`)`
   - ``platform/pyproject.toml` (unchanged under Option A)`
   - ``.github/workflows/ci.yml` (future: single 3.11 version vs matrix, per this decision)`
   - ``bff/README.md` / `tryton_integration/README.md` (future creation; supported-version statement)`
10. **Project Owner decision field:**
    - Selected option: A
    - Approved / Rejected / Deferred: APPROVED
    - Owner comments: None
    - Decision date: 2026-12-10
11. **Approval status:** APPROVED — PROJECT OWNER APPROVED (2026-12-10)
    - **Approved policy:** Python 3.11 remains the only supported and tested Python baseline for the BFF and Tryton dependency architecture. Wider Python-version support is deferred until separate compatibility research, testing, and Project Owner approval. This approval is a policy decision only and is not implementation authorization.

## D6 — Uvicorn Packaging

1. **Decision ID and title:** D6 — Uvicorn Packaging
2. **Current state:** Uvicorn is imported only by benchmark/ops scripts (`scripts/tb06_multiworker_benchmark.py`, `scripts/phase7_load_benchmark.py`; installed evidence 0.55.0, `Requires-Python>=3.11`), never by `bff/` runtime code (design §§3.1, 7). Yet the BFF must be served by *some* ASGI server in production, and CI Job 2 installs `uvicorn` unpinned today. The BFF design §4.2 proposes an optional `[server]` extra, explicitly flagged as decision D6.
3. **Options considered:**
   - Option A — Optional server extra on the BFF package: `[project.optional-dependencies] server = ["uvicorn>=0.55.0"]`; installed only for serving/benchmark environments (`pip install -e ./bff[server]`), locked when that environment is generated.
   - Option B — Runtime dependency of erasyntech-bff (always installed with the library).
   - Option C — Development/test dependency only (`[dev]` extra), on the grounds that benchmarks are dev tools and production serving is a deployment-image concern outside the package.
4. **Recommended option (recommendation only — not an approved decision):** Option A — optional `[server]` extra (`uvicorn>=0.55.0`, floor = installed evidence).
5. **Technical rationale:** Import analysis is decisive for placement: a library that never imports uvicorn should not force it on every consumer (BFF unit-test environments, embedding uses), which rules out B as the default. But serving the app is a first-class, documented use (scripts already run it in-process via uvicorn), so C understates it and leaves production installs to tribal knowledge. The extra pattern is the PEP 621-native middle ground and mirrors the `[dev]` extra precedent (S3); lock generation for serving/benchmark environments can include `[server]` explicitly (D4 note).
6. **Alternatives and trade-offs:** Option B: simplest ops story (one install command serves), at the cost of coupling library installs to a server choice the Owner may replace (e.g. container-level server pinning) and inflating minimal test envs. Option C: keeps the package lean and matches today's script-only imports literally, but then the production serve command is undocumented by the package and CI benchmark jobs need yet another ad-hoc install — the pattern this design exists to remove. If deployment images later own server pinning, A can be retired by Owner decision without touching library code.
7. **Risks and mitigations:**
   - Risk: two install flavours ([dev] vs [server]) confuse operators — mitigated by README serve instructions in the implementation phase.
   - Risk: uvicorn version floor 0.55.0 ages — mitigated by lock regeneration policy (D4) for serving environments.
8. **Dependencies on other decisions:** D6 depends on D2 (the extra lives on the separately-installable BFF package). D6 → D4/D7 (whether CI benchmark/serving steps install `[server]`, and whether any lock includes it).
9. **Exact implementation files affected (future phase only; none changed by this record):**
   - ``bff/pyproject.toml` (future creation; `[server]` extra)`
   - ``bff/requirements-lock.txt` (future; only if serving env is locked)`
   - ``scripts/tb06_multiworker_benchmark.py``
   - ``scripts/phase7_load_benchmark.py``
   - ``.github/workflows/ci.yml` (future: server-extra install only where benchmarks/serving are exercised)`
10. **Project Owner decision field:**
    - Selected option: A
    - Approved / Rejected / Deferred: APPROVED
    - Owner comments: Approved based on the recommended architecture and documented safeguards.
    - Decision date: 2026-12-10
11. **Approval status:** APPROVED — PROJECT OWNER APPROVED (2026-12-10)
    - **Approved policy:** Uvicorn as an optional `[server]` extra on the BFF package, kept separate from the minimum BFF library/runtime dependency set.

## D7 — CI Test Topology

1. **Decision ID and title:** D7 — CI Test Topology
2. **Current state:** Today (design §6): Job 1 platform (`pip install -e ./platform pytest` unpinned, `pytest platform/tests`, real PG service); Job 2 combined (`pip install <7 unpinned names>`, single `pytest bff/tests tryton_integration/tests`) despite SS4-style process-global state — proteus `set_trytond` per file/DB (`test_oq018…:25`, `test_phase6…:157`), `trytond.config.update_etc`/`Pool.start()` (`test_phase3…:90-94`, adapter `ensure_started`), TB-02 global sqlite config mutation/restore (`:42-43,118`); and silent `pytest.skip` whenever git-ignored `tryton-dev/trytond.conf`/`.admin_pass` are absent (always in CI) — Job 2 can be green with zero Tryton coverage (§2.2). Frontend Job 3 is sound and untouched (D9 aside).
3. **Options considered:**
   - Option A — Split tiers with isolation and provisioning (design §6 recommended): platform job installs from lock + editable (D4); new bff unit job (bff lock + editables in D2 order; Tryton-bound tests explicitly deselected-with-report or provisioned — implementer's recorded sub-choice); proteus tier installs tryton_integration lock (+editables), provisions ephemeral in-runner trytond.conf (from a committed template)/admin-pass/disposable DBs, then runs one pytest process per cluster (phase3, phase4, oq018, oq019, tb02 pair, Tryton-bound BFF files); provisioning failure fails the tier (never skips); frontend job unchanged; caches keyed per lockfile.
   - Option B — Keep one combined BFF+Tryton job/process, only swapping installs to locks+editables (topology unchanged).
   - Option C — Option A tiers, plus pytest-forked/xdist-style in-process isolation plugins instead of per-file processes.
4. **Recommended option (recommendation only — not an approved decision):** Option A — split jobs/invocations with per-cluster processes, ephemeral in-runner Tryton fixture provisioning, lock-based installs in D2 order, and explicitly reported skips/deselections (zero silent skips in the provisioned tier).
5. **Technical rationale:** Process-global state is evidenced, not hypothetical: three different global-mutation mechanisms across the test files (§2.2) make single-process runs order-dependent; per-cluster processes are the minimal mechanism that isolates them without new test-runner dependencies (C adds a plugin whose Tryton/Pool fork-safety is itself unproven). Provisioning converts R1 false-green into real coverage: template-generated conf + runner-local secrets (names/paths only in-repo; values generated in-runner, never committed) + disposable DBs on the existing PG service pattern. Install order platform → tryton_integration → bff follows the import graph (D2) and the locks-first contract (D4) replaces Job 2's unpinned line (R6).
6. **Alternatives and trade-offs:** Option B fixes installs but preserves both defects (shared global state, silent skips) — the two findings that most undermine CI trust. Option C could reduce per-process overhead but introduces fork-interaction risk with Tryton Pool/DB connections and a new dependency to lock/review; revisit only with evidence. Costs of A acknowledged: more CI minutes (multiple venvs/processes) and the template/provisioning code to maintain — accepted trade-off for honest signal; cache keys per lock (design §6.5) bound the pain.
7. **Risks and mitigations:**
   - Risk: provisioning template drifts from local tryton-dev conf that tests were written against — mitigated by deriving template fields from test expectations (`TRYTON_CONF` path/DB names, `TRYTONPASSFILE` handling in `test_phase6…:112`) and failing loud on mismatch.
   - Risk: per-file processes multiply Tryton DB setup time — mitigated by disposable-DB lifecycle per tier and accepting the cost explicitly in this decision.
   - Risk: marker/deselect complexity for Tryton-bound BFF tests — mitigated by the recorded sub-choice (deselect-with-report in unit tier is acceptable only if the proteus tier runs them; union coverage must be auditable).
   - Risk: leaked in-runner secrets — mitigated by generation-in-runner only, git-ignored/absent from repo (paths already ignored via `tryton-dev/`), no values in logs (design principle §6).
8. **Dependencies on other decisions:** D7 depends on D1 (CI toolchain), D2 (install order/package bounds), D3+D4 (lock-based installs), D5 (single Python 3.11 for v1). D7 is blocked until D1–D5 are decided; D6 only if benchmark steps join CI.
9. **Exact implementation files affected (future phase only; none changed by this record):**
   - ``.github/workflows/ci.yml` (future: job split, lock installs, provisioning steps, per-cluster invocations, cache keys)`
   - ``tryton_integration/trytond.conf.template` (future creation; no secret values)`
   - ``bff/requirements-lock.txt` / `tryton_integration/requirements-lock.txt` / `platform/requirements-lock.txt` (future inputs)`
   - ``tryton_integration/tests/test_phase3_core_erp.py``
   - ``tryton_integration/tests/test_phase4_operations.py``
   - ``tryton_integration/tests/test_oq018_localization_and_currency.py``
   - ``tryton_integration/tests/test_oq019_tryton_bd_tax.py``
   - ``tryton_integration/tests/test_tb02_ir_queue_integration.py``
   - ``bff/tests/test_bff_security_and_tryton.py``
   - ``bff/tests/test_oq013_totp_mfa.py``
   - ``bff/tests/test_phase6_multitenant_platform.py``
   - ``bff/tests/test_phase7_security_and_reliability.py``
10. **Project Owner decision field:**
    - Selected option: A
    - Approved / Rejected / Deferred: APPROVED
    - Owner comments: Approved based on the recommended architecture and documented safeguards.
    - Decision date: 2026-12-10
11. **Approval status:** APPROVED — PROJECT OWNER APPROVED (2026-12-10)
    - **Approved policy:** Separate test tiers and isolated pytest processes where backend binding requires isolation; CI provisions its own disposable Tryton test environment; required integration tests must not silently skip into a false-green result; intentional skips are reported explicitly.

## D8 — Tryton 8.2 Evidence Reconciliation

1. **Decision ID and title:** D8 — Tryton 8.2 Evidence Reconciliation
2. **Current state:** Approved runtime baseline is Tryton 8.0 LTS with `trytond==8.0.15`/`proteus==8.0.0` (lock document, OQ-007-approved; CI pins; installed envs; code enforces series 8.0 at `dependency_gate.py:16,181`). Against that, 1,151 lines in 79 files reference Tryton 8.2 — overwhelmingly Phase-1/2 research on a provisional 8.2.4 baseline while OQ-007 was open (design §5.3, Appendix A): tracked research (`TRYTON-CAPABILITY-RESEARCH.md:7,56-60`), tracked planning evidence (`TRYTON-DEPENDS-EVIDENCE-LOG.md` EVD rows at tag 8.2.4; `ACTIVATION-DEPENDENCY-GRAPH-V2.md:271` “valid only for Tryton 8.2.4”), compatibility analysis that *keeps the decision open* (`DATABASE-VERSION-COMPATIBILITY-ANALYSIS.md:260`), and decision-package options (`MASTER-PROJECT-OWNER-DECISION-PACKAGE.md:63,71-72`). Two Class-C exceptions: tracked migration comment `sql/002…:8` (“8.2.4 scope”) and excluded J-script check-string `verify_proposal.py:36`.
3. **Options considered:**
   - Option A — Preserve 8.0 baseline; commission scoped re-verification of 8.2.4 evidence against 8.0.15 before relying on it for runtime claims; annotate applicability in new documentation only; never edit applied migrations or rewrite historical research (design §§5.3, 9-D8, 10.8 recommended).
   - Option B — Accept 8.2.4 evidence as transferable to 8.0.15 without re-verification (docs treated as if baseline-equal).
   - Option C — Reopen the baseline choice (8.0 LTS vs 8.2 current) as a fresh Owner decision, suspending dependency implementation until resolved.
4. **Recommended option (recommendation only — not an approved decision):** Option A — 8.0 LTS/`trytond==8.0.15`/`proteus==8.0.0` stands; 8.2.4-collected evidence is treated as provisional research requiring targeted re-verification against 8.0.15 (below); reconciliation is documentation-only (new applicability note), with applied migrations untouched and historical research unrewritten.
5. **Technical rationale:** **What requires re-verification against 8.0.15:** (1) module existence and `tryton.cfg` `depends`/`extras_depend` edges in `TRYTON-DEPENDS-EVIDENCE-LOG.md` (EVD-001…EVD-023+) and derived graphs/matrices (`ACTIVATION-DEPENDENCY-GRAPH-V2`, `MOD-ID-*`, `MODULE-ACTIVATION-RULES-V2`) — edges were Tier-1-verified at 8.2.4 tag, series equivalence is asserted nowhere; (2) the seeded module-registry scope/confidence in `sql/002` (comment: “8.2.4 scope”) vs 8.0.15 distribution set in the tryton-dev lock (`trytond_account==8.0.6` etc.); (3) API/behaviour claims the code leans on — access-rights levels, `ir.queue` execution-without-access-check (TB-02 premise, `queue_context.py` docstring), Pool/Transaction semantics used by `ir_queue_guard`/`tryton_adapter` — insofar as research cites 8.2 docs; (4) Python/PostgreSQL/Psycopg compatibility matrices in `DATABASE-VERSION-COMPATIBILITY-ANALYSIS.md` (self-marked unverified combos) — runtime proof exists only for Python 3.11.9 + PG 18.6 + psycopg 3.3.9 (lock document). **Mitigating fact:** `dependency_gate` already re-verifies series/version/depends against the *installed* 8.0 distributions fail-closed at runtime — re-verification closes the documentation gap, it does not create the first runtime check. **Explicit prohibitions:** do not edit `sql/002` or any applied migration (checksum ledger in `migrations.py` — a comment edit breaks applied databases, S7); do not silently rewrite 8.2 research files (annotate via new doc).
6. **Alternatives and trade-offs:** Option B is unsafe: at least one tracked doc limits its own validity to 8.2.4 (`ACTIVATION-DEPENDENCY-GRAPH-V2.md:271`), and 8.0↔8.2 series differences (module additions/removals, depends changes, RPC surface notes) are exactly what the evidence asserts — transferring without checking repeats the silent-reconciliation error the tasking forbids. Option C contradicts the recorded OQ-007-approved baseline (lock document) and would stall dependency work (D1–D7) on a framework-version debate the Owner has already settled for runtime; if the Owner *wants* to reopen it, that is a new decision superseding the lock document, with migration-path consequences (series-by-series upgrades per `DATABASE-VERSION…:177`) far beyond packaging.
7. **Risks and mitigations:**
   - Risk: re-verification finds 8.0/8.2 divergences in depends edges — mitigated by dependency_gate runtime enforcement (fail-closed) and by scoping re-verification to the modules the Phase 3/4 tests and registry seed actually use first.
   - Risk: documentation annotation goes stale — mitigated by dating/scoping the applicability note to trytond 8.0.15 and the EVD rows it covers.
   - Risk: pressure to 'just fix' the sql/002 comment — mitigated by S7 prohibition recorded here; discrepancy is documented, never edited in place.
8. **Dependencies on other decisions:** D8 ↔ D5 and the approved Tryton baseline (8.0 LTS / 8.0.15 / 8.0.0) — baseline preserved by D8 itself. D8 does NOT block D1–D7 packaging (which targets 8.0.15 explicitly); it blocks *relying on* 8.2 evidence for runtime/activation claims until re-verified. D8 ↔ D3 (module-distribution pins in locks are 8.0.x evidence, not 8.2).
9. **Exact implementation files affected (future phase only; none changed by this record):**
   - ``planning/implementation/TRYTON-8.0-VERSION-AND-PACKAGE-LOCK.md` (future applicability annotation pointing to re-verification results)`
   - ``planning/module-planning/TRYTON-DEPENDS-EVIDENCE-LOG.md` (evidence source — NOT rewritten; annotated only via new doc)`
   - ``planning/module-planning/ACTIVATION-DEPENDENCY-GRAPH-V2.md` / `MOD-ID-TRYTON-MAPPING.md` / `MODULE-ACTIVATION-RULES-V2.md` (same: no silent rewrite)`
   - ``planning/database-design/DATABASE-VERSION-COMPATIBILITY-ANALYSIS.md` (same)`
   - ``tryton_integration/dependency_gate.py` (runtime checker — unchanged unless re-verification findings require it)`
   - ``tryton_integration/requirements-lock.txt` (future; 8.0.x module pins are the re-verification substrate)`
   - `EXPLICITLY EXCLUDED: `platform/erasyntech_control/sql/002_module_registry_and_entitlements.sql` and all applied migrations (checksum-immutable)`
10. **Project Owner decision field:**
    - Selected option: A
    - Approved / Rejected / Deferred: APPROVED
    - Owner comments: Approved based on the recommended architecture and documented safeguards.
    - Decision date: 2026-12-10
11. **Approval status:** APPROVED — PROJECT OWNER APPROVED (2026-12-10)
    - **Approved policy:** The Tryton 8.0.15 runtime baseline and Python 3.11 baseline are preserved; existing Tryton 8.2.4 research evidence is re-evaluated against the 8.0.15 baseline before use for runtime dependency decisions; already-applied migration history/checksums are never rewritten or altered to accommodate dependency changes; historical research is preserved and version-specific limitations are recorded.

## D9 — Frontend Node/pnpm Pinning

1. **Decision ID and title:** D9 — Frontend Node/pnpm Pinning
2. **Current state:** Adjacent frontend reproducibility (not Python packaging). Today Node 22 and pnpm 11 exist **only** as CI Job 3 settings (`setup-node` node-version "22"; `pnpm/action-setup` version 11 — major-only), plus the `pnpm-lock.yaml` cache path. The repo carries no `.nvmrc`, no `packageManager` field in `frontend/package.json`, and no Node version guidance in frontend docs; local developers/CI runners can silently diverge (design §§2.1, 6.4, D9). The pnpm frozen-lockfile workflow itself is sound and preserved (S6).
3. **Options considered:**
   - Option A — Pin in-repo at the CI-evidenced majors: add `frontend/.nvmrc` (Node 22 line) and `packageManager` in `frontend/package.json` (pnpm 11 line; exact patch confirmed against the environment that generated `pnpm-lock.yaml` during implementation), and have CI read/align with those pins (setup-node `node-version-file`, pnpm setup from packageManager) with a guard that CI majors match.
   - Option B — Status quo: CI-only pins (majors in workflow YAML), no in-repo pinning files.
   - Option C — Full exact pinning regime: exact Node/pnpm patch versions in-repo + CI enforcement that fails on drift, beyond the majors.
4. **Recommended option (recommendation only — not an approved decision):** Option A — record Node 22 / pnpm 11 in-repo (`.nvmrc` + `packageManager`), CI aligned to the same pins; treat as a small independent frontend-hygiene change.
5. **Technical rationale:** Reproducibility: the frozen lockfile already guarantees dependency-graph exactness, but interpreter/package-manager majors are the remaining unpinned axis — pnpm major changes alter lockfile handling and build behaviour, Node major changes crypto/TLS/engine behaviour; pinning the evidenced majors in-repo makes local dev, CI, and future contributors converge by construction rather than by reading workflow YAML. Independence: D9 touches no Python decision (D1–D8, D10 unaffected) and needs no lock regeneration on the Python side; the only Python-adjacent risk is accidental edits to `pnpm-lock.yaml`, which Option A forbids (packageManager field does not rewrite the lock). Exact-patch pinning (C) is brittle against patch/security updates and exceeds the evidence (CI today evidences majors only).
6. **Alternatives and trade-offs:** Option B costs nothing and loses nothing on CI today, but leaves every non-CI environment to guess versions — the same class of drift D4 exists to prevent on the Python side. Option C maximises determinism but creates churn (every Node/pnpm patch becomes a reviewed pin bump) disproportionate to a majors-level risk already mostly covered by the lockfile. If the Owner prefers B, D9 can be Deferred with no consequence to D1–D8/D10.
7. **Risks and mitigations:**
   - Risk: `packageManager` field triggers Corepack version enforcement in some environments — mitigated by confirming Corepack behaviour during implementation and matching the pnpm major CI already uses.
   - Risk: `.nvmrc` ignored by Windows contributors (nvm-windows reads different files) — mitigated by README note (future) naming Node 22/pnpm 11 explicitly; pin files are guidance, CI remains the enforcer.
8. **Dependencies on other decisions:** D9 ↔ frontend CI only (Job 3). Independent of D1–D8/D10; may be approved/deferred any time without affecting Python packaging decisions.
9. **Exact implementation files affected (future phase only; none changed by this record):**
   - ``frontend/.nvmrc` (future creation)`
   - ``frontend/package.json` (future: `packageManager` field only — explicitly scoped by this decision)`
   - ``.github/workflows/ci.yml` (future: frontend job alignment only)`
   - ``frontend/AGENTS.md` (future: version note, optional)`
10. **Project Owner decision field:**
    - Selected option: A
    - Approved / Rejected / Deferred: APPROVED
    - Owner comments: None
    - Decision date: 2026-12-10
11. **Approval status:** APPROVED — PROJECT OWNER APPROVED (2026-12-10)
    - **Approved policy:** Node.js 22 and pnpm 11 must be pinned at project level; local development and CI must use the same pinned versions; `pnpm-lock.yaml` is preserved as the frontend dependency source of truth; frontend tooling remains separate from Python packaging. This approval is a policy decision only and is not implementation authorization — recording it does not itself implement the pinning (no `package.json`, `.nvmrc`, or CI change is made by this record).

## D10 — Internal Package Distribution

1. **Decision ID and title:** D10 — Internal Package Distribution
2. **Current state:** Today internal packages are never distributed: `platform` is installed editable from the tree (CI Job 1), BFF/Tryton integration are not installed at all (sys.path hacks, design §2.2), and design §§4.2/8 scope out PyPI publication (`erasyntech-control`/`erasyntech-bff`/`erasyntech-tryton-integration` resolved from the working tree; locks contain externals only; no credentialed indices). Tasking requires preserving internal-only distribution unless the Owner explicitly decides otherwise.
3. **Options considered:**
   - Option A — Internal-only, working-tree distribution (recommended): no public PyPI publication of Erasyntech internal packages; dev/CI resolution = editable installs from the checkout in D2 order; manifests name internal distributions but no index ever hosts them; locks exclude editable internals (D4).
   - Option B — Private index distribution: publish internal packages (versioned wheels) to an Owner-controlled private index; CI/dev install from it with credentials injected via environment (never committed), locks may then pin internal versions.
   - Option C — Public PyPI publication under the Erasyntech names (explicit Owner override of the internal-only requirement).
4. **Recommended option (recommendation only — not an approved decision):** Option A — preserve internal-only distribution: editable working-tree installs, no public (or private-index) publication in the dependency-implementation phase; any future index is a separate, credentialed design.
5. **Technical rationale:** Security/IP posture: these packages encode tenant-resolution, entitlement and gate logic for a pre-release commercial SaaS product — public availability (C) leaks architecture and creates typosquat/dependency-confusion surface for zero current benefit (single-repo consumers only). Option A matches every existing evidenced mechanism (editable platform install is the only install that has ever worked in CI) and keeps D4 locks index-free. Option B is a legitimate future step (versioned deploys, consumer services outside the monorepo) but requires index hosting, credential management, versioning/release process, and lock-format changes (internal pins) — a project of its own, correctly out of scope here.
6. **Alternatives and trade-offs:** Option B trade-off: cleaner consumer installs and immutable internal versions, bought with index operations + secret handling + release cadence obligations the project does not yet have. Option C: maximal convenience/visibility, unacceptable default for internal ERP control-plane code without an explicit Owner threat-model acceptance — this record does not recommend it under any currently evidenced need. Deferring B/C costs nothing while all consumers live in this repo.
7. **Risks and mitigations:**
   - Risk: editable-tree installs tie environments to a checkout (no standalone wheel consumption) — accepted for internal-only phase; mitigated by D2's install-order contract.
   - Risk: name-only internal deps could accidentally resolve to a public namesake if editable installs are skipped — mitigated by CI fail-fast lock/install steps (D7) and by never configuring a public index fallthrough for internal names in implementation (documented in READMEs).
   - Risk: future private-index credentials leak into locks/config — mitigated by the standing rule (design §8): indices via CI environment only, never committed values; any B adoption needs its own security review.
8. **Dependencies on other decisions:** D10 depends on D2 (what the internal packages/boundaries are). D10 ↔ D4 (externals-only locks under A; internal pins under B). D10 → D7 (CI resolution model). Defaults to A unless Owner explicitly selects B/C in the decision field.
9. **Exact implementation files affected (future phase only; none changed by this record):**
   - ``bff/pyproject.toml` / `tryton_integration/pyproject.toml` / `platform/pyproject.toml` (future: internal deps by name only, per D2/D10 outcome)`
   - ``bff/requirements-lock.txt` / `tryton_integration/requirements-lock.txt` / `platform/requirements-lock.txt` (future: externals-only under Option A)`
   - ``.github/workflows/ci.yml` (future: editable installs; any index config via environment secrets only)`
   - ``bff/README.md` / `tryton_integration/README.md` (future: install-from-checkout instructions)`
10. **Project Owner decision field:**
    - Selected option: A
    - Approved / Rejected / Deferred: APPROVED
    - Owner comments: Approved based on the recommended architecture and documented safeguards.
    - Decision date: 2026-12-10
11. **Approval status:** APPROVED — PROJECT OWNER APPROVED (2026-12-10)
    - **Approved policy:** Internal-only package distribution — no public PyPI publication — with internal packages installable through the documented repository/workspace (editable working-tree) workflow.

## Consolidated recommendation matrix

| ID | Decision | Option recorded (Owner-approved 2026-12-10; see decision fields) | Approval status |
|---|---|---|---|
| D1 | Build Backend and Tooling | A — Setuptools for all three packages (platform precedent) | APPROVED — Option A (2026-12-10) |
| D2 | Package Boundaries | A — Separately installable BFF + Tryton packages; canonical `erasyntech_bff`; tryton `package-dir` mapping; order platform → tryton_integration → bff | APPROVED — Option A (2026-12-10) |
| D3 | Version Range Policy | A — Evidence floors + major caps (`pydantic<3`, `fastapi<1.0`) + lock exactness; exact pins only for Tryton baseline | APPROVED — Option A (2026-12-10) |
| D4 | Lockfile Strategy | A (MODIFIED) — Per-package fully-resolved locks generated from pyproject, all external direct+transitive pinned **with hashes, hash verification required in CI**, internals separate/editable, regenerate-with-pyproject-change, CI fail-fast (supersedes no-hashes v1) | APPROVED — Option A MODIFIED, hash-verified (2026-12-10) |
| D5 | Python Version Matrix | A — 3.11 only supported/tested; `>=3.11` declaration; wider support deferred | APPROVED — Option A (2026-12-10) |
| D6 | Uvicorn Packaging | A — Optional `[server]` extra (`uvicorn>=0.55.0`) | APPROVED — Option A (2026-12-10) |
| D7 | CI Test Topology | A — Split tiers, per-cluster pytest processes, ephemeral in-runner Tryton fixture, reported skips, lock-based installs | APPROVED — Option A (2026-12-10) |
| D8 | Tryton 8.2 Evidence | A — Preserve 8.0 baseline; re-verify 8.2.4 evidence vs 8.0.15; annotate only; never edit applied migrations/research | APPROVED — Option A (2026-12-10) |
| D9 | Frontend Node/pnpm Pinning | A — In-repo Node 22 + pnpm 11 pins (`.nvmrc` + `packageManager`), CI aligned (adjacent/independent) | APPROVED — Option A (2026-12-10) |
| D10 | Internal Distribution | A — Internal-only working-tree (editable) distribution; no public PyPI; private index = separate future design | APPROVED — Option A (2026-12-10) |

## Decisions that can be approved independently

- **D9** — fully independent (frontend CI hygiene; no Python dependency). Can be approved, rejected, or deferred at any time with zero effect on D1–D8/D10.
- **D5** — can be approved independently as a support statement (3.11-only), noting it then constrains D3 floors and D7 matrix shape.
- **D6 subsumed by D2:** the `[server]` extra question can only be recorded once D2 establishes that a BFF package exists to carry it; after D2, D6 is independently approvable.

## Decisions that should be approved together

- **D1 + D2 + D4** (toolchain ↔ boundaries ↔ locks): backend choice determines discovery syntax and lock generation; package boundaries determine lock contents (externals-only); approving one without the others forces rework.
- **D3 + D4** (ranges ↔ locks): floors/caps are only meaningful with the lock contract that validates and pins them; exact-pin Tryton baseline interacts with lock seeding.
- **D2 + D10** (boundaries ↔ distribution): separate installability assumes a resolution model; D10-A (editable tree) is the model D2's install order presumes. Selecting D10-B/C would require revisiting D2/D4 lock contents.
- **D7 after D1+D2+D3+D4+D5** (see blocking set): CI topology consumes all of them.

## Blocking decisions for dependency implementation

- **Hard blockers (implementation cannot start coherently without them): D1, D2, D3, D4, D5 — all now APPROVED (2026-12-10; D4 as the modified hash-verified variant).** D7's design depends on all five (toolchain, install order, ranges, locks, Python version). Approval removes decision blockage only; it does not authorize implementation.
- **Blocking for CI work specifically: D7** (in addition to the five above) — manifests/locks can be created without D7, but CI must not be rewritten until D7's topology is chosen. **D7 is now APPROVED (2026-12-10); this does not by itself authorize CI changes.**
- **Blocking for evidence reliance (not for packaging): D8 — now APPROVED (2026-12-10).** Packaging targets the 8.0.15 baseline regardless; D8 blocks *trusting* 8.2.4-collected module/depends/compatibility evidence for runtime/activation claims until re-verified.
- **Non-blocking:** D6 (extra can be added/revised after the BFF package exists), D9 (independent frontend hygiene), D10 beyond its default (Option A is the no-action default; only B/C selections would become blocking design inputs).

## Implementation sequence after approval (only if/when the Owner approves; this record authorizes none of it)

1. Owner selections/dates are now recorded in each decision field above (all ten APPROVED, 2026-12-10; D4 modified hash-verified variant) — recording them did not authorize this sequence; a separate explicit implementation authorization is still required before step 2.
2. Create `tryton_integration/pyproject.toml` (D1/D2) + seed `tryton_integration/requirements-lock.txt` from the git-ignored tryton-dev lock (D4); prove editable install + `package-dir` discovery. [Design §10.2]
3. Create `bff/pyproject.toml` (D1/D2/D3/D6); prove editable resolution of internal deps in D2 order. [Design §10.3]
4. Generate both locks from fresh Python 3.11 venvs (D4/D5); normalize encoding; review diffs including Tryton module dists. [Design §10.4]
5. Rewrite CI per D7 (split tiers, ephemeral Tryton fixture from template, per-cluster processes, reported skips, lock-keyed caches); frontend job per D9 if approved. [Design §10.5]
6. Optional cleanup if D2-A approved: remove sys.path inserts, switch canonical BFF imports, add READMEs/`.env.example`. [Design §10.6]
7. Clean-checkout CI trial: locks + editables only; proteus tier executes with zero silent skips; frontend job unchanged. [Design §10.7]
8. D8 re-verification work package + documentation-only applicability note; no applied-migration or research rewrites. [Design §10.8]

## Non-authorization statement

**This Project Owner Decision Record is documentation only and is NOT implementation authorization.** It does not approve, and must not be read as approving: any implementation or other work, notwithstanding the recorded policy approvals (all ten decisions D1–D10 are APPROVED — Option A, 2026-12-10, as recorded in their decision fields, D4 as a modified hash-verified variant; approval of a decision is a policy decision only and authorizes no file change, installation, test, CI change, staging, or commit); creation or modification of any `pyproject.toml`, requirements file, lockfile, CI workflow, `.gitignore`, source file, test file, or configuration; installation/upgrading/removal of any package; execution of tests, staging, deployment, AWS, database, or infrastructure scripts; any Git add/commit/reset/clean/checkout; Phase 8 (not authorized, not treated as authorized); or any change to existing governance approvals. Recommendations herein are proposals for Project Owner consideration only. Implementation, if any, requires a separate explicit Owner authorization after the relevant decisions are recorded as Approved.

## Appendix — Method and verification

- Source: `planning/implementation/BFF-TRYTON-DEPENDENCY-READINESS-DESIGN.md` read in full (§§1–11, Appendices A/B) before drafting; decision contents map to design sections as cited per decision (D1→§§4.1/9, D2→§§4.3/5.2/6, D3→§§4.2/7, D4→§8, D5→§§5.1/7/9, D6→§§3.1/7, D7→§6, D8→§5.3/App.A, D9→§§6.4/9, D10→§§4.2/8). No new code inspection was performed for this record beyond re-reading the design; no secret values are reproduced.
- Dependencies between decisions are stated per-decision (§8 fields) and consolidated above, including D1↔D2↔D4, D3↔D4, D5↔D3, D6↔D2, D7↔D1/D2/D3/D4/D5, D8↔D5/baseline, D9↔frontend CI, D10↔D2.
- This record is the only file created by this task. Baseline at drafting: 15 modified tracked, 409 untracked, 0 staged (post-creation counts reported to the requester).
