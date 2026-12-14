# Phase 7 — Operational Approval & Pre-Execution Checklist

**Date:** 2026-12-05  
**Rule:** None of the operational activities below may be executed without explicit authorization and verified safety prerequisites.

---

## 1. Staging Operational Approvals Required

| Operation | Script / Procedure | Prerequisites | Safety Boundary | Approval Status | Sign-Off & Date |
|---|---|---|---|---|---|
| **TB-06 Staging Certification** | `deploy/staging/run_tb06_staging.sh` | Dedicated Linux staging host, PostgreSQL 18.6 (`max_connections >= 100`), PgBouncer (`pool_mode = session`), SCRAM-SHA-256 `/etc/pgbouncer/userlist.txt`, shared external session/MFA store | Never point at production DBs | `OPEN — NOT EXECUTED` | `________________` |
| **OQ-017 Staging PITR Drill** | `deploy/staging/run_pitr_drill.sh` | Isolated Linux staging host with PostgreSQL 18.6, unused ports `55432`/`55433`, `/tmp` scratch space | Disposable cluster only; never target existing PGDATA | `OPEN — NOT EXECUTED` | `________________` |
| **OQ-020 Regional DR Drill** | `OQ-020-REGIONAL-DR-FINAL-VALIDATION-PACKAGE.md` | Staging AWS accounts/VPCs in `ap-southeast-1` & `ap-south-1`, separate KMS CMKs, legal cross-border sign-off | Never fail over production DNS or live customer DBs | `OPEN — NOT EXECUTED` | `________________` |
| **OQ-014 AWS Staging Validation** | `OQ-014-PRODUCTION-SECRETSTORE-READINESS-PACKAGE.md` | PO approval of `OQ-014`, staging IAM role with `deploy/aws/iam-secretsmanager-policy-template.json`, KMS CMK | Never access production secrets | `OPEN — NOT EXECUTED` | `________________` |
| **Live-Browser WCAG 2.1 AA Audit** | `PHASE-7-WCAG-2.1-AA-ACCESSIBILITY-AUDIT.md` | Running local/staging Next.js + BFF + axe-core + screen reader | Read-only UI audit | `OPEN — NOT EXECUTED` | `________________` |

---

## 2. Phase 8 Gate

- **Phase 8 Implementation & Real Tenant Provisioning:** `NOT AUTHORIZED` until Project Owner formally approves `D-01`, `ADR-003`, `OQ-021`, `OQ-013`, `OQ-014`, `OQ-015`, `OQ-018`, `OQ-019`, and staging/WCAG gates close.
- **Project Owner Phase 8 Authorization Signature & Date:** `____________________________________`
