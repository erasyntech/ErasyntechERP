"""Authoritative Tryton 8.0.15 adapter for the Erasyntech Python BFF.

All ERP business rules, sequences, state transitions, and 5-level access controls
execute inside Tryton. Never exposes raw Tryton tracebacks or database DSNs.
"""

from __future__ import annotations

from contextlib import contextmanager
from datetime import date, datetime
from decimal import Decimal
import os
from pathlib import Path
from typing import Any, Callable, Iterator, TypeVar

T = TypeVar("T")

_LOCKED_TABLES = frozenset(
    {
        "account_fiscalyear",
        "account_period",
        "account_journal_period",
        "account_move",
        "account_move_line",
        "account_invoice",
        "ir_sequence",
        "ir_sequence_strict",
        "stock_move",
        "stock_inventory",
        "stock_shipment_out",
        "stock_shipment_in",
        "sale_sale",
        "purchase_purchase",
        "production",
    }
)


class BffError(Exception):
    status_code: int = 500
    code: str = "internal_error"

    def __init__(self, message: str, *, code: str | None = None) -> None:
        super().__init__(message)
        if code:
            self.code = code


class BffForbiddenError(BffError):
    status_code = 403
    code = "forbidden"


class BffValidationError(BffError):
    status_code = 422
    code = "validation_error"


class BffNotFoundError(BffError):
    status_code = 404
    code = "not_found"


class BffAuthError(BffError):
    status_code = 401
    code = "unauthorized"


def _to_json_value(val: Any) -> Any:
    if isinstance(val, Decimal):
        return str(val)
    if isinstance(val, (date, datetime)):
        return val.isoformat()
    if hasattr(val, "id") and hasattr(val, "rec_name"):
        return {"id": val.id, "name": val.rec_name}
    return val


