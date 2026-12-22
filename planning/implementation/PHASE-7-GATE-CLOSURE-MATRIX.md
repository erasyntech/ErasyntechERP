# Erasyntech ERP — Phase 7 Gate Closure Matrix (2026-12-11)

| Gate / Workstream | Status | Evidence / Missing Prerequisite |
|---|---|---|
| **AUTH-2 Block A (G0)** | **PASS** | Retained sandbox evidence reviewed (`AUTH-2-G0-EVIDENCE-REVIEW-REPORT.md`). |
| **AUTH-2 Blocks B–D** | **PASS (Sandbox)** | `tryton_integration`, `bff`, and `combined` hashed locks compiled, regen-diffed, `--require-hashes` installed (`0` sdist), and imported in `verify-combined`; Block D SHA256s unchanged. Repo lock placement remains separate. |
| **AUTH-2 Block E (Cleanup)** | **PASS** | Deleted `28,905` files (`455.64 MB`) in `D:\Erasyntech-ERP-proof-sandbox\auth2-g0` (`Exists: False`, `D:` free `73.29 GB`, repo untouched). |
| **AUTH-2 Block F (Win posture)** | **PASS** | `combined-universal.lock.txt` (`uv pip compile --universal --generate-hashes`, sha256 `74cc5d5c...`) passed `--require-hashes` + imports on both Linux and Windows (`colorama 0.4.6`). |
| **GATE-5 (24 DB tests)** | **PASS (24/24)** | `7` multi-tenant + `17` Tryton DB tests passed on disposable PG 18.6 DBs (`0` failed, `0` skipped, `[]` residual). |
| **AUTH-6 / D8 Runtime** | **PASS** | `29` Tryton 8.0.15 modules, `26` DAG-resolved, `TrytonAdapter.ensure_started()` `True`, live PG 18.6 + Tryton 8.0.15 execution verified. |
| **AUTH-7 CI Coordination** | **OPEN (P7-R07 Fixed; Clean-Checkout Blocked)** | Owner provisioned `CI_PG_PASSWORD` + ruleset `erasyntech-phase7-ci-protection`. `P7-R07` fixed in `ci.yml` (`12` `secrets.CI_PG_PASSWORD` refs, `0` hardcoded passwords in `proteus-tier`; `bff-unit` local subset `5 passed`). Blocked on: `AUTH-1` (`36` tracked files only, `ci.yml` untracked) + no local `git remote`. |
| **TB-06 Staging** | **OPEN** | Local BFF multiworker tests pass (`21/21`); external Linux staging host + PgBouncer `run_tb06_staging.sh` unavailable. |
| **OQ-014 Live AWS Secrets** | **OPEN** | Stub tests pass; `aws` CLI and AWS credentials/KMS/IAM environment unavailable for live validation. |
| **OQ-017 PITR** | **OPEN (Local PASS)** | Disposable Windows PG 18.6 drill passed (**5.483s RTO**); external Linux staging host `run_pitr_drill.sh` unavailable. |
| **OQ-020 DR & PDPA Legal** | **OPEN** | Architecture (`ap-southeast-1` → `ap-south-1`) intact; no AWS regional infra or PDPA cross-border legal sign-off. |
| **Security & WCAG** | **OPEN (Auto PASS)** | Platform/BFF security suites & Vitest (`37/37`) pass; independent live-browser/AT WCAG 2.1 AA audit not executed. |
| **OQ-019 Legal/CA & G-06/G-07** | **OPEN** | Technical BD pack & currency tests pass; Bangladesh CA/legal sign-off and Bengali/currency reviewer sign-off not obtained. |
| **Timezone** | **PASS** | No local defect found; UTC storage (`TZ=UTC`, `datetime.now(timezone.utc)`), `ZoneInfo`, and `Intl.DateTimeFormat` verified. |
| **Phase 8 Implementation** | **NOT AUTHORIZED** | Zero Phase 8 implementation; design-only docs untouched. |
