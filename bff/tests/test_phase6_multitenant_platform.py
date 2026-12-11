"""Phase 6 SaaS Multi-Tenant Platform Verification Suite.

Verifies on live PostgreSQL 18.6 + Tryton 8.0.15 + FastAPI BFF:
1. Two independently provisioned tenant databases (Tenant A & Tenant B) via
   TenantProvisioningService + FileSecretStore + PostgresAdminAdapter.
2. Real PostgreSQL database-per-tenant isolation (least-privilege tenant roles,
   PUBLIC revoked, cross-DB connection denied).
3. Real Tryton 8.0.15 initialization in both Tenant A and Tenant B and live BFF
   data isolation, tenant switching, and concurrent ThreadPoolExecutor isolation.
4. Tenant lifecycle transitions (provisioning -> active -> suspended -> active ->
   deprovisioning -> decommissioned; unverified activation rejected).
5. Entitlement lifecycle (grant, activation, valid_until expiration, revocation,
   immediate 403 denial, MOD-09 blocked rejection).
6. PlatformAdminService operator vs tenant-admin boundary + D-05 no HTTP provisioning.
7. Provisioning safety (advisory lock contention, D-10 append-only retry,
   D-09 cleanup without FORCE, D-09 A1 inert secret retention, >63-byte / reserved
   name rejection, secret redaction).
"""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
import configparser
from datetime import datetime, timedelta, timezone
import os
from pathlib import Path
import secrets
import shutil
import subprocess
import sys
import tempfile
from urllib.parse import quote_plus, urlsplit
from uuid import uuid4

from fastapi.testclient import TestClient
import psycopg
from psycopg import sql
from psycopg.conninfo import conninfo_to_dict, make_conninfo
from psycopg.rows import dict_row
import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
PLATFORM_ROOT = REPO_ROOT / "platform"

from erasyntech_control import (  # noqa: E402
    ActivationState,
    CleanupStatus,
    ConnectionRegistryRepository,
    CustomerRepository,
    EntitlementService,
    FileSecretStore,
    InvalidTransitionError,
    ModuleBlockedError,
    PlatformAccessDenied,
    PlatformAdminService,
    PlatformOperatorPrincipal,
    PlatformPermission,
    ProvisioningAttemptRepository,
    ProvisioningAttemptStatus,
    ProvisioningCleanupError,
    ProvisioningConfig,
    ProvisioningConflictError,
    TenantProvisioningService,
    TenantRepository,
    TenantResolver,
    TenantStatus,
    ValidationError,
    apply_migrations,
)
from erasyntech_control.resolution import AuthenticatedPrincipal  # noqa: E402

from erasyntech_bff.app import create_bff_app  # noqa: E402
from erasyntech_bff.control_plane_backend import PostgresControlPlaneBackend  # noqa: E402
from erasyntech_bff.tryton_adapter import TrytonAdapter  # noqa: E402


TRYTON_CONF = REPO_ROOT / "tryton-dev" / "trytond.conf"
ADMIN_PASS_FILE = REPO_ROOT / "tryton-dev" / ".admin_pass"
DEFAULT_ADMIN_DSN = "host=localhost dbname=postgres user=postgres"

os.environ.setdefault("TZ", "UTC")


