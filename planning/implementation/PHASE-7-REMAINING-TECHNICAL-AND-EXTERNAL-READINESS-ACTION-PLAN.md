# Erasyntech ERP — Phase 7 Remaining Technical & External Readiness Master Action Plan

- Plan date (machine): 2026-12-10. **DOCUMENTATION ONLY — this plan executes nothing, authorizes nothing, and treats no recommendation as an approved decision.**
- Authorization states preserved exactly as recorded: **AUTH-1 NOT GRANTED** (general dependency implementation; the 2026-12-10 consolidated instruction authorized only its enumerated scope and is not a general AUTH-1 grant — see governance reconciliation report) · **AUTH-2 NOT AUTHORIZED** (no G0/lock generation) · **AUTH-5 Option 1 implemented + proof PASS** (reported; not repeated or modified here) · **AUTH-6 OPEN** · **AUTH-7 OPEN** · **Phase 8 NOT AUTHORIZED** · production deployment NOT AUTHORIZED · real tenant provisioning NOT AUTHORIZED.
- Evidence base: decision record (D1–D10 APPROVED as policy, D4 modified hash-verified), implementation specification, blocker review (U-1…U-8), readiness report (AUTH matrix), AUTH-3/AUTH-8 brief (as recorded), AUTH-5 proof + fallback assessment, Phase 7 master remediation/closure report (test results §6–8, gates §10), Phase 7 final readiness + dependency register, live read-only inventory (git status, file/AST scans, CI/pyproject contents). No tests, builds, installs, DB, AWS, staging, or external-audit operations were performed for this plan.

## 1. Executive summary

Phase 7 has two disjoint remainders: **(a) dependency-architecture completion** (locks under AUTH-2, D8 runtime re-verification under AUTH-6, CI coordination under AUTH-7) and **(b) external Phase 7 gates** (TB-06 staging, OQ-017 PITR, OQ-020 DR/legal, OQ-014 AWS, OQ-019 CA/legal, WCAG live audit, ADR-003/OQ-021/D-01/OQ-013/OQ-015/OQ-018 decisions). Local code/test health is green where executed (191 backend + 37 frontend tests, typecheck/lint/build — master report §§6–8), the AUTH-5 packaging defect is fixed and proven, and no workstream below requires reversing any approved decision.

**Recommended sequence (§11):** record the AUTH-1-scope clarification (ratification record) → AUTH-2 G0 (locks) → D7 fixture execution of the 20 outstanding DB-provisioning tests (Workstream B) → D8 runtime re-verification on that fixture (Workstream C) → AUTH-7 coordination + first real CI tier runs → external gates in parallel tracks (D–H), each behind its own separate approval. No step's approval implies the next.

## 2. Current Phase 7 status

| Area | Status (evidence) |
|---|---|
| Local backend tests | PASS where executed: platform 157/157 (incl. migration 004 assertion on disposable DB), BFF subset 21/21, TB-02 9/9, Phase-3 gate 4/4 — master report §6 (post-implementation rerun, JUnit-verified) |
| Local DB-provisioning tests | **20 of 24 enumerated tests not run** (4 gate tests executed) — Workstream B |
| Frontend | 37/37 vitest, typecheck/lint/build exit 0 (local Node 26; D9 pin = 22 for CI) |
| Packaging | AUTH-5 Option 1 implemented + wheel/import proof PASS (all 3 wheels built/inspected/installed/imported); manifests exist for all 3 packages; **no lockfiles** (AUTH-2) |
| CI definition | 4-tier workflow written + YAML-validated (platform/bff-unit/proteus/frontend, digest-pinned PG, fixture provisioning, zero-skip assertion) — **never yet executed in CI**; needs AUTH-7 coordination + `CI_PG_PASSWORD` provisioning |
| Dependency policy decisions | D1–D10 APPROVED (D4 modified hash-verified); AUTH-3/AUTH-8/U-7 recorded; AUTH-6/AUTH-7 OPEN; AUTH-1 FAIL (general), AUTH-2 NOT AUTHORIZED |
| Phase 7 external gates | All OPEN (master report §10 table) |
| Repository state | HEAD `56ca9f4`; 15 tracked-modified (pre-existing + AUTH-8 `.gitignore` lines), 423 untracked at last check, 0 staged — the entire implementation surface remains uncommitted pending a separate staging authorization |

## 3. Workstream A — AUTH-2 dependency lockfiles (G0)

**Objective:** produce the D4-mandated per-package, fully-resolved, hash-carrying lockfiles (`platform/requirements-lock.txt` regenerated hashed; `bff/requirements-lock.txt`; `tryton_integration/requirements-lock.txt`) and switch CI installs to `pip install --require-hashes`. **This plan does not execute any of it (AUTH-2 NOT AUTHORIZED).**

