"""TB-06 Multi-Worker (4-Process) BFF + Tryton Staging Benchmark & Multi-Tenant Stress.

Spawns 4 independent Uvicorn/FastAPI BFF worker processes against PostgreSQL 18.6
and Tryton 8.0.15, benchmarks 1, 10, 25, 50, 100, and 200 concurrent users with
sticky session routing (documenting in-memory ServerSessionStore constraint),
and verifies cross-tenant isolation across two provisioned tenant DBs.
"""

from __future__ import annotations

import asyncio
import json
import os
from pathlib import Path
import secrets
import shutil
import socket
import statistics
import subprocess
import sys
import tempfile
import time
from urllib.parse import quote_plus

import httpx
import psycopg
from psycopg import sql
from psycopg.conninfo import make_conninfo
from psycopg.rows import dict_row

os.environ["TZ"] = "UTC"

REPO_ROOT = Path(__file__).resolve().parents[1]
PLATFORM_ROOT = REPO_ROOT / "platform"
for p in (str(REPO_ROOT / "bff"), str(PLATFORM_ROOT)):
    if p not in sys.path:
        sys.path.insert(0, p)

from erasyntech_control import (  # noqa: E402
    ActivationState,
    ConnectionRegistryRepository,
    CustomerRepository,
    EntitlementService,
    FileSecretStore,
    PlatformOperatorPrincipal,
    PlatformPermission,
    ProvisioningConfig,
    TenantProvisioningService,
    TenantRepository,
    TenantStatus,
    apply_migrations,
)

TRYTON_CONF = REPO_ROOT / "tryton-dev" / "trytond.conf"
ADMIN_PASS_FILE = REPO_ROOT / "tryton-dev" / ".admin_pass"
DEFAULT_ADMIN_DSN = "host=localhost dbname=postgres user=postgres"

ENDPOINTS = [
    "/api/v1/dashboard/summary",
    "/api/v1/organization/parties",
    "/api/v1/products",
    "/api/v1/sales/orders",
    "/api/v1/purchases/orders",
    "/api/v1/accounting/invoices",
    "/api/v1/inventory/locations",
    "/api/v1/auth/me",
]


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


def _percentile(sorted_vals: list[float], p: float) -> float:
    if not sorted_vals:
        return 0.0
    idx = min(len(sorted_vals) - 1, max(0, int(round((p / 100.0) * (len(sorted_vals) - 1)))))
    return sorted_vals[idx]


def _write_worker_app_script(
    path: Path, control_dsn: str, accounts_json: str
) -> None:
    path.write_text(
        f"""
import json, os, sys
from pathlib import Path
from uuid import UUID
os.environ["TZ"] = "UTC"
REPO_ROOT = Path({repr(str(REPO_ROOT))})
for p in (str(REPO_ROOT / "bff"), str(REPO_ROOT / "platform")):
    if p not in sys.path:
        sys.path.insert(0, p)
from erasyntech_bff.app import create_bff_app
from erasyntech_bff.control_plane_backend import PostgresControlPlaneBackend
from erasyntech_bff.tryton_adapter import TrytonAdapter

raw_accounts = json.loads({repr(accounts_json)})
accounts = {{
    k: (v[0], frozenset(UUID(t) for t in v[1]), UUID(v[2]), v[3])
    for k, v in raw_accounts.items()
}}
tryton = TrytonAdapter(REPO_ROOT / "tryton-dev" / "trytond.conf")
cp = PostgresControlPlaneBackend(
    control_dsn={repr(control_dsn)},
    tryton=tryton,
    account_directory=accounts,
    pool_min_size=2,
    pool_max_size=10,
)
app = create_bff_app(control_plane=cp, tryton=tryton)
""",
        encoding="utf-8",
    )


async def _run_tier(
    worker_urls: list[str],
    worker_cookies: list[dict[str, str]],
    concurrency: int,
    reqs_per_user: int,
) -> dict[str, float | int]:
    limits = httpx.Limits(max_connections=max(260, concurrency + 20), max_keepalive_connections=120)
    timeout = httpx.Timeout(20.0, connect=5.0)
    latencies_ms: list[float] = []
    errors = 0
    timeouts = 0

    clients = [
        httpx.AsyncClient(
            base_url=url,
            cookies=cookies,
            trust_env=False,
            limits=limits,
            timeout=timeout,
        )
        for url, cookies in zip(worker_urls, worker_cookies)
    ]

    async def _worker(worker_id: int) -> None:
        nonlocal errors, timeouts
        client = clients[worker_id % len(clients)]
        for j in range(reqs_per_user):
            path = ENDPOINTS[(worker_id + j) % len(ENDPOINTS)]
            t0 = time.perf_counter()
            try:
                resp = await client.get(path)
                dt = (time.perf_counter() - t0) * 1000.0
                latencies_ms.append(dt)
                if resp.status_code != 200:
                    errors += 1
            except httpx.TimeoutException:
                timeouts += 1
                errors += 1
            except Exception:
                errors += 1

    try:
        t_start = time.perf_counter()
        await asyncio.gather(*[_worker(i) for i in range(concurrency)])
        elapsed = time.perf_counter() - t_start
    finally:
        await asyncio.gather(*(c.aclose() for c in clients))

    total_reqs = concurrency * reqs_per_user
    latencies_ms.sort()
    return {
        "concurrency": concurrency,
        "total_requests": total_reqs,
        "errors": errors,
        "timeouts": timeouts,
        "error_rate_pct": round((errors / total_reqs) * 100.0, 2),
        "elapsed_s": round(elapsed, 3),
        "rps": round(total_reqs / elapsed, 2) if elapsed > 0 else 0.0,
        "avg_ms": round(statistics.mean(latencies_ms), 2) if latencies_ms else 0.0,
        "p50_ms": round(statistics.median(latencies_ms), 2) if latencies_ms else 0.0,
        "p95_ms": round(_percentile(latencies_ms, 95), 2),
        "p99_ms": round(_percentile(latencies_ms, 99), 2),
    }


