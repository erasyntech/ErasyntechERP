# Document 07 — Phase 7 Remediation Priority & Authorization Decision Brief

**Date:** 2026-12-05  
**Status:** **`PLANNING BRIEF ONLY — DOES NOT AUTHORIZE IMPLEMENTATION`**  
**Phase 7 Verdict:** **`CONDITIONAL PASS`** *(not production launch approval)*  
**Phase 8 Status:** **`NOT APPROVED / NOT AUTHORIZED`**  
**Reference Package:** `planning/implementation/governance-and-architecture-package/` (`README.md`, `01`–`06`)

---

## 1. Governance Baseline & Preserved Facts

This brief separates approved decisions, open technical remediation, outstanding validation/evidence, unresolved governance decisions, and unauthorized work. It does **not** authorize implementation, staging execution, or deployment.

- **Approved & Preserved Decisions:**
  - `ADR-001` (Hybrid Customer Onboarding Model — `Accepted`).
  - `ADR-002` (Dedicated Database per Customer — `Accepted`).
  - `D-02` through `D-10` and `CFG-01` through `CFG-04` (Provisioning security, naming, `SecretStore`, library-only `D-05`, `last_verified_at` `D-06`, locking `D-07`, empty DB `D-08`, inert cleanup `D-09 A1`, append-only ledger `D-10`, and `ERASYNTECH_*` env vars).
  - `OQ-017` recovery objectives (`RPO <= 15 minutes`, `RTO <= 2 hours`) are **`APPROVED`**. Its external Linux staging PITR restore drill remains **`OPEN`**. *(Do not request a new approval for the already-approved recovery objectives.)*
  - `OQ-020` regional architecture (`ap-southeast-1` Singapore Primary + `ap-south-1` Mumbai DR) is **`APPROVED (Architecture Only)`**. Legal cross-border sign-off and staging DR validation remain **`OPEN`**. This does **not** authorize AWS resource creation, production infrastructure changes, or production deployment.
- **Unresolved Governance Decisions (`REQUIRES PROJECT OWNER DECISION`):**
  - `D-01` remains **`OPEN — NOT APPROVED`** (existing implementation code and passing tests do not constitute Project Owner authorization).
  - `OQ-013`, `OQ-014`, `OQ-015`, `OQ-018`, `OQ-019`, `OQ-021`, and `ADR-003` remain unresolved wherever authoritative repository records conflict.
- **Explicit Scope Exclusions:**
  - `MOD-09` Payroll remains **`BLOCKED`**.
  - Healthcare remains **`RESEARCH_ONLY / BLOCKED`**.
- **Design-Only Specifications (Not Implemented):**
  - Audited Super Admin support access (`02-AUDITED-SUPER-ADMIN-SUPPORT-ACCESS-DESIGN.md`).
  - CMS architecture and content model (`03-CMS-ARCHITECTURE-AND-CONTENT-MODEL.md`).

---

## 2. Priority Model

| Priority | Definition | Rationale |
|---|---|---|
| **P0** | **Critical security, authorization, or tenant-isolation blocker** | Must be resolved before any multi-tenant exposure or staging/production gate closure because failure creates direct unauthorized access or cross-tenant privilege risk. |
| **P1** | **Required for Phase 7 production-readiness evidence or statutory/legal assurance** | Mandatory staging certifications, disaster recovery drills, formal governance resolutions, and legal/CA sign-offs required to close Phase 7. |
| **P2** | **Required before the corresponding feature or capability can be released** | Feature-level security/UX integrations (MFA UI, tenant switching, entitlements, CMS readiness) that block releasing those specific capabilities. |
| **P3** | **Later enhancement or non-blocking improvement** | Consistency and polish items that do not block core security or Phase 7 gate closure. |

---

## 3. Phase 7 Remediation & Governance Register