**Prerequisites:** (1) AUTH-2 approval block signed (proposal §8.1) + shared sandbox/network/cleanup blocks for the generation environment; (2) G0 generator proof passed (tool + exact commands + Linux/Python 3.11 env recorded, cross-platform hash posture A-L3 understood); (3) `tryton_integration/requirements-test.in` (spec §6.3 module-dist pins) created from the tryton-dev lock seed; (4) disk ≥15 GB free on D: (73.4 GB observed 2026-12-10 — re-verify at execution); (5) PyPI HTTPS access from the generation environment.

**Steps:** (1) Fresh Linux CPython 3.11 venv in a new D: sandbox (`auth2-g0`); install generator tooling (pip-tools primary per blocker U-1; uv only as recorded alternate) with `PIP_CACHE_DIR` inside sandbox. (2) Generate per package from its pyproject `[dev]` (+ tryton test inputs; `python-dateutil<3.0.0` generation constraint for the tryton/combined resolution per blocker U-2 — botocore caps `<3`, trytond/proteus unpinned, evidenced 4.0.0-vs-2.9.0 divergence must not recur). (3) Assert locks: every external pin hashed, **zero internal entries** (grep `erasyntech-` = 0), UTF-8 no BOM. (4) Verify: fresh venvs install `--require-hashes` per lock + combined tryton+bff single resolution (A-L4), sdist-fallback inventory = ∅ for binary deps on Linux (psycopg-binary is wheel-only — PyPI evidence, blocker U-1), regeneration diff empty. (5) Replace `platform/requirements-lock.txt` only after diff review (pin moves explained). (6) Switch CI install steps from editable-floors to lock+editable (separate AUTH-7-coordinated change).

**Evidence:** generator logs, lock files + their sha256, install logs, sdist inventory, cross-platform hash table (A-L3), regeneration diff. **Acceptance:** spec §11 A-L1…A-L5 all pass. **Rollback:** locks are additive/replaceable artefacts — revert lock commits + CI install lines; previous platform freeze lock remains in git history once committed (until then, preserve the current untracked copy in the executing workspace). **Risks:** cross-platform hash gaps (Windows dev installs may need the documented non-hash deviation or a separate win lock — Owner choice recorded at G0); resolver drift between separately generated locks (mitigated by same-session generation + A-L4).

## 4. Workstream B — the 24 DB-provisioning tests (D7 fixture execution)

### 4.1 Exact test inventory (AST-enumerated from current files; 24 total)

| # | Test ID | Status |
|---|---|---|
| 1 | `tryton_integration/tests/test_phase3_core_erp.py::test_phase3_core_dependency_dag_is_cycle_free` (line 36) | EXECUTED (Phase-3 gate subset, green) |
| 2 | `tryton_integration/tests/test_phase3_core_erp.py::test_dependency_gate_fails_closed_on_missing_dependency` (line 48) | EXECUTED (Phase-3 gate subset, green) |
| 3 | `tryton_integration/tests/test_phase3_core_erp.py::test_dependency_gate_fails_closed_on_incompatible_version` (line 54) | EXECUTED (Phase-3 gate subset, green) |
| 4 | `tryton_integration/tests/test_phase3_core_erp.py::test_entitlement_gate_fails_closed_when_denied` (line 60) | EXECUTED (Phase-3 gate subset, green) |
| 5 | `tryton_integration/tests/test_phase3_core_erp.py::test_system_user_access_control_enforced` (line 138) | NOT RUN — needs disposable fixture |
| 6 | `tryton_integration/tests/test_phase3_core_erp.py::test_company_and_party_multicompany_isolation` (line 159) | NOT RUN — needs disposable fixture |
| 7 | `tryton_integration/tests/test_phase3_core_erp.py::test_product_and_uom_conversion` (line 196) | NOT RUN — needs disposable fixture |
| 8 | `tryton_integration/tests/test_phase3_core_erp.py::test_accounting_balanced_move_and_unbalanced_rejection` (line 244) | NOT RUN — needs disposable fixture |
| 9 | `tryton_integration/tests/test_phase3_core_erp.py::test_inventory_warehouse_move_lot_and_adjustment` (line 376) | NOT RUN — needs disposable fixture |
| 10 | `tryton_integration/tests/test_phase4_operations.py::test_phase4_operations_dependency_dag_is_cycle_free` (line 27) | NOT RUN — needs disposable fixture |
| 11 | `tryton_integration/tests/test_phase4_operations.py::test_sales_to_cash_workflow_and_cancellation` (line 406) | NOT RUN — needs disposable fixture |
| 12 | `tryton_integration/tests/test_phase4_operations.py::test_procure_to_pay_workflow` (line 501) | NOT RUN — needs disposable fixture |
| 13 | `tryton_integration/tests/test_phase4_operations.py::test_production_to_stock_workflow` (line 590) | NOT RUN — needs disposable fixture |
| 14 | `tryton_integration/tests/test_phase4_operations.py::test_project_timesheet_and_attendance_workflows` (line 669) | NOT RUN — needs disposable fixture |
| 15 | `tryton_integration/tests/test_phase4_operations.py::test_phase4_unauthorized_user_denied_sale_create` (line 742) | NOT RUN — needs disposable fixture |
| 16 | `tryton_integration/tests/test_oq018_localization_and_currency.py::test_bdt_and_usd_configured_and_multicurrency_decimal_exact` (line 19) | NOT RUN — needs disposable fixture |
| 17 | `tryton_integration/tests/test_oq019_tryton_bd_tax.py::test_tryton_bangladesh_country_and_native_tax_calculation` (line 17) | NOT RUN — needs disposable fixture |
| 18 | `bff/tests/test_phase6_multitenant_platform.py::test_01_database_level_isolation_between_provisioned_tenants` (line 420) | NOT RUN — needs disposable fixture |
| 19 | `bff/tests/test_phase6_multitenant_platform.py::test_02_bff_cross_tenant_data_isolation_and_spoof_rejection` (line 454) | NOT RUN — needs disposable fixture |
| 20 | `bff/tests/test_phase6_multitenant_platform.py::test_03_concurrent_multitenant_bff_requests_no_leakage` (line 510) | NOT RUN — needs disposable fixture |
| 21 | `bff/tests/test_phase6_multitenant_platform.py::test_04_tenant_lifecycle_transitions_and_unverified_rejection` (line 559) | NOT RUN — needs disposable fixture |
| 22 | `bff/tests/test_phase6_multitenant_platform.py::test_05_entitlement_expiration_revocation_and_mod09_block` (line 621) | NOT RUN — needs disposable fixture |
| 23 | `bff/tests/test_phase6_multitenant_platform.py::test_06_platform_operator_separation_and_d05_no_http_provisioning` (line 659) | NOT RUN — needs disposable fixture |
| 24 | `bff/tests/test_phase6_multitenant_platform.py::test_07_provisioning_safety_lock_retry_cleanup_and_identifiers` (line 694) | NOT RUN — needs disposable fixture |

