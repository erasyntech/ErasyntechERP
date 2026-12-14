# Exact Git Commit Allowlists (Read-Only)

**Date:** 2026-12-14 | **Branch:** `chore/phase7-ci-baseline` | **HEAD:** `4712d33`
**Total Entries:** 206 (206 from Task 2 + `planning/market-launch/04-GIT-CHANGE-CLASSIFICATION.md`)

## Summary & Verdict

| Group | Count | Proposed Commit Message | Verdict |
|---|---:|---|---|
| **Group 1: Public Website / Marketing** | 15 | `feat(web): add bilingual coming soon routes, marketing i18n, and launch docs` | **READY FOR PO APPROVAL** |
| **Group 2: Inqilab Inventory M2** | 11 | `feat(inqilab): preserve accepted M2-1.1 through M2-2.0 workspace and APIs` | **READY FOR PO APPROVAL** |
| **Group 3: Erasyntech CMS M1** | 13 | `feat(cms): add CMS M1 repository, BFF routes, and admin UI` | **READY FOR PO APPROVAL** |
| **Group 4: ERP Core / Phase 7 Docs** | 78 | `docs(phase7): add governance, architecture, and audit records` | **NEEDS CLARIFICATION** (archive vs keep in root) |
| **Needs PO Review (Shared/Infra)** | 28 | — | **NEEDS CLARIFICATION** |
| **Excluded (Scratch / Tooling)** | 61 | — | **MUST REMAIN EXCLUDED** |

## Group 1: Public Website / Marketing (15 files)

| Path | Git Status | Proposed Group | Reason | Secrets/Sensitive | Overlap / Frozen Baseline |
|---|---|---|---|---|---|
| `frontend/src/app/(public)/onboarding/page.tsx` | modified | Group 1: Public Website / Marketing | Public website, Coming Soon, i18n, or launch docs | No | None |
| `frontend/src/app/(public)/pricing/page.tsx` | modified | Group 1: Public Website / Marketing | Public website, Coming Soon, i18n, or launch docs | No | None |
| `frontend/src/app/layout.tsx` | modified | Group 1: Public Website / Marketing | Public website, Coming Soon, i18n, or launch docs | No | None |
| `frontend/src/app/page.tsx` | modified | Group 1: Public Website / Marketing | Public website, Coming Soon, i18n, or launch docs | No | None |
| `frontend/src/components/layout/PublicShell.tsx` | modified | Group 1: Public Website / Marketing | Public website, Coming Soon, i18n, or launch docs | No | None |
| `frontend/src/i18n/messages.ts` | modified | Group 1: Public Website / Marketing | Public website, Coming Soon, i18n, or launch docs | No | None |
| `frontend/src/__tests__/coming-soon.test.tsx` | untracked | Group 1: Public Website / Marketing | Public website, Coming Soon, i18n, or launch docs | No | None |
| `frontend/src/app/(public)/about/` | untracked | Group 1: Public Website / Marketing | Public website, Coming Soon, i18n, or launch docs | No | None |
| `frontend/src/app/(public)/bn/` | untracked | Group 1: Public Website / Marketing | Public website, Coming Soon, i18n, or launch docs | No | None |
| `frontend/src/app/(public)/contact/` | untracked | Group 1: Public Website / Marketing | Public website, Coming Soon, i18n, or launch docs | No | None |
| `frontend/src/app/(public)/en/` | untracked | Group 1: Public Website / Marketing | Public website, Coming Soon, i18n, or launch docs | No | None |
| `frontend/src/app/(public)/preview/` | untracked | Group 1: Public Website / Marketing | Public website, Coming Soon, i18n, or launch docs | No | None |
| `frontend/src/app/(public)/products/` | untracked | Group 1: Public Website / Marketing | Public website, Coming Soon, i18n, or launch docs | No | None |
| `frontend/src/components/public/` | untracked | Group 1: Public Website / Marketing | Public website, Coming Soon, i18n, or launch docs | No | None |
| `planning/market-launch/` | untracked | Group 1: Public Website / Marketing | Public website, Coming Soon, i18n, or launch docs | No | None |

## Group 2: Inqilab Inventory M2 (11 files)