| # | Item | Current Status | Severity / Impact | Dependency | Required Remediation / Validation | Exact Acceptance Evidence Required | New PO Decision? | Separate Impl Auth? | Priority & Rationale |
|---|---|---|---|---|---|---|---|---|---|
| 1 | **`TB-06`** — Linux staging PgBouncer (`pool_mode=session`), shared/sticky session store & multi-worker isolation | `OPEN` | High — In-memory `ServerSessionStore` fails across multi-worker BFF; PgBouncer uncertified on Linux | Linux staging host, PG `18.6`, `pgbouncer`, `deploy/staging/pgbouncer.ini` | Replace in-memory `ServerSessionStore` with shared Redis/PG store (or certify sticky sessions); execute `run_tb06_staging.sh` on authorized Linux staging | Linux staging log of `run_tb06_staging.sh`, `SHOW POOLS; SHOW STATS;`, multi-worker tenant isolation & session-store test results | No | Yes (for shared session store code & staging run) | **P1** — Required Phase 7 capacity & session-consistency evidence |
| 2 | **`TB-02`** — `ir.queue` background-worker tenant/access context wrapper | `OPEN` | Critical — Upstream `ir.queue` bypasses `_check_access` at execution | Tryton `8.0.15` runtime (`tryton_integration/`) | Implement wrapper serializing `caller`, `tenant_id`, `company_id` and re-applying `_check_access` inside tasks | Wrapper implementation + automated negative privilege-escalation test | No | Yes | **P0** — Prevents privilege escalation in background jobs |
| 3 | **`TB-03`** — Dedicated-tier placement enforcement for custom Python modules | `OPEN` | Critical — Custom Python executes in-process with full `trytond` server privileges | `ADR-003` & `OQ-021` formal decisions | Enforce automated placement/routing guard rejecting custom Python on shared tier and routing to Dedicated tier | Automated placement guard tests + routing policy verification | Yes (via `ADR-003` & `OQ-021`) | Yes | **P0** — Prevents cross-tenant code execution in shared workers |
| 4 | **`OQ-017`** — Staging PITR restore drill (`RPO <= 15m` / `RTO <= 2h` already `APPROVED`) | Recovery targets `APPROVED`; Staging drill `OPEN` | High — Local PG 18.6 drill passed (`7.392s`), but external Linux staging drill is unexecuted | External Linux staging host, `deploy/staging/run_pitr_drill.sh` | Execute `run_pitr_drill.sh` on authorized Linux staging | Staging PITR execution log proving `RPO <= 15m` and `RTO <= 2h` | **No** (targets already approved) | Yes (staging execution) | **P1** — Required DR evidence before Phase 8 |
| 5 | **`OQ-019`** — Bangladesh CA/legal review (Mushak 6.3/9.1, VDS/TDS, BAS/BFRS, PDPA 2026) | Tech `IMPLEMENTED`; Statutory/Legal `OPEN`; PO status conflicting | High — Commercial launch in `BD` cannot legally proceed without statutory & PDPA verification | External Bangladesh CA & legal counsel; PO formal reconciliation | Obtain formal CA/legal sign-off on tax templates, accounting compliance, and PDPA 2026 DSAR/DPO controls | Signed CA/legal compliance record + PO formal sign-off | **Yes** (resolve doc conflict) | No (legal/compliance review) | **P1** — Hard regulatory launch blocker for `BD` market |
| 6 | **`OQ-020`** — Legal cross-border sign-off & staging DR validation (`ap-southeast-1` / `ap-south-1` `APPROVED` as architecture only) | Architecture `APPROVED`; Legal & Staging DR `OPEN` | High — Cross-border data transfer and cross-region DR remain unvalidated | `OQ-019` PDPA legal counsel; authorized Linux/AWS staging | Complete PDPA 2026 cross-border legal checklist and execute cross-region DR validation in authorized staging | Signed `OQ-020-DATA-RESIDENCY-LEGAL-CHECKLIST.md` + staging DR validation log | **No** (architecture already approved) | Yes (staging DR validation only; no prod AWS) | **P1** — Required residency & cross-region DR assurance |
| 7 | **`OQ-014 / TB-04`** — AWS KMS/IAM/Secrets Manager staging verification | Code `IMPLEMENTED` (stub-verified); Live AWS `OPEN`; PO status conflicting | High — Production `SecretStore` unverified against live AWS KMS/IAM | `OQ-020` region, authorized staging AWS account/IAM/KMS, PO reconciliation | Verify `AwsSecretsManagerStore` against authorized staging Secrets Manager / KMS; resolve PO status conflict | Staging verification log (`secretsmanager://` round-trip) + signed PO record | **Yes** (resolve doc conflict) | Yes (staging verification) | **P1** — Required secrets security evidence |
| 8 | **`OQ-013`** — MFA governance contradiction & backend/test evidence | Backend `IMPLEMENTED` & `VERIFIED` (`mfa.py`); PO status conflicting | High — Governance records disagree (`APPROVED` vs `AWAITING PO DECISION`) | None (docs reconciliation) | Obtain explicit PO sign-off reconciling `GATE-CLOSURE-REPORT` vs `GOVERNANCE-DECISION-PACKAGE` | Signed PO governance record confirming `OQ-013` Option A | **Yes** | No | **P1** — Governance closure required for auth policy |
| 9 | **`OQ-015`** — Audit & operational retention governance contradiction | `IMPLEMENTED` & `VERIFIED` (`retention.py`); PO status conflicting | Medium — Governance records disagree (`APPROVED` vs `AWAITING PO DECISION`) | None (docs reconciliation) | Obtain explicit PO sign-off on 7-year audit / 90-day operational retention windows | Signed PO governance record confirming `OQ-015` | **Yes** | No | **P1** — Governance closure for compliance & audit retention |
| 10 | **`OQ-018`** — Localization/currency governance contradiction | `IMPLEMENTED` & `VERIFIED` (`en-US`/`bn-BD`, `BDT`/`USD`); PO status conflicting | Medium — Governance records disagree (`APPROVED` vs `AWAITING PO DECISION`) | None (docs reconciliation) | Obtain explicit PO sign-off confirming `OQ-018` Option A | Signed PO governance record confirming `OQ-018` | **Yes** | No | **P1** — Governance closure for localization scope |
| 11 | **`OQ-021` & `ADR-003`** — Dedicated-tier placement & conflicting ADR status | `OQ-021` `PROPOSED`; `ADR-003` `Proposed` in `decisions/` vs `APPROVED` in blocker register | High — Blocks `TB-03` enforcement and application server topology governance | PO decision | `ADR-003`: Options A/B/C remain open for PO selection (Option C Hybrid is a proposed recommendation only, not approved). `OQ-021`: Options A/B remain open for PO selection (Option A is a proposed recommendation only, not approved). Formal PO decisions are required before treating either option as approved. | Signed `ADR-003` decision in `decisions/` + signed `OQ-021` decision record | **Yes** | No | **P1** — Required architectural governance closure |
| 12 | **`D-01`** — Tenant provisioning implementation governance | `OPEN — NOT APPROVED` (code/tests exist in `platform/`) | High — Implementation exists without formal `D-01` authorization | PO ratification decision | Reconcile `D-01` via explicit PO ratification (preserving `D-02`–`D-10`, `CFG-01`–`CFG-04`) | Signed PO ratification of `D-01` | **Yes** | Yes (for any real provisioning) | **P1** — Governance alignment before any provisioning use |
| 13 | **Frontend `/admin` route-level auth & role guard** | `OPEN` (`Sidebar` hides link, but `/admin` renders unguarded) | Critical — Any unauthenticated visitor can open `/admin` UI directly | `AuthContext` (`useAuth`, `hasPermission`) | Add route-level auth + admin role guard failing closed (`403` / redirect) | Updated `/admin` route + Vitest unauthorized-access test passing | No | Yes | **P0** — Direct route-access security exposure |
| 14 | **Frontend MFA UI integration** | `OPEN` (BFF `/api/v1/auth/mfa/*` exists; UI missing) | High — Admin/operator MFA (`OQ-013`) cannot be completed via UI | `OQ-013` PO sign-off, `bff-client.ts`, `LoginForm.tsx` | Wire TOTP challenge, recovery-code fallback, and MFA enrollment UI | Updated `bff-client.ts` / `LoginForm.tsx` + Vitest MFA flow tests | No (via `OQ-013`) | Yes | **P2** — Required before admin/operator MFA login release |
| 15 | **Frontend tenant-switching integration** | `OPEN` (BFF `POST /api/v1/context/tenant` exists; UI only switches company) | Medium — Multi-tenant users cannot switch tenants in UI | `AuthContext.tsx`, `Topbar.tsx`, BFF `/api/v1/auth/me` contract | Add `switchTenant()` in `bff-client.ts` / `AuthContext.tsx` and Tenant Switcher in `Topbar.tsx` | Updated components + Vitest tenant-switch tests | No | Yes | **P2** — Required for multi-tenant user release |
| 16 | **Removal of blocked `Payroll` (`MOD-09`) & `Healthcare` from active/demo catalogs** | `OPEN` (Present in `frontend/src/lib/demo-data.ts`) | High — Misleads visitors by advertising `BLOCKED` capabilities | Governance exclusion (`MOD-09`, `HEALTHCARE`) | Remove `Payroll` and `Healthcare` from `MARKETPLACE_MODULES`, `PRICING_TIERS`, and `TARGET_INDUSTRIES` | Updated `demo-data.ts` + Vitest catalog exclusion test | No | Yes | **P0** — Prevents misrepresentation of blocked scope |
| 17 | **`/portal/custom-services` alignment with Custom Solutions hub** | `OPEN` (`/portal/custom-services` renders `CustomServicesView` instead of `/services` 5-tile hub) | Low — Inconsistent UX between `/services` and `/portal/custom-services` | `services/page.tsx` | Align `/portal/custom-services` with `/services` 5-tile Custom Solutions navigation | Updated route + Vitest navigation consistency test | No | Yes | **P3** — UX consistency improvement |
| 18 | **Server-side module entitlements & tenant context integration** | `OPEN` (Hardcoded `isPurchasedDemo` / `AVAILABLE_FOR_PURCHASE_IDS` in frontend) | Medium — Frontend tile lock states are not driven by server entitlements | `EntitlementService` (`platform/`), BFF `/api/v1/auth/me` extension | Expose `entitled_modules` from BFF and bind `Sidebar`, `/erp`, and `/portal` tile states | BFF contract + frontend entitlement-gating tests | No | Yes | **P2** — Required before live multi-tenant module gating |
| 19 | **CMS implementation readiness, editorial governance & security dependencies** | `DESIGN ONLY` (`03-CMS-ARCHITECTURE-AND-CONTENT-MODEL.md`) | Medium — Public pages currently use static/demo data | CMS schema/API design approval, `OQ-018` (`en-US`/`bn-BD`), `OQ-020` media bucket | Approve CMS design, implement BFF CMS endpoints, editorial RBAC, media validation, and `cms-client.ts` | CMS backend/BFF tests + Next.js ISR/preview tests | Yes (to authorize CMS impl) | Yes | **P2** — Required before CMS-driven public site launch |
| 20 | **Live browser accessibility / WCAG 2.1 AA evidence** | `OPEN` (Only Vitest + jsdom DOM/ARIA tests run) | Medium — Contrast, focus order, and screen-reader behavior unverified in real browser | Running frontend build + accessibility audit tooling | Perform live browser WCAG 2.1 AA & keyboard/contrast audit across light/dark & responsive viewports | Browser WCAG 2.1 AA audit report with zero critical violations | No | Yes (audit execution) | **P1** — Noted gap in `PHASE-7-FRONTEND-QUALITY-AND-ACCESSIBILITY-REPORT.md` |

