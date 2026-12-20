"""M2-1.5 Physical Asset Reports & CSV/XLSX Export Tests."""

from __future__ import annotations

import csv
from datetime import date, timedelta
import io
import os
from pathlib import Path
import sqlite3
from uuid import UUID
import xml.etree.ElementTree as ET
import zipfile

from fastapi.testclient import TestClient
import pytest

os.environ.setdefault("TZ", "UTC")

from erasyntech_bff.app import create_bff_app  # noqa: E402
from erasyntech_bff.tryton_adapter import BffAuthError, TrytonAdapter  # noqa: E402
from erasyntech_control.errors import TenantAccessDenied  # noqa: E402
from erasyntech_control.resolution import AuthenticatedPrincipal  # noqa: E402


class _StubControlPlane:
    def __init__(self, *, db_name: str, company_a_id: int, company_b_id: int, manager_user_id: int = 1) -> None:
        self.db_name = db_name
        self.company_a_id = company_a_id
        self.company_b_id = company_b_id
        self.tenant_inqilab = UUID("11111111-1111-1111-1111-111111111111")
        self.tenant_other = UUID("22222222-2222-2222-2222-222222222222")
        self.entitled = {self.tenant_inqilab: {"MOD-04", "MOD-21"}, self.tenant_other: set()}
        self.users = {
            "manager@inqilab.test": (
                "manager@inqilab.test",
                "Inqilab Manager",
                "tenant_admin",
                frozenset({self.tenant_inqilab}),
                self.tenant_inqilab,
                manager_user_id,
                frozenset({company_a_id, company_b_id}),
            ),
            "viewer@inqilab.test": (
                "viewer@inqilab.test",
                "Read Only Viewer",
                "read_only_viewer",
                frozenset({self.tenant_inqilab}),
                self.tenant_inqilab,
                1,
                frozenset({company_a_id}),
            ),
            "other@other.test": (
                "other@other.test",
                "Other Tenant",
                "tenant_admin",
                frozenset({self.tenant_other}),
                self.tenant_other,
                1,
                frozenset({company_a_id}),
            ),
        }

    def authenticate_account(self, email: str, password: str):
        if password != "TestPass!123" or email not in self.users:
            raise BffAuthError("Invalid credentials")
        return self.users[email]

    def resolve_tenant_db(self, principal: AuthenticatedPrincipal, tenant_id: UUID) -> str:
        if tenant_id not in principal.tenant_ids:
            raise TenantAccessDenied("Tenant not authorized for principal")
        return self.db_name

    def check_entitlement(self, tenant_id: UUID, module_code: str) -> bool:
        return module_code in self.entitled.get(tenant_id, set())

    def is_healthy(self) -> bool:
        return True


def _init_sqlite_tryton(tmp_path: Path):
    db_name = "m2_1_5_test"
    os.environ["TZ"] = "UTC"
    os.environ["DB_NAME"] = db_name
    sqlite3.connect(tmp_path / f"{db_name}.sqlite").close()

    conf_path = tmp_path / "trytond.conf"
    conf_path.write_text(f"[database]\nuri = sqlite:///\npath = {tmp_path}\n", encoding="utf-8")

    from trytond import config

    config.update_etc(str(conf_path))
    from trytond.tests.test_tryton import activate_module

    activate_module(["inqilab_asset"])

    adapter = TrytonAdapter(conf_path)
    adapter._initialized = True
    from trytond.pool import Pool

    adapter._pools[db_name] = Pool(db_name)

    with adapter._tx(db_name, 1, readonly=False, check_access=False) as (_, pool):
        Currency = pool.get("currency.currency")
        Party = pool.get("party.party")
        Company = pool.get("company.company")
        Employee = pool.get("company.employee")
        User = pool.get("res.user")
        Group = pool.get("res.group")
        Location = pool.get("stock.location")

        (bdt,) = Currency.create([{"name": "Bangladeshi Taka", "code": "BDT", "symbol": "BDT"}])
        (usd,) = Currency.create([{"name": "US Dollar", "code": "USD", "symbol": "USD"}])
        (p_a,) = Party.create([{"name": "Inqilab Cultural Centre"}])
        (p_b,) = Party.create([{"name": "Second Test Company"}])
        (comp_a,) = Company.create([{"party": p_a.id, "currency": bdt.id}])
        (comp_b,) = Company.create([{"party": p_b.id, "currency": bdt.id}])

        (vendor,) = Party.create([{"name": "SoundFix Ltd"}])
        (pe1,) = Party.create([{"name": "Amina"}])
        (pe2,) = Party.create([{"name": "Tariq"}])
        (emp_a1,) = Employee.create([{"party": pe1.id, "company": comp_a.id}])
        (emp_a2,) = Employee.create([{"party": pe2.id, "company": comp_a.id}])

        admin = User(1)
        admin.companies = [comp_a, comp_b]
        admin.company = comp_a
        admin.save()

        # Manager principal maps to a real user in the Inqilab Asset Manager
        # group (user 1 / Administration has no inqilab create access).
        (manager_group,) = Group.search([("name", "=", "Inqilab Asset Manager")], limit=1)
        (manager_user,) = User.create([{
            "name": "Inqilab Manager",
            "login": "manager",
            "password": "TestPass!123",
            "company": comp_a.id,
            "companies": [("add", [comp_a.id, comp_b.id])],
            "groups": [("add", [manager_group.id])],
        }])

        (storage,) = Location.search([("type", "=", "storage")], limit=1)
        (storage_2,) = Location.create([{"name": "Stage Left", "type": "storage"}])

        ids = {
            "company_a_id": comp_a.id,
            "company_b_id": comp_b.id,
            "usd_id": usd.id,
            "vendor_id": vendor.id,
            "emp_a1_id": emp_a1.id,
            "emp_a2_id": emp_a2.id,
            "storage_id": storage.id,
            "storage_2_id": storage_2.id,
            "manager_user_id": manager_user.id,
        }
    return db_name, ids, adapter