| Path | Git Status | Proposed Group | Reason | Secrets/Sensitive | Overlap / Frozen Baseline |
|---|---|---|---|---|---|
| `bff/erasyntech_bff/asset_reports.py` | untracked | Group 2: Inqilab Inventory M2 | Accepted M2-1.1–M2-2.0 workspace/API | No | **Frozen M2 baseline** |
| `bff/erasyntech_bff/asset_storage.py` | untracked | Group 2: Inqilab Inventory M2 | Accepted M2-1.1–M2-2.0 workspace/API | No | **Frozen M2 baseline** |
| `bff/tests/test_auth_me_and_inqilab_access.py` | untracked | Group 2: Inqilab Inventory M2 | Accepted M2-1.1–M2-2.0 workspace/API | No | **Frozen M2 baseline** |
| `bff/tests/test_m2_1_2_physical_assets.py` | untracked | Group 2: Inqilab Inventory M2 | Accepted M2-1.1–M2-2.0 workspace/API | No | **Frozen M2 baseline** |
| `bff/tests/test_m2_1_3_asset_assignments.py` | untracked | Group 2: Inqilab Inventory M2 | Accepted M2-1.1–M2-2.0 workspace/API | No | **Frozen M2 baseline** |
| `bff/tests/test_m2_1_4_asset_maintenance.py` | untracked | Group 2: Inqilab Inventory M2 | Accepted M2-1.1–M2-2.0 workspace/API | No | **Frozen M2 baseline** |
| `bff/tests/test_m2_1_5_asset_reports.py` | untracked | Group 2: Inqilab Inventory M2 | Accepted M2-1.1–M2-2.0 workspace/API | No | **Frozen M2 baseline** |
| `bff/tests/test_m2_1_6_asset_attachments.py` | untracked | Group 2: Inqilab Inventory M2 | Accepted M2-1.1–M2-2.0 workspace/API | No | **Frozen M2 baseline** |
| `bff/tests/test_m2_1_consumable_inventory.py` | untracked | Group 2: Inqilab Inventory M2 | Accepted M2-1.1–M2-2.0 workspace/API | No | **Frozen M2 baseline** |
| `frontend/src/__tests__/inqilab-workspace.test.tsx` | untracked | Group 2: Inqilab Inventory M2 | Accepted M2-1.1–M2-2.0 workspace/API | No | **Frozen M2 baseline** |
| `frontend/src/components/inqilab/` | untracked | Group 2: Inqilab Inventory M2 | Accepted M2-1.1–M2-2.0 workspace/API | No | **Frozen M2 baseline** |

## Group 3: Erasyntech CMS M1 (13 files)

| Path | Git Status | Proposed Group | Reason | Secrets/Sensitive | Overlap / Frozen Baseline |
|---|---|---|---|---|---|
| `bff/erasyntech_bff/cms_routes.py` | untracked | Group 3: Erasyntech CMS M1 | CMS repository, BFF routes, admin UI, or tests | No | None |
| `bff/tests/test_cms_m1.py` | untracked | Group 3: Erasyntech CMS M1 | CMS repository, BFF routes, admin UI, or tests | No | None |
| `bff/tests/test_cms_runtime_wiring.py` | untracked | Group 3: Erasyntech CMS M1 | CMS repository, BFF routes, admin UI, or tests | No | None |
| `frontend/src/__tests__/cms-m1.test.tsx` | untracked | Group 3: Erasyntech CMS M1 | CMS repository, BFF routes, admin UI, or tests | No | None |
| `frontend/src/__tests__/cms-preview-ui.test.tsx` | untracked | Group 3: Erasyntech CMS M1 | CMS repository, BFF routes, admin UI, or tests | No | None |
| `frontend/src/app/(admin)/admin/cms/` | untracked | Group 3: Erasyntech CMS M1 | CMS repository, BFF routes, admin UI, or tests | No | None |
| `frontend/src/components/cms/` | untracked | Group 3: Erasyntech CMS M1 | CMS repository, BFF routes, admin UI, or tests | No | None |
| `frontend/src/lib/cms-preview.ts` | untracked | Group 3: Erasyntech CMS M1 | CMS repository, BFF routes, admin UI, or tests | No | None |
| `platform/erasyntech_control/cms.py` | untracked | Group 3: Erasyntech CMS M1 | CMS repository, BFF routes, admin UI, or tests | No | None |
| `platform/erasyntech_control/cms_repository.py` | untracked | Group 3: Erasyntech CMS M1 | CMS repository, BFF routes, admin UI, or tests | No | None |
| `platform/erasyntech_control/cms_sql/` | untracked | Group 3: Erasyntech CMS M1 | CMS repository, BFF routes, admin UI, or tests | No | None |
| `platform/tests/test_cms_media_security.py` | untracked | Group 3: Erasyntech CMS M1 | CMS repository, BFF routes, admin UI, or tests | No | None |
| `platform/tests/test_cms_persistence.py` | untracked | Group 3: Erasyntech CMS M1 | CMS repository, BFF routes, admin UI, or tests | No | None |

## Group 4: ERP Core / Phase 7 Docs (78 files)

