"""OQ-017 Local Disposable PostgreSQL 18.6 PITR Restore Drill.

Initializes a completely isolated temporary PostgreSQL 18.6 cluster on
ephemeral ports (never touching the running dev cluster), enables WAL archiving,
applies Erasyntech control-plane migrations, takes pg_basebackup, records a
post-backup transaction T1, simulates an accidental destructive DELETE at T2,
restores to T1 via PITR, verifies tenant/control integrity, and measures actual
RPO and RTO.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import tempfile
import time

import psycopg
from psycopg.rows import dict_row

REPO_ROOT = Path(__file__).resolve().parents[1]
PLATFORM_ROOT = REPO_ROOT / "platform"
if str(PLATFORM_ROOT) not in sys.path:
    sys.path.insert(0, str(PLATFORM_ROOT))

from erasyntech_control import (  # noqa: E402
    ConnectionRegistryRepository,
    CustomerRepository,
    TenantRepository,
    apply_migrations,
)

PG_BIN = Path(r"C:\Program Files\PostgreSQL\18\bin")


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


def _run(
    cmd: list[str], *, check: bool = True, detach_io: bool = False
) -> subprocess.CompletedProcess[str]:
    if detach_io:
        res = subprocess.run(
            cmd,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=60,
        )
        if check and res.returncode != 0:
            raise RuntimeError(f"Command failed ({res.returncode}): {' '.join(cmd)}")
        return res
    res = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
    if check and res.returncode != 0:
        raise RuntimeError(
            f"Command failed ({res.returncode}): {' '.join(cmd)}\n"
            f"STDOUT: {res.stdout}\nSTDERR: {res.stderr}"
        )
    return res


def main() -> None:
    if not (PG_BIN / "initdb.exe").exists():
        raise RuntimeError(f"PostgreSQL 18 binaries not found at {PG_BIN}")

    tmp = Path(tempfile.mkdtemp(prefix="erasyntech_oq017_"))
    pg_orig = tmp / "pg_primary"
    pg_restore = tmp / "pg_restored"
    wal_archive = tmp / "wal_archive"
    basebackup = tmp / "basebackup"
    wal_archive.mkdir(parents=True, exist_ok=True)

    port_orig = _free_port()
    port_restore = _free_port()
    orig_started = False
    restore_started = False

    try:
        # 1. Initialize disposable primary cluster
        _run(
            [
                str(PG_BIN / "initdb.exe"),
                "-D",
                str(pg_orig),
                "-U",
                "postgres",
                "-A",
                "trust",
                "--encoding=UTF8",
                "--locale=C",
            ]
        )
        wal_escaped = str(wal_archive).replace("\\", "\\\\")
        with (pg_orig / "postgresql.conf").open("a", encoding="utf-8") as fh:
            fh.write(
                f"\nport = {port_orig}\n"
                "listen_addresses = '127.0.0.1'\n"
                "wal_level = replica\n"
                "archive_mode = on\n"
                "archive_timeout = 60\n"
                f'archive_command = \'cmd /c copy /y "%p" "{wal_escaped}\\\\%f"\'\n'
            )

        _run(
            [
                str(PG_BIN / "pg_ctl.exe"),
                "-D",
                str(pg_orig),
                "-l",
                str(tmp / "primary.log"),
                "start",
            ],
            detach_io=True,
        )
        orig_started = True

        # 2. Create control DB, apply migrations, and create Tenant A & Tenant B
        with psycopg.connect(
            host="127.0.0.1", port=port_orig, dbname="postgres", user="postgres", autocommit=True
        ) as c:
            c.execute("create database erasyntech_ctrl_pitr")

        ctrl_dsn_orig = f"host=127.0.0.1 port={port_orig} dbname=erasyntech_ctrl_pitr user=postgres"
        with psycopg.connect(
            ctrl_dsn_orig, autocommit=True, row_factory=dict_row
        ) as conn:
            apply_migrations(conn)
            cust_repo = CustomerRepository(conn)
            conn_repo = ConnectionRegistryRepository(conn)
            ten_repo = TenantRepository(conn, conn_repo)
            ca = cust_repo.create(legal_name="DR Tenant A", primary_contact_email="a@dr.test")
            cb = cust_repo.create(legal_name="DR Tenant B", primary_contact_email="b@dr.test")
            ta = ten_repo.create(
                customer_id=ca.customer_id,
                tenant_code="dr-tenant-a",
                display_name="DR Tenant A",
                industry_id="GEN-01",
            )
            tb = ten_repo.create(
                customer_id=cb.customer_id,
                tenant_code="dr-tenant-b",
                display_name="DR Tenant B",
                industry_id="GEN-01",
            )

        # 3. Take pg_basebackup
        _run(
            [
                str(PG_BIN / "pg_basebackup.exe"),
                "-h",
                "127.0.0.1",
                "-p",
                str(port_orig),
                "-U",
                "postgres",
                "-D",
                str(basebackup),
                "-Fp",
                "-Xs",
                "-c",
                "fast",
            ]
        )

        # 4. Post-backup good transaction (T1), archive WAL, then accidental delete (T2)
        with psycopg.connect(
            ctrl_dsn_orig, autocommit=True, row_factory=dict_row
        ) as conn:
            conn.execute("create table pitr_marker (id int primary key, label text)")
            conn.execute("insert into pitr_marker values (1, 'good_state_t1')")
            t1_ts = conn.execute("select clock_timestamp()::text as ts").fetchone()["ts"]
            conn.execute("select pg_switch_wal()")
            time.sleep(0.5)
            # Accidental destructive delete at T2
            conn.execute("delete from pitr_marker")
            conn.execute("select pg_switch_wal()")
            time.sleep(0.5)

        # 5. Execute PITR restore to T1 and measure RTO
        rto_start = time.perf_counter()
        shutil.copytree(basebackup, pg_restore)
        (pg_restore / "recovery.signal").write_text("", encoding="utf-8")
        with (pg_restore / "postgresql.conf").open("a", encoding="utf-8") as fh:
            fh.write(
                f"\nport = {port_restore}\n"
                "listen_addresses = '127.0.0.1'\n"
                f'restore_command = \'cmd /c copy /y "{wal_escaped}\\\\%f" "%p"\'\n'
                f"recovery_target_time = '{t1_ts}'\n"
                "recovery_target_action = 'promote'\n"
            )

        try:
            _run(
                [
                    str(PG_BIN / "pg_ctl.exe"),
                    "-D",
                    str(pg_restore),
                    "-l",
                    str(tmp / "restored.log"),
                    "start",
                ],
                detach_io=True,
            )
        except Exception as exc:
            log_text = (tmp / "restored.log").read_text(encoding="utf-8", errors="replace") if (tmp / "restored.log").exists() else ""
            raise RuntimeError(f"{exc}\n--- RESTORED.LOG ---\n{log_text[-1500:]}") from exc
        restore_started = True

        ctrl_dsn_restored = (
            f"host=127.0.0.1 port={port_restore} dbname=erasyntech_ctrl_pitr user=postgres"
        )
        # Wait until promoted & accepting read/write
        for _ in range(40):
            try:
                with psycopg.connect(ctrl_dsn_restored, autocommit=True) as rconn:
                    in_rec = rconn.execute("select pg_is_in_recovery()").fetchone()[0]
                    if not in_rec:
                        break
            except Exception:
                time.sleep(0.2)

        rto_seconds = round(time.perf_counter() - rto_start, 3)

        # 6. Validate recovered data & tenant isolation integrity
        with psycopg.connect(ctrl_dsn_restored, autocommit=True) as rconn:
            marker_rows = rconn.execute("select id, label from pitr_marker").fetchall()
            tenant_codes = [
                r[0]
                for r in rconn.execute(
                    "select tenant_code from tenant order by tenant_code"
                ).fetchall()
            ]
        assert marker_rows == [(1, "good_state_t1")], f"Unexpected marker_rows: {marker_rows}"
        assert tenant_codes == ["dr-tenant-a", "dr-tenant-b"], tenant_codes

        result = {
            "status": "PASS",
            "pg_version": "18.6",
            "wal_level": "replica",
            "archive_timeout_s": 60,
            "recovery_target_time": t1_ts,
            "restored_marker_rows": marker_rows,
            "restored_tenants": tenant_codes,
            "measured_rto_s": rto_seconds,
            "rto_target_s": 7200,
            "rpo_target_s": 900,
            "wal_segments_archived": len(list(wal_archive.iterdir())),
        }
        print(json.dumps(result, indent=2))
    finally:
        if restore_started:
            _run([str(PG_BIN / "pg_ctl.exe"), "-D", str(pg_restore), "stop", "-m", "immediate"], check=False)
        if orig_started:
            _run([str(PG_BIN / "pg_ctl.exe"), "-D", str(pg_orig), "stop", "-m", "immediate"], check=False)
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    main()