def _init_tryton_db(
    *,
    db_name: str,
    role_name: str,
    role_password: str,
    tryton_admin_password: str,
    work_dir: Path,
) -> None:
    """Initialize Tryton core + party + company inside a provisioned tenant DB."""
    conf_path = work_dir / f"{db_name}_trytond.conf"
    pass_path = work_dir / f"{db_name}_admin_pass"
    pass_path.write_text(tryton_admin_password, encoding="utf-8")

    encoded_pw = quote_plus(role_password)
    conf_path.write_text(
        "[database]\n"
        f"uri = postgresql://{role_name}:{encoded_pw}@localhost:5432/\n"
        f"path = {work_dir.as_posix()}/tryton_data_{db_name}\n"
        "[session]\n"
        "super_pwd =\n",
        encoding="utf-8",
    )
    (work_dir / f"tryton_data_{db_name}").mkdir(parents=True, exist_ok=True)

    env = os.environ.copy()
    env["TZ"] = "UTC"
    env["TRYTONPASSFILE"] = str(pass_path)
    tryton_admin_exe = Path(sys.executable).parent / (
        "trytond-admin.exe" if os.name == "nt" else "trytond-admin"
    )
    cmd_base = [
        str(tryton_admin_exe),
        "-c",
        str(conf_path),
        "-d",
        db_name,
        "--all",
        "--email",
        "admin@erasyntech.test",
    ]
    res = subprocess.run(cmd_base, env=env, capture_output=True, text=True, timeout=180)
    if res.returncode != 0:
        raise RuntimeError(
            f"trytond-admin --all failed for {db_name} (rc={res.returncode}): "
            f"{res.stderr[-800:]}"
        )
    cmd_mods = [
        str(tryton_admin_exe),
        "-c",
        str(conf_path),
        "-d",
        db_name,
        "-u",
        "country",
        "currency",
        "party",
        "company",
        "--activate-dependencies",
    ]
    res2 = subprocess.run(cmd_mods, env=env, capture_output=True, text=True, timeout=180)
    if res2.returncode != 0:
        raise RuntimeError(
            f"trytond-admin modules failed for {db_name} (rc={res2.returncode}): "
            f"{res2.stderr[-800:]}"
        )


def _create_default_company_in_tryton(db_name: str, name: str, tryton_admin_pw: str) -> None:
    """Create a Company record in the tenant's Tryton DB using proteus."""
    from proteus import Model, config as proteus_config

    proteus_config.set_trytond(database=db_name, config_file=str(TRYTON_CONF))
    Company = Model.get("company.company")
    if Company.find([]):
        return
    Party = Model.get("party.party")
    Currency = Model.get("currency.currency")
    currencies = Currency.find([("code", "=", "USD")])
    if not currencies:
        currencies = Currency.find([])
    if not currencies:
        usd = Currency(name="US Dollar", code="USD", symbol="$")
        usd.save()
        currencies = [usd]
    party = Party(name=name)
    party.save()
    comp = Company(party=party, currency=currencies[0])
    comp.save()
    User = Model.get("res.user")
    admin_users = User.find([("login", "=", "admin")])
    if admin_users:
        admin_user = admin_users[0]
        admin_user.companies.append(comp)
        admin_user.company = comp
        admin_user.save()


def _tryton_adapter_role(conf_path: Path) -> str:
    """Return the PostgreSQL role configured in Tryton's [database] uri."""
    parser = configparser.ConfigParser(interpolation=None)
    parser.read(conf_path, encoding="utf-8")
    uri = parser.get("database", "uri", fallback="").strip()
    if uri:
        username = urlsplit(uri).username
        if username:
            return username
    return "erasyntech_tryton_dev"