| Path | Git Status | Proposed Group | Reason | Secrets/Sensitive | Overlap / Frozen Baseline |
|---|---|---|---|---|---|
| `AGENTS.md` | untracked | Group 4: ERP Core / Phase 7 Docs | Governance, architecture, or Phase 7 documentation | No | None |
| `AUDIT-FINDINGS-TERMINAL2.md` | untracked | Group 4: ERP Core / Phase 7 Docs | Governance, architecture, or Phase 7 documentation | No | None |
| `AUDIT-FINDINGS.txt` | untracked | Group 4: ERP Core / Phase 7 Docs | Governance, architecture, or Phase 7 documentation | No | None |
| `AUDIT-TERMINAL3-PHASE7-REMEDIATION.md` | untracked | Group 4: ERP Core / Phase 7 Docs | Governance, architecture, or Phase 7 documentation | No | None |
| `AUTH-1-PROPOSED-FILE-SCOPE-AND-GIT-EXECUTION-PLAN.md` | untracked | Group 4: ERP Core / Phase 7 Docs | Governance, architecture, or Phase 7 documentation | No | None |
| `CLAUDE.md` | untracked | Group 4: ERP Core / Phase 7 Docs | Governance, architecture, or Phase 7 documentation | No | None |
| `CONSOLIDATED-PHASE7-REMEDIATION-REPORT.md` | untracked | Group 4: ERP Core / Phase 7 Docs | Governance, architecture, or Phase 7 documentation | No | None |
| `FINAL-COMPLETION-REPORT.txt` | untracked | Group 4: ERP Core / Phase 7 Docs | Governance, architecture, or Phase 7 documentation | No | None |
| `FINAL-SUMMARY.md` | untracked | Group 4: ERP Core / Phase 7 Docs | Governance, architecture, or Phase 7 documentation | No | None |
| `FINAL-TASK2.8-STATUS.txt` | untracked | Group 4: ERP Core / Phase 7 Docs | Governance, architecture, or Phase 7 documentation | No | None |
| `PHASE_4_TASK42_MANUFACTURING_33SOURCE_INVENTORY.md` | untracked | Group 4: ERP Core / Phase 7 Docs | Governance, architecture, or Phase 7 documentation | No | None |
| `PHASE_4_TASK42_MANUFACTURING_AUDIT_FINAL.md` | untracked | Group 4: ERP Core / Phase 7 Docs | Governance, architecture, or Phase 7 documentation | No | None |
| `PHASE_4_TASK42_MANUFACTURING_AUDIT_REPORT.md` | untracked | Group 4: ERP Core / Phase 7 Docs | Governance, architecture, or Phase 7 documentation | No | None |
| `PHASE_4_TASK42_MANUFACTURING_AUDIT_SCOPE.md` | untracked | Group 4: ERP Core / Phase 7 Docs | Governance, architecture, or Phase 7 documentation | No | None |
| `PHASE_4_TASK42_NGO_AUDIT_REPORT.md` | untracked | Group 4: ERP Core / Phase 7 Docs | Governance, architecture, or Phase 7 documentation | No | None |
| `PHASE_4_TASK42_NGO_CORRECTION_REPORT.md` | untracked | Group 4: ERP Core / Phase 7 Docs | Governance, architecture, or Phase 7 documentation | No | None |
| `PHASE_4_TASK42_SERVICES_AUDIT_REPORT.md` | untracked | Group 4: ERP Core / Phase 7 Docs | Governance, architecture, or Phase 7 documentation | No | None |
| `TERMINAL3-SUMMARY.md` | untracked | Group 4: ERP Core / Phase 7 Docs | Governance, architecture, or Phase 7 documentation | No | None |
| `WORKSTREAM-A-DATABASE-PROVISIONING.md` | untracked | Group 4: ERP Core / Phase 7 Docs | Governance, architecture, or Phase 7 documentation | No | None |
| `WORKSTREAM-B-CI-COORDINATION-AND-SECRET-MANAGEMENT.md` | untracked | Group 4: ERP Core / Phase 7 Docs | Governance, architecture, or Phase 7 documentation | No | None |
| `WORKSTREAM-C-TRYTON-PYTHON-RUNTIME-COMPATIBILITY.md` | untracked | Group 4: ERP Core / Phase 7 Docs | Governance, architecture, or Phase 7 documentation | No | None |
| `WORKSTREAM-D-BACKUP-PITR-AND-DISASTER-RECOVERY.md` | untracked | Group 4: ERP Core / Phase 7 Docs | Governance, architecture, or Phase 7 documentation | No | None |
| `WORKSTREAM-E-SECURITY-AND-COMPLIANCE.md` | untracked | Group 4: ERP Core / Phase 7 Docs | Governance, architecture, or Phase 7 documentation | No | None |
| `WORKSTREAM-F-TIMEZONE-AND-LOCALIZATION.md` | untracked | Group 4: ERP Core / Phase 7 Docs | Governance, architecture, or Phase 7 documentation | No | None |
| `completion-report-phase2-task2.10.txt` | untracked | Group 4: ERP Core / Phase 7 Docs | Governance, architecture, or Phase 7 documentation | No | None |
| `completion-report-phase2-task2.11.txt` | untracked | Group 4: ERP Core / Phase 7 Docs | Governance, architecture, or Phase 7 documentation | No | None |
| `completion-report-phase2-task2.7.1.txt` | untracked | Group 4: ERP Core / Phase 7 Docs | Governance, architecture, or Phase 7 documentation | No | None |
| `completion-report-phase2-task2.7.2.txt` | untracked | Group 4: ERP Core / Phase 7 Docs | Governance, architecture, or Phase 7 documentation | No | None |
| `completion-report-phase2-task2.8.txt` | untracked | Group 4: ERP Core / Phase 7 Docs | Governance, architecture, or Phase 7 documentation | No | None |
| `planning/archive/` | untracked | Group 4: ERP Core / Phase 7 Docs | Governance, architecture, or Phase 7 documentation | No | None |
| `planning/database-design/` | untracked | Group 4: ERP Core / Phase 7 Docs | Governance, architecture, or Phase 7 documentation | No | None |
| `planning/implementation/` | untracked | Group 4: ERP Core / Phase 7 Docs | Governance, architecture, or Phase 7 documentation | No | None |
| `planning/module-planning/ACTIVATION-DEPENDENCY-GRAPH.md` | untracked | Group 4: ERP Core / Phase 7 Docs | Governance, architecture, or Phase 7 documentation | No | None |
| `planning/module-planning/ACTIVATION-LIFECYCLE-STATE-MACHINE.md` | untracked | Group 4: ERP Core / Phase 7 Docs | Governance, architecture, or Phase 7 documentation | No | None |
| `planning/module-planning/AUDIT_REPORT_CONTINUATION.md` | untracked | Group 4: ERP Core / Phase 7 Docs | Governance, architecture, or Phase 7 documentation | No | None |
| `planning/module-planning/CENTRAL-CONTROL-DB-ENTITLEMENT-SCHEMA.md` | untracked | Group 4: ERP Core / Phase 7 Docs | Governance, architecture, or Phase 7 documentation | No | None |
| `planning/module-planning/ENTITLEMENT-MATRIX.md` | untracked | Group 4: ERP Core / Phase 7 Docs | Governance, architecture, or Phase 7 documentation | No | None |
| `planning/module-planning/EVIDENCE-STANDARDS.md` | untracked | Group 4: ERP Core / Phase 7 Docs | Governance, architecture, or Phase 7 documentation | No | None |
| `planning/module-planning/EVIDENCE-TRACEABILITY-MATRIX.md` | untracked | Group 4: ERP Core / Phase 7 Docs | Governance, architecture, or Phase 7 documentation | No | None |
| `planning/module-planning/INDEPENDENT-AUDIT-REPORT.md` | untracked | Group 4: ERP Core / Phase 7 Docs | Governance, architecture, or Phase 7 documentation | No | None |
| `planning/module-planning/INDUSTRY-PACKAGE-DEFINITIONS.md` | untracked | Group 4: ERP Core / Phase 7 Docs | Governance, architecture, or Phase 7 documentation | No | None |
| `planning/module-planning/INDUSTRY-SPECIFIC-MODULE-PLANNING.md` | untracked | Group 4: ERP Core / Phase 7 Docs | Governance, architecture, or Phase 7 documentation | No | None |
| `planning/module-planning/MODULE-ACTIVATION-RULES.md` | untracked | Group 4: ERP Core / Phase 7 Docs | Governance, architecture, or Phase 7 documentation | No | None |
| `planning/module-planning/MODULE-DEPENDENCY-MATRIX.md` | untracked | Group 4: ERP Core / Phase 7 Docs | Governance, architecture, or Phase 7 documentation | No | None |
| `planning/module-planning/PHASE-4-NEXT-TASK.REPORT.md` | untracked | Group 4: ERP Core / Phase 7 Docs | Governance, architecture, or Phase 7 documentation | No | None |
| `planning/module-planning/PROJECT-OWNER-DECISION-BRIEFING-FINAL-VERIFICATION.md` | untracked | Group 4: ERP Core / Phase 7 Docs | Governance, architecture, or Phase 7 documentation | No | None |
| `planning/module-planning/PROJECT-OWNER-DECISION-BRIEFING-FINAL.md` | untracked | Group 4: ERP Core / Phase 7 Docs | Governance, architecture, or Phase 7 documentation | No | None |
| `planning/module-planning/PROJECT-OWNER-DECISION-PACKAGE-REVISION-REPORT.md` | untracked | Group 4: ERP Core / Phase 7 Docs | Governance, architecture, or Phase 7 documentation | No | None |
| `planning/module-planning/PROJECT-OWNER-DECISION-PACKAGE.md` | untracked | Group 4: ERP Core / Phase 7 Docs | Governance, architecture, or Phase 7 documentation | No | None |
| `planning/module-planning/RESEARCH-SCOPE-DEFINITION.md` | untracked | Group 4: ERP Core / Phase 7 Docs | Governance, architecture, or Phase 7 documentation | No | None |
| `planning/module-planning/TASK-4.3-CLOSURE-RECORD.md` | untracked | Group 4: ERP Core / Phase 7 Docs | Governance, architecture, or Phase 7 documentation | No | None |
| `planning/module-planning/TASK-4.4-STEP1-INVESTIGATION-REPORT.md` | untracked | Group 4: ERP Core / Phase 7 Docs | Governance, architecture, or Phase 7 documentation | No | None |
| `planning/module-planning/TASK-4.4-STEP1-RECONCILIATION-REPORT.md` | untracked | Group 4: ERP Core / Phase 7 Docs | Governance, architecture, or Phase 7 documentation | No | None |
| `planning/module-planning/TASK-4.4-STEP3-SPECIFICATION-PROPOSAL.md` | untracked | Group 4: ERP Core / Phase 7 Docs | Governance, architecture, or Phase 7 documentation | No | None |
| `planning/module-planning/VALIDATION-CATALOGUE.md` | untracked | Group 4: ERP Core / Phase 7 Docs | Governance, architecture, or Phase 7 documentation | No | None |
| `planning/module-planning/apply_corrections.py` | untracked | Group 4: ERP Core / Phase 7 Docs | Governance, architecture, or Phase 7 documentation | No | None |
| `planning/module-planning/apply_corrections2.py` | untracked | Group 4: ERP Core / Phase 7 Docs | Governance, architecture, or Phase 7 documentation | No | None |
| `planning/module-planning/apply_corrections3.py` | untracked | Group 4: ERP Core / Phase 7 Docs | Governance, architecture, or Phase 7 documentation | No | None |
| `planning/module-planning/audit_corrections.py` | untracked | Group 4: ERP Core / Phase 7 Docs | Governance, architecture, or Phase 7 documentation | No | None |
| `planning/module-planning/debug_content.txt` | untracked | Group 4: ERP Core / Phase 7 Docs | Governance, architecture, or Phase 7 documentation | No | None |
| `planning/module-planning/dedup_section.txt` | untracked | Group 4: ERP Core / Phase 7 Docs | Governance, architecture, or Phase 7 documentation | No | None |
| `planning/module-planning/edu_table.txt` | untracked | Group 4: ERP Core / Phase 7 Docs | Governance, architecture, or Phase 7 documentation | No | None |
| `planning/module-planning/final_corrections.py` | untracked | Group 4: ERP Core / Phase 7 Docs | Governance, architecture, or Phase 7 documentation | No | None |
| `planning/module-planning/fix_compat.py` | untracked | Group 4: ERP Core / Phase 7 Docs | Governance, architecture, or Phase 7 documentation | No | None |
| `planning/module-planning/gen_table.txt` | untracked | Group 4: ERP Core / Phase 7 Docs | Governance, architecture, or Phase 7 documentation | No | None |
| `planning/module-planning/hea_table.txt` | untracked | Group 4: ERP Core / Phase 7 Docs | Governance, architecture, or Phase 7 documentation | No | None |
| `planning/module-planning/manu_table.txt` | untracked | Group 4: ERP Core / Phase 7 Docs | Governance, architecture, or Phase 7 documentation | No | None |
| `planning/module-planning/mod_class.txt` | untracked | Group 4: ERP Core / Phase 7 Docs | Governance, architecture, or Phase 7 documentation | No | None |
| `planning/module-planning/ngo_table.txt` | untracked | Group 4: ERP Core / Phase 7 Docs | Governance, architecture, or Phase 7 documentation | No | None |
| `planning/module-planning/ret_table.txt` | untracked | Group 4: ERP Core / Phase 7 Docs | Governance, architecture, or Phase 7 documentation | No | None |
| `planning/module-planning/section83.txt` | untracked | Group 4: ERP Core / Phase 7 Docs | Governance, architecture, or Phase 7 documentation | No | None |
| `planning/module-planning/ser_table.txt` | untracked | Group 4: ERP Core / Phase 7 Docs | Governance, architecture, or Phase 7 documentation | No | None |
| `planning/module-planning/val_section.txt` | untracked | Group 4: ERP Core / Phase 7 Docs | Governance, architecture, or Phase 7 documentation | No | None |
| `planning/requirements/` | untracked | Group 4: ERP Core / Phase 7 Docs | Governance, architecture, or Phase 7 documentation | No | None |
| `planning/vision/` | untracked | Group 4: ERP Core / Phase 7 Docs | Governance, architecture, or Phase 7 documentation | No | None |
| `research/architecture/` | untracked | Group 4: ERP Core / Phase 7 Docs | Governance, architecture, or Phase 7 documentation | No | None |
| `research/graphify/` | untracked | Group 4: ERP Core / Phase 7 Docs | Governance, architecture, or Phase 7 documentation | No | None |
| `research/industry-research/` | untracked | Group 4: ERP Core / Phase 7 Docs | Governance, architecture, or Phase 7 documentation | No | None |

