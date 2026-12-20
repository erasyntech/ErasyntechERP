"""M2-1.6 Physical Asset Storage & Attachment Tests."""

from __future__ import annotations

from datetime import date
import logging
import os
from pathlib import Path
import sqlite3
from uuid import UUID

from fastapi.testclient import TestClient
import pytest

os.environ.setdefault("TZ", "UTC")

from erasyntech_bff.app import create_bff_app  # noqa: E402
from erasyntech_bff.asset_storage import InMemoryAssetStorageBackend  # noqa: E402
from erasyntech_bff.tryton_adapter import BffAuthError, TrytonAdapter  # noqa: E402
from erasyntech_control.errors import TenantAccessDenied  # noqa: E402
from erasyntech_control.resolution import AuthenticatedPrincipal  # noqa: E402

PNG_BYTES = b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01\x08\x02\x00\x00\x00\x90wS\xde"
PDF_BYTES = b"%PDF-1.4\n1 0 obj\n<<>>\nendobj\ntrailer\n<<>>\n%%EOF\n"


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


def _init_sqlite_tryton(tmp_path: Path):
    db_name = "m2_1_6_test"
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
        User = pool.get("res.user")
        Group = pool.get("res.group")
        Location = pool.get("stock.location")

        (bdt,) = Currency.create([{"name": "Bangladeshi Taka", "code": "BDT", "symbol": "BDT"}])
        (p_a,) = Party.create([{"name": "Inqilab Cultural Centre"}])
        (p_b,) = Party.create([{"name": "Second Test Company"}])
        (comp_a,) = Company.create([{"party": p_a.id, "currency": bdt.id}])
        (comp_b,) = Company.create([{"party": p_b.id, "currency": bdt.id}])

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
        # Operator uploads attachments at the BFF layer by role; at the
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
        ids = {"company_a_id": comp_a.id, "company_b_id": comp_b.id, "storage_id": storage.id, "manager_user_id": manager_user.id, "operator_user_id": operator_user.id}
    return db_name, ids, adapter


@pytest.fixture(scope="module")
def env_ctx(tmp_path_factory):
    tmp_path = tmp_path_factory.mktemp("m2_1_6")
    db_name, ids, tryton = _init_sqlite_tryton(tmp_path)
    storage_backend = InMemoryAssetStorageBackend()
    cp = _StubControlPlane(db_name=db_name, company_a_id=ids["company_a_id"], company_b_id=ids["company_b_id"], manager_user_id=ids["manager_user_id"], operator_user_id=ids["operator_user_id"])
    app = create_bff_app(
        control_plane=cp,
        tryton=tryton,
        asset_storage=storage_backend,
        asset_max_upload_bytes=1024,  # 1 KiB limit for oversized-upload test
    )

    mgr = TestClient(app)
    mgr.post("/api/v1/auth/login", json={"email": "manager@inqilab.test", "password": "TestPass!123"})
    csrf = mgr.cookies.get("erasyntech_csrf") or ""

    cat_id = mgr.post("/api/v1/assets/categories", headers={"X-CSRF-Token": csrf}, json={"name": "Stage", "code": "STG-01"}).json()["id"]
    a1 = mgr.post("/api/v1/assets", headers={"X-CSRF-Token": csrf}, json={"name": "Synth", "category_id": cat_id, "location_id": ids["storage_id"]}).json()["id"]
    m1 = mgr.post(f"/api/v1/assets/{a1}/maintenance", headers={"X-CSRF-Token": csrf}, json={"title": "Tune", "start_date": date.today().isoformat()}).json()["id"]

    ids.update({"asset_id": a1, "maint_id": m1})
    return {"app": app, "cp": cp, "tryton": tryton, "storage": storage_backend, "db_name": db_name, "ids": ids}


def _login(client: TestClient, email: str) -> str:
    r = client.post("/api/v1/auth/login", json={"email": email, "password": "TestPass!123"})
    assert r.status_code == 200, r.text
    return client.cookies.get("erasyntech_csrf") or ""


def test_upload_validation_magic_bytes_size_and_path_traversal(env_ctx):
    app = env_ctx["app"]
    ids = env_ctx["ids"]
    mgr = TestClient(app)
    csrf = _login(mgr, "manager@inqilab.test")
    url = f"/api/v1/assets/{ids['asset_id']}/attachments"

    # Disallowed extension (.exe / .svg / .html)
    assert mgr.post(url, headers={"X-CSRF-Token": csrf}, files={"file": ("malware.exe", b"MZ123", "application/octet-stream")}, data={"category": "supporting_document"}).status_code == 422
    assert mgr.post(url, headers={"X-CSRF-Token": csrf}, files={"file": ("xss.svg", b"<svg></svg>", "image/svg+xml")}, data={"category": "photo"}).status_code == 422

    # Invalid MIME for .png
    assert mgr.post(url, headers={"X-CSRF-Token": csrf}, files={"file": ("a.png", PNG_BYTES, "application/pdf")}, data={"category": "photo"}).status_code == 422

    # Invalid magic bytes (fake PNG)
    assert mgr.post(url, headers={"X-CSRF-Token": csrf}, files={"file": ("fake.png", b"NOT_A_PNG", "image/png")}, data={"category": "photo"}).status_code == 422

    # Oversized upload (> 1024 bytes)
    assert mgr.post(url, headers={"X-CSRF-Token": csrf}, files={"file": ("big.txt", b"A" * 1025, "text/plain")}, data={"category": "supporting_document"}).status_code == 422

    # Path traversal in filename
    assert mgr.post(url, headers={"X-CSRF-Token": csrf}, files={"file": ("../../etc/passwd.txt", b"hello", "text/plain")}, data={"category": "supporting_document"}).status_code == 422