class TrytonAdapter:
    """Centralized server-side Tryton Pool & Transaction adapter."""

    def __init__(self, conf_path: Path) -> None:
        self._conf_path = conf_path
        self._initialized = False
        self._pools: dict[str, Any] = {}

    def ensure_started(self) -> None:
        if self._initialized:
            return
        os.environ["TZ"] = "UTC"
        from trytond import config
        from trytond.pool import Pool

        from tryton_integration.ir_queue_guard import install_ir_queue_guard

        config.update_etc(str(self._conf_path))
        Pool.start()
        install_ir_queue_guard()
        self._initialized = True

    def _get_pool(self, db_name: str) -> Any:
        self.ensure_started()
        if db_name not in self._pools:
            from trytond.pool import Pool

            pool = Pool(db_name)
            pool.init()
            self._pools[db_name] = pool
        return self._pools[db_name]

    @contextmanager
    def _tx(
        self,
        db_name: str,
        user_id: int,
        *,
        company_id: int | None = None,
        readonly: bool = True,
        check_access: bool = True,
    ) -> Iterator[tuple[Any, Any]]:
        pool = self._get_pool(db_name)
        from trytond.exceptions import TrytonException
        from trytond.model.modelstorage import AccessError
        from trytond.transaction import Transaction, _TransactionLockError

        ctx: dict[str, Any] = {"_check_access": check_access}
        if company_id is not None:
            ctx["company"] = company_id

        try:
            with Transaction().start(
                db_name, user_id, readonly=readonly, context=ctx
            ) as transaction:
                if not readonly:
                    transaction._locked_tables.update(_LOCKED_TABLES)
                try:
                    yield transaction, pool
                    if not readonly:
                        transaction.commit()
                except Exception:
                    transaction.rollback()
                    raise
        except AccessError as exc:
            raise BffForbiddenError("Access denied by Tryton authorization") from exc
        except _TransactionLockError as exc:
            raise BffValidationError("Concurrent lock conflict; please retry") from exc
        except TrytonException as exc:
            raise BffValidationError(str(exc)) from exc

    def authenticate_user(
        self, db_name: str, login: str, password: str
    ) -> tuple[int, str, list[int]]:
        """Verify credentials against Tryton res.user without exposing password."""
        pool = self._get_pool(db_name)
        from trytond.transaction import Transaction

        with Transaction().start(db_name, 0, readonly=False) as tx:
            User = pool.get("res.user")
            user_id = User.get_login(login, {"password": password})
            if not user_id:
                tx.rollback()
                raise BffAuthError("Invalid credentials")
            user = User(user_id)
            company_ids = [c.id for c in user.companies]
            display_name = user.name or user.login
            tx.commit()
            return user_id, display_name, company_ids

    def list_records(
        self,
        db_name: str,
        user_id: int,
        company_id: int,
        model_name: str,
        fields: list[str],
        *,
        domain: list[Any] | None = None,
        offset: int = 0,
        limit: int = 50,
    ) -> dict[str, Any]:
        safe_limit = max(1, min(limit, 100))
        safe_offset = max(0, offset)
        with self._tx(
            db_name, user_id, company_id=company_id, readonly=True, check_access=True
        ) as (_, pool):
            Model = pool.get(model_name)
            search_domain = domain or []
            total = Model.search_count(search_domain)
            rows = Model.search_read(
                search_domain,
                offset=safe_offset,
                limit=safe_limit,
                order=[("id", "DESC")],
                fields_names=fields,
            )
            items = [
                {k: _to_json_value(v) for k, v in row.items()}
                for row in rows
            ]
            return {
                "items": items,
                "total": total,
                "offset": safe_offset,
                "limit": safe_limit,
            }

    def count_model(
        self,
        db_name: str,
        user_id: int,
        company_id: int,
        model_name: str,
        domain: list[Any] | None = None,
    ) -> int:
        with self._tx(
            db_name, user_id, company_id=company_id, readonly=True, check_access=True
        ) as (_, pool):
            Model = pool.get(model_name)
            return int(Model.search_count(domain or []))

    def create_party(
        self,
        db_name: str,
        user_id: int,
        company_id: int,
        *,
        name: str,
        city: str | None = None,
    ) -> dict[str, Any]:
        with self._tx(
            db_name, user_id, company_id=company_id, readonly=False, check_access=True
        ) as (_, pool):
            Party = pool.get("party.party")
            vals: dict[str, Any] = {"name": name.strip()}
            if city:
                vals["addresses"] = [("create", [{"city": city.strip()}])]
            (record,) = Party.create([vals])
            return {"id": record.id, "name": record.name}

    def create_sale_draft(
        self,
        db_name: str,
        user_id: int,
        company_id: int,
        *,
        party_id: int,
        currency_id: int,
        warehouse_id: int | None = None,
    ) -> dict[str, Any]:
        with self._tx(
            db_name, user_id, company_id=company_id, readonly=False, check_access=True
        ) as (_, pool):
            Sale = pool.get("sale.sale")
            Party = pool.get("party.party")
            party = Party(party_id)
            if not party.addresses:
                raise BffValidationError("Customer party must have an address")
            vals: dict[str, Any] = {
                "company": company_id,
                "party": party_id,
                "invoice_address": party.addresses[0].id,
                "shipment_address": party.addresses[0].id,
                "currency": currency_id,
            }
            if warehouse_id is not None:
                vals["warehouse"] = warehouse_id
            (sale,) = Sale.create([vals])
            return {
                "id": sale.id,
                "number": sale.number,
                "state": sale.state,
                "party": {"id": party.id, "name": party.name},
            }

    def transition_sale(
        self,
        db_name: str,
        user_id: int,
        company_id: int,
        sale_id: int,
        action: str,
    ) -> dict[str, Any]:
        if action not in {"quote", "confirm", "cancel"}:
            raise BffValidationError(f"Unsupported sale action: {action}")
        with self._tx(
            db_name, user_id, company_id=company_id, readonly=False, check_access=True
        ) as (_, pool):
            Sale = pool.get("sale.sale")
            found = Sale.search([("id", "=", sale_id), ("company", "=", company_id)])
            if not found:
                raise BffNotFoundError("Sale order not found in active company")
            sale = found[0]
            getattr(Sale, action)([sale])
            return {"id": sale.id, "number": sale.number, "state": sale.state}