@pytest.fixture(scope="module")
def phase6_env():
    if not TRYTON_CONF.exists() or not ADMIN_PASS_FILE.exists():
        pytest.skip("tryton-dev config or admin password not found")

    admin_dsn = os.environ.get("ERASYNTECH_TEST_PG_DSN", DEFAULT_ADMIN_DSN).strip()
    try:
        pg_admin = psycopg.connect(admin_dsn, autocommit=True, connect_timeout=5)
    except psycopg.OperationalError as exc:
        pytest.skip(f"PostgreSQL unavailable: {exc}")

    suffix = os.urandom(3).hex()
    prefix = f"ep6{suffix}_"
    control_db = f"erasyntech_p6_ctrl_{suffix}"
    prov_admin_role = f"erasyntech_p6_prov_{suffix}"
    prov_admin_pw = secrets.token_urlsafe(20)
    tryton_admin_pw = ADMIN_PASS_FILE.read_text(encoding="utf-8").strip()

    # External temp directory outside repo (D-04, CFG-03)
    ext_tmp = Path(tempfile.mkdtemp(prefix="erasyntech_p6_"))
    secret_dir = ext_tmp / "secrets"
    secret_dir.mkdir(parents=True, exist_ok=True)
    secret_store = FileSecretStore(secret_dir)
    prov_admin_pw_ref = secret_store.create(prov_admin_pw)

    created_dbs: list[str] = [control_db]
    created_roles: list[str] = [prov_admin_role]

    try:
        # Non-superuser provisioning role with CREATEROLE + CREATEDB (D-02)
        pg_admin.execute(
            sql.SQL(
                "create role {} with login nosuperuser createdb createrole password {}"
            ).format(sql.Identifier(prov_admin_role), sql.Literal(prov_admin_pw))
        )
        pg_admin.execute(
            sql.SQL("create database {}").format(sql.Identifier(control_db))
        )
        control_dsn = make_conninfo(admin_dsn, dbname=control_db)

        with psycopg.connect(control_dsn, autocommit=True) as conn:
            apply_migrations(conn)

        parsed_admin = conninfo_to_dict(admin_dsn)
        pg_host = str(parsed_admin.get("host", "localhost"))
        pg_port = int(parsed_admin.get("port", 5432))
        pg_sslmode = str(parsed_admin.get("sslmode", "disable"))
        prov_admin_dsn = make_conninfo(
            host=pg_host,
            port=pg_port,
            dbname="postgres",
            user=prov_admin_role,
            sslmode=pg_sslmode,
        )
        prov_config = ProvisioningConfig(
            admin_dsn=prov_admin_dsn,
            admin_password_ref=prov_admin_pw_ref,
            db_prefix=prefix,
            secret_file_dir=secret_dir,
            tenant_host=pg_host,
            tenant_port=pg_port,
            tenant_ssl_mode=pg_sslmode,
        )

        operator = PlatformOperatorPrincipal.from_verified(
            "platform-ops@erasyntech.test",
            [
                PlatformPermission.PROVISION_TENANT,
                PlatformPermission.CLEANUP_PROVISIONING,
                PlatformPermission.VIEW_CONTROL_PLANE,
                PlatformPermission.MANAGE_TENANT_LIFECYCLE,
                PlatformPermission.MANAGE_ENTITLEMENTS,
            ],
        )

        with psycopg.connect(control_dsn, autocommit=True, row_factory=dict_row) as ctrl_conn:
            customers = CustomerRepository(ctrl_conn)
            connections = ConnectionRegistryRepository(ctrl_conn)
            tenants = TenantRepository(ctrl_conn, connections)
            prov_svc = TenantProvisioningService(
                ctrl_conn,
                prov_config,
                secret_store=secret_store,
                lock_connection_factory=lambda: psycopg.connect(
                    control_dsn, autocommit=True
                ),
            )
            admin_svc = PlatformAdminService(ctrl_conn)

            cust_a = customers.create(
                legal_name="Alpha Manufacturing Ltd",
                primary_contact_email="alpha@tenant-a.example",
            )
            cust_b = customers.create(
                legal_name="Beta Trading Co",
                primary_contact_email="beta@tenant-b.example",
            )

            tenant_a = tenants.create(
                customer_id=cust_a.customer_id,
                tenant_code="alpha-mfg",
                display_name="Alpha Manufacturing",
                industry_id="MFG-01",
                industry_package_code="pkg-manufacturing",
            )
            tenant_b = tenants.create(
                customer_id=cust_b.customer_id,
                tenant_code="beta-trade",
                display_name="Beta Trading",
                industry_id="RET-01",
                industry_package_code="pkg-retail",
            )

            res_a = prov_svc.provision(operator, tenant_a.tenant_id)
            res_b = prov_svc.provision(operator, tenant_b.tenant_id)
            created_dbs.extend(
                [res_a.connection.database_name, res_b.connection.database_name]
            )
            created_roles.extend([res_a.connection.db_user, res_b.connection.db_user])

            # Initialize Tryton core + party + company in each tenant's own DB
            # using that tenant's own least-privilege provisioned role.
            pw_a = secret_store.retrieve(res_a.connection.encrypted_password_ref)
            pw_b = secret_store.retrieve(res_b.connection.encrypted_password_ref)
            _init_tryton_db(
                db_name=res_a.connection.database_name,
                role_name=res_a.connection.db_user,
                role_password=pw_a,
                tryton_admin_password=tryton_admin_pw,
                work_dir=ext_tmp,
            )
            _init_tryton_db(
                db_name=res_b.connection.database_name,
                role_name=res_b.connection.db_user,
                role_password=pw_b,
                tryton_admin_password=tryton_admin_pw,
                work_dir=ext_tmp,
            )

            # Allow shared BFF TrytonAdapter role (ADR-003 shared WSGI topology)
            # to access both provisioned tenant DBs in-process.
            adapter_role = _tryton_adapter_role(TRYTON_CONF)
            role_row = pg_admin.execute(
                "select rolsuper from pg_roles where rolname = %s",
                (adapter_role,),
            ).fetchone()
            if role_row is None:
                pg_admin.execute(
                    sql.SQL(
                        "create role {} with login nosuperuser noinherit password {}"
                    ).format(
                        sql.Identifier(adapter_role),
                        sql.Literal(secrets.token_urlsafe(24)),
                    )
                )
                created_roles.append(adapter_role)
            if role_row is None or not role_row[0]:
                for role_name in (res_a.connection.db_user, res_b.connection.db_user):
                    pg_admin.execute(
                        sql.SQL("grant {} to {} with inherit true").format(
                            sql.Identifier(role_name),
                            sql.Identifier(adapter_role),
                        )
                    )

            _create_default_company_in_tryton(
                res_a.connection.database_name, "Alpha Company", tryton_admin_pw
            )
            _create_default_company_in_tryton(
                res_b.connection.database_name, "Beta Company", tryton_admin_pw
            )

            # Activate both tenants & grant MOD-02 Sales to both
            tenant_a = admin_svc.transition_tenant_status(
                operator, tenant_a.tenant_id, TenantStatus.ACTIVE
            )
            tenant_b = admin_svc.transition_tenant_status(
                operator, tenant_b.tenant_id, TenantStatus.ACTIVE
            )
            for tid in (tenant_a.tenant_id, tenant_b.tenant_id):
                admin_svc.grant_entitlement(operator, tid, "MOD-02")
                admin_svc.record_module_activation(
                    operator, tid, "MOD-02", ActivationState.ACTIVE
                )

        tryton_adapter = TrytonAdapter(TRYTON_CONF)
        control_backend = PostgresControlPlaneBackend(
            control_dsn=control_dsn,
            tryton=tryton_adapter,
            account_directory={
                "admin-a@alpha.example": (
                    "tenant_admin",
                    frozenset({tenant_a.tenant_id}),
                    tenant_a.tenant_id,
                    "admin",
                ),
                "admin-b@beta.example": (
                    "tenant_admin",
                    frozenset({tenant_b.tenant_id}),
                    tenant_b.tenant_id,
                    "admin",
                ),
                "multi-ops@group.example": (
                    "tenant_admin",
                    frozenset({tenant_a.tenant_id, tenant_b.tenant_id}),
                    tenant_a.tenant_id,
                    "admin",
                ),
            },
        )
        app = create_bff_app(control_plane=control_backend, tryton=tryton_adapter)

        yield {
            "admin_dsn": admin_dsn,
            "pg_admin": pg_admin,
            "control_dsn": control_dsn,
            "control_db": control_db,
            "prov_config": prov_config,
            "secret_store": secret_store,
            "secret_dir": secret_dir,
            "operator": operator,
            "tenant_a": tenant_a,
            "tenant_b": tenant_b,
            "conn_a": res_a.connection,
            "conn_b": res_b.connection,
            "pw_a": pw_a,
            "pw_b": pw_b,
            "tryton_admin_pw": tryton_admin_pw,
            "app": app,
            "created_dbs": created_dbs,
            "created_roles": created_roles,
        }
    finally:
        # Terminate any pooled Tryton connections before dropping test DBs
        for db_name in list(created_dbs):
            try:
                pg_admin.execute(
                    "select pg_terminate_backend(pid) from pg_stat_activity "
                    "where datname = %s and pid <> pg_backend_pid()",
                    (db_name,),
                )
                pg_admin.execute(
                    sql.SQL("drop database if exists {}").format(sql.Identifier(db_name))
                )
            except Exception:
                pass
        for role_name in list(created_roles):
            try:
                pg_admin.execute(
                    sql.SQL("drop role if exists {}").format(sql.Identifier(role_name))
                )
            except Exception:
                pass
        pg_admin.close()
        shutil.rmtree(ext_tmp, ignore_errors=True)


