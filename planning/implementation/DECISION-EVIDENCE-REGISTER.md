# Erasyntech ERP — Decision Evidence Register

**Document Status:** Consolidated Evidence Register  
**Date:** 2026-12-04  
**Purpose:** Trace every governance and technical decision in `MASTER-PROJECT-OWNER-DECISION-PACKAGE.md` to verified repository artifacts and external authoritative sources.

---

## 1. Evidence Traceability Matrix

| Decision ID | Status | Primary Repository Evidence | External Authoritative Evidence | Gaps / Notes |
|---|---|---|---|---|
| **UI-OPTION-A** | `APPROVED` | `frontend/`, [PHASE-1-IMPLEMENTATION-AND-VERIFICATION-REPORT.md](file:///d:/Erasyntech-ERP/planning/implementation/PHASE-1-IMPLEMENTATION-AND-VERIFICATION-REPORT.md) | Next.js 16, React 19, TypeScript 5.9 | Phase 1 verified `PASS` (`8/8` Vitest, `142` pytest preserved) |
| **OQ-007** | `PROPOSED` | `platform/pyproject.toml` (`>=3.11`, `psycopg>=3.1`), `TRYTON-CAPABILITY-RESEARCH.md` §1 | `tryton.org/download`, `docs.tryton.org/8.0/server/releases.html`, `postgresql.org/support/versioning/` | Tryton 8.0 LTS (Apr 2026–Apr 2031); PG 18.6 (Nov 2030); Python 3.11.9 active |
| **ADR-003** | `PROPOSED` | `ADR-003-application-server-architecture.md`, `APPLICATION-SERVER-TOPOLOGY-RESEARCH.md`, `ADR-003-DECISION-READINESS-REVIEW.md` | Tryton multi-DB / `ir.queue` / `trytond-worker` docs | Numeric 200+ user capacity benchmarks deferred to Phase 7 load test |
| **GAP-001** | `BLOCKED` | `TRYTON-DEPENDS-EVIDENCE-LOG.md` (cycles & pending SHAs), `MOD-ID-TRYTON-MAPPING.md` | `docs.tryton.org/8.0/` module docs | Remains `BLOCKED` until `OQ-007` is approved and `tryton.cfg` is extracted |
| **GAP-009** | `PROPOSED` | `ACTIVATION-DEPENDENCY-GRAPH.md` (line 230), `TRYTON-DEPENDS-EVIDENCE-LOG.md` (§5.1, §9.3), `MOD-ID-TRYTON-MAPPING.md` | `docs.tryton.org/projects/modules-account-stock-continental/en/8.0/` | `stock_account` confirmed absent; `account_stock` family verified |
| **OQ-013** | `PROPOSED` | `SOFTWARE-REQUIREMENTS-SPECIFICATION.md` (line 1489), `API-AND-INTEGRATION-ARCHITECTURE-RESEARCH.md` §10 | Tryton Argon2id & `LoginAttempt` docs | Separates MVP controls from Phase 5/6 OIDC/SSO |
| **OQ-014** | `PROPOSED` | `platform/erasyntech_control/secrets.py`, `TENANT-PROVISIONING-CONFIGURATION-DECISION-ANALYSIS.md` | `developer.hashicorp.com/vault/docs/secrets/databases/postgresql`, `aws.amazon.com/secrets-manager/pricing/` | Preserves `D-04`, `D-09` A1, `CFG-02` |
| **OQ-015** | `PROPOSED` | `platform/erasyntech_control/sql/004_tenant_provisioning_attempts.sql`, `PHASE-6-TASK-TENANT-PROVISIONING.md` | N/A (Internal Governance) | Preserves `D-10` append-only ledger & `D-09` A1 non-deletion |
| **PG-COMPAT** | `PROPOSED` | `platform/tests/` (`142 passed` on PG 18.6) | `postgresql.org/support/versioning/` | PG 16/17 untested locally; not claimed without CI runners |
| **OQ-017** | `PROPOSED` | `SOFTWARE-REQUIREMENTS-SPECIFICATION.md` (line 1493), `HIGH-AVAILABILITY-AND-DISASTER-RECOVERY-RESEARCH.md` | PostgreSQL PITR / WAL archiving docs | Numeric RPO/RTO targets not invented; pending PO confirmation |
| **OQ-018..021** | `PROPOSED` | `SOFTWARE-REQUIREMENTS-SPECIFICATION.md` (lines 1499–1502), `AGENTS.md` §7, `INDUSTRY-DOMAIN-RESEARCH.md` | N/A (Business & Legal Inputs) | Initial markets, residency, and tier criteria pending PO confirmation |
