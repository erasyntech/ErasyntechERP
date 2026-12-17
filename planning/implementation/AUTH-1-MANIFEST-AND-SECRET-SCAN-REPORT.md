# AUTH-1 — Exact Manifest & Secret-Scan Report (Groups A+B+C)

**Date:** 2026-12-11
**Total Manifest Files:** 164 (Group A: 136, Group B: 21, Group C: 7)
**Blockers / Real Secrets Found:** 0

| File path | Group | Git status | Secret-scan result | Inclusion decision |
|---|---|---|---|---|
| `.gitignore` | B | Modified tracked | CLEAN | INCLUDE |
| `platform/README.md` | A | Modified tracked | CLEAN | INCLUDE |
| `platform/erasyntech_control/__init__.py` | A | Modified tracked | CLEAN | INCLUDE |
| `platform/erasyntech_control/entitlements.py` | A | Modified tracked | CLEAN | INCLUDE |
| `platform/erasyntech_control/errors.py` | A | Modified tracked | CLEAN | INCLUDE |
| `platform/erasyntech_control/repositories.py` | A | Modified tracked | CLEAN | INCLUDE |
| `platform/erasyntech_control/resolution.py` | A | Modified tracked | CLEAN | INCLUDE |
| `platform/erasyntech_control/validation.py` | A | Modified tracked | CLEAN | INCLUDE |
| `platform/pyproject.toml` | C | Modified tracked | CLEAN | INCLUDE |
| `platform/tests/conftest.py` | A | Modified tracked | CLEAN | INCLUDE |
| `platform/tests/test_entitlements.py` | A | Modified tracked | CLEAN | INCLUDE |
| `platform/tests/test_lifecycle.py` | A | Modified tracked | CLEAN | INCLUDE |
| `platform/tests/test_migration_003.py` | A | Modified tracked | CLEAN | INCLUDE |
| `platform/tests/test_migrations.py` | A | Modified tracked | CLEAN | INCLUDE |
| `platform/tests/test_resolution.py` | A | Modified tracked | CLEAN | INCLUDE |
| `.github/workflows/ci.yml` | B | Untracked | CLEAN | INCLUDE |
| `bff/.env.example` | B | Untracked | CLEAN | INCLUDE |
| `bff/README.md` | A | Untracked | CLEAN | INCLUDE |
| `bff/erasyntech_bff/__init__.py` | A | Untracked | CLEAN | INCLUDE |
| `bff/erasyntech_bff/app.py` | A | Untracked | CLEAN | INCLUDE |
| `bff/erasyntech_bff/control_plane_backend.py` | A | Untracked | CLEAN | INCLUDE |
| `bff/erasyntech_bff/mfa.py` | A | Untracked | CLEAN | INCLUDE |
| `bff/erasyntech_bff/security.py` | A | Untracked | CLEAN | INCLUDE |
| `bff/erasyntech_bff/tryton_adapter.py` | A | Untracked | CLEAN | INCLUDE |
| `bff/pyproject.toml` | C | Untracked | CLEAN | INCLUDE |
| `bff/tests/test_bff_security_and_tryton.py` | A | Untracked | CLEAN | INCLUDE |
| `bff/tests/test_oq013_totp_mfa.py` | A | Untracked | CLEAN | INCLUDE |
| `bff/tests/test_phase6_multitenant_platform.py` | A | Untracked | CLEAN | INCLUDE |
| `bff/tests/test_phase7_closure_security.py` | A | Untracked | CLEAN | INCLUDE |
| `bff/tests/test_phase7_security_and_reliability.py` | A | Untracked | CLEAN | INCLUDE |
| `bff/tests/test_tb06_multiworker_shared_state.py` | A | Untracked | CLEAN | INCLUDE |
| `decisions/architecture-decisions/ADR-001-customer-onboarding-model.md` | B | Untracked | CLEAN | INCLUDE |
| `decisions/architecture-decisions/ADR-002-database-per-customer.md` | B | Untracked | CLEAN | INCLUDE |
| `decisions/architecture-decisions/ADR-003-application-server-architecture.md` | B | Untracked | CLEAN | INCLUDE |
| `decisions/architecture-decisions/README.md` | B | Untracked | CLEAN | INCLUDE |
| `deploy/aws/iam-secretsmanager-policy-template.json` | B | Untracked | CLEAN | INCLUDE |
| `deploy/aws/validate_secretsmanager_nonprod.py` | B | Untracked | CLEAN | INCLUDE |
| `deploy/staging/pgbouncer.ini` | B | Untracked | CLEAN | INCLUDE |
| `deploy/staging/postgresql-pitr.conf` | B | Untracked | CLEAN | INCLUDE |
| `deploy/staging/run_pitr_drill.sh` | B | Untracked | CLEAN | INCLUDE |
| `deploy/staging/run_tb06_staging.sh` | B | Untracked | CLEAN | INCLUDE |
| `frontend/.nvmrc` | B | Untracked | CLEAN | INCLUDE |
| `frontend/AGENTS.md` | A | Untracked | CLEAN | INCLUDE |
| `frontend/eslint.config.mjs` | A | Untracked | CLEAN | INCLUDE |
| `frontend/next.config.ts` | A | Untracked | CLEAN | INCLUDE |
| `frontend/package.json` | C | Untracked | CLEAN | INCLUDE |
| `frontend/pnpm-lock.yaml` | C | Untracked | CLEAN | INCLUDE |
| `frontend/pnpm-workspace.yaml` | A | Untracked | CLEAN | INCLUDE |
| `frontend/postcss.config.mjs` | A | Untracked | CLEAN | INCLUDE |
| `frontend/src/__tests__/admin-security.test.tsx` | A | Untracked | CLEAN | INCLUDE |
| `frontend/src/__tests__/localization.test.tsx` | A | Untracked | CLEAN | INCLUDE |
| `frontend/src/__tests__/navigation.test.ts` | A | Untracked | CLEAN | INCLUDE |
| `frontend/src/__tests__/portal-pages.test.tsx` | A | Untracked | CLEAN | INCLUDE |
| `frontend/src/__tests__/square-tile-dashboards.test.tsx` | A | Untracked | CLEAN | INCLUDE |
| `frontend/src/__tests__/stage-d-auth-tenant.test.tsx` | A | Untracked | CLEAN | INCLUDE |
| `frontend/src/__tests__/ui-components.test.tsx` | A | Untracked | CLEAN | INCLUDE |
| `frontend/src/__tests__/ux-navigation-services.test.tsx` | A | Untracked | CLEAN | INCLUDE |
| `frontend/src/__tests__/wcag-accessibility.test.tsx` | A | Untracked | CLEAN | INCLUDE |
| `frontend/src/app/(admin)/admin/page.tsx` | A | Untracked | CLEAN | INCLUDE |
| `frontend/src/app/(app)/[module]/page.tsx` | A | Untracked | CLEAN | INCLUDE |
| `frontend/src/app/(app)/erp/page.tsx` | A | Untracked | CLEAN | INCLUDE |
| `frontend/src/app/(app)/layout.tsx` | A | Untracked | CLEAN | INCLUDE |
| `frontend/src/app/(app)/portal/billing/page.tsx` | A | Untracked | CLEAN | INCLUDE |
| `frontend/src/app/(app)/portal/custom-services/page.tsx` | A | Untracked | CLEAN | INCLUDE |
| `frontend/src/app/(app)/portal/explore/page.tsx` | A | Untracked | CLEAN | INCLUDE |
| `frontend/src/app/(app)/portal/modules/page.tsx` | A | Untracked | CLEAN | INCLUDE |
| `frontend/src/app/(app)/portal/page.tsx` | A | Untracked | CLEAN | INCLUDE |
| `frontend/src/app/(app)/portal/subscription/page.tsx` | A | Untracked | CLEAN | INCLUDE |
| `frontend/src/app/(app)/portal/team/page.tsx` | A | Untracked | CLEAN | INCLUDE |
| `frontend/src/app/(app)/portal/usage/page.tsx` | A | Untracked | CLEAN | INCLUDE |
| `frontend/src/app/(app)/portal/workspace/page.tsx` | A | Untracked | CLEAN | INCLUDE |
| `frontend/src/app/(app)/services/completed/page.tsx` | A | Untracked | CLEAN | INCLUDE |
| `frontend/src/app/(app)/services/page.tsx` | A | Untracked | CLEAN | INCLUDE |
| `frontend/src/app/(app)/services/progress/page.tsx` | A | Untracked | CLEAN | INCLUDE |
| `frontend/src/app/(app)/services/quotations/page.tsx` | A | Untracked | CLEAN | INCLUDE |
| `frontend/src/app/(app)/services/request/page.tsx` | A | Untracked | CLEAN | INCLUDE |
| `frontend/src/app/(app)/services/requests/page.tsx` | A | Untracked | CLEAN | INCLUDE |
| `frontend/src/app/(app)/settings/page.tsx` | A | Untracked | CLEAN | INCLUDE |
| `frontend/src/app/(auth)/forgot-password/page.tsx` | A | Untracked | CLEAN | INCLUDE |
| `frontend/src/app/(auth)/login/page.tsx` | A | Untracked | CLEAN | INCLUDE |
| `frontend/src/app/(public)/layout.tsx` | A | Untracked | CLEAN | INCLUDE |
| `frontend/src/app/(public)/marketplace/[slug]/page.tsx` | A | Untracked | CLEAN | INCLUDE |
| `frontend/src/app/(public)/marketplace/page.tsx` | A | Untracked | CLEAN | INCLUDE |
| `frontend/src/app/(public)/onboarding/page.tsx` | A | Untracked | CLEAN | INCLUDE |
| `frontend/src/app/(public)/pricing/page.tsx` | A | Untracked | CLEAN | INCLUDE |
| `frontend/src/app/(public)/register/page.tsx` | A | Untracked | CLEAN | INCLUDE |
| `frontend/src/app/globals.css` | A | Untracked | CLEAN | INCLUDE |
| `frontend/src/app/layout.tsx` | A | Untracked | CLEAN | INCLUDE |
| `frontend/src/app/page.tsx` | A | Untracked | CLEAN | INCLUDE |
| `frontend/src/components/admin/AdminDashboardClient.tsx` | A | Untracked | CLEAN | INCLUDE |
| `frontend/src/components/auth/AuthContext.tsx` | A | Untracked | CLEAN | INCLUDE |
| `frontend/src/components/auth/ForgotPasswordForm.tsx` | A | Untracked | CLEAN | INCLUDE |
| `frontend/src/components/auth/LoginForm.tsx` | A | Untracked | CLEAN | INCLUDE |
| `frontend/src/components/dashboard/DashboardWidgets.tsx` | A | Untracked | CLEAN | INCLUDE |
| `frontend/src/components/erp/ModuleFoundationView.tsx` | A | Untracked | CLEAN | INCLUDE |
| `frontend/src/components/i18n/LocaleProvider.tsx` | A | Untracked | CLEAN | INCLUDE |
| `frontend/src/components/i18n/LocaleSwitcher.tsx` | A | Untracked | CLEAN | INCLUDE |
| `frontend/src/components/layout/AppShell.tsx` | A | Untracked | CLEAN | INCLUDE |
| `frontend/src/components/layout/Breadcrumbs.tsx` | A | Untracked | CLEAN | INCLUDE |
| `frontend/src/components/layout/PageHeader.tsx` | A | Untracked | CLEAN | INCLUDE |
| `frontend/src/components/layout/PublicShell.tsx` | A | Untracked | CLEAN | INCLUDE |
| `frontend/src/components/layout/Sidebar.tsx` | A | Untracked | CLEAN | INCLUDE |
| `frontend/src/components/layout/Topbar.tsx` | A | Untracked | CLEAN | INCLUDE |
| `frontend/src/components/services/CustomServicesView.tsx` | A | Untracked | CLEAN | INCLUDE |
| `frontend/src/components/theme/ThemeProvider.tsx` | A | Untracked | CLEAN | INCLUDE |
| `frontend/src/components/theme/ThemeToggle.tsx` | A | Untracked | CLEAN | INCLUDE |
| `frontend/src/components/ui/Badge.tsx` | A | Untracked | CLEAN | INCLUDE |
| `frontend/src/components/ui/Button.tsx` | A | Untracked | CLEAN | INCLUDE |
| `frontend/src/components/ui/Card.tsx` | A | Untracked | CLEAN | INCLUDE |
| `frontend/src/components/ui/DataTable.tsx` | A | Untracked | CLEAN | INCLUDE |
| `frontend/src/components/ui/DemoBanner.tsx` | A | Untracked | CLEAN | INCLUDE |
| `frontend/src/components/ui/Dialog.tsx` | A | Untracked | CLEAN | INCLUDE |
| `frontend/src/components/ui/Input.tsx` | A | Untracked | CLEAN | INCLUDE |
| `frontend/src/components/ui/Select.tsx` | A | Untracked | CLEAN | INCLUDE |
| `frontend/src/components/ui/SquareDashboardTile.tsx` | A | Untracked | CLEAN | INCLUDE |
| `frontend/src/components/ui/StatCard.tsx` | A | Untracked | CLEAN | INCLUDE |
| `frontend/src/components/ui/States.tsx` | A | Untracked | CLEAN | INCLUDE |
| `frontend/src/components/ui/Tabs.tsx` | A | Untracked | CLEAN | INCLUDE |
| `frontend/src/i18n/formatters.ts` | A | Untracked | CLEAN | INCLUDE |
| `frontend/src/i18n/messages.ts` | A | Untracked | CLEAN | INCLUDE |
| `frontend/src/lib/bff-client.ts` | A | Untracked | CLEAN | INCLUDE |
| `frontend/src/lib/demo-data.ts` | A | Untracked | CLEAN | INCLUDE |
| `frontend/src/lib/erp-boundary.ts` | A | Untracked | CLEAN | INCLUDE |
| `frontend/src/lib/module-dashboards.ts` | A | Untracked | CLEAN | INCLUDE |
| `frontend/src/lib/navigation.ts` | A | Untracked | CLEAN | INCLUDE |
| `frontend/src/lib/utils.ts` | A | Untracked | CLEAN | INCLUDE |
| `frontend/src/proxy.ts` | A | Untracked | CLEAN | INCLUDE |
| `frontend/src/types/erp.ts` | A | Untracked | CLEAN | INCLUDE |
| `frontend/tsconfig.json` | A | Untracked | CLEAN | INCLUDE |
| `frontend/vitest.config.ts` | A | Untracked | CLEAN | INCLUDE |
| `frontend/vitest.setup.ts` | A | Untracked | CLEAN | INCLUDE |
| `platform/erasyntech_control/admin.py` | A | Untracked | CLEAN | INCLUDE |
| `platform/erasyntech_control/localization.py` | A | Untracked | CLEAN | INCLUDE |
| `platform/erasyntech_control/provisioning.py` | A | Untracked | CLEAN | INCLUDE |
| `platform/erasyntech_control/retention.py` | A | Untracked | CLEAN | INCLUDE |
| `platform/erasyntech_control/secrets.py` | A | Untracked | CLEAN | INCLUDE |
| `platform/erasyntech_control/sql/004_tenant_provisioning_attempts.sql` | C | Untracked | CLEAN | INCLUDE |
| `platform/requirements-lock.txt` | C | Untracked | CLEAN | INCLUDE |
| `platform/tests/test_aws_secrets_manager.py` | A | Untracked | CLEAN | INCLUDE |
| `platform/tests/test_disaster_recovery.py` | A | Untracked | CLEAN | INCLUDE |
| `platform/tests/test_oq019_bangladesh_localization.py` | A | Untracked | CLEAN | INCLUDE |
| `platform/tests/test_oq020_regional_topology.py` | A | Untracked | CLEAN | INCLUDE |
| `platform/tests/test_provisioning.py` | A | Untracked | CLEAN | INCLUDE |
| `platform/tests/test_retention_policy.py` | A | Untracked | CLEAN | INCLUDE |
| `platform/tests/test_secrets.py` | A | Untracked | CLEAN | INCLUDE |
| `scripts/extract_tryton_deps.py` | B | Untracked | CLEAN | INCLUDE |
| `scripts/oq017_pitr_drill.py` | B | Untracked | CLEAN | INCLUDE |
| `scripts/phase7_load_benchmark.py` | B | Untracked | CLEAN | INCLUDE |
| `scripts/run_gate5_disposable.py` | B | Untracked | CLEAN | INCLUDE |
| `scripts/tb06_multiworker_benchmark.py` | B | Untracked | CLEAN | INCLUDE |
| `scripts/validate_requirements.py` | B | Untracked | CLEAN | INCLUDE |
| `tryton_integration/README.md` | A | Untracked | CLEAN | INCLUDE |
| `tryton_integration/__init__.py` | A | Untracked | CLEAN | INCLUDE |
| `tryton_integration/dependency_gate.py` | A | Untracked | CLEAN | INCLUDE |
| `tryton_integration/ir_queue_guard.py` | A | Untracked | CLEAN | INCLUDE |
| `tryton_integration/pyproject.toml` | C | Untracked | CLEAN | INCLUDE |
| `tryton_integration/queue_context.py` | A | Untracked | CLEAN | INCLUDE |
| `tryton_integration/tests/test_oq018_localization_and_currency.py` | A | Untracked | CLEAN | INCLUDE |
| `tryton_integration/tests/test_oq019_tryton_bd_tax.py` | A | Untracked | CLEAN | INCLUDE |
| `tryton_integration/tests/test_phase3_core_erp.py` | A | Untracked | CLEAN | INCLUDE |
| `tryton_integration/tests/test_phase4_operations.py` | A | Untracked | CLEAN | INCLUDE |
| `tryton_integration/tests/test_tb02_ir_queue_integration.py` | A | Untracked | CLEAN | INCLUDE |
| `tryton_integration/tests/test_tb02_queue_context.py` | A | Untracked | CLEAN | INCLUDE |
| `tryton_integration/trytond.conf.template` | B | Untracked | CLEAN | INCLUDE |
