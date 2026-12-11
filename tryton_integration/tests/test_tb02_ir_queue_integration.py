"""TB-02 Real Tryton 8.0 `ir.queue` & `trytond.worker.run_task` Integration Tests."""

from __future__ import annotations

import os
from pathlib import Path
from uuid import uuid4

import pytest

os.environ["TZ"] = "UTC"

from trytond import backend, config  # noqa: E402
from trytond.model.exceptions import AccessError  # noqa: E402
from trytond.pool import Pool  # noqa: E402
from trytond.protocols.wrappers import set_max_request_size  # noqa: E402
from trytond.transaction import Transaction, without_check_access  # noqa: E402
from trytond.worker import run_task  # noqa: E402

from tryton_integration.ir_queue_guard import (  # noqa: E402
    build_guarded_queue_data,
    install_ir_queue_guard,
    tenant_verification_scope,
)
from tryton_integration.queue_context import (  # noqa: E402
    QUEUE_CONTEXT_KEY,
    QueueContextError,
    QueueExecutionContext,
)


@pytest.fixture(scope="module")
def tryton_queue_env(tmp_path_factory: pytest.TempPathFactory):
    """Create a real Tryton 8.0 SQLite database with `ir` + `res` and QueueContextGuard."""
    tmp_dir = tmp_path_factory.mktemp("tryton_queue_db")
    db_name = f"tb02_queue_test_{os.urandom(4).hex()}"
    db_file = tmp_dir / f"{db_name}.sqlite"
    db_file.touch()

    orig_uri = config.get("database", "uri", default=None)
    orig_path = config.get("database", "path", default=None)
    config.set("database", "uri", "sqlite://")
    config.set("database", "path", str(tmp_dir))
    set_max_request_size(1024 * 1024)

    install_ir_queue_guard()
    Pool.start()

    database = backend.Database(db_name).connect()
    with database.get_connection(autocommit=True) as conn:
        database.init()
        conn.commit()

    pool = Pool(db_name)
    pool.init(update=["ir", "res"])

    with Transaction().start(db_name, 0) as tx:
        User = pool.get("res.user")
        Group = pool.get("res.group")
        ModelAccess = pool.get("ir.model.access")
        Model = pool.get("ir.model")

        admin_group, = Group.search([("name", "=", "Administration")])
        # Create an authorized operational user in Administration
        auth_user, = User.create(
            [
                {
                    "name": "Queue Ops User",
                    "login": "queue_ops",
                    "groups": [("add", [admin_group.id])],
                }
            ]
        )
        # Create a restricted user with no model write access on ir.cron
        restricted_user, = User.create(
            [
                {
                    "name": "Restricted Queue User",
                    "login": "queue_restricted",
                }
            ]
        )
        ModelAccess.create(
            [
                {
                    "model": "ir.cron",
                    "perm_read": True,
                    "perm_write": False,
                    "perm_create": False,
                    "perm_delete": False,
                }
            ]
        )
        # Create a sample ir.cron record to target in real worker execution
        Cron = pool.get("ir.cron")
        cron_rec, = Cron.create(
            [
                {
                    "method": "ir.queue|clean",
                    "interval_number": 1,
                    "interval_type": "days",
                    "active": False,
                }
            ]
        )
        tx.commit()

    try:
        yield {
            "db_name": db_name,
            "pool": pool,
            "auth_user_id": auth_user.id,
            "restricted_user_id": restricted_user.id,
            "cron_id": cron_rec.id,
        }
    finally:
        if orig_uri is not None:
            config.set("database", "uri", orig_uri)
        if orig_path is not None:
            config.set("database", "path", orig_path)