def _login(client: TestClient, email: str, password: str) -> str:
    resp = client.post(
        "/api/v1/auth/login", json={"email": email, "password": password}
    )
    assert resp.status_code == 200, resp.text
    return resp.json()["csrf_token"]


def test_01_database_level_isolation_between_provisioned_tenants(phase6_env) -> None:
    conn_a = phase6_env["conn_a"]
    conn_b = phase6_env["conn_b"]
    pw_a = phase6_env["pw_a"]
    pw_b = phase6_env["pw_b"]

    assert conn_a.database_name != conn_b.database_name
    assert conn_a.db_user != conn_b.db_user
    assert conn_a.last_verified_at is not None
    assert conn_b.last_verified_at is not None

    # Tenant A role CANNOT connect to Tenant B database (PUBLIC revoked)
    with pytest.raises(psycopg.OperationalError):
        psycopg.connect(
            host="localhost",
            port=5432,
            dbname=conn_b.database_name,
            user=conn_a.db_user,
            password=pw_a,
            connect_timeout=5,
        )

    # Tenant B role CANNOT connect to Tenant A database
    with pytest.raises(psycopg.OperationalError):
        psycopg.connect(
            host="localhost",
            port=5432,
            dbname=conn_a.database_name,
            user=conn_b.db_user,
            password=pw_b,
            connect_timeout=5,
        )