Total enumerated: **24** (20 not-run + 4 already-executed gate tests). “24” in prior reports counts collection across these five files including the 4 gate tests.

### 4.2 Disposable-environment design (execution requires the approval in §4.5 — NOT granted by this plan)
- **Server:** PostgreSQL **18.6-line** (evidenced local baseline; CI service pin per AUTH-3 `postgres:18.6@sha256:…`), `max_connections` ≥100 only required for TB-06 staging (Workstream D), not for these per-file tests. Encoding UTF8, locale C (mirrors the evidenced disposable-cluster pattern in `scripts/oq017_pitr_drill.py` initdb flags).
- **Identity & naming (non-negotiable):** every database created by the run is named `erasyntech_d7_<6-hex-random>[_<purpose>]` (e.g. `…_core`, `…_ctrl`, per-tenant `ep6…` style already used by phase6 fixtures); **never** `erp_dev_tryton_core` or any pre-existing/shared DB. Control-plane tests (phase6) create their control DB + tenant DBs + provisioning role themselves (existing fixture code, `test_phase6…:194-209` pattern) — the fixture's job is only to guarantee the *server* is disposable/reachable and the conf points at a per-run generated file, not the shared `tryton-dev/trytond.conf`.
- **Conf handling:** render `tryton-dev/trytond.conf` **in the disposable workspace copy** (or CI runner) from `tryton_integration/trytond.conf.template` with per-run role/password/host/port/data-path; admin-pass file generated per run (`TRYTONPASSFILE`). In a local execution, tests hardcode `REPO_ROOT/tryton-dev/…` — therefore local execution must happen in a **sandbox copy of the repo** (like AUTH-5), never against the developer's real `tryton-dev/` or dev DB cluster. In CI, the runner workspace is already disposable.
- **Roles:** least-privilege per run: a generated `erasyntech_d7_<rand>` login role (NOSUPERUSER/NOCREATEDB/NOCREATEROLE) owning only its disposable DBs, mirroring the evidenced `erasyntech_tryton_dev` pattern; the suite's admin connection (for CREATE/DROP DATABASE) uses the server-local superuser of the *disposable* server only (CI service postgres / local cluster created for the run). No role/password value is ever committed; generation happens in-runner.
- **Schema/migration state expected:** control DB: `apply_migrations` 001–004 asserted by platform conftest (already proven); tryton core DB: `trytond-admin --all` + activate `PHASE3_CORE_MODULES` (+ Phase 4 ops modules for phase4 file) via `dependency_gate` lists (spec §7.4), verified by `Pool.init()` in fixtures.
- **Cleanup with target verification (mandatory before any DROP):** (1) query `SELECT current_database(), current_user` and assert DB name matches `^erasyntech_d7_[0-9a-f]{6}`; (2) list that run's created DBs from the run manifest (names recorded at creation); (3) drop **only** manifest-listed names, each re-asserted against the pattern; (4) drop generated roles likewise; (5) post-check: no `erasyntech_d7_%` databases remain. Any assertion failure = stop, preserve DBs for inspection, report — never force-drop by pattern alone. Existing/shared databases (incl. `erp_dev_tryton_core`, `postgres`) are never modified.