def test_real_worker_executes_valid_guarded_queue_task(tryton_queue_env) -> None:
    db_name = tryton_queue_env["db_name"]
    pool = tryton_queue_env["pool"]
    auth_user_id = tryton_queue_env["auth_user_id"]
    cron_id = tryton_queue_env["cron_id"]
    tenant_id = uuid4()

    ctx = QueueExecutionContext(
        tenant_id=tenant_id,
        company_id=1,
        user_id=auth_user_id,
        db_name=db_name,
        correlation_id="tb02-valid-01",
    )
    data = build_guarded_queue_data(
        context=ctx,
        model="ir.cron",
        method="write",
        instances=[cron_id],
        args=({"interval_number": 2},),
    )

    with tenant_verification_scope(lambda tid, db: tid == tenant_id and db == db_name):
        with Transaction().start(db_name, auth_user_id) as tx:
            Queue = pool.get("ir.queue")
            task_id = Queue.push("tb02-valid", data)
            tx.commit()

        # Execute via real Tryton worker entry point
        run_task(pool, task_id)

        with Transaction().start(db_name, 0, readonly=True):
            Cron = pool.get("ir.cron")
            Queue = pool.get("ir.queue")
            cron_rec = Cron(cron_id)
            task_rec = Queue(task_id)
            assert cron_rec.interval_number == 2
            assert task_rec.finished_at is not None


def test_real_queue_push_fails_closed_on_missing_or_forged_context(tryton_queue_env) -> None:
    db_name = tryton_queue_env["db_name"]
    pool = tryton_queue_env["pool"]
    auth_user_id = tryton_queue_env["auth_user_id"]
    cron_id = tryton_queue_env["cron_id"]

    with Transaction().start(db_name, auth_user_id):
        Queue = pool.get("ir.queue")

        # Missing context
        with pytest.raises(QueueContextError, match="Missing mandatory queue"):
            Queue.push(
                "tb02-missing",
                {
                    "model": "ir.cron",
                    "method": "write",
                    "instances": [cron_id],
                    "user": auth_user_id,
                    "context": {},
                    "args": [{"interval_number": 9}],
                    "kwargs": {},
                },
            )

        # Root user=0 rejected
        with pytest.raises(QueueContextError, match="never user=0"):
            Queue.push(
                "tb02-root",
                {
                    "model": "ir.cron",
                    "method": "write",
                    "instances": [cron_id],
                    "user": 0,
                    "context": {},
                    "args": [{"interval_number": 9}],
                    "kwargs": {},
                },
            )

        # _check_access=False rejected
        tenant_id = uuid4()
        ctx = QueueExecutionContext(
            tenant_id=tenant_id,
            company_id=1,
            user_id=auth_user_id,
            db_name=db_name,
        )
        forged = build_guarded_queue_data(
            context=ctx,
            model="ir.cron",
            method="write",
            instances=[cron_id],
            args=({"interval_number": 9},),
        )
        forged["context"]["_check_access"] = False
        with pytest.raises(QueueContextError, match="cannot disable _check_access"):
            Queue.push("tb02-bypass", forged)


