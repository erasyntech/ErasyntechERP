# Final Exact File-Level Git Commit Allowlist & Evidence Closure

**Date:** 2026-12-14 | **Branch:** `chore/phase7-ci-baseline` | **HEAD:** `4712d33`
**Total Individual Files (`git status --porcelain -uall`):** 539
**Final Verdict:** **PARTIALLY READY — SPECIFIC GROUPS ON HOLD**

## 1. Final Group Counts & Verdict

| Group | File Count | Proposed Commit Message | Verdict |
|---|---:|---|---|
| **A. Public Website / Marketing** | 18 | `feat(web): add bilingual coming soon routes, marketing i18n, and launch docs` | **READY FOR PO APPROVAL** |
| **B. Inqilab Inventory M2** | 40 | `feat(inqilab): preserve accepted M2-1.1 through M2-2.0 workspace and APIs` | **HOLD** (all 40 files untracked; no Git HEAD baseline) |
| **C. Erasyntech CMS M1** | 23 | `feat(cms): add CMS M1 repository, BFF routes, and admin UI` | **READY FOR PO APPROVAL** |
| **D. Governance / Phase 7 Docs** | 228 | `docs(phase7): add governance, architecture, and audit records` | **READY FOR PO APPROVAL** |
| **Shared Dependencies** | 24 | — | **HOLD** (PO review required) |
| **Excluded (Scratch / Python / Backups / `.wrangler/`)** | 206 | — | **EXCLUDED** |
| **Total** | **539** | | |

## 2. Secret Scan Methodology & 4 DB DSN Findings
- **Tool / Command**: PowerShell `Select-String` (regex scan, read-only) over **333** candidate files (206 excluded files not in commit scope).
- **Regex Categories Checked**: AWS keys (`AKIA[0-9A-Z]{16}`), PEM private keys, GitHub/Supabase tokens (`ghp_...`, `sbp_...`), DB DSNs with credentials (`postgres(ql)?://[^:\s]+:[^@\s]+@`), password literals.
- **Results**: AWS Keys: **0** | Private Keys: **0** | API/Supabase Tokens: **0** | Password literals: **0** | DB DSN patterns: **4** (all 4 verified as templates/documentation examples, zero live credentials):
  1. `tryton_integration/trytond.conf.template` — Template config (placeholder URI; **HOLD**).
  2. `planning/database-design/DATABASE-VERSION-COMPATIBILITY-ANALYSIS.md` — Architecture doc (illustrative example DSN; **READY**).
  3. `planning/implementation/inventory-inqilab/M0-INVENTORY-READINESS-AUDIT.md` — Planning/audit doc (illustrative example DSN; **HOLD** with Group B).
  4. `planning/implementation/inventory-inqilab/m1-architecture/M1-DATABASE-TOPOLOGY.md` — Architecture doc (illustrative example DSN; **HOLD** with Group B).

## 3. Inqilab M2 Baseline Integrity Evidence (40 files — Full SHA-256)
All 40 Group B files are untracked (`??`) on `chore/phase7-ci-baseline`. No prior Git commit baseline exists in HEAD (`4712d33`); full 64-character SHA-256 hashes are recorded below and status remains **HOLD**.

