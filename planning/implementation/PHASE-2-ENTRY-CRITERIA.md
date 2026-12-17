# Erasyntech ERP — Phase 2 Entry Criteria & Gate Checklist

**Document Status:** Governance Gate — Pre-Phase 2  
**Date:** 2026-12-04  
**Phase 1 Status:** `COMPLETE (PASS)`  
**Phase 2 Authorization:** **NOT GRANTED** (Requires Project Owner sign-off on mandatory gates below)

---

## 1. Mandatory Project Owner Approvals Required Before Phase 2

Phase 2 (**Tryton ERP Installation & Configuration**) cannot begin until the Project Owner explicitly approves:

| Gate ID | Decision | Required Action | Status |
|---|---|---|---|
| **G-01** | **OQ-007** (Version Strategy) | Approve exact Tryton series (`8.0 LTS` recommended), Python (`3.11+`), and PostgreSQL (`18.6`) baseline | `PROPOSED` |
| **G-02** | **PG-COMPAT** (PostgreSQL Support) | Approve `PostgreSQL 18.6` as minimum supported version (or authorize PG 16/17 CI runners) | `PROPOSED` |
| **G-03** | **ADR-003** (App Server Topology) | Approve `Topology Option C (Hybrid)` or `Topology Option A (Shared)` for initial deployment | `PROPOSED` |
| **G-04** | **GAP-009** (Legacy `stock_account`) | Formally close `GAP-009` as refuted/superseded by `account_stock` | `PROPOSED` |

---

## 2. Immediate Post-Approval Engineering Prerequisites (Start of Phase 2)

Once `G-01` (`OQ-007`) is approved, Phase 2 executes in strict order:
1. Install pinned `trytond` and core modules in an isolated `D:\` virtual environment (preserving `.venv` / Milestones A–C).
2. Execute **programmatic `tryton.cfg` extraction** across the pinned Tryton release packages, recording exact versions and SHA-256 / commit hashes, detecting any cycles, and generating a verified topological activation order to close **`GAP-001` (`BLOCKED` → `APPROVED`)**.
3. Wire `trytond-admin` initialization for `ir` and `res` into a clean post-provisioning hook without altering `D-02`–`D-10` or `platform/` security boundaries.

---

## 3. Decisions Required Before Later Phases (Non-Blocking for Phase 2 Local Install, Required Before Phase 5–8)

| Decision ID | Target Phase Gate | Summary | Status |
|---|---|---|---|
| **OQ-013** | Phase 5 (Auth & BFF) | Staged MVP auth + admin MFA + post-MVP OIDC/SSO | `PROPOSED` |
| **OQ-014** | Phase 7–8 (Staging/Prod) | Production `SecretStore` (`vault://` vs `secretsmanager://`) & rotation | `PROPOSED` |
| **OQ-015** | Phase 8 (Production) | Tiered retention preserving `D-10` & `D-09` A1 | `PROPOSED` |
| **OQ-017** | Phase 7–8 (DR & Prod) | Numeric RPO/RTO & backup tiers | `PROPOSED` |
| **OQ-018..021** | Phase 7–8 (Localization & Prod) | Initial countries, statutory rules, localization matrix, hosting residency & tier criteria | `PROPOSED` |

---

## 4. Non-Regression Prerequisites (Continuous)

- [x] Phase 1 Frontend (`frontend/`) builds (`next build`), lints (`eslint`), typechecks (`tsc`), and passes Vitest (`8/8`).
- [x] Milestones A–C (`platform/`) pass all `142` pytest tests on PostgreSQL `18.6`.
- [x] `MOD-09` Payroll remains `BLOCKED` and Healthcare remains `RESEARCH_ONLY / BLOCKED`.