@pytest.fixture(scope="module")
def env_ctx(tmp_path_factory):
    tmp_path = tmp_path_factory.mktemp("m2_1_5")
    db_name, ids, tryton = _init_sqlite_tryton(tmp_path)
    cp = _StubControlPlane(
        db_name=db_name,
        company_a_id=ids["company_a_id"],
        company_b_id=ids["company_b_id"],
        manager_user_id=ids["manager_user_id"],
    )
    app = create_bff_app(control_plane=cp, tryton=tryton)

    mgr = TestClient(app)
    mgr.post("/api/v1/auth/login", json={"email": "manager@inqilab.test", "password": "TestPass!123"})
    csrf = mgr.cookies.get("erasyntech_csrf") or ""

    cat1 = mgr.post(
        "/api/v1/assets/categories",
        headers={"X-CSRF-Token": csrf},
        json={"name": "Audio Gear", "code": "AUD-01"},
    ).json()["id"]
    cat2 = mgr.post(
        "/api/v1/assets/categories",
        headers={"X-CSRF-Token": csrf},
        json={"name": "Lighting", "code": "LGT-01"},
    ).json()["id"]
    ids["cat1_id"] = cat1
    ids["cat2_id"] = cat2

    d1 = date(2026, 12, 1)
    d2 = date(2026, 12, 10)

    # Asset 1: assigned to emp_a1 + formula-injection test name
    a1 = mgr.post(
        "/api/v1/assets",
        headers={"X-CSRF-Token": csrf},
        json={
            "name": "=CMD|'/C calc'!A0",
            "category_id": cat1,
            "location_id": ids["storage_id"],
            "purchase_date": d1.isoformat(),
        },
    ).json()["id"]
    mgr.post(f"/api/v1/assets/{a1}/transitions/activate", headers={"X-CSRF-Token": csrf})
    mgr.post(
        f"/api/v1/assets/{a1}/assignments",
        headers={"X-CSRF-Token": csrf},
        json={"employee_id": ids["emp_a1_id"], "effective_date": d1.isoformat(), "auto_approve": True},
    )
    mgr.post(
        f"/api/v1/assets/{a1}/transfers",
        headers={"X-CSRF-Token": csrf},
        json={"to_employee_id": ids["emp_a2_id"], "to_location_id": ids["storage_2_id"], "effective_date": d2.isoformat(), "auto_approve": True},
    )

    # Asset 2: in_progress maintenance + BDT cost
    a2 = mgr.post(
        "/api/v1/assets",
        headers={"X-CSRF-Token": csrf},
        json={"name": "+Stage Light", "category_id": cat2, "location_id": ids["storage_id"], "purchase_date": d2.isoformat()},
    ).json()["id"]
    m1 = mgr.post(
        f"/api/v1/assets/{a2}/maintenance",
        headers={"X-CSRF-Token": csrf},
        json={
            "maintenance_type": "corrective",
            "title": "Power Supply",
            "start_date": d1.isoformat(),
            "service_provider_id": ids["vendor_id"],
            "technician_name": "Rahim",
            "operational_cost": "1000.00",
        },
    ).json()["id"]
    mgr.post(f"/api/v1/assets/maintenance/{m1}/approve", headers={"X-CSRF-Token": csrf})
    mgr.post(f"/api/v1/assets/maintenance/{m1}/start", headers={"X-CSRF-Token": csrf})
    mgr.post(
        f"/api/v1/assets/maintenance/{m1}/complete",
        headers={"X-CSRF-Token": csrf},
        json={"actual_completion_date": d2.isoformat(), "operational_cost": "1500.50"},
    )

    # Second maintenance in USD directly via Tryton to test currency separation
    with tryton._tx(db_name, 1, company_id=ids["company_a_id"], readonly=False, check_access=False) as (tx, pool):
        Maint = pool.get("inqilab.asset.maintenance")
        with tx.set_context(_allow_maintenance_state=True):
            Maint.create(
                [
                    {
                        "company": ids["company_a_id"],
                        "asset": a2,
                        "maintenance_type": "preventive",
                        "title": "USD Calibration",
                        "location": ids["storage_id"],
                        "start_date": d2,
                        "actual_completion_date": d2,
                        "operational_cost": "250.00",
                        "currency": ids["usd_id"],
                        "state": "completed",
                    }
                ]
            )

    # Asset 3: disposed -> unavailable, Asset 4: available
    a3 = mgr.post(
        "/api/v1/assets",
        headers={"X-CSRF-Token": csrf},
        json={"name": "Old Amp", "category_id": cat1, "location_id": ids["storage_id"], "purchase_date": d1.isoformat()},
    ).json()["id"]
    mgr.post(f"/api/v1/assets/{a3}/transitions/dispose", headers={"X-CSRF-Token": csrf})

    a4 = mgr.post(
        "/api/v1/assets",
        headers={"X-CSRF-Token": csrf},
        json={"name": "Spare Mic", "category_id": cat1, "location_id": ids["storage_id"], "purchase_date": d2.isoformat()},
    ).json()["id"]

    ids.update({"a1_id": a1, "a2_id": a2, "a3_id": a3, "a4_id": a4, "d1": d1.isoformat(), "d2": d2.isoformat()})
    return {"app": app, "cp": cp, "tryton": tryton, "db_name": db_name, "ids": ids}