### 4.3 Execution order (per-cluster processes, D7)
1. TB-02 pair (already green; re-run as fixture sanity) → 2. Phase-3 gate subset (already green) → 3. Phase-3 pool tests (5) → 4. Phase-4 operations (6) → 5. OQ-018 (1) → 6. OQ-019 (1) → 7. Phase-6 multitenant (7). One pytest process per file/cluster; `--junitxml` per cluster; `-rs` summaries retained.

### 4.4 Failure diagnostics & evidence
Per cluster: verbatim command, junit XML (tests/failures/errors/skipped), fixture provisioning log (DB names, role names — never passwords), `trytond-admin` exit codes, and the cleanup verification output. Any cluster failure preserves its disposable DB for inspection (cleanup deferred by recorded exception) and halts later clusters that depend on the same core DB.

### 4.5 PASS/FAIL criteria & required approval
- **PASS:** 20/20 not-run tests pass (4 gate tests re-confirmed), **0 skipped** in the proteus tier (JUnit-aggr.; intentional skips must be none by default), cleanup verification shows zero residual `erasyntech_d7_%` DBs/roles, shared DBs untouched (pre/post DB-list diff limited to the disposable names).
- **FAIL:** any test failure/error, any skip, any cleanup residue, or any touch of a non-disposable database.
- **Approval required before execution (separate from AUTH-2):** explicit authorization to (a) create/drop disposable databases+roles on a named server (local disposable cluster or CI service — never shared dev server), (b) run `trytond-admin` initialisation in that scope, (c) execute the 24 tests in a sandbox copy / CI runner. Until granted this workstream is **not executable** — the correct current state is *prepared plan + template, zero provisioning performed* (also true today: template exists in repo, no DB was created by this plan).

## 5. Workstream C — D8 Tryton 8.0.15 runtime compatibility (AUTH-6)

**Preserved baselines:** Tryton **8.0.15**, Python **3.11**, proteus 8.0.0; applied migrations/checksums immutably preserved (never edit `sql/002` or any applied migration — S7); historical 8.2.4 research preserved unrewritten, limitations recorded.

**Already verified (reuse, do not redo):** static cfg diff vs EVD log (blocker U-6: 0/20 raw-identical; normalised 3 same/12 differ/5 absent — hence EVD edges are *not* runtime evidence); API symbols present in 8.0.15 (`Pool/PoolMeta`, `Transaction/_TransactionLockError`, `TrytonException/UserError`, `AccessError`, proteus `set_trytond`); `ir.queue` bypass premise corroborated in 8.0.15 source (`queue_.py:64,219`); dependency_gate runtime re-verification mechanism; TB-02 + gate + BFF-session suites green on 8.0.15 (master report §6).

**Fresh verification required (AUTH-6 execution):** (1) module existence + `tryton.cfg` depends/extras_depend for Phase-3-core + Phase-4-ops lists **from installed 8.0.15 distributions** (script-assisted comparison vs EVD rows — using `scripts/extract_tryton_deps.py` needs its own use/stage decision, AUTH-6 sub-item); (2) activation-order runtime check via `dependency_gate.resolve_activation_order` on the disposable fixture DB (Workstream B environment); (3) queue-guard end-to-end (TB-02 already covers — re-run on fixture for the record); (4) `sql/002` registry-seed scope vs installed module set (documentation verdict only); (5) Python/PG/psycopg matrix claims dispositioned per claim (confirmed-8.0.15 / refuted / still-unverified) — only 3.11.x + PG 18.6-line + psycopg 3.3.x are evidenced today.

**Failure handling/rollback:** failures are findings, not fixes — record per-claim verdicts in F-21 (`TRYTON-82-EVIDENCE-80-REVERIFICATION.md`, path confirmation pending AUTH-6); **no** runtime dependency changes, **no** migration edits, **no** source changes under AUTH-6. If a claim fails, downstream docs citing it get an applicability annotation (new doc), never a rewrite. **Acceptance:** F-21 covers all 20 EVD rows + 5 absent modules + matrix claims with 8.0.15 verdicts; git diff shows zero SQL/research-file changes. **Status: AUTH-6 OPEN** — plan prepared, execution requires its separate authorization + Workstream B fixture.

## 6. Workstream D — TB-06 staging validation

**Objective:** prove multi-worker shared state (sessions, MFA records, rate-limiters) + PgBouncer session pooling on a Linux staging host (`deploy/staging/run_tb06_staging.sh`, `scripts/tb06_multiworker_benchmark.py` — both exist, **neither executed by this plan**).