---

## 4. Authorization Matrix

| Authorization Category | Included Work | Governing Constraint |
|---|---|---|
| **Already Authorized within Phase 7 Closure** | Governance reconciliation preparation, remediation planning, read-only audits, and evidence gap tracking. | Must not modify code, schemas, or infra without separate authorization. |
| **Documentation / Design Only** | Maintaining `01`–`07` design/governance package; preparing PO sign-off packets; drafting `ADR-003` update text for PO signature. | Design specifications (`02` Support Access, `03` CMS, `04` Multi-Tenant, `05` Frontend Remediation) do not authorize implementation. |
| **Requires Separate PO Implementation Authorization** | Implementing `TB-02`, `TB-03`, shared session store (`TB-06`), Frontend remediations (`#13`–`#18`), CMS implementation (`#19`), and ratifying `D-01` / `OQ-013`–`OQ-015`, `OQ-018`–`OQ-021`, `ADR-003`. | Must receive explicit written PO authorization before code/SQL changes begin. |
| **Explicitly Prohibited Until Separately Approved** | **1.** Phase 8 implementation<br>**2.** Real tenant provisioning<br>**3.** Production deployment or production infrastructure changes<br>**4.** Production AWS resource creation<br>**5.** Staging PITR/DR execution<br>**6.** Execution of `deploy/staging/run_tb06_staging.sh` or `deploy/staging/run_pitr_drill.sh`<br>**7.** Customer onboarding or launch | Strictly prohibited under current authorization. |

