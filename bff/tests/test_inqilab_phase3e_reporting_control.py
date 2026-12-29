"""Tests for INQILAB-PHASE-3E-ADVANCED-REPORTING-CONTROL-01."""

from __future__ import annotations

from pathlib import Path
from uuid import UUID

from fastapi.testclient import TestClient

from erasyntech_bff.app import create_bff_app
from erasyntech_bff.asset_reports import render_csv, render_pdf, render_xlsx
from erasyntech_bff.security import ROLE_PERMISSIONS, Permission
from erasyntech_bff.tryton_adapter import BffNotFoundError, BffValidationError

REPO_ROOT = Path(__file__).resolve().parents[2]
TENANT_A = UUID("00000000-0000-4000-8000-0000000000a1")


def test_phase3e_model_hygiene_and_rbac() -> None:
    src = (
        REPO_ROOT / "tryton-modules" / "inqilab_asset" / "inqilab_asset" / "reporting_control.py"
    ).read_text(encoding="utf-8")
    assert '__name__ = "inqilab.report.schedule"' in src
    assert "last_run_key" in src

    adapter_src = (REPO_ROOT / "bff" / "erasyntech_bff" / "tryton_adapter.py").read_text(encoding="utf-8")
    for fn in (
        "def run_inventory_report(",
        "def export_inventory_report(",
        "def get_central_approval_queue(",
        "def list_report_schedules(",
        "def create_report_schedule(",
        "def update_report_schedule(",
    ):
        assert adapter_src.count(fn) == 1, f"{fn} must appear once"

    assert Permission.REPORT_SCHEDULE_MANAGE in ROLE_PERMISSIONS["inqilab_manager"]
    assert Permission.REPORT_SCHEDULE_MANAGE not in ROLE_PERMISSIONS["inqilab_read_only"]


def test_export_renderers_and_formula_injection_protection() -> None:
    cols = ["product_name", "quantity"]
    rows = [{"product_name": "=CMD('calc')", "quantity": 5}]
    csv_bytes = render_csv(cols, rows)
    assert b"'=CMD('calc')" in csv_bytes
    xlsx_bytes = render_xlsx("on-hand", cols, rows)
    assert xlsx_bytes[:2] == b"PK"
    pdf_bytes = render_pdf("Inventory Report", cols, rows, company_label="Inqilab")
    assert pdf_bytes.startswith(b"%PDF-1.4")
    assert b"%%EOF" in pdf_bytes


class _StubCP:
    def __init__(self) -> None:
        self._accounts = {
            "mgr@test.invalid": ("inqilab_manager", frozenset({TENANT_A}), TENANT_A, 1),
            "vwr@test.invalid": ("inqilab_read_only", frozenset({TENANT_A}), TENANT_A, 1),
            "cms@test.invalid": ("cms_author", frozenset({TENANT_A}), TENANT_A, 1),
        }

    def authenticate_account(self, email: str, password: str):
        role, tids, dtid, cid = self._accounts[email]
        return (email, email, role, tids, dtid, cid, frozenset({cid}))

    def get_account_metadata(self, email: str):
        role, tids, dtid, _ = self._accounts[email]
        return (email, role, tids, dtid)

    def resolve_tenant_db(self, principal, tenant_id):
        if tenant_id not in principal.tenant_ids:
            raise PermissionError("denied")
        return "test_db"

    def check_entitlement(self, tenant_id, module_code):
        return tenant_id == TENANT_A and module_code in {"MOD-04", "MOD-05", "MOD-21"}

    def is_healthy(self):
        return True


