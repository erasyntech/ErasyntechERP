"""M2-1.3 Physical Fixed Asset Assignment, Transfer & History Tests."""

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
        self.entitled = {
            self.tenant_inqilab: {"MOD-04", "MOD-21"},
            self.tenant_other: set(),
        }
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


def _init_sqlite_tryton(tmp_path: Path) -> tuple[Path, str, dict[str, int], TrytonAdapter]:
    import uuid
    unique_id = uuid.uuid4().hex[:8]
    db_name = f"m2_1_3_test_{unique_id}"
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

        (pe1,) = Party.create([{"name": "Amina Rahman"}])
        (pe2,) = Party.create([{"name": "Tariq Hasan"}])
        (pe_expired,) = Party.create([{"name": "Former Staff"}])
        (pe_b,) = Party.create([{"name": "Company B Staff"}])

        (emp_a1,) = Employee.create([{"party": pe1.id, "company": comp_a.id}])
        (emp_a2,) = Employee.create([{"party": pe2.id, "company": comp_a.id}])
        (emp_expired,) = Employee.create(
            [
                {
                    "party": pe_expired.id,
                    "company": comp_a.id,
                    "start_date": date(2020, 1, 1),
                    "end_date": date(2024, 12, 31),
                }
            ]
        )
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
        # Operator requests assignments/transfers at the BFF layer by role;
        # at the Tryton layer the request create still needs model access,
        # so the operator principal is also a manager-group user.
        (operator_user,) = User.create([{
            "name": "ERP Operator",
            "login": "operator",
            "password": "TestPass!123",
            "company": comp_a.id,
            "companies": [("add", [comp_a.id])],
            "groups": [("add", [manager_group.id])],
        }])

        (wh,) = Location.search([("type", "=", "warehouse")], limit=1)
        (storage,) = Location.search([("type", "=", "storage")], limit=1)
        (storage_2,) = Location.create([{"name": "Auditorium Backstage", "type": "storage"}])
        (view_loc,) = Location.create([{"name": "View Only", "type": "view"}])

        ids = {
            "company_a_id": comp_a.id,
            "company_b_id": comp_b.id,
            "emp_a1_id": emp_a1.id,
            "emp_a2_id": emp_a2.id,
            "emp_expired_id": emp_expired.id,
            "emp_b1_id": emp_b1.id,
            "warehouse_id": wh.id,
            "storage_id": storage.id,
            "storage_2_id": storage_2.id,
            "view_loc_id": view_loc.id,
            "manager_user_id": manager_user.id,
            "operator_user_id": operator_user.id,
        }
    return db_name, ids, adapter


@pytest.fixture(scope="module")
def env_ctx(tmp_path_factory):
    tmp_path = tmp_path_factory.mktemp("m2_1_3")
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
    r_login = mgr.post("/api/v1/auth/login", json={"email": "manager@inqilab.test", "password": "TestPass!123"})
    assert r_login.status_code == 200
    csrf = mgr.cookies.get("erasyntech_csrf") or ""

    r_cat = mgr.post(
        "/api/v1/assets/categories",
        headers={"X-CSRF-Token": csrf},
        json={"name": "Stage Equipment", "code": "STG-01"},
    )
    assert r_cat.status_code == 201
    ids["cat_a_id"] = r_cat.json()["id"]

    r_asset = mgr.post(
        "/api/v1/assets",
        headers={"X-CSRF-Token": csrf},
        json={"name": "Digital Mixer", "category_id": ids["cat_a_id"], "location_id": ids["storage_id"]},
    )
    assert r_asset.status_code == 201
    ids["asset_id"] = r_asset.json()["id"]

    r_disposed = mgr.post(
        "/api/v1/assets",
        headers={"X-CSRF-Token": csrf},
        json={"name": "Broken Amp", "category_id": ids["cat_a_id"], "location_id": ids["storage_id"]},
    )
    assert r_disposed.status_code == 201
    ids["disposed_asset_id"] = r_disposed.json()["id"]
    assert (
        mgr.post(
            f"/api/v1/assets/{ids['disposed_asset_id']}/transitions/dispose",
            headers={"X-CSRF-Token": csrf},
        ).status_code
        == 200
    )

    return {"app": app, "cp": cp, "tryton": tryton, "db_name": db_name, "ids": ids}


