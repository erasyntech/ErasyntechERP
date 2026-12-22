"""Isolated D7 disposable-fixture runner for GATE-5 Tryton DB tests.

Creates a uniquely named disposable PostgreSQL database (`erasyntech_d7_<6hex>`),
initializes Tryton 8.0 modules, runs each Tryton test file in its own process
(per D7 cluster isolation), and drops the disposable database on exit.
"""
from __future__ import annotations

import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

import psycopg
from psycopg import sql

REPO_ROOT = Path(__file__).resolve().parents[1]
ADMIN_DSN = os.environ.get("ERASYNTECH_TEST_PG_DSN", "host=localhost port=5432 dbname=postgres user=postgres")
MODULES = [
    "ir", "res", "user_role", "country", "currency", "party", "bank", "company",
    "product", "account", "account_product", "account_payment", "stock", "stock_lot",
    "account_invoice", "account_invoice_stock", "account_stock_continental",
    "sale", "purchase", "production", "production_routing", "production_work",
    "company_work_time", "timesheet", "project", "attendance",
]
TEST_FILES = [
    "tryton_integration/tests/test_phase3_core_erp.py",
    "tryton_integration/tests/test_phase4_operations.py",
    "tryton_integration/tests/test_oq018_localization_and_currency.py",
    "tryton_integration/tests/test_oq019_tryton_bd_tax.py",
]


def main() -> int:
    python_exe = Path(sys.executable)
    tryton_admin = python_exe.parent / ("trytond-admin.exe" if os.name == "nt" else "trytond-admin")
    db_name = f"erasyntech_d7_{os.urandom(3).hex()}"
    fixture_dir = Path(tempfile.mkdtemp(prefix=f"d7_{db_name}_"))
    data_path = fixture_dir / "tryton_data"
    conf_path = fixture_dir / "trytond.conf"
    pass_path = fixture_dir / ".admin_pass"
    data_path.mkdir(parents=True, exist_ok=True)
    pass_path.write_text("erasyntech_d7_ephemeral_pw", encoding="utf-8")
    conf_path.write_text(
        "[database]\n"
        "uri = postgresql://postgres@localhost:5432/\n"
        f"path = {data_path.as_posix()}\n"
        "[session]\n"
        "super_pwd =\n",
        encoding="utf-8",
    )

    with psycopg.connect(ADMIN_DSN, autocommit=True) as conn:
        conn.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(db_name)))
    print(f"Created disposable DB: {db_name}", flush=True)

    env = os.environ.copy()
    env["TZ"] = "UTC"
    env["TRYTONPASSFILE"] = str(pass_path)
    env["ERASYNTECH_TEST_TRYTON_DB"] = db_name
    env["ERASYNTECH_TEST_TRYTON_CONF"] = str(conf_path)

    rc_overall = 0
    try:
        subprocess.run(
            [str(tryton_admin), "-c", str(conf_path), "-d", db_name, "--all", "--email", "admin@erasyntech.test"],
            cwd=str(REPO_ROOT), env=env, check=True, timeout=180,
        )
        subprocess.run(
            [str(tryton_admin), "-c", str(conf_path), "-d", db_name, "-u", *MODULES, "--activate-dependencies"],
            cwd=str(REPO_ROOT), env=env, check=True, timeout=240,
        )
        for tf in TEST_FILES:
            res = subprocess.run(
                [str(python_exe), "-m", "pytest", tf, "-v", "--tb=short"],
                cwd=str(REPO_ROOT), env=env, timeout=240,
            )
            if res.returncode != 0:
                rc_overall = res.returncode
    finally:
        with psycopg.connect(ADMIN_DSN, autocommit=True) as conn:
            conn.execute(sql.SQL("DROP DATABASE IF EXISTS {} WITH (FORCE)").format(sql.Identifier(db_name)))
            leftover = conn.execute("SELECT datname FROM pg_database WHERE datname LIKE 'erasyntech_d7_%'").fetchall()
        print(f"Dropped {db_name}; residual erasyntech_d7_% DBs: {leftover}", flush=True)
        shutil.rmtree(fixture_dir, ignore_errors=True)
    return rc_overall


if __name__ == "__main__":
    raise SystemExit(main())
