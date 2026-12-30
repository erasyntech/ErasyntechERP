"""Regression test: upgrading from legacy Phase-1 global RWCD ACLs removes drift."""

from __future__ import annotations

import os
import sqlite3
import uuid
from pathlib import Path

os.environ.setdefault("TZ", "UTC")

LEGACY_MODELS = (
    ("access_asset_category", "inqilab.asset.category"),
    ("access_asset", "inqilab.asset"),
    ("access_asset_assignment", "inqilab.asset.assignment"),
    ("access_asset_transfer", "inqilab.asset.transfer"),
    ("access_asset_audit", "inqilab.asset.audit"),
    ("access_asset_maintenance", "inqilab.asset.maintenance"),
    ("access_asset_attachment", "inqilab.asset.attachment"),
)
LEGACY_FS_IDS = frozenset(fs_id for fs_id, _ in LEGACY_MODELS)


def test_legacy_global_rwcd_acls_removed_by_canonical_module_upgrade(tmp_path: Path) -> None:
    """Reproduce Production drift (7 legacy global RWCD ACLs, noupdate=False) and verify upgrade."""
    db_name = f"test_acl_upgrade_{uuid.uuid4().hex[:8]}"
    db_path = tmp_path / f"{db_name}.sqlite"
    sqlite3.connect(str(db_path)).close()
    conf_path = tmp_path / "trytond.conf"
    conf_path.write_text(f"[database]\nuri = sqlite:///\npath = {tmp_path}\n", encoding="utf-8")
    os.environ["DB_NAME"] = db_name

    from trytond import config

    config.update_etc(str(conf_path))
    from trytond.model.exceptions import AccessError
    from trytond.pool import Pool
    from trytond.tests.test_tryton import activate_module
    from trytond.transaction import Transaction

    activate_module(["stock", "inqilab_asset"])
    Pool.start()
    pool = Pool(db_name)

    conn = sqlite3.connect(str(db_path))
    cur = conn.cursor()
    non_inq_before = cur.execute(
        """
        SELECT count(*) FROM ir_model_access a
        LEFT JOIN ir_model_data d ON d.model='ir.model.access' AND d.db_id=a.id
        WHERE COALESCE(d.module, '') != 'inqilab_asset'
        """
    ).fetchone()[0]
    cur.execute(
        "DELETE FROM ir_model_access WHERE id IN (SELECT db_id FROM ir_model_data WHERE model='ir.model.access' AND module='inqilab_asset')"
    )
    cur.execute("DELETE FROM ir_model_data WHERE model='ir.model.access' AND module='inqilab_asset'")
    cur.execute(
        "DELETE FROM res_group WHERE id IN (SELECT db_id FROM ir_model_data WHERE model='res.group' AND module='inqilab_asset')"
    )
    cur.execute("DELETE FROM ir_model_data WHERE model='res.group' AND module='inqilab_asset'")
    for fs_id, model in LEGACY_MODELS:
        cur.execute(
            'INSERT INTO ir_model_access (model, "group", perm_read, perm_write, perm_create, perm_delete, create_uid, write_uid) VALUES (?, NULL, 1, 1, 1, 1, 0, 0)',
            (model,),
        )
        acc_id = cur.lastrowid
        cur.execute(
            "INSERT INTO ir_model_data (module, fs_id, model, db_id, noupdate, create_uid, write_uid) VALUES ('inqilab_asset', ?, 'ir.model.access', ?, 0, 0, 0)",
            (fs_id, acc_id),
        )
    conn.commit()
    conn.close()

    with Transaction().start(db_name, 0, readonly=False):
        IrModule = pool.get("ir.module")
        (mod,) = IrModule.search([("name", "=", "inqilab_asset")])
        IrModule.write([mod], {"state": "to upgrade"})
    pool.init(update=["inqilab_asset"])

    conn = sqlite3.connect(str(db_path))
    non_inq_after = conn.execute(
        """
        SELECT count(*) FROM ir_model_access a
        LEFT JOIN ir_model_data d ON d.model='ir.model.access' AND d.db_id=a.id
        WHERE COALESCE(d.module, '') != 'inqilab_asset'
        """
    ).fetchone()[0]
    rows = conn.execute(
        """
        SELECT a.model, g.name, a.perm_read, a.perm_write, a.perm_create, a.perm_delete, d.fs_id
        FROM ir_model_access a
        LEFT JOIN res_group g ON g.id = a."group"
        LEFT JOIN ir_model_data d ON d.model='ir.model.access' AND d.db_id=a.id
        WHERE a.model LIKE 'inqilab.%' OR d.module = 'inqilab_asset'
        """
    ).fetchall()
    conn.close()

    assert non_inq_after == non_inq_before
    assert not any(r[6] in LEGACY_FS_IDS for r in rows)
    assert len(rows) == 73
    audit_models = {"inqilab.asset.audit", "inqilab.inventory.audit"}
    for model, grp, pr, pw, pc, pd, _fs_id in rows:
        if grp is None:
            assert (pr, pw, pc, pd) == (1, 0, 0, 0), f"Global ACL not read-only: {model}"
        elif grp == "Inqilab Asset Manager":
            if model in audit_models:
                assert (pr, pw, pc, pd) == (1, 0, 1, 0), f"Audit model must be read/create only for manager: {model}"
            else:
                assert (pr, pw, pc, pd) == (1, 1, 1, 1), f"Manager ACL missing CRUD: {model}"
        elif grp == "Inqilab Read-Only":
            assert (pr, pw, pc, pd) == (1, 0, 0, 0), f"Read-Only ACL mutable: {model}"

    # Verify all 5 child-line models have dotted parent-company ir.rule records
    child_models = {
        "inqilab.purchase.requisition.line",
        "inqilab.purchase.order.line",
        "inqilab.goods.received_note.line",
        "inqilab.purchase.return.line",
        "inqilab.stock.transfer.line",
    }
    with Transaction().start(db_name, 0, readonly=True):
        Rule = pool.get("ir.rule")
        for cm in child_models:
            assert Rule.search([("rule_group.model.name", "=", cm)]), f"Missing child ir.rule: {cm}"

    # Verify runtime enforcement with _check_access=True
    with Transaction().start(db_name, 0, readonly=False):
        User = pool.get("res.user")
        Group = pool.get("res.group")
        Currency = pool.get("currency.currency")
        Party = pool.get("party.party")
        Company = pool.get("company.company")
        (bdt,) = Currency.create([{"name": "BDT", "code": "BDT", "symbol": "Tk"}])
        (party,) = Party.create([{"name": "RegTest Co"}])
        (company,) = Company.create([{"party": party.id, "currency": bdt.id}])
        (g_mgr,) = Group.search([("name", "=", "Inqilab Asset Manager")])
        (g_ro,) = Group.search([("name", "=", "Inqilab Read-Only")])
        (u_gl,) = User.create([{"name": "GL", "login": "gl_reg", "companies": [("add", [company.id])], "company": company.id}])
        (u_ro,) = User.create([{"name": "RO", "login": "ro_reg", "groups": [("add", [g_ro.id])], "companies": [("add", [company.id])], "company": company.id}])
        (u_mg,) = User.create([{"name": "MG", "login": "mg_reg", "groups": [("add", [g_mgr.id])], "companies": [("add", [company.id])], "company": company.id}])
        u_gl_id, u_ro_id, u_mg_id, co_id = u_gl.id, u_ro.id, u_mg.id, company.id

    with Transaction().start(db_name, u_mg_id, context={"company": co_id, "_check_access": True}, readonly=False):
        Cat = pool.get("inqilab.asset.category")
        (cat,) = Cat.create([{"company": co_id, "name": "Test Cat", "code": "TCAT"}])
        cat_id = cat.id

    for uid in (u_gl_id, u_ro_id):
        with Transaction().start(db_name, uid, context={"company": co_id, "_check_access": True}, readonly=False):
            Cat = pool.get("inqilab.asset.category")
            assert len(Cat.search([])) == 1
            for fn in (
                lambda: Cat.create([{"company": co_id, "name": "Deny", "code": "DENY"}]),
                lambda: Cat.write([Cat(cat_id)], {"name": "Deny"}),
                lambda: Cat.delete([Cat(cat_id)]),
            ):
                try:
                    fn()
                    raise AssertionError("Non-manager mutation unexpectedly allowed")
                except AccessError:
                    pass