def _login(client: TestClient, email: str) -> str:
    r = client.post("/api/v1/auth/login", json={"email": email, "password": "TestPass!123"})
    assert r.status_code == 200, r.text
    return client.cookies.get("erasyntech_csrf") or ""


def test_employee_eligibility_and_company_membership(env_ctx):
    app = env_ctx["app"]
    ids = env_ctx["ids"]
    mgr = TestClient(app)
    csrf = _login(mgr, "manager@inqilab.test")

    r_emps = mgr.get("/api/v1/assets/employees")
    assert r_emps.status_code == 200
    emp_ids = {item["id"] for item in r_emps.json()["items"]}
    assert ids["emp_a1_id"] in emp_ids
    assert ids["emp_a2_id"] in emp_ids
    assert ids["emp_expired_id"] not in emp_ids
    assert ids["emp_b1_id"] not in emp_ids

    # Expired employee rejected
    r_exp = mgr.post(
        f"/api/v1/assets/{ids['asset_id']}/assignments",
        headers={"X-CSRF-Token": csrf},
        json={
            "employee_id": ids["emp_expired_id"],
            "effective_date": date.today().isoformat(),
            "auto_approve": True,
        },
    )
    assert r_exp.status_code == 422

    # Cross-company employee rejected
    r_cross = mgr.post(
        f"/api/v1/assets/{ids['asset_id']}/assignments",
        headers={"X-CSRF-Token": csrf},
        json={
            "employee_id": ids["emp_b1_id"],
            "effective_date": date.today().isoformat(),
            "auto_approve": True,
        },
    )
    assert r_cross.status_code == 422

    # Disposed asset assignment & transfer rejected
    r_disp = mgr.post(
        f"/api/v1/assets/{ids['disposed_asset_id']}/assignments",
        headers={"X-CSRF-Token": csrf},
        json={"employee_id": ids["emp_a1_id"], "effective_date": date.today().isoformat()},
    )
    assert r_disp.status_code == 422

    r_disp_t = mgr.post(
        f"/api/v1/assets/{ids['disposed_asset_id']}/transfers",
        headers={"X-CSRF-Token": csrf},
        json={"to_location_id": ids["storage_2_id"], "effective_date": date.today().isoformat()},
    )
    assert r_disp_t.status_code == 422