## Needs Project Owner Review (28 files)

| Path | Git Status | Proposed Group | Reason | Secrets/Sensitive | Overlap / Frozen Baseline |
|---|---|---|---|---|---|
| `bff/.env.example` | modified | Needs PO Review | Shared BFF/Frontend/Infra/Config outside 4 clean groups | Check (ff/.env.example template) | May overlap Phase 7 / BFF |
| `bff/erasyntech_bff/app.py` | modified | Needs PO Review | Shared BFF/Frontend/Infra/Config outside 4 clean groups | Check (ff/.env.example template) | May overlap Phase 7 / BFF |
| `bff/erasyntech_bff/security.py` | modified | Needs PO Review | Shared BFF/Frontend/Infra/Config outside 4 clean groups | Check (ff/.env.example template) | May overlap Phase 7 / BFF |
| `bff/erasyntech_bff/tryton_adapter.py` | modified | Needs PO Review | Shared BFF/Frontend/Infra/Config outside 4 clean groups | Check (ff/.env.example template) | May overlap Phase 7 / BFF |
| `deploy/staging/postgresql-pitr.conf` | modified | Needs PO Review | Shared BFF/Frontend/Infra/Config outside 4 clean groups | Check (ff/.env.example template) | May overlap Phase 7 / BFF |
| `deploy/staging/run_pitr_drill.sh` | modified | Needs PO Review | Shared BFF/Frontend/Infra/Config outside 4 clean groups | Check (ff/.env.example template) | May overlap Phase 7 / BFF |
| `frontend/next.config.ts` | modified | Needs PO Review | Shared BFF/Frontend/Infra/Config outside 4 clean groups | Check (ff/.env.example template) | May overlap Phase 7 / BFF |
| `frontend/package.json` | modified | Needs PO Review | Shared BFF/Frontend/Infra/Config outside 4 clean groups | Check (ff/.env.example template) | May overlap Phase 7 / BFF |
| `frontend/src/app/globals.css` | modified | Needs PO Review | Shared BFF/Frontend/Infra/Config outside 4 clean groups | Check (ff/.env.example template) | May overlap Phase 7 / BFF |
| `frontend/src/components/layout/Topbar.tsx` | modified | Needs PO Review | Shared BFF/Frontend/Infra/Config outside 4 clean groups | Check (ff/.env.example template) | May overlap Phase 7 / BFF |
| `frontend/src/lib/bff-client.ts` | modified | Needs PO Review | Shared BFF/Frontend/Infra/Config outside 4 clean groups | Check (ff/.env.example template) | May overlap Phase 7 / BFF |
| `frontend/src/proxy.ts` | modified | Needs PO Review | Shared BFF/Frontend/Infra/Config outside 4 clean groups | Check (ff/.env.example template) | May overlap Phase 7 / BFF |
| `platform/tests/test_disaster_recovery.py` | modified | Needs PO Review | Shared BFF/Frontend/Infra/Config outside 4 clean groups | Check (ff/.env.example template) | May overlap Phase 7 / BFF |
| `scripts/oq017_pitr_drill.py` | modified | Needs PO Review | Shared BFF/Frontend/Infra/Config outside 4 clean groups | Check (ff/.env.example template) | May overlap Phase 7 / BFF |
| `tryton_integration/trytond.conf.template` | modified | Needs PO Review | Shared BFF/Frontend/Infra/Config outside 4 clean groups | Check (ff/.env.example template) | May overlap Phase 7 / BFF |
| `bff/erasyntech_bff/media_scanner.py` | untracked | Needs PO Review | Shared BFF/Frontend/Infra/Config outside 4 clean groups | Check (ff/.env.example template) | May overlap Phase 7 / BFF |
| `bff/erasyntech_bff/platform_permissions.py` | untracked | Needs PO Review | Shared BFF/Frontend/Infra/Config outside 4 clean groups | Check (ff/.env.example template) | May overlap Phase 7 / BFF |
| `bff/erasyntech_bff/wsl_local_runner.py` | untracked | Needs PO Review | Shared BFF/Frontend/Infra/Config outside 4 clean groups | Check (ff/.env.example template) | May overlap Phase 7 / BFF |
| `bff/tests/test_media_scanner.py` | untracked | Needs PO Review | Shared BFF/Frontend/Infra/Config outside 4 clean groups | Check (ff/.env.example template) | May overlap Phase 7 / BFF |
| `frontend/out-backup-20261214-204506/` | untracked | Needs PO Review | Shared BFF/Frontend/Infra/Config outside 4 clean groups | Check (ff/.env.example template) | May overlap Phase 7 / BFF |
| `frontend/out-backup-20261214-211000/` | untracked | Needs PO Review | Shared BFF/Frontend/Infra/Config outside 4 clean groups | Check (ff/.env.example template) | May overlap Phase 7 / BFF |
| `frontend/scripts/` | untracked | Needs PO Review | Shared BFF/Frontend/Infra/Config outside 4 clean groups | Check (ff/.env.example template) | May overlap Phase 7 / BFF |
| `frontend/src/__tests__/next-config-dev-origins.test.ts` | untracked | Needs PO Review | Shared BFF/Frontend/Infra/Config outside 4 clean groups | Check (ff/.env.example template) | May overlap Phase 7 / BFF |
| `frontend/src/app/(app)/workspace/` | untracked | Needs PO Review | Shared BFF/Frontend/Infra/Config outside 4 clean groups | Check (ff/.env.example template) | May overlap Phase 7 / BFF |
| `frontend/src/app/api/` | untracked | Needs PO Review | Shared BFF/Frontend/Infra/Config outside 4 clean groups | Check (ff/.env.example template) | May overlap Phase 7 / BFF |
| `scripts/AUDIT-RESULTS.md` | untracked | Needs PO Review | Shared BFF/Frontend/Infra/Config outside 4 clean groups | Check (ff/.env.example template) | May overlap Phase 7 / BFF |
| `scripts/validation-report.txt` | untracked | Needs PO Review | Shared BFF/Frontend/Infra/Config outside 4 clean groups | Check (ff/.env.example template) | May overlap Phase 7 / BFF |
| `tryton-modules/` | untracked | Needs PO Review | Shared BFF/Frontend/Infra/Config outside 4 clean groups | Check (ff/.env.example template) | May overlap Phase 7 / BFF |