def _login(client: TestClient, email: str) -> str:
    r = client.post("/api/v1/auth/login", json={"email": email, "password": "TestPass!123"})
    assert r.status_code == 200, r.text
    return client.cookies.get("erasyntech_csrf") or ""


def test_all_seven_reports_filtering_pagination_and_currency_separation(env_ctx):
    app = env_ctx["app"]
    ids = env_ctx["ids"]
    mgr = TestClient(app)
    _login(mgr, "manager@inqilab.test")

    # 1. Asset Register + date boundary + pagination
    r_reg = mgr.get("/api/v1/assets/reports/register?limit=2&offset=0")
    assert r_reg.status_code == 200
    assert r_reg.json()["total"] == 4
    assert len(r_reg.json()["items"]) == 2
    r_reg_p2 = mgr.get("/api/v1/assets/reports/register?limit=2&offset=2")
    assert len(r_reg_p2.json()["items"]) == 2
    assert r_reg.json()["items"][0]["asset_code"] < r_reg_p2.json()["items"][0]["asset_code"]

    r_reg_date = mgr.get(f"/api/v1/assets/reports/register?date_from={ids['d2']}&date_to={ids['d2']}")
    assert r_reg_date.json()["total"] == 2

    # 2. Category Summary
    r_cat = mgr.get("/api/v1/assets/reports/category-summary")
    assert r_cat.status_code == 200
    assert r_cat.json()["summary"]["total_categories"] == 2
    assert r_cat.json()["summary"]["total_assets"] == 4

    # 3. Assignment Report + employee filter
    r_asgn = mgr.get(f"/api/v1/assets/reports/assignments?employee_id={ids['emp_a2_id']}")
    assert r_asgn.status_code == 200
    assert r_asgn.json()["total"] == 1
    assert r_asgn.json()["items"][0]["state"] == "active"

    # 4. Transfer History Report
    r_tr = mgr.get(f"/api/v1/assets/reports/transfers?employee_id={ids['emp_a1_id']}")
    assert r_tr.status_code == 200
    assert r_tr.json()["total"] == 1
    assert r_tr.json()["items"][0]["state"] == "completed"

    # 5. Maintenance History + provider & technician filter
    r_mh = mgr.get(f"/api/v1/assets/reports/maintenance-history?service_provider_id={ids['vendor_id']}&technician_name=rah")
    assert r_mh.status_code == 200
    assert r_mh.json()["total"] == 1
    assert r_mh.json()["items"][0]["operational_cost"] == "1500.50"

    # 6. Maintenance Cost Summary -> BDT and USD separated (never mixed)
    r_cost = mgr.get("/api/v1/assets/reports/maintenance-cost-summary")
    assert r_cost.status_code == 200
    body_cost = r_cost.json()
    assert body_cost["accounting_classification"] == "operational_tracking_only"
    totals_map = {t["currency_code"]: t["total_operational_cost"] for t in body_cost["summary"]["totals_by_currency"]}
    assert totals_map == {"BDT": "1500.50", "USD": "250.00"}

    # 7. Asset Status & Availability Report
    r_avail = mgr.get("/api/v1/assets/reports/availability")
    assert r_avail.status_code == 200
    avail_sum = r_avail.json()["summary"]
    assert avail_sum["total_assets"] == 4
    assert avail_sum["assigned_count"] == 1
    assert avail_sum["unavailable_count"] == 1
    assert avail_sum["available_count"] == 2


