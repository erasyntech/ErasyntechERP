# Erasyntech ERP — Consolidated Governance & Architecture Design Package

**Date:** 2026-12-05  
**Authorization Scope:** Phase 7 Production Readiness Gate Closure, Governance Reconciliation Preparation, Multi-Tenant SaaS Architecture Design, CMS Architecture & Design, and Frontend Security/UX Remediation Specifications.  
**Implementation Status:** **DESIGN & GOVERNANCE ONLY — PHASE 8 NOT AUTHORIZED.**

---

## Document Index

| # | Document | Purpose |
|---|---|---|
| **01** | [01-PHASE-7-GOVERNANCE-RECONCILIATION.md](file:///d:/Erasyntech-ERP/planning/implementation/governance-and-architecture-package/01-PHASE-7-GOVERNANCE-RECONCILIATION.md) | Reconciles `SEC-P7-01`, `TB-06`/`TB-02`/`TB-03`, `OQ-013`–`OQ-021`, `ADR-003`, `D-01`–`D-10`, `TG-01`–`TG-03`, and `MOD-09` Payroll / Healthcare exclusions without silently resolving contradictions. |
| **02** | [02-AUDITED-SUPER-ADMIN-SUPPORT-ACCESS-DESIGN.md](file:///d:/Erasyntech-ERP/planning/implementation/governance-and-architecture-package/02-AUDITED-SUPER-ADMIN-SUPPORT-ACCESS-DESIGN.md) | Just-in-Time (JIT) / Break-Glass audited support access architecture for Super Admin operators. |
| **03** | [03-CMS-ARCHITECTURE-AND-CONTENT-MODEL.md](file:///d:/Erasyntech-ERP/planning/implementation/governance-and-architecture-package/03-CMS-ARCHITECTURE-AND-CONTENT-MODEL.md) | CMS architecture, localized content models (`en-US`/`bn-BD`), editorial workflows, media security, Next.js ISR, and BFF boundary. |
| **04** | [04-MULTI-TENANT-SAAS-ARCHITECTURE.md](file:///d:/Erasyntech-ERP/planning/implementation/governance-and-architecture-package/04-MULTI-TENANT-SAAS-ARCHITECTURE.md) | Dedicated database-per-company SaaS architecture preserving `ADR-001`, `ADR-002`, `D-02`–`D-10`, and `CFG-01`–`CFG-04`. |
| **05** | [05-FRONTEND-REMEDIATION-SPECIFICATION.md](file:///d:/Erasyntech-ERP/planning/implementation/governance-and-architecture-package/05-FRONTEND-REMEDIATION-SPECIFICATION.md) | Exact specifications for `/admin` route guard, MFA UI, tenant switching, blocked catalog cleanup, `/portal/custom-services` alignment, entitlement contracts, and CMS content separation. |
| **06** | [06-PHASE-7-REMEDIATION-CHECKLIST.md](file:///d:/Erasyntech-ERP/planning/implementation/governance-and-architecture-package/06-PHASE-7-REMEDIATION-CHECKLIST.md) | Acceptance criteria and evidence requirements to close Phase 7 gates prior to any Phase 8 consideration. |

---

## Status Legend

- **`APPROVED`**: Formally approved by the Project Owner in an authoritative ADR or decision record.
- **`IMPLEMENTED`**: Code, SQL, or configuration exists in the repository (does *not* imply formal approval).
- **`VERIFIED`**: Automated tests, drills, or audits passed in a documented environment.
- **`PROPOSED`**: Documented option awaiting formal Project Owner sign-off.
- **`OPEN`**: Unresolved technical or operational gate.
- **`REQUIRES PROJECT OWNER DECISION`**: Contradictory or unapproved governance item requiring explicit Project Owner sign-off.

---

## Related Architecture Decision Records (ADRs)

- [ADR-001: Customer Onboarding Model](file:///d:/Erasyntech-ERP/decisions/architecture-decisions/ADR-001-customer-onboarding-model.md) — `Accepted` (Hybrid Onboarding Model)
- [ADR-002: Database per Customer](file:///d:/Erasyntech-ERP/decisions/architecture-decisions/ADR-002-database-per-customer.md) — `Accepted` (Dedicated database per customer/company)
- [ADR-003: Application Server Architecture](file:///d:/Erasyntech-ERP/decisions/architecture-decisions/ADR-003-application-server-architecture.md) — `Proposed` in `decisions/` (conflicting `APPROVED` claim in `planning/implementation/` — see Document 01)
