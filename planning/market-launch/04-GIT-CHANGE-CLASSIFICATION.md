# Safe Git Change Classification Report

**Date:** 2026-12-14  
**Branch:** `chore/phase7-ci-baseline` (latest commit: `4712d33`)  
**Total Uncommitted / Untracked Entries:** 206  
**Mode:** Read-Only Inspection (no staging, commits, resets, or edits to tracked files)

---

## 1. Exact File Counts by Category

| Category | Count | Notes |
|---|---|---|
| **Planning / Governance / Audit Docs** | 77 | `planning/`, `research/`, `AUDIT-*`, `PHASE_4_*`, `WORKSTREAM-*`, `AGENTS.md`, `CLAUDE.md` |
| **Generated / Scratch / Temp Files** | 60 | `temp_*.txt`, `conf*.txt`, `mod_*.txt`, `industry_tables.txt`, `exec*.txt`, `sec*.txt`, `verify_proposal.py`, `python_investigate.py` |
| **Backend / BFF** | 15 | `bff/erasyntech_bff/*` and `bff/tests/*` (M2-1.x asset/inventory APIs, auth, adapter) |
| **Website / Marketing** | 14 | `frontend/src/app/(public)/*`, `page.tsx`, `PublicShell.tsx`, `ComingSoonPage.tsx`, `i18n/messages.ts`, `build-static.mjs`, `coming-soon.test.tsx`, `planning/market-launch/*` |
| **CMS** | 13 | `platform/erasyntech_control/cms*`, `bff/erasyntech_bff/cms_routes.py`, `frontend/src/components/cms/*`, `frontend/src/app/(admin)/admin/cms/`, `cms-m1.test.tsx` |
| **ERP Core / Phase 7** | 13 | `frontend/src/app/layout.tsx`, `globals.css`, `Topbar.tsx`, `bff-client.ts`, `proxy.ts`, `platform/tests/test_disaster_recovery.py`, etc. |
| **Configuration / Infrastructure** | 8 | `deploy/staging/*`, `frontend/next.config.ts`, `frontend/package.json`, `scripts/oq017_pitr_drill.py`, `tryton_integration/trytond.conf.template` |
| **Inqilab Inventory (Accepted M2-1.1–M2-2.0)** | 3 | `frontend/src/app/(app)/workspace/inqilab/*`, `frontend/src/components/inqilab/*`, `tryton-modules/inqilab_asset/`, `inqilab-workspace.test.tsx` |
| **Sensitive / Tooling State Risk** | 3 | `.wrangler/` (MUST NOT commit), `bff/.env.example` (template), `WORKSTREAM-B-CI-COORDINATION-AND-SECRET-MANAGEMENT.md` (doc) |
| **Total** | **206** | |

---

## 2. High-Risk Files & Files That Must NOT Be Committed
- **MUST NOT COMMIT**:
  - `.wrangler/` — Local Cloudflare Wrangler state/cache directory. Add to `.gitignore`.
  - **60 Generated / Scratch files** in repo root (`temp_*.txt`, `conf*.txt`, `edu_conf.txt`, `hea_conf.txt`, `ngo_conf.txt`, `ret_conf.txt`, `mfg_head.txt`, `mod_*.txt`, `industry_tables.txt`, `exec*.txt`, `sec*.txt`, `section9.txt`, `task41_*.txt`, `phases_task42_*.txt`, `verify_proposal.py`, `python_investigate.py`) — move to archive/scratch or delete only with explicit PO approval; do not commit to `main`.
- **Possible Secrets (Names Only)**:
  - `bff/.env.example` — Template only (contains variable names, no live secrets).
  - No `.env`, `.env.local`, or `.admin_pass` files appeared in `git status` (already gitignored).

---

## 3. Existing Accepted Work That Must Be Preserved
- **Inqilab Inventory M2-1.1 through M2-2.0**:
  - `frontend/src/app/(app)/workspace/`
  - `frontend/src/components/inqilab/`
  - `frontend/src/__tests__/inqilab-workspace.test.tsx`
  - `tryton-modules/inqilab_asset/`
  - `bff/erasyntech_bff/asset_*.py` & `bff/tests/test_m2_1_*.py`

---

## 4. Recommended Commit Grouping & Branch Strategy
Do **not** commit all 206 entries in one monolithic commit. Split into clean, reviewable branches/commits from a clean base:
1. **Commit Group 1 (`feat/public-website-launch`)**: Website / Marketing files (`page.tsx`, `layout.tsx`, `PublicShell.tsx`, `ComingSoonPage.tsx`, `i18n/messages.ts`, `build-static.mjs`, `coming-soon.test.tsx`, `planning/market-launch/*`).
2. **Commit Group 2 (`feat/inqilab-m2-workspace`)**: Accepted Inqilab M2-1.1–M2-2.0 frontend, BFF, and Tryton module files.
3. **Commit Group 3 (`feat/cms-m1-foundation`)**: CMS repository, BFF routes, admin UI, and CMS tests.
4. **Commit Group 4 (`chore/phase7-governance-docs`)**: `planning/`, `research/`, `AUTH-1`, `WORKSTREAM-*` docs.
5. **Cleanup (Separate PO Approval)**: Remove or gitignore `.wrangler/` and the 60 root `temp_*` / scratch files.

---

## 5. Safe Push Readiness Verdict
- **VERDICT: NOT READY FOR BULK PUSH**
- The current working tree mixes 4+ distinct workstreams (Public Website, Inqilab M2, CMS M1, Phase 7/Governance) alongside 60 temporary scratch files and `.wrangler/`.
- **Next Step**: Project Owner approval to (a) gitignore `.wrangler/` and clean up root scratch files, and (b) stage/commit **Commit Group 1 (Public Website)** on a dedicated branch.
