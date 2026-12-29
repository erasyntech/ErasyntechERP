"""Tests for INQILAB-PHASE-3B-1-STOCK-VISIBILITY-AND-BUGFIX-01."""

from __future__ import annotations

from pathlib import Path
from uuid import UUID

from fastapi.testclient import TestClient

from erasyntech_bff.app import create_bff_app
from erasyntech_bff.security import ROLE_PERMISSIONS, Permission
from erasyntech_bff.tryton_adapter import BffNotFoundError

REPO_ROOT = Path(__file__).resolve().parents[2]
TENANT_A = UUID("00000000-0000-4000-8000-0000000000a1")


def test_phase3b1_granular_permissions_least_privilege() -> None:
    mgr = ROLE_PERMISSIONS["inqilab_manager"]
    vwr = ROLE_PERMISSIONS["inqilab_read_only"]
    expected = {
        Permission.INVENTORY_WAREHOUSE_WRITE,
        Permission.INVENTORY_ADJUST_APPROVE,
        Permission.INVENTORY_TRANSFER_APPROVE,
        Permission.INVENTORY_AUDIT_READ,
    }
    assert expected <= mgr
    assert vwr.isdisjoint(expected)
    assert "cms_author" not in ROLE_PERMISSIONS


def test_tryton_adapter_and_frontend_shipment_payload_hygiene() -> None:
    adapter_src = (REPO_ROOT / "bff" / "erasyntech_bff" / "tryton_adapter.py").read_text(
        encoding="utf-8"
    )
    for fn in (
        "def get_inventory_on_hand(",
        "def list_stock_shipments(",
        "def get_stock_shipment(",
        "def list_stock_inventories(",
        "def get_stock_inventory(",
        "def create_stock_location(",
        "def update_stock_location(",
    ):
        assert adapter_src.count(fn) == 1, f"{fn} must appear exactly once"

    page_src = (
        REPO_ROOT
        / "frontend"
        / "src"
        / "app"
        / "(app)"
        / "workspace"
        / "inqilab"
        / "consumables"
        / "page.tsx"
    ).read_text(encoding="utf-8")
    assert "lines: [{ product_id: productId, quantity }]" in page_src
    assert "moves: [{" not in page_src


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
        self.locations: dict[int, dict] = {
            1: {"id": 1, "name": "Main Store", "code": "MAIN", "type": "storage", "active": True, "parent_id": None}
        }
        self.shipments: dict[tuple[int, str, int], dict] = {
            (1, "internal", 11): {
                "id": 11,
                "kind": "internal",
                "company_id": 1,
                "number": "INT-001",
                "state": "draft",
                "line_count": 1,
                "lines": [{"id": 101, "product_id": 5, "product_name": "Paper", "quantity": 10.0}],
            },
            (2, "internal", 22): {
                "id": 22,
                "kind": "internal",
                "company_id": 2,
                "number": "INT-002",
                "state": "draft",
                "line_count": 1,
                "lines": [],
            },
        }
        self.counts: dict[tuple[int, int], dict] = {
            (1, 31): {
                "id": 31,
                "company_id": 1,
                "location": {"id": 1, "name": "Main Store"},
                "date": "2026-12-28",
                "state": "draft",
                "line_count": 1,
                "total_variance": -2.0,
                "lines": [
                    {
                        "id": 201,
                        "product_id": 5,
                        "product_code": "PAP-1",
                        "product_name": "Paper",
                        "expected_quantity": 10.0,
                        "quantity": 8.0,
                        "variance": -2.0,
                    }
                ],
            },
            (2, 32): {"id": 32, "company_id": 2, "state": "draft", "lines": []},
        }

    def get_inventory_on_hand(self, db_name, user_id, company_id, *, product_id=None, location_id=None, offset=0, limit=50):
        rows = (
            [{"product_id": 5, "product_name": "Paper", "location_id": 1, "location_name": "Main Store", "quantity": 10.0}]
            if company_id == 1
            else []
        )
        return {"items": rows, "total": len(rows), "offset": offset, "limit": limit}

    def list_stock_shipments(self, db_name, user_id, company_id, *, kind=None, state=None, offset=0, limit=50):
        rows = [v for (cid, k, _), v in self.shipments.items() if cid == company_id and (kind is None or k == kind)]
        return {"items": rows, "total": len(rows), "offset": offset, "limit": limit}

    def get_stock_shipment(self, db_name, user_id, company_id, *, kind, shipment_id):
        rec = self.shipments.get((company_id, kind, shipment_id))
        if not rec:
            raise BffNotFoundError("Shipment not found in active company")
        return rec

    def list_stock_inventories(self, db_name, user_id, company_id, *, state=None, location_id=None, offset=0, limit=50):
        rows = [v for (cid, _), v in self.counts.items() if cid == company_id]
        return {"items": rows, "total": len(rows), "offset": offset, "limit": limit}

    def get_stock_inventory(self, db_name, user_id, company_id, inventory_id):
        rec = self.counts.get((company_id, inventory_id))
        if not rec:
            raise BffNotFoundError("Stock inventory count not found in active company")
        return rec

    def create_stock_location(self, db_name, user_id, company_id, *, name, loc_type="storage", code=None, parent_id=None):
        new_id = max(self.locations) + 1
        rec = {"id": new_id, "name": name, "code": code, "type": loc_type, "active": True, "parent_id": parent_id}
        self.locations[new_id] = rec
        return rec

    def update_stock_location(self, db_name, user_id, company_id, location_id, *, name=None, code=None, active=None):
        rec = self.locations.get(location_id)
        if not rec:
            raise BffNotFoundError("Location not found")
        if name is not None:
            rec["name"] = name
        if code is not None:
            rec["code"] = code
        if active is not None:
            rec["active"] = active
        return rec


