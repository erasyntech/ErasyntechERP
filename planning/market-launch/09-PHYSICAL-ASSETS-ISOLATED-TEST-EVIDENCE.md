# Physical Assets Isolated Test Evidence

**Date:** 2026-12-14  
**Branch:** `chore/phase7-ci-baseline` | **HEAD:** `3eaa05b`  
**Scope:** Documentation-only evidence record for `bff/tests/test_m2_1_2_physical_assets.py`.

---

## 1. Test Command
```bash
PYTHONPATH=platform:bff .venv-tryton-linux/bin/pytest -v bff/tests/test_m2_1_2_physical_assets.py
```

## 2. Result
- **6 passed**
- **0 failed**
- **0 skipped**
- **0 errors**
- **Duration:** `101.22 seconds`

## 3. Environment
- **OS / Runtime:** WSL `Ubuntu-ERP`
- **Python:** `3.11.9` (`.venv-tryton-linux`)
- **Tryton:** `8.0.15`
- **Database:** Disposable SQLite database using `tmp_path_factory.mktemp("m2_1_2")`

## 4. Findings
1. The earlier five `KeyError: 'currency.currency'` setup errors occurred only in a broader shared `pytest` process.
2. All six Physical Assets tests passed when executed in an isolated `pytest` process.
3. No persistent, Supabase, or Control Plane database was accessed.
4. Process-global Tryton state collision remains a likely explanation, not a conclusively reproduced root cause.
5. No application defect has been established.
6. Accepted and frozen M2-1.2 source and test files remain unchanged.