def test_csv_xlsx_exports_and_formula_injection_protection(env_ctx):
    app = env_ctx["app"]
    mgr = TestClient(app)
    _login(mgr, "manager@inqilab.test")

    # CSV export
    r_csv = mgr.get("/api/v1/assets/reports/register/export?format=csv")
    assert r_csv.status_code == 200
    assert r_csv.headers["content-type"].startswith("text/csv")
    parsed = list(csv.reader(io.StringIO(r_csv.text)))
    assert len(parsed) == 5  # header + 4 rows
    names = [row[2] for row in parsed[1:]]
    assert "'=CMD|'/C calc'!A0" in names
    assert "'+Stage Light" in names

    # XLSX export (valid zip + inlineStr + formula-neutralized values)
    r_xlsx = mgr.get("/api/v1/assets/reports/register/export?format=xlsx")
    assert r_xlsx.status_code == 200
    assert "spreadsheetml.sheet" in r_xlsx.headers["content-type"]
    with zipfile.ZipFile(io.BytesIO(r_xlsx.content)) as zf:
        assert "xl/worksheets/sheet1.xml" in zf.namelist()
        sheet_xml = zf.read("xl/worksheets/sheet1.xml").decode("utf-8")
    root = ET.fromstring(sheet_xml)
    ns = {"s": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
    assert root.findall(".//s:f", ns) == []  # No formula tags ever emitted
    texts = [el.text for el in root.findall(".//s:t", ns)]
    assert "'=CMD|'/C calc'!A0" in texts
    assert "'+Stage Light" in texts


def test_report_permissions_isolation_and_empty_dataset(env_ctx):
    app = env_ctx["app"]
    ids = env_ctx["ids"]

    # Viewer can read reports (200), cannot export (403)
    viewer = TestClient(app)
    _login(viewer, "viewer@inqilab.test")
    assert viewer.get("/api/v1/assets/reports/register").status_code == 200
    assert viewer.get("/api/v1/assets/reports/register/export?format=csv").status_code == 403

    # Unentitled tenant -> 403
    other = TestClient(app)
    _login(other, "other@other.test")
    assert other.get("/api/v1/assets/reports/register").status_code == 403
    assert other.get("/api/v1/assets/reports/register/export?format=xlsx").status_code == 403

    # Company B isolation -> empty dataset (0 rows)
    mgr = TestClient(app)
    m_csrf = _login(mgr, "manager@inqilab.test")
    assert mgr.post("/api/v1/context/company", headers={"X-CSRF-Token": m_csrf}, json={"company_id": ids["company_b_id"]}).status_code == 200
    r_empty = mgr.get("/api/v1/assets/reports/register")
    assert r_empty.status_code == 200
    assert r_empty.json()["total"] == 0
    assert r_empty.json()["items"] == []

    r_empty_csv = mgr.get("/api/v1/assets/reports/register/export?format=csv")
    assert r_empty_csv.status_code == 200
    assert len(list(csv.reader(io.StringIO(r_empty_csv.text)))) == 1  # header only