| Path | Git Status | Baseline Ref | Full SHA-256 | Result |
|---|---|---|---|---|
| `bff/erasyntech_bff/asset_reports.py` | untracked | None (untracked) | `8071A3D2F21014FDE2F27CD312E433238B43183812E513227B474E0676E1AAB9` | **HOLD** (no Git HEAD baseline) |
| `bff/erasyntech_bff/asset_storage.py` | untracked | None (untracked) | `62836833971B1E59D2B7051AFC035F2A804D64EB191EEA37D4150958505AF81B` | **HOLD** (no Git HEAD baseline) |
| `bff/tests/test_auth_me_and_inqilab_access.py` | untracked | None (untracked) | `76003CE7FE06CDA2389675971CBC82D2628A0132EE2CFF0FD95A24B5A7A54E58` | **HOLD** (no Git HEAD baseline) |
| `bff/tests/test_m2_1_2_physical_assets.py` | untracked | None (untracked) | `3A7AF85F218B25DA16C8B9986CABA9A908B76AB64A4C568EDD41950BE7611E43` | **HOLD** (no Git HEAD baseline) |
| `bff/tests/test_m2_1_3_asset_assignments.py` | untracked | None (untracked) | `0F74369FC8DADF1F8870E0C3146909140D40A06A9DD5B3AE04929AC5A344A269` | **HOLD** (no Git HEAD baseline) |
| `bff/tests/test_m2_1_4_asset_maintenance.py` | untracked | None (untracked) | `5030D5A1E2301AA2673896FC55DCB506C1E5B9EF53FA55A273CFBF25B78A4E3A` | **HOLD** (no Git HEAD baseline) |
| `bff/tests/test_m2_1_5_asset_reports.py` | untracked | None (untracked) | `9618429D6CB39A9BD0E9A6C3D2B515C0864AAFE14F308F937E940E2F9C29439D` | **HOLD** (no Git HEAD baseline) |
| `bff/tests/test_m2_1_6_asset_attachments.py` | untracked | None (untracked) | `D264ADBCAB5ACC3E190BD22498210990FA83484E0EDAF9C2102649F146CF2284` | **HOLD** (no Git HEAD baseline) |
| `bff/tests/test_m2_1_consumable_inventory.py` | untracked | None (untracked) | `1B9E33906945AB5C75F1DD97BA5C2B63EFC98F2A432F3B52A04E76D378BC90AF` | **HOLD** (no Git HEAD baseline) |
| `frontend/src/__tests__/inqilab-workspace.test.tsx` | untracked | None (untracked) | `F532EED9F92E810CB9C69E29217A347E5B7348B2DCAAC5A4019A72444D206F18` | **HOLD** (no Git HEAD baseline) |
| `frontend/src/app/(app)/workspace/inqilab/assets/[id]/page.tsx` | untracked | None (untracked) | `N/A` | **HOLD** (no Git HEAD baseline) |
| `frontend/src/app/(app)/workspace/inqilab/assets/page.tsx` | untracked | None (untracked) | `23667E78CD70E83D0B8A5A15EA887414368D322B6AD1FA2A0EDE9BAA974529B9` | **HOLD** (no Git HEAD baseline) |
| `frontend/src/app/(app)/workspace/inqilab/assignments/page.tsx` | untracked | None (untracked) | `662E5D849D3A63B90A41067E05DADE6FAF94E6302A5302C6264601AC780C1348` | **HOLD** (no Git HEAD baseline) |
| `frontend/src/app/(app)/workspace/inqilab/consumables/page.tsx` | untracked | None (untracked) | `AC0670AF8879FF2DD74103D5509900499466A02C70D42E9F51A3E420CE326417` | **HOLD** (no Git HEAD baseline) |
| `frontend/src/app/(app)/workspace/inqilab/maintenance/page.tsx` | untracked | None (untracked) | `69C6ECC01655C909D206C818226F0340665C6FBD94B753D8EDE5C32D5887DDD4` | **HOLD** (no Git HEAD baseline) |
| `frontend/src/app/(app)/workspace/inqilab/page.tsx` | untracked | None (untracked) | `337B5CE664B768FEA5A462261D335B11E41ECF0D400C69F2C5C991655B689513` | **HOLD** (no Git HEAD baseline) |
| `frontend/src/app/(app)/workspace/inqilab/reports/page.tsx` | untracked | None (untracked) | `F0D0AA3E2F8BBADC0C1645CCA11B26B2F2628E7F77DCAE15A2AAA49B7B9E841B` | **HOLD** (no Git HEAD baseline) |
| `frontend/src/components/inqilab/InqilabPrimitives.tsx` | untracked | None (untracked) | `BEAFF591587BE0162141BE43C21FB6BD0E5F3EFAEE02303B5DFB53E9BA0CAC26` | **HOLD** (no Git HEAD baseline) |
| `frontend/src/components/inqilab/InqilabWorkspaceShell.tsx` | untracked | None (untracked) | `1C28B541610A349111EB63CBE9A6B3697EDF97F3E0075B25C3A907AEA22F0494` | **HOLD** (no Git HEAD baseline) |
| `planning/implementation/inventory-inqilab/M0-INVENTORY-READINESS-AUDIT.md` | untracked | None (untracked) | `40DA7ABCAA83B0D7577BEDA8233F8328C2A37504D33FCF4BCD066398AD3DF538` | **HOLD** (no Git HEAD baseline) |
| `planning/implementation/inventory-inqilab/M2-2.0-FINAL-ACCEPTANCE-AND-FREEZE.md` | untracked | None (untracked) | `A0BAA722BB120944D9C79D88F604AAD6A92D58BE84AA96BDE93471E90D14D0A4` | **HOLD** (no Git HEAD baseline) |
| `planning/implementation/inventory-inqilab/M2-DEVELOPMENT-READINESS.md` | untracked | None (untracked) | `87F4440CBE845EE435C7EB1D46D628E28D61973FB35DC0AC93488AAA5AF4AA50` | **HOLD** (no Git HEAD baseline) |
| `planning/implementation/inventory-inqilab/m1-architecture/M1-AUTHENTICATION-WORKSPACE.md` | untracked | None (untracked) | `598409FE446284A493D18D2794334F80E1CCD071DA3D6E60F319FCC394C9362E` | **HOLD** (no Git HEAD baseline) |
| `planning/implementation/inventory-inqilab/m1-architecture/M1-CLIENT-UI-ARCHITECTURE.md` | untracked | None (untracked) | `733CDFF2ECBAC1AE934AB3FDAB2302D54419335B69A630AA89DE388149486967` | **HOLD** (no Git HEAD baseline) |
| `planning/implementation/inventory-inqilab/m1-architecture/M1-DATABASE-TOPOLOGY.md` | untracked | None (untracked) | `73116BA94314C1F0B1999CC1B797D44AA779B777D0570AEADD0B7D472FE7BE94` | **HOLD** (no Git HEAD baseline) |
| `planning/implementation/inventory-inqilab/m1-architecture/M1-DECISION-REGISTER.md` | untracked | None (untracked) | `B291ADAE30B459F898731375D0C19A2E64CAAE65A8C3ECEC036571E28A8CDBA9` | **HOLD** (no Git HEAD baseline) |
| `planning/implementation/inventory-inqilab/m1-architecture/M1-INVENTORY-DATA-MODEL.md` | untracked | None (untracked) | `60B2C1B80C8E0A2E5CA3204DF5FA4D06A621713520D8A3E74BE1DC3F783009B9` | **HOLD** (no Git HEAD baseline) |
| `planning/implementation/inventory-inqilab/m1-architecture/M1-SECURITY-OPERATIONS.md` | untracked | None (untracked) | `90165169CDCE71ABEF86B2137F2DB75C8BA55DC8BF2E069B4F4BA0B995D2E630` | **HOLD** (no Git HEAD baseline) |
| `planning/implementation/inventory-inqilab/m1-architecture/M1-SYSTEM-ARCHITECTURE.md` | untracked | None (untracked) | `80CA934B067381F201FA059371349F370BA0370B0CC226FCDD01BD09E93D15E2` | **HOLD** (no Git HEAD baseline) |
| `planning/implementation/inventory-inqilab/m1-architecture/OD-03-SUPABASE-FILESTORE-COMPATIBILITY-SPEC.md` | untracked | None (untracked) | `75C23803AA6C785DF8F7006BDBB2582977A5A4975C9EE691C74C59C609880097` | **HOLD** (no Git HEAD baseline) |
| `planning/implementation/inventory-inqilab/m1-architecture/OD-05-SUPABASE-CONNECTION-COMPATIBILITY-SPEC.md` | untracked | None (untracked) | `21F419A73A72C2D0CA92CE4ED0C6F77BCB0A17B3CDD22F41F8C6B4DDA8060A0F` | **HOLD** (no Git HEAD baseline) |
| `tryton-modules/inqilab_asset/inqilab_asset/__init__.py` | untracked | None (untracked) | `415A95F35A7F145FC82E7F4F6BF6AE93A4867462D5016720ABA7014042052FCC` | **HOLD** (no Git HEAD baseline) |
| `tryton-modules/inqilab_asset/inqilab_asset/asset.py` | untracked | None (untracked) | `6F820A0D297D83E7DCCD4856EC972B57E2AECDD784F7B3B92FA8ECDD4D44EFB5` | **HOLD** (no Git HEAD baseline) |
| `tryton-modules/inqilab_asset/inqilab_asset/asset.xml` | untracked | None (untracked) | `22EE106659BC56DBACC5590A21C5E942AF2F73E0D97A0F3E7A20A54EBD0D6DB9` | **HOLD** (no Git HEAD baseline) |
| `tryton-modules/inqilab_asset/inqilab_asset/assignment.py` | untracked | None (untracked) | `97C240D1A05FB2CADA48450E4FBAD77D68AEEE71417DD8B71BDFF5E1C0497E16` | **HOLD** (no Git HEAD baseline) |
| `tryton-modules/inqilab_asset/inqilab_asset/attachment.py` | untracked | None (untracked) | `8CE5C32E015AB77CE355AE5229AF1E4250765980342CF703BEEFB1E1D76C140D` | **HOLD** (no Git HEAD baseline) |
| `tryton-modules/inqilab_asset/inqilab_asset/maintenance.py` | untracked | None (untracked) | `4813F448DA31FDA3753B89EBA52DE3149921B12F02CCF34443426F348E5D9913` | **HOLD** (no Git HEAD baseline) |
| `tryton-modules/inqilab_asset/inqilab_asset/tryton.cfg` | untracked | None (untracked) | `CC0730952655227B2A364BAF2F4FEFDD508B15D68BBA84F84F511742F2F27CD4` | **HOLD** (no Git HEAD baseline) |
| `tryton-modules/inqilab_asset/pyproject.toml` | untracked | None (untracked) | `31E19C76E8703645F99002CB9BF03F71CC0D6F965D3128E0A1B6ED905F2ABE3D` | **HOLD** (no Git HEAD baseline) |
| `tryton-modules/inqilab_asset/setup.py` | untracked | None (untracked) | `843AC26C38A41ABAE578250BC0F9419194B320A0F67327D941037A4268F6CFE7` | **HOLD** (no Git HEAD baseline) |

## 4. Shared Dependencies Individual Review (24 files)

| Path | Status | Purpose | Affected | Dependent Groups | Why Required | Risk | Secrets | Recommendation |
|---|---|---|---|---|---|---|---|---|
| `bff/.env.example` | modified | BFF env var template (placeholders only) | BFF | All BFF groups | Documents required env vars | Low (template) | Placeholder only | **HOLD** |
| `bff/erasyntech_bff/app.py` | modified | FastAPI BFF entrypoint & router wiring | BFF | Group B, C | Core API server | Medium (routing/auth) | Clean | **HOLD** |
| `bff/erasyntech_bff/security.py` | modified | BFF auth/JWT/RBAC security helpers | BFF | Group B, C | Enforces auth & tenant isolation | High (auth) | Clean | **HOLD** |
| `bff/erasyntech_bff/tryton_adapter.py` | modified | Tryton 8.0.15 RPC/DB adapter | BFF/Tryton | Group B | Connects BFF to Tryton | Medium (DB/RPC) | Clean | **HOLD** |
| `deploy/staging/postgresql-pitr.conf` | modified | Staging PITR/PostgreSQL config & drill | Infra/Ops | Phase 7 | Staging DR/PITR verification | Medium (infra) | Clean | **HOLD** |
| `deploy/staging/run_pitr_drill.sh` | modified | Staging PITR/PostgreSQL config & drill | Infra/Ops | Phase 7 | Staging DR/PITR verification | Medium (infra) | Clean | **HOLD** |
| `frontend/next.config.ts` | modified | Next.js config (static export + BFF rewrite) | Frontend | Group A, B, C | Controls static export & API proxy | Medium (routing) | Clean | **HOLD** |
| `frontend/package.json` | modified | Frontend dependencies & build:static script | Frontend | Group A, B, C | Defines pnpm scripts & deps | Low | Clean | **HOLD** |
| `frontend/src/app/globals.css` | modified | Global Tailwind v4 & theme styles | Frontend | Group A, B, C | Shared UI styling | Low | Clean | **HOLD** |
| `frontend/src/components/layout/Topbar.tsx` | modified | AppShell top navigation bar | Frontend | Group B, C | Shared authenticated topbar | Low | Clean | **HOLD** |
| `frontend/src/lib/bff-client.ts` | modified | Typed BFF HTTP client | Frontend | Group B, C | API calls from UI to BFF | Medium (API) | Clean | **HOLD** |
| `frontend/src/proxy.ts` | modified | Frontend request proxy helper | Frontend | Group B, C | Dev/BFF proxy routing | Low | Clean | **HOLD** |
| `platform/tests/test_disaster_recovery.py` | modified | Platform DR/PITR unit tests | Platform | Phase 7 | Verifies DR logic | Low | Clean | **HOLD** |
| `scripts/oq017_pitr_drill.py` | modified | OQ-017 PITR drill script | Ops/Platform | Phase 7 | Local PITR drill automation | Low | Clean | **HOLD** |
| `tryton_integration/trytond.conf.template` | modified | Trytond config template (placeholder URI) | Tryton | Group B | Template for Trytond config | Low (template) | Placeholder URI | **HOLD** |
| `bff/erasyntech_bff/media_scanner.py` | untracked | ClamAV media upload scanner | BFF/CMS | Group C | Scans CMS/asset uploads | Medium (upload security) | Clean | **HOLD** |
| `bff/erasyntech_bff/platform_permissions.py` | untracked | Platform-level permission guards | BFF | Group B, C | Role/entitlement checks | High (authz) | Clean | **HOLD** |
| `bff/erasyntech_bff/wsl_local_runner.py` | untracked | Local WSL dev runner helper | BFF Dev | None (dev only) | Local dev convenience | Low | Clean | **HOLD** |
| `bff/tests/test_media_scanner.py` | untracked | Shared platform/test/infra file | Shared | Multiple | Cross-cutting dependency | Low-Med | Clean | **HOLD** |
| `frontend/src/__tests__/next-config-dev-origins.test.ts` | untracked | Unit test for next.config.ts allowedDevOrigins | Frontend Tests | Group A | Verifies dev origin config | Low | Clean | **HOLD** |
| `frontend/src/app/api/preview/route.ts` | untracked | Next.js API route (preview/revalidate) | Frontend | Group C | CMS preview/revalidation | Medium (preview token) | Clean | **HOLD** |
| `frontend/src/app/api/revalidate/route.ts` | untracked | Next.js API route (preview/revalidate) | Frontend | Group C | CMS preview/revalidation | Medium (preview token) | Clean | **HOLD** |
| `scripts/AUDIT-RESULTS.md` | untracked | Shared platform/test/infra file | Shared | Multiple | Cross-cutting dependency | Low-Med | Clean | **HOLD** |
| `scripts/validation-report.txt` | untracked | Shared platform/test/infra file | Shared | Multiple | Cross-cutting dependency | Low-Med | Clean | **HOLD** |