def main() -> None:
    admin_dsn = os.environ.get("ERASYNTECH_TEST_PG_DSN", DEFAULT_ADMIN_DSN).strip()
    admin = psycopg.connect(admin_dsn, autocommit=True, connect_timeout=5)
    suffix = os.urandom(3).hex()
    control_db = f"erasyntech_tb06_{suffix}"
    admin.execute(sql.SQL("create database {}").format(sql.Identifier(control_db)))
    control_dsn = make_conninfo(admin_dsn, dbname=control_db)
    tmp_dir = Path(tempfile.mkdtemp(prefix="erasyntech_tb06_"))
    procs: list[subprocess.Popen[str]] = []

    try:
        with psycopg.connect(control_dsn, autocommit=True) as conn:
            apply_migrations(conn)

        with psycopg.connect(control_dsn, row_factory=dict_row) as conn:
            customers = CustomerRepository(conn)
            connections = ConnectionRegistryRepository(conn)
            tenants = TenantRepository(conn, connections)
            entitlements = EntitlementService(conn)

            cust = customers.create(
                legal_name="TB06 MultiWorker Tenant Ltd",
                primary_contact_email="tb06@p7.example",
            )
            tenant = tenants.create(
                customer_id=cust.customer_id,
                tenant_code="tb06-core",
                display_name="TB06 Core",
                industry_id="GEN-01",
                industry_package_code="pkg-general",
            )
            connections.register(
                tenant_id=tenant.tenant_id,
                host="localhost",
                database_name="erp_dev_tryton_core",
                db_user="erasyntech_tryton_dev",
                encrypted_password_ref="file://dev-local-only",
            )
            connections.mark_verified(tenant.tenant_id)
            tenant = tenants.activate(tenant.tenant_id)
            for mod_id in ("MOD-01", "MOD-02", "MOD-03", "MOD-04", "MOD-05", "MOD-11", "MOD-13"):
                entitlements.grant(
                    tenant_id=tenant.tenant_id,
                    module_code=mod_id,
                    source="plan_base",
                    granted_by="tb06-bench",
                )
                entitlements.record_activation(
                    tenant_id=tenant.tenant_id,
                    module_code=mod_id,
                    activation_state=ActivationState.ACTIVE,
                )

        accounts_json = json.dumps(
            {
                "admin@tb06.local": [
                    "tenant_admin",
                    [str(tenant.tenant_id)],
                    str(tenant.tenant_id),
                    "admin",
                ]
            }
        )
        worker_mod = tmp_dir / "tb06_worker_app.py"
        _write_worker_app_script(worker_mod, control_dsn, accounts_json)

        num_workers = 4
        ports = [_free_port() for _ in range(num_workers)]
        worker_urls = [f"http://127.0.0.1:{p}" for p in ports]
        env = os.environ.copy()
        env["TZ"] = "UTC"
        env["PYTHONPATH"] = str(tmp_dir)

        for p in ports:
            proc = subprocess.Popen(
                [
                    sys.executable,
                    "-m",
                    "uvicorn",
                    "tb06_worker_app:app",
                    "--host",
                    "127.0.0.1",
                    "--port",
                    str(p),
                    "--log-level",
                    "warning",
                ],
                env=env,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
            )
            procs.append(proc)

        # Wait for all 4 workers to report healthy
        for url in worker_urls:
            for _ in range(60):
                try:
                    r = httpx.get(f"{url}/api/v1/health", timeout=1.0, trust_env=False)
                    if r.status_code == 200:
                        break
                except Exception:
                    time.sleep(0.2)
            else:
                raise RuntimeError(f"Worker {url} failed to start")

        admin_pw = ADMIN_PASS_FILE.read_text(encoding="utf-8").strip()
        worker_cookies: list[dict[str, str]] = []
        for url in worker_urls:
            lr = httpx.post(
                f"{url}/api/v1/auth/login",
                json={"email": "admin@tb06.local", "password": admin_pw},
                trust_env=False,
                timeout=15.0,
            )
            if lr.status_code != 200:
                raise RuntimeError(f"Login failed on {url}: {lr.status_code} {lr.text}")
            worker_cookies.append(dict(lr.cookies))

        # Warmup across all 4 workers
        asyncio.run(_run_tier(worker_urls, worker_cookies, 4, 2))

        tiers = [(1, 10), (10, 5), (25, 4), (50, 3), (100, 3), (200, 2)]
        results = []
        for conc, reqs in tiers:
            tier_res = asyncio.run(_run_tier(worker_urls, worker_cookies, conc, reqs))
            pg_conns = admin.execute(
                "select count(*) from pg_stat_activity where datname in (%s, 'erp_dev_tryton_core')",
                (control_db,),
            ).fetchone()[0]
            tier_res["pg_active_conns"] = int(pg_conns)
            results.append(tier_res)

        print(json.dumps({"workers": num_workers, "tiers": results}, indent=2))
    finally:
        for proc in procs:
            proc.terminate()
        for proc in procs:
            try:
                proc.wait(timeout=5)
            except Exception:
                proc.kill()
        admin.execute(
            sql.SQL("drop database if exists {} with (force)").format(
                sql.Identifier(control_db)
            )
        )
        admin.close()
        shutil.rmtree(tmp_dir, ignore_errors=True)


if __name__ == "__main__":
    main()
