# SEC-P7-01 — Frontend Dependency Lockfile and Audit Report

**Date:** 2026-12-04  
**Gate:** `SEC-P7-01`  
**Status:** **`CLOSED`**  
**Package Manager:** `pnpm` `11.17.0` (`Node v26.5.0`)

---

## 1. Package Manager & Lockfile Verification

Inspection of `frontend/` established that **pnpm** is the project's actual package manager (`frontend/pnpm-lock.yaml` and `frontend/pnpm-workspace.yaml` were already present). Attempting `npm install --package-lock-only` failed with `EUNSUPPORTEDPROTOCOL` on `workspace:*` entries.

- Fixed placeholder `allowBuilds.esbuild` in [`frontend/pnpm-workspace.yaml`](file:///d:/Erasyntech-ERP/frontend/pnpm-workspace.yaml) (`esbuild: true`).
- Ran `pnpm install --frozen-lockfile` in `frontend/`: **exited `0`** (`Lockfile is up to date`, `Done in 1.3s`).
- Updated [`.github/workflows/ci.yml`](file:///d:/Erasyntech-ERP/.github/workflows/ci.yml) to run `pnpm install --frozen-lockfile`, `pnpm audit --prod`, `pnpm run typecheck`, `pnpm run lint`, `pnpm test`, and `pnpm run build`.

## 2. Dependency Audit Results

### Production Dependencies (`pnpm audit --prod`)
- Result: **`No known vulnerabilities found`** (`PROD_AUDIT_EXIT=0`).

### Full Dependency Tree (`pnpm audit`, including `devDependencies`)
- Result: **5 vulnerabilities found** (`2` critical, `3` moderate), **all strictly in `devDependencies`** (`vitest` test runner, not bundled into production Next.js output):

| Package | Installed / Path | Vulnerable Range | Severity | Direct / Transitive | Patched Version | Compatibility Impact & Recommendation |
|---|---|---|---|---|---|---|
| `tinypool` | `.>vitest>tinypool` | `<=2.1.0` | **Critical** | Transitive (`devDependencies`) | `>=2.1.1` | Requires `vitest` major upgrade (`3.x -> 4.x`); not shipped in production bundle |
| `tinypool` | `.>vitest>tinypool` | `<2.1.2` | **Critical** | Transitive (`devDependencies`) | `>=2.1.2` | Same as above (`GHSA-85c8-ppgw-ccpr`) |
| `vitest` | `.>vitest` | `>=2.1.0 <4.1.11` | **Moderate** | Direct (`devDependencies`) | `>=4.1.11` | Major version upgrade (`3.2.7 -> 4.x`); schedule planned `vitest` 4.x upgrade (`GHSA-82fw-gwwq-j7x9`) |
| `@vitest/mocker` | `.>vitest>@vitest/mocker` | `>=2.1.0 <4.1.11` | **Moderate** | Transitive (`devDependencies`) | `>=4.1.11` | Same as above (`GHSA-82fw-gwwq-j7x9`) |
| `@vitest/mocker` | `.>vitest>@vitest/mocker` | `>=2.1.0-beta.7 <4.1.12` | **Moderate** | Transitive (`devDependencies`) | `>=4.1.12` | Same as above (`GHSA-qxg6-89mg-rqv8`) |

## 3. Frontend Build & Test Retest Evidence

- `npx tsc --noEmit`: **0 errors**
- `npx eslint .`: **0 errors**
- `npx vitest run`: **10 passed** (`2` test files, `2.48s`)
- `npx next build`: **17/17 routes built** (`0` errors)