- **Prerequisites:** dedicated Linux staging host (no production/customer data); PostgreSQL 18.6 with `max_connections ≥100` (script header requirement); PgBouncer with `deploy/staging/pgbouncer.ini` (`pool_mode=session` is load-bearing — transaction pooling breaks Tryton session state + advisory locks, per config comments); `/etc/pgbouncer/userlist.txt` SCRAM verifier provisioned out-of-band (never committed); Python 3.11 venv from the (future AUTH-2) locks or editable installs per staged manifest decision; isolated staging DBs/roles; TLS/secrets via staging secret mechanism (names only in plans).
- **Shared-state requirements:** `ServerSessionStore`/MFA/rate-limiter backends must be the production-mode shared store (not in-memory) in the staging run — the staging script's 4-worker spawn + sticky-session documentation of the in-memory constraint is the test design; fail-closed guards (`build_secret_store`, entitlement checks) must remain enabled (test-mode shortcuts = automatic FAIL).
- **Validation steps (for the authorized run):** script's own sequence (PG connectivity/budget → PgBouncer start → 4-process benchmark at 1/10/25/50/100/200 users → cross-tenant isolation asserts) + evidence capture; tenant/session isolation asserted across two staging-only tenant DBs.
- **Secrets:** staging credentials via CI/host secret storage only; userlist + admin-pass generated in-host; no values in repo/logs-with-echo (masked).
- **Rollback/incident:** staging is disposable by construction — stop workers, stop PgBouncer, drop staging DBs by manifest-listed names (identity-verified as Workstream B), preserve logs; incident = failed run report, no production touchpoints exist to roll back.
- **Closure evidence:** timestamped run log, benchmark table (200-user pass), isolation assertions, PgBouncer pool stats, config hashes (pgbouncer.ini as committed). **Authorization:** separate explicit staging-operations approval (host, window, credentials mechanism, data classification = synthetic only). Status: **awaiting external environment + authorization**.

## 7. Workstream E — OQ-014 AWS Secrets Manager live integration

**Approved design direction (existing code):** `AwsSecretsManagerStore` + `build_secret_store` factory with fail-closed guards (`platform/erasyntech_control/secrets.py:28,121,252,266,311,447` — `SecretStore` protocol, `FileSecretStore`, AWS error sanitisation, `secretsmanager://` reference parsing; local stub tests green in platform suite). Live provisioning is **not** done.

- **Prerequisites:** named AWS account + region(s) (aligned with OQ-020 regions when decided — do not assume), staging OU/subscription boundary, DNS/TLS for app tier, KMS key (customer-managed, rotation enabled, key policy separate from IAM identity policy).
- **IAM least-privilege:** dedicated role per environment (app role ≠ admin); actions scoped to `secretsmanager:GetSecretValue` (+ `DescribeSecret` if code path needs it — verify against `secrets.py` calls at implementation) on `arn:aws:secretsmanager:<region>:<acct>:secret:<prefix>/*` only; KMS `Decrypt`/`GenerateDataKey` only on the designated key ARN with encryption-context conditions mirroring the committed template semantics (`deploy/aws/iam-secretsmanager-policy-template.json` — placeholders only today). No `CreateSecret`/`PutSecretValue` for the runtime role unless rotation design requires it (decide + record).
- **Naming/rotation:** `<prefix>/<env>/<name>` convention (code reads `ERASYNTECH_AWS_SECRET_PREFIX`); 30-day rotation evaluated with app reload semantics tested (stale-cache behaviour = finding); rotation runbook + break-glass retrieval by named admins only.
- **App authentication:** instance/task role (no long-lived keys in env/repo); region from env name only (`ERASYNTECH_AWS_REGION`); KMS key id via env (`ERASYNTECH_AWS_KMS_KEY_ID`) — values via secret mechanism, never committed.
- **Failure behaviour (acceptance-relevant):** access-denied / throttling / unavailable region must fail **closed** (factory guard + sanitised errors — local tests cover the logic; live test must prove error sanitisation leaks no secret material in logs).
- **Integration test plan (authorized run):** create staging secret → app boot with `secretsmanager://` ref → value consumed (control connection resolves) → rotate → app picks up per design → revoke IAM permission → app fails closed with sanitised error → restore. Audit: CloudTrail `GetSecretValue` events + KMS decrypt logs correlated by timestamp in evidence (no secret values).
- **Rollback/recovery:** policy/key changes are versioned — revert policy to prior version ID; secret previous-version remains recoverable via Secrets Manager versioning (tested in runbook); app rollback = refail to file-store only in staging, never production shortcut in prod config.
- **Approvals:** Owner approval of account/region/IAM design + security review of policy documents + staging-operations authorization. **No AWS access occurs under this plan.** Status: **awaiting external environment + approvals**.

## 8. Workstream F — PITR (OQ-017) and DR (OQ-020)