def test_02_bff_cross_tenant_data_isolation_and_spoof_rejection(phase6_env) -> None:
    app = phase6_env["app"]
    pw = phase6_env["tryton_admin_pw"]
    tid_a = str(phase6_env["tenant_a"].tenant_id)
    tid_b = str(phase6_env["tenant_b"].tenant_id)

    client_a = TestClient(app)
    client_b = TestClient(app)
    csrf_a = _login(client_a, "admin-a@alpha.example", pw)
    csrf_b = _login(client_b, "admin-b@beta.example", pw)

    marker_a = f"Alpha-Only-Party-{uuid4().hex[:8]}"
    marker_b = f"Beta-Only-Party-{uuid4().hex[:8]}"

    r_create_a = client_a.post(
        "/api/v1/organization/parties",
        json={"name": marker_a, "city": "Dhaka"},
        headers={"X-CSRF-Token": csrf_a},
    )
    assert r_create_a.status_code == 201, r_create_a.text

    r_create_b = client_b.post(
        "/api/v1/organization/parties",
        json={"name": marker_b, "city": "Chattogram"},
        headers={"X-CSRF-Token": csrf_b},
    )
    assert r_create_b.status_code == 201, r_create_b.text

    names_a = {item["name"] for item in client_a.get("/api/v1/organization/parties").json()["items"]}
    names_b = {item["name"] for item in client_b.get("/api/v1/organization/parties").json()["items"]}
    assert marker_a in names_a and marker_b not in names_a
    assert marker_b in names_b and marker_a not in names_b

    # Spoofed tenant switch by Tenant A admin to Tenant B -> 403
    spoof = client_a.post(
        "/api/v1/context/tenant",
        json={"tenant_id": tid_b},
        headers={"X-CSRF-Token": csrf_a},
    )
    assert spoof.status_code == 403

    # Authorized multi-tenant user can switch A -> B and sees Beta data only
    client_m = TestClient(app)
    csrf_m = _login(client_m, "multi-ops@group.example", pw)
    assert client_m.get("/api/v1/auth/me").json()["context"]["tenant_id"] == tid_a
    sw = client_m.post(
        "/api/v1/context/tenant",
        json={"tenant_id": tid_b},
        headers={"X-CSRF-Token": csrf_m},
    )
    assert sw.status_code == 200
    assert sw.json()["tenant_id"] == tid_b
    names_m = {item["name"] for item in client_m.get("/api/v1/organization/parties").json()["items"]}
    assert marker_b in names_m and marker_a not in names_m