def test_assignment_approval_rejection_return_and_history(env_ctx, caplog):
    caplog.set_level(logging.INFO, logger="erasyntech.bff.audit")
    app = env_ctx["app"]
    ids = env_ctx["ids"]
    asset_id = ids["asset_id"]
    today = date.today()

    op = TestClient(app)
    op_csrf = _login(op, "operator@inqilab.test")
    mgr = TestClient(app)
    mgr_csrf = _login(mgr, "manager@inqilab.test")

    # Operator requests assignment -> pending
    r_req1 = op.post(
        f"/api/v1/assets/{asset_id}/assignments",
        headers={"X-CSRF-Token": op_csrf},
        json={"employee_id": ids["emp_a1_id"], "effective_date": today.isoformat(), "notes": "Sound check"},
    )
    assert r_req1.status_code == 201, r_req1.text
    a1_id = r_req1.json()["id"]
    assert r_req1.json()["state"] == "pending"
    assert r_req1.json()["requested_by"] == "operator@inqilab.test"

    # Operator cannot approve, reject, return, or auto_approve
    assert op.post(f"/api/v1/assets/assignments/{a1_id}/approve", headers={"X-CSRF-Token": op_csrf}).status_code == 403
    assert op.post(f"/api/v1/assets/assignments/{a1_id}/reject", headers={"X-CSRF-Token": op_csrf}).status_code == 403
    assert (
        op.post(
            f"/api/v1/assets/{asset_id}/assignments",
            headers={"X-CSRF-Token": op_csrf},
            json={"employee_id": ids["emp_a1_id"], "effective_date": today.isoformat(), "auto_approve": True},
        ).status_code
        == 403
    )

    # Manager rejects first request
    r_rej = mgr.post(
        f"/api/v1/assets/assignments/{a1_id}/reject",
        headers={"X-CSRF-Token": mgr_csrf},
        json={"reason": "Wrong event date"},
    )
    assert r_rej.status_code == 200
    assert r_rej.json()["state"] == "rejected"
    assert r_rej.json()["rejection_reason"] == "Wrong event date"

    # Approving already-rejected assignment -> 422
    assert mgr.post(f"/api/v1/assets/assignments/{a1_id}/approve", headers={"X-CSRF-Token": mgr_csrf}).status_code == 422

    # Operator requests again -> manager approves -> active
    r_req2 = op.post(
        f"/api/v1/assets/{asset_id}/assignments",
        headers={"X-CSRF-Token": op_csrf},
        json={"employee_id": ids["emp_a1_id"], "effective_date": today.isoformat()},
    )
    assert r_req2.status_code == 201
    a2_id = r_req2.json()["id"]

    r_app = mgr.post(f"/api/v1/assets/assignments/{a2_id}/approve", headers={"X-CSRF-Token": mgr_csrf})
    assert r_app.status_code == 200, r_app.text
    assert r_app.json()["state"] == "active"
    assert r_app.json()["approved_by"] == "manager@inqilab.test"

    # Conflicting active assignment rejected (422)
    r_dup = mgr.post(
        f"/api/v1/assets/{asset_id}/assignments",
        headers={"X-CSRF-Token": mgr_csrf},
        json={"employee_id": ids["emp_a2_id"], "effective_date": today.isoformat(), "auto_approve": True},
    )
    assert r_dup.status_code == 422

    # Return date < effective_date rejected (422)
    r_bad_ret = mgr.post(
        f"/api/v1/assets/assignments/{a2_id}/return",
        headers={"X-CSRF-Token": mgr_csrf},
        json={"return_date": (today - timedelta(days=1)).isoformat()},
    )
    assert r_bad_ret.status_code == 422

    # Valid return -> returned
    r_ret = mgr.post(
        f"/api/v1/assets/assignments/{a2_id}/return",
        headers={"X-CSRF-Token": mgr_csrf},
        json={"return_date": today.isoformat(), "location_id": ids["warehouse_id"]},
    )
    assert r_ret.status_code == 200, r_ret.text
    assert r_ret.json()["state"] == "returned"
    assert r_ret.json()["return_date"] == today.isoformat()

    # History preserves both rejected and returned assignments
    r_hist = mgr.get(f"/api/v1/assets/{asset_id}/assignments")
    assert r_hist.status_code == 200
    assert r_hist.json()["total"] == 2
    assert {item["state"] for item in r_hist.json()["items"]} == {"returned", "rejected"}

    audit_text = " ".join(rec.message for rec in caplog.records)
    for ev in ("asset_assignment_create", "asset_assignment_reject", "asset_assignment_approve", "asset_assignment_return"):
        assert ev in audit_text


