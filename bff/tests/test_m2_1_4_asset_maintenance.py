"""M2-1.4 Physical Fixed Asset Maintenance Tests (operational cost only, no GL)."""

from __future__ import annotations

from datetime import date, timedelta
import logging
import os
from pathlib import Path
import sqlite3
from uuid import UUID

from fastapi.testclient import TestClient
import pytest

os.environ.setdefault("TZ", "UTC")

from erasyntech_bff.app import create_bff_app  # noqa: E402
from erasyntech_bff.tryton_adapter import BffAuthError, TrytonAdapter  # noqa: E402
from erasyntech_control.errors import TenantAccessDenied  # noqa: E402
from erasyntech_control.resolution import AuthenticatedPrincipal  # noqa: E402


class _StubControlPlane:
    def __init__(self, *, db_name: str, company_a_id: int, company_b_id: int, manager_user_id: int = 1, operator_user_id: int = 1) -> None:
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
            "operator@inqilab.test": (
                "operator@inqilab.test",
                "ERP Operator",
                "erp_operator",
                frozenset({self.tenant_inqilab}),
                self.tenant_inqilab,
                operator_user_id,
                frozenset({company_a_id}),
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


def _init_sqlite_tryton(tmp_path: Path) -> tuple[str, dict[str, int], TrytonAdapter]:
    import uuid
    unique_id = uuid.uuid4().hex[:8]
    db_name = f"m2_1_4_test_{unique_id}"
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
        (p_a,) = Party.create([{"name": "Inqilab Cultural Centre"}])
        (p_b,) = Party.create([{"name": "Second Test Company"}])
        (comp_a,) = Company.create([{"party": p_a.id, "currency": bdt.id}])
        (comp_b,) = Company.create([{"party": p_b.id, "currency": bdt.id}])

        (vendor_active,) = Party.create([{"name": "Dhaka Audio Care Ltd"}])
        (vendor_inactive,) = Party.create([{"name": "Closed Vendor", "active": False}])
        (pe1,) = Party.create([{"name": "Tech Karim"}])
        (pe_b,) = Party.create([{"name": "Co B Tech"}])

        (emp_a1,) = Employee.create([{"party": pe1.id, "company": comp_a.id}])
        (emp_b1,) = Employee.create([{"party": pe_b.id, "company": comp_b.id}])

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
        # Operator requests maintenance at the BFF layer by role; at the
        # Tryton layer the create still needs model access, so the operator
        # principal is also a manager-group user.
        (operator_user,) = User.create([{
            "name": "ERP Operator",
            "login": "operator",
            "password": "TestPass!123",
            "company": comp_a.id,
            "companies": [("add", [comp_a.id])],
            "groups": [("add", [manager_group.id])],
        }])

        (storage,) = Location.search([("type", "=", "storage")], limit=1)
        (storage_2,) = Location.create([{"name": "Repair Bay", "type": "storage"}])

        ids = {
            "company_a_id": comp_a.id,
            "company_b_id": comp_b.id,
            "vendor_active_id": vendor_active.id,
            "vendor_inactive_id": vendor_inactive.id,
            "emp_a1_id": emp_a1.id,
            "emp_b1_id": emp_b1.id,
            "storage_id": storage.id,
            "storage_2_id": storage_2.id,
            "manager_user_id": manager_user.id,
            "operator_user_id": operator_user.id,
        }
    return db_name, ids, adapter


@pytest.fixture(scope="module")
def env_ctx(tmp_path_factory):
    tmp_path = tmp_path_factory.mktemp("m2_1_4")
    db_name, ids, tryton = _init_sqlite_tryton(tmp_path)
    cp = _StubControlPlane(
        db_name=db_name,
        company_a_id=ids["company_a_id"],
        company_b_id=ids["company_b_id"],
        manager_user_id=ids["manager_user_id"],
        operator_user_id=ids["operator_user_id"],
    )
    app = create_bff_app(control_plane=cp, tryton=tryton)

    mgr = TestClient(app)
    mgr.post("/api/v1/auth/login", json={"email": "manager@inqilab.test", "password": "TestPass!123"})
    csrf = mgr.cookies.get("erasyntech_csrf") or ""

    cat_id = mgr.post(
        "/api/v1/assets/categories",
        headers={"X-CSRF-Token": csrf},
        json={"name": "AV Systems", "code": "AV-01"},
    ).json()["id"]
    ids["asset_id"] = mgr.post(
        "/api/v1/assets",
        headers={"X-CSRF-Token": csrf},
        json={"name": "Projector 4K", "category_id": cat_id, "location_id": ids["storage_id"]},
    ).json()["id"]
    disposed_id = mgr.post(
        "/api/v1/assets",
        headers={"X-CSRF-Token": csrf},
        json={"name": "Scrapped Screen", "category_id": cat_id, "location_id": ids["storage_id"]},
    ).json()["id"]
    mgr.post(f"/api/v1/assets/{disposed_id}/transitions/dispose", headers={"X-CSRF-Token": csrf})
    ids["disposed_asset_id"] = disposed_id

    return {"app": app, "cp": cp, "tryton": tryton, "db_name": db_name, "ids": ids}


def _login(client: TestClient, email: str) -> str:
    r = client.post("/api/v1/auth/login", json={"email": email, "password": "TestPass!123"})
    assert r.status_code == 200, r.text
    return client.cookies.get("erasyntech_csrf") or ""


def test_maintenance_validation_provider_technician_and_cost(env_ctx):
    app = env_ctx["app"]
    ids = env_ctx["ids"]
    today = date.today()
    mgr = TestClient(app)
    csrf = _login(mgr, "manager@inqilab.test")

    # Disposed asset -> 422
    assert (
        mgr.post(
            f"/api/v1/assets/{ids['disposed_asset_id']}/maintenance",
            headers={"X-CSRF-Token": csrf},
            json={"title": "Fix", "start_date": today.isoformat()},
        ).status_code
        == 422
    )

    # Inactive service provider -> 422
    assert (
        mgr.post(
            f"/api/v1/assets/{ids['asset_id']}/maintenance",
            headers={"X-CSRF-Token": csrf},
            json={
                "title": "Lens clean",
                "start_date": today.isoformat(),
                "service_provider_id": ids["vendor_inactive_id"],
            },
        ).status_code
        == 422
    )

    # Cross-company technician employee -> 422
    assert (
        mgr.post(
            f"/api/v1/assets/{ids['asset_id']}/maintenance",
            headers={"X-CSRF-Token": csrf},
            json={
                "title": "Lens clean",
                "start_date": today.isoformat(),
                "technician_employee_id": ids["emp_b1_id"],
            },
        ).status_code
        == 422
    )

    # Expected completion < start_date -> 422
    assert (
        mgr.post(
            f"/api/v1/assets/{ids['asset_id']}/maintenance",
            headers={"X-CSRF-Token": csrf},
            json={
                "title": "Lens clean",
                "start_date": today.isoformat(),
                "expected_completion_date": (today - timedelta(days=1)).isoformat(),
            },
        ).status_code
        == 422
    )

    # Negative operational cost -> 422
    assert (
        mgr.post(
            f"/api/v1/assets/{ids['asset_id']}/maintenance",
            headers={"X-CSRF-Token": csrf},
            json={
                "title": "Lens clean",
                "start_date": today.isoformat(),
                "operational_cost": "-50.00",
            },
        ).status_code
        == 422
    )


def test_maintenance_lifecycle_availability_immutability_and_audit(env_ctx, caplog):
    caplog.set_level(logging.INFO, logger="erasyntech.bff.audit")
    app = env_ctx["app"]
    ids = env_ctx["ids"]
    asset_id = ids["asset_id"]
    today = date.today()
    tryton: TrytonAdapter = env_ctx["tryton"]
    db_name = env_ctx["db_name"]

    op = TestClient(app)
    op_csrf = _login(op, "operator@inqilab.test")
    mgr = TestClient(app)
    mgr_csrf = _login(mgr, "manager@inqilab.test")

    # 1. Operator submits -> pending, manager rejects -> rejected
    r_m1 = op.post(
        f"/api/v1/assets/{asset_id}/maintenance",
        headers={"X-CSRF-Token": op_csrf},
        json={
            "maintenance_type": "preventive",
            "title": "Annual Calibration",
            "start_date": today.isoformat(),
            "service_provider_id": ids["vendor_active_id"],
            "technician_name": "External Tech Rahim",
        },
    )
    assert r_m1.status_code == 201, r_m1.text
    m1_id = r_m1.json()["id"]
    assert r_m1.json()["state"] == "pending"

    # Operator cannot approve/reject/start/complete/cancel
    assert op.post(f"/api/v1/assets/maintenance/{m1_id}/approve", headers={"X-CSRF-Token": op_csrf}).status_code == 403
    assert op.post(f"/api/v1/assets/maintenance/{m1_id}/cancel", headers={"X-CSRF-Token": op_csrf}).status_code == 403

    r_rej = mgr.post(
        f"/api/v1/assets/maintenance/{m1_id}/reject",
        headers={"X-CSRF-Token": mgr_csrf},
        json={"reason": "Defer to next month"},
    )
    assert r_rej.status_code == 200
    assert r_rej.json()["state"] == "rejected"

    # 2. Submit second request -> approve -> cancel
    r_m2 = op.post(
        f"/api/v1/assets/{asset_id}/maintenance",
        headers={"X-CSRF-Token": op_csrf},
        json={"title": "Lamp Check", "start_date": today.isoformat(), "technician_employee_id": ids["emp_a1_id"]},
    )
    assert r_m2.status_code == 201
    m2_id = r_m2.json()["id"]
    assert mgr.post(f"/api/v1/assets/maintenance/{m2_id}/approve", headers={"X-CSRF-Token": mgr_csrf}).status_code == 200
    r_can = mgr.post(
        f"/api/v1/assets/maintenance/{m2_id}/cancel",
        headers={"X-CSRF-Token": mgr_csrf},
        json={"reason": "Spare delayed"},
    )
    assert r_can.status_code == 200
    assert r_can.json()["state"] == "cancelled"

    # 3. Submit third request -> approve -> start -> test availability blocks -> complete
    r_m3 = op.post(
        f"/api/v1/assets/{asset_id}/maintenance",
        headers={"X-CSRF-Token": op_csrf},
        json={
            "maintenance_type": "corrective",
            "title": "Lamp Replacement",
            "start_date": today.isoformat(),
            "expected_completion_date": (today + timedelta(days=2)).isoformat(),
            "service_provider_id": ids["vendor_active_id"],
            "location_id": ids["storage_2_id"],
        },
    )
    assert r_m3.status_code == 201
    m3_id = r_m3.json()["id"]

    # Duplicate conflicting active/pending maintenance -> 422
    assert (
        op.post(
            f"/api/v1/assets/{asset_id}/maintenance",
            headers={"X-CSRF-Token": op_csrf},
            json={"title": "Duplicate", "start_date": today.isoformat()},
        ).status_code
        == 422
    )

    assert mgr.post(f"/api/v1/assets/maintenance/{m3_id}/approve", headers={"X-CSRF-Token": mgr_csrf}).status_code == 200
    assert mgr.post(f"/api/v1/assets/maintenance/{m3_id}/start", headers={"X-CSRF-Token": mgr_csrf}).status_code == 200

    # In-progress maintenance cannot be cancelled -> 422
    assert mgr.post(f"/api/v1/assets/maintenance/{m3_id}/cancel", headers={"X-CSRF-Token": mgr_csrf}).status_code == 422

    # Assignment and transfer blocked while asset is in approved/in_progress maintenance -> 422
    assert (
        mgr.post(
            f"/api/v1/assets/{asset_id}/assignments",
            headers={"X-CSRF-Token": mgr_csrf},
            json={"employee_id": ids["emp_a1_id"], "effective_date": today.isoformat(), "auto_approve": True},
        ).status_code
        == 422
    )
    assert (
        mgr.post(
            f"/api/v1/assets/{asset_id}/transfers",
            headers={"X-CSRF-Token": mgr_csrf},
            json={"to_location_id": ids["storage_2_id"], "effective_date": today.isoformat(), "auto_approve": True},
        ).status_code
        == 422
    )

    # Complete with actual_completion_date < start_date -> 422
    assert (
        mgr.post(
            f"/api/v1/assets/maintenance/{m3_id}/complete",
            headers={"X-CSRF-Token": mgr_csrf},
            json={"actual_completion_date": (today - timedelta(days=1)).isoformat()},
        ).status_code
        == 422
    )

    # Complete with operational cost
    r_comp = mgr.post(
        f"/api/v1/assets/maintenance/{m3_id}/complete",
        headers={"X-CSRF-Token": mgr_csrf},
        json={
            "actual_completion_date": today.isoformat(),
            "operational_cost": "4500.50",
            "notes": "Replaced OEM lamp",
        },
    )
    assert r_comp.status_code == 200, r_comp.text
    assert r_comp.json()["state"] == "completed"
    assert r_comp.json()["operational_cost"] == "4500.50"
    assert r_comp.json()["currency"] == "BDT"

    # Completed record immutability
    with pytest.raises(Exception, match="immutable"):
        with tryton._tx(db_name, 1, company_id=ids["company_a_id"], readonly=False, check_access=False) as (_, pool):
            Maint = pool.get("inqilab.asset.maintenance")
            Maint.write([Maint(m3_id)], {"title": "Tampered"})

    # Asset is now available for assignment again
    r_assign = mgr.post(
        f"/api/v1/assets/{asset_id}/assignments",
        headers={"X-CSRF-Token": mgr_csrf},
        json={"employee_id": ids["emp_a1_id"], "effective_date": today.isoformat(), "auto_approve": True},
    )
    assert r_assign.status_code == 201

    # History preserved
    r_list = mgr.get(f"/api/v1/assets/{asset_id}/maintenance")
    assert r_list.status_code == 200
    assert r_list.json()["total"] == 3
    assert {item["state"] for item in r_list.json()["items"]} == {"rejected", "cancelled", "completed"}

    audit_text = " ".join(rec.message for rec in caplog.records)
    for ev in (
        "asset_maintenance_request",
        "asset_maintenance_reject",
        "asset_maintenance_approve",
        "asset_maintenance_cancel",
        "asset_maintenance_start",
        "asset_maintenance_complete",
    ):
        assert ev in audit_text


def test_maintenance_security_and_isolation(env_ctx):
    app = env_ctx["app"]
    ids = env_ctx["ids"]
    asset_id = ids["asset_id"]

    viewer = TestClient(app)
    v_csrf = _login(viewer, "viewer@inqilab.test")
    assert viewer.get(f"/api/v1/assets/{asset_id}/maintenance").status_code == 200
    assert (
        viewer.post(
            f"/api/v1/assets/{asset_id}/maintenance",
            headers={"X-CSRF-Token": v_csrf},
            json={"title": "Viewer Probe", "start_date": date.today().isoformat()},
        ).status_code
        == 403
    )

    other = TestClient(app)
    _login(other, "other@other.test")
    assert other.get(f"/api/v1/assets/{asset_id}/maintenance").status_code == 403

    mgr = TestClient(app)
    m_csrf = _login(mgr, "manager@inqilab.test")
    assert (
        mgr.post(
            "/api/v1/context/company",
            headers={"X-CSRF-Token": m_csrf},
            json={"company_id": ids["company_b_id"]},
        ).status_code
        == 200
    )
    assert mgr.get(f"/api/v1/assets/{asset_id}/maintenance").status_code == 404