def test_upload_duplicate_download_signed_url_delete_and_audit(env_ctx, caplog):
    caplog.set_level(logging.INFO, logger="erasyntech.bff.audit")
    app = env_ctx["app"]
    ids = env_ctx["ids"]
    storage: InMemoryAssetStorageBackend = env_ctx["storage"]

    op = TestClient(app)
    op_csrf = _login(op, "operator@inqilab.test")
    mgr = TestClient(app)
    mgr_csrf = _login(mgr, "manager@inqilab.test")

    # Upload photo + duplicate filename allowed with distinct object keys
    r1 = op.post(
        f"/api/v1/assets/{ids['asset_id']}/attachments",
        headers={"X-CSRF-Token": op_csrf},
        files={"file": ("front.png", PNG_BYTES, "image/png")},
        data={"category": "photo"},
    )
    assert r1.status_code == 201, r1.text
    r2 = op.post(
        f"/api/v1/assets/{ids['asset_id']}/attachments",
        headers={"X-CSRF-Token": op_csrf},
        files={"file": ("front.png", PNG_BYTES, "image/png")},
        data={"category": "photo"},
    )
    assert r2.status_code == 201
    assert r1.json()["storage_object_key"] != r2.json()["storage_object_key"]
    assert r1.json()["storage_object_key"].startswith("inqilab-attachments/")

    # Maintenance attachment
    r_m = op.post(
        f"/api/v1/assets/{ids['asset_id']}/attachments",
        headers={"X-CSRF-Token": op_csrf},
        files={"file": ("invoice.pdf", PDF_BYTES, "application/pdf")},
        data={"category": "maintenance_attachment", "maintenance_id": str(ids["maint_id"])},
    )
    assert r_m.status_code == 201
    att_id = r_m.json()["id"]

    # List asset & maintenance attachments
    assert mgr.get(f"/api/v1/assets/{ids['asset_id']}/attachments").json()["total"] == 3
    assert mgr.get(f"/api/v1/assets/maintenance/{ids['maint_id']}/attachments").json()["total"] == 1

    # Download with safe Content-Disposition & nosniff
    r_dl = mgr.get(f"/api/v1/assets/attachments/{att_id}/download")
    assert r_dl.status_code == 200
    assert r_dl.content == PDF_BYTES
    assert r_dl.headers["content-disposition"] == 'attachment; filename="invoice.pdf"'
    assert r_dl.headers["x-content-type-options"] == "nosniff"

    # Signed URL clamped <= 300s
    r_sig = mgr.post(f"/api/v1/assets/attachments/{att_id}/signed-url?expires_in=999", headers={"X-CSRF-Token": mgr_csrf})
    assert r_sig.status_code == 200
    assert r_sig.json()["expires_in"] == 300
    assert "signed_url" in r_sig.json()

    # Operator cannot delete (403); Manager soft-deletes -> retained metadata, download blocked (404)
    assert op.delete(f"/api/v1/assets/attachments/{att_id}", headers={"X-CSRF-Token": op_csrf}).status_code == 403
    r_del = mgr.delete(f"/api/v1/assets/attachments/{att_id}?reason=Obsolete", headers={"X-CSRF-Token": mgr_csrf})
    assert r_del.status_code == 200
    assert r_del.json()["state"] == "deleted"
    assert mgr.get(f"/api/v1/assets/attachments/{att_id}/download").status_code == 404
    assert mgr.post(f"/api/v1/assets/attachments/{att_id}/signed-url", headers={"X-CSRF-Token": mgr_csrf}).status_code == 422

    # Rollback consistency: if DB insert fails after storage put, storage object is compensated/deleted
    before_keys = set(storage._objects.keys())
    with pytest.raises(Exception):
        env_ctx["tryton"].create_asset_attachment(
            env_ctx["db_name"],
            1,
            ids["company_a_id"],
            tenant_id=str(env_ctx["cp"].tenant_inqilab),
            asset_id=ids["asset_id"],
            maintenance_id=999999,  # invalid maintenance -> triggers rollback after or before put
            category="maintenance_attachment",
            filename="rb.pdf",
            content_type="application/pdf",
            data=PDF_BYTES,
            actor_subject="manager@inqilab.test",
            storage_backend=storage,
            max_upload_bytes=1024,
        )
    assert set(storage._objects.keys()) == before_keys

    audit_text = " ".join(rec.message for rec in caplog.records)
    for ev in ("asset_attachment_upload", "asset_attachment_download", "asset_attachment_signed_url", "asset_attachment_delete"):
        assert ev in audit_text


def test_attachment_security_viewer_tenant_and_company_isolation(env_ctx):
    app = env_ctx["app"]
    ids = env_ctx["ids"]

    viewer = TestClient(app)
    v_csrf = _login(viewer, "viewer@inqilab.test")
    assert viewer.get(f"/api/v1/assets/{ids['asset_id']}/attachments").status_code == 200
    assert viewer.post(f"/api/v1/assets/{ids['asset_id']}/attachments", headers={"X-CSRF-Token": v_csrf}, files={"file": ("v.png", PNG_BYTES, "image/png")}, data={"category": "photo"}).status_code == 403

    other = TestClient(app)
    _login(other, "other@other.test")
    assert other.get(f"/api/v1/assets/{ids['asset_id']}/attachments").status_code == 403

    mgr = TestClient(app)
    m_csrf = _login(mgr, "manager@inqilab.test")
    assert mgr.post("/api/v1/context/company", headers={"X-CSRF-Token": m_csrf}, json={"company_id": ids["company_b_id"]}).status_code == 200
    assert mgr.get(f"/api/v1/assets/{ids['asset_id']}/attachments").status_code == 404