## 5. Group A: Public Website / Marketing (18 files)

| Exact Path | Git Status | Proposed Group | Decision | Reason |
|---|---|---|---|---|
| `frontend/src/app/(public)/onboarding/page.tsx` | modified | Group A: Public Website / Marketing | Include | Public website, Coming Soon, i18n, or marketing launch docs |
| `frontend/src/app/(public)/pricing/page.tsx` | modified | Group A: Public Website / Marketing | Include | Public website, Coming Soon, i18n, or marketing launch docs |
| `frontend/src/app/layout.tsx` | modified | Group A: Public Website / Marketing | Include | Public website, Coming Soon, i18n, or marketing launch docs |
| `frontend/src/app/page.tsx` | modified | Group A: Public Website / Marketing | Include | Public website, Coming Soon, i18n, or marketing launch docs |
| `frontend/src/components/layout/PublicShell.tsx` | modified | Group A: Public Website / Marketing | Include | Public website, Coming Soon, i18n, or marketing launch docs |
| `frontend/src/i18n/messages.ts` | modified | Group A: Public Website / Marketing | Include | Public website, Coming Soon, i18n, or marketing launch docs |
| `frontend/scripts/build-static.mjs` | untracked | Group A: Public Website / Marketing | Include | Public website, Coming Soon, i18n, or marketing launch docs |
| `frontend/src/__tests__/coming-soon.test.tsx` | untracked | Group A: Public Website / Marketing | Include | Public website, Coming Soon, i18n, or marketing launch docs |
| `frontend/src/app/(public)/about/page.tsx` | untracked | Group A: Public Website / Marketing | Include | Public website, Coming Soon, i18n, or marketing launch docs |
| `frontend/src/app/(public)/bn/[...slug]/page.tsx` | untracked | Group A: Public Website / Marketing | Include | Public website, Coming Soon, i18n, or marketing launch docs |
| `frontend/src/app/(public)/contact/page.tsx` | untracked | Group A: Public Website / Marketing | Include | Public website, Coming Soon, i18n, or marketing launch docs |
| `frontend/src/app/(public)/en/[...slug]/page.tsx` | untracked | Group A: Public Website / Marketing | Include | Public website, Coming Soon, i18n, or marketing launch docs |
| `frontend/src/app/(public)/preview/page.tsx` | untracked | Group A: Public Website / Marketing | Include | Public website, Coming Soon, i18n, or marketing launch docs |
| `frontend/src/app/(public)/products/page.tsx` | untracked | Group A: Public Website / Marketing | Include | Public website, Coming Soon, i18n, or marketing launch docs |
| `frontend/src/components/public/ComingSoonPage.tsx` | untracked | Group A: Public Website / Marketing | Include | Public website, Coming Soon, i18n, or marketing launch docs |
| `planning/market-launch/01-MARKETING-LAUNCH-READINESS.md` | untracked | Group A: Public Website / Marketing | Include | Public website, Coming Soon, i18n, or marketing launch docs |
| `planning/market-launch/02-MARKETING-IMPROVEMENTS-REPORT.md` | untracked | Group A: Public Website / Marketing | Include | Public website, Coming Soon, i18n, or marketing launch docs |
| `planning/market-launch/03-PLATFORM-CONNECTIVITY-AND-DEPLOYMENT-READINESS.md` | untracked | Group A: Public Website / Marketing | Include | Public website, Coming Soon, i18n, or marketing launch docs |

## 6. Group B: Inqilab Inventory M2 (40 files)