class _StubTryton:
    def __init__(self) -> None:
        self.schedules: dict[int, dict] = {
            99: {"id": 99, "company_id": 2, "name": "Other Co", "enabled": True}
        }

    def run_inventory_report(self, db, uid, cid, *, report_key, offset=0, limit=50):
        if report_key == "bad-report":
            raise BffValidationError("Unsupported report")
        if report_key == "operational-valuation":
            return {
                "report": report_key,
                "disclaimer": "Operational informational valuation only (non-GL, non-audited; OD-04 excluded).",
                "total_operational_value": 250.0,
                "currency": "BDT",
                "columns": ["product_name", "operational_value"],
                "items": [{"product_name": "Paper", "operational_value": 250.0}],
                "total": 1,
            }
        return {"report": report_key, "columns": ["product_name"], "items": [{"product_name": "Paper"}], "total": 1}

    def export_inventory_report(self, db, uid, cid, *, report_key, fmt):
        if fmt not in {"csv", "xlsx", "pdf"}:
            raise BffValidationError("Unsupported format")
        return b"%PDF-1.4\n%%EOF\n", "application/pdf", f"{report_key}.pdf"

    def get_central_approval_queue(self, db, uid, cid):
        return {"items": [{"kind": "stock_adjustment", "id": 1, "ref": "ADJ-1", "state": "pending"}], "total": 1}

    def list_report_schedules(self, db, uid, cid, *, offset=0, limit=50):
        rows = [s for s in self.schedules.values() if s["company_id"] == cid]
        return {"items": rows, "total": len(rows), "offset": offset, "limit": limit}

    def create_report_schedule(self, db, uid, cid, *, actor_subject, name, report_key, export_format, frequency, timezone_name="UTC", filters_json=None):
        sid = len(self.schedules) + 1
        rec = {"id": sid, "company_id": cid, "name": name, "report_key": report_key, "export_format": export_format, "frequency": frequency, "timezone": timezone_name, "enabled": True}
        self.schedules[sid] = rec
        return rec

    def update_report_schedule(self, db, uid, cid, schedule_id, *, actor_subject, enabled=None, frequency=None, export_format=None):
        rec = self.schedules.get(schedule_id)
        if not rec or rec["company_id"] != cid:
            raise BffNotFoundError("Not found")
        if enabled is not None:
            rec["enabled"] = enabled
        return rec


def _login(client: TestClient, email: str) -> str:
    r = client.post("/api/v1/auth/login", json={"email": email, "password": "pw"})
    assert r.status_code == 200, r.text
    return r.json()["csrf_token"]


def test_phase3e_reports_valuation_queue_schedules_and_rbac() -> None:
    app = create_bff_app(control_plane=_StubCP(), tryton=_StubTryton())
    client = TestClient(app)

    # Unauth -> 401
    assert client.get("/api/v1/inventory/reports/on-hand").status_code == 401
    assert client.get("/api/v1/inventory/approvals/queue").status_code == 401
    assert client.get("/api/v1/inventory/report-schedules").status_code == 401

    # CMS -> 403
    _login(client, "cms@test.invalid")
    assert client.get("/api/v1/inventory/reports/on-hand").status_code == 403
    assert client.get("/api/v1/inventory/approvals/queue").status_code == 403

    # Viewer read allowed, export & schedule write denied
    csrf_vwr = _login(client, "vwr@test.invalid")
    assert client.get("/api/v1/inventory/reports/on-hand").status_code == 200
    r_val = client.get("/api/v1/inventory/reports/operational-valuation")
    assert r_val.status_code == 200
    assert "non-GL" in r_val.json()["disclaimer"]
    assert client.get("/api/v1/inventory/approvals/queue").status_code == 200
    assert client.get("/api/v1/inventory/reports/on-hand/export?format=pdf").status_code == 403
    assert client.post(
        "/api/v1/inventory/report-schedules",
        json={"name": "Weekly", "report_key": "on-hand", "export_format": "csv", "frequency": "weekly"},
        headers={"X-CSRF-Token": csrf_vwr},
    ).status_code == 403

    # Manager export & schedule CRUD + cross-company 404
    csrf_mgr = _login(client, "mgr@test.invalid")
    r_exp = client.get("/api/v1/inventory/reports/on-hand/export?format=pdf")
    assert r_exp.status_code == 200
    assert r_exp.headers["content-type"] == "application/pdf"
    assert client.get("/api/v1/inventory/reports/bad-report").status_code == 422

    r_s = client.post(
        "/api/v1/inventory/report-schedules",
        json={"name": "Weekly Stock", "report_key": "on-hand", "export_format": "pdf", "frequency": "weekly"},
        headers={"X-CSRF-Token": csrf_mgr},
    )
    assert r_s.status_code == 201
    sid = r_s.json()["id"]
    assert client.patch(
        f"/api/v1/inventory/report-schedules/{sid}",
        json={"enabled": False},
        headers={"X-CSRF-Token": csrf_mgr},
    ).status_code == 200
    assert client.patch(
        "/api/v1/inventory/report-schedules/99",
        json={"enabled": False},
        headers={"X-CSRF-Token": csrf_mgr},
    ).status_code == 404
