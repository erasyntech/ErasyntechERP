"""TB-02 — Tenant and access-context wrapper for Tryton ir.queue background jobs.

Upstream Tryton `ir.queue` workers execute tasks outside the originating HTTP
request and bypass `_check_access` unless context is explicitly serialized,
validated fail-closed, and re-applied on execution.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable, TypeVar
from uuid import UUID

T = TypeVar("T")

QUEUE_CONTEXT_KEY = "_erasyntech_context"


class QueueContextError(PermissionError):
    """Raised fail-closed when queue tenant or access context is missing or invalid."""


@dataclass(frozen=True, slots=True)
class QueueExecutionContext:
    """Immutable, validated execution context for a background Tryton task."""

    tenant_id: UUID
    company_id: int
    user_id: int
    db_name: str
    correlation_id: str | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.tenant_id, UUID):
            raise QueueContextError("tenant_id must be a valid UUID")
        if not isinstance(self.company_id, int) or self.company_id <= 0:
            raise QueueContextError("company_id must be a positive integer")
        if not isinstance(self.user_id, int) or self.user_id <= 0:
            raise QueueContextError("user_id must be a positive integer (never root=0)")
        if not self.db_name or not self.db_name.strip():
            raise QueueContextError("db_name must be a non-empty database identifier")


def serialize_queue_payload(
    context: QueueExecutionContext,
    payload: dict[str, Any],
) -> dict[str, Any]:
    """Attach mandatory tenant/caller context envelope to a background job payload."""
    if not isinstance(payload, dict):
        raise QueueContextError("Queue payload must be a dictionary")
    return {
        **payload,
        QUEUE_CONTEXT_KEY: {
            "tenant_id": str(context.tenant_id),
            "company_id": context.company_id,
            "user_id": context.user_id,
            "db_name": context.db_name,
            "correlation_id": context.correlation_id,
            "enforce_check_access": True,
        },
    }


def extract_queue_context(
    envelope: dict[str, Any],
    *,
    expected_tenant_id: UUID | str | None = None,
    expected_db_name: str | None = None,
) -> QueueExecutionContext:
    """Validate and extract QueueExecutionContext fail-closed from a job envelope."""
    if not isinstance(envelope, dict) or QUEUE_CONTEXT_KEY not in envelope:
        raise QueueContextError("Missing mandatory queue execution context")

    raw = envelope[QUEUE_CONTEXT_KEY]
    if not isinstance(raw, dict):
        raise QueueContextError("Malformed queue execution context")

    if raw.get("enforce_check_access") is not True:
        raise QueueContextError("Queue context must enforce _check_access=True")

    try:
        tenant_uuid = UUID(str(raw["tenant_id"]))
    except (KeyError, ValueError, TypeError) as exc:
        raise QueueContextError("Invalid or missing tenant_id in queue context") from exc

    company_id = raw.get("company_id")
    user_id = raw.get("user_id")
    db_name = raw.get("db_name")
    correlation_id = raw.get("correlation_id")

    if not isinstance(company_id, int) or isinstance(company_id, bool):
        raise QueueContextError("Invalid company_id in queue context")
    if not isinstance(user_id, int) or isinstance(user_id, bool):
        raise QueueContextError("Invalid user_id in queue context")
    if not isinstance(db_name, str):
        raise QueueContextError("Invalid db_name in queue context")

    ctx = QueueExecutionContext(
        tenant_id=tenant_uuid,
        company_id=company_id,
        user_id=user_id,
        db_name=db_name,
        correlation_id=str(correlation_id) if correlation_id is not None else None,
    )

    if expected_tenant_id is not None:
        expected_uuid = (
            expected_tenant_id
            if isinstance(expected_tenant_id, UUID)
            else UUID(str(expected_tenant_id))
        )
        if ctx.tenant_id != expected_uuid:
            raise QueueContextError(
                "Cross-tenant queue execution denied: tenant_id mismatch"
            )

    if expected_db_name is not None and ctx.db_name != expected_db_name:
        raise QueueContextError(
            "Cross-tenant queue execution denied: db_name mismatch"
        )

    return ctx


def execute_with_queue_context(
    envelope: dict[str, Any],
    runner: Callable[[QueueExecutionContext, dict[str, Any], dict[str, Any]], T],
    *,
    expected_tenant_id: UUID | str,
    expected_db_name: str,
) -> T:
    """Execute a background task with validated tenant context and _check_access=True.

    The `runner` receives `(context, clean_payload, tryton_tx_context)` where
    `tryton_tx_context` always sets `_check_access: True` and `company: context.company_id`.
    """
    ctx = extract_queue_context(
        envelope,
        expected_tenant_id=expected_tenant_id,
        expected_db_name=expected_db_name,
    )
    clean_payload = {k: v for k, v in envelope.items() if k != QUEUE_CONTEXT_KEY}
    tryton_tx_context: dict[str, Any] = {
        "_check_access": True,
        "company": ctx.company_id,
    }
    return runner(ctx, clean_payload, tryton_tx_context)
