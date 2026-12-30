"""Tests for INQILAB-PHASE-3A-ASSET-QR-WARRANTY-DISPOSAL-01.

Covers:
1. Code hygiene: single TrytonAdapter.list_physical_assets & _serialize_asset definitions.
2. Pure QR generator & printable bulk label PDF validation (asset_code only, no URLs/secrets).
3. Warranty status calculation & date-range validation.
4. BFF endpoints: PATCH /warranty, GET /qr, POST /qr-labels/pdf, POST /dispose.
5. RBAC (Manager vs Viewer vs CMS Author vs unauthenticated) and cross-company isolation.
6. Tryton ORM model rules: warranty date validation, disposal metadata immutability,
   duplicate disposal prevention, and transactional audit events.
"""

from __future__ import annotations

from datetime import date, timedelta
from pathlib import Path
from uuid import UUID

import pytest
from fastapi.testclient import TestClient

from erasyntech_bff.app import create_bff_app
from erasyntech_bff.qr_codes import (
    build_qr_matrix,
    normalize_asset_code_for_qr,
    render_qr_labels_pdf,
    render_qr_svg,
)
from erasyntech_bff.tryton_adapter import (
    BffNotFoundError,
    BffValidationError,
    TrytonAdapter,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
ADAPTER_FILE = REPO_ROOT / "bff" / "erasyntech_bff" / "tryton_adapter.py"
TENANT_A = UUID("00000000-0000-4000-8000-0000000000a1")


# ---------------------------------------------------------------------------
# 1. Code hygiene regression tests
# ---------------------------------------------------------------------------
def test_tryton_adapter_has_no_duplicate_asset_register_methods() -> None:
    text = ADAPTER_FILE.read_text(encoding="utf-8")
    assert text.count("def list_physical_assets(") == 1
    assert text.count("def _serialize_asset(") == 1
    assert text.count("def get_physical_asset(") == 1
    assert text.count("def transition_physical_asset(") == 1


# ---------------------------------------------------------------------------
# 2. Pure QR Code & PDF label tests
# ---------------------------------------------------------------------------
def test_qr_payload_normalization_and_secret_url_rejection() -> None:
    assert normalize_asset_code_for_qr("  ast-000001 ") == "AST-000001"
    for bad in [
        "",
        "   ",
        "https://example.com/asset/1",
        "user@example.com",
        "AST-1\nSECRET",
        "AST 001",
        "A" * 65,
    ]:
        with pytest.raises(ValueError):
            normalize_asset_code_for_qr(bad)


def test_qr_matrix_svg_and_bulk_pdf_generation() -> None:
    mat = build_qr_matrix("AST-000001")
    assert len(mat) == len(mat[0]) == 21
    svg = render_qr_svg("ast-000001")
    assert svg.startswith("<svg ")
    assert 'role="img"' in svg
    assert "AST-000001" in svg
    assert "https://" not in svg

    # 12 assets spans 2 A4 pages (10 labels/page)
    items = [{"asset_code": f"AST-{i:06d}", "name": f"Stage Gear {i}"} for i in range(1, 13)]
    pdf = render_qr_labels_pdf(items, company_name="Inqilab Cultural Centre")
    assert pdf.startswith(b"%PDF-1.4")
    assert b"%%EOF" in pdf
    assert b"/Count 2" in pdf
    assert b"AST-000001" in pdf
    assert b"Stage Gear 12" in pdf


def test_qr_labels_pdf_rejects_empty_list() -> None:
    with pytest.raises(ValueError):
        render_qr_labels_pdf([])


# ---------------------------------------------------------------------------
# 3. Warranty status helper
# ---------------------------------------------------------------------------
def test_warranty_status_computation() -> None:
    today = date(2026, 12, 28)
    assert TrytonAdapter._compute_warranty_status(None, None, today=today) == "none"
    assert (
        TrytonAdapter._compute_warranty_status(
            today + timedelta(days=5), today + timedelta(days=365), today=today
        )
        == "upcoming"
    )
    assert (
        TrytonAdapter._compute_warranty_status(
            today - timedelta(days=365), today - timedelta(days=1), today=today
        )
        == "expired"
    )
    assert (
        TrytonAdapter._compute_warranty_status(
            today - timedelta(days=100), today + timedelta(days=15), today=today
        )
        == "expiring_soon"
    )
    assert (
        TrytonAdapter._compute_warranty_status(
            today - timedelta(days=10), today + timedelta(days=180), today=today
        )
        == "active"
    )


# ---------------------------------------------------------------------------
# 4. BFF endpoint RBAC, validation, isolation & audit tests
# ---------------------------------------------------------------------------
class _StubCP:
    def __init__(self) -> None:
        self._accounts = {
            "manager@test.invalid": ("inqilab_manager", frozenset({TENANT_A}), TENANT_A, 1),
            "viewer@test.invalid": ("inqilab_read_only", frozenset({TENANT_A}), TENANT_A, 1),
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
        return tenant_id == TENANT_A and module_code == "MOD-21"

    def is_healthy(self):
        return True


class _StubTryton:
    def __init__(self) -> None:
        self.assets: dict[tuple[int, int], dict] = {
            (1, 10): {
                "id": 10,
                "company_id": 1,
                "asset_code": "AST-000010",
                "name": "Stage Speaker",
                "status": "retired",
                "warranty_start_date": None,
                "warranty_end_date": None,
                "warranty_provider": None,
                "warranty_reference": None,
                "warranty_notes": None,
                "warranty_status": "none",
                "disposal_reason": None,
                "disposal_method": None,
                "disposal_notes": None,
                "disposal_date": None,
                "disposed_by": None,
            },
            (2, 20): {
                "id": 20,
                "company_id": 2,
                "asset_code": "AST-000020",
                "name": "Other Company Asset",
                "status": "retired",
                "warranty_status": "none",
            },
        }
        self.audit_events: list[dict] = []

    def get_physical_asset(self, db_name, user_id, company_id, asset_id):
        a = self.assets.get((company_id, asset_id))
        if not a:
            raise BffNotFoundError("Physical asset not found in active company")
        return dict(a)

    def get_assets_for_labels(self, db_name, user_id, company_id, *, asset_ids):
        out = []
        for aid in asset_ids:
            a = self.assets.get((company_id, aid))
            if not a:
                raise BffNotFoundError(f"Asset {aid} not found in active company")
            out.append({"id": a["id"], "asset_code": a["asset_code"], "name": a["name"]})
        return {"company_name": "Inqilab Test", "assets": out}

    def update_asset_warranty(
        self,
        db_name,
        user_id,
        company_id,
        *,
        asset_id,
        actor_subject,
        warranty_start_date=None,
        warranty_end_date=None,
        warranty_provider=None,
        warranty_reference=None,
        warranty_notes=None,
    ):
        a = self.assets.get((company_id, asset_id))
        if not a:
            raise BffNotFoundError("Physical asset not found in active company")
        if a["status"] == "disposed":
            raise BffValidationError("Disposed assets are immutable and cannot be modified.")
        if warranty_start_date and warranty_end_date and warranty_end_date < warranty_start_date:
            raise BffValidationError("Warranty end date cannot be earlier than warranty start date.")
        a.update(
            {
                "warranty_start_date": warranty_start_date.isoformat() if warranty_start_date else None,
                "warranty_end_date": warranty_end_date.isoformat() if warranty_end_date else None,
                "warranty_provider": warranty_provider,
                "warranty_reference": warranty_reference,
                "warranty_notes": warranty_notes,
                "warranty_status": TrytonAdapter._compute_warranty_status(
                    warranty_start_date, warranty_end_date
                ),
            }
        )
        self.audit_events.append({"event_type": "asset_updated", "asset_id": asset_id})
        return dict(a)

    def dispose_physical_asset(
        self,
        db_name,
        user_id,
        company_id,
        *,
        asset_id,
        actor_subject,
        disposal_reason,
        disposal_method,
        disposal_notes=None,
        disposal_date=None,
    ):
        a = self.assets.get((company_id, asset_id))
        if not a:
            raise BffNotFoundError("Physical asset not found in active company")
        if a["status"] == "disposed":
            raise BffValidationError("Asset is already disposed.")
        if a["status"] not in {"registered", "retired"}:
            raise BffValidationError("Retire active assets first.")
        a.update(
            {
                "status": "disposed",
                "disposal_reason": disposal_reason,
                "disposal_method": disposal_method,
                "disposal_notes": disposal_notes,
                "disposal_date": (disposal_date or date.today()).isoformat(),
                "disposed_by": actor_subject,
            }
        )
        self.audit_events.append({"event_type": "asset_disposed", "asset_id": asset_id})
        return dict(a)


def _login(client: TestClient, email: str) -> str:
    r = client.post("/api/v1/auth/login", json={"email": email, "password": "pw"})
    assert r.status_code == 200, r.text
    return r.json()["csrf_token"]


def test_phase3a_bff_endpoints_rbac_isolation_and_workflows(caplog) -> None:
    tryton = _StubTryton()
    app = create_bff_app(
        control_plane=_StubCP(),
        tryton=tryton,
    )
    caplog.set_level("INFO", logger="erasyntech.bff.audit")
    client = TestClient(app)

    # Unauthenticated denied
    assert client.get("/api/v1/assets/10/qr").status_code == 401
    assert client.post("/api/v1/assets/qr-labels/pdf", json={"asset_ids": [10]}).status_code == 401
    assert client.patch("/api/v1/assets/10/warranty", json={}).status_code == 401
    assert (
        client.post(
            "/api/v1/assets/10/dispose",
            json={"disposal_reason": "Broken", "disposal_method": "scrap"},
        ).status_code
        == 401
    )

    # CMS Author denied (403)
    csrf_cms = _login(client, "cms@test.invalid")
    assert client.get("/api/v1/assets/10/qr").status_code == 403
    assert (
        client.post(
            "/api/v1/assets/qr-labels/pdf",
            json={"asset_ids": [10]},
            headers={"X-CSRF-Token": csrf_cms},
        ).status_code
        == 403
    )

    # Viewer can read QR & download label PDF, cannot update warranty or dispose
    csrf_vwr = _login(client, "viewer@test.invalid")
    r_qr = client.get("/api/v1/assets/10/qr?format=svg")
    assert r_qr.status_code == 200
    assert "image/svg+xml" in r_qr.headers["content-type"]
    assert "AST-000010" in r_qr.text
    r_qr_json = client.get("/api/v1/assets/10/qr?format=json")
    assert r_qr_json.status_code == 200
    assert r_qr_json.json()["qr_payload"] == "AST-000010"
    assert client.get("/api/v1/assets/10/qr?format=png").status_code == 400
    # Cross-company QR denied (404)
    assert client.get("/api/v1/assets/20/qr").status_code == 404
    assert (
        client.post(
            "/api/v1/assets/qr-labels/pdf",
            json={"asset_ids": [10, 20]},
            headers={"X-CSRF-Token": csrf_vwr},
        ).status_code
        == 404
    )
    # Viewer write denied (403)
    assert (
        client.patch(
            "/api/v1/assets/10/warranty",
            json={"warranty_provider": "X"},
            headers={"X-CSRF-Token": csrf_vwr},
        ).status_code
        == 403
    )
    assert (
        client.post(
            "/api/v1/assets/10/dispose",
            json={"disposal_reason": "Nope", "disposal_method": "scrap"},
            headers={"X-CSRF-Token": csrf_vwr},
        ).status_code
        == 403
    )

    # Manager full workflow
    csrf_mgr = _login(client, "manager@test.invalid")
    r_pdf = client.post(
        "/api/v1/assets/qr-labels/pdf",
        json={"asset_ids": [10]},
        headers={"X-CSRF-Token": csrf_mgr},
    )
    assert r_pdf.status_code == 200
    assert r_pdf.headers["content-type"] == "application/pdf"
    assert r_pdf.content.startswith(b"%PDF-1.4")

    # Invalid warranty date range rejected
    assert (
        client.patch(
            "/api/v1/assets/10/warranty",
            json={"warranty_start_date": "2026-12-30", "warranty_end_date": "2026-12-01"},
            headers={"X-CSRF-Token": csrf_mgr},
        ).status_code
        == 422
    )

    # Valid warranty update succeeds
    r_war = client.patch(
        "/api/v1/assets/10/warranty",
        json={
            "warranty_start_date": "2026-01-01",
            "warranty_end_date": "2028-01-01",
            "warranty_provider": "Acme Audio",
            "warranty_reference": "WR-2026-01",
            "warranty_notes": "2-year parts & labor",
        },
        headers={"X-CSRF-Token": csrf_mgr},
    )
    assert r_war.status_code == 200
    assert r_war.json()["warranty_provider"] == "Acme Audio"
    assert r_war.json()["warranty_status"] == "active"

    # Cross-company warranty & disposal denied (404)
    assert (
        client.patch(
            "/api/v1/assets/20/warranty",
            json={"warranty_provider": "Hijack"},
            headers={"X-CSRF-Token": csrf_mgr},
        ).status_code
        == 404
    )
    assert (
        client.post(
            "/api/v1/assets/20/dispose",
            json={"disposal_reason": "Hijack", "disposal_method": "scrap"},
            headers={"X-CSRF-Token": csrf_mgr},
        ).status_code
        == 404
    )

    # Dispose succeeds once, duplicate rejected, post-disposal warranty edit rejected
    r_disp = client.post(
        "/api/v1/assets/10/dispose",
        json={
            "disposal_reason": "Beyond economical repair",
            "disposal_method": "scrap",
            "disposal_notes": "Authorized by operations",
            "disposal_date": "2026-12-28",
        },
        headers={"X-CSRF-Token": csrf_mgr},
    )
    assert r_disp.status_code == 200
    assert r_disp.json()["status"] == "disposed"
    assert r_disp.json()["disposal_method"] == "scrap"
    assert r_disp.json()["disposed_by"] == "manager@test.invalid"

    assert (
        client.post(
            "/api/v1/assets/10/dispose",
            json={"disposal_reason": "Duplicate", "disposal_method": "scrap"},
            headers={"X-CSRF-Token": csrf_mgr},
        ).status_code
        == 422
    )
    assert (
        client.patch(
            "/api/v1/assets/10/warranty",
            json={"warranty_provider": "Too late"},
            headers={"X-CSRF-Token": csrf_mgr},
        ).status_code
        == 422
    )

    assert [e["event_type"] for e in tryton.audit_events] == [
        "asset_updated",
        "asset_disposed",
    ]
    assert "asset_qr_labels_export" in caplog.text
    assert "asset_warranty_update" in caplog.text
    assert "asset_dispose" in caplog.text


def test_qr_endpoint_rejects_invalid_asset_codes_with_422() -> None:
    tryton = _StubTryton()
    app = create_bff_app(control_plane=_StubCP(), tryton=tryton)
    client = TestClient(app)
    _login(client, "manager@test.invalid")

    # Valid code still returns 200 SVG
    r_ok = client.get("/api/v1/assets/10/qr?format=svg")
    assert r_ok.status_code == 200
    assert r_ok.headers["content-type"].startswith("image/svg+xml")

    # Invalid codes must return controlled 422, never unhandled 500
    for bad_code in (
        "AST/000010",       # slash
        "AST 000010",       # whitespace
        "A" * 63,           # exceeds 62-char limit
        "https://evil.test" # scheme / unexpected ValueError
    ):
        tryton.assets[(1, 10)]["asset_code"] = bad_code
        r = client.get("/api/v1/assets/10/qr?format=svg")
        assert r.status_code == 422, f"Expected 422 for {bad_code!r}, got {r.status_code}: {r.text}"
        assert "Invalid asset code for QR generation" in r.json()["detail"]
