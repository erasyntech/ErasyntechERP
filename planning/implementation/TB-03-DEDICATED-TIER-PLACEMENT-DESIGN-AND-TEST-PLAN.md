# TB-03 — Dedicated-Tier Custom Python Module Placement Design & Test Plan

**Date:** 2026-12-05  
**Status:** **`DESIGN & DECISION REQUEST ONLY — IMPLEMENTATION BLOCKED ON ADR-003 & OQ-021`**

---

## 1. Governance Constraint
Per `decisions/architecture-decisions/ADR-003-application-server-architecture.md` (`Proposed`) and `PRODUCTION-READINESS-GOVERNANCE-DECISION-PACKAGE.md` §OQ-021 (`PROPOSED`), neither `ADR-003 Option C` nor `OQ-021 Option A` has been formally approved by the Project Owner. Therefore, no choice-dependent placement architecture is implemented here.

---

## 2. Root Cause & Impact Analysis
- Tryton `8.0.15` custom Python modules execute **in-process** inside `trytond` worker processes with full server and Python runtime privileges.
- Allowing tenant-specific custom Python modules inside a shared multi-tenant `trytond` worker pool creates an unacceptable cross-tenant privilege-escalation and code-execution risk (`GAP-005` / `TB-03`).
- Affected components once `ADR-003` & `OQ-021` are resolved:
  1. `platform/erasyntech_control/models.py` & `repositories.py` (tenant `deployment_tier` / `custom_modules_allowed` attribute).
  2. `tryton_integration/dependency_gate.py` (rejecting non-standard/custom Python module activation on shared-tier tenants).
  3. `bff/erasyntech_bff/control_plane_backend.py` (routing Dedicated-tier tenants to isolated worker pools).

---

## 3. Proposed Placement Design (Contingent on PO Approval)
1. **Shared Tier Guard**: `dependency_gate.py` maintains an explicit allowlist of verified Tryton `8.0.15` core/operations modules (`PHASE3_AND_4_MODULES`); any module outside the allowlist is rejected fail-closed (`DependencyGateError`) when `tenant.deployment_tier == "shared"`.
2. **Dedicated Tier Routing**: Tenants requiring custom Python modules are assigned `deployment_tier = "dedicated"` and routed to tenant-dedicated `trytond` worker processes and database pools.
3. **Audit Trail**: Every tier-placement check and rejection emits an immutable audit event.

---

## 4. Test Plan (To Execute Upon Authorization)
- `test_shared_tier_rejects_custom_python_module`: Verify `DependencyGateError` when a shared-tier tenant attempts to activate a custom module.
- `test_dedicated_tier_allows_verified_custom_module`: Verify Dedicated-tier tenant placement succeeds only on dedicated worker endpoint.
- `test_routing_isolation_between_shared_and_dedicated`: Verify BFF never routes a Dedicated-tier tenant to a shared `trytond` worker pool.

---

## 5. Exact Project Owner Decision Request
1. Select and record `ADR-003` Option (`A`, `B`, or `C`) in `decisions/architecture-decisions/ADR-003-application-server-architecture.md`.
2. Select and record `OQ-021` Option (`A` or `B`) in `08-PROJECT-OWNER-DECISION-REGISTER.md`.
3. Grant separate implementation authorization for `TB-03` placement guard and routing enforcement.
