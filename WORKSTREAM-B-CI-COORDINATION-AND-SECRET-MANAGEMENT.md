# Workstream B — CI Coordination and Secret Management

## Status: BLOCKED — AWAITING AUTHORIZATION

### 1. Executive Summary
AUTH-7 coordination and `CI_PG_PASSWORD` provisioning remain **OPEN**. AUTH-8 E1–E4 policy is **APPROVED**, and the applicable `.gitignore` rules (`next-env.d.ts`, `*.tsbuildinfo`, `!.env.example`) are **PRESENT IN WORKING TREE** (unstaged, applied in the 2026-12-10 pass). `.github/workflows/ci.yml` was also updated in the 2026-12-10 pass (`postgres:18.6@sha256:...`, `bff-unit`, `proteus-tier`, `pnpm exec next typegen`). However, **Clean-checkout CI verification: NOT VERIFIED**, **AUTH-7: OPEN**, **AUTH-1: NOT GRANTED**, and **Git staging/commit: NOT PERFORMED; NOT AUTHORIZED**.

### 2. Existing CI Infrastructure (read-only inspection of `.github/workflows/ci.yml`)
Per `.github/workflows/ci.yml` (untracked, updated in 2026-12-10 pass per master report §3):
- **PG services**: Digest-pinned `postgres:18.6@sha256:e3d24f6906d0760bf4da0dae872415391ededefad23fd471c47dc53b0ddf3c42` across `platform-control-plane`, `bff-unit`, and `proteus-tier`.
- **Job splits**: Separate `bff-unit` (`:41`) and `proteus-tier` (`:72`) jobs are present in `ci.yml` (D7 disposable fixture template wired in CI YAML).
- **Frontend job**: Includes `.nvmrc` Node 22 pin and `pnpm exec next typegen` (`:202`) before `tsc --noEmit`.
- **No hash verification**: CI installs editables-with-floors only; no `--require-hashes` switch (`AUTH-2` Blocks B–F `NOT APPROVED`).
- **Clean-checkout CI execution**: **NOT VERIFIED** (`AUTH-7: OPEN`, `CI_PG_PASSWORD` not provisioned, Git staging/commit not authorized).

### 3. AUTH-7 & AUTH-8 Status Reconciliation
Per `DEPENDENCY-ARCHITECTURE-TECHNICAL-BLOCKER-REVIEW.md` §9 (U-7 Option B APPROVED 2026-12-10) and `BFF-TRYTON-DEPENDENCY-PROJECT-OWNER-DECISION-RECORD.md`:
- **AUTH-8 E1–E4 policy**: **APPROVED**.
- **Applicable `.gitignore` rules**: **PRESENT IN WORKING TREE** (`next-env.d.ts`, `*.tsbuildinfo`, `!.env.example` in `.gitignore:36-40`, unstaged).
- **Clean-checkout CI verification**: **NOT VERIFIED**.
- **AUTH-7**: **OPEN** — `CI_PG_PASSWORD` provisioning owner not designated; branch-protection required-check names not coordinated for the split CI jobs.
- **Git staging/commit**: **NOT PERFORMED; NOT AUTHORIZED**.

### 4. CI_PG_PASSWORD Provisioning — Requirements (documentation only)
Per `DEPENDENCY-IMPLEMENTATION-AUTHORIZATION-READINESS-REPORT.md` §11:
- **Secret name**: `CI_PG_PASSWORD` (env var for CI PostgreSQL service authentication)
- **Purpose**: Authentication to PostgreSQL 18.6 service in CI proteus tier
- **Required format**: Plain password string (no hashing required)
- **Required permissions**: Access to PostgreSQL service user credentials; must not be committed to repo
- **Owner responsibility**: Designated person who manages the credential lifecycle
- **Rotation procedure**: Periodic refresh; not defined at design time
- **Validation procedure**: Verify PG service connection from CI runner workspace
- **Failure behavior**: CI jobs fail gracefully; no secret exposure in logs

**Current state**: No `CI_PG_PASSWORD` value documented or provisioned. Authorization for secret provisioning not recorded.

### 5. Autonomous Authorized Work (within existing authorization)
I may:
- Inspect existing CI workflow definitions (read-only)
- Document CI dependency requirements (already captured in spec §7)
- Prepare secret provisioning instructions (template only; no values)
- Prepare a CI validation checklist (for when authorization is granted)
- Document existing secret surface by name only (no values)

I may NOT:
- Provision `CI_PG_PASSWORD`
- Change GitHub repository secrets
- Execute gated database test tiers
- Change protected CI configuration outside approved scope

### 6. Authorization Gate
**BLOCKED** — AUTH-7 coordination and CI_PG_PASSWORD provisioning require:
- `AUTH-1` (`NOT GRANTED`) for remaining unexecuted CI/Git tracking scope
- Project Owner designation of `CI_PG_PASSWORD` provisioning owner
- Branch-protection owner coordination for required-check renames (`AUTH-7: OPEN`)
- Clean-checkout CI verification (`NOT VERIFIED`) and Git staging/commit (`NOT PERFORMED; NOT AUTHORIZED`) for `.gitignore` (AUTH-8 rules already `PRESENT IN WORKING TREE`) and `.github/workflows/ci.yml`

### 8. Secret Inventory (read-only; no values)
| Secret Name | Purpose | Status |
|---|---|---|
| `CI_PG_PASSWORD` | PG service auth in CI | Not provisioned; owner not designated |
| AWS secrets (OQ-014) | `AwsSecretsManagerStore` + `build_secret_store` factory | Design exists; live provisioning not done |
| Super Admin MFA | Elevated session MFA | Design documented; not implemented |

### 9. Validation Checklist (for future authorization)
- [ ] `CI_PG_PASSWORD` provisioned and documented with owner
- [x] `.gitignore` includes `next-env.d.ts`, `*.tsbuildinfo`, `!.env.example` (AUTH-8 E1–E3 `PRESENT IN WORKING TREE`, unstaged)
- [x] Frontend CI job includes `next typegen` before `tsc --noEmit` (present in untracked `.github/workflows/ci.yml:202`)
- [ ] Clean-checkout CI verification executed (`NOT VERIFIED`)
- [ ] Branch-protection owner confirmed for new required-check names (`AUTH-7: OPEN`)
- [ ] CI_PG_PASSWORD rotation procedure documented
- [ ] Validation procedure: `psql -h localhost -U postgres -c "SELECT 1"` from CI runner workspace
- [ ] Failure behavior: CI job fails gracefully if secret unavailable
- [ ] No secret values stored in repo or logs

### 10. Residual Risk (if unblocked)
- CI jobs fail silently if `CI_PG_PASSWORD` missing
- Cross-contamination if developer credentials leaked into CI runs
- Branch-protection blocks new job names if checks not coordinated
- These are configuration risks; mitigation documented per authorization

### 11. Status Summary
**Workstream B**: BLOCKED — `AUTH-8 E1–E4 policy: APPROVED`; `.gitignore` rules `PRESENT IN WORKING TREE` (unstaged); `ci.yml` updated in 2026-12-10 pass; `Clean-checkout CI verification: NOT VERIFIED`; `AUTH-7: OPEN`; `AUTH-1: NOT GRANTED`; `Git staging/commit: NOT PERFORMED; NOT AUTHORIZED`. No CI secrets configured. No GitHub secrets changed. No workflow executions performed with disposable fixture.

---
*End of WORKSTREAM-B-CI-COORDINATION-AND-SECRET-MANAGEMENT.md*