def test_03_concurrent_multitenant_bff_requests_no_leakage(phase6_env) -> None:
    app = phase6_env["app"]
    pw = phase6_env["tryton_admin_pw"]

    client_a = TestClient(app)
    client_b = TestClient(app)
    csrf_a = _login(client_a, "admin-a@alpha.example", pw)
    csrf_b = _login(client_b, "admin-b@beta.example", pw)

    conc_a = f"ConcA-{uuid4().hex[:6]}"
    conc_b = f"ConcB-{uuid4().hex[:6]}"
    assert (
        client_a.post(
            "/api/v1/organization/parties",
            json={"name": conc_a},
            headers={"X-CSRF-Token": csrf_a},
        ).status_code
        == 201
    )
    assert (
        client_b.post(
            "/api/v1/organization/parties",
            json={"name": conc_b},
            headers={"X-CSRF-Token": csrf_b},
        ).status_code
        == 201
    )

    def _hit_a(_i: int) -> set[str]:
        r = client_a.get("/api/v1/organization/parties")
        assert r.status_code == 200
        return {x["name"] for x in r.json()["items"]}

    def _hit_b(_i: int) -> set[str]:
        r = client_b.get("/api/v1/organization/parties")
        assert r.status_code == 200
        return {x["name"] for x in r.json()["items"]}

    with ThreadPoolExecutor(max_workers=8) as pool:
        futs_a = [pool.submit(_hit_a, i) for i in range(10)]
        futs_b = [pool.submit(_hit_b, i) for i in range(10)]
        for f in futs_a:
            names = f.result()
            assert conc_a in names and conc_b not in names
        for f in futs_b:
            names = f.result()
            assert conc_b in names and conc_a not in names


def test_04_tenant_lifecycle_transitions_and_unverified_rejection(phase6_env) -> None:
    control_dsn = phase6_env["control_dsn"]
    operator = phase6_env["operator"]
    app = phase6_env["app"]
    pw = phase6_env["tryton_admin_pw"]
    tid_b = phase6_env["tenant_b"].tenant_id

    with psycopg.connect(control_dsn, autocommit=True, row_factory=dict_row) as conn:
        customers = CustomerRepository(conn)
        connections = ConnectionRegistryRepository(conn)
        tenants = TenantRepository(conn, connections)
        admin_svc = PlatformAdminService(conn)

        # Unverified tenant activation must fail
        c_unv = customers.create(
            legal_name="Unverified Co", primary_contact_email="unv@example.test"
        )
        t_unv = tenants.create(
            customer_id=c_unv.customer_id,
            tenant_code="unverified-co",
            display_name="Unverified Co",
            industry_id="GEN-01",
        )
        with pytest.raises(Exception):
            tenants.activate(t_unv.tenant_id)

        # Suspend Tenant B -> BFF immediately denies access (403)
        admin_svc.transition_tenant_status(operator, tid_b, TenantStatus.SUSPENDED)
        client_b = TestClient(app)
        assert (
            client_b.post(
                "/api/v1/auth/login",
                json={"email": "admin-b@beta.example", "password": pw},
            ).status_code
            == 403
        )

        # Reactivate Tenant B -> BFF restores access (200)
        admin_svc.transition_tenant_status(operator, tid_b, TenantStatus.ACTIVE)
        assert (
            client_b.post(
                "/api/v1/auth/login",
                json={"email": "admin-b@beta.example", "password": pw},
            ).status_code
            == 200
        )

        # Deactivate lifecycle on disposable tenant: PROVISIONING -> DEPROVISIONING -> DECOMMISSIONED
        t_disp = admin_svc.transition_tenant_status(
            operator, t_unv.tenant_id, TenantStatus.DEPROVISIONING
        )
        assert t_disp.status is TenantStatus.DEPROVISIONING
        t_done = admin_svc.transition_tenant_status(
            operator, t_unv.tenant_id, TenantStatus.DECOMMISSIONED
        )
        assert t_done.status is TenantStatus.DECOMMISSIONED
        with pytest.raises(InvalidTransitionError):
            admin_svc.transition_tenant_status(
                operator, t_unv.tenant_id, TenantStatus.ACTIVE
            )


