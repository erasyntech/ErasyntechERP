"""Focused BFF Startup, Dependency Injection & PostgreSQL Runtime Wiring Tests."""

from __future__ import annotations

from pathlib import Path
import os
import shutil
import socket
import subprocess
import sys
import tempfile
from uuid import uuid4

from fastapi.testclient import TestClient
import psycopg
from psycopg import sql
from psycopg.conninfo import make_conninfo
import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
for p in (REPO_ROOT / "bff", REPO_ROOT / "platform"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

from erasyntech_bff.app import create_bff_app  # noqa: E402
from erasyntech_bff.security import ServerSessionStore, SlidingWindowRateLimiter  # noqa: E402
from erasyntech_control.cms import apply_cms_migrations  # noqa: E402
from erasyntech_control.cms_repository import PostgresCmsRepository  # noqa: E402

def _resolve_pg_bin() -> tuple[Path, str, str] | None:
    is_win = sys.platform.startswith("win")
    initdb_name = "initdb.exe" if is_win else "initdb"
    pg_ctl_name = "pg_ctl.exe" if is_win else "pg_ctl"

    candidates: list[Path] = []
    which_initdb = shutil.which(initdb_name)
    if which_initdb:
        candidates.append(Path(which_initdb).parent)
    if is_win:
        candidates.append(Path(r"C:\Program Files\PostgreSQL\18\bin"))
    else:
        candidates.extend([
            Path("/usr/lib/postgresql/18/bin"),
            Path("/usr/lib/postgresql/17/bin"),
            Path("/usr/lib/postgresql/16/bin"),
            Path("/usr/bin"),
        ])

    for candidate in candidates:
        if (candidate / initdb_name).exists() and (candidate / pg_ctl_name).exists():
            return candidate, initdb_name, pg_ctl_name
    return None


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


class _FakeTryton:
    pass


class _FakeControlPlane:
    def __init__(self, control_dsn: str | None = None) -> None:
        self.tenant_id = uuid4()
        if control_dsn is not None:
            self._control_dsn = control_dsn

    def authenticate_account(self, email: str, password: str):
        role = {
            "author@erasyntech.test": "cms_author",
            "reviewer@erasyntech.test": "cms_reviewer",
            "publisher@erasyntech.test": "cms_publisher",
        }[email]
        return (email, role, role, frozenset({self.tenant_id}), self.tenant_id, 1, frozenset({1}))

    def resolve_tenant_db(self, principal, tenant_id):
        return "erasyntech_test"

    def check_entitlement(self, tenant_id, module_code):
        return True

    def is_healthy(self):
        return True


def _login(client: TestClient, email: str) -> str:
    res = client.post("/api/v1/auth/login", json={"email": email, "password": "pw"})
    assert res.status_code == 200
    return res.json()["csrf_token"]


def test_production_rejects_silent_in_memory_cms_fallback(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("ERASYNTECH_CONTROL_DSN", raising=False)
    with pytest.raises(RuntimeError, match="ERASYNTECH_CONTROL_DSN"):
        create_bff_app(
            control_plane=_FakeControlPlane(),
            tryton=_FakeTryton(),
            session_store=ServerSessionStore(),
            rate_limiter=SlidingWindowRateLimiter(),
            mfa_rate_limiter=SlidingWindowRateLimiter(),
            environment="production",
        )


def test_env_var_and_control_plane_dsn_wire_postgres_repository(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("ERASYNTECH_CONTROL_DSN", "host=127.0.0.1 port=59999 dbname=x user=postgres")
    app_env = create_bff_app(control_plane=_FakeControlPlane(), tryton=_FakeTryton())
    assert isinstance(app_env.state.cms_service._repo, PostgresCmsRepository)

    monkeypatch.delenv("ERASYNTECH_CONTROL_DSN", raising=False)
    app_cp = create_bff_app(
        control_plane=_FakeControlPlane("host=127.0.0.1 port=59998 dbname=y user=postgres"),
        tryton=_FakeTryton(),
    )
    assert isinstance(app_cp.state.cms_service._repo, PostgresCmsRepository)


def test_db_connection_failure_returns_503_without_leaking_dsn() -> None:
    unused_port = _free_port()
    secret_dsn = f"host=127.0.0.1 port={unused_port} dbname=cms_missing user=postgres password=supersecret"
    app = create_bff_app(
        control_plane=_FakeControlPlane(),
        tryton=_FakeTryton(),
        cms_control_dsn=secret_dsn,
    )
    client = TestClient(app)
    res = client.get("/api/v1/public/cms/status/home")
    assert res.status_code == 503
    assert "supersecret" not in res.text
    assert res.json()["detail"] == "CMS database unavailable"


@pytest.fixture(scope="module")
def disposable_bff_pg_dsn():
    env_admin_dsn = (os.environ.get("ERASYNTECH_TEST_PG_DSN") or "").strip()
    if env_admin_dsn:
        db_name = f"erasyntech_cms_bff_{uuid4().hex[:8]}"
        admin = psycopg.connect(env_admin_dsn, autocommit=True, connect_timeout=5)
        try:
            admin.execute(sql.SQL("create database {}").format(sql.Identifier(db_name)))
            dsn = make_conninfo(env_admin_dsn, dbname=db_name)
            with psycopg.connect(dsn, autocommit=True, connect_timeout=5) as conn:
                apply_cms_migrations(conn)
            yield dsn
        finally:
            admin.execute(
                sql.SQL("drop database if exists {} with (force)").format(
                    sql.Identifier(db_name)
                )
            )
            admin.close()
        return

    resolved = _resolve_pg_bin()
    if resolved is None:
        pytest.skip("PostgreSQL binaries (initdb, pg_ctl) not available")
    pg_bin, initdb_name, pg_ctl_name = resolved

    tmp = Path(tempfile.mkdtemp(prefix="erasyntech_bff_cms_pg_"))
    pgdata = tmp / "pgdata"
    port = _free_port()
    started = False
    try:
        # Redirect initdb output to a log file instead of pipes (capture_output=True):
        # on Windows, initdb spawns child postgres.exe processes that can inherit
        # pipe handles and stall subprocess.communicate() past the timeout.
        initdb_log = tmp / "initdb.log"
        with initdb_log.open("w", encoding="utf-8") as log_fh:
            subprocess.run(
                [
                    str(pg_bin / initdb_name),
                    "-D",
                    str(pgdata),
                    "-U",
                    "postgres",
                    "-A",
                    "trust",
                    "--encoding=UTF8",
                    "--locale=C",
                    "--no-sync",
                ],
                check=True,
                stdin=subprocess.DEVNULL,
                stdout=log_fh,
                stderr=subprocess.STDOUT,
                timeout=60,
            )
        with (pgdata / "postgresql.conf").open("a", encoding="utf-8") as fh:
            extra = (
                f"\nport = {port}\n"
                "listen_addresses = '127.0.0.1'\n"
                "timezone = 'UTC'\n"
                "fsync = off\n"
                "synchronous_commit = off\n"
                "full_page_writes = off\n"
            )
            if not sys.platform.startswith("win"):
                extra += f"unix_socket_directories = '{tmp.as_posix()}'\n"
            fh.write(extra)

        subprocess.run(
            [
                str(pg_bin / pg_ctl_name),
                "-D",
                str(pgdata),
                "-l",
                str(tmp / "pg.log"),
                "start",
            ],
            check=True,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=60,
        )
        started = True
        admin_dsn = f"host=127.0.0.1 port={port} dbname=postgres user=postgres"
        with psycopg.connect(admin_dsn, autocommit=True) as conn:
            conn.execute("create database erasyntech_cms_bff")
        dsn = f"host=127.0.0.1 port={port} dbname=erasyntech_cms_bff user=postgres"
        with psycopg.connect(dsn, autocommit=True) as conn:
            apply_cms_migrations(conn)
        yield dsn
    finally:
        if started:
            subprocess.run(
                [str(pg_bin / pg_ctl_name), "-D", str(pgdata), "stop", "-m", "immediate"],
                check=False,
                capture_output=True,
                timeout=30,
            )
        shutil.rmtree(tmp, ignore_errors=True)


def test_bff_cms_persists_across_app_restart(disposable_bff_pg_dsn: str) -> None:
    app1 = create_bff_app(
        control_plane=_FakeControlPlane(),
        tryton=_FakeTryton(),
        cms_control_dsn=disposable_bff_pg_dsn,
    )
    author = TestClient(app1)
    a_csrf = _login(author, "author@erasyntech.test")
    reviewer = TestClient(app1)
    r_csrf = _login(reviewer, "reviewer@erasyntech.test")
    publisher = TestClient(app1)
    p_csrf = _login(publisher, "publisher@erasyntech.test")

    created = author.post(
        "/api/v1/admin/cms/pages",
        headers={"X-CSRF-Token": a_csrf},
        json={
            "page_type": "landing",
            "slug": "wired-page",
            "title_en": "Wired Page",
            "blocks": [{"type": "paragraph", "text": "Persisted via BFF"}],
        },
    )
    assert created.status_code == 201
    pid = created.json()["id"]

    assert author.post(f"/api/v1/admin/cms/pages/{pid}/submit-review", headers={"X-CSRF-Token": a_csrf}).status_code == 200
    assert reviewer.post(f"/api/v1/admin/cms/pages/{pid}/approve", headers={"X-CSRF-Token": r_csrf}).status_code == 200
    assert publisher.post(f"/api/v1/admin/cms/pages/{pid}/publish", headers={"X-CSRF-Token": p_csrf}).status_code == 200

    # Fresh BFF application instance & repository reading from same PostgreSQL DB
    app2 = create_bff_app(
        control_plane=_FakeControlPlane(),
        tryton=_FakeTryton(),
        cms_control_dsn=disposable_bff_pg_dsn,
    )
    pub_client2 = TestClient(app2)
    res = pub_client2.get("/api/v1/public/cms/pages/wired-page?locale=en-US")
    assert res.status_code == 200
    assert res.json()["title"] == "Wired Page"
