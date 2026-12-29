"""Tests for INQILAB-PHASE-3C-1-SUPPLIER-MANAGEMENT-01."""

from __future__ import annotations

from pathlib import Path
from uuid import UUID

from fastapi.testclient import TestClient

from erasyntech_bff.app import create_bff_app
from erasyntech_bff.security import ROLE_PERMISSIONS, Permission
from erasyntech_bff.tryton_adapter import BffNotFoundError, BffValidationError

REPO_ROOT = Path(__file__).resolve().parents[2]
TENANT_A = UUID("00000000-0000-4000-8000-0000000000a1")


def test_supplier_model_hygiene_and_rbac_grants() -> None:
    src = (
        REPO_ROOT / "tryton-modules" / "inqilab_asset" / "inqilab_asset" / "procurement.py"
    ).read_text(encoding="utf-8")
    assert '__name__ = "inqilab.supplier"' in src
    assert 'fields.Many2One("party.party"' in src
    assert "company_supplier_code_uniq" in src
    assert "company_party_uniq" in src

    adapter_src = (REPO_ROOT / "bff" / "erasyntech_bff" / "tryton_adapter.py").read_text(
        encoding="utf-8"
    )
    for fn in (
        "def list_suppliers(",
        "def get_supplier(",
        "def create_supplier(",
        "def update_supplier(",
    ):
        assert adapter_src.count(fn) == 1, f"{fn} must appear once"

    assert Permission.SUPPLIER_READ in ROLE_PERMISSIONS["inqilab_manager"]
    assert Permission.SUPPLIER_WRITE in ROLE_PERMISSIONS["inqilab_manager"]
    assert Permission.SUPPLIER_READ in ROLE_PERMISSIONS["inqilab_read_only"]
    assert Permission.SUPPLIER_WRITE not in ROLE_PERMISSIONS["inqilab_read_only"]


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
        self.suppliers: dict[int, dict] = {
            99: {
                "id": 99,
                "company_id": 2,
                "party_id": 99,
                "supplier_code": "OTH-01",
                "name": "Other Co Vendor",
                "active": True,
                "audit_events": [],
            }
        }
        self._next_id = 1
        self._next_party = 10

    def list_suppliers(self, db, uid, cid, *, search=None, active=None, offset=0, limit=50):
        rows = [s for s in self.suppliers.values() if s["company_id"] == cid]
        if active is not None:
            rows = [s for s in rows if s["active"] == active]
        if search:
            q = search.lower()
            rows = [s for s in rows if q in s["name"].lower() or q in s["supplier_code"].lower()]
        return {"items": rows[offset : offset + limit], "total": len(rows), "offset": offset, "limit": limit}

    def get_supplier(self, db, uid, cid, supplier_id):
        rec = self.suppliers.get(supplier_id)
        if not rec or rec["company_id"] != cid:
            raise BffNotFoundError("Supplier not found in active company")
        return rec

    def create_supplier(
        self, db, uid, cid, *, actor_subject, supplier_code, name, party_id=None, contact_person=None, phone=None, email=None, address=None, notes=None
    ):
        code = supplier_code.strip().upper()
        if email and "@" not in email:
            raise BffValidationError("Invalid supplier email address.")
        for s in self.suppliers.values():
            if s["company_id"] == cid and s["supplier_code"] == code:
                raise BffValidationError("Duplicate supplier code")
            if party_id is not None and s["company_id"] == cid and s["party_id"] == party_id:
                raise BffValidationError("Duplicate supplier party")
        pid = party_id or self._next_party
        if party_id is None:
            self._next_party += 1
        sid = self._next_id
        self._next_id += 1
        rec = {
            "id": sid,
            "company_id": cid,
            "party_id": pid,
            "supplier_code": code,
            "name": name.strip(),
            "contact_person": contact_person,
            "phone": phone,
            "email": email,
            "address": address,
            "notes": notes,
            "active": True,
            "audit_events": [{"id": 1, "event_type": "supplier_created", "actor": actor_subject}],
        }
        self.suppliers[sid] = rec
        return rec

    def update_supplier(
        self, db, uid, cid, supplier_id, *, actor_subject, name=None, contact_person=None, phone=None, email=None, address=None, notes=None, active=None
    ):
        rec = self.suppliers.get(supplier_id)
        if not rec or rec["company_id"] != cid:
            raise BffNotFoundError("Supplier not found in active company")
        if email and "@" not in email:
            raise BffValidationError("Invalid supplier email address.")
        if name is not None:
            rec["name"] = name
        if contact_person is not None:
            rec["contact_person"] = contact_person
        if active is not None:
            rec["active"] = active
            rec["audit_events"].append({"id": len(rec["audit_events"]) + 1, "event_type": "supplier_deactivated" if not active else "supplier_activated", "actor": actor_subject})
        return rec