def test_05_entitlement_expiration_revocation_and_mod09_block(phase6_env) -> None:
    control_dsn = phase6_env["control_dsn"]
    operator = phase6_env["operator"]
    app = phase6_env["app"]
    pw = phase6_env["tryton_admin_pw"]
    tid_a = phase6_env["tenant_a"].tenant_id

    client_a = TestClient(app)
    _login(client_a, "admin-a@alpha.example", pw)

    with psycopg.connect(control_dsn, autocommit=True, row_factory=dict_row) as conn:
        admin_svc = PlatformAdminService(conn)
        ent_svc = EntitlementService(conn)

        assert ent_svc.evaluate(tid_a, "MOD-02").allowed

        # MOD-09 Payroll is BLOCKED
        with pytest.raises(ModuleBlockedError):
            admin_svc.grant_entitlement(operator, tid_a, "MOD-09")

        # Revoke MOD-02 -> immediate 403 on /api/v1/sales/orders
        admin_svc.revoke_entitlement(operator, tid_a, "MOD-02")
        assert client_a.get("/api/v1/sales/orders").status_code == 403
        assert client_a.get("/api/v1/dashboard/summary").json()["counts"]["sales"] is None

        # Grant MOD-03 with future valid_until, activate, verify allowed, then check expired evaluation
        future = datetime.now(timezone.utc) + timedelta(hours=1)
        admin_svc.grant_entitlement(operator, tid_a, "MOD-03", valid_until=future)
        admin_svc.record_module_activation(
            operator, tid_a, "MOD-03", ActivationState.ACTIVE
        )
        assert ent_svc.evaluate(tid_a, "MOD-03").allowed
        expired_decision = ent_svc.evaluate(
            tid_a, "MOD-03", at=future + timedelta(seconds=5)
        )
        assert not expired_decision.allowed


def test_06_platform_operator_separation_and_d05_no_http_provisioning(phase6_env) -> None:
    control_dsn = phase6_env["control_dsn"]
    app = phase6_env["app"]
    operator = phase6_env["operator"]
    tid_a = phase6_env["tenant_a"].tenant_id

    # D-05: No HTTP provisioning or cleanup endpoints exist in the BFF OpenAPI routes
    route_paths = {getattr(r, "path", "") for r in app.routes}
    assert not any("provision" in p.lower() for p in route_paths)

    # Tenant admin / AuthenticatedPrincipal cannot invoke PlatformAdminService
    tenant_principal = AuthenticatedPrincipal.from_grants(
        "admin-a@alpha.example", [tid_a]
    )
    with psycopg.connect(control_dsn, autocommit=True, row_factory=dict_row) as conn:
        admin_svc = PlatformAdminService(conn)
        with pytest.raises(PlatformAccessDenied):
            admin_svc.list_tenants(tenant_principal)
        with pytest.raises(PlatformAccessDenied):
            admin_svc.grant_entitlement(tenant_principal, tid_a, "MOD-01")
        with pytest.raises(PlatformAccessDenied):
            admin_svc.transition_tenant_status(
                tenant_principal, tid_a, TenantStatus.SUSPENDED
            )

        # Platform operator CAN inspect sanitized overview & detail (no secrets)
        overviews = admin_svc.list_tenants(operator)
        assert len(overviews) >= 2
        detail = admin_svc.get_tenant_detail(operator, tid_a)
        assert detail.connection is not None
        assert detail.connection.encrypted_password_ref.startswith("file://")
        assert "password" not in repr(detail.connection).lower() or "<redacted>" in repr(detail.connection).lower()
        assert len(detail.provisioning_attempts) >= 1