def test_employee_and_location_transfers_and_audit_history(env_ctx):
    app = env_ctx["app"]
    ids = env_ctx["ids"]
    asset_id = ids["asset_id"]
    today = date.today()

    mgr = TestClient(app)
    csrf = _login(mgr, "manager@inqilab.test")
    op = TestClient(app)
    op_csrf = _login(op, "operator@inqilab.test")

    # Assign asset to emp_a1
    r_assign = mgr.post(
        f"/api/v1/assets/{asset_id}/assignments",
        headers={"X-CSRF-Token": csrf},
        json={"employee_id": ids["emp_a1_id"], "effective_date": today.isoformat(), "auto_approve": True},
    )
    assert r_assign.status_code == 201
    first_assign_id = r_assign.json()["id"]

    # Operator requests employee-to-employee transfer -> pending
    r_t1 = op.post(
        f"/api/v1/assets/{asset_id}/transfers",
        headers={"X-CSRF-Token": op_csrf},
        json={"to_employee_id": ids["emp_a2_id"], "effective_date": today.isoformat(), "reason": "Shift handoff"},
    )
    assert r_t1.status_code == 201, r_t1.text
    t1_id = r_t1.json()["id"]
    assert r_t1.json()["state"] == "pending"
    assert r_t1.json()["from_employee"]["id"] == ids["emp_a1_id"]

    # Conflicting pending transfer rejected (422)
    assert (
        op.post(
            f"/api/v1/assets/{asset_id}/transfers",
            headers={"X-CSRF-Token": op_csrf},
            json={"to_location_id": ids["storage_2_id"], "effective_date": today.isoformat()},
        ).status_code
        == 422
    )

    # Manager approves employee transfer -> closes first assignment, creates active assignment for emp_a2
    r_t1_app = mgr.post(f"/api/v1/assets/transfers/{t1_id}/approve", headers={"X-CSRF-Token": csrf})
    assert r_t1_app.status_code == 200, r_t1_app.text
    assert r_t1_app.json()["state"] == "completed"

    assignments = mgr.get(f"/api/v1/assets/{asset_id}/assignments").json()["items"]
    by_id = {a["id"]: a for a in assignments}
    assert by_id[first_assign_id]["state"] == "returned"
    active_list = [a for a in assignments if a["state"] == "active"]
    assert len(active_list) == 1
    assert active_list[0]["employee"]["id"] == ids["emp_a2_id"]

    # Location-to-location transfer (invalid view location rejected -> 422)
    assert (
        mgr.post(
            f"/api/v1/assets/{asset_id}/transfers",
            headers={"X-CSRF-Token": csrf},
            json={"to_location_id": ids["view_loc_id"], "effective_date": today.isoformat(), "auto_approve": True},
        ).status_code
        == 422
    )

    r_t2 = mgr.post(
        f"/api/v1/assets/{asset_id}/transfers",
        headers={"X-CSRF-Token": csrf},
        json={"to_location_id": ids["storage_2_id"], "effective_date": today.isoformat(), "auto_approve": True},
    )
    assert r_t2.status_code == 201, r_t2.text
    assert r_t2.json()["state"] == "completed"
    assert r_t2.json()["to_location"]["id"] == ids["storage_2_id"]

    r_asset = mgr.get(f"/api/v1/assets/{asset_id}")
    assert r_asset.json()["location"]["id"] == ids["storage_2_id"]

    # Complete history endpoint
    r_full = mgr.get(f"/api/v1/assets/{asset_id}/history")
    assert r_full.status_code == 200
    body = r_full.json()
    assert len(body["assignments"]) >= 3
    assert len(body["transfers"]) == 2
    assert len(body["audit_events"]) >= 6


def test_security_tenant_company_isolation_and_viewer_denial(env_ctx):
    app = env_ctx["app"]
    ids = env_ctx["ids"]
    asset_id = ids["asset_id"]

    # Read-only viewer cannot request assignment or transfer
    viewer = TestClient(app)
    v_csrf = _login(viewer, "viewer@inqilab.test")
    assert viewer.get(f"/api/v1/assets/{asset_id}/history").status_code == 200
    assert (
        viewer.post(
            f"/api/v1/assets/{asset_id}/assignments",
            headers={"X-CSRF-Token": v_csrf},
            json={"employee_id": ids["emp_a1_id"], "effective_date": date.today().isoformat()},
        ).status_code
        == 403
    )

    # Unentitled tenant -> 403
    other = TestClient(app)
    _login(other, "other@other.test")
    assert other.get(f"/api/v1/assets/{asset_id}/history").status_code == 403

    # Cross-company isolation -> 404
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
    assert mgr.get(f"/api/v1/assets/{asset_id}/assignments").status_code == 404
    assert mgr.get(f"/api/v1/assets/{asset_id}/history").status_code == 404
