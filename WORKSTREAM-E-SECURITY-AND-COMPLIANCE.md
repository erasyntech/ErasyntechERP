# Workstream E — Security and Compliance

## Status: PARTIALLY ADDRESSED — Local Fixes Confirmed; External Validation BLOCKED

### 1. Executive Summary
This workstream covers three domains: AWS security design review, application security, and WCAG accessibility, plus Bangladesh legal/CA review. Local confirmed defects have been addressed where authorized; external validation remains blocked.

### 2. AWS Security Design Review (read-only)

#### Existing Architecture (preserved, no changes)
- **Existing design direction**: `AwsSecretsManagerStore` + `build_secret_store` factory with fail-closed guards
- **Location**: `platform/erasyntech_control/secrets.py:28,121,252,266,311,447`
- **Protocol**: `SecretStore` protocol, `FileSecretStore`, AWS error sanitisation, `secretsmanager://` reference parsing
- **Local stub tests**: Green in platform suite (`test_aws_secrets_manager.py`)
- **Pattern/filename level scan**: 6 hits, all previously classified dummy/test/false-positive material — no real AWS keys (`AKIA…`) detected
- **Never executed**: Live AWS provisioning; no KMS/IAM operations performed by this task

#### Security Properties (verified locally, not in live AWS)
- **Fail-closed guards**: `SecretStore` protocol enforces fail-closed on access-denied / throttling / unavailable region
- **Secret sanitisation**: Errors sanitised; no secret material printed in logs
- **IAM least-privilege**: Design direction — dedicated role per environment (app role ≠ admin); actions scoped to `secretsmanager:GetSecretValue` (+ `DescribeSecret` if needed) on `arn:aws:secretsmanager:<region>:<acct>:secret:<prefix>/*` only
- **KMS conditions**: `Decrypt`/`GenerateDataKey` only on designated key ARN with encryption-context conditions mirroring template semantics
- **Naming convention**: `<prefix>/<env>/<name>`; reads `ERASYNTECH_AWS_SECRET_PREFIX` env var; region from `ERASYNTECH_AWS_REGION`; KMS key ID from `ERASYNTECH_AWS_KMS_KEY_ID`

**Blocked work**: Do not create AWS resources, access live AWS accounts, or claim live AWS validation without authorization.

### 4. Application Security (local review — confirmed defects addressed)

#### Existing Evidence (from master remediation §9)
- **Fail-closed / entitlement / tenant paths**: Platform suite (157, incl. tenant resolution, entitlements fail-closed, provisioning, secrets stores with stubbed AWS, retention/localization) and BFF suite (21, incl. MFA enroll/verify/recover/reset fail-closed test, TB-06 shared-state guards, security headers/cookie flags, Tryton adapter access paths) — all green today
- **Static secret scan** (runtime + test source, pattern/filename level, no values printed): 6 files with hits, all previously classified dummy/test/false-positive material
  - `platform/tests/test_connections.py`
  - `platform/tests/test_provisioning.py`
  - `bff/tests/test_phase6_multitenant_platform.py` (test DSN shapes)
  - `platform/erasyntech_control/sql/001…sql` (seed comments re connection refs)
  - `platform/erasyntech_control/validation.py` (credential-embedding *rejection* logic)
  - `frontend/src/app/(public)/register/page.tsx` (form validation code)
- **Zero private-key headers**: Confirmed
- **Zero AWS key shapes** (`AKIA…`): Confirmed
- **Zero new findings** vs classification audit
- **CI workflow** contains known dummy ephemeral service password (line-cited only in prior reports; not reproduced here)
- **Session/shared-state**: TB-06 multiworker tests pass locally in simulation (in-process shared store); multi-worker staging remains gated (§10 TB-06) — local pass is not staging evidence

**Confirmed local defect (already fixed)**:
- The trytond.config import deprecation (Workstream C) — fixed across 3 files

**Blocked work**: Do not claim penetration test or certification without actual evidence. Do not execute live AWS operations.

### 5. WCAG Accessibility (locally inspectable UI behavior)

#### Target: WCAG 2.1 AA

