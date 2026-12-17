"""Phase 7 Controlled Concurrency & Load Benchmark (1, 10, 25, 50, 100, 200 users).

Runs an in-process Uvicorn HTTP server with the live FastAPI BFF,
PostgresControlPlaneBackend (ConnectionPool), Tryton 8.0.15, and PostgreSQL 18.6.
"""

from __future__ import annotations

import asyncio
import json
import os
from pathlib import Path
import socket
import statistics
import sys
import threading
import time

import httpx
import psycopg
from psycopg import sql
from psycopg.conninfo import make_conninfo
from psycopg.rows import dict_row
import uvicorn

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
    TenantRepository,
    apply_migrations,
)
from erasyntech_bff.app import create_bff_app  # noqa: E402
from erasyntech_bff.control_plane_backend import PostgresControlPlaneBackend  # noqa: E402
from erasyntech_bff.tryton_adapter import TrytonAdapter  # noqa: E402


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


async def _run_tier(
    base_url: str,
    cookies: dict[str, str],
    concurrency: int,
    reqs_per_user: int,
) -> dict[str, float | int]:
    limits = httpx.Limits(max_connections=max(250, concurrency + 20), max_keepalive_connections=100)
    timeout = httpx.Timeout(15.0, connect=5.0)
    latencies_ms: list[float] = []
    errors = 0
    timeouts = 0

    async with httpx.AsyncClient(
        base_url=base_url,
        cookies=cookies,
        trust_env=False,
        limits=limits,
        timeout=timeout,
    ) as client:
        async def _worker(worker_id: int) -> None:
            nonlocal errors, timeouts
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

        t_start = time.perf_counter()
        await asyncio.gather(*[_worker(i) for i in range(concurrency)])
        elapsed = time.perf_counter() - t_start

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
    control_db = f"erasyntech_p7_bench_{os.urandom(4).hex()}"
    admin.execute(sql.SQL("create database {}").format(sql.Identifier(control_db)))
    control_dsn = make_conninfo(admin_dsn, dbname=control_db)

    try:
        with psycopg.connect(control_dsn, autocommit=True) as conn:
            apply_migrations(conn)

        with psycopg.connect(control_dsn, row_factory=dict_row) as conn:
            customers = CustomerRepository(conn)
            connections = ConnectionRegistryRepository(conn)
            tenants = TenantRepository(conn, connections)
            entitlements = EntitlementService(conn)

            cust = customers.create(
                legal_name="Phase 7 Benchmark Tenant Ltd",
                primary_contact_email="bench@p7.example",
            )
            tenant = tenants.create(
                customer_id=cust.customer_id,
                tenant_code="p7-bench",
                display_name="Phase 7 Benchmark",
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
                    granted_by="phase7-bench",
                )
                entitlements.record_activation(
                    tenant_id=tenant.tenant_id,
                    module_code=mod_id,
                    activation_state=ActivationState.ACTIVE,
                )

        tryton = TrytonAdapter(TRYTON_CONF)
        tryton.ensure_started()
        cp = PostgresControlPlaneBackend(
            control_dsn=control_dsn,
            tryton=tryton,
            account_directory={
                "admin@bench.local": (
                    "tenant_admin",
                    frozenset({tenant.tenant_id}),
                    tenant.tenant_id,
                    "admin",
                ),
            },
            pool_min_size=4,
            pool_max_size=30,
        )
        app = create_bff_app(control_plane=cp, tryton=tryton)

        port = _free_port()
        config = uvicorn.Config(app, host="127.0.0.1", port=port, log_level="warning")
        server = uvicorn.Server(config)
        thread = threading.Thread(target=server.run, daemon=True)
        thread.start()

        base_url = f"http://localhost:{port}"
        for _ in range(50):
            try:
                r = httpx.get(f"{base_url}/api/v1/health", timeout=1.0, trust_env=False)
                if r.status_code == 200:
                    break
            except Exception:
                time.sleep(0.1)

        admin_pw = ADMIN_PASS_FILE.read_text(encoding="utf-8").strip()
        login_resp = httpx.post(
            f"{base_url}/api/v1/auth/login",
            json={"email": "admin@bench.local", "password": admin_pw},
            trust_env=False,
            timeout=10.0,
        )
        if login_resp.status_code != 200:
            raise RuntimeError(f"Login failed ({login_resp.status_code}): {login_resp.text}")
        cookies = dict(login_resp.cookies)

        # Warmup
        asyncio.run(_run_tier(base_url, cookies, 1, 4))

        tiers = [(1, 10), (10, 5), (25, 4), (50, 3), (100, 3), (200, 2)]
        results = []
        for conc, reqs in tiers:
            tier_res = asyncio.run(_run_tier(base_url, cookies, conc, reqs))
            pg_conns = admin.execute(
                "select count(*) from pg_stat_activity where datname in (%s, 'erp_dev_tryton_core')",
                (control_db,),
            ).fetchone()[0]
            tier_res["pg_active_conns"] = int(pg_conns)
            results.append(tier_res)

        print(json.dumps(results, indent=2))
        server.should_exit = True
        thread.join(timeout=5)
        cp.close()
    finally:
        admin.execute(
            sql.SQL("drop database if exists {} with (force)").format(
                sql.Identifier(control_db)
            )
        )
        admin.close()


if __name__ == "__main__":
    main()