| Exact Path | Git Status | Proposed Group | Decision | Reason |
|---|---|---|---|---|
| `bff/erasyntech_bff/asset_reports.py` | untracked | Group B: Inqilab Inventory M2 | HOLD | Untracked in Git; no prior commit baseline to diff against |
| `bff/erasyntech_bff/asset_storage.py` | untracked | Group B: Inqilab Inventory M2 | HOLD | Untracked in Git; no prior commit baseline to diff against |
| `bff/tests/test_auth_me_and_inqilab_access.py` | untracked | Group B: Inqilab Inventory M2 | HOLD | Untracked in Git; no prior commit baseline to diff against |
| `bff/tests/test_m2_1_2_physical_assets.py` | untracked | Group B: Inqilab Inventory M2 | HOLD | Untracked in Git; no prior commit baseline to diff against |
| `bff/tests/test_m2_1_3_asset_assignments.py` | untracked | Group B: Inqilab Inventory M2 | HOLD | Untracked in Git; no prior commit baseline to diff against |
| `bff/tests/test_m2_1_4_asset_maintenance.py` | untracked | Group B: Inqilab Inventory M2 | HOLD | Untracked in Git; no prior commit baseline to diff against |
| `bff/tests/test_m2_1_5_asset_reports.py` | untracked | Group B: Inqilab Inventory M2 | HOLD | Untracked in Git; no prior commit baseline to diff against |
| `bff/tests/test_m2_1_6_asset_attachments.py` | untracked | Group B: Inqilab Inventory M2 | HOLD | Untracked in Git; no prior commit baseline to diff against |
| `bff/tests/test_m2_1_consumable_inventory.py` | untracked | Group B: Inqilab Inventory M2 | HOLD | Untracked in Git; no prior commit baseline to diff against |
| `frontend/src/__tests__/inqilab-workspace.test.tsx` | untracked | Group B: Inqilab Inventory M2 | HOLD | Untracked in Git; no prior commit baseline to diff against |
| `frontend/src/app/(app)/workspace/inqilab/assets/[id]/page.tsx` | untracked | Group B: Inqilab Inventory M2 | HOLD | Untracked in Git; no prior commit baseline to diff against |
| `frontend/src/app/(app)/workspace/inqilab/assets/page.tsx` | untracked | Group B: Inqilab Inventory M2 | HOLD | Untracked in Git; no prior commit baseline to diff against |
| `frontend/src/app/(app)/workspace/inqilab/assignments/page.tsx` | untracked | Group B: Inqilab Inventory M2 | HOLD | Untracked in Git; no prior commit baseline to diff against |
| `frontend/src/app/(app)/workspace/inqilab/consumables/page.tsx` | untracked | Group B: Inqilab Inventory M2 | HOLD | Untracked in Git; no prior commit baseline to diff against |
| `frontend/src/app/(app)/workspace/inqilab/maintenance/page.tsx` | untracked | Group B: Inqilab Inventory M2 | HOLD | Untracked in Git; no prior commit baseline to diff against |
| `frontend/src/app/(app)/workspace/inqilab/page.tsx` | untracked | Group B: Inqilab Inventory M2 | HOLD | Untracked in Git; no prior commit baseline to diff against |
| `frontend/src/app/(app)/workspace/inqilab/reports/page.tsx` | untracked | Group B: Inqilab Inventory M2 | HOLD | Untracked in Git; no prior commit baseline to diff against |
| `frontend/src/components/inqilab/InqilabPrimitives.tsx` | untracked | Group B: Inqilab Inventory M2 | HOLD | Untracked in Git; no prior commit baseline to diff against |
| `frontend/src/components/inqilab/InqilabWorkspaceShell.tsx` | untracked | Group B: Inqilab Inventory M2 | HOLD | Untracked in Git; no prior commit baseline to diff against |
| `planning/implementation/inventory-inqilab/M0-INVENTORY-READINESS-AUDIT.md` | untracked | Group B: Inqilab Inventory M2 | HOLD | Untracked in Git; no prior commit baseline to diff against |
| `planning/implementation/inventory-inqilab/M2-2.0-FINAL-ACCEPTANCE-AND-FREEZE.md` | untracked | Group B: Inqilab Inventory M2 | HOLD | Untracked in Git; no prior commit baseline to diff against |
| `planning/implementation/inventory-inqilab/M2-DEVELOPMENT-READINESS.md` | untracked | Group B: Inqilab Inventory M2 | HOLD | Untracked in Git; no prior commit baseline to diff against |
| `planning/implementation/inventory-inqilab/m1-architecture/M1-AUTHENTICATION-WORKSPACE.md` | untracked | Group B: Inqilab Inventory M2 | HOLD | Untracked in Git; no prior commit baseline to diff against |
| `planning/implementation/inventory-inqilab/m1-architecture/M1-CLIENT-UI-ARCHITECTURE.md` | untracked | Group B: Inqilab Inventory M2 | HOLD | Untracked in Git; no prior commit baseline to diff against |
| `planning/implementation/inventory-inqilab/m1-architecture/M1-DATABASE-TOPOLOGY.md` | untracked | Group B: Inqilab Inventory M2 | HOLD | Untracked in Git; no prior commit baseline to diff against |
| `planning/implementation/inventory-inqilab/m1-architecture/M1-DECISION-REGISTER.md` | untracked | Group B: Inqilab Inventory M2 | HOLD | Untracked in Git; no prior commit baseline to diff against |
| `planning/implementation/inventory-inqilab/m1-architecture/M1-INVENTORY-DATA-MODEL.md` | untracked | Group B: Inqilab Inventory M2 | HOLD | Untracked in Git; no prior commit baseline to diff against |
| `planning/implementation/inventory-inqilab/m1-architecture/M1-SECURITY-OPERATIONS.md` | untracked | Group B: Inqilab Inventory M2 | HOLD | Untracked in Git; no prior commit baseline to diff against |
| `planning/implementation/inventory-inqilab/m1-architecture/M1-SYSTEM-ARCHITECTURE.md` | untracked | Group B: Inqilab Inventory M2 | HOLD | Untracked in Git; no prior commit baseline to diff against |
| `planning/implementation/inventory-inqilab/m1-architecture/OD-03-SUPABASE-FILESTORE-COMPATIBILITY-SPEC.md` | untracked | Group B: Inqilab Inventory M2 | HOLD | Untracked in Git; no prior commit baseline to diff against |
| `planning/implementation/inventory-inqilab/m1-architecture/OD-05-SUPABASE-CONNECTION-COMPATIBILITY-SPEC.md` | untracked | Group B: Inqilab Inventory M2 | HOLD | Untracked in Git; no prior commit baseline to diff against |
| `tryton-modules/inqilab_asset/inqilab_asset/__init__.py` | untracked | Group B: Inqilab Inventory M2 | HOLD | Untracked in Git; no prior commit baseline to diff against |
| `tryton-modules/inqilab_asset/inqilab_asset/asset.py` | untracked | Group B: Inqilab Inventory M2 | HOLD | Untracked in Git; no prior commit baseline to diff against |
| `tryton-modules/inqilab_asset/inqilab_asset/asset.xml` | untracked | Group B: Inqilab Inventory M2 | HOLD | Untracked in Git; no prior commit baseline to diff against |
| `tryton-modules/inqilab_asset/inqilab_asset/assignment.py` | untracked | Group B: Inqilab Inventory M2 | HOLD | Untracked in Git; no prior commit baseline to diff against |
| `tryton-modules/inqilab_asset/inqilab_asset/attachment.py` | untracked | Group B: Inqilab Inventory M2 | HOLD | Untracked in Git; no prior commit baseline to diff against |
| `tryton-modules/inqilab_asset/inqilab_asset/maintenance.py` | untracked | Group B: Inqilab Inventory M2 | HOLD | Untracked in Git; no prior commit baseline to diff against |
| `tryton-modules/inqilab_asset/inqilab_asset/tryton.cfg` | untracked | Group B: Inqilab Inventory M2 | HOLD | Untracked in Git; no prior commit baseline to diff against |
| `tryton-modules/inqilab_asset/pyproject.toml` | untracked | Group B: Inqilab Inventory M2 | HOLD | Untracked in Git; no prior commit baseline to diff against |
| `tryton-modules/inqilab_asset/setup.py` | untracked | Group B: Inqilab Inventory M2 | HOLD | Untracked in Git; no prior commit baseline to diff against |

## 7. Group C: Erasyntech CMS M1 (23 files)

| Exact Path | Git Status | Proposed Group | Decision | Reason |
|---|---|---|---|---|
| `bff/erasyntech_bff/cms_routes.py` | untracked | Group C: Erasyntech CMS M1 | Include | CMS repository, BFF routes, admin UI, or tests |
| `bff/tests/test_cms_m1.py` | untracked | Group C: Erasyntech CMS M1 | Include | CMS repository, BFF routes, admin UI, or tests |
| `bff/tests/test_cms_runtime_wiring.py` | untracked | Group C: Erasyntech CMS M1 | Include | CMS repository, BFF routes, admin UI, or tests |
| `frontend/src/__tests__/cms-m1.test.tsx` | untracked | Group C: Erasyntech CMS M1 | Include | CMS repository, BFF routes, admin UI, or tests |
| `frontend/src/__tests__/cms-preview-ui.test.tsx` | untracked | Group C: Erasyntech CMS M1 | Include | CMS repository, BFF routes, admin UI, or tests |
| `frontend/src/app/(admin)/admin/cms/page.tsx` | untracked | Group C: Erasyntech CMS M1 | Include | CMS repository, BFF routes, admin UI, or tests |
| `frontend/src/components/cms/CmsAdminClient.tsx` | untracked | Group C: Erasyntech CMS M1 | Include | CMS repository, BFF routes, admin UI, or tests |
| `frontend/src/components/cms/CmsPreviewView.tsx` | untracked | Group C: Erasyntech CMS M1 | Include | CMS repository, BFF routes, admin UI, or tests |
| `frontend/src/components/cms/LocalizedCmsPageView.tsx` | untracked | Group C: Erasyntech CMS M1 | Include | CMS repository, BFF routes, admin UI, or tests |
| `frontend/src/lib/cms-preview.ts` | untracked | Group C: Erasyntech CMS M1 | Include | CMS repository, BFF routes, admin UI, or tests |
| `planning/implementation/governance-and-architecture-package/03-CMS-ARCHITECTURE-AND-CONTENT-MODEL.md` | untracked | Group C: Erasyntech CMS M1 | Include | CMS repository, BFF routes, admin UI, or tests |
| `planning/implementation/phase-8-design/CMS-ADMIN-UX-UI-SPECIFICATION.md` | untracked | Group C: Erasyntech CMS M1 | Include | CMS repository, BFF routes, admin UI, or tests |
| `planning/implementation/phase-8-design/CMS-CONTENT-AND-PUBLISHING-ARCHITECTURE.md` | untracked | Group C: Erasyntech CMS M1 | Include | CMS repository, BFF routes, admin UI, or tests |
| `planning/implementation/phase-8-design/CMS-M1-FINAL-DESIGN-CLOSURE-REPORT.md` | untracked | Group C: Erasyntech CMS M1 | Include | CMS repository, BFF routes, admin UI, or tests |
| `planning/implementation/phase-8-design/CMS-M1-IMPLEMENTATION-READINESS-PLAN.md` | untracked | Group C: Erasyntech CMS M1 | Include | CMS repository, BFF routes, admin UI, or tests |
| `planning/implementation/phase-8-design/CMS-VPS-DATA-MODEL-AND-API-CONTRACT.md` | untracked | Group C: Erasyntech CMS M1 | Include | CMS repository, BFF routes, admin UI, or tests |
| `planning/implementation/phase-8-design/CMS-VPS-SECURITY-RBAC-AND-GOVERNANCE.md` | untracked | Group C: Erasyntech CMS M1 | Include | CMS repository, BFF routes, admin UI, or tests |
| `platform/erasyntech_control/cms.py` | untracked | Group C: Erasyntech CMS M1 | Include | CMS repository, BFF routes, admin UI, or tests |
| `platform/erasyntech_control/cms_repository.py` | untracked | Group C: Erasyntech CMS M1 | Include | CMS repository, BFF routes, admin UI, or tests |
| `platform/erasyntech_control/cms_sql/001_cms_core.sql` | untracked | Group C: Erasyntech CMS M1 | Include | CMS repository, BFF routes, admin UI, or tests |
| `platform/erasyntech_control/cms_sql/rollback/001_cms_core_down.sql` | untracked | Group C: Erasyntech CMS M1 | Include | CMS repository, BFF routes, admin UI, or tests |
| `platform/tests/test_cms_media_security.py` | untracked | Group C: Erasyntech CMS M1 | Include | CMS repository, BFF routes, admin UI, or tests |
| `platform/tests/test_cms_persistence.py` | untracked | Group C: Erasyntech CMS M1 | Include | CMS repository, BFF routes, admin UI, or tests |