def _login(client: TestClient, email: str) -> str:
    r = client.post("/api/v1/auth/login", json={"email": email, "password": "pw"})
    assert r.status_code == 200, r.text
    return r.json()["csrf_token"]


def test_phase3b1_endpoints_rbac_isolation_and_variance(caplog) -> None:
    app = create_bff_app(control_plane=_StubCP(), tryton=_StubTryton())
    caplog.set_level("INFO", logger="erasyntech.bff.audit")
    client = TestClient(app)

    # Unauthenticated denied (401)
    for path in (
        "/api/v1/inventory/on-hand",
        "/api/v1/inventory/shipments",
        "/api/v1/inventory/shipments/internal/11",
        "/api/v1/inventory/counts",
        "/api/v1/inventory/counts/31",
    ):
        assert client.get(path).status_code == 401
    assert client.post("/api/v1/inventory/locations", json={"name": "WH", "type": "warehouse"}).status_code == 401
    assert client.patch("/api/v1/inventory/locations/1", json={"active": False}).status_code == 401

    # CMS Author denied (403)
    csrf_cms = _login(client, "cms@test.invalid")
    assert client.get("/api/v1/inventory/on-hand").status_code == 403
    assert client.get("/api/v1/inventory/shipments").status_code == 403
    assert client.get("/api/v1/inventory/counts").status_code == 403
    assert (
        client.post(
            "/api/v1/inventory/locations",
            json={"name": "WH", "type": "warehouse"},
            headers={"X-CSRF-Token": csrf_cms},
        ).status_code
        == 403
    )

    # Viewer read allowed, write denied, cross-company 404
    csrf_vwr = _login(client, "vwr@test.invalid")
    assert client.get("/api/v1/inventory/on-hand").status_code == 200
    assert client.get("/api/v1/inventory/shipments").status_code == 200
    assert client.get("/api/v1/inventory/shipments/internal/11").status_code == 200
    assert client.get("/api/v1/inventory/shipments/internal/22").status_code == 404
    assert client.get("/api/v1/inventory/counts").status_code == 200
    r_cnt = client.get("/api/v1/inventory/counts/31")
    assert r_cnt.status_code == 200
    assert r_cnt.json()["total_variance"] == -2.0
    assert r_cnt.json()["lines"][0]["variance"] == -2.0
    assert client.get("/api/v1/inventory/counts/32").status_code == 404
    assert (
        client.post(
            "/api/v1/inventory/locations",
            json={"name": "WH", "type": "warehouse"},
            headers={"X-CSRF-Token": csrf_vwr},
        ).status_code
        == 403
    )
    assert (
        client.patch(
            "/api/v1/inventory/locations/1",
            json={"active": False},
            headers={"X-CSRF-Token": csrf_vwr},
        ).status_code
        == 403
    )

    # Manager create/update location + reject legacy `moves` shipment payload
    csrf_mgr = _login(client, "mgr@test.invalid")
    r_loc = client.post(
        "/api/v1/inventory/locations",
        json={"name": "Annex Store", "type": "storage", "code": "ANX"},
        headers={"X-CSRF-Token": csrf_mgr},
    )
    assert r_loc.status_code == 201
    new_id = r_loc.json()["id"]
    assert (
        client.patch(
            f"/api/v1/inventory/locations/{new_id}",
            json={"active": False},
            headers={"X-CSRF-Token": csrf_mgr},
        ).status_code
        == 200
    )
    assert (
        client.post(
            "/api/v1/inventory/locations",
            json={"name": "Bad", "type": "customer"},
            headers={"X-CSRF-Token": csrf_mgr},
        ).status_code
        == 422
    )
    # Legacy `moves` payload rejected by StockShipmentCreateRequest (`lines` required)
    assert (
        client.post(
            "/api/v1/inventory/shipments",
            json={"kind": "internal", "from_location_id": 1, "to_location_id": 2, "moves": [{"product_id": 5, "quantity": 1}]},
            headers={"X-CSRF-Token": csrf_mgr},
        ).status_code
        == 422
    )
    assert "inventory_location_create" in caplog.text
    assert "inventory_location_update" in caplog.text