def test_real_worker_rejects_tampered_or_cross_tenant_queue_records(tryton_queue_env) -> None:
    db_name = tryton_queue_env["db_name"]
    pool = tryton_queue_env["pool"]
    auth_user_id = tryton_queue_env["auth_user_id"]
    cron_id = tryton_queue_env["cron_id"]

    active_tenant = uuid4()
    other_tenant = uuid4()

    # Simulate an alternate dispatch path creating raw ir.queue rows bypassing push()
    with Transaction().start(db_name, 0) as tx:
        Queue = pool.get("ir.queue")
        with without_check_access():
            missing_ctx_task, = Queue.create(
                [
                    {
                        "name": "tampered-missing-ctx",
                        "data": {
                            "model": "ir.cron",
                            "method": "write",
                            "instances": [cron_id],
                            "user": auth_user_id,
                            "context": {},
                            "args": [{"interval_number": 77}],
                            "kwargs": {},
                        },
                    }
                ]
            )
            cross_tenant_data = build_guarded_queue_data(
                context=QueueExecutionContext(
                    tenant_id=other_tenant,
                    company_id=1,
                    user_id=auth_user_id,
                    db_name=db_name,
                ),
                model="ir.cron",
                method="write",
                instances=[cron_id],
                args=({"interval_number": 88},),
            )
            cross_tenant_task, = Queue.create(
                [{"name": "tampered-cross-tenant", "data": cross_tenant_data}]
            )
            cross_db_data = build_guarded_queue_data(
                context=QueueExecutionContext(
                    tenant_id=active_tenant,
                    company_id=1,
                    user_id=auth_user_id,
                    db_name="other_tenant_db",
                ),
                model="ir.cron",
                method="write",
                instances=[cron_id],
                args=({"interval_number": 99},),
            )
            cross_db_task, = Queue.create(
                [{"name": "tampered-cross-db", "data": cross_db_data}]
            )
            user_mismatch_data = build_guarded_queue_data(
                context=QueueExecutionContext(
                    tenant_id=active_tenant,
                    company_id=1,
                    user_id=auth_user_id,
                    db_name=db_name,
                ),
                model="ir.cron",
                method="write",
                instances=[cron_id],
                args=({"interval_number": 66},),
            )
            user_mismatch_data["user"] = 999999
            user_mismatch_task, = Queue.create(
                [{"name": "tampered-user-mismatch", "data": user_mismatch_data}]
            )
        tx.commit()

    with tenant_verification_scope(
        lambda tid, db: tid == active_tenant and db == db_name
    ):
        # Direct task.run() must raise QueueContextError fail-closed
        with Transaction().start(db_name, 0):
            Queue = pool.get("ir.queue")
            with pytest.raises(QueueContextError, match="Missing mandatory queue"):
                Queue(missing_ctx_task.id).run()
            with pytest.raises(QueueContextError, match="Inactive, invalid, or unauthorized"):
                Queue(cross_tenant_task.id).run()
            with pytest.raises(QueueContextError, match="db_name mismatch"):
                Queue(cross_db_task.id).run()
            with pytest.raises(QueueContextError, match="user_id mismatch"):
                Queue(user_mismatch_task.id).run()

        # Real worker run_task catches exceptions, rolls back, and leaves tasks unfinished
        for tid in (
            missing_ctx_task.id,
            cross_tenant_task.id,
            cross_db_task.id,
            user_mismatch_task.id,
        ):
            run_task(pool, tid)

    # Confirm none of the tampered tasks modified the cron record or finished
    with Transaction().start(db_name, 0, readonly=True):
        Cron = pool.get("ir.cron")
        Queue = pool.get("ir.queue")
        assert Cron(cron_id).interval_number == 2
        for tid in (
            missing_ctx_task.id,
            cross_tenant_task.id,
            cross_db_task.id,
            user_mismatch_task.id,
        ):
            assert Queue(tid).finished_at is None


def test_real_worker_enforces_tryton_check_access_for_restricted_user(tryton_queue_env) -> None:
    db_name = tryton_queue_env["db_name"]
    pool = tryton_queue_env["pool"]
    restricted_user_id = tryton_queue_env["restricted_user_id"]
    cron_id = tryton_queue_env["cron_id"]
    tenant_id = uuid4()

    ctx = QueueExecutionContext(
        tenant_id=tenant_id,
        company_id=1,
        user_id=restricted_user_id,
        db_name=db_name,
        correlation_id="tb02-access-denied",
    )
    data = build_guarded_queue_data(
        context=ctx,
        model="ir.cron",
        method="write",
        instances=[cron_id],
        args=({"interval_number": 55},),
    )

    with tenant_verification_scope(lambda tid, db: tid == tenant_id and db == db_name):
        with Transaction().start(db_name, restricted_user_id) as tx:
            Queue = pool.get("ir.queue")
            task_id = Queue.push("tb02-restricted", data)
            tx.commit()

        # Direct task.run() enforces _check_access=True and raises AccessError
        with Transaction().start(db_name, 0):
            Queue = pool.get("ir.queue")
            with pytest.raises(AccessError):
                Queue(task_id).run()

        # Real Tryton worker catches UserError/AccessError, logs ir.error, and rolls back
        run_task(pool, task_id)

        with Transaction().start(db_name, 0, readonly=True):
            Cron = pool.get("ir.cron")
            Queue = pool.get("ir.queue")
            Error = pool.get("ir.error")
            assert Cron(cron_id).interval_number == 2
            assert Queue(task_id).finished_at is None
            assert len(Error.search([])) >= 1
