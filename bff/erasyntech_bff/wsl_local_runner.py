"""Durable local-integration BFF runner for Ubuntu-ERP WSL.

Waits for PostgreSQL and ClamAV readiness with bounded retries before
building the FastAPI BFF app and binding strictly to 127.0.0.1:8010.
Never hardcodes credentials, passwords, or DSNs.
"""

from __future__ import annotations

import os
import socket
import time
from pathlib import Path
from uuid import UUID

import psycopg
from psycopg.rows import dict_row
import uvicorn

from .app import create_bff_app
from .control_plane_backend import PostgresControlPlaneBackend
from .tryton_adapter import TrytonAdapter

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_HOST = "127.0.0.1"
DEFAULT_PORT = 8010
DEFAULT_MAX_ATTEMPTS = 15
DEFAULT_RETRY_DELAY_SECONDS = 2.0


def wait_for_postgres(
    dsn: str,
    *,
    max_attempts: int = DEFAULT_MAX_ATTEMPTS,
    delay_seconds: float = DEFAULT_RETRY_DELAY_SECONDS,
) -> UUID:
    """Wait for PostgreSQL to accept connections and return the cms-local-dev tenant_id."""
    last_error: Exception | None = None
    for attempt in range(1, max_attempts + 1):
        try:
            with psycopg.connect(dsn, connect_timeout=3, row_factory=dict_row) as conn:
                conn.execute("select 1").fetchone()
                row = conn.execute(
                    "select tenant_id from tenant where tenant_code = %s",
                    ("cms-local-dev",),
                ).fetchone()
                if not row:
                    raise RuntimeError(
                        "Local tenant 'cms-local-dev' not found in control-plane database"
                    )
                return UUID(str(row["tenant_id"]))
        except Exception as exc:
            last_error = exc
            if attempt < max_attempts:
                time.sleep(delay_seconds)
    raise RuntimeError(
        f"PostgreSQL readiness check failed after {max_attempts} attempts: {last_error}"
    ) from last_error


def wait_for_clamd(
    *,
    max_attempts: int = DEFAULT_MAX_ATTEMPTS,
    delay_seconds: float = DEFAULT_RETRY_DELAY_SECONDS,
) -> None:
    """Wait for ClamAV clamd (if configured) to respond PONG to zPING."""
    unix_socket = os.environ.get("CMS_CLAMD_SOCKET", "").strip() or None
    host = os.environ.get("CMS_CLAMD_HOST", "").strip() or None
    if not unix_socket and not host:
        return

    port = int(os.environ.get("CMS_CLAMD_PORT", "3310").strip())
    last_error: Exception | None = None
    for attempt in range(1, max_attempts + 1):
        try:
            if unix_socket:
                sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
                sock.settimeout(3.0)
                sock.connect(unix_socket)
            else:
                assert host is not None
                sock = socket.create_connection((host, port), timeout=3.0)
            try:
                sock.sendall(b"zPING\x00")
                pong = sock.recv(16)
                if pong.startswith(b"PONG"):
                    return
                raise RuntimeError(f"Unexpected clamd PING response: {pong!r}")
            finally:
                sock.close()
        except Exception as exc:
            last_error = exc
            if attempt < max_attempts:
                time.sleep(delay_seconds)
    raise RuntimeError(
        f"ClamAV readiness check failed after {max_attempts} attempts: {last_error}"
    ) from last_error


def build_wsl_bff_app():
    """Verify dependencies and construct the PostgreSQL + ClamAV wired FastAPI BFF."""
    dsn = os.environ.get("ERASYNTECH_CONTROL_DSN", "").strip()
    if not dsn:
        raise RuntimeError("ERASYNTECH_CONTROL_DSN environment variable is required")

    tenant_id = wait_for_postgres(dsn)
    wait_for_clamd()

    tryton_conf = Path(
        os.environ.get("ERASYNTECH_TRYTON_CONF", str(REPO_ROOT / "tryton-dev" / "trytond.conf"))
    )
    tryton = TrytonAdapter(tryton_conf)
    control_plane = PostgresControlPlaneBackend(
        control_dsn=dsn,
        tryton=tryton,
        account_directory={
            "cms-dev@erasyntech.local": (
                "cms_editor",
                frozenset({tenant_id}),
                tenant_id,
                "cms_dev",
            ),
            "inqilab-viewer@erasyntech.local": (
                "inqilab_read_only",
                frozenset({tenant_id}),
                tenant_id,
                "cms_dev",
            ),
        },
        pool_min_size=2,
        pool_max_size=10,
    )
    return create_bff_app(
        control_plane=control_plane,
        tryton=tryton,
        cms_control_dsn=dsn,
    )


def main() -> None:
    os.environ.setdefault("TZ", "UTC")
    host = os.environ.get("ERASYNTECH_WSL_BFF_HOST", DEFAULT_HOST).strip() or DEFAULT_HOST
    if host not in {"127.0.0.1", "localhost", "::1"}:
        raise RuntimeError(f"Refusing non-loopback bind host for local WSL BFF: {host}")
    port = int(os.environ.get("ERASYNTECH_WSL_BFF_PORT", str(DEFAULT_PORT)).strip())
    app = build_wsl_bff_app()
    uvicorn.run(app, host=host, port=port, log_level="info")


if __name__ == "__main__":
    main()