def test_07_provisioning_safety_lock_retry_cleanup_and_identifiers(phase6_env) -> None:
    control_dsn = phase6_env["control_dsn"]
    prov_config = phase6_env["prov_config"]
    secret_store = phase6_env["secret_store"]
    operator = phase6_env["operator"]
    tid_a = phase6_env["tenant_a"].tenant_id

    with psycopg.connect(control_dsn, autocommit=True, row_factory=dict_row) as conn:
        customers = CustomerRepository(conn)
        connections = ConnectionRegistryRepository(conn)
        tenants = TenantRepository(conn, connections)
        attempts_repo = ProvisioningAttemptRepository(conn)

        # >63 byte derived identifier rejected (no silent truncation)
        c_long = customers.create(
            legal_name="Long Name Co", primary_contact_email="long@example.test"
        )
        t_long = tenants.create(
            customer_id=c_long.customer_id,
            tenant_code="a" * 48,
            display_name="Long Code Tenant",
            industry_id="GEN-01",
        )
        long_prefix_config = ProvisioningConfig(
            admin_dsn=prov_config.admin_dsn,
            admin_password_ref=prov_config.admin_password_ref,
            db_prefix="erasyntech_longpfx_",
            secret_file_dir=prov_config.secret_file_dir,
            tenant_host=prov_config.tenant_host,
            tenant_port=prov_config.tenant_port,
            tenant_ssl_mode=prov_config.tenant_ssl_mode,
        )
        long_prov_svc = TenantProvisioningService(
            conn,
            long_prefix_config,
            secret_store=secret_store,
            lock_connection_factory=lambda: psycopg.connect(control_dsn, autocommit=True),
        )
        with pytest.raises(ValidationError):
            long_prov_svc.provision(operator, t_long.tenant_id)

        prov_svc = TenantProvisioningService(
            conn,
            prov_config,
            secret_store=secret_store,
            lock_connection_factory=lambda: psycopg.connect(control_dsn, autocommit=True),
        )

        # Advisory lock contention raises ProvisioningConflictError
        from erasyntech_control.provisioning import _LOCK_NAMESPACE_INT, _tenant_lock_key

        c_fail = customers.create(
            legal_name="Retry Cleanup Co", primary_contact_email="retry@example.test"
        )
        t_fail = tenants.create(
            customer_id=c_fail.customer_id,
            tenant_code=f"retry-{os.urandom(2).hex()}",
            display_name="Retry Cleanup Tenant",
            industry_id="GEN-01",
        )
        with psycopg.connect(control_dsn, autocommit=True) as blocker:
            key = _tenant_lock_key(t_fail.tenant_id)
            blocker.execute(
                "select pg_advisory_lock(%s, %s)", (_LOCK_NAMESPACE_INT, key)
            )
            try:
                with pytest.raises(ProvisioningConflictError):
                    prov_svc.provision(operator, t_fail.tenant_id)
            finally:
                blocker.execute(
                    "select pg_advisory_unlock(%s, %s)", (_LOCK_NAMESPACE_INT, key)
                )

        # D-10 append-only attempt retry + D-09 A1 inert secret retention
        bad_admin = _FailingVerifyAdminAdapter(prov_svc._admin)
        failing_svc = TenantProvisioningService(
            conn,
            prov_config,
            secret_store=secret_store,
            admin_adapter=bad_admin,
            lock_connection_factory=lambda: psycopg.connect(control_dsn, autocommit=True),
        )
        with pytest.raises(Exception):
            failing_svc.provision(operator, t_fail.tenant_id)

        attempts = attempts_repo.list_for_tenant(t_fail.tenant_id)
        assert len(attempts) == 1
        assert attempts[0].state is ProvisioningAttemptStatus.FAILED
        assert attempts[0].cleanup_status is CleanupStatus.SUCCEEDED
        # D-09 A1: secret file reference is retained inertly on disk
        assert attempts[0].target_secret_ref is not None
        assert secret_store.retrieve(attempts[0].target_secret_ref)

        # Retry succeeds and appends a second attempt (never overwrites first)
        res_retry = prov_svc.provision(operator, t_fail.tenant_id)
        phase6_env["created_dbs"].append(res_retry.connection.database_name)
        phase6_env["created_roles"].append(res_retry.connection.db_user)
        attempts_after = attempts_repo.list_for_tenant(t_fail.tenant_id)
        assert len(attempts_after) == 2
        assert attempts_after[0].state is ProvisioningAttemptStatus.FAILED
        assert attempts_after[1].state is ProvisioningAttemptStatus.COMPLETED

        # Completed attempt cannot be cleaned up
        with pytest.raises(ProvisioningCleanupError):
            prov_svc.cleanup(operator, attempts_after[1].attempt_id)

        # Verify Tenant A repr/str never leaks secrets
        assert "password" not in repr(prov_config).lower() or "<redacted>" in repr(prov_config).lower()


class _FailingVerifyAdminAdapter:
    """Delegates DDL to real PostgresAdminAdapter but fails at verification step."""

    def __init__(self, inner) -> None:
        self._inner = inner

    def ensure_role(self, role_name: str, password: str) -> None:
        self._inner.ensure_role(role_name, password)

    def ensure_empty_database(self, database_name: str, role_name: str) -> None:
        self._inner.ensure_empty_database(database_name, role_name)

    def verify_tenant_connection(self, **kwargs) -> None:
        raise RuntimeError(f"simulated verification failure with secret {kwargs['password']}")

    def drop_database_no_force(self, database_name: str, owner_role_name: str) -> None:
        self._inner.drop_database_no_force(database_name, owner_role_name)

    def drop_role(self, role_name: str) -> None:
        self._inner.drop_role(role_name)