## 8. Group D: Governance / Phase 7 Docs (228 files)

| Exact Path | Git Status | Proposed Group | Decision | Reason |
|---|---|---|---|---|
| `AGENTS.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `AUDIT-FINDINGS-TERMINAL2.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `AUDIT-FINDINGS.txt` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `AUDIT-TERMINAL3-PHASE7-REMEDIATION.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `AUTH-1-PROPOSED-FILE-SCOPE-AND-GIT-EXECUTION-PLAN.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `CLAUDE.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `CONSOLIDATED-PHASE7-REMEDIATION-REPORT.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `FINAL-COMPLETION-REPORT.txt` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `FINAL-SUMMARY.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `FINAL-TASK2.8-STATUS.txt` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `PHASE_4_TASK42_MANUFACTURING_33SOURCE_INVENTORY.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `PHASE_4_TASK42_MANUFACTURING_AUDIT_FINAL.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `PHASE_4_TASK42_MANUFACTURING_AUDIT_REPORT.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `PHASE_4_TASK42_MANUFACTURING_AUDIT_SCOPE.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `PHASE_4_TASK42_NGO_AUDIT_REPORT.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `PHASE_4_TASK42_NGO_CORRECTION_REPORT.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `PHASE_4_TASK42_SERVICES_AUDIT_REPORT.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `TERMINAL3-SUMMARY.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `WORKSTREAM-A-DATABASE-PROVISIONING.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `WORKSTREAM-B-CI-COORDINATION-AND-SECRET-MANAGEMENT.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `WORKSTREAM-C-TRYTON-PYTHON-RUNTIME-COMPATIBILITY.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `WORKSTREAM-D-BACKUP-PITR-AND-DISASTER-RECOVERY.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `WORKSTREAM-E-SECURITY-AND-COMPLIANCE.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `WORKSTREAM-F-TIMEZONE-AND-LOCALIZATION.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `completion-report-phase2-task2.10.txt` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `completion-report-phase2-task2.11.txt` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `completion-report-phase2-task2.7.1.txt` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `completion-report-phase2-task2.7.2.txt` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `completion-report-phase2-task2.8.txt` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/archive/requirements/REQUIREMENTS-TRACEABILITY-MATRIX-v0.1-stale-backup.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/database-design/DATABASE-DESIGN-FOUNDATION-AND-DATA-OWNERSHIP.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/database-design/DATABASE-DOMAIN-AND-ENTITY-CLASSIFICATION.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/database-design/DATABASE-VERSION-COMPATIBILITY-ANALYSIS.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/database-design/ENTITY-RELATIONSHIP-AND-DATA-INTEGRITY-ANALYSIS.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/implementation/AUTH-1-MANIFEST-AND-SECRET-SCAN-REPORT.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/implementation/AUTH-2-G0-EVIDENCE-REVIEW-REPORT.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/implementation/AUTH-5-PACKAGE-DISCOVERY-FALLBACK-ASSESSMENT.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/implementation/AUTH-5-PACKAGE-DISCOVERY-PROOF-REPORT.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/implementation/BFF-TRYTON-DEPENDENCY-PROJECT-OWNER-DECISION-RECORD.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/implementation/BFF-TRYTON-DEPENDENCY-READINESS-DESIGN.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/implementation/CUSTOM-WEBSITE-INFORMATION-ARCHITECTURE.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/implementation/DECISION-EVIDENCE-REGISTER.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/implementation/DEPENDENCY-ARCHITECTURE-IMPLEMENTATION-SPECIFICATION.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/implementation/DEPENDENCY-ARCHITECTURE-TECHNICAL-BLOCKER-REVIEW.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/implementation/DEPENDENCY-AUTH-3-AUTH-8-PROJECT-OWNER-DECISION-BRIEF.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/implementation/DEPENDENCY-IMPLEMENTATION-AUTHORIZATION-READINESS-REPORT.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/implementation/ERASYNTECH-NATIVE-TRYTON-AND-CUSTOM-WEBSITE-DEVELOPMENT-ROADMAP.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/implementation/FRONTEND-ARCHITECTURE-FOUNDATION.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/implementation/GATE-1-AUTH-2-LIMITED-EXECUTION-AUTHORIZATION-RECORD.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/implementation/GIT-REPOSITORY-INTEGRITY-CLASSIFICATION-REPORT.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/implementation/GIT-STAGING-READINESS-REVIEW.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/implementation/GOVERNANCE-CONSISTENCY-VERIFICATION.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/implementation/GOVERNANCE-DEVIATION-AND-CURRENT-STATE-RECONCILIATION-REPORT.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/implementation/IMPLEMENTATION-BLOCKER-REGISTER.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/implementation/LIMITED-DEPENDENCY-PROOF-AUTHORIZATION-PROPOSAL.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/implementation/MASTER-IMPLEMENTATION-STATUS.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/implementation/MASTER-PROJECT-OWNER-DECISION-PACKAGE.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/implementation/NATIVE-TRYTON-MODULE-INVENTORY-AND-EVIDENCE-MATRIX.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/implementation/OQ-013-MFA-SECURITY-VERIFICATION-REPORT.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/implementation/OQ-013-TEST-AND-REGRESSION-REPORT.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/implementation/OQ-013-TOTP-MFA-IMPLEMENTATION-REPORT.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/implementation/OQ-014-AWS-SECRETS-MANAGER-ARCHITECTURE.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/implementation/OQ-014-PRODUCTION-SECRETSTORE-READINESS-PACKAGE.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/implementation/OQ-015-DATA-RETENTION-IMPLEMENTATION-REPORT.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/implementation/OQ-017-AND-OQ-020-STAGING-VALIDATION-PLAN.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/implementation/OQ-017-DISASTER-RECOVERY-IMPLEMENTATION-REPORT.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/implementation/OQ-017-PITR-FINAL-VALIDATION-PACKAGE.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/implementation/OQ-018-CURRENCY-VERIFICATION-REPORT.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/implementation/OQ-018-LOCALIZATION-AND-TRANSLATION-MATRIX.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/implementation/OQ-018-LOCALIZATION-IMPLEMENTATION-REPORT.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/implementation/OQ-018-TEST-AND-REGRESSION-REPORT.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/implementation/OQ-019-ACCOUNTING-LOCALIZATION-GAP-REPORT.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/implementation/OQ-019-BANGLADESH-CA-LEGAL-FINAL-SIGNOFF-PACKAGE.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/implementation/OQ-019-BANGLADESH-IMPLEMENTATION-REPORT.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/implementation/OQ-019-BANGLADESH-STATUTORY-COMPLIANCE-MATRIX.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/implementation/OQ-019-CA-AND-LEGAL-REVIEW-PACKAGE.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/implementation/OQ-019-PDPA-2026-DATA-PROTECTION-ASSESSMENT.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/implementation/OQ-019-TEST-AND-REGRESSION-REPORT.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/implementation/OQ-019-VAT-SD-AND-INCOME-TAX-VERIFICATION.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/implementation/OQ-020-ARCHITECTURE-IMPLEMENTATION-REPORT.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/implementation/OQ-020-AWS-REGIONAL-SERVICE-MATRIX.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/implementation/OQ-020-CROSS-REGION-DR-DESIGN.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/implementation/OQ-020-DATA-RESIDENCY-LEGAL-CHECKLIST.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/implementation/OQ-020-LATENCY-AND-COST-ASSESSMENT.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/implementation/OQ-020-REGIONAL-DR-FINAL-VALIDATION-PACKAGE.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/implementation/PHASE-1-IMPLEMENTATION-AND-VERIFICATION-REPORT.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/implementation/PHASE-2-ENTRY-CRITERIA.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/implementation/PHASE-2-IMPLEMENTATION-REPORT.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/implementation/PHASE-2-TEST-AND-VERIFICATION-REPORT.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/implementation/PHASE-3-ACCOUNTING-AND-INVENTORY-VALIDATION.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/implementation/PHASE-3-DEPENDENCY-AND-ACTIVATION-REPORT.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/implementation/PHASE-3-IMPLEMENTATION-REPORT.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/implementation/PHASE-3-MODULE-INTEGRATION-MATRIX.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/implementation/PHASE-3-SECURITY-AND-ACCESS-VERIFICATION.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/implementation/PHASE-3-TEST-AND-REGRESSION-REPORT.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/implementation/PHASE-3-TRYTON-MODULE-VERIFICATION.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/implementation/PHASE-4-ACCOUNTING-STOCK-INTEGRATION-VALIDATION.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/implementation/PHASE-4-IMPLEMENTATION-REPORT.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/implementation/PHASE-4-MODULE-INTEGRATION-MATRIX.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/implementation/PHASE-4-PRODUCTION-WORKFLOW-VALIDATION.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/implementation/PHASE-4-PROJECT-TIMESHEET-ATTENDANCE-VALIDATION.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/implementation/PHASE-4-PURCHASE-WORKFLOW-VALIDATION.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/implementation/PHASE-4-SALES-WORKFLOW-VALIDATION.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/implementation/PHASE-4-SECURITY-AND-ACCESS-VERIFICATION.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/implementation/PHASE-4-TEST-AND-REGRESSION-REPORT.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/implementation/PHASE-4-TRYTON-PACKAGE-AND-DEPENDENCY-VERIFICATION.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/implementation/PHASE-5-API-ROUTE-AND-PERMISSION-MATRIX.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/implementation/PHASE-5-AUTHENTICATION-AND-SESSION-VERIFICATION.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/implementation/PHASE-5-BFF-ARCHITECTURE.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/implementation/PHASE-5-FRONTEND-INTEGRATION-REPORT.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/implementation/PHASE-5-IMPLEMENTATION-REPORT.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/implementation/PHASE-5-SECURITY-AND-AUTHORIZATION-REPORT.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/implementation/PHASE-5-TENANT-ISOLATION-VERIFICATION.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/implementation/PHASE-5-TEST-AND-REGRESSION-REPORT.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/implementation/PHASE-5-TRYTON-INTEGRATION-REPORT.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/implementation/PHASE-6-DATABASE-ISOLATION-REPORT.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/implementation/PHASE-6-ENTITLEMENT-AND-SUBSCRIPTION-REPORT.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/implementation/PHASE-6-IMPLEMENTATION-REPORT.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/implementation/PHASE-6-PLATFORM-ADMINISTRATION-REPORT.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/implementation/PHASE-6-SECURITY-AND-RECOVERY-VERIFICATION.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/implementation/PHASE-6-TASK-TENANT-PROVISIONING.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/implementation/PHASE-6-TENANT-LIFECYCLE-VERIFICATION.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/implementation/PHASE-6-TENANT-PROVISIONING-VERIFICATION.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/implementation/PHASE-6-TEST-AND-REGRESSION-REPORT.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/implementation/PHASE-7-DATABASE-INTEGRITY-REPORT.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/implementation/PHASE-7-END-TO-END-TEST-REPORT.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/implementation/PHASE-7-EVIDENCE-AND-DOCUMENTATION-CORRECTION-RECORD.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/implementation/PHASE-7-EXTERNAL-HANDOFF-EXECUTION-GUIDE.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/implementation/PHASE-7-FINAL-CLOSURE-DEPENDENCY-REGISTER.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/implementation/PHASE-7-FINAL-EVIDENCE-INDEX.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/implementation/PHASE-7-FINAL-PROJECT-OWNER-DECISION-PACKAGE.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/implementation/PHASE-7-FINAL-READINESS-ASSESSMENT.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/implementation/PHASE-7-FRONTEND-QUALITY-AND-ACCESSIBILITY-REPORT.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/implementation/PHASE-7-FULL-PASS-EXECUTION-REPORT.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/implementation/PHASE-7-GATE-CLOSURE-MATRIX.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/implementation/PHASE-7-IMPLEMENTATION-REPORT.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/implementation/PHASE-7-MASTER-REMEDIATION-AND-CLOSURE-REPORT.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/implementation/PHASE-7-MULTI-TENANT-SECURITY-REPORT.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/implementation/PHASE-7-OPERATIONAL-APPROVAL-CHECKLIST.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/implementation/PHASE-7-OWASP-AND-API-SECURITY-REPORT.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/implementation/PHASE-7-PERFORMANCE-AND-LOAD-TEST-REPORT.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/implementation/PHASE-7-PROJECT-OWNER-EXTERNAL-ACTION-PLAN.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/implementation/PHASE-7-READINESS-ASSESSMENT.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/implementation/PHASE-7-RELIABILITY-AND-RECOVERY-REPORT.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/implementation/PHASE-7-REMAINING-TECHNICAL-AND-EXTERNAL-READINESS-ACTION-PLAN.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/implementation/PHASE-7-REMEDIATION-EXECUTION-AND-REASSESSMENT-REPORT.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/implementation/PHASE-7-REMEDIATION-REGISTER.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/implementation/PHASE-7-SECURITY-ASSESSMENT-REPORT.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/implementation/PHASE-7-TEST-AUTOMATION-AND-REGRESSION-REPORT.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/implementation/PHASE-7-TEST-EVIDENCE-INDEX.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/implementation/PHASE-7-WCAG-2.1-AA-ACCESSIBILITY-AUDIT.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/implementation/PRODUCTION-READINESS-GATE-CLOSURE-REPORT.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/implementation/PRODUCTION-READINESS-GOVERNANCE-DECISION-PACKAGE.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/implementation/PRODUCTION-READINESS-REMAINING-BLOCKERS.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/implementation/SEC-P7-01-DEPENDENCY-LOCKFILE-AND-AUDIT-REPORT.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/implementation/SECURITY-AND-TENANT-ISOLATION-DESIGN.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/implementation/TB-03-DEDICATED-TIER-PLACEMENT-DESIGN-AND-TEST-PLAN.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/implementation/TB-06-FINAL-STAGING-READINESS-PACKAGE.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/implementation/TB-06-MULTI-WORKER-PGBOUNCER-STAGING-CERTIFICATION.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/implementation/TB-06-SHARED-SESSION-AND-STAGING-VERIFICATION-PLAN.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/implementation/TENANT-PROVISIONING-CONFIGURATION-DECISION-ANALYSIS.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/implementation/TENANT-PROVISIONING-DECISION-BRIEFING.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/implementation/TENANT-PROVISIONING-IMPLEMENTATION-BLUEPRINT.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/implementation/TENANT-PROVISIONING-TECHNICAL-READINESS-REPORT.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/implementation/TESTING-AND-ACCEPTANCE-STRATEGY.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/implementation/TRYTON-8.0-VERSION-AND-PACKAGE-LOCK.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/implementation/TRYTON-DEPENDS-VERIFIED.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/implementation/TRYTON-DEVELOPMENT-ENVIRONMENT.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/implementation/TRYTON-INTEGRATION-AND-API-ARCHITECTURE.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/implementation/TRYTON-MODULE-ACTIVATION-DAG.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/implementation/governance-and-architecture-package/01-PHASE-7-GOVERNANCE-RECONCILIATION.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/implementation/governance-and-architecture-package/02-AUDITED-SUPER-ADMIN-SUPPORT-ACCESS-DESIGN.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/implementation/governance-and-architecture-package/04-MULTI-TENANT-SAAS-ARCHITECTURE.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/implementation/governance-and-architecture-package/05-FRONTEND-REMEDIATION-SPECIFICATION.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/implementation/governance-and-architecture-package/06-PHASE-7-REMEDIATION-CHECKLIST.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/implementation/governance-and-architecture-package/07-PHASE-7-REMEDIATION-PRIORITY-AND-AUTHORIZATION-BRIEF.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/implementation/governance-and-architecture-package/08-PROJECT-OWNER-DECISION-REGISTER.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/implementation/governance-and-architecture-package/README.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/implementation/phase-8-design/CUSTOMER-PORTAL-AND-FRONTEND-UX-SPECIFICATION.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/implementation/phase-8-design/HYBRID-VPS-MARKETPLACE-AND-CATALOGUE-DESIGN.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/implementation/phase-8-design/MULTI-TENANT-DATABASE-AND-TENANT-LIFECYCLE-DESIGN.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/implementation/phase-8-design/PHASE-8-IMPLEMENTATION-ROADMAP-AND-APPROVAL-GATES.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/implementation/phase-8-design/PHASE-8-SAAS-ARCHITECTURE-DESIGN.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/implementation/phase-8-design/SERVICE-MARKETPLACE-AND-SUBSCRIPTION-DESIGN.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/implementation/phase-8-design/SUPER-ADMIN-AUDITED-SUPPORT-ACCESS-DESIGN.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/market-launch/04-GIT-CHANGE-CLASSIFICATION.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Git classification/allowlist governance report |
| `planning/market-launch/05-GIT-COMMIT-ALLOWLISTS.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Git classification/allowlist governance report |
| `planning/market-launch/06-FINAL-EXACT-GIT-ALLOWLIST.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Git classification/allowlist governance report |
| `planning/module-planning/ACTIVATION-DEPENDENCY-GRAPH.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/module-planning/ACTIVATION-LIFECYCLE-STATE-MACHINE.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/module-planning/AUDIT_REPORT_CONTINUATION.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/module-planning/CENTRAL-CONTROL-DB-ENTITLEMENT-SCHEMA.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/module-planning/ENTITLEMENT-MATRIX.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/module-planning/EVIDENCE-STANDARDS.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/module-planning/EVIDENCE-TRACEABILITY-MATRIX.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/module-planning/INDEPENDENT-AUDIT-REPORT.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/module-planning/INDUSTRY-PACKAGE-DEFINITIONS.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/module-planning/INDUSTRY-SPECIFIC-MODULE-PLANNING.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/module-planning/MODULE-ACTIVATION-RULES.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/module-planning/MODULE-DEPENDENCY-MATRIX.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/module-planning/PHASE-4-NEXT-TASK.REPORT.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/module-planning/PROJECT-OWNER-DECISION-BRIEFING-FINAL-VERIFICATION.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/module-planning/PROJECT-OWNER-DECISION-BRIEFING-FINAL.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/module-planning/PROJECT-OWNER-DECISION-PACKAGE-REVISION-REPORT.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/module-planning/PROJECT-OWNER-DECISION-PACKAGE.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/module-planning/RESEARCH-SCOPE-DEFINITION.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/module-planning/TASK-4.3-CLOSURE-RECORD.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/module-planning/TASK-4.4-STEP1-INVESTIGATION-REPORT.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/module-planning/TASK-4.4-STEP1-RECONCILIATION-REPORT.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/module-planning/TASK-4.4-STEP3-SPECIFICATION-PROPOSAL.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/module-planning/VALIDATION-CATALOGUE.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/requirements/BUSINESS-REQUIREMENTS-DOCUMENT.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/requirements/REQUIREMENTS-BASELINE-RECORD.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/requirements/REQUIREMENTS-TRACEABILITY-MATRIX.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/requirements/SOFTWARE-REQUIREMENTS-SPECIFICATION.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `planning/vision/PRODUCT-VISION-AND-SCOPE.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `research/architecture/ADR-003-DECISION-READINESS-REVIEW.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `research/architecture/API-AND-INTEGRATION-ARCHITECTURE-RESEARCH.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `research/architecture/APPLICATION-SERVER-TOPOLOGY-RESEARCH.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `research/architecture/ARCHITECTURE-CONSOLIDATION-AND-CONSISTENCY-REVIEW.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `research/architecture/HIGH-AVAILABILITY-AND-DISASTER-RECOVERY-RESEARCH.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `research/architecture/PHASE-2-INDEPENDENT-ARCHITECTURE-AUDIT.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `research/architecture/PHASE-2-RESEARCH-FREEZE-RECORD.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `research/architecture/SCALABILITY-AND-PERFORMANCE-ARCHITECTURE-RESEARCH.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `research/architecture/SECURITY-ARCHITECTURE-RESEARCH.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `research/architecture/SYSTEM-AND-TENANT-ARCHITECTURE-RESEARCH.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `research/graphify/GRAPHIFY-CAPABILITY-RESEARCH.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |
| `research/industry-research/INDUSTRY-DOMAIN-RESEARCH.md` | untracked | Group D: Governance / Phase 7 Docs | Include | Governance, architecture, or Phase 7 documentation |