### F1. OQ-017 PITR staging restore (RPO ≤15m, RTO ≤2h — targets already approved)
- **Prerequisites:** Linux staging host with PostgreSQL 18.6 binaries (initdb/pg_basebackup/psql evidenced by `scripts/oq017_pitr_drill.py` + `deploy/staging/run_pitr_drill.sh` — **neither executed here**); WAL archiving + base-backup retention configured per `deploy/staging/postgresql-pitr.conf`; isolated restore target cluster (separate data dir/host — the local drill script already demonstrates the never-touch-dev-cluster pattern with ephemeral ports).
- **Procedure (authorized run):** initialise disposable primary → apply control migrations (001–004) → baseline backup → timed transaction T1 (marker tenant row) → WAL advances past T1 → destructive event T2 (simulated) → restore to T1 via PITR → integrity checks (marker present, post-T1 absent, migration ledger checksums intact, counts/hash totals) → measure RPO (data-loss window vs T1) and RTO (restore-start→verified-ready wall time).
- **Evidence:** timestamped drill log, WAL/archive inventory, integrity query outputs, RPO/RTO measurements vs targets. **Rollback:** disposable clusters deleted by manifest (name+path verified); primary staging cluster untouched by restore (separate target by construction). **Status: awaiting external environment + staging authorization** (local disposable drill script exists but its execution is a DB operation outside this documentation task).

### F2. OQ-020 cross-region DR validation (ap-southeast-1 → ap-south-1, legal open)
- **Design checks before any drill:** replication topology (physical/logical — decision record needed), backup/WAL shipping to DR region, DNS/app-tier recovery runbook, data-consistency invariants across control DB + tenant DBs, failback procedure (DR writes must never silently become primary divergence).
- **Validation (authorized staging drill):** failover in staging mirror of the two-region topology; RTO/RPO measured as F1; application smoke (BFF auth + tenant resolution against DR control DB); failback executed and re-verified.
- **Legal constraint (blocking):** Singapore→Mumbai cross-border transfer requires the PDPA/legal sign-off (Workstream H2) **before** any real data path is validated — staging drill with synthetic data may precede only if counsel confirms synthetic-data drills need no transfer approval (record that confirmation). **Status: awaiting external environment + professional sign-off + staging authorization.** No AWS/replication/failover action is taken by this plan.

## 9. Workstream G — WCAG 2.1 AA live-browser audit

**Current evidence:** JSDOM/Vitest suite green locally (37 tests incl. `wcag-accessibility.test.tsx` semantic/ARIA checks — master report §7). That is **not** live-browser evidence and no compliance claim is made from it.

- **Scope:** keyboard-only navigation of all routes (visible focus, logical order, no traps, skip-link), focus visibility (≥3:1 non-text contrast), screen-reader passes (NVDA/JAWS/VoiceOver matrix by reviewer), form labels + error announcement (aria-describedby/role=alert behaviour), colour contrast (text 4.5:1, large/UI 3:1), zoom 200%/400% reflow without horizontal scroll, responsive breakpoints, reduced-motion, target sizes.
- **Tooling:** axe-core automated run against the *built* app served locally/staging (no backend data needed beyond demo fixtures) + manual keyboard/SR passes; defects graded critical/serious/moderate/minor with route+step+expected/actual recordings.
- **Independent reviewer requirements:** auditor independent of the frontend implementer; AT (assistive technology) proficiency attested; report signed with tool versions, browser/AT matrix, and re-test evidence for remediated defects. Re-audit after fixes = new evidence cycle (fixes themselves need implementation authorization, not this plan).
- **Acceptance:** 0 critical/serious findings on the audited build (hash/commit recorded); moderate findings dispositioned by Owner. **Status: awaiting external environment (live browser/AT) + reviewer engagement.**

## 10. Workstream H — Bangladesh professional sign-offs

### H1. Chartered Accountant checklist (evidence pack to prepare — no sign-off given here)
- Mushak 6.3 (VAT return/challan) and 9.1 forms: field mapping from Erasyntech tax engine outputs, rounding/period rules, sample computations on synthetic transactions.
- VDS/TDS: withholding triggers, rates-as-configured (no hardcoding — CA confirms configuration approach), challan linkage.
- BAS/BFRS: chart-of-accounts/accounting-policy mapping statements, trial-balance export fidelity on synthetic books.
- Retention: tax/audit record retention periods vs platform retention policy (`platform` retention module/tests green locally) — CA confirms period table + deletion/closure semantics.
- Deliverable: signed CA review letter + exceptions list; remediation of exceptions is implementation work needing its own authorization.

### H2. Legal counsel checklist
- PDPA 2026: confirm enacted status/commencement, controller/processor duties, consent + notice content, breach notification, DPO/registration duties as applicable — counsel to state requirements; this plan asserts none.
- Cross-border: Singapore (primary) → Mumbai (DR) transfer legality, transfer mechanism/guarantees, sub-processor disclosure.
- Customer consent & data-processing agreements: clauses needed in Erasyntech customer contracts; tenant-data processing instructions.
- Retention/deletion: erasure rights vs statutory retention conflicts, backup-expiry alignment.
- Regulatory obligations register: filings, timelines, responsible roles.
- Deliverable: signed legal opinion/checklist + contract clause pack; open items tracked as legal blockers for F2/production.

**Common rules:** no professional is contacted and no project/customer data is transmitted by creating this plan; evidence packs use synthetic/demo data only; sign-off artefacts are external documents to be filed by reference (path/hash) once received. **Status: awaiting professional sign-off (both H1/H2).**