---

## 5. Dependency-Aware Recommended Execution Sequence

1. **Stage 0 — Formal Governance Reconciliation (`P1` Decisions)**
   - *Prerequisites:* `01-PHASE-7-GOVERNANCE-RECONCILIATION.md`.
   - *Approval Required:* Project Owner sign-off on `OQ-013`, `OQ-014`, `OQ-015`, `OQ-018`, `OQ-019`, `OQ-021` (Options A/B remain open; Option A is a proposed recommendation only, not approved), `ADR-003` (Options A/B/C remain open; Option C Hybrid is a proposed recommendation only, not approved), and `D-01` ratification. Formal Project Owner decisions are still required before treating any of these options as approved.
   - *Exit Evidence:* Single signed Project Owner governance decision record.

2. **Stage 1 — Critical Security & Scope Remediation (`P0`)**
   - *Prerequisites:*
     - **Independent of Stage 0 governance decisions:** Item `#13` (Frontend `/admin` route-level authentication and role guard), Item `#16` (removal of blocked `Payroll` and `Healthcare` from active/demo catalogs), and Item `#2` (`TB-02` `ir.queue` background-worker tenant/access context wrapper) may proceed independently of Stage 0 **once separate implementation authorization is explicitly granted** (none of these three are currently authorized).
     - **Dependent on Stage 0:** Only Item `#3` (`TB-03` Dedicated-tier placement enforcement) depends on Project Owner resolution of `ADR-003` and `OQ-021` in addition to separate implementation authorization.
   - *Work:* Frontend `/admin` route guard (`#13`), blocked `Payroll`/`Healthcare` catalog removal (`#16`), `TB-02` `ir.queue` wrapper (`#2`), `TB-03` Dedicated-tier placement guard (`#3`).
   - *Exit Evidence:* Passing Vitest security/catalog tests and pytest `TB-02`/`TB-03` negative tests.