## 9. Excluded Files (206 files)

| Exact Path | Git Status | Proposed Group | Decision | Reason |
|---|---|---|---|---|
| `.wrangler/cache/pages.json` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `.wrangler/cache/wrangler-account.json` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `.wrangler/tmp/pages-j1ORix.pid` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `.wrangler/tmp/pages-m6lFwr.pid` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `conf.txt` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `conf_totals.txt` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `edu_conf.txt` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `exec.txt` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `exec_full.txt` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `frontend/out-backup-20261214-204506/404.html` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `frontend/out-backup-20261214-204506/__next.__PAGE__.txt` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `frontend/out-backup-20261214-204506/__next._tree.txt` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `frontend/out-backup-20261214-204506/_next/static/F9jfMK2YdW7Ps40OH024X/_buildManifest.js` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `frontend/out-backup-20261214-204506/_next/static/F9jfMK2YdW7Ps40OH024X/_clientMiddlewareManifest.js` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `frontend/out-backup-20261214-204506/_next/static/F9jfMK2YdW7Ps40OH024X/_ssgManifest.js` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `frontend/out-backup-20261214-204506/_next/static/chunks/0cz1d0mv5g_q7.js` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `frontend/out-backup-20261214-204506/_next/static/chunks/0ltp4nzoj5w0-.css` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `frontend/out-backup-20261214-204506/_next/static/chunks/0wcpf11om-8s9.js` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `frontend/out-backup-20261214-204506/_next/static/chunks/0y5qo-vmos6g_.js` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `frontend/out-backup-20261214-204506/_next/static/chunks/1_xfuugxa39j_.js` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `frontend/out-backup-20261214-204506/_next/static/chunks/1adyq-w1ta6i0.js` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `frontend/out-backup-20261214-204506/_next/static/chunks/1i676i8kqzjro.js` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `frontend/out-backup-20261214-204506/_next/static/chunks/1ljokoir1s8ge.js` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `frontend/out-backup-20261214-204506/_next/static/chunks/1qcly7picwwyu.js` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `frontend/out-backup-20261214-204506/_next/static/chunks/1qw-vsjnqa5x9.js` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `frontend/out-backup-20261214-204506/_next/static/chunks/1uq5fm01_tsc8.js` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `frontend/out-backup-20261214-204506/_next/static/chunks/2d0-ai7xmm6le.js` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `frontend/out-backup-20261214-204506/_next/static/chunks/2qavbj10m3d_a.js` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `frontend/out-backup-20261214-204506/_next/static/chunks/2v879tvogv8m1.js` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `frontend/out-backup-20261214-204506/_next/static/chunks/37bgupos5owls.js` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `frontend/out-backup-20261214-204506/_next/static/chunks/3_m47jfp4xerf.js` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `frontend/out-backup-20261214-204506/_next/static/chunks/turbopack-2lihmh2pdnr2x.js` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `frontend/out-backup-20261214-204506/_not-found.html` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `frontend/out-backup-20261214-204506/_not-found.txt` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `frontend/out-backup-20261214-204506/_not-found/__next._not-found/__PAGE__.txt` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `frontend/out-backup-20261214-204506/_not-found/__next._tree.txt` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `frontend/out-backup-20261214-204506/about.html` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `frontend/out-backup-20261214-204506/about.txt` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `frontend/out-backup-20261214-204506/about/__next.!KHB1YmxpYyk/about/__PAGE__.txt` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `frontend/out-backup-20261214-204506/about/__next._tree.txt` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `frontend/out-backup-20261214-204506/contact.html` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `frontend/out-backup-20261214-204506/contact.txt` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `frontend/out-backup-20261214-204506/contact/__next.!KHB1YmxpYyk/contact/__PAGE__.txt` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `frontend/out-backup-20261214-204506/contact/__next._tree.txt` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `frontend/out-backup-20261214-204506/index.html` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `frontend/out-backup-20261214-204506/index.txt` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `frontend/out-backup-20261214-204506/marketplace.html` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `frontend/out-backup-20261214-204506/marketplace.txt` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `frontend/out-backup-20261214-204506/marketplace/__next.!KHB1YmxpYyk/marketplace/__PAGE__.txt` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `frontend/out-backup-20261214-204506/marketplace/__next._tree.txt` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `frontend/out-backup-20261214-204506/onboarding.html` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `frontend/out-backup-20261214-204506/onboarding.txt` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `frontend/out-backup-20261214-204506/onboarding/__next.!KHB1YmxpYyk/onboarding/__PAGE__.txt` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `frontend/out-backup-20261214-204506/onboarding/__next._tree.txt` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `frontend/out-backup-20261214-204506/pricing.html` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `frontend/out-backup-20261214-204506/pricing.txt` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `frontend/out-backup-20261214-204506/pricing/__next.!KHB1YmxpYyk/pricing/__PAGE__.txt` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `frontend/out-backup-20261214-204506/pricing/__next._tree.txt` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `frontend/out-backup-20261214-204506/products.html` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `frontend/out-backup-20261214-204506/products.txt` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `frontend/out-backup-20261214-204506/products/__next.!KHB1YmxpYyk/products/__PAGE__.txt` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `frontend/out-backup-20261214-204506/products/__next._tree.txt` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `frontend/out-backup-20261214-211000/404.html` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `frontend/out-backup-20261214-211000/__next.__PAGE__.txt` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `frontend/out-backup-20261214-211000/__next._tree.txt` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `frontend/out-backup-20261214-211000/_next/static/3OUFd0xi1vgD22LlxVfG_/_buildManifest.js` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `frontend/out-backup-20261214-211000/_next/static/3OUFd0xi1vgD22LlxVfG_/_clientMiddlewareManifest.js` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `frontend/out-backup-20261214-211000/_next/static/3OUFd0xi1vgD22LlxVfG_/_ssgManifest.js` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `frontend/out-backup-20261214-211000/_next/static/chunks/02a69w3v5kwjn.js` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `frontend/out-backup-20261214-211000/_next/static/chunks/0cz1d0mv5g_q7.js` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `frontend/out-backup-20261214-211000/_next/static/chunks/0hqscjhxe1174.js` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `frontend/out-backup-20261214-211000/_next/static/chunks/0y5qo-vmos6g_.js` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `frontend/out-backup-20261214-211000/_next/static/chunks/0z472mfpkceat.js` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `frontend/out-backup-20261214-211000/_next/static/chunks/1_xfuugxa39j_.js` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `frontend/out-backup-20261214-211000/_next/static/chunks/1_z65bxnrkmqm.js` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `frontend/out-backup-20261214-211000/_next/static/chunks/1fmaerz7gi-7v.css` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `frontend/out-backup-20261214-211000/_next/static/chunks/1i676i8kqzjro.js` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `frontend/out-backup-20261214-211000/_next/static/chunks/1qcly7picwwyu.js` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `frontend/out-backup-20261214-211000/_next/static/chunks/2d0-ai7xmm6le.js` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `frontend/out-backup-20261214-211000/_next/static/chunks/31mslgx1m38_a.js` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `frontend/out-backup-20261214-211000/_next/static/chunks/37bgupos5owls.js` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `frontend/out-backup-20261214-211000/_next/static/chunks/391g20ia3eugr.js` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `frontend/out-backup-20261214-211000/_next/static/chunks/3_m47jfp4xerf.js` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `frontend/out-backup-20261214-211000/_next/static/chunks/3cjtxuudki9q2.js` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `frontend/out-backup-20261214-211000/_next/static/chunks/3xp2gherx7aow.js` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `frontend/out-backup-20261214-211000/_next/static/chunks/3yucknywn-0an.js` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `frontend/out-backup-20261214-211000/_next/static/chunks/turbopack-2lihmh2pdnr2x.js` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `frontend/out-backup-20261214-211000/_not-found.html` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `frontend/out-backup-20261214-211000/_not-found.txt` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `frontend/out-backup-20261214-211000/_not-found/__next._not-found/__PAGE__.txt` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `frontend/out-backup-20261214-211000/_not-found/__next._tree.txt` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `frontend/out-backup-20261214-211000/about.html` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `frontend/out-backup-20261214-211000/about.txt` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `frontend/out-backup-20261214-211000/about/__next.!KHB1YmxpYyk/about/__PAGE__.txt` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `frontend/out-backup-20261214-211000/about/__next._tree.txt` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `frontend/out-backup-20261214-211000/contact.html` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `frontend/out-backup-20261214-211000/contact.txt` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `frontend/out-backup-20261214-211000/contact/__next.!KHB1YmxpYyk/contact/__PAGE__.txt` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `frontend/out-backup-20261214-211000/contact/__next._tree.txt` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `frontend/out-backup-20261214-211000/erp.html` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `frontend/out-backup-20261214-211000/erp.txt` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `frontend/out-backup-20261214-211000/erp/__next.!KHB1YmxpYyk/erp/__PAGE__.txt` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `frontend/out-backup-20261214-211000/erp/__next._tree.txt` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `frontend/out-backup-20261214-211000/index.html` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `frontend/out-backup-20261214-211000/index.txt` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `frontend/out-backup-20261214-211000/login.html` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `frontend/out-backup-20261214-211000/login.txt` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `frontend/out-backup-20261214-211000/login/__next.!KHB1YmxpYyk/login/__PAGE__.txt` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `frontend/out-backup-20261214-211000/login/__next._tree.txt` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `frontend/out-backup-20261214-211000/marketplace.html` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `frontend/out-backup-20261214-211000/marketplace.txt` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `frontend/out-backup-20261214-211000/marketplace/__next.!KHB1YmxpYyk/marketplace/__PAGE__.txt` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `frontend/out-backup-20261214-211000/marketplace/__next._tree.txt` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `frontend/out-backup-20261214-211000/onboarding.html` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `frontend/out-backup-20261214-211000/onboarding.txt` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `frontend/out-backup-20261214-211000/onboarding/__next.!KHB1YmxpYyk/onboarding/__PAGE__.txt` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `frontend/out-backup-20261214-211000/onboarding/__next._tree.txt` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `frontend/out-backup-20261214-211000/portal.html` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `frontend/out-backup-20261214-211000/portal.txt` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `frontend/out-backup-20261214-211000/portal/__next.!KHB1YmxpYyk/portal/__PAGE__.txt` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `frontend/out-backup-20261214-211000/portal/__next._tree.txt` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `frontend/out-backup-20261214-211000/pricing.html` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `frontend/out-backup-20261214-211000/pricing.txt` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `frontend/out-backup-20261214-211000/pricing/__next.!KHB1YmxpYyk/pricing/__PAGE__.txt` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `frontend/out-backup-20261214-211000/pricing/__next._tree.txt` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `frontend/out-backup-20261214-211000/products.html` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `frontend/out-backup-20261214-211000/products.txt` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `frontend/out-backup-20261214-211000/products/__next.!KHB1YmxpYyk/products/__PAGE__.txt` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `frontend/out-backup-20261214-211000/products/__next._tree.txt` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `frontend/out-backup-20261214-211000/register.html` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `frontend/out-backup-20261214-211000/register.txt` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `frontend/out-backup-20261214-211000/register/__next.!KHB1YmxpYyk/register/__PAGE__.txt` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `frontend/out-backup-20261214-211000/register/__next._tree.txt` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `hea_conf.txt` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `industry_tables.txt` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `mfg_head.txt` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `mod_class_table.txt` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `mod_detail.txt` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `mod_details.txt` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `mod_table.txt` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `ngo_conf.txt` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `phases_task42_cu1415_verification.txt` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `phases_task42_ngo_audit.txt` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `phases_task42_retail_audit.txt` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `phases_task42_retail_verification.txt` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `planning/module-planning/apply_corrections.py` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `planning/module-planning/apply_corrections2.py` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `planning/module-planning/apply_corrections3.py` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `planning/module-planning/audit_corrections.py` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `planning/module-planning/debug_content.txt` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `planning/module-planning/dedup_section.txt` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `planning/module-planning/edu_table.txt` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `planning/module-planning/final_corrections.py` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `planning/module-planning/fix_compat.py` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `planning/module-planning/gen_table.txt` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `planning/module-planning/hea_table.txt` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `planning/module-planning/manu_table.txt` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `planning/module-planning/mod_class.txt` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `planning/module-planning/ngo_table.txt` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `planning/module-planning/ret_table.txt` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `planning/module-planning/section83.txt` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `planning/module-planning/ser_table.txt` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `planning/module-planning/val_section.txt` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `python_investigate.py` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `ret_conf.txt` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `sec72.txt` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `sec73.txt` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `sec81.txt` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `sec83.txt` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `sec83_final.txt` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `sec83_full.txt` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `section9.txt` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `task41_modules.txt` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `task41_summary.txt` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `temp_common.txt` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `temp_common2.txt` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `temp_common3.txt` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `temp_common4.txt` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `temp_common5.txt` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `temp_common6.txt` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `temp_gap.txt` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `temp_gap2.txt` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `temp_gap3.txt` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `temp_gap4.txt` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `temp_industry.txt` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `temp_industry10.txt` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `temp_industry11.txt` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `temp_industry12.txt` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `temp_industry2.txt` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `temp_industry3.txt` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `temp_industry4.txt` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `temp_industry5.txt` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `temp_industry6.txt` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `temp_industry7.txt` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `temp_industry8.txt` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `temp_industry9.txt` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `temp_industry_83.txt` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `temp_matrix.txt` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `temp_oq.txt` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `temp_tryton.txt` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `temp_tryton2.txt` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `temp_tryton3.txt` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `temp_tryton_depends.txt` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `temp_tryton_module.txt` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `temp_tryton_s5.txt` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |
| `verify_proposal.py` | untracked | Excluded | Exclude | Generated/scratch, backup, temp .txt, or Python helper script |