## 11. Unified authorization & dependency matrix

Legend: **D** documentation/design · **L** local disposable proof · **I** local implementation · **DB** database operations · **S** staging operations · **A** AWS/infrastructure · **P** external professional review. ● = required approval kind for that workstream step; — = not required for that step.

| WS | Existing status | D | L | I | DB | S | A | P | Blocking workstreams | Independent? |
|---|---|---|---|---|---|---|---|---|---|---|
| A AUTH-2 locks | BLOCKED (not authorized) | ● plan exists | ● G0 sandbox | ● lock/CI files | — | ● CI runs | — | — | Blocks D4 completion, CI hash installs | No — needs AUTH-2 (+AUTH-1 scope for repo lock files) |
| B 24 DB tests | NOT RUN (20) | ● this plan + template | ● disposable fixture | — | ● disposable DBs only | — (CI variant in G) | — | — | Needs AUTH-6/D7 execution approval; feeds C | Fixture execution independent of A |
| C D8/AUTH-6 re-verification | OPEN (static part done) | ● F-21 note | ● on B fixture | — | ● via B | — | — | — | Needs B fixture; gates evidence reliance | No (depends B) |
| D TB-06 staging | OPEN | ● scripts exist | — | — | ● staging DBs | ● staging run | — | — | Needs staging env + AUTH-7 coordination | No — external |
| E OQ-014 AWS | OPEN | ● design exists | ● stub tests done | ● app config wiring exists | — | ● staging AWS | ● IAM/KMS | ● security review | Needs AWS env + Owner/security approvals | No — external |
| F1 OQ-017 PITR | OPEN | ● scripts exist | ◐ local disposable drill script exists (unexecuted here) | — | ● staging cluster | ● staging drill | — | — | Needs staging env | No — external |
| F2 OQ-020 DR | OPEN | ● archit. exists | — | — | ● DR DBs | ● DR drill | ● both regions | ● PDPA legal (H2) | Needs E/F1 + H2 | No — external+legal |
| G WCAG live | OPEN | ● JSDOM suite | ◐ built-app local run possible | — (fixes later) | — | ◐ if staging-hosted build | — | ● independent auditor | Needs browser/AT env + reviewer | Yes — independent track |
| H1 CA sign-off | OPEN | ● pack prep (synthetic) | — | — | — | — | — | ● CA | Needs professional engagement | Yes — independent track |
| H2 Legal sign-off | OPEN | ● question pack | — | — | — | — | — | ● counsel | Blocks F2 real-data validation | Yes — independent track |

## 12. Dependency map

```
AUTH-1 (scoped grant) ──┬─▶ AUTH-2 G0 (A) ──▶ hashed locks ──▶ CI lock installs (AUTH-7)
                      ├─▶ B fixture execution ──▶ C D8 runtime re-verification (AUTH-6)
                      └─▶ AUTH-7 coordination (CI checks, secrets) ──▶ first real CI runs
D (TB-06 staging) ──┐
E (AWS secrets) ────┼─▶ F2 DR drill ──▶ production readiness (out of scope)
F1 (PITR) ──────────┘        ▲
H2 (PDPA legal) ─────────────┘ (blocks real-data DR validation)
G (WCAG) ── independent ──▶ frontend release gate      H1 (CA) ──▶ BD launch gate (independent)
```

## 13. Risks and blockers (consolidated)

- **AUTH-1 absence** freezes all implementation tracks (A/B/C executions, CI first runs) — every §11 step names its exact gate so no blanket inference is possible.
- **AUTH-2 absence** leaves CI on floating-resolution editable installs (evidenced drift: fastapi 0.166.0 resolved vs 0.165.1 evidenced) — reproducibility risk accepted explicitly until G0.
- **Shared-dev-DB misuse risk (B):** mitigated only by the sandbox-copy + disposable-name discipline in §4; any shortcut to `erp_dev_tryton_core` invalidates B evidence.
- **Cloud/legal sequencing risk (E/F2/H2):** building DR replication before PDPA review could create unlawful transfer paths — H2 confirmation gates real-data validation; synthetic staging drills need counsel's recorded position first.

## 14. Proposed staged execution sequence