def _login(client: TestClient, email: str) -> str:
    r = client.post("/api/v1/auth/login", json={"email": email, "password": "pw"})
    assert r.status_code == 200, r.text
    return r.json()["csrf_token"]


def test_phase3c1_supplier_crud_validation_rbac_and_isolation() -> None:
    app = create_bff_app(control_plane=_StubCP(), tryton=_StubTryton())
    client = TestClient(app)

    # Unauthenticated -> 401
    assert client.get("/api/v1/inventory/suppliers").status_code == 401
    assert client.post("/api/v1/inventory/suppliers", json={"supplier_code": "S1", "name": "A"}).status_code == 401

    # CMS Author -> 403
    csrf_cms = _login(client, "cms@test.invalid")
    assert client.get("/api/v1/inventory/suppliers").status_code == 403
    assert (
        client.post(
            "/api/v1/inventory/suppliers",
            json={"supplier_code": "S1", "name": "A"},
            headers={"X-CSRF-Token": csrf_cms},
        ).status_code
        == 403
    )

    # Manager creates supplier
    csrf_mgr = _login(client, "mgr@test.invalid")
    r_bad = client.post(
        "/api/v1/inventory/suppliers",
        json={"supplier_code": "SUP-01", "name": "Bad Email", "email": "not-an-email"},
        headers={"X-CSRF-Token": csrf_mgr},
    )
    assert r_bad.status_code == 422

    r_create = client.post(
        "/api/v1/inventory/suppliers",
        json={
            "supplier_code": "sup-01",
            "name": "Bengal Audio House",
            "contact_person": "Rafiq",
            "phone": "01700000000",
            "email": "sales@bengalaudio.test",
            "address": "Dhaka",
        },
        headers={"X-CSRF-Token": csrf_mgr},
    )
    assert r_create.status_code == 201
    sid = r_create.json()["id"]
    pid = r_create.json()["party_id"]
    assert r_create.json()["supplier_code"] == "SUP-01"

    # Duplicate code & duplicate party rejected
    assert (
        client.post(
            "/api/v1/inventory/suppliers",
            json={"supplier_code": "SUP-01", "name": "Dup Code"},
            headers={"X-CSRF-Token": csrf_mgr},
        ).status_code
        == 422
    )
    assert (
        client.post(
            "/api/v1/inventory/suppliers",
            json={"supplier_code": "SUP-02", "name": "Dup Party", "party_id": pid},
            headers={"X-CSRF-Token": csrf_mgr},
        ).status_code
        == 422
    )

    # Cross-company -> 404
    assert client.get("/api/v1/inventory/suppliers/99").status_code == 404
    assert (
        client.patch(
            "/api/v1/inventory/suppliers/99",
            json={"active": False},
            headers={"X-CSRF-Token": csrf_mgr},
        ).status_code
        == 404
    )

    # Search & deactivate
    assert client.get("/api/v1/inventory/suppliers?search=Bengal").json()["total"] == 1
    assert client.get("/api/v1/inventory/suppliers?search=Nope").json()["total"] == 0
    assert (
        client.patch(
            f"/api/v1/inventory/suppliers/{sid}",
            json={"active": False},
            headers={"X-CSRF-Token": csrf_mgr},
        ).status_code
        == 200
    )
    assert client.get("/api/v1/inventory/suppliers?active=true").json()["total"] == 0
    assert client.get("/api/v1/inventory/suppliers?active=false").json()["total"] == 1
    detail = client.get(f"/api/v1/inventory/suppliers/{sid}").json()
    assert [e["event_type"] for e in detail["audit_events"]] == [
        "supplier_created",
        "supplier_deactivated",
    ]

    # Viewer read-only
    csrf_vwr = _login(client, "vwr@test.invalid")
    assert client.get("/api/v1/inventory/suppliers").status_code == 200
    assert client.get(f"/api/v1/inventory/suppliers/{sid}").status_code == 200
    assert (
        client.post(
            "/api/v1/inventory/suppliers",
            json={"supplier_code": "SUP-03", "name": "No"},
            headers={"X-CSRF-Token": csrf_vwr},
        ).status_code
        == 403
    )
    assert (
        client.patch(
            f"/api/v1/inventory/suppliers/{sid}",
            json={"active": True},
            headers={"X-CSRF-Token": csrf_vwr},
        ).status_code
        == 403
    )
