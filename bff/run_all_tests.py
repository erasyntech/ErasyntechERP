"""Grouped BFF test runner with process isolation per Tryton backend.

Why: ``trytond.backend.Database`` is bound once per Python process, from the
``database.uri`` scheme in effect when ``trytond.backend`` is first imported
(``config.update_etc()`` later does not rebind it). Live-PostgreSQL fixtures
(``TrytonAdapter(tryton-dev/trytond.conf).ensure_started()``) therefore lock
the PostgreSQL backend for the whole process, and any SQLite fixture running
afterwards in the same process talks to PostgreSQL with a sqlite-derived
conninfo (no user/host -> libpq defaults to the OS username).

Additionally, multiple SQLite test *files* cannot share one process with the
current fixtures: ``trytond.tests.test_tryton.DB_NAME`` is frozen at first
import, while each file activates modules under its own db_name, so the
second file's ``Pool(db_name)`` is empty (observed:
``KeyError: 'currency.currency'``). Each Tryton test file therefore runs in
its own pytest subprocess. Backend-neutral files (no Tryton backend
initialization; stub/fake adapters only) share one process.

Never run SQLite and PostgreSQL Tryton tests in the same Python process.

Groups (19 files, 151 tests):
  sqlite       disposable SQLite Tryton DBs, one subprocess per file (37)
  postgres     live PostgreSQL Tryton (tryton-dev config), one subprocess
               per file (23)
  neutral      backend-neutral tests, one shared subprocess (74)
  entitlement  PostgreSQL control-plane integration tests; skip unless
               ERASYNTECH_TEST_PG_DSN is set (17)

Usage (from this directory):
  python run_all_tests.py                 # all groups
  python run_all_tests.py sqlite neutral  # selected groups
  python run_all_tests.py -- -x           # pass extra pytest args after --
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

BFF_DIR = Path(__file__).resolve().parent
TESTS_DIR = BFF_DIR / "tests"

# Each invocation is a list of test files run in ONE pytest subprocess.
GROUPS: dict[str, list[list[str]]] = {
    "sqlite": [
        ["test_disposable_tryton_auth.py"],
        ["test_m2_1_2_physical_assets.py"],
        ["test_m2_1_3_asset_assignments.py"],
        ["test_m2_1_4_asset_maintenance.py"],
        ["test_m2_1_5_asset_reports.py"],
        ["test_m2_1_6_asset_attachments.py"],
        ["test_m2_1_consumable_inventory.py"],
    ],
    "postgres": [
        ["test_bff_security_and_tryton.py"],
        ["test_oq013_totp_mfa.py"],
        ["test_phase6_multitenant_platform.py"],
        ["test_phase7_security_and_reliability.py"],
    ],
    "neutral": [
        [
            "test_auth_me_and_inqilab_access.py",
            "test_cms_m1.py",
            "test_cms_runtime_wiring.py",
            "test_media_scanner.py",
            "test_phase7_closure_security.py",
            "test_task66a_hosted_app.py",
            "test_tb06_multiworker_shared_state.py",
        ],
    ],
    "entitlement": [
        ["test_inqilab_asset_entitlement.py"],
    ],
}

GROUP_ORDER = ["neutral", "sqlite", "postgres", "entitlement"]


def main(argv: list[str]) -> int:
    extra: list[str] = []
    if "--" in argv:
        sep = argv.index("--")
        extra = argv[sep + 1 :]
        argv = argv[:sep]
    selected = argv or GROUP_ORDER
    unknown = [name for name in selected if name not in GROUPS]
    if unknown:
        print(f"Unknown group(s): {unknown}. Known: {sorted(GROUPS)}")
        return 2

    results: list[tuple[str, str, int]] = []
    for group in GROUP_ORDER:
        if group not in selected:
            continue
        for invocation in GROUPS[group]:
            label = ", ".join(invocation)
            print(f"\n=== [{group}] {label} ===", flush=True)
            cmd = [
                sys.executable,
                "-m",
                "pytest",
                *[str(TESTS_DIR / name) for name in invocation],
                "-q",
                "--tb=short",
                *extra,
            ]
            completed = subprocess.run(cmd, cwd=BFF_DIR)
            results.append((group, label, completed.returncode))

    print("\n=== Summary ===")
    failed = 0
    for group, label, code in results:
        status = "PASS" if code == 0 else f"FAIL (exit {code})"
        if code != 0:
            failed += 1
        print(f"{status:>12}  [{group}] {label}")
    print(f"{len(results) - failed}/{len(results)} invocations passed")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