| Step | Action | Why now | Must be approved first | Completes when (evidence) | Still prohibited |
|---|---|---|---|---|---|
| 0 | Record scoped AUTH-1-equivalent for §11-external steps + AUTH-3/8 already done | Removes G-1/G-2 audit ambiguity detected in governance review | Owner ratification record | Readiness matrix updated by dated addendum | Any implementation itself |
| 1 | AUTH-2 G0 (Workstream A) | Locks unblock reproducibility + CI hash installs | AUTH-2 blocks (proposal §8.1 + sandbox/network/cleanup) | G0-1…G0-6 pass; locks generated in sandbox, reviewed, then placed by separate step | Repo lock overwrites before G0 pass; pip-compile outside sandbox |
| 2 | Install locks into repo + switch CI to `--require-hashes` | D4 completion | AUTH-1 scope incl. lock/CI files | A-L1…A-L5 pass in CI | Staging/production deploys |
| 3 | Execute Workstream B on disposable fixture (local sandbox copy or CI proteus tier) | Closes 20 unrun tests + enables C | DB-provisioning authorization (§4.5) | 24/24 accounted, cleanup verified | Shared/dev DB use |
| 4 | D8 runtime re-verification (C) on B's fixture | Unblocks evidence reliance | AUTH-6 (incl. extract-script + F-21 path) | F-21 verdict table filed | 8.2.4 reliance; migration edits |
| 5 | AUTH-7 coordination + first real CI runs (all tiers) | Proves D7 topology end-to-end | Branch-protection owner coordination; `CI_PG_PASSWORD` provisioned | Green runs incl. zero-skip assertion | Staging/production ops |
| 6 | External tracks in parallel: D (TB-06), F1 (PITR), E (AWS live), G (WCAG), H1/H2 engagements | Independent evidence | Per-gate staging/AWS/professional approvals (§11 matrix) | Per-gate evidence packs (§§6–10) | Cross-gate inference (e.g. PITR pass ≠ DR pass) |
| 7 | F2 DR drill after H2 position recorded | Legal sequencing | H2 counsel position + AWS/staging approvals | DR evidence + failback verified | Real-data transfer pre-sign-off |
| 8 | Git tracking of implementation surface (separate staging authorization; batch plan in staging-readiness §9) | History/reproducibility | Explicit staging/commit authorization (none exists) | Commits per approved batches | Phase 8 |

## 15. Separate Project Owner approval gates (no blanket authorization)

- **GATE-1 (AUTH-1 scope record):** ratify the consolidated-instruction scope + B-item outcomes from the governance review (`.gitignore` applications, READMEs, `.env.example`) — documentation act, grants no new execution by itself.
- **GATE-2 (AUTH-2):** sign proposal §8.1 (+§§8.3–8.5 for auth2 sandbox) — G0 only.
- **GATE-3 (AUTH-6):** D8 work package incl. extract-script use + F-21 path.
- **GATE-4 (AUTH-7):** CI/branch-protection coordination + `CI_PG_PASSWORD` provisioning owner.
- **GATE-5 (DB operations):** Workstream B disposable-DB creation/drop authority (named server, naming discipline §4.2).
- **GATE-6 (staging):** TB-06/PITR/DR staging operations per gate (host, window, synthetic-data attestation).
- **GATE-7 (AWS):** OQ-014 account/region/IAM/KMS design + security review sign-off before any resource creation.
- **GATE-8 (professional):** H1 CA engagement, H2 counsel engagement, G independent reviewer engagement — each appointed separately; sign-offs filed as external evidence.
- **GATE-9 (git):** staging/commit batches authorization (none exists today).

## 16. Explicit Phase 8 exclusion

Phase 8 is **NOT AUTHORIZED**, is not started, is not a dependency of this plan, and no step above may be read as Phase 8 work. Production deployment, real tenant provisioning, and customer onboarding likewise remain NOT AUTHORIZED. Approval of any single gate in §15 authorizes only its stated scope; in particular **AUTH-2 approval does not authorize AUTH-6, AUTH-7, database provisioning, staging, AWS, or Phase 8 work**, and D1–D10/AUTH-3/AUTH-8/U-7 policy approvals remain non-implementation decisions except where a later scoped authorization (consolidated instruction; governance ratification pending) expressly covered enumerated items.

## Appendix — Evidence index & safety

- Evidence used (read-only): decision record (D1–D10 fields), specification (§§5–7, 9, 11, 12), blocker review (U-1…U-8), readiness report (AUTH matrix/Part B), AUTH-3/AUTH-8 brief (as recorded), governance reconciliation report, Phase 7 master report (v2 test evidence), Phase 7 readiness/dependency-register gate tables, AUTH-5 proof + fallback assessment, live inventories (git status 15M/424?? at drafting after this plan's creation baseline 423+1, CI/pyproject contents, AST test enumeration 24, secrets.py API surface by name, deploy/script headers). External assertions are limited to previously accessed official sources (PyPI/Docker Hub/Next.js/setuptools/pip-tools, accessed 2026-12-10, cited in predecessor reports) — no new external access was made for this plan.
- Unresolved assumptions flagged, not resolved: WSL-local python3.11 for G0 (canonical env may instead be CI/container — G0 precondition check decides); exact PG image digest at implementation time (AUTH-3); `CI_PG_PASSWORD` provisioning owner; extract-script staging decision; F-21 path; PDPA commencement/applicability specifics (counsel to state, §10 H2).
- **Safety:** documentation only. Sole created file is this plan. No proof, implementation, test, build, install, lock generation, sandbox creation, DB/migration, AWS, staging, or professional-contact operation was performed; no source/config/manifest/lockfile/CI/`.gitignore` file was modified; nothing was staged or committed; Phase 8 not begun.