## Excluded — Must Not Be Committed (61 entries)

| Path | Git Status | Proposed Group | Reason | Secrets/Sensitive | Overlap / Frozen Baseline |
|---|---|---|---|---|---|
| `.wrangler/` | untracked | Excluded | Generated/scratch or local tooling state | Yes (local state/scratch) | None |
| `conf.txt` | untracked | Excluded | Generated/scratch or local tooling state | Yes (local state/scratch) | None |
| `conf_totals.txt` | untracked | Excluded | Generated/scratch or local tooling state | Yes (local state/scratch) | None |
| `edu_conf.txt` | untracked | Excluded | Generated/scratch or local tooling state | Yes (local state/scratch) | None |
| `exec.txt` | untracked | Excluded | Generated/scratch or local tooling state | Yes (local state/scratch) | None |
| `exec_full.txt` | untracked | Excluded | Generated/scratch or local tooling state | Yes (local state/scratch) | None |
| `hea_conf.txt` | untracked | Excluded | Generated/scratch or local tooling state | Yes (local state/scratch) | None |
| `industry_tables.txt` | untracked | Excluded | Generated/scratch or local tooling state | Yes (local state/scratch) | None |
| `mfg_head.txt` | untracked | Excluded | Generated/scratch or local tooling state | Yes (local state/scratch) | None |
| `mod_class_table.txt` | untracked | Excluded | Generated/scratch or local tooling state | Yes (local state/scratch) | None |
| `mod_detail.txt` | untracked | Excluded | Generated/scratch or local tooling state | Yes (local state/scratch) | None |
| `mod_details.txt` | untracked | Excluded | Generated/scratch or local tooling state | Yes (local state/scratch) | None |
| `mod_table.txt` | untracked | Excluded | Generated/scratch or local tooling state | Yes (local state/scratch) | None |
| `ngo_conf.txt` | untracked | Excluded | Generated/scratch or local tooling state | Yes (local state/scratch) | None |
| `phases_task42_cu1415_verification.txt` | untracked | Excluded | Generated/scratch or local tooling state | Yes (local state/scratch) | None |
| `phases_task42_ngo_audit.txt` | untracked | Excluded | Generated/scratch or local tooling state | Yes (local state/scratch) | None |
| `phases_task42_retail_audit.txt` | untracked | Excluded | Generated/scratch or local tooling state | Yes (local state/scratch) | None |
| `phases_task42_retail_verification.txt` | untracked | Excluded | Generated/scratch or local tooling state | Yes (local state/scratch) | None |
| `python_investigate.py` | untracked | Excluded | Generated/scratch or local tooling state | Yes (local state/scratch) | None |
| `ret_conf.txt` | untracked | Excluded | Generated/scratch or local tooling state | Yes (local state/scratch) | None |
| `sec72.txt` | untracked | Excluded | Generated/scratch or local tooling state | Yes (local state/scratch) | None |
| `sec73.txt` | untracked | Excluded | Generated/scratch or local tooling state | Yes (local state/scratch) | None |
| `sec81.txt` | untracked | Excluded | Generated/scratch or local tooling state | Yes (local state/scratch) | None |
| `sec83.txt` | untracked | Excluded | Generated/scratch or local tooling state | Yes (local state/scratch) | None |
| `sec83_final.txt` | untracked | Excluded | Generated/scratch or local tooling state | Yes (local state/scratch) | None |
| `sec83_full.txt` | untracked | Excluded | Generated/scratch or local tooling state | Yes (local state/scratch) | None |
| `section9.txt` | untracked | Excluded | Generated/scratch or local tooling state | Yes (local state/scratch) | None |
| `task41_modules.txt` | untracked | Excluded | Generated/scratch or local tooling state | Yes (local state/scratch) | None |
| `task41_summary.txt` | untracked | Excluded | Generated/scratch or local tooling state | Yes (local state/scratch) | None |
| `temp_common.txt` | untracked | Excluded | Generated/scratch or local tooling state | Yes (local state/scratch) | None |
| `temp_common2.txt` | untracked | Excluded | Generated/scratch or local tooling state | Yes (local state/scratch) | None |
| `temp_common3.txt` | untracked | Excluded | Generated/scratch or local tooling state | Yes (local state/scratch) | None |
| `temp_common4.txt` | untracked | Excluded | Generated/scratch or local tooling state | Yes (local state/scratch) | None |
| `temp_common5.txt` | untracked | Excluded | Generated/scratch or local tooling state | Yes (local state/scratch) | None |
| `temp_common6.txt` | untracked | Excluded | Generated/scratch or local tooling state | Yes (local state/scratch) | None |
| `temp_gap.txt` | untracked | Excluded | Generated/scratch or local tooling state | Yes (local state/scratch) | None |
| `temp_gap2.txt` | untracked | Excluded | Generated/scratch or local tooling state | Yes (local state/scratch) | None |
| `temp_gap3.txt` | untracked | Excluded | Generated/scratch or local tooling state | Yes (local state/scratch) | None |
| `temp_gap4.txt` | untracked | Excluded | Generated/scratch or local tooling state | Yes (local state/scratch) | None |
| `temp_industry.txt` | untracked | Excluded | Generated/scratch or local tooling state | Yes (local state/scratch) | None |
| `temp_industry10.txt` | untracked | Excluded | Generated/scratch or local tooling state | Yes (local state/scratch) | None |
| `temp_industry11.txt` | untracked | Excluded | Generated/scratch or local tooling state | Yes (local state/scratch) | None |
| `temp_industry12.txt` | untracked | Excluded | Generated/scratch or local tooling state | Yes (local state/scratch) | None |
| `temp_industry2.txt` | untracked | Excluded | Generated/scratch or local tooling state | Yes (local state/scratch) | None |
| `temp_industry3.txt` | untracked | Excluded | Generated/scratch or local tooling state | Yes (local state/scratch) | None |
| `temp_industry4.txt` | untracked | Excluded | Generated/scratch or local tooling state | Yes (local state/scratch) | None |
| `temp_industry5.txt` | untracked | Excluded | Generated/scratch or local tooling state | Yes (local state/scratch) | None |
| `temp_industry6.txt` | untracked | Excluded | Generated/scratch or local tooling state | Yes (local state/scratch) | None |
| `temp_industry7.txt` | untracked | Excluded | Generated/scratch or local tooling state | Yes (local state/scratch) | None |
| `temp_industry8.txt` | untracked | Excluded | Generated/scratch or local tooling state | Yes (local state/scratch) | None |
| `temp_industry9.txt` | untracked | Excluded | Generated/scratch or local tooling state | Yes (local state/scratch) | None |
| `temp_industry_83.txt` | untracked | Excluded | Generated/scratch or local tooling state | Yes (local state/scratch) | None |
| `temp_matrix.txt` | untracked | Excluded | Generated/scratch or local tooling state | Yes (local state/scratch) | None |
| `temp_oq.txt` | untracked | Excluded | Generated/scratch or local tooling state | Yes (local state/scratch) | None |
| `temp_tryton.txt` | untracked | Excluded | Generated/scratch or local tooling state | Yes (local state/scratch) | None |
| `temp_tryton2.txt` | untracked | Excluded | Generated/scratch or local tooling state | Yes (local state/scratch) | None |
| `temp_tryton3.txt` | untracked | Excluded | Generated/scratch or local tooling state | Yes (local state/scratch) | None |
| `temp_tryton_depends.txt` | untracked | Excluded | Generated/scratch or local tooling state | Yes (local state/scratch) | None |
| `temp_tryton_module.txt` | untracked | Excluded | Generated/scratch or local tooling state | Yes (local state/scratch) | None |
| `temp_tryton_s5.txt` | untracked | Excluded | Generated/scratch or local tooling state | Yes (local state/scratch) | None |
| `verify_proposal.py` | untracked | Excluded | Generated/scratch or local tooling state | Yes (local state/scratch) | None |


