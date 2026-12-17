"""Tests for TB-02 ir.queue tenant and _check_access context wrapper."""

from __future__ import annotations

from uuid import uuid4

import pytest

from tryton_integration.queue_context import (
    QUEUE_CONTEXT_KEY,
    QueueContextError,
    QueueExecutionContext,
    execute_with_queue_context,
    extract_queue_context,
    serialize_queue_payload,
)


def test_queue_context_authorized_execution_enforces_check_access() -> None:
    tenant_id = uuid4()
    ctx = QueueExecutionContext(
        tenant_id=tenant_id,
        company_id=2,
        user_id=14,
        db_name="erp_prod_acme",
        correlation_id="corr-101",
    )
    envelope = serialize_queue_payload(ctx, {"model": "sale.sale", "record_id": 55})

    observed: dict[str, object] = {}

    def runner(
        exec_ctx: QueueExecutionContext,
        payload: dict[str, object],
        tx_ctx: dict[str, object],
    ) -> str:
        observed["tenant_id"] = exec_ctx.tenant_id
        observed["payload"] = payload
        observed["tx_ctx"] = tx_ctx
        return "ok"

    result = execute_with_queue_context(
        envelope,
        runner,
        expected_tenant_id=tenant_id,
        expected_db_name="erp_prod_acme",
    )

    assert result == "ok"
    assert observed["tenant_id"] == tenant_id
    assert observed["payload"] == {"model": "sale.sale", "record_id": 55}
    assert observed["tx_ctx"] == {"_check_access": True, "company": 2}


def test_queue_context_denies_missing_or_malformed_context() -> None:
    tenant_id = uuid4()
    with pytest.raises(QueueContextError, match="Missing mandatory queue"):
        extract_queue_context({"record_id": 1}, expected_tenant_id=tenant_id)

    with pytest.raises(QueueContextError, match="Malformed queue"):
        extract_queue_context(
            {QUEUE_CONTEXT_KEY: "not-a-dict"}, expected_tenant_id=tenant_id
        )


def test_queue_context_denies_disabled_check_access_or_root_user() -> None:
    tenant_id = uuid4()
    envelope = {
        QUEUE_CONTEXT_KEY: {
            "tenant_id": str(tenant_id),
            "company_id": 1,
            "user_id": 5,
            "db_name": "erp_prod_acme",
            "enforce_check_access": False,
        }
    }
    with pytest.raises(QueueContextError, match="_check_access=True"):
        extract_queue_context(envelope, expected_tenant_id=tenant_id)

    with pytest.raises(QueueContextError, match="never root=0"):
        QueueExecutionContext(
            tenant_id=tenant_id,
            company_id=1,
            user_id=0,
            db_name="erp_prod_acme",
        )


def test_queue_context_blocks_cross_tenant_and_cross_db_execution() -> None:
    tenant_a = uuid4()
    tenant_b = uuid4()
    ctx = QueueExecutionContext(
        tenant_id=tenant_a,
        company_id=1,
        user_id=7,
        db_name="erp_prod_alpha",
    )
    envelope = serialize_queue_payload(ctx, {"action": "post"})

    with pytest.raises(QueueContextError, match="tenant_id mismatch"):
        execute_with_queue_context(
            envelope,
            lambda _c, _p, _t: None,
            expected_tenant_id=tenant_b,
            expected_db_name="erp_prod_alpha",
        )

    with pytest.raises(QueueContextError, match="db_name mismatch"):
        execute_with_queue_context(
            envelope,
            lambda _c, _p, _t: None,
            expected_tenant_id=tenant_a,
            expected_db_name="erp_prod_beta",
        )


def test_queue_context_propagates_tryton_access_denied_exception() -> None:
    tenant_id = uuid4()
    ctx = QueueExecutionContext(
        tenant_id=tenant_id,
        company_id=1,
        user_id=9,
        db_name="erp_prod_alpha",
    )
    envelope = serialize_queue_payload(ctx, {"model": "account.invoice"})

    class SimulatedAccessError(PermissionError):
        pass

    def denied_runner(_c: object, _p: object, tx_ctx: dict[str, object]) -> None:
        assert tx_ctx["_check_access"] is True
        raise SimulatedAccessError("User lacks write access on account.invoice")

    with pytest.raises(SimulatedAccessError, match="account.invoice"):
        execute_with_queue_context(
            envelope,
            denied_runner,
            expected_tenant_id=tenant_id,
            expected_db_name="erp_prod_alpha",
        )