3. **Stage 2 — Staging Infrastructure, Session Store & DR Certification (`P1`)**
   - *Prerequisites:* Stage 0 (`OQ-014`, `ADR-003`), authorized Linux staging host & staging AWS account.
   - *Work:* Shared BFF session store + `TB-06` `run_tb06_staging.sh` (`#1`), `OQ-017` `run_pitr_drill.sh` (`#4`), `OQ-014` live AWS Secrets Manager staging test (`#7`), `OQ-020` cross-region DR validation (`#6`).
   - *Exit Evidence:* Staging execution logs (`SHOW POOLS`, RTO/RPO measurements, Secrets Manager round-trip).

4. **Stage 3 — Statutory, Legal & Accessibility Sign-Off (`P1`)**
   - *Prerequisites:* Stage 0 (`OQ-019`).
   - *Work:* `OQ-019` Bangladesh CA/legal sign-off (`#5`), `OQ-020` PDPA cross-border legal sign-off (`#6`), live browser WCAG 2.1 AA audit (`#20`).
   - *Exit Evidence:* Signed legal/CA records and browser WCAG audit report.

5. **Stage 4 — Feature Integration & UX Alignment (`P2` / `P3`)**
   - *Prerequisites:* Stages 0–1; separate implementation authorization.
   - *Work:* Frontend MFA UI (`#14`), tenant switching (`#15`), server-side entitlements contract (`#18`), CMS implementation (`#19`), `/portal/custom-services` alignment (`#17`).
   - *Exit Evidence:* Passing BFF + Vitest integration tests and `pnpm build`.
