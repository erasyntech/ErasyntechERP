"""TB-02 — Real Tryton 8.0 `ir.queue` PoolMeta Guard Integration.

Integrates fail-closed tenant, user, database, and `_check_access=True`
validation directly into Tryton's `ir.queue` (`Queue.push` and `Queue.run`)
using Tryton's supported `PoolMeta` model-extension mechanism.

Every task executed via `trytond.worker.run_task`, `ir.queue.run()`, or
`ir.queue.push()` is validated before entering `super().run()` / `super().push()`.
"""

from __future__ import annotations

from contextlib import contextmanager
from contextvars import ContextVar
from typing import Any, Callable, Iterator
from uuid import UUID

from trytond.pool import Pool, PoolMeta
from trytond.transaction import Transaction

from tryton_integration.queue_context import (
    QUEUE_CONTEXT_KEY,
    QueueContextError,
    QueueExecutionContext,
    extract_queue_context,
    serialize_queue_payload,
)

TenantVerifier = Callable[[UUID, str], bool]

_DEFAULT_TENANT_VERIFIER: TenantVerifier | None = None
_SCOPED_TENANT_VERIFIER: ContextVar[TenantVerifier | None] = ContextVar(
    "erasyntech_queue_tenant_verifier", default=None
)
_GUARD_INSTALLED = False


def set_default_tenant_verifier(verifier: TenantVerifier | None) -> None:
    """Register a process-wide tenant/db verifier for `ir.queue` tasks."""
    global _DEFAULT_TENANT_VERIFIER
    _DEFAULT_TENANT_VERIFIER = verifier


@contextmanager
def tenant_verification_scope(verifier: TenantVerifier | None) -> Iterator[None]:
    """Temporarily bind a tenant/db verifier for the current execution context."""
    token = _SCOPED_TENANT_VERIFIER.set(verifier)
    try:
        yield
    finally:
        _SCOPED_TENANT_VERIFIER.reset(token)


def _get_active_verifier() -> TenantVerifier | None:
    scoped = _SCOPED_TENANT_VERIFIER.get()
    return scoped if scoped is not None else _DEFAULT_TENANT_VERIFIER


def _validate_queue_task_data(
    data: Any, *, current_db_name: str
) -> tuple[QueueExecutionContext, dict[str, Any]]:
    """Validate `ir.queue` task `data` fail-closed and return sanitized data."""
    if not isinstance(data, dict):
        raise QueueContextError("ir.queue task data must be a dictionary")

    user_id = data.get("user")
    if not isinstance(user_id, int) or isinstance(user_id, bool) or user_id <= 0:
        raise QueueContextError(
            "ir.queue task requires a positive non-root user_id (never user=0)"
        )

    raw_context = data.get("context")
    if not isinstance(raw_context, dict):
        raise QueueContextError("ir.queue task is missing mandatory context dictionary")

    if raw_context.get("_check_access") is False:
        raise QueueContextError("ir.queue task cannot disable _check_access")

    ctx = extract_queue_context(
        raw_context,
        expected_db_name=current_db_name,
    )

    if ctx.user_id != user_id:
        raise QueueContextError(
            "ir.queue task user_id mismatch between task.user and _erasyntech_context"
        )

    verifier = _get_active_verifier()
    if verifier is not None:
        try:
            allowed = bool(verifier(ctx.tenant_id, current_db_name))
        except Exception as exc:
            raise QueueContextError(
                "Tenant verification failed for ir.queue task"
            ) from exc
        if not allowed:
            raise QueueContextError(
                "Inactive, invalid, or unauthorized tenant for ir.queue task"
            )

    sanitized_context = dict(raw_context)
    sanitized_context["_check_access"] = True
    sanitized_context["company"] = ctx.company_id

    sanitized_data = dict(data)
    sanitized_data["context"] = sanitized_context
    return ctx, sanitized_data


def build_guarded_queue_data(
    *,
    context: QueueExecutionContext,
    model: str,
    method: str,
    instances: int | list[int],
    args: tuple[Any, ...] | list[Any] = (),
    kwargs: dict[str, Any] | None = None,
    extra_context: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Construct an `ir.queue.push` payload with mandatory tenant & access context."""
    base_context = dict(extra_context or {})
    if base_context.get("_check_access") is False:
        raise QueueContextError("Cannot disable _check_access in guarded queue data")
    base_context["_check_access"] = True
    base_context["company"] = context.company_id
    wrapped_context = serialize_queue_payload(context, base_context)
    return {
        "model": model,
        "method": method,
        "instances": instances,
        "user": context.user_id,
        "context": wrapped_context,
        "args": list(args),
        "kwargs": dict(kwargs or {}),
    }


class QueueContextGuard(metaclass=PoolMeta):
    """Tryton `PoolMeta` extension enforcing TB-02 on `ir.queue`."""

    __name__ = "ir.queue"

    @classmethod
    def push(cls, name, data, scheduled_at=None, expected_at=None):
        current_db = Transaction().database.name
        _, sanitized_data = _validate_queue_task_data(data, current_db_name=current_db)
        return super().push(
            name,
            sanitized_data,
            scheduled_at=scheduled_at,
            expected_at=expected_at,
        )

    def run(self):
        current_db = Transaction().database.name
        _, sanitized_data = _validate_queue_task_data(
            self.data, current_db_name=current_db
        )
        self.data = sanitized_data
        return super().run()


_ORIG_POOL_START = Pool.start


def _ensure_queue_guard_registered() -> None:
    ir_models = Pool.classes["model"].get("ir")
    if ir_models is None or QueueContextGuard not in ir_models:
        Pool.register(QueueContextGuard, module="ir", type_="model")


def install_ir_queue_guard() -> None:
    """Register `QueueContextGuard` into Tryton's `ir` module `Pool` idempotently.

    Hooks `Pool.start` so that `QueueContextGuard` is always registered after
    `trytond.ir` loads, even if `Pool.start()` is invoked multiple times.
    """
    global _GUARD_INSTALLED
    if not _GUARD_INSTALLED:
        orig_start = _ORIG_POOL_START

        @classmethod  # type: ignore[misc]
        def _guarded_pool_start(cls):
            result = orig_start.__func__(cls)
            _ensure_queue_guard_registered()
            return result

        Pool.start = _guarded_pool_start  # type: ignore[method-assign]
        _GUARD_INSTALLED = True

    Pool.start()
    _ensure_queue_guard_registered()