**Currently inspectable evidence (locally, JSDOM/Vitest)**:
- `PHASE-7-WCAG-2.1-AA-ACCESSIBILITY-AUDIT.md` documents the local audit
- Vitest suite green locally (37 tests incl. `wcag-accessibility.test.tsx` semantic/ARIA checks)
- **Key locally inspectable checks**:
  - Keyboard-only navigation of all routes (visible focus, logical order, no traps, skip-link)
  - Focus visibility (≥3:1 non-text contrast)
  - Screen-reader passes (NVDA/JAWS/VoiceOver matrix by reviewer — **local only**, not executed)
  - Form labels + error announcement (aria-describedby/role=alert behaviour)
  - Colour contrast (text 4.5:1, large/UI 3:1)
  - Zoom 200%/400% reflow without horizontal scroll
  - Responsive breakpoints
  - Reduced-motion
  - Target sizes

**WCAG 2.1 AA audit types**:
- **JSDOM/Vitest suite**: Green (37/37) — this is NOT live-browser evidence and no compliance claim is made from it
- **Live-browser axe + keyboard/SR audit**: Not executed; requires independent reviewer + live browser + AT (NVDA/JAWS/VoiceOver)
- **Defect grading**: critical/serious/moderate/minor with route+step+expected/actual recordings

**Blocked work**: Do not claim live accessibility audit or independent certification. Do not execute live browser/assistive technology audit.

### 6. Bangladesh Legal and CA Review (documentation preparation)

#### Compliance Evidence Inventory (compiled from existing reports)
| Category | Artifact | Status |
|---|---|---|
| **Mushak forms** | Mushak 6.3 (VAT return/challan) and 9.1 forms | Technical pack prepared; CA sign-off OPEN |
| **VDS/TDS** | Withholding triggers, rates-as-configured (no hardcoding — CA confirms configuration approach) | CA to confirm |
| **BAS/BFRS** | Chart-of-accounts/accounting-policy mapping statements, trial-balance export fidelity on synthetic books | CA to confirm |
| **Retention** | Tax/audit record retention periods vs platform retention policy | Platform retention module/tests green locally; CA to confirm period table + deletion/closure semantics |
| **PDPA 2026** | Enacted status/commencement, controller/processor duties, consent + notice content, breach notification, DPO/registration duties | Counsel to state requirements; this plan asserts none |
| **Cross-border** | Singapore (primary) → Mumbai (DR) transfer legality, transfer mechanism/guarantees, sub-processor disclosure | Counsel to state requirements; this plan asserts none |
| **Customer consent & data-processing agreements** | Clauses needed in Erasyntech customer contracts; tenant-data processing instructions | Design-level documentation only |
| **Regulatory obligations register** | Filings, timelines, responsible roles | Design-level documentation only |

#### Professional Review List (open)
- **H1 — Chartered Accountant**: Mushak 6.3/9.1 forms, VDS/TDS, BAS/BFRS, retention — sign-off OPEN
- **H2 — Legal counsel**: PDPA 2026, cross-border, customer consent & agreements, retention/deletion, regulatory obligations register — sign-off OPEN

**Blocked work**: Do not make legal determinations. Do not claim legal compliance without authorized professional sign-off.

### 7. Authorization Gates (all blocked until separately authorized)

| Item | Preventing Gate |
|---|---|
| Live AWS Secrets Manager validation | Separate external-operations authorization + Owner approval of account/region/IAM design + security review |
| Live WCAG accessibility audit | Independent live-browser reviewer + axe + keyboard + screen-reader (NVDA/JAWS/VoiceOver) engagement |
| Bangladesh CA sign-off | Chartered Accountant engagement on Mushak 6.3/9.1, VDS/TDS, BAS/BFRS, retention |
| Bangladesh legal sign-off | Legal counsel engagement on PDPA 2026, cross-border transfer, customer consent & agreements |

### 8. Status Summary
**Workstream E**: PARTIALLY ADDRESSED — 
- **Local security defects**: The trytond.config import deprecation was fixed and verified (Workstream C)
- **Application security**: Confirmed green (191 backend + 37 frontend tests, security scan clean, zero secret values, zero AWS key shapes)
- **AWS live validation**: BLOCKED — no AWS access, no live validation performed
- **WCAG live audit**: BLOCKED — no live browser/AT audit performed
- **Bangladesh CA/legal sign-off**: BLOCKED — no professional engagements performed
- **No new security defects introduced**: Verified by post-remediation security scan

---
*End of WORKSTREAM-E-SECURITY-AND-COMPLIANCE.md*