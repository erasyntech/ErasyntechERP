"""Authoritative Tryton 8.0.15 adapter for the Erasyntech Python BFF.

All ERP business rules, sequences, state transitions, and 5-level access controls
execute inside Tryton. Never exposes raw Tryton tracebacks or database DSNs.
"""

from __future__ import annotations

from contextlib import contextmanager
from datetime import date, datetime, timezone
from decimal import Decimal
import os
from pathlib import Path
import re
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


_LOCK_CONFLICT_SQLSTATES = frozenset({"55P03", "40P01", "40001"})
_LOCK_CONFLICT_CLASS_NAMES = frozenset(
    {"LockNotAvailable", "DeadlockDetected", "SerializationFailure"}
)
_SQLITE_LOCK_MESSAGES = ("database is locked", "database table is locked")


def _is_lock_conflict(exc: BaseException) -> bool:
    """Return True only for confirmed database lock or serialization conflicts."""
    sqlstate = getattr(exc, "sqlstate", None)
    if sqlstate is not None:
        return sqlstate in _LOCK_CONFLICT_SQLSTATES
    if exc.__class__.__name__ in _LOCK_CONFLICT_CLASS_NAMES:
        return True
    if type(exc).__module__ == "sqlite3":
        msg = str(exc).lower()
        return any(token in msg for token in _SQLITE_LOCK_MESSAGES)
    return False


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
        from trytond.backend import (
            DatabaseDataError,
            DatabaseIntegrityError,
            DatabaseOperationalError,
        )
        from trytond.exceptions import ConcurrencyException, TrytonException
        from trytond.model.modelstorage import AccessError
        from trytond.transaction import (
            Transaction,
            _TransactionLockError,
            _TransactionLockRecordsError,
        )

        ctx: dict[str, Any] = {"_check_access": check_access}
        if company_id is not None:
            ctx["company"] = company_id
            ctx["_companies"] = (company_id,)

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
        except (_TransactionLockError, _TransactionLockRecordsError) as exc:
            raise BffValidationError("Concurrent lock conflict; please retry") from exc
        except ConcurrencyException as exc:
            raise BffValidationError("Stale-state conflict; please retry") from exc
        except (DatabaseIntegrityError, DatabaseDataError) as exc:
            raise BffValidationError("Duplicate or invalid database constraint value") from exc
        except DatabaseOperationalError as exc:
            if _is_lock_conflict(exc):
                raise BffValidationError("Concurrent lock conflict; please retry") from exc
            raise
        except TrytonException as exc:
            raise BffValidationError(str(exc)) from exc
        except Exception as exc:
            if _is_lock_conflict(exc):
                raise BffValidationError("Concurrent lock conflict; please retry") from exc
            if exc.__class__.__name__ in {"IntegrityError", "UniqueViolation"}:
                raise BffValidationError("Duplicate or invalid database constraint value") from exc
            raise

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

    # ------------------------------------------------------------------
    # Consumable Inventory Workflows (M2-1.1 — product.type == 'goods')
    # ------------------------------------------------------------------
    @staticmethod
    def _ensure_consumable_product(pool: Any, product_id: int) -> Any:
        Product = pool.get("product.product")
        found = Product.search([("id", "=", product_id)])
        if not found:
            raise BffNotFoundError(f"Product {product_id} not found")
        product = found[0]
        if product.type != "goods":
            raise BffValidationError(
                "Only consumable ('goods') products are allowed in consumable inventory workflows"
            )
        return product

    def create_consumable_product(
        self,
        db_name: str,
        user_id: int,
        company_id: int,
        *,
        name: str,
        default_uom_id: int,
        code: str | None = None,
        product_type: str = "goods",
        list_price: Decimal = Decimal("0"),
    ) -> dict[str, Any]:
        if product_type != "goods":
            raise BffValidationError(
                "Consumable product creation only accepts product_type='goods'"
            )
        with self._tx(
            db_name, user_id, company_id=company_id, readonly=False, check_access=True
        ) as (_, pool):
            Template = pool.get("product.template")
            Uom = pool.get("product.uom")
            if not Uom.search([("id", "=", default_uom_id)]):
                raise BffNotFoundError(f"UoM {default_uom_id} not found")
            prod_vals: dict[str, Any] = {}
            if code:
                prod_vals["suffix_code"] = code.strip()
            (tmpl,) = Template.create(
                [
                    {
                        "name": name.strip(),
                        "type": "goods",
                        "default_uom": default_uom_id,
                        "list_price": list_price,
                        "products": [("create", [prod_vals])],
                    }
                ]
            )
            product = tmpl.products[0]
            return {
                "template_id": tmpl.id,
                "product_id": product.id,
                "code": product.code,
                "name": tmpl.name,
                "type": tmpl.type,
            }

    def create_stock_inventory(
        self,
        db_name: str,
        user_id: int,
        company_id: int,
        *,
        location_id: int,
        lines: list[dict[str, Any]],
        inventory_date: date | None = None,
    ) -> dict[str, Any]:
        if not lines:
            raise BffValidationError("Inventory count must include at least one line")
        with self._tx(
            db_name, user_id, company_id=company_id, readonly=False, check_access=True
        ) as (_, pool):
            Inventory = pool.get("stock.inventory")
            Location = pool.get("stock.location")
            if not Location.search([("id", "=", location_id)]):
                raise BffNotFoundError(f"Location {location_id} not found")

            line_vals: list[dict[str, Any]] = []
            for item in lines:
                qty = float(item["quantity"])
                if qty < 0:
                    raise BffValidationError("Inventory count quantity must be >= 0")
                product = self._ensure_consumable_product(pool, int(item["product_id"]))
                line_vals.append({"product": product.id, "quantity": qty})

            vals: dict[str, Any] = {
                "company": company_id,
                "location": location_id,
                "lines": [("create", line_vals)],
            }
            if inventory_date is not None:
                vals["date"] = inventory_date
            (inv,) = Inventory.create([vals])
            return {
                "id": inv.id,
                "state": inv.state,
                "location": {"id": inv.location.id, "name": inv.location.rec_name},
                "line_count": len(inv.lines),
            }

    def confirm_stock_inventory(
        self,
        db_name: str,
        user_id: int,
        company_id: int,
        inventory_id: int,
    ) -> dict[str, Any]:
        with self._tx(
            db_name, user_id, company_id=company_id, readonly=False, check_access=True
        ) as (_, pool):
            Inventory = pool.get("stock.inventory")
            found = Inventory.search([("id", "=", inventory_id), ("company", "=", company_id)])
            if not found:
                raise BffNotFoundError("Stock inventory not found in active company")
            inv = found[0]
            for line in inv.lines:
                if line.product.type != "goods":
                    raise BffValidationError(
                        "Only consumable ('goods') products are allowed in consumable inventory workflows"
                    )
            Inventory.confirm([inv])
            return {"id": inv.id, "state": inv.state}

    def create_stock_shipment(
        self,
        db_name: str,
        user_id: int,
        company_id: int,
        *,
        kind: str,
        lines: list[dict[str, Any]],
        supplier_id: int | None = None,
        customer_id: int | None = None,
        warehouse_id: int | None = None,
        from_location_id: int | None = None,
        to_location_id: int | None = None,
        planned_date: date | None = None,
    ) -> dict[str, Any]:
        if kind not in {"in", "out", "internal"}:
            raise BffValidationError(f"Unsupported shipment kind: {kind}")
        if not lines:
            raise BffValidationError("Shipment must include at least one line")

        with self._tx(
            db_name, user_id, company_id=company_id, readonly=False, check_access=True
        ) as (_, pool):
            Company = pool.get("company.company")
            Location = pool.get("stock.location")
            Party = pool.get("party.party")
            company = Company(company_id)

            if kind == "in":
                if supplier_id is None or warehouse_id is None:
                    raise BffValidationError("Supplier shipment requires supplier_id and warehouse_id")
                suppliers = Party.search([("id", "=", supplier_id)])
                warehouses = Location.search([("id", "=", warehouse_id), ("type", "=", "warehouse")])
                if not suppliers:
                    raise BffNotFoundError(f"Supplier {supplier_id} not found")
                if not warehouses:
                    raise BffNotFoundError(f"Warehouse {warehouse_id} not found")
                supplier = suppliers[0]
                warehouse = warehouses[0]
                src_loc = supplier.supplier_location.id
                dst_loc = warehouse.input_location.id
                move_field = "incoming_moves"
                Model = pool.get("stock.shipment.in")
                header: dict[str, Any] = {
                    "company": company_id,
                    "supplier": supplier.id,
                    "warehouse": warehouse.id,
                    "warehouse_input": warehouse.input_location.id,
                    "warehouse_storage": warehouse.storage_location.id,
                }
            elif kind == "out":
                if customer_id is None or warehouse_id is None:
                    raise BffValidationError("Outgoing shipment requires customer_id and warehouse_id")
                customers = Party.search([("id", "=", customer_id)])
                warehouses = Location.search([("id", "=", warehouse_id), ("type", "=", "warehouse")])
                if not customers:
                    raise BffNotFoundError(f"Customer {customer_id} not found")
                if not warehouses:
                    raise BffNotFoundError(f"Warehouse {warehouse_id} not found")
                customer = customers[0]
                if not customer.addresses:
                    raise BffValidationError("Customer party must have a delivery address")
                warehouse = warehouses[0]
                src_loc = warehouse.output_location.id
                dst_loc = customer.customer_location.id
                move_field = "outgoing_moves"
                Model = pool.get("stock.shipment.out")
                header = {
                    "company": company_id,
                    "customer": customer.id,
                    "delivery_address": customer.addresses[0].id,
                    "warehouse": warehouse.id,
                    "warehouse_output": warehouse.output_location.id,
                    "warehouse_storage": warehouse.storage_location.id,
                }
            else:
                if from_location_id is None or to_location_id is None:
                    raise BffValidationError("Internal shipment requires from_location_id and to_location_id")
                if not Location.search([("id", "=", from_location_id)]) or not Location.search([("id", "=", to_location_id)]):
                    raise BffNotFoundError("Source or destination location not found")
                src_loc = from_location_id
                dst_loc = to_location_id
                move_field = "moves"
                Model = pool.get("stock.shipment.internal")
                header = {
                    "company": company_id,
                    "from_location": src_loc,
                    "to_location": dst_loc,
                }

            if planned_date is not None:
                header["planned_date"] = planned_date

            move_vals: list[dict[str, Any]] = []
            for item in lines:
                qty = float(item["quantity"])
                if qty <= 0:
                    raise BffValidationError("Shipment line quantity must be > 0")
                product = self._ensure_consumable_product(pool, int(item["product_id"]))
                move_val: dict[str, Any] = {
                    "company": company_id,
                    "product": product.id,
                    "unit": product.default_uom.id,
                    "quantity": qty,
                    "from_location": src_loc,
                    "to_location": dst_loc,
                    "currency": company.currency.id,
                }
                if kind in {"in", "out"}:
                    move_val["unit_price"] = Decimal(str(item.get("unit_price", "0")))
                move_vals.append(move_val)
            (shipment,) = Model.create([header])
            Model.write([shipment], {move_field: [("create", move_vals)]})
            return {
                "id": shipment.id,
                "kind": kind,
                "number": shipment.number,
                "state": shipment.state,
            }

    # ------------------------------------------------------------------
    # Phase 3B-1 Stock Control & Consumable Visibility (MOD-04, non-GL)
    # ------------------------------------------------------------------
    def get_inventory_on_hand(
        self,
        db_name: str,
        user_id: int,
        company_id: int,
        *,
        product_id: int | None = None,
        location_id: int | None = None,
        offset: int = 0,
        limit: int = 50,
    ) -> dict[str, Any]:
        safe_limit = max(1, min(limit, 200))
        safe_offset = max(0, offset)
        with self._tx(
            db_name, user_id, company_id=company_id, readonly=True, check_access=True
        ) as (_, pool):
            Move = pool.get("stock.move")
            Product = pool.get("product.product")
            Location = pool.get("stock.location")

            domain: list[Any] = [
                ("company", "=", company_id),
                ("state", "=", "done"),
                ("product.template.type", "=", "goods"),
            ]
            if product_id is not None:
                domain.append(("product", "=", product_id))
            moves = Move.search(domain)

            loc_types: dict[int, str] = {}
            loc_names: dict[int, str] = {}
            prod_meta: dict[int, dict[str, Any]] = {}
            balances: dict[tuple[int, int], float] = {}

            for mv in moves:
                pid = mv.product.id
                if pid not in prod_meta:
                    prod_meta[pid] = {
                        "product_id": pid,
                        "product_code": mv.product.code,
                        "product_name": mv.product.rec_name,
                        "uom": mv.product.default_uom.rec_name if mv.product.default_uom else None,
                    }
                qty = float(mv.quantity or 0.0)
                for loc, sign in ((mv.from_location, -1.0), (mv.to_location, 1.0)):
                    if not loc:
                        continue
                    lid = loc.id
                    if lid not in loc_types:
                        loc_types[lid] = loc.type
                        loc_names[lid] = loc.rec_name
                    if loc.type not in {"warehouse", "storage"}:
                        continue
                    if location_id is not None and lid != location_id:
                        continue
                    key = (pid, lid)
                    balances[key] = balances.get(key, 0.0) + sign * qty

            # If a specific product/location was queried, resolve metadata cleanly
            rows: list[dict[str, Any]] = []
            for (pid, lid), qty in sorted(
                balances.items(),
                key=lambda kv: (prod_meta[kv[0][0]]["product_name"] or "", loc_names[kv[0][1]] or ""),
            ):
                if abs(qty) < 1e-9:
                    continue
                pm = prod_meta[pid]
                rows.append(
                    {
                        "product_id": pid,
                        "product_code": pm["product_code"],
                        "product_name": pm["product_name"],
                        "uom": pm["uom"],
                        "location_id": lid,
                        "location_name": loc_names[lid],
                        "location_type": loc_types[lid],
                        "quantity": round(qty, 4),
                    }
                )
            total = len(rows)
            return {
                "items": rows[safe_offset : safe_offset + safe_limit],
                "total": total,
                "offset": safe_offset,
                "limit": safe_limit,
            }

    @staticmethod
    def _serialize_shipment_summary(kind: str, rec: Any) -> dict[str, Any]:
        base: dict[str, Any] = {
            "id": rec.id,
            "kind": kind,
            "company_id": rec.company.id,
            "number": getattr(rec, "number", None),
            "state": rec.state,
            "planned_date": rec.planned_date.isoformat() if getattr(rec, "planned_date", None) else None,
            "effective_date": rec.effective_date.isoformat() if getattr(rec, "effective_date", None) else None,
        }
        if kind == "in":
            base["supplier"] = (
                {"id": rec.supplier.id, "name": rec.supplier.rec_name}
                if getattr(rec, "supplier", None)
                else None
            )
            base["warehouse"] = (
                {"id": rec.warehouse.id, "name": rec.warehouse.rec_name}
                if getattr(rec, "warehouse", None)
                else None
            )
            base["line_count"] = len(getattr(rec, "incoming_moves", []) or [])
        elif kind == "out":
            base["customer"] = (
                {"id": rec.customer.id, "name": rec.customer.rec_name}
                if getattr(rec, "customer", None)
                else None
            )
            base["warehouse"] = (
                {"id": rec.warehouse.id, "name": rec.warehouse.rec_name}
                if getattr(rec, "warehouse", None)
                else None
            )
            base["line_count"] = len(getattr(rec, "outgoing_moves", []) or [])
        else:
            base["from_location"] = (
                {"id": rec.from_location.id, "name": rec.from_location.rec_name}
                if getattr(rec, "from_location", None)
                else None
            )
            base["to_location"] = (
                {"id": rec.to_location.id, "name": rec.to_location.rec_name}
                if getattr(rec, "to_location", None)
                else None
            )
            base["line_count"] = len(getattr(rec, "moves", []) or [])
        return base

    def list_stock_shipments(
        self,
        db_name: str,
        user_id: int,
        company_id: int,
        *,
        kind: str | None = None,
        state: str | None = None,
        offset: int = 0,
        limit: int = 50,
    ) -> dict[str, Any]:
        kind_models = {
            "in": "stock.shipment.in",
            "out": "stock.shipment.out",
            "internal": "stock.shipment.internal",
        }
        if kind is not None and kind not in kind_models:
            raise BffValidationError(f"Unsupported shipment kind: {kind}")
        target_kinds = [kind] if kind else ["in", "out", "internal"]
        safe_limit = max(1, min(limit, 100))
        safe_offset = max(0, offset)

        with self._tx(
            db_name, user_id, company_id=company_id, readonly=True, check_access=True
        ) as (_, pool):
            items: list[dict[str, Any]] = []
            for k in target_kinds:
                Model = pool.get(kind_models[k])
                domain: list[Any] = [("company", "=", company_id)]
                if state:
                    domain.append(("state", "=", state))
                recs = Model.search(domain, order=[("id", "DESC")])
                for r in recs:
                    items.append(self._serialize_shipment_summary(k, r))
            items.sort(
                key=lambda x: (x.get("planned_date") or "", x["id"]),
                reverse=True,
            )
            total = len(items)
            return {
                "items": items[safe_offset : safe_offset + safe_limit],
                "total": total,
                "offset": safe_offset,
                "limit": safe_limit,
            }

    def get_stock_shipment(
        self,
        db_name: str,
        user_id: int,
        company_id: int,
        *,
        kind: str,
        shipment_id: int,
    ) -> dict[str, Any]:
        kind_models = {
            "in": ("stock.shipment.in", "incoming_moves"),
            "out": ("stock.shipment.out", "outgoing_moves"),
            "internal": ("stock.shipment.internal", "moves"),
        }
        if kind not in kind_models:
            raise BffValidationError(f"Unsupported shipment kind: {kind}")
        model_name, move_attr = kind_models[kind]
        with self._tx(
            db_name, user_id, company_id=company_id, readonly=True, check_access=True
        ) as (_, pool):
            Model = pool.get(model_name)
            found = Model.search([("id", "=", shipment_id), ("company", "=", company_id)])
            if not found:
                raise BffNotFoundError("Shipment not found in active company")
            rec = found[0]
            data = self._serialize_shipment_summary(kind, rec)
            moves = getattr(rec, move_attr, []) or []
            data["lines"] = [
                {
                    "id": mv.id,
                    "product_id": mv.product.id,
                    "product_name": mv.product.rec_name,
                    "quantity": float(mv.quantity or 0.0),
                    "from_location": mv.from_location.rec_name if mv.from_location else None,
                    "to_location": mv.to_location.rec_name if mv.to_location else None,
                    "state": mv.state,
                }
                for mv in moves
            ]
            return data

    def list_stock_inventories(
        self,
        db_name: str,
        user_id: int,
        company_id: int,
        *,
        state: str | None = None,
        location_id: int | None = None,
        offset: int = 0,
        limit: int = 50,
    ) -> dict[str, Any]:
        safe_limit = max(1, min(limit, 100))
        safe_offset = max(0, offset)
        domain: list[Any] = [("company", "=", company_id)]
        if state:
            domain.append(("state", "=", state))
        if location_id is not None:
            domain.append(("location", "=", location_id))
        with self._tx(
            db_name, user_id, company_id=company_id, readonly=True, check_access=True
        ) as (_, pool):
            Inventory = pool.get("stock.inventory")
            total = Inventory.search_count(domain)
            recs = Inventory.search(
                domain,
                offset=safe_offset,
                limit=safe_limit,
                order=[("id", "DESC")],
            )
            return {
                "items": [
                    {
                        "id": inv.id,
                        "company_id": inv.company.id,
                        "location": {"id": inv.location.id, "name": inv.location.rec_name},
                        "date": inv.date.isoformat() if inv.date else None,
                        "state": inv.state,
                        "line_count": len(inv.lines or []),
                    }
                    for inv in recs
                ],
                "total": total,
                "offset": safe_offset,
                "limit": safe_limit,
            }

    def get_stock_inventory(
        self,
        db_name: str,
        user_id: int,
        company_id: int,
        inventory_id: int,
    ) -> dict[str, Any]:
        with self._tx(
            db_name, user_id, company_id=company_id, readonly=True, check_access=True
        ) as (_, pool):
            Inventory = pool.get("stock.inventory")
            found = Inventory.search([("id", "=", inventory_id), ("company", "=", company_id)])
            if not found:
                raise BffNotFoundError("Stock inventory count not found in active company")
            inv = found[0]
            lines: list[dict[str, Any]] = []
            total_variance = 0.0
            for ln in inv.lines or []:
                expected = float(getattr(ln, "expected_quantity", 0.0) or 0.0)
                counted = float(ln.quantity if ln.quantity is not None else expected)
                variance = round(counted - expected, 4)
                total_variance += variance
                lines.append(
                    {
                        "id": ln.id,
                        "product_id": ln.product.id,
                        "product_code": ln.product.code,
                        "product_name": ln.product.rec_name,
                        "expected_quantity": round(expected, 4),
                        "quantity": round(counted, 4),
                        "variance": variance,
                    }
                )
            return {
                "id": inv.id,
                "company_id": inv.company.id,
                "location": {"id": inv.location.id, "name": inv.location.rec_name},
                "date": inv.date.isoformat() if inv.date else None,
                "state": inv.state,
                "line_count": len(lines),
                "total_variance": round(total_variance, 4),
                "lines": lines,
            }

    def create_stock_location(
        self,
        db_name: str,
        user_id: int,
        company_id: int,
        *,
        name: str,
        loc_type: str = "storage",
        code: str | None = None,
        parent_id: int | None = None,
    ) -> dict[str, Any]:
        allowed_types = {"warehouse", "storage", "view"}
        if loc_type not in allowed_types:
            raise BffValidationError(
                f"Unsupported location type '{loc_type}'. Use warehouse, storage, or view."
            )
        clean_name = (name or "").strip()
        if not clean_name:
            raise BffValidationError("Location name is required.")
        with self._tx(
            db_name, user_id, company_id=company_id, readonly=False, check_access=True
        ) as (_, pool):
            Location = pool.get("stock.location")
            vals: dict[str, Any] = {
                "name": clean_name,
                "type": loc_type,
                "active": True,
            }
            if code is not None and code.strip():
                vals["code"] = code.strip().upper()
            if parent_id is not None:
                parents = Location.search([("id", "=", parent_id)])
                if not parents:
                    raise BffNotFoundError(f"Parent location {parent_id} not found")
                vals["parent"] = parents[0].id
            if loc_type == "warehouse":
                (inp,) = Location.create([{"name": f"{clean_name} Input", "type": "storage", "active": True}])
                (out,) = Location.create([{"name": f"{clean_name} Output", "type": "storage", "active": True}])
                (stg,) = Location.create([{"name": f"{clean_name} Storage", "type": "storage", "active": True}])
                vals["input_location"] = inp.id
                vals["output_location"] = out.id
                vals["storage_location"] = stg.id
            (loc,) = Location.create([vals])
            return {
                "id": loc.id,
                "name": loc.name,
                "code": loc.code,
                "type": loc.type,
                "active": bool(loc.active),
                "parent_id": loc.parent.id if loc.parent else None,
            }

    def update_stock_location(
        self,
        db_name: str,
        user_id: int,
        company_id: int,
        location_id: int,
        *,
        name: str | None = None,
        code: str | None = None,
        active: bool | None = None,
    ) -> dict[str, Any]:
        with self._tx(
            db_name, user_id, company_id=company_id, readonly=False, check_access=True
        ) as (_, pool):
            Location = pool.get("stock.location")
            found = Location.search([("id", "=", location_id)])
            if not found:
                raise BffNotFoundError("Location not found")
            loc = found[0]
            vals: dict[str, Any] = {}
            if name is not None:
                clean = name.strip()
                if not clean:
                    raise BffValidationError("Location name cannot be empty.")
                vals["name"] = clean
            if code is not None:
                vals["code"] = code.strip().upper() or None
            if active is not None:
                vals["active"] = bool(active)
            if vals:
                Location.write([loc], vals)
            updated = Location(loc.id)
            return {
                "id": updated.id,
                "name": updated.name,
                "code": updated.code,
                "type": updated.type,
                "active": bool(updated.active),
                "parent_id": updated.parent.id if updated.parent else None,
            }

    # ------------------------------------------------------------------
    # Physical Fixed Asset Register (M2-1.2 — inqilab_asset, no depreciation)
    # ------------------------------------------------------------------
    def list_asset_categories(
        self,
        db_name: str,
        user_id: int,
        company_id: int,
        *,
        offset: int = 0,
        limit: int = 50,
    ) -> dict[str, Any]:
        return self.list_records(
            db_name,
            user_id,
            company_id,
            "inqilab.asset.category",
            ["id", "name", "code", "description", "active"],
            domain=[("company", "=", company_id)],
            offset=offset,
            limit=limit,
        )

    def create_asset_category(
        self,
        db_name: str,
        user_id: int,
        company_id: int,
        *,
        name: str,
        code: str,
        description: str | None = None,
    ) -> dict[str, Any]:
        with self._tx(
            db_name, user_id, company_id=company_id, readonly=False, check_access=True
        ) as (_, pool):
            Category = pool.get("inqilab.asset.category")
            vals: dict[str, Any] = {
                "company": company_id,
                "name": name.strip(),
                "code": code.strip(),
            }
            if description is not None:
                vals["description"] = description.strip()
            (cat,) = Category.create([vals])
            return {
                "id": cat.id,
                "company_id": cat.company.id,
                "name": cat.name,
                "code": cat.code,
                "description": cat.description,
                "active": cat.active,
            }

    def list_physical_assets(
        self,
        db_name: str,
        user_id: int,
        company_id: int,
        *,
        status: str | None = None,
        category_id: int | None = None,
        location_id: int | None = None,
        offset: int = 0,
        limit: int = 50,
    ) -> dict[str, Any]:
        domain: list[Any] = [("company", "=", company_id)]
        if status:
            domain.append(("status", "=", status))
        if category_id is not None:
            domain.append(("category", "=", category_id))
        if location_id is not None:
            domain.append(("location", "=", location_id))
        safe_limit = max(1, min(limit, 100))
        safe_offset = max(0, offset)
        with self._tx(
            db_name, user_id, company_id=company_id, readonly=True, check_access=True
        ) as (_, pool):
            Asset = pool.get("inqilab.asset")
            total = Asset.search_count(domain)
            records = Asset.search(
                domain,
                offset=safe_offset,
                limit=safe_limit,
                order=[("id", "DESC")],
            )
            return {
                "items": [self._serialize_asset(r) for r in records],
                "total": total,
                "offset": safe_offset,
                "limit": safe_limit,
            }

    def get_physical_asset(
        self,
        db_name: str,
        user_id: int,
        company_id: int,
        asset_id: int,
    ) -> dict[str, Any]:
        with self._tx(
            db_name, user_id, company_id=company_id, readonly=True, check_access=True
        ) as (_, pool):
            Asset = pool.get("inqilab.asset")
            found = Asset.search([("id", "=", asset_id), ("company", "=", company_id)])
            if not found:
                raise BffNotFoundError("Physical asset not found in active company")
            return self._serialize_asset(found[0])

    def create_physical_asset(
        self,
        db_name: str,
        user_id: int,
        company_id: int,
        *,
        name: str,
        category_id: int,
        location_id: int,
        product_id: int | None = None,
        serial_number: str | None = None,
        brand: str | None = None,
        model_name: str | None = None,
        description: str | None = None,
        purchase_reference: str | None = None,
        purchase_date: date | None = None,
    ) -> dict[str, Any]:
        with self._tx(
            db_name, user_id, company_id=company_id, readonly=False, check_access=True
        ) as (_, pool):
            Category = pool.get("inqilab.asset.category")
            Location = pool.get("stock.location")
            Product = pool.get("product.product")
            Asset = pool.get("inqilab.asset")

            cats = Category.search([("id", "=", category_id), ("company", "=", company_id)])
            if not cats:
                raise BffValidationError("Asset category not found in active company")

            locs = Location.search([("id", "=", location_id)])
            if not locs:
                raise BffNotFoundError(f"Location {location_id} not found")
            if locs[0].type not in {"warehouse", "storage"}:
                raise BffValidationError("Physical asset location must be a warehouse or storage location")

            vals: dict[str, Any] = {
                "company": company_id,
                "name": name.strip(),
                "category": cats[0].id,
                "location": locs[0].id,
            }
            if product_id is not None:
                prods = Product.search([("id", "=", product_id)])
                if not prods:
                    raise BffNotFoundError(f"Product {product_id} not found")
                if prods[0].template.type != "assets":
                    raise BffValidationError(
                        "Only fixed-asset products (template.type='assets') are allowed in physical asset registration"
                    )
                vals["product"] = prods[0].id
            if serial_number is not None:
                vals["serial_number"] = serial_number
            if brand is not None:
                vals["brand"] = brand.strip()
            if model_name is not None:
                vals["model_name"] = model_name.strip()
            if description is not None:
                vals["description"] = description.strip()
            if purchase_reference is not None:
                vals["purchase_reference"] = purchase_reference.strip()
            if purchase_date is not None:
                vals["purchase_date"] = purchase_date

            (asset,) = Asset.create([vals])
            return self._serialize_asset(asset)

    def transition_physical_asset(
        self,
        db_name: str,
        user_id: int,
        company_id: int,
        *,
        asset_id: int,
        action: str,
    ) -> dict[str, Any]:
        transitions: dict[str, tuple[frozenset[str], str]] = {
            "activate": (frozenset({"registered"}), "active"),
            "retire": (frozenset({"registered", "active"}), "retired"),
            "dispose": (frozenset({"registered", "retired"}), "disposed"),
        }
        if action not in transitions:
            raise BffValidationError(f"Unsupported asset transition: {action}")
        allowed_sources, expected_target = transitions[action]

        with self._tx(
            db_name, user_id, company_id=company_id, readonly=False, check_access=True
        ) as (tx, pool):
            Asset = pool.get("inqilab.asset")
            found = Asset.search([("id", "=", asset_id), ("company", "=", company_id)])
            if not found:
                raise BffNotFoundError("Physical asset not found in active company")
            asset = found[0]
            tx.database.lock_records(tx.connection, Asset._table, [asset.id])
            asset = Asset(asset.id)
            if asset.status not in allowed_sources:
                raise BffValidationError(
                    f"Cannot {action} asset in status '{asset.status}'"
                )
            with tx.set_context(_allow_status_transition=True):
                getattr(Asset, action)([asset])
            asset = Asset(asset.id)
            if asset.status != expected_target:
                raise BffValidationError(
                    f"Asset transition '{action}' did not reach '{expected_target}'"
                )
            return self._serialize_asset(asset)

    def transition_stock_shipment(
        self,
        db_name: str,
        user_id: int,
        company_id: int,
        *,
        kind: str,
        shipment_id: int,
        action: str,
    ) -> dict[str, Any]:
        allowed_actions: dict[str, tuple[str, frozenset[str]]] = {
            "in": ("stock.shipment.in", frozenset({"receive", "do", "cancel"})),
            "out": ("stock.shipment.out", frozenset({"wait", "assign_try", "pick", "pack", "ship", "do", "cancel"})),
            "internal": ("stock.shipment.internal", frozenset({"wait", "assign_try", "ship", "do", "cancel"})),
        }
        if kind not in allowed_actions:
            raise BffValidationError(f"Unsupported shipment kind: {kind}")
        model_name, valid_actions = allowed_actions[kind]
        if action not in valid_actions:
            raise BffValidationError(f"Unsupported shipment action '{action}' for kind '{kind}'")

        with self._tx(
            db_name, user_id, company_id=company_id, readonly=False, check_access=True
        ) as (_, pool):
            Model = pool.get(model_name)
            found = Model.search([("id", "=", shipment_id), ("company", "=", company_id)])
            if not found:
                raise BffNotFoundError("Shipment not found in active company")
            shipment = found[0]
            getattr(Model, action)([shipment])
            return {
                "id": shipment.id,
                "kind": kind,
                "number": shipment.number,
                "state": shipment.state,
            }

    # ------------------------------------------------------------------
    # Phase 3B-2 Reorder Rules, Adjustment Approval & Inventory Audit
    # ------------------------------------------------------------------
    def _calc_on_hand_for_key(self, pool: Any, company_id: int, product_id: int, location_id: int) -> float:
        Move = pool.get("stock.move")
        moves = Move.search(
            [
                ("company", "=", company_id),
                ("state", "=", "done"),
                ("product", "=", product_id),
            ]
        )
        qty = 0.0
        for mv in moves:
            m_qty = float(mv.quantity or 0.0)
            if mv.from_location and mv.from_location.id == location_id:
                qty -= m_qty
            if mv.to_location and mv.to_location.id == location_id:
                qty += m_qty
        return round(qty, 4)

    @staticmethod
    def _serialize_reorder_rule(rec: Any, current_on_hand: float) -> dict[str, Any]:
        is_low = bool(rec.active and current_on_hand <= float(rec.min_qty))
        reorder_req = bool(rec.active and current_on_hand <= float(rec.reorder_qty))
        target = float(rec.target_qty or rec.reorder_qty or 0.0)
        suggested = round(max(0.0, target - current_on_hand), 4) if reorder_req else 0.0
        return {
            "id": rec.id,
            "company_id": rec.company.id,
            "product": {
                "id": rec.product.id,
                "code": rec.product.code,
                "name": rec.product.rec_name,
            },
            "location": {
                "id": rec.location.id,
                "name": rec.location.rec_name,
                "type": rec.location.type,
            },
            "min_qty": float(rec.min_qty),
            "reorder_qty": float(rec.reorder_qty),
            "target_qty": float(rec.target_qty),
            "on_hand": round(current_on_hand, 4),
            "is_low_stock": is_low,
            "reorder_required": reorder_req,
            "suggested_reorder_qty": suggested,
            "active": bool(rec.active),
        }

    def list_reorder_rules(
        self,
        db_name: str,
        user_id: int,
        company_id: int,
        *,
        active_only: bool = False,
        location_id: int | None = None,
        offset: int = 0,
        limit: int = 50,
    ) -> dict[str, Any]:
        safe_limit = max(1, min(limit, 100))
        safe_offset = max(0, offset)
        domain: list[Any] = [("company", "=", company_id)]
        if active_only:
            domain.append(("active", "=", True))
        if location_id is not None:
            domain.append(("location", "=", location_id))
        with self._tx(
            db_name, user_id, company_id=company_id, readonly=True, check_access=True
        ) as (_, pool):
            Rule = pool.get("inqilab.stock.reorder_rule")
            total = Rule.search_count(domain)
            recs = Rule.search(domain, offset=safe_offset, limit=safe_limit, order=[("id", "DESC")])
            items = [
                self._serialize_reorder_rule(
                    r,
                    self._calc_on_hand_for_key(pool, company_id, r.product.id, r.location.id),
                )
                for r in recs
            ]
            return {"items": items, "total": total, "offset": safe_offset, "limit": safe_limit}

    def create_reorder_rule(
        self,
        db_name: str,
        user_id: int,
        company_id: int,
        *,
        actor_subject: str,
        product_id: int,
        location_id: int,
        min_qty: float,
        reorder_qty: float,
        target_qty: float,
    ) -> dict[str, Any]:
        if min_qty < 0 or reorder_qty < 0 or target_qty < 0:
            raise BffValidationError("Reorder quantities cannot be negative.")
        if reorder_qty < min_qty:
            raise BffValidationError("Reorder threshold cannot be less than minimum quantity.")
        if target_qty > 0 and target_qty < reorder_qty:
            raise BffValidationError("Target quantity cannot be less than reorder threshold.")
        with self._tx(
            db_name, user_id, company_id=company_id, readonly=False, check_access=True
        ) as (tx, pool):
            Rule = pool.get("inqilab.stock.reorder_rule")
            Location = pool.get("stock.location")
            self._ensure_consumable_product(pool, product_id)
            locs = Location.search([("id", "=", location_id)])
            if not locs:
                raise BffNotFoundError(f"Location {location_id} not found")
            if locs[0].type not in {"warehouse", "storage"}:
                raise BffValidationError("Reorder rule location must be warehouse or storage.")
            with tx.set_context(_audit_actor_subject=actor_subject):
                (rec,) = Rule.create(
                    [
                        {
                            "company": company_id,
                            "product": product_id,
                            "location": location_id,
                            "min_qty": float(min_qty),
                            "reorder_qty": float(reorder_qty),
                            "target_qty": float(target_qty),
                            "active": True,
                        }
                    ]
                )
            on_hand = self._calc_on_hand_for_key(pool, company_id, product_id, location_id)
            return self._serialize_reorder_rule(rec, on_hand)

    def update_reorder_rule(
        self,
        db_name: str,
        user_id: int,
        company_id: int,
        rule_id: int,
        *,
        actor_subject: str,
        min_qty: float | None = None,
        reorder_qty: float | None = None,
        target_qty: float | None = None,
        active: bool | None = None,
    ) -> dict[str, Any]:
        with self._tx(
            db_name, user_id, company_id=company_id, readonly=False, check_access=True
        ) as (tx, pool):
            Rule = pool.get("inqilab.stock.reorder_rule")
            found = Rule.search([("id", "=", rule_id), ("company", "=", company_id)])
            if not found:
                raise BffNotFoundError("Reorder rule not found in active company")
            rec = found[0]
            new_min = float(rec.min_qty if min_qty is None else min_qty)
            new_reorder = float(rec.reorder_qty if reorder_qty is None else reorder_qty)
            new_target = float(rec.target_qty if target_qty is None else target_qty)
            if new_min < 0 or new_reorder < 0 or new_target < 0:
                raise BffValidationError("Reorder quantities cannot be negative.")
            if new_reorder < new_min:
                raise BffValidationError("Reorder threshold cannot be less than minimum quantity.")
            if new_target > 0 and new_target < new_reorder:
                raise BffValidationError("Target quantity cannot be less than reorder threshold.")
            vals: dict[str, Any] = {}
            if min_qty is not None:
                vals["min_qty"] = new_min
            if reorder_qty is not None:
                vals["reorder_qty"] = new_reorder
            if target_qty is not None:
                vals["target_qty"] = new_target
            if active is not None:
                vals["active"] = bool(active)
            if vals:
                with tx.set_context(_audit_actor_subject=actor_subject):
                    Rule.write([rec], vals)
            updated = Rule(rec.id)
            on_hand = self._calc_on_hand_for_key(pool, company_id, updated.product.id, updated.location.id)
            return self._serialize_reorder_rule(updated, on_hand)

    def get_low_stock_alerts(
        self,
        db_name: str,
        user_id: int,
        company_id: int,
        *,
        location_id: int | None = None,
    ) -> dict[str, Any]:
        res = self.list_reorder_rules(
            db_name,
            user_id,
            company_id,
            active_only=True,
            location_id=location_id,
            offset=0,
            limit=100,
        )
        alerts = [r for r in res["items"] if r["is_low_stock"] or r["reorder_required"]]
        return {
            "items": alerts,
            "total": len(alerts),
            "low_stock_count": sum(1 for a in alerts if a["is_low_stock"]),
            "reorder_required_count": sum(1 for a in alerts if a["reorder_required"]),
        }

    @staticmethod
    def _serialize_adjustment_request(rec: Any) -> dict[str, Any]:
        return {
            "id": rec.id,
            "company_id": rec.company.id,
            "location": {"id": rec.location.id, "name": rec.location.rec_name},
            "product": {"id": rec.product.id, "code": rec.product.code, "name": rec.product.rec_name},
            "adjustment_qty": float(rec.adjustment_qty),
            "expected_on_hand": float(rec.expected_on_hand or 0.0),
            "resulting_qty": float(rec.resulting_qty or 0.0),
            "reason_code": rec.reason_code,
            "notes": rec.notes,
            "rejection_reason": rec.rejection_reason,
            "cancellation_reason": rec.cancellation_reason,
            "requested_by": rec.requested_by,
            "approved_by": rec.approved_by,
            "requested_at": rec.requested_at.isoformat() if rec.requested_at else None,
            "decided_at": rec.decided_at.isoformat() if rec.decided_at else None,
            "state": rec.state,
        }

    def list_adjustment_requests(
        self,
        db_name: str,
        user_id: int,
        company_id: int,
        *,
        state: str | None = None,
        offset: int = 0,
        limit: int = 50,
    ) -> dict[str, Any]:
        safe_limit = max(1, min(limit, 100))
        safe_offset = max(0, offset)
        domain: list[Any] = [("company", "=", company_id)]
        if state:
            domain.append(("state", "=", state))
        with self._tx(
            db_name, user_id, company_id=company_id, readonly=True, check_access=True
        ) as (_, pool):
            Req = pool.get("inqilab.stock.adjustment_request")
            total = Req.search_count(domain)
            recs = Req.search(domain, offset=safe_offset, limit=safe_limit, order=[("id", "DESC")])
            return {
                "items": [self._serialize_adjustment_request(r) for r in recs],
                "total": total,
                "offset": safe_offset,
                "limit": safe_limit,
            }

    def create_adjustment_request(
        self,
        db_name: str,
        user_id: int,
        company_id: int,
        *,
        actor_subject: str,
        location_id: int,
        product_id: int,
        adjustment_qty: float,
        reason_code: str,
        notes: str | None = None,
    ) -> dict[str, Any]:
        if abs(float(adjustment_qty)) < 1e-9:
            raise BffValidationError("Adjustment quantity delta must be non-zero.")
        with self._tx(
            db_name, user_id, company_id=company_id, readonly=False, check_access=True
        ) as (tx, pool):
            Req = pool.get("inqilab.stock.adjustment_request")
            Location = pool.get("stock.location")
            self._ensure_consumable_product(pool, product_id)
            if not Location.search([("id", "=", location_id), ("type", "in", ["warehouse", "storage"])]):
                raise BffNotFoundError(f"Warehouse/storage location {location_id} not found")
            on_hand = self._calc_on_hand_for_key(pool, company_id, product_id, location_id)
            resulting = round(on_hand + float(adjustment_qty), 4)
            if resulting < 0:
                raise BffValidationError(
                    f"Adjustment would result in negative stock ({resulting}). Current on-hand is {on_hand}."
                )
            with tx.set_context(_audit_actor_subject=actor_subject):
                (rec,) = Req.create(
                    [
                        {
                            "company": company_id,
                            "location": location_id,
                            "product": product_id,
                            "adjustment_qty": float(adjustment_qty),
                            "expected_on_hand": on_hand,
                            "resulting_qty": resulting,
                            "reason_code": reason_code,
                            "notes": notes.strip() if notes else None,
                            "requested_by": actor_subject,
                            "requested_at": datetime.now(timezone.utc).replace(tzinfo=None),
                        }
                    ]
                )
            return self._serialize_adjustment_request(rec)

    def approve_adjustment_request(
        self,
        db_name: str,
        user_id: int,
        company_id: int,
        request_id: int,
        *,
        actor_subject: str,
        enforce_maker_checker: bool = True,
    ) -> dict[str, Any]:
        with self._tx(
            db_name, user_id, company_id=company_id, readonly=False, check_access=True
        ) as (tx, pool):
            Req = pool.get("inqilab.stock.adjustment_request")
            Inventory = pool.get("stock.inventory")
            found = Req.search([("id", "=", request_id), ("company", "=", company_id)])
            if not found:
                raise BffNotFoundError("Adjustment request not found in active company")
            rec = found[0]
            tx.database.lock_records(tx.connection, Req._table, [rec.id])
            rec = Req(rec.id)
            if rec.state != "pending":
                raise BffValidationError(f"Cannot approve request in state '{rec.state}'.")
            if enforce_maker_checker and rec.requested_by == actor_subject:
                raise BffValidationError(
                    "Requester cannot self-approve their own stock adjustment request."
                )
            current = self._calc_on_hand_for_key(pool, company_id, rec.product.id, rec.location.id)
            target = round(current + float(rec.adjustment_qty), 4)
            if target < 0:
                raise BffValidationError(
                    f"Approval blocked: resulting stock would be negative ({target}). Current on-hand is {current}."
                )
            (inv,) = Inventory.create(
                [
                    {
                        "company": company_id,
                        "location": rec.location.id,
                        "lines": [("create", [{"product": rec.product.id, "quantity": target}])],
                    }
                ]
            )
            Inventory.confirm([inv])
            now = datetime.now(timezone.utc).replace(tzinfo=None)
            with tx.set_context(_allow_adjustment_state=True, _audit_actor_subject=actor_subject):
                Req.write(
                    [rec],
                    {
                        "expected_on_hand": current,
                        "resulting_qty": target,
                        "approved_by": actor_subject,
                        "decided_at": now,
                    },
                )
                Req.approve([Req(rec.id)])
            return self._serialize_adjustment_request(Req(rec.id))

    def reject_adjustment_request(
        self,
        db_name: str,
        user_id: int,
        company_id: int,
        request_id: int,
        *,
        actor_subject: str,
        reason: str | None = None,
    ) -> dict[str, Any]:
        with self._tx(
            db_name, user_id, company_id=company_id, readonly=False, check_access=True
        ) as (tx, pool):
            Req = pool.get("inqilab.stock.adjustment_request")
            found = Req.search([("id", "=", request_id), ("company", "=", company_id)])
            if not found:
                raise BffNotFoundError("Adjustment request not found in active company")
            rec = found[0]
            if rec.state != "pending":
                raise BffValidationError(f"Cannot reject request in state '{rec.state}'.")
            now = datetime.now(timezone.utc).replace(tzinfo=None)
            with tx.set_context(_allow_adjustment_state=True, _audit_actor_subject=actor_subject):
                Req.write(
                    [rec],
                    {
                        "approved_by": actor_subject,
                        "rejection_reason": reason.strip() if reason else None,
                        "decided_at": now,
                    },
                )
                Req.reject([Req(rec.id)])
            return self._serialize_adjustment_request(Req(rec.id))

    def cancel_adjustment_request(
        self,
        db_name: str,
        user_id: int,
        company_id: int,
        request_id: int,
        *,
        actor_subject: str,
        reason: str | None = None,
    ) -> dict[str, Any]:
        with self._tx(
            db_name, user_id, company_id=company_id, readonly=False, check_access=True
        ) as (tx, pool):
            Req = pool.get("inqilab.stock.adjustment_request")
            found = Req.search([("id", "=", request_id), ("company", "=", company_id)])
            if not found:
                raise BffNotFoundError("Adjustment request not found in active company")
            rec = found[0]
            if rec.state != "pending":
                raise BffValidationError(f"Cannot cancel request in state '{rec.state}'.")
            now = datetime.now(timezone.utc).replace(tzinfo=None)
            with tx.set_context(_allow_adjustment_state=True, _audit_actor_subject=actor_subject):
                Req.write(
                    [rec],
                    {
                        "cancellation_reason": reason.strip() if reason else None,
                        "decided_at": now,
                    },
                )
                Req.cancel([Req(rec.id)])
            return self._serialize_adjustment_request(Req(rec.id))

    def list_inventory_audit_events(
        self,
        db_name: str,
        user_id: int,
        company_id: int,
        *,
        entity_type: str | None = None,
        event_type: str | None = None,
        offset: int = 0,
        limit: int = 50,
    ) -> dict[str, Any]:
        safe_limit = max(1, min(limit, 200))
        safe_offset = max(0, offset)
        domain: list[Any] = [("company", "=", company_id)]
        if entity_type:
            domain.append(("entity_type", "=", entity_type))
        if event_type:
            domain.append(("event_type", "=", event_type))
        with self._tx(
            db_name, user_id, company_id=company_id, readonly=True, check_access=True
        ) as (_, pool):
            Audit = pool.get("inqilab.inventory.audit")
            total = Audit.search_count(domain)
            recs = Audit.search(
                domain,
                offset=safe_offset,
                limit=safe_limit,
                order=[("occurred_at", "DESC"), ("id", "DESC")],
            )
            return {
                "items": [
                    {
                        "id": ev.id,
                        "company_id": ev.company.id,
                        "entity_type": ev.entity_type,
                        "entity_id": ev.entity_id,
                        "event_type": ev.event_type,
                        "actor": ev.actor_subject,
                        "detail": ev.detail,
                        "occurred_at": ev.occurred_at.isoformat() if ev.occurred_at else None,
                    }
                    for ev in recs
                ],
                "total": total,
                "offset": safe_offset,
                "limit": safe_limit,
            }

    # ------------------------------------------------------------------
    # Phase 3C-1 Non-GL Supplier Management (reuses party.party)
    # ------------------------------------------------------------------
    @staticmethod
    def _serialize_supplier(rec: Any) -> dict[str, Any]:
        return {
            "id": rec.id,
            "company_id": rec.company.id,
            "party_id": rec.party.id,
            "supplier_code": rec.supplier_code,
            "name": rec.name,
            "contact_person": rec.contact_person,
            "phone": rec.phone,
            "email": rec.email,
            "address": rec.address,
            "notes": rec.notes,
            "active": bool(rec.active),
        }

    def list_suppliers(
        self,
        db_name: str,
        user_id: int,
        company_id: int,
        *,
        search: str | None = None,
        active: bool | None = None,
        offset: int = 0,
        limit: int = 50,
    ) -> dict[str, Any]:
        safe_limit = max(1, min(limit, 100))
        safe_offset = max(0, offset)
        domain: list[Any] = [("company", "=", company_id)]
        if active is not None:
            domain.append(("active", "=", bool(active)))
        if search and search.strip():
            term = f"%{search.strip()}%"
            domain.append(
                ["OR", ("name", "ilike", term), ("supplier_code", "ilike", term), ("email", "ilike", term)]
            )
        with self._tx(
            db_name, user_id, company_id=company_id, readonly=True, check_access=True
        ) as (_, pool):
            Supplier = pool.get("inqilab.supplier")
            total = Supplier.search_count(domain)
            recs = Supplier.search(
                domain,
                offset=safe_offset,
                limit=safe_limit,
                order=[("supplier_code", "ASC")],
            )
            return {
                "items": [self._serialize_supplier(r) for r in recs],
                "total": total,
                "offset": safe_offset,
                "limit": safe_limit,
            }

    def get_supplier(
        self,
        db_name: str,
        user_id: int,
        company_id: int,
        supplier_id: int,
    ) -> dict[str, Any]:
        with self._tx(
            db_name, user_id, company_id=company_id, readonly=True, check_access=True
        ) as (_, pool):
            Supplier = pool.get("inqilab.supplier")
            Audit = pool.get("inqilab.inventory.audit")
            found = Supplier.search([("id", "=", supplier_id), ("company", "=", company_id)])
            if not found:
                raise BffNotFoundError("Supplier not found in active company")
            data = self._serialize_supplier(found[0])
            events = Audit.search(
                [
                    ("company", "=", company_id),
                    ("entity_type", "=", "supplier"),
                    ("entity_id", "=", supplier_id),
                ],
                offset=0,
                limit=50,
                order=[("occurred_at", "DESC"), ("id", "DESC")],
            )
            data["audit_events"] = [
                {
                    "id": ev.id,
                    "event_type": ev.event_type,
                    "actor": ev.actor_subject,
                    "detail": ev.detail,
                    "occurred_at": ev.occurred_at.isoformat() if ev.occurred_at else None,
                }
                for ev in events
            ]
            return data

    def create_supplier(
        self,
        db_name: str,
        user_id: int,
        company_id: int,
        *,
        actor_subject: str,
        supplier_code: str,
        name: str,
        party_id: int | None = None,
        contact_person: str | None = None,
        phone: str | None = None,
        email: str | None = None,
        address: str | None = None,
        notes: str | None = None,
    ) -> dict[str, Any]:
        norm_code = (supplier_code or "").strip().upper()
        clean_name = (name or "").strip()
        if not norm_code:
            raise BffValidationError("Supplier code is required.")
        if not clean_name:
            raise BffValidationError("Supplier name is required.")
        if email and not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", email.strip()):
            raise BffValidationError("Invalid supplier email address.")
        with self._tx(
            db_name, user_id, company_id=company_id, readonly=False, check_access=True
        ) as (tx, pool):
            Supplier = pool.get("inqilab.supplier")
            Party = pool.get("party.party")
            if Supplier.search([("company", "=", company_id), ("supplier_code", "=", norm_code)]):
                raise BffValidationError(f"Supplier code '{norm_code}' already exists in active company.")
            if party_id is not None:
                parties = Party.search([("id", "=", party_id)])
                if not parties:
                    raise BffNotFoundError(f"Party {party_id} not found")
                party = parties[0]
                if Supplier.search([("company", "=", company_id), ("party", "=", party.id)]):
                    raise BffValidationError("This party is already registered as a supplier in active company.")
            else:
                (party,) = Party.create([{"name": clean_name}])
            with tx.set_context(_audit_actor_subject=actor_subject):
                (rec,) = Supplier.create(
                    [
                        {
                            "company": company_id,
                            "party": party.id,
                            "supplier_code": norm_code,
                            "name": clean_name,
                            "contact_person": contact_person.strip() if contact_person else None,
                            "phone": phone.strip() if phone else None,
                            "email": email.strip() if email else None,
                            "address": address.strip() if address else None,
                            "notes": notes.strip() if notes else None,
                            "active": True,
                        }
                    ]
                )
            return self._serialize_supplier(rec)

    def update_supplier(
        self,
        db_name: str,
        user_id: int,
        company_id: int,
        supplier_id: int,
        *,
        actor_subject: str,
        name: str | None = None,
        contact_person: str | None = None,
        phone: str | None = None,
        email: str | None = None,
        address: str | None = None,
        notes: str | None = None,
        active: bool | None = None,
    ) -> dict[str, Any]:
        if email and not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", email.strip()):
            raise BffValidationError("Invalid supplier email address.")
        with self._tx(
            db_name, user_id, company_id=company_id, readonly=False, check_access=True
        ) as (tx, pool):
            Supplier = pool.get("inqilab.supplier")
            found = Supplier.search([("id", "=", supplier_id), ("company", "=", company_id)])
            if not found:
                raise BffNotFoundError("Supplier not found in active company")
            rec = found[0]
            vals: dict[str, Any] = {}
            if name is not None:
                clean = name.strip()
                if not clean:
                    raise BffValidationError("Supplier name cannot be empty.")
                vals["name"] = clean
            if contact_person is not None:
                vals["contact_person"] = contact_person.strip() or None
            if phone is not None:
                vals["phone"] = phone.strip() or None
            if email is not None:
                vals["email"] = email.strip() or None
            if address is not None:
                vals["address"] = address.strip() or None
            if notes is not None:
                vals["notes"] = notes.strip() or None
            if active is not None:
                vals["active"] = bool(active)
            if vals:
                with tx.set_context(_audit_actor_subject=actor_subject):
                    Supplier.write([rec], vals)
            return self._serialize_supplier(Supplier(rec.id))

    # ------------------------------------------------------------------
    # Phase 3C-2 Non-GL Procurement Workflows (MOD-04)
    # ------------------------------------------------------------------
    @staticmethod
    def _serialize_requisition(rec: Any) -> dict[str, Any]:
        return {
            "id": rec.id,
            "company_id": rec.company.id,
            "req_number": rec.req_number,
            "warehouse": {"id": rec.warehouse.id, "name": rec.warehouse.rec_name},
            "notes": rec.notes,
            "rejection_reason": rec.rejection_reason,
            "requested_by": rec.requested_by,
            "approved_by": rec.approved_by,
            "state": rec.state,
            "lines": [
                {
                    "id": ln.id,
                    "product_id": ln.product.id,
                    "product_name": ln.product.rec_name,
                    "requested_qty": float(ln.requested_qty),
                    "notes": ln.notes,
                }
                for ln in (rec.lines or [])
            ],
        }

    def list_requisitions(
        self, db_name: str, user_id: int, company_id: int, *, state: str | None = None, offset: int = 0, limit: int = 50
    ) -> dict[str, Any]:
        domain: list[Any] = [("company", "=", company_id)]
        if state:
            domain.append(("state", "=", state))
        with self._tx(db_name, user_id, company_id=company_id, readonly=True, check_access=True) as (_, pool):
            Req = pool.get("inqilab.purchase.requisition")
            total = Req.search_count(domain)
            recs = Req.search(domain, offset=max(0, offset), limit=max(1, min(limit, 100)), order=[("id", "DESC")])
            return {"items": [self._serialize_requisition(r) for r in recs], "total": total, "offset": offset, "limit": limit}

    def get_requisition(self, db_name: str, user_id: int, company_id: int, req_id: int) -> dict[str, Any]:
        with self._tx(db_name, user_id, company_id=company_id, readonly=True, check_access=True) as (_, pool):
            Req = pool.get("inqilab.purchase.requisition")
            found = Req.search([("id", "=", req_id), ("company", "=", company_id)])
            if not found:
                raise BffNotFoundError("Purchase requisition not found in active company")
            return self._serialize_requisition(found[0])

    def create_requisition(
        self,
        db_name: str,
        user_id: int,
        company_id: int,
        *,
        actor_subject: str,
        req_number: str,
        warehouse_id: int,
        lines: list[dict[str, Any]],
        notes: str | None = None,
    ) -> dict[str, Any]:
        num = (req_number or "").strip().upper()
        if not num or not lines:
            raise BffValidationError("Requisition number and at least one line are required.")
        with self._tx(db_name, user_id, company_id=company_id, readonly=False, check_access=True) as (tx, pool):
            Req = pool.get("inqilab.purchase.requisition")
            Location = pool.get("stock.location")
            if Req.search([("company", "=", company_id), ("req_number", "=", num)]):
                raise BffValidationError(f"Requisition number '{num}' already exists.")
            if not Location.search([("id", "=", warehouse_id), ("type", "=", "warehouse")]):
                raise BffNotFoundError(f"Warehouse {warehouse_id} not found")
            line_vals = []
            for ln in lines:
                self._ensure_consumable_product(pool, int(ln["product_id"]))
                line_vals.append(
                    {
                        "product": int(ln["product_id"]),
                        "requested_qty": float(ln["quantity"]),
                        "notes": ln.get("notes"),
                    }
                )
            with tx.set_context(_audit_actor_subject=actor_subject):
                (rec,) = Req.create(
                    [
                        {
                            "company": company_id,
                            "req_number": num,
                            "warehouse": warehouse_id,
                            "notes": notes.strip() if notes else None,
                            "requested_by": actor_subject,
                            "lines": [("create", line_vals)],
                        }
                    ]
                )
            return self._serialize_requisition(rec)

    def transition_requisition(
        self,
        db_name: str,
        user_id: int,
        company_id: int,
        *,
        req_id: int,
        action: str,
        actor_subject: str,
        reason: str | None = None,
    ) -> dict[str, Any]:
        if action not in {"submit", "approve", "reject", "cancel"}:
            raise BffValidationError(f"Unsupported requisition action: {action}")
        with self._tx(db_name, user_id, company_id=company_id, readonly=False, check_access=True) as (tx, pool):
            Req = pool.get("inqilab.purchase.requisition")
            found = Req.search([("id", "=", req_id), ("company", "=", company_id)])
            if not found:
                raise BffNotFoundError("Purchase requisition not found in active company")
            rec = found[0]
            if action == "approve" and rec.requested_by == actor_subject:
                raise BffValidationError("Requester cannot self-approve their own requisition.")
            with tx.set_context(_audit_actor_subject=actor_subject):
                if action == "approve":
                    Req.write([rec], {"approved_by": actor_subject})
                elif action == "reject":
                    Req.write([rec], {"approved_by": actor_subject, "rejection_reason": reason})
                getattr(Req, action)([Req(rec.id)])
            return self._serialize_requisition(Req(rec.id))

    @staticmethod
    def _serialize_po(rec: Any) -> dict[str, Any]:
        return {
            "id": rec.id,
            "company_id": rec.company.id,
            "po_number": rec.po_number,
            "requisition_id": rec.requisition.id if rec.requisition else None,
            "supplier": {"id": rec.supplier.id, "code": rec.supplier.supplier_code, "name": rec.supplier.name},
            "warehouse": {"id": rec.warehouse.id, "name": rec.warehouse.rec_name},
            "notes": rec.notes,
            "requested_by": rec.requested_by,
            "approved_by": rec.approved_by,
            "state": rec.state,
            "lines": [
                {
                    "id": ln.id,
                    "product_id": ln.product.id,
                    "product_name": ln.product.rec_name,
                    "ordered_qty": float(ln.ordered_qty),
                    "received_qty": float(ln.received_qty or 0.0),
                    "remaining_qty": round(float(ln.ordered_qty) - float(ln.received_qty or 0.0), 4),
                }
                for ln in (rec.lines or [])
            ],
        }

    def list_procurement_pos(
        self, db_name: str, user_id: int, company_id: int, *, state: str | None = None, offset: int = 0, limit: int = 50
    ) -> dict[str, Any]:
        domain: list[Any] = [("company", "=", company_id)]
        if state:
            domain.append(("state", "=", state))
        with self._tx(db_name, user_id, company_id=company_id, readonly=True, check_access=True) as (_, pool):
            PO = pool.get("inqilab.purchase.order")
            total = PO.search_count(domain)
            recs = PO.search(domain, offset=max(0, offset), limit=max(1, min(limit, 100)), order=[("id", "DESC")])
            return {"items": [self._serialize_po(r) for r in recs], "total": total, "offset": offset, "limit": limit}

    def get_procurement_po(self, db_name: str, user_id: int, company_id: int, po_id: int) -> dict[str, Any]:
        with self._tx(db_name, user_id, company_id=company_id, readonly=True, check_access=True) as (_, pool):
            PO = pool.get("inqilab.purchase.order")
            found = PO.search([("id", "=", po_id), ("company", "=", company_id)])
            if not found:
                raise BffNotFoundError("Purchase order not found in active company")
            return self._serialize_po(found[0])

    def create_procurement_po(
        self,
        db_name: str,
        user_id: int,
        company_id: int,
        *,
        actor_subject: str,
        po_number: str,
        supplier_id: int,
        warehouse_id: int,
        requisition_id: int | None = None,
        lines: list[dict[str, Any]],
        notes: str | None = None,
    ) -> dict[str, Any]:
        num = (po_number or "").strip().upper()
        if not num or not lines:
            raise BffValidationError("PO number and at least one line are required.")
        with self._tx(db_name, user_id, company_id=company_id, readonly=False, check_access=True) as (tx, pool):
            PO = pool.get("inqilab.purchase.order")
            Req = pool.get("inqilab.purchase.requisition")
            Supplier = pool.get("inqilab.supplier")
            Location = pool.get("stock.location")
            if PO.search([("company", "=", company_id), ("po_number", "=", num)]):
                raise BffValidationError(f"PO number '{num}' already exists.")
            sups = Supplier.search([("id", "=", supplier_id), ("company", "=", company_id), ("active", "=", True)])
            if not sups:
                raise BffNotFoundError(f"Active supplier {supplier_id} not found in active company")
            if not Location.search([("id", "=", warehouse_id), ("type", "=", "warehouse")]):
                raise BffNotFoundError(f"Warehouse {warehouse_id} not found")
            if requisition_id is not None:
                reqs = Req.search([("id", "=", requisition_id), ("company", "=", company_id)])
                if not reqs or reqs[0].state != "approved":
                    raise BffValidationError("Referenced requisition must exist and be approved.")
            line_vals = []
            for ln in lines:
                self._ensure_consumable_product(pool, int(ln["product_id"]))
                line_vals.append({"product": int(ln["product_id"]), "ordered_qty": float(ln["quantity"]), "received_qty": 0.0})
            with tx.set_context(_audit_actor_subject=actor_subject):
                (rec,) = PO.create(
                    [
                        {
                            "company": company_id,
                            "po_number": num,
                            "requisition": requisition_id,
                            "supplier": supplier_id,
                            "warehouse": warehouse_id,
                            "notes": notes.strip() if notes else None,
                            "requested_by": actor_subject,
                            "lines": [("create", line_vals)],
                        }
                    ]
                )
            return self._serialize_po(rec)

    def transition_procurement_po(
        self,
        db_name: str,
        user_id: int,
        company_id: int,
        *,
        po_id: int,
        action: str,
        actor_subject: str,
        reason: str | None = None,
    ) -> dict[str, Any]:
        if action not in {"submit", "approve", "cancel"}:
            raise BffValidationError(f"Unsupported PO action: {action}")
        with self._tx(db_name, user_id, company_id=company_id, readonly=False, check_access=True) as (tx, pool):
            PO = pool.get("inqilab.purchase.order")
            found = PO.search([("id", "=", po_id), ("company", "=", company_id)])
            if not found:
                raise BffNotFoundError("Purchase order not found in active company")
            rec = found[0]
            if action == "approve" and rec.requested_by == actor_subject:
                raise BffValidationError("Requester cannot self-approve their own purchase order.")
            with tx.set_context(_audit_actor_subject=actor_subject):
                if action == "approve":
                    PO.write([rec], {"approved_by": actor_subject})
                getattr(PO, action)([PO(rec.id)])
            return self._serialize_po(PO(rec.id))

    @staticmethod
    def _serialize_grn(rec: Any) -> dict[str, Any]:
        return {
            "id": rec.id,
            "company_id": rec.company.id,
            "grn_number": rec.grn_number,
            "purchase_order_id": rec.purchase_order.id,
            "po_number": rec.purchase_order.po_number,
            "supplier": {"id": rec.supplier.id, "name": rec.supplier.name},
            "warehouse": {"id": rec.warehouse.id, "name": rec.warehouse.rec_name},
            "state": rec.state,
            "posted_by": rec.posted_by,
            "lines": [
                {
                    "id": ln.id,
                    "po_line_id": ln.po_line.id,
                    "product_id": ln.product.id,
                    "product_name": ln.product.rec_name,
                    "received_qty": float(ln.received_qty),
                    "rejected_qty": float(ln.rejected_qty or 0.0),
                    "returned_qty": float(ln.returned_qty or 0.0),
                    "returnable_qty": round(float(ln.received_qty) - float(ln.returned_qty or 0.0), 4),
                }
                for ln in (rec.lines or [])
            ],
        }

    def list_grns(
        self, db_name: str, user_id: int, company_id: int, *, state: str | None = None, offset: int = 0, limit: int = 50
    ) -> dict[str, Any]:
        domain: list[Any] = [("company", "=", company_id)]
        if state:
            domain.append(("state", "=", state))
        with self._tx(db_name, user_id, company_id=company_id, readonly=True, check_access=True) as (_, pool):
            GRN = pool.get("inqilab.goods.received_note")
            total = GRN.search_count(domain)
            recs = GRN.search(domain, offset=max(0, offset), limit=max(1, min(limit, 100)), order=[("id", "DESC")])
            return {"items": [self._serialize_grn(r) for r in recs], "total": total, "offset": offset, "limit": limit}

    def create_grn(
        self,
        db_name: str,
        user_id: int,
        company_id: int,
        *,
        actor_subject: str,
        grn_number: str,
        purchase_order_id: int,
        lines: list[dict[str, Any]],
        notes: str | None = None,
    ) -> dict[str, Any]:
        num = (grn_number or "").strip().upper()
        with self._tx(db_name, user_id, company_id=company_id, readonly=False, check_access=True) as (tx, pool):
            GRN = pool.get("inqilab.goods.received_note")
            PO = pool.get("inqilab.purchase.order")
            POLine = pool.get("inqilab.purchase.order.line")
            if GRN.search([("company", "=", company_id), ("grn_number", "=", num)]):
                raise BffValidationError(f"GRN number '{num}' already exists.")
            pos = PO.search([("id", "=", purchase_order_id), ("company", "=", company_id)])
            if not pos:
                raise BffNotFoundError("Purchase order not found in active company")
            po = pos[0]
            if po.state not in {"approved", "partially_received"}:
                raise BffValidationError(f"Cannot create GRN for PO in state '{po.state}'.")
            line_vals = []
            for ln in lines:
                pol_found = POLine.search([("id", "=", int(ln["po_line_id"])), ("purchase_order", "=", po.id)])
                if not pol_found:
                    raise BffNotFoundError("PO line not found on purchase order")
                pol = pol_found[0]
                recv = float(ln["received_qty"])
                remaining = float(pol.ordered_qty) - float(pol.received_qty or 0.0)
                if recv > remaining + 1e-9:
                    raise BffValidationError(
                        f"Received quantity ({recv}) exceeds remaining PO quantity ({remaining})."
                    )
                line_vals.append(
                    {
                        "po_line": pol.id,
                        "product": pol.product.id,
                        "received_qty": recv,
                        "rejected_qty": float(ln.get("rejected_qty", 0.0)),
                        "returned_qty": 0.0,
                    }
                )
            with tx.set_context(_audit_actor_subject=actor_subject):
                (rec,) = GRN.create(
                    [
                        {
                            "company": company_id,
                            "grn_number": num,
                            "purchase_order": po.id,
                            "supplier": po.supplier.id,
                            "warehouse": po.warehouse.id,
                            "notes": notes.strip() if notes else None,
                            "lines": [("create", line_vals)],
                        }
                    ]
                )
            return self._serialize_grn(rec)

    def post_grn(
        self, db_name: str, user_id: int, company_id: int, *, grn_id: int, actor_subject: str
    ) -> dict[str, Any]:
        with self._tx(db_name, user_id, company_id=company_id, readonly=False, check_access=True) as (tx, pool):
            GRN = pool.get("inqilab.goods.received_note")
            PO = pool.get("inqilab.purchase.order")
            POLine = pool.get("inqilab.purchase.order.line")
            Move = pool.get("stock.move")
            Company = pool.get("company.company")
            found = GRN.search([("id", "=", grn_id), ("company", "=", company_id)])
            if not found:
                raise BffNotFoundError("GRN not found in active company")
            rec = found[0]
            tx.database.lock_records(tx.connection, GRN._table, [rec.id])
            rec = GRN(rec.id)
            if rec.state != "draft":
                raise BffValidationError(f"GRN is already '{rec.state}' and cannot be posted again.")
            company = Company(company_id)
            supplier_loc = rec.supplier.party.supplier_location
            storage_loc = rec.warehouse.storage_location
            for ln in rec.lines or []:
                pol = POLine(ln.po_line.id)
                new_recv = float(pol.received_qty or 0.0) + float(ln.received_qty)
                if new_recv > float(pol.ordered_qty) + 1e-9:
                    raise BffValidationError("Posting GRN would exceed approved PO quantity.")
                POLine.write([pol], {"received_qty": new_recv})
                if float(ln.received_qty) > 0:
                    (mv,) = Move.create(
                        [
                            {
                                "company": company_id,
                                "product": ln.product.id,
                                "unit": ln.product.default_uom.id,
                                "quantity": float(ln.received_qty),
                                "from_location": supplier_loc.id,
                                "to_location": storage_loc.id,
                                "unit_price": Decimal("0"),
                                "currency": company.currency.id,
                            }
                        ]
                    )
                    Move.do([mv])
            po = PO(rec.purchase_order.id)
            all_received = all(
                float(l.received_qty or 0.0) >= float(l.ordered_qty) - 1e-9 for l in po.lines
            )
            PO.write([po], {"state": "received" if all_received else "partially_received"})
            with tx.set_context(_audit_actor_subject=actor_subject):
                GRN.write([rec], {"posted_by": actor_subject})
                GRN.post([GRN(rec.id)])
            return self._serialize_grn(GRN(rec.id))

    @staticmethod
    def _serialize_purchase_return(rec: Any) -> dict[str, Any]:
        return {
            "id": rec.id,
            "company_id": rec.company.id,
            "return_number": rec.return_number,
            "grn_id": rec.grn.id,
            "grn_number": rec.grn.grn_number,
            "supplier": {"id": rec.supplier.id, "name": rec.supplier.name},
            "warehouse": {"id": rec.warehouse.id, "name": rec.warehouse.rec_name},
            "state": rec.state,
            "posted_by": rec.posted_by,
            "lines": [
                {
                    "id": ln.id,
                    "grn_line_id": ln.grn_line.id,
                    "product_id": ln.product.id,
                    "product_name": ln.product.rec_name,
                    "return_qty": float(ln.return_qty),
                    "reason": ln.reason,
                }
                for ln in (rec.lines or [])
            ],
        }

    def list_purchase_returns(
        self, db_name: str, user_id: int, company_id: int, *, state: str | None = None, offset: int = 0, limit: int = 50
    ) -> dict[str, Any]:
        domain: list[Any] = [("company", "=", company_id)]
        if state:
            domain.append(("state", "=", state))
        with self._tx(db_name, user_id, company_id=company_id, readonly=True, check_access=True) as (_, pool):
            Ret = pool.get("inqilab.purchase.return")
            total = Ret.search_count(domain)
            recs = Ret.search(domain, offset=max(0, offset), limit=max(1, min(limit, 100)), order=[("id", "DESC")])
            return {"items": [self._serialize_purchase_return(r) for r in recs], "total": total, "offset": offset, "limit": limit}

    def create_purchase_return(
        self,
        db_name: str,
        user_id: int,
        company_id: int,
        *,
        actor_subject: str,
        return_number: str,
        grn_id: int,
        lines: list[dict[str, Any]],
        notes: str | None = None,
    ) -> dict[str, Any]:
        num = (return_number or "").strip().upper()
        with self._tx(db_name, user_id, company_id=company_id, readonly=False, check_access=True) as (tx, pool):
            Ret = pool.get("inqilab.purchase.return")
            GRN = pool.get("inqilab.goods.received_note")
            GRNLine = pool.get("inqilab.goods.received_note.line")
            if Ret.search([("company", "=", company_id), ("return_number", "=", num)]):
                raise BffValidationError(f"Return number '{num}' already exists.")
            grns = GRN.search([("id", "=", grn_id), ("company", "=", company_id)])
            if not grns:
                raise BffNotFoundError("GRN not found in active company")
            grn = grns[0]
            if grn.state != "posted":
                raise BffValidationError("Returns can only be created against a posted GRN.")
            line_vals = []
            for ln in lines:
                gl_found = GRNLine.search([("id", "=", int(ln["grn_line_id"])), ("grn", "=", grn.id)])
                if not gl_found:
                    raise BffNotFoundError("GRN line not found")
                gl = gl_found[0]
                qty = float(ln["return_qty"])
                returnable = float(gl.received_qty) - float(gl.returned_qty or 0.0)
                if qty > returnable + 1e-9:
                    raise BffValidationError(
                        f"Return quantity ({qty}) exceeds returnable quantity ({returnable})."
                    )
                line_vals.append(
                    {
                        "grn_line": gl.id,
                        "product": gl.product.id,
                        "return_qty": qty,
                        "reason": str(ln["reason"]).strip(),
                    }
                )
            with tx.set_context(_audit_actor_subject=actor_subject):
                (rec,) = Ret.create(
                    [
                        {
                            "company": company_id,
                            "return_number": num,
                            "grn": grn.id,
                            "supplier": grn.supplier.id,
                            "warehouse": grn.warehouse.id,
                            "notes": notes.strip() if notes else None,
                            "lines": [("create", line_vals)],
                        }
                    ]
                )
            return self._serialize_purchase_return(rec)

    def post_purchase_return(
        self, db_name: str, user_id: int, company_id: int, *, return_id: int, actor_subject: str
    ) -> dict[str, Any]:
        with self._tx(db_name, user_id, company_id=company_id, readonly=False, check_access=True) as (tx, pool):
            Ret = pool.get("inqilab.purchase.return")
            GRNLine = pool.get("inqilab.goods.received_note.line")
            Move = pool.get("stock.move")
            Company = pool.get("company.company")
            found = Ret.search([("id", "=", return_id), ("company", "=", company_id)])
            if not found:
                raise BffNotFoundError("Purchase return not found in active company")
            rec = found[0]
            tx.database.lock_records(tx.connection, Ret._table, [rec.id])
            rec = Ret(rec.id)
            if rec.state != "draft":
                raise BffValidationError(f"Purchase return is already '{rec.state}'.")
            company = Company(company_id)
            supplier_loc = rec.supplier.party.supplier_location
            storage_loc = rec.warehouse.storage_location
            for ln in rec.lines or []:
                gl = GRNLine(ln.grn_line.id)
                new_ret = float(gl.returned_qty or 0.0) + float(ln.return_qty)
                if new_ret > float(gl.received_qty) + 1e-9:
                    raise BffValidationError("Posting return would exceed received GRN quantity.")
                GRNLine.write([gl], {"returned_qty": new_ret})
                (mv,) = Move.create(
                    [
                        {
                            "company": company_id,
                            "product": ln.product.id,
                            "unit": ln.product.default_uom.id,
                            "quantity": float(ln.return_qty),
                            "from_location": storage_loc.id,
                            "to_location": supplier_loc.id,
                            "unit_price": Decimal("0"),
                            "currency": company.currency.id,
                        }
                    ]
                )
                Move.do([mv])
            with tx.set_context(_audit_actor_subject=actor_subject):
                Ret.write([rec], {"posted_by": actor_subject})
                Ret.post([Ret(rec.id)])
            return self._serialize_purchase_return(Ret(rec.id))

    # ------------------------------------------------------------------
    # Phase 3D-1 Batch/Lot, Expiry, Barcode & Inter-Warehouse Transfers
    # ------------------------------------------------------------------
    @staticmethod
    def _compute_expiry_status(expiry_date: date | None, *, today: date | None = None) -> str:
        if expiry_date is None:
            return "no_expiry"
        ref = today or datetime.now(timezone.utc).date()
        if expiry_date < ref:
            return "expired"
        if (expiry_date - ref).days <= 30:
            return "near_expiry"
        return "safe"

    @classmethod
    def _serialize_batch(cls, rec: Any) -> dict[str, Any]:
        return {
            "id": rec.id,
            "company_id": rec.company.id,
            "product": {"id": rec.product.id, "code": rec.product.code, "name": rec.product.rec_name},
            "lot_number": rec.lot_number,
            "barcode": rec.barcode,
            "manufacture_date": rec.manufacture_date.isoformat() if rec.manufacture_date else None,
            "expiry_date": rec.expiry_date.isoformat() if rec.expiry_date else None,
            "expiry_status": cls._compute_expiry_status(rec.expiry_date),
            "notes": rec.notes,
            "active": bool(rec.active),
        }

    def list_stock_batches(
        self,
        db_name: str,
        user_id: int,
        company_id: int,
        *,
        product_id: int | None = None,
        offset: int = 0,
        limit: int = 50,
    ) -> dict[str, Any]:
        domain: list[Any] = [("company", "=", company_id)]
        if product_id is not None:
            domain.append(("product", "=", product_id))
        with self._tx(db_name, user_id, company_id=company_id, readonly=True, check_access=True) as (_, pool):
            Batch = pool.get("inqilab.stock.batch")
            total = Batch.search_count(domain)
            recs = Batch.search(
                domain,
                offset=max(0, offset),
                limit=max(1, min(limit, 100)),
                order=[("expiry_date", "ASC NULLS LAST"), ("id", "DESC")],
            )
            return {"items": [self._serialize_batch(r) for r in recs], "total": total, "offset": offset, "limit": limit}

    def create_stock_batch(
        self,
        db_name: str,
        user_id: int,
        company_id: int,
        *,
        actor_subject: str,
        product_id: int,
        lot_number: str,
        barcode: str | None = None,
        manufacture_date: date | None = None,
        expiry_date: date | None = None,
        notes: str | None = None,
    ) -> dict[str, Any]:
        lot = (lot_number or "").strip().upper()
        bc = barcode.strip().upper() if barcode and barcode.strip() else None
        if not lot:
            raise BffValidationError("Batch/Lot number is required.")
        if manufacture_date and expiry_date and expiry_date < manufacture_date:
            raise BffValidationError("Expiry date cannot be earlier than manufacture date.")
        with self._tx(db_name, user_id, company_id=company_id, readonly=False, check_access=True) as (tx, pool):
            Batch = pool.get("inqilab.stock.batch")
            self._ensure_consumable_product(pool, product_id)
            if Batch.search([("company", "=", company_id), ("product", "=", product_id), ("lot_number", "=", lot)]):
                raise BffValidationError(f"Batch/Lot '{lot}' already exists for this product.")
            if bc and Batch.search([("company", "=", company_id), ("barcode", "=", bc)]):
                raise BffValidationError(f"Barcode '{bc}' is already assigned to another batch.")
            with tx.set_context(_audit_actor_subject=actor_subject):
                (rec,) = Batch.create(
                    [
                        {
                            "company": company_id,
                            "product": product_id,
                            "lot_number": lot,
                            "barcode": bc,
                            "manufacture_date": manufacture_date,
                            "expiry_date": expiry_date,
                            "notes": notes.strip() if notes else None,
                            "active": True,
                        }
                    ]
                )
            return self._serialize_batch(rec)

    def get_batch_expiry_alerts(self, db_name: str, user_id: int, company_id: int) -> dict[str, Any]:
        res = self.list_stock_batches(db_name, user_id, company_id, offset=0, limit=100)
        alerts = [b for b in res["items"] if b["active"] and b["expiry_status"] in {"expired", "near_expiry"}]
        return {
            "items": alerts,
            "total": len(alerts),
            "expired_count": sum(1 for a in alerts if a["expiry_status"] == "expired"),
            "near_expiry_count": sum(1 for a in alerts if a["expiry_status"] == "near_expiry"),
        }

    def lookup_barcode(self, db_name: str, user_id: int, company_id: int, barcode: str) -> dict[str, Any]:
        code = (barcode or "").strip().upper()
        if not code:
            raise BffValidationError("Barcode is required.")
        with self._tx(db_name, user_id, company_id=company_id, readonly=True, check_access=True) as (_, pool):
            Batch = pool.get("inqilab.stock.batch")
            Product = pool.get("product.product")
            Asset = pool.get("inqilab.asset")
            batches = Batch.search([("company", "=", company_id), ("barcode", "=", code)], limit=1)
            if batches:
                return {"kind": "batch", "code": code, "item": self._serialize_batch(batches[0])}
            prods = Product.search([("code", "=", code)], limit=1)
            if prods:
                p = prods[0]
                return {"kind": "product", "code": code, "item": {"id": p.id, "code": p.code, "name": p.rec_name, "type": p.template.type}}
            assets = Asset.search([("company", "=", company_id), ("asset_code", "=", code)], limit=1)
            if assets:
                return {"kind": "asset", "code": code, "item": self._serialize_asset(assets[0])}
            raise BffNotFoundError(f"No batch, product, or asset found for barcode '{code}'.")

    @staticmethod
    def _serialize_stock_transfer(rec: Any) -> dict[str, Any]:
        return {
            "id": rec.id,
            "company_id": rec.company.id,
            "transfer_number": rec.transfer_number,
            "from_warehouse": {"id": rec.from_warehouse.id, "name": rec.from_warehouse.rec_name},
            "to_warehouse": {"id": rec.to_warehouse.id, "name": rec.to_warehouse.rec_name},
            "requested_by": rec.requested_by,
            "approved_by": rec.approved_by,
            "dispatched_by": rec.dispatched_by,
            "received_by": rec.received_by,
            "state": rec.state,
            "lines": [
                {
                    "id": ln.id,
                    "product_id": ln.product.id,
                    "product_name": ln.product.rec_name,
                    "batch_id": ln.batch.id if ln.batch else None,
                    "lot_number": ln.batch.lot_number if ln.batch else None,
                    "requested_qty": float(ln.requested_qty),
                    "dispatched_qty": float(ln.dispatched_qty or 0.0),
                    "received_qty": float(ln.received_qty or 0.0),
                }
                for ln in (rec.lines or [])
            ],
        }

    def list_stock_transfers(
        self, db_name: str, user_id: int, company_id: int, *, state: str | None = None, offset: int = 0, limit: int = 50
    ) -> dict[str, Any]:
        domain: list[Any] = [("company", "=", company_id)]
        if state:
            domain.append(("state", "=", state))
        with self._tx(db_name, user_id, company_id=company_id, readonly=True, check_access=True) as (_, pool):
            Tr = pool.get("inqilab.stock.transfer")
            total = Tr.search_count(domain)
            recs = Tr.search(domain, offset=max(0, offset), limit=max(1, min(limit, 100)), order=[("id", "DESC")])
            return {"items": [self._serialize_stock_transfer(r) for r in recs], "total": total, "offset": offset, "limit": limit}

    def get_stock_transfer(self, db_name: str, user_id: int, company_id: int, transfer_id: int) -> dict[str, Any]:
        with self._tx(db_name, user_id, company_id=company_id, readonly=True, check_access=True) as (_, pool):
            Tr = pool.get("inqilab.stock.transfer")
            found = Tr.search([("id", "=", transfer_id), ("company", "=", company_id)])
            if not found:
                raise BffNotFoundError("Stock transfer not found in active company")
            return self._serialize_stock_transfer(found[0])

    def create_stock_transfer(
        self,
        db_name: str,
        user_id: int,
        company_id: int,
        *,
        actor_subject: str,
        transfer_number: str,
        from_warehouse_id: int,
        to_warehouse_id: int,
        lines: list[dict[str, Any]],
        notes: str | None = None,
    ) -> dict[str, Any]:
        num = (transfer_number or "").strip().upper()
        if not num or not lines:
            raise BffValidationError("Transfer number and at least one line are required.")
        if from_warehouse_id == to_warehouse_id:
            raise BffValidationError("Source and destination warehouse must be different.")
        with self._tx(db_name, user_id, company_id=company_id, readonly=False, check_access=True) as (tx, pool):
            Tr = pool.get("inqilab.stock.transfer")
            Batch = pool.get("inqilab.stock.batch")
            if Tr.search([("company", "=", company_id), ("transfer_number", "=", num)]):
                raise BffValidationError(f"Transfer number '{num}' already exists.")
            line_vals = []
            for ln in lines:
                self._ensure_consumable_product(pool, int(ln["product_id"]))
                batch_id = ln.get("batch_id")
                if batch_id is not None:
                    b_found = Batch.search([("id", "=", int(batch_id)), ("company", "=", company_id)])
                    if not b_found:
                        raise BffNotFoundError(f"Batch {batch_id} not found in active company")
                    if self._compute_expiry_status(b_found[0].expiry_date) == "expired":
                        raise BffValidationError(f"Batch '{b_found[0].lot_number}' is expired and cannot be transferred.")
                line_vals.append(
                    {
                        "product": int(ln["product_id"]),
                        "batch": int(batch_id) if batch_id is not None else None,
                        "requested_qty": float(ln["quantity"]),
                        "dispatched_qty": 0.0,
                        "received_qty": 0.0,
                    }
                )
            with tx.set_context(_audit_actor_subject=actor_subject):
                (rec,) = Tr.create(
                    [
                        {
                            "company": company_id,
                            "transfer_number": num,
                            "from_warehouse": from_warehouse_id,
                            "to_warehouse": to_warehouse_id,
                            "notes": notes.strip() if notes else None,
                            "requested_by": actor_subject,
                            "lines": [("create", line_vals)],
                        }
                    ]
                )
            return self._serialize_stock_transfer(rec)

    def transition_stock_transfer(
        self,
        db_name: str,
        user_id: int,
        company_id: int,
        *,
        transfer_id: int,
        action: str,
        actor_subject: str,
        received_qty_map: dict[int, float] | None = None,
    ) -> dict[str, Any]:
        if action not in {"submit", "approve", "dispatch", "receive", "cancel"}:
            raise BffValidationError(f"Unsupported transfer action: {action}")
        with self._tx(db_name, user_id, company_id=company_id, readonly=False, check_access=True) as (tx, pool):
            Tr = pool.get("inqilab.stock.transfer")
            TrLine = pool.get("inqilab.stock.transfer.line")
            found = Tr.search([("id", "=", transfer_id), ("company", "=", company_id)])
            if not found:
                raise BffNotFoundError("Stock transfer not found in active company")
            rec = found[0]
            tx.database.lock_records(tx.connection, Tr._table, [rec.id])
            rec = Tr(rec.id)
            if action == "approve":
                if rec.state != "submitted":
                    raise BffValidationError(f"Cannot approve transfer in state '{rec.state}'.")
                if rec.requested_by == actor_subject:
                    raise BffValidationError("Requester cannot self-approve their own transfer.")
                with tx.set_context(_audit_actor_subject=actor_subject):
                    Tr.write([rec], {"approved_by": actor_subject})
                    Tr.approve([Tr(rec.id)])
            elif action == "dispatch":
                if rec.state != "approved":
                    raise BffValidationError(f"Cannot dispatch transfer in state '{rec.state}'.")
                for ln in rec.lines or []:
                    on_hand = self._calc_on_hand_for_key(
                        pool, company_id, ln.product.id, rec.from_warehouse.storage_location.id
                    )
                    if on_hand < float(ln.requested_qty) - 1e-9:
                        raise BffValidationError(
                            f"Insufficient stock for {ln.product.rec_name} (available {on_hand}, requested {ln.requested_qty})."
                        )
                    TrLine.write([ln], {"dispatched_qty": float(ln.requested_qty)})
                with tx.set_context(_audit_actor_subject=actor_subject):
                    Tr.write([rec], {"dispatched_by": actor_subject})
                    Tr.dispatch([Tr(rec.id)])
            elif action == "receive":
                if rec.state not in {"dispatched", "partially_received"}:
                    raise BffValidationError(f"Cannot receive transfer in state '{rec.state}'.")
                for ln in rec.lines or []:
                    add_qty = (
                        float(received_qty_map.get(ln.id, 0.0))
                        if received_qty_map is not None
                        else float(ln.dispatched_qty) - float(ln.received_qty or 0.0)
                    )
                    new_recv = float(ln.received_qty or 0.0) + add_qty
                    if new_recv > float(ln.dispatched_qty) + 1e-9:
                        raise BffValidationError("Received quantity cannot exceed dispatched quantity.")
                    TrLine.write([ln], {"received_qty": new_recv})
                all_recv = all(
                    float(l.received_qty or 0.0) >= float(l.dispatched_qty or 0.0) - 1e-9
                    for l in Tr(rec.id).lines
                )
                Tr.write(
                    [rec],
                    {
                        "received_by": actor_subject,
                        "state": "received" if all_recv else "partially_received",
                    },
                )
            else:
                with tx.set_context(_audit_actor_subject=actor_subject):
                    getattr(Tr, action)([rec])
            return self._serialize_stock_transfer(Tr(rec.id))

    # ------------------------------------------------------------------
    # Phase 3E Advanced Reporting, Operational Valuation, Approvals & Schedules
    # ------------------------------------------------------------------
    _INVENTORY_REPORT_KEYS = frozenset(
        {
            "on-hand",
            "movements",
            "batches",
            "expiry-alerts",
            "procurement-summary",
            "purchase-returns",
            "adjustments",
            "transfers",
            "low-stock",
            "operational-valuation",
        }
    )

    def run_inventory_report(
        self,
        db_name: str,
        user_id: int,
        company_id: int,
        *,
        report_key: str,
        offset: int = 0,
        limit: int = 50,
    ) -> dict[str, Any]:
        if report_key not in self._INVENTORY_REPORT_KEYS:
            raise BffValidationError(f"Unsupported inventory report key: {report_key}")
        safe_limit = max(1, min(limit, 200))
        safe_offset = max(0, offset)

        if report_key == "on-hand":
            res = self.get_inventory_on_hand(db_name, user_id, company_id, offset=safe_offset, limit=safe_limit)
            cols = ["product_code", "product_name", "location_name", "location_type", "quantity", "uom"]
            return {"report": report_key, "columns": cols, "items": res["items"], "total": res["total"], "offset": safe_offset, "limit": safe_limit}
        if report_key == "batches":
            res = self.list_stock_batches(db_name, user_id, company_id, offset=safe_offset, limit=safe_limit)
            items = [
                {
                    "lot_number": b["lot_number"],
                    "product_name": b["product"]["name"],
                    "barcode": b["barcode"] or "",
                    "expiry_date": b["expiry_date"] or "",
                    "expiry_status": b["expiry_status"],
                }
                for b in res["items"]
            ]
            return {"report": report_key, "columns": ["lot_number", "product_name", "barcode", "expiry_date", "expiry_status"], "items": items, "total": res["total"], "offset": safe_offset, "limit": safe_limit}
        if report_key == "expiry-alerts":
            res = self.get_batch_expiry_alerts(db_name, user_id, company_id)
            items = [
                {
                    "lot_number": b["lot_number"],
                    "product_name": b["product"]["name"],
                    "expiry_date": b["expiry_date"] or "",
                    "expiry_status": b["expiry_status"],
                }
                for b in res["items"]
            ]
            return {"report": report_key, "columns": ["lot_number", "product_name", "expiry_date", "expiry_status"], "items": items, "total": len(items), "offset": 0, "limit": max(safe_limit, len(items))}
        if report_key == "low-stock":
            res = self.get_low_stock_alerts(db_name, user_id, company_id)
            items = [
                {
                    "product_name": r["product"]["name"],
                    "location_name": r["location"]["name"],
                    "on_hand": r["on_hand"],
                    "min_qty": r["min_qty"],
                    "reorder_qty": r["reorder_qty"],
                    "suggested_reorder_qty": r["suggested_reorder_qty"],
                }
                for r in res["items"]
            ]
            return {"report": report_key, "columns": ["product_name", "location_name", "on_hand", "min_qty", "reorder_qty", "suggested_reorder_qty"], "items": items, "total": len(items), "offset": 0, "limit": max(safe_limit, len(items))}
        if report_key == "adjustments":
            res = self.list_adjustment_requests(db_name, user_id, company_id, offset=safe_offset, limit=safe_limit)
            items = [
                {
                    "id": r["id"],
                    "product_name": r["product"]["name"],
                    "location_name": r["location"]["name"],
                    "adjustment_qty": r["adjustment_qty"],
                    "reason_code": r["reason_code"],
                    "state": r["state"],
                    "requested_by": r["requested_by"],
                    "approved_by": r["approved_by"] or "",
                }
                for r in res["items"]
            ]
            return {"report": report_key, "columns": ["id", "product_name", "location_name", "adjustment_qty", "reason_code", "state", "requested_by", "approved_by"], "items": items, "total": res["total"], "offset": safe_offset, "limit": safe_limit}
        if report_key == "transfers":
            res = self.list_stock_transfers(db_name, user_id, company_id, offset=safe_offset, limit=safe_limit)
            items = [
                {
                    "transfer_number": t["transfer_number"],
                    "from_warehouse": t["from_warehouse"]["name"],
                    "to_warehouse": t["to_warehouse"]["name"],
                    "state": t["state"],
                    "requested_by": t["requested_by"],
                }
                for t in res["items"]
            ]
            return {"report": report_key, "columns": ["transfer_number", "from_warehouse", "to_warehouse", "state", "requested_by"], "items": items, "total": res["total"], "offset": safe_offset, "limit": safe_limit}
        if report_key == "procurement-summary":
            res = self.list_procurement_pos(db_name, user_id, company_id, offset=safe_offset, limit=safe_limit)
            items = [
                {
                    "po_number": p["po_number"],
                    "supplier_name": p["supplier"]["name"],
                    "warehouse_name": p["warehouse"]["name"],
                    "state": p["state"],
                    "requested_by": p["requested_by"],
                }
                for p in res["items"]
            ]
            return {"report": report_key, "columns": ["po_number", "supplier_name", "warehouse_name", "state", "requested_by"], "items": items, "total": res["total"], "offset": safe_offset, "limit": safe_limit}
        if report_key == "purchase-returns":
            res = self.list_purchase_returns(db_name, user_id, company_id, offset=safe_offset, limit=safe_limit)
            items = [
                {
                    "return_number": r["return_number"],
                    "grn_number": r["grn_number"],
                    "supplier_name": r["supplier"]["name"],
                    "state": r["state"],
                }
                for r in res["items"]
            ]
            return {"report": report_key, "columns": ["return_number", "grn_number", "supplier_name", "state"], "items": items, "total": res["total"], "offset": safe_offset, "limit": safe_limit}
        if report_key == "movements":
            res = self.list_records(
                db_name,
                user_id,
                company_id,
                "stock.move",
                ["id", "product", "quantity", "state", "effective_date"],
                domain=[("company", "=", company_id)],
                offset=safe_offset,
                limit=safe_limit,
            )
            return {"report": report_key, "columns": ["id", "product", "quantity", "state", "effective_date"], "items": res["items"], "total": res["total"], "offset": safe_offset, "limit": safe_limit}

        # operational-valuation (non-GL, informational only)
        on_hand = self.get_inventory_on_hand(db_name, user_id, company_id, offset=0, limit=200)
        with self._tx(db_name, user_id, company_id=company_id, readonly=True, check_access=True) as (_, pool):
            Product = pool.get("product.product")
            Company = pool.get("company.company")
            currency_code = Company(company_id).currency.code if Company(company_id).currency else ""
            items: list[dict[str, Any]] = []
            total_value = 0.0
            for row in on_hand["items"]:
                p = Product(row["product_id"])
                unit_cost = float(getattr(p.template, "cost_price", None) or getattr(p.template, "list_price", None) or 0.0)
                val = round(float(row["quantity"]) * unit_cost, 2)
                total_value += val
                items.append(
                    {
                        "product_name": row["product_name"],
                        "location_name": row["location_name"],
                        "quantity": row["quantity"],
                        "unit_cost_ref": round(unit_cost, 2),
                        "operational_value": val,
                        "currency": currency_code,
                    }
                )
            return {
                "report": report_key,
                "disclaimer": "Operational informational valuation only (non-GL, non-audited; OD-04 excluded).",
                "method": "on_hand_quantity * product_cost_price_reference",
                "currency": currency_code,
                "total_operational_value": round(total_value, 2),
                "columns": ["product_name", "location_name", "quantity", "unit_cost_ref", "operational_value", "currency"],
                "items": items[safe_offset : safe_offset + safe_limit],
                "total": len(items),
                "offset": safe_offset,
                "limit": safe_limit,
            }

    def export_inventory_report(
        self,
        db_name: str,
        user_id: int,
        company_id: int,
        *,
        report_key: str,
        fmt: str,
    ) -> tuple[bytes, str, str]:
        from .asset_reports import render_csv, render_pdf, render_xlsx

        if fmt not in {"csv", "xlsx", "pdf"}:
            raise BffValidationError("Unsupported export format. Use csv, xlsx, or pdf.")
        data = self.run_inventory_report(db_name, user_id, company_id, report_key=report_key, offset=0, limit=200)
        cols: list[str] = data["columns"]
        rows: list[dict[str, Any]] = data["items"]
        if fmt == "csv":
            return render_csv(cols, rows), "text/csv; charset=utf-8", f"{report_key}.csv"
        if fmt == "xlsx":
            return (
                render_xlsx(report_key, cols, rows),
                "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                f"{report_key}.xlsx",
            )
        return (
            render_pdf(f"Inqilab Inventory Report: {report_key}", cols, rows, company_label="Inqilab Inventory"),
            "application/pdf",
            f"{report_key}.pdf",
        )

    def get_central_approval_queue(self, db_name: str, user_id: int, company_id: int) -> dict[str, Any]:
        adjs = self.list_adjustment_requests(db_name, user_id, company_id, state="pending", offset=0, limit=50)["items"]
        trs = self.list_stock_transfers(db_name, user_id, company_id, state="submitted", offset=0, limit=50)["items"]
        reqs = self.list_requisitions(db_name, user_id, company_id, state="submitted", offset=0, limit=50)["items"]
        pos = self.list_procurement_pos(db_name, user_id, company_id, state="submitted", offset=0, limit=50)["items"]
        items: list[dict[str, Any]] = []
        for a in adjs:
            items.append({"kind": "stock_adjustment", "id": a["id"], "ref": f"ADJ-{a['id']}", "requested_by": a["requested_by"], "state": a["state"]})
        for t in trs:
            items.append({"kind": "stock_transfer", "id": t["id"], "ref": t["transfer_number"], "requested_by": t["requested_by"], "state": t["state"]})
        for r in reqs:
            items.append({"kind": "purchase_requisition", "id": r["id"], "ref": r["req_number"], "requested_by": r["requested_by"], "state": r["state"]})
        for p in pos:
            items.append({"kind": "purchase_order", "id": p["id"], "ref": p["po_number"], "requested_by": p["requested_by"], "state": p["state"]})
        return {"items": items, "total": len(items)}

    @staticmethod
    def _serialize_report_schedule(rec: Any) -> dict[str, Any]:
        return {
            "id": rec.id,
            "company_id": rec.company.id,
            "name": rec.name,
            "report_key": rec.report_key,
            "export_format": rec.export_format,
            "frequency": rec.frequency,
            "timezone": rec.timezone,
            "filters_json": rec.filters_json,
            "enabled": bool(rec.enabled),
            "created_by": rec.created_by,
            "last_run_at": rec.last_run_at.isoformat() if rec.last_run_at else None,
            "last_run_key": rec.last_run_key,
        }

    def list_report_schedules(
        self, db_name: str, user_id: int, company_id: int, *, offset: int = 0, limit: int = 50
    ) -> dict[str, Any]:
        domain: list[Any] = [("company", "=", company_id)]
        with self._tx(db_name, user_id, company_id=company_id, readonly=True, check_access=True) as (_, pool):
            Sched = pool.get("inqilab.report.schedule")
            total = Sched.search_count(domain)
            recs = Sched.search(domain, offset=max(0, offset), limit=max(1, min(limit, 100)), order=[("id", "DESC")])
            return {"items": [self._serialize_report_schedule(r) for r in recs], "total": total, "offset": offset, "limit": limit}

    def create_report_schedule(
        self,
        db_name: str,
        user_id: int,
        company_id: int,
        *,
        actor_subject: str,
        name: str,
        report_key: str,
        export_format: str,
        frequency: str,
        timezone_name: str = "UTC",
        filters_json: str | None = None,
    ) -> dict[str, Any]:
        if report_key not in self._INVENTORY_REPORT_KEYS:
            raise BffValidationError(f"Unsupported report key: {report_key}")
        if export_format not in {"csv", "xlsx", "pdf"}:
            raise BffValidationError(f"Unsupported export format: {export_format}")
        if frequency not in {"daily", "weekly", "monthly"}:
            raise BffValidationError(f"Unsupported frequency: {frequency}")
        with self._tx(db_name, user_id, company_id=company_id, readonly=False, check_access=True) as (tx, pool):
            Sched = pool.get("inqilab.report.schedule")
            with tx.set_context(_audit_actor_subject=actor_subject):
                (rec,) = Sched.create(
                    [
                        {
                            "company": company_id,
                            "name": name.strip(),
                            "report_key": report_key,
                            "export_format": export_format,
                            "frequency": frequency,
                            "timezone": timezone_name.strip() or "UTC",
                            "filters_json": filters_json,
                            "enabled": True,
                            "created_by": actor_subject,
                        }
                    ]
                )
            return self._serialize_report_schedule(rec)

    def update_report_schedule(
        self,
        db_name: str,
        user_id: int,
        company_id: int,
        schedule_id: int,
        *,
        actor_subject: str,
        enabled: bool | None = None,
        frequency: str | None = None,
        export_format: str | None = None,
    ) -> dict[str, Any]:
        if frequency is not None and frequency not in {"daily", "weekly", "monthly"}:
            raise BffValidationError(f"Unsupported frequency: {frequency}")
        if export_format is not None and export_format not in {"csv", "xlsx", "pdf"}:
            raise BffValidationError(f"Unsupported export format: {export_format}")
        with self._tx(db_name, user_id, company_id=company_id, readonly=False, check_access=True) as (tx, pool):
            Sched = pool.get("inqilab.report.schedule")
            found = Sched.search([("id", "=", schedule_id), ("company", "=", company_id)])
            if not found:
                raise BffNotFoundError("Report schedule not found in active company")
            vals: dict[str, Any] = {}
            if enabled is not None:
                vals["enabled"] = bool(enabled)
            if frequency is not None:
                vals["frequency"] = frequency
            if export_format is not None:
                vals["export_format"] = export_format
            if vals:
                with tx.set_context(_audit_actor_subject=actor_subject):
                    Sched.write([found[0]], vals)
            return self._serialize_report_schedule(Sched(found[0].id))

    @staticmethod
    def _compute_warranty_status(
        start_date: date | None,
        end_date: date | None,
        *,
        today: date | None = None,
    ) -> str:
        if start_date is None and end_date is None:
            return "none"
        ref = today or datetime.now(timezone.utc).date()
        if start_date and ref < start_date:
            return "upcoming"
        if end_date:
            if ref > end_date:
                return "expired"
            if (end_date - ref).days <= 30:
                return "expiring_soon"
        return "active"

    @classmethod
    def _serialize_asset(cls, asset: Any) -> dict[str, Any]:
        w_start = getattr(asset, "warranty_start_date", None)
        w_end = getattr(asset, "warranty_end_date", None)
        d_date = getattr(asset, "disposal_date", None)
        return {
            "id": asset.id,
            "company_id": asset.company.id,
            "asset_code": asset.asset_code,
            "name": asset.name,
            "category": {"id": asset.category.id, "name": asset.category.name, "code": asset.category.code},
            "product": (
                {"id": asset.product.id, "name": asset.product.rec_name, "type": asset.product.template.type}
                if asset.product
                else None
            ),
            "serial_number": asset.serial_number,
            "brand": asset.brand,
            "model_name": asset.model_name,
            "description": asset.description,
            "purchase_reference": asset.purchase_reference,
            "purchase_date": asset.purchase_date.isoformat() if asset.purchase_date else None,
            "warranty_start_date": w_start.isoformat() if w_start else None,
            "warranty_end_date": w_end.isoformat() if w_end else None,
            "warranty_provider": getattr(asset, "warranty_provider", None),
            "warranty_reference": getattr(asset, "warranty_reference", None),
            "warranty_notes": getattr(asset, "warranty_notes", None),
            "warranty_status": cls._compute_warranty_status(w_start, w_end),
            "disposal_reason": getattr(asset, "disposal_reason", None),
            "disposal_method": getattr(asset, "disposal_method", None),
            "disposal_notes": getattr(asset, "disposal_notes", None),
            "disposal_date": d_date.isoformat() if d_date else None,
            "disposed_by": getattr(asset, "disposed_by", None),
            "location": {"id": asset.location.id, "name": asset.location.rec_name, "type": asset.location.type},
            "status": asset.status,
        }

    def update_asset_warranty(
        self,
        db_name: str,
        user_id: int,
        company_id: int,
        *,
        asset_id: int,
        actor_subject: str,
        warranty_start_date: date | None = None,
        warranty_end_date: date | None = None,
        warranty_provider: str | None = None,
        warranty_reference: str | None = None,
        warranty_notes: str | None = None,
    ) -> dict[str, Any]:
        if warranty_start_date and warranty_end_date and warranty_end_date < warranty_start_date:
            raise BffValidationError(
                "Warranty end date cannot be earlier than warranty start date."
            )
        with self._tx(
            db_name, user_id, company_id=company_id, readonly=False, check_access=True
        ) as (tx, pool):
            Asset = pool.get("inqilab.asset")
            found = Asset.search([("id", "=", asset_id), ("company", "=", company_id)])
            if not found:
                raise BffNotFoundError("Physical asset not found in active company")
            asset = found[0]
            tx.database.lock_records(tx.connection, Asset._table, [asset.id])
            asset = Asset(asset.id)
            if asset.status == "disposed":
                raise BffValidationError("Disposed assets are immutable and cannot be modified.")
            vals: dict[str, Any] = {
                "warranty_start_date": warranty_start_date,
                "warranty_end_date": warranty_end_date,
                "warranty_provider": warranty_provider.strip() if warranty_provider else None,
                "warranty_reference": warranty_reference.strip() if warranty_reference else None,
                "warranty_notes": warranty_notes.strip() if warranty_notes else None,
            }
            with tx.set_context(_audit_actor_subject=actor_subject):
                Asset.write([asset], vals)
            return self._serialize_asset(Asset(asset.id))

    def dispose_physical_asset(
        self,
        db_name: str,
        user_id: int,
        company_id: int,
        *,
        asset_id: int,
        actor_subject: str,
        disposal_reason: str,
        disposal_method: str,
        disposal_notes: str | None = None,
        disposal_date: date | None = None,
    ) -> dict[str, Any]:
        allowed_methods = {"scrap", "donation", "sale", "lost", "write_off", "other"}
        if disposal_method not in allowed_methods:
            raise BffValidationError(f"Unsupported disposal method: {disposal_method}")
        reason = (disposal_reason or "").strip()
        if not reason:
            raise BffValidationError("Disposal reason is required.")
        effective_date = disposal_date or datetime.now(timezone.utc).date()

        with self._tx(
            db_name, user_id, company_id=company_id, readonly=False, check_access=True
        ) as (tx, pool):
            Asset = pool.get("inqilab.asset")
            found = Asset.search([("id", "=", asset_id), ("company", "=", company_id)])
            if not found:
                raise BffNotFoundError("Physical asset not found in active company")
            asset = found[0]
            tx.database.lock_records(tx.connection, Asset._table, [asset.id])
            asset = Asset(asset.id)
            if asset.status == "disposed":
                raise BffValidationError("Asset is already disposed.")
            if asset.status not in {"registered", "retired"}:
                raise BffValidationError(
                    f"Cannot dispose asset in status '{asset.status}'. Retire active assets first."
                )
            with tx.set_context(
                _allow_disposal_metadata=True,
                _skip_asset_audit=True,
            ):
                Asset.write(
                    [asset],
                    {
                        "disposal_reason": reason,
                        "disposal_method": disposal_method,
                        "disposal_notes": disposal_notes.strip() if disposal_notes else None,
                        "disposal_date": effective_date,
                        "disposed_by": actor_subject,
                    },
                )
            with tx.set_context(
                _allow_status_transition=True,
                _audit_actor_subject=actor_subject,
            ):
                Asset.dispose([Asset(asset.id)])
            updated = Asset(asset.id)
            if updated.status != "disposed":
                raise BffValidationError("Asset disposal transition did not reach 'disposed'.")
            return self._serialize_asset(updated)

    def get_assets_for_labels(
        self,
        db_name: str,
        user_id: int,
        company_id: int,
        *,
        asset_ids: list[int],
    ) -> dict[str, Any]:
        if not asset_ids:
            raise BffValidationError("At least one asset ID is required.")
        if len(asset_ids) > 100:
            raise BffValidationError("Maximum 100 assets per label PDF batch.")
        unique_ids = list(dict.fromkeys(asset_ids))
        with self._tx(
            db_name, user_id, company_id=company_id, readonly=True, check_access=True
        ) as (_, pool):
            Asset = pool.get("inqilab.asset")
            Company = pool.get("company.company")
            records = Asset.search(
                [("id", "in", unique_ids), ("company", "=", company_id)],
                order=[("asset_code", "ASC")],
            )
            found_ids = {r.id for r in records}
            missing = [aid for aid in unique_ids if aid not in found_ids]
            if missing:
                raise BffNotFoundError(
                    f"One or more assets were not found in the active company: {missing}"
                )
            company = Company(company_id)
            return {
                "company_name": company.rec_name,
                "assets": [
                    {"id": r.id, "asset_code": r.asset_code, "name": r.name}
                    for r in records
                ],
            }

    # ------------------------------------------------------------------
    # Physical Asset Assignment, Transfer & History (M2-1.3 — inqilab_asset)
    # ------------------------------------------------------------------
    @staticmethod
    def _serialize_assignment(rec: Any) -> dict[str, Any]:
        return {
            "id": rec.id,
            "company_id": rec.company.id,
            "asset_id": rec.asset.id,
            "asset_code": rec.asset.asset_code,
            "employee": {"id": rec.employee.id, "name": rec.employee.rec_name},
            "location": {
                "id": rec.location.id,
                "name": rec.location.rec_name,
                "type": rec.location.type,
            },
            "effective_date": rec.effective_date.isoformat(),
            "return_date": rec.return_date.isoformat() if rec.return_date else None,
            "notes": rec.notes,
            "rejection_reason": rec.rejection_reason,
            "requested_by": rec.requested_by_subject,
            "approved_by": rec.approved_by_subject,
            "executed_by": rec.executed_by_subject,
            "state": rec.state,
        }

    @staticmethod
    def _serialize_transfer(rec: Any) -> dict[str, Any]:
        return {
            "id": rec.id,
            "company_id": rec.company.id,
            "asset_id": rec.asset.id,
            "asset_code": rec.asset.asset_code,
            "transfer_type": rec.transfer_type,
            "from_employee": (
                {"id": rec.from_employee.id, "name": rec.from_employee.rec_name}
                if rec.from_employee
                else None
            ),
            "to_employee": (
                {"id": rec.to_employee.id, "name": rec.to_employee.rec_name}
                if rec.to_employee
                else None
            ),
            "from_location": {
                "id": rec.from_location.id,
                "name": rec.from_location.rec_name,
                "type": rec.from_location.type,
            },
            "to_location": (
                {
                    "id": rec.to_location.id,
                    "name": rec.to_location.rec_name,
                    "type": rec.to_location.type,
                }
                if rec.to_location
                else None
            ),
            "effective_date": rec.effective_date.isoformat(),
            "reason": rec.reason,
            "rejection_reason": rec.rejection_reason,
            "requested_by": rec.requested_by_subject,
            "approved_by": rec.approved_by_subject,
            "executed_by": rec.executed_by_subject,
            "state": rec.state,
        }

    MAX_AUDIT_DETAIL_LENGTH = 500
    _AUDIT_URI_RE = re.compile(
        r"(?i)\b(?:postgres(?:ql)?|mysql|redis)://[^\s'\";)]+"
    )
    _AUDIT_BEARER_RE = re.compile(r"(?i)\bBearer\s+[A-Za-z0-9\-._~+/]+=*")
    _AUDIT_SUPABASE_KEY_RE = re.compile(
        r"\bsb_(?:secret|publishable)_[A-Za-z0-9_\-]+\b"
    )
    _AUDIT_JWT_RE = re.compile(
        r"\beyJ[A-Za-z0-9_\-]+\.[A-Za-z0-9_\-]+\.[A-Za-z0-9_\-]+\b"
    )
    _AUDIT_KV_SECRET_RE = re.compile(
        r"(?i)\b(password|passwd|pwd|token|secret|api[_-]?key|service[_-]?role[_-]?key|access[_-]?key|authorization)\b(\s*[:=]\s*)([^\s,;]+)"
    )

    @classmethod
    def sanitize_audit_detail(
        cls, raw: str | None, *, max_length: int | None = None
    ) -> str | None:
        """Redact common secrets and truncate free-text audit details at serialization time."""
        if raw is None or raw == "":
            return raw
        text = str(raw)
        text = cls._AUDIT_URI_RE.sub("[REDACTED_URI]", text)
        text = cls._AUDIT_BEARER_RE.sub("Bearer [REDACTED]", text)
        text = cls._AUDIT_SUPABASE_KEY_RE.sub("[REDACTED_KEY]", text)
        text = cls._AUDIT_JWT_RE.sub("[REDACTED_JWT]", text)
        text = cls._AUDIT_KV_SECRET_RE.sub(r"\1\2[REDACTED]", text)
        limit = cls.MAX_AUDIT_DETAIL_LENGTH if max_length is None else max(1, max_length)
        if len(text) > limit:
            suffix = "...[truncated]"
            keep = max(0, limit - len(suffix))
            text = f"{text[:keep]}{suffix}"
        return text

    @staticmethod
    def _serialize_asset_audit(rec: Any) -> dict[str, Any]:
        return {
            "id": rec.id,
            "asset_id": rec.asset.id,
            "event_type": rec.event_type,
            "actor": rec.actor_subject,
            "assignment_id": rec.assignment.id if rec.assignment else None,
            "transfer_id": rec.transfer.id if rec.transfer else None,
            "maintenance_id": rec.maintenance.id if rec.maintenance else None,
            "attachment_id": rec.attachment.id if rec.attachment else None,
            "detail": TrytonAdapter.sanitize_audit_detail(rec.detail),
            "occurred_at": rec.occurred_at.isoformat() if rec.occurred_at else None,
        }

    @staticmethod
    def _write_asset_audit(
        pool: Any,
        *,
        company_id: int,
        asset_id: int,
        event_type: str,
        user_id: int,
        actor_subject: str,
        assignment_id: int | None = None,
        transfer_id: int | None = None,
        maintenance_id: int | None = None,
        attachment_id: int | None = None,
        detail: str | None = None,
    ) -> None:
        from datetime import timezone as _tz

        Audit = pool.get("inqilab.asset.audit")
        Audit.create(
            [
                {
                    "company": company_id,
                    "asset": asset_id,
                    "event_type": event_type,
                    "actor_user": user_id,
                    "actor_subject": actor_subject,
                    "assignment": assignment_id,
                    "transfer": transfer_id,
                    "maintenance": maintenance_id,
                    "attachment": attachment_id,
                    "detail": detail,
                    "occurred_at": datetime.now(_tz.utc).replace(tzinfo=None),
                }
            ]
        )

    def list_company_employees(
        self,
        db_name: str,
        user_id: int,
        company_id: int,
        *,
        offset: int = 0,
        limit: int = 50,
    ) -> dict[str, Any]:
        safe_limit = max(1, min(limit, 200))
        safe_offset = max(0, offset)
        with self._tx(
            db_name, user_id, company_id=company_id, readonly=True, check_access=True
        ) as (_, pool):
            Employee = pool.get("company.employee")
            domain = [("company", "=", company_id), ("active", "=", True)]
            total = Employee.search_count(domain)
            rows = Employee.search(
                domain, offset=safe_offset, limit=safe_limit, order=[("id", "ASC")]
            )
            return {
                "total": total,
                "offset": safe_offset,
                "limit": safe_limit,
                "items": [
                    {
                        "id": emp.id,
                        "name": emp.rec_name,
                        "start_date": emp.start_date.isoformat() if emp.start_date else None,
                        "end_date": emp.end_date.isoformat() if emp.end_date else None,
                    }
                    for emp in rows
                ],
            }

    def list_asset_assignments(
        self,
        db_name: str,
        user_id: int,
        company_id: int,
        *,
        asset_id: int,
        offset: int = 0,
        limit: int = 50,
    ) -> dict[str, Any]:
        safe_limit = max(1, min(limit, 200))
        safe_offset = max(0, offset)
        with self._tx(
            db_name, user_id, company_id=company_id, readonly=True, check_access=True
        ) as (_, pool):
            Asset = pool.get("inqilab.asset")
            if not Asset.search([("id", "=", asset_id), ("company", "=", company_id)]):
                raise BffNotFoundError("Physical asset not found in active company")
            Assignment = pool.get("inqilab.asset.assignment")
            domain = [("asset", "=", asset_id), ("company", "=", company_id)]
            total = Assignment.search_count(domain)
            rows = Assignment.search(
                domain, offset=safe_offset, limit=safe_limit, order=[("id", "DESC")]
            )
            return {
                "total": total,
                "offset": safe_offset,
                "limit": safe_limit,
                "items": [self._serialize_assignment(r) for r in rows],
            }

    def request_asset_assignment(
        self,
        db_name: str,
        user_id: int,
        company_id: int,
        *,
        asset_id: int,
        employee_id: int,
        effective_date: date,
        location_id: int | None = None,
        notes: str | None = None,
        actor_subject: str,
        auto_approve: bool = False,
    ) -> dict[str, Any]:
        with self._tx(
            db_name, user_id, company_id=company_id, readonly=False, check_access=True
        ) as (tx, pool):
            Asset = pool.get("inqilab.asset")
            Employee = pool.get("company.employee")
            Location = pool.get("stock.location")
            Assignment = pool.get("inqilab.asset.assignment")

            found_assets = Asset.search([("id", "=", asset_id), ("company", "=", company_id)])
            if not found_assets:
                raise BffNotFoundError("Physical asset not found in active company")
            asset = found_assets[0]
            tx.database.lock_records(tx.connection, Asset._table, [asset.id])
            asset = Asset(asset.id)
            if asset.status in ("retired", "disposed"):
                raise BffValidationError(
                    f"Cannot assign asset in status '{asset.status}'"
                )

            found_emps = Employee.search(
                [("id", "=", employee_id), ("company", "=", company_id)]
            )
            if not found_emps:
                raise BffValidationError(
                    "Assignee employee not found in active company"
                )
            emp = found_emps[0]

            target_loc_id = location_id if location_id is not None else asset.location.id
            found_locs = Location.search([("id", "=", target_loc_id)])
            if not found_locs or found_locs[0].type not in ("warehouse", "storage"):
                raise BffValidationError(
                    "Assignment location must be a valid warehouse or storage location"
                )

            if Assignment.search([("asset", "=", asset.id), ("state", "=", "active")]):
                raise BffValidationError(
                    "Asset already has an active assignment; return or transfer it first"
                )
            Maintenance = pool.get("inqilab.asset.maintenance")
            if Maintenance.search(
                [("asset", "=", asset.id), ("state", "in", ["approved", "in_progress"])],
                limit=1,
            ):
                raise BffValidationError(
                    "Asset is undergoing maintenance and cannot be assigned"
                )

            with tx.set_context(_skip_asset_audit=True):
                (rec,) = Assignment.create(
                    [
                        {
                            "company": company_id,
                            "asset": asset.id,
                            "employee": emp.id,
                            "location": target_loc_id,
                            "effective_date": effective_date,
                            "notes": notes.strip() if notes else None,
                            "requested_by": user_id,
                            "requested_by_subject": actor_subject,
                        }
                    ]
                )
            self._write_asset_audit(
                pool,
                company_id=company_id,
                asset_id=asset.id,
                event_type="assignment_requested",
                user_id=user_id,
                actor_subject=actor_subject,
                assignment_id=rec.id,
                detail=f"employee={emp.id};effective_date={effective_date.isoformat()}",
            )

            if auto_approve:
                with tx.set_context(_allow_assignment_state=True, _skip_asset_audit=True):
                    Assignment.write(
                        [rec],
                        {
                            "approved_by": user_id,
                            "approved_by_subject": actor_subject,
                            "executed_by": user_id,
                            "executed_by_subject": actor_subject,
                        },
                    )
                    Assignment.approve([rec])
                self._write_asset_audit(
                    pool,
                    company_id=company_id,
                    asset_id=asset.id,
                    event_type="assignment_approved",
                    user_id=user_id,
                    actor_subject=actor_subject,
                    assignment_id=rec.id,
                    detail=f"employee={emp.id}",
                )
                rec = Assignment(rec.id)

            return self._serialize_assignment(rec)

    def approve_asset_assignment(
        self,
        db_name: str,
        user_id: int,
        company_id: int,
        *,
        assignment_id: int,
        actor_subject: str,
    ) -> dict[str, Any]:
        with self._tx(
            db_name, user_id, company_id=company_id, readonly=False, check_access=True
        ) as (tx, pool):
            Asset = pool.get("inqilab.asset")
            Assignment = pool.get("inqilab.asset.assignment")
            found = Assignment.search(
                [("id", "=", assignment_id), ("company", "=", company_id)]
            )
            if not found:
                raise BffNotFoundError("Asset assignment not found in active company")
            rec = found[0]
            tx.database.lock_records(tx.connection, Asset._table, [rec.asset.id])
            rec = Assignment(rec.id)
            if rec.state != "pending":
                raise BffValidationError(
                    f"Cannot approve assignment in state '{rec.state}'"
                )
            with tx.set_context(_allow_assignment_state=True, _skip_asset_audit=True):
                Assignment.write(
                    [rec],
                    {
                        "approved_by": user_id,
                        "approved_by_subject": actor_subject,
                        "executed_by": user_id,
                        "executed_by_subject": actor_subject,
                    },
                )
                Assignment.approve([rec])
            self._write_asset_audit(
                pool,
                company_id=company_id,
                asset_id=rec.asset.id,
                event_type="assignment_approved",
                user_id=user_id,
                actor_subject=actor_subject,
                assignment_id=rec.id,
                detail=f"employee={rec.employee.id}",
            )
            return self._serialize_assignment(Assignment(rec.id))

    def reject_asset_assignment(
        self,
        db_name: str,
        user_id: int,
        company_id: int,
        *,
        assignment_id: int,
        actor_subject: str,
        reason: str | None = None,
    ) -> dict[str, Any]:
        with self._tx(
            db_name, user_id, company_id=company_id, readonly=False, check_access=True
        ) as (tx, pool):
            Asset = pool.get("inqilab.asset")
            Assignment = pool.get("inqilab.asset.assignment")
            found = Assignment.search(
                [("id", "=", assignment_id), ("company", "=", company_id)]
            )
            if not found:
                raise BffNotFoundError("Asset assignment not found in active company")
            rec = found[0]
            tx.database.lock_records(tx.connection, Asset._table, [rec.asset.id])
            rec = Assignment(rec.id)
            if rec.state != "pending":
                raise BffValidationError(
                    f"Cannot reject assignment in state '{rec.state}'"
                )
            with tx.set_context(_allow_assignment_state=True, _skip_asset_audit=True):
                Assignment.write(
                    [rec],
                    {
                        "approved_by": user_id,
                        "approved_by_subject": actor_subject,
                        "rejection_reason": reason.strip() if reason else None,
                    },
                )
                Assignment.reject([rec])
            self._write_asset_audit(
                pool,
                company_id=company_id,
                asset_id=rec.asset.id,
                event_type="assignment_rejected",
                user_id=user_id,
                actor_subject=actor_subject,
                assignment_id=rec.id,
                detail=reason.strip() if reason else None,
            )
            return self._serialize_assignment(Assignment(rec.id))

    def return_asset_assignment(
        self,
        db_name: str,
        user_id: int,
        company_id: int,
        *,
        assignment_id: int,
        return_date: date,
        actor_subject: str,
        location_id: int | None = None,
        notes: str | None = None,
    ) -> dict[str, Any]:
        with self._tx(
            db_name, user_id, company_id=company_id, readonly=False, check_access=True
        ) as (tx, pool):
            Asset = pool.get("inqilab.asset")
            Location = pool.get("stock.location")
            Assignment = pool.get("inqilab.asset.assignment")
            found = Assignment.search(
                [("id", "=", assignment_id), ("company", "=", company_id)]
            )
            if not found:
                raise BffNotFoundError("Asset assignment not found in active company")
            rec = found[0]
            tx.database.lock_records(tx.connection, Asset._table, [rec.asset.id])
            rec = Assignment(rec.id)
            if rec.state != "active":
                raise BffValidationError(
                    f"Cannot return assignment in state '{rec.state}'"
                )
            updates: dict[str, Any] = {
                "return_date": return_date,
                "executed_by": user_id,
                "executed_by_subject": actor_subject,
            }
            if notes is not None:
                updates["notes"] = notes.strip()
            if location_id is not None:
                locs = Location.search([("id", "=", location_id)])
                if not locs or locs[0].type not in ("warehouse", "storage"):
                    raise BffValidationError(
                        "Return location must be a valid warehouse or storage location"
                    )
                updates["location"] = location_id
                Asset.write([rec.asset], {"location": location_id})
            with tx.set_context(_allow_assignment_state=True, _skip_asset_audit=True):
                Assignment.write([rec], updates)
                Assignment.return_asset([rec])
            self._write_asset_audit(
                pool,
                company_id=company_id,
                asset_id=rec.asset.id,
                event_type="assignment_returned",
                user_id=user_id,
                actor_subject=actor_subject,
                assignment_id=rec.id,
                detail=f"return_date={return_date.isoformat()}",
            )
            return self._serialize_assignment(Assignment(rec.id))

    def list_asset_transfers(
        self,
        db_name: str,
        user_id: int,
        company_id: int,
        *,
        asset_id: int,
        offset: int = 0,
        limit: int = 50,
    ) -> dict[str, Any]:
        safe_limit = max(1, min(limit, 200))
        safe_offset = max(0, offset)
        with self._tx(
            db_name, user_id, company_id=company_id, readonly=True, check_access=True
        ) as (_, pool):
            Asset = pool.get("inqilab.asset")
            if not Asset.search([("id", "=", asset_id), ("company", "=", company_id)]):
                raise BffNotFoundError("Physical asset not found in active company")
            Transfer = pool.get("inqilab.asset.transfer")
            domain = [("asset", "=", asset_id), ("company", "=", company_id)]
            total = Transfer.search_count(domain)
            rows = Transfer.search(
                domain, offset=safe_offset, limit=safe_limit, order=[("id", "DESC")]
            )
            return {
                "total": total,
                "offset": safe_offset,
                "limit": safe_limit,
                "items": [self._serialize_transfer(r) for r in rows],
            }

    def request_asset_transfer(
        self,
        db_name: str,
        user_id: int,
        company_id: int,
        *,
        asset_id: int,
        to_employee_id: int | None = None,
        to_location_id: int | None = None,
        effective_date: date,
        reason: str | None = None,
        actor_subject: str,
        auto_approve: bool = False,
    ) -> dict[str, Any]:
        if to_employee_id is None and to_location_id is None:
            raise BffValidationError(
                "Transfer must specify to_employee_id, to_location_id, or both"
            )
        with self._tx(
            db_name, user_id, company_id=company_id, readonly=False, check_access=True
        ) as (tx, pool):
            Asset = pool.get("inqilab.asset")
            Employee = pool.get("company.employee")
            Location = pool.get("stock.location")
            Assignment = pool.get("inqilab.asset.assignment")
            Transfer = pool.get("inqilab.asset.transfer")

            found_assets = Asset.search([("id", "=", asset_id), ("company", "=", company_id)])
            if not found_assets:
                raise BffNotFoundError("Physical asset not found in active company")
            asset = found_assets[0]
            tx.database.lock_records(tx.connection, Asset._table, [asset.id])
            asset = Asset(asset.id)
            if asset.status in ("retired", "disposed"):
                raise BffValidationError(
                    f"Cannot transfer asset in status '{asset.status}'"
                )

            if Transfer.search([("asset", "=", asset.id), ("state", "=", "pending")]):
                raise BffValidationError(
                    "Asset already has a pending transfer request"
                )
            Maintenance = pool.get("inqilab.asset.maintenance")
            if Maintenance.search(
                [("asset", "=", asset.id), ("state", "in", ["approved", "in_progress"])],
                limit=1,
            ):
                raise BffValidationError(
                    "Asset is undergoing maintenance and cannot be transferred"
                )

            if to_employee_id is not None:
                emps = Employee.search(
                    [("id", "=", to_employee_id), ("company", "=", company_id)]
                )
                if not emps:
                    raise BffValidationError(
                        "Target employee not found in active company"
                    )

            if to_location_id is not None:
                locs = Location.search([("id", "=", to_location_id)])
                if not locs or locs[0].type not in ("warehouse", "storage"):
                    raise BffValidationError(
                        "Target location must be a valid warehouse or storage location"
                    )

            active_assignments = Assignment.search(
                [("asset", "=", asset.id), ("state", "=", "active")], limit=1
            )
            from_emp_id = active_assignments[0].employee.id if active_assignments else None

            if to_employee_id is not None and to_location_id is not None:
                t_type = "both"
            elif to_employee_id is not None:
                t_type = "employee"
            else:
                t_type = "location"

            with tx.set_context(_skip_asset_audit=True):
                (rec,) = Transfer.create(
                    [
                        {
                            "company": company_id,
                            "asset": asset.id,
                            "transfer_type": t_type,
                            "from_employee": from_emp_id,
                            "to_employee": to_employee_id,
                            "from_location": asset.location.id,
                            "to_location": to_location_id,
                            "effective_date": effective_date,
                            "reason": reason.strip() if reason else None,
                            "requested_by": user_id,
                            "requested_by_subject": actor_subject,
                        }
                    ]
                )
            self._write_asset_audit(
                pool,
                company_id=company_id,
                asset_id=asset.id,
                event_type="transfer_requested",
                user_id=user_id,
                actor_subject=actor_subject,
                transfer_id=rec.id,
                detail=f"type={t_type};to_employee={to_employee_id};to_location={to_location_id}",
            )

            if auto_approve:
                with tx.set_context(_allow_transfer_state=True, _skip_asset_audit=True):
                    Transfer.write(
                        [rec],
                        {
                            "approved_by": user_id,
                            "approved_by_subject": actor_subject,
                            "executed_by": user_id,
                            "executed_by_subject": actor_subject,
                        },
                    )
                    Transfer.approve([rec])
                self._write_asset_audit(
                    pool,
                    company_id=company_id,
                    asset_id=asset.id,
                    event_type="transfer_approved",
                    user_id=user_id,
                    actor_subject=actor_subject,
                    transfer_id=rec.id,
                    detail=f"type={t_type};to_employee={to_employee_id};to_location={to_location_id}",
                )
                rec = Transfer(rec.id)

            return self._serialize_transfer(rec)

    def approve_asset_transfer(
        self,
        db_name: str,
        user_id: int,
        company_id: int,
        *,
        transfer_id: int,
        actor_subject: str,
    ) -> dict[str, Any]:
        with self._tx(
            db_name, user_id, company_id=company_id, readonly=False, check_access=True
        ) as (tx, pool):
            Asset = pool.get("inqilab.asset")
            Transfer = pool.get("inqilab.asset.transfer")
            found = Transfer.search(
                [("id", "=", transfer_id), ("company", "=", company_id)]
            )
            if not found:
                raise BffNotFoundError("Asset transfer not found in active company")
            rec = found[0]
            tx.database.lock_records(tx.connection, Asset._table, [rec.asset.id])
            rec = Transfer(rec.id)
            if rec.state != "pending":
                raise BffValidationError(
                    f"Cannot approve transfer in state '{rec.state}'"
                )
            with tx.set_context(_allow_transfer_state=True, _skip_asset_audit=True):
                Transfer.write(
                    [rec],
                    {
                        "approved_by": user_id,
                        "approved_by_subject": actor_subject,
                        "executed_by": user_id,
                        "executed_by_subject": actor_subject,
                    },
                )
                Transfer.approve([rec])
            self._write_asset_audit(
                pool,
                company_id=company_id,
                asset_id=rec.asset.id,
                event_type="transfer_approved",
                user_id=user_id,
                actor_subject=actor_subject,
                transfer_id=rec.id,
                detail=f"type={rec.transfer_type}",
            )
            return self._serialize_transfer(Transfer(rec.id))

    def reject_asset_transfer(
        self,
        db_name: str,
        user_id: int,
        company_id: int,
        *,
        transfer_id: int,
        actor_subject: str,
        reason: str | None = None,
    ) -> dict[str, Any]:
        with self._tx(
            db_name, user_id, company_id=company_id, readonly=False, check_access=True
        ) as (tx, pool):
            Asset = pool.get("inqilab.asset")
            Transfer = pool.get("inqilab.asset.transfer")
            found = Transfer.search(
                [("id", "=", transfer_id), ("company", "=", company_id)]
            )
            if not found:
                raise BffNotFoundError("Asset transfer not found in active company")
            rec = found[0]
            tx.database.lock_records(tx.connection, Asset._table, [rec.asset.id])
            rec = Transfer(rec.id)
            if rec.state != "pending":
                raise BffValidationError(
                    f"Cannot reject transfer in state '{rec.state}'"
                )
            with tx.set_context(_allow_transfer_state=True, _skip_asset_audit=True):
                Transfer.write(
                    [rec],
                    {
                        "approved_by": user_id,
                        "approved_by_subject": actor_subject,
                        "rejection_reason": reason.strip() if reason else None,
                    },
                )
                Transfer.reject([rec])
            self._write_asset_audit(
                pool,
                company_id=company_id,
                asset_id=rec.asset.id,
                event_type="transfer_rejected",
                user_id=user_id,
                actor_subject=actor_subject,
                transfer_id=rec.id,
                detail=reason.strip() if reason else None,
            )
            return self._serialize_transfer(Transfer(rec.id))

    def get_asset_history(
        self,
        db_name: str,
        user_id: int,
        company_id: int,
        *,
        asset_id: int,
        offset: int = 0,
        limit: int = 100,
    ) -> dict[str, Any]:
        safe_limit = max(1, min(limit, 200))
        safe_offset = max(0, offset)
        with self._tx(
            db_name, user_id, company_id=company_id, readonly=True, check_access=True
        ) as (_, pool):
            Asset = pool.get("inqilab.asset")
            found = Asset.search([("id", "=", asset_id), ("company", "=", company_id)])
            if not found:
                raise BffNotFoundError("Physical asset not found in active company")
            Assignment = pool.get("inqilab.asset.assignment")
            Transfer = pool.get("inqilab.asset.transfer")
            Maintenance = pool.get("inqilab.asset.maintenance")
            Audit = pool.get("inqilab.asset.audit")

            assignments = Assignment.search(
                [("asset", "=", asset_id), ("company", "=", company_id)],
                order=[("id", "DESC")],
            )
            transfers = Transfer.search(
                [("asset", "=", asset_id), ("company", "=", company_id)],
                order=[("id", "DESC")],
            )
            maintenance = Maintenance.search(
                [("asset", "=", asset_id), ("company", "=", company_id)],
                order=[("id", "DESC")],
            )
            audits = Audit.search(
                [("asset", "=", asset_id), ("company", "=", company_id)],
                offset=safe_offset,
                limit=safe_limit,
                order=[("id", "DESC")],
            )
            return {
                "asset": self._serialize_asset(found[0]),
                "assignments": [self._serialize_assignment(a) for a in assignments],
                "transfers": [self._serialize_transfer(t) for t in transfers],
                "maintenance": [self._serialize_maintenance(m) for m in maintenance],
                "audit_events": [self._serialize_asset_audit(e) for e in audits],
            }

    def list_asset_audit_events(
        self,
        db_name: str,
        user_id: int,
        *,
        company_id: int | None = None,
        asset_id: int | None = None,
        event_type: str | None = None,
        occurred_from: datetime | None = None,
        occurred_to: datetime | None = None,
        offset: int = 0,
        limit: int = 50,
    ) -> dict[str, Any]:
        """Read-only, deterministically ordered query over persistent inqilab.asset.audit."""
        from datetime import timezone as _tz

        safe_limit = max(1, min(int(limit), 200))
        safe_offset = max(0, int(offset))
        domain: list[Any] = []
        if company_id is not None:
            domain.append(("company", "=", int(company_id)))
        if asset_id is not None:
            domain.append(("asset", "=", int(asset_id)))
        if event_type:
            domain.append(("event_type", "=", event_type.strip()))
        if occurred_from is not None:
            dt_from = (
                occurred_from.astimezone(_tz.utc).replace(tzinfo=None)
                if occurred_from.tzinfo is not None
                else occurred_from
            )
            domain.append(("occurred_at", ">=", dt_from))
        if occurred_to is not None:
            dt_to = (
                occurred_to.astimezone(_tz.utc).replace(tzinfo=None)
                if occurred_to.tzinfo is not None
                else occurred_to
            )
            domain.append(("occurred_at", "<=", dt_to))

        with self._tx(
            db_name, user_id, company_id=company_id, readonly=True, check_access=True
        ) as (_, pool):
            Audit = pool.get("inqilab.asset.audit")
            total = Audit.search_count(domain)
            records = Audit.search(
                domain,
                offset=safe_offset,
                limit=safe_limit,
                order=[("occurred_at", "DESC"), ("id", "DESC")],
            )
            items = []
            for rec in records:
                item = self._serialize_asset_audit(rec)
                item["company_id"] = rec.company.id if rec.company else None
                items.append(item)
            return {
                "items": items,
                "total": total,
                "offset": safe_offset,
                "limit": safe_limit,
            }


    # ------------------------------------------------------------------
    # Physical Asset Maintenance (M2-1.4 — operational cost only, no GL)
    # ------------------------------------------------------------------
    @staticmethod
    def _serialize_maintenance(rec: Any) -> dict[str, Any]:
        return {
            "id": rec.id,
            "company_id": rec.company.id,
            "asset_id": rec.asset.id,
            "asset_code": rec.asset.asset_code,
            "maintenance_type": rec.maintenance_type,
            "title": rec.title,
            "description": rec.description,
            "service_provider": (
                {"id": rec.service_provider.id, "name": rec.service_provider.rec_name}
                if rec.service_provider
                else None
            ),
            "technician_employee": (
                {"id": rec.technician_employee.id, "name": rec.technician_employee.rec_name}
                if rec.technician_employee
                else None
            ),
            "technician_name": rec.technician_name,
            "location": {
                "id": rec.location.id,
                "name": rec.location.rec_name,
                "type": rec.location.type,
            },
            "start_date": rec.start_date.isoformat(),
            "expected_completion_date": (
                rec.expected_completion_date.isoformat()
                if rec.expected_completion_date
                else None
            ),
            "actual_completion_date": (
                rec.actual_completion_date.isoformat()
                if rec.actual_completion_date
                else None
            ),
            "operational_cost": str(rec.operational_cost) if rec.operational_cost is not None else None,
            "currency": rec.currency.code if rec.currency else None,
            "notes": rec.notes,
            "rejection_reason": rec.rejection_reason,
            "cancellation_reason": rec.cancellation_reason,
            "requested_by": rec.requested_by_subject,
            "approved_by": rec.approved_by_subject,
            "executed_by": rec.executed_by_subject,
            "state": rec.state,
        }

    def list_asset_maintenance(
        self,
        db_name: str,
        user_id: int,
        company_id: int,
        *,
        asset_id: int,
        offset: int = 0,
        limit: int = 50,
    ) -> dict[str, Any]:
        safe_limit = max(1, min(limit, 200))
        safe_offset = max(0, offset)
        with self._tx(
            db_name, user_id, company_id=company_id, readonly=True, check_access=True
        ) as (_, pool):
            Asset = pool.get("inqilab.asset")
            if not Asset.search([("id", "=", asset_id), ("company", "=", company_id)]):
                raise BffNotFoundError("Physical asset not found in active company")
            Maintenance = pool.get("inqilab.asset.maintenance")
            domain = [("asset", "=", asset_id), ("company", "=", company_id)]
            total = Maintenance.search_count(domain)
            rows = Maintenance.search(
                domain, offset=safe_offset, limit=safe_limit, order=[("id", "DESC")]
            )
            return {
                "total": total,
                "offset": safe_offset,
                "limit": safe_limit,
                "items": [self._serialize_maintenance(r) for r in rows],
            }

    def get_asset_maintenance(
        self,
        db_name: str,
        user_id: int,
        company_id: int,
        *,
        maintenance_id: int,
    ) -> dict[str, Any]:
        with self._tx(
            db_name, user_id, company_id=company_id, readonly=True, check_access=True
        ) as (_, pool):
            Maintenance = pool.get("inqilab.asset.maintenance")
            found = Maintenance.search(
                [("id", "=", maintenance_id), ("company", "=", company_id)]
            )
            if not found:
                raise BffNotFoundError("Asset maintenance record not found in active company")
            return self._serialize_maintenance(found[0])

    def request_asset_maintenance(
        self,
        db_name: str,
        user_id: int,
        company_id: int,
        *,
        asset_id: int,
        maintenance_type: str,
        title: str,
        start_date: date,
        expected_completion_date: date | None = None,
        description: str | None = None,
        service_provider_id: int | None = None,
        technician_employee_id: int | None = None,
        technician_name: str | None = None,
        location_id: int | None = None,
        operational_cost: Decimal | None = None,
        notes: str | None = None,
        actor_subject: str,
    ) -> dict[str, Any]:
        with self._tx(
            db_name, user_id, company_id=company_id, readonly=False, check_access=True
        ) as (tx, pool):
            Asset = pool.get("inqilab.asset")
            Company = pool.get("company.company")
            Party = pool.get("party.party")
            Employee = pool.get("company.employee")
            Location = pool.get("stock.location")
            Maintenance = pool.get("inqilab.asset.maintenance")

            found_assets = Asset.search([("id", "=", asset_id), ("company", "=", company_id)])
            if not found_assets:
                raise BffNotFoundError("Physical asset not found in active company")
            asset = found_assets[0]
            tx.database.lock_records(tx.connection, Asset._table, [asset.id])
            asset = Asset(asset.id)
            if asset.status in ("retired", "disposed"):
                raise BffValidationError(
                    f"Cannot request maintenance for asset in status '{asset.status}'"
                )

            if Maintenance.search(
                [("asset", "=", asset.id), ("state", "in", ["pending", "approved", "in_progress"])],
                limit=1,
            ):
                raise BffValidationError(
                    "Asset already has an active or pending maintenance request"
                )

            if service_provider_id is not None:
                parties = Party.search([("id", "=", service_provider_id)])
                if not parties:
                    raise BffValidationError("Service provider party not found")

            if technician_employee_id is not None:
                emps = Employee.search(
                    [("id", "=", technician_employee_id), ("company", "=", company_id)]
                )
                if not emps:
                    raise BffValidationError(
                        "Technician employee not found in active company"
                    )

            target_loc_id = location_id if location_id is not None else asset.location.id
            locs = Location.search([("id", "=", target_loc_id)])
            if not locs or locs[0].type not in ("warehouse", "storage"):
                raise BffValidationError(
                    "Maintenance location must be a valid warehouse or storage location"
                )

            comp = Company(company_id)
            with tx.set_context(_skip_asset_audit=True):
                (rec,) = Maintenance.create(
                    [
                        {
                            "company": company_id,
                            "asset": asset.id,
                            "maintenance_type": maintenance_type,
                            "title": title.strip(),
                            "description": description.strip() if description else None,
                            "service_provider": service_provider_id,
                            "technician_employee": technician_employee_id,
                            "technician_name": technician_name.strip() if technician_name else None,
                            "location": target_loc_id,
                            "start_date": start_date,
                            "expected_completion_date": expected_completion_date,
                            "operational_cost": operational_cost,
                            "currency": comp.currency.id if comp.currency else None,
                            "notes": notes.strip() if notes else None,
                            "requested_by": user_id,
                            "requested_by_subject": actor_subject,
                        }
                    ]
                )
            self._write_asset_audit(
                pool,
                company_id=company_id,
                asset_id=asset.id,
                event_type="maintenance_requested",
                user_id=user_id,
                actor_subject=actor_subject,
                maintenance_id=rec.id,
                detail=f"type={maintenance_type};title={rec.title}",
            )
            return self._serialize_maintenance(rec)

    def approve_asset_maintenance(
        self,
        db_name: str,
        user_id: int,
        company_id: int,
        *,
        maintenance_id: int,
        actor_subject: str,
    ) -> dict[str, Any]:
        with self._tx(
            db_name, user_id, company_id=company_id, readonly=False, check_access=True
        ) as (tx, pool):
            Asset = pool.get("inqilab.asset")
            Maintenance = pool.get("inqilab.asset.maintenance")
            found = Maintenance.search(
                [("id", "=", maintenance_id), ("company", "=", company_id)]
            )
            if not found:
                raise BffNotFoundError("Asset maintenance record not found in active company")
            rec = found[0]
            tx.database.lock_records(tx.connection, Asset._table, [rec.asset.id])
            rec = Maintenance(rec.id)
            if rec.state != "pending":
                raise BffValidationError(
                    f"Cannot approve maintenance in state '{rec.state}'"
                )
            with tx.set_context(_allow_maintenance_state=True, _skip_asset_audit=True):
                Maintenance.write(
                    [rec],
                    {
                        "approved_by": user_id,
                        "approved_by_subject": actor_subject,
                    },
                )
                Maintenance.approve([rec])
            self._write_asset_audit(
                pool,
                company_id=company_id,
                asset_id=rec.asset.id,
                event_type="maintenance_approved",
                user_id=user_id,
                actor_subject=actor_subject,
                maintenance_id=rec.id,
            )
            return self._serialize_maintenance(Maintenance(rec.id))

    def reject_asset_maintenance(
        self,
        db_name: str,
        user_id: int,
        company_id: int,
        *,
        maintenance_id: int,
        actor_subject: str,
        reason: str | None = None,
    ) -> dict[str, Any]:
        with self._tx(
            db_name, user_id, company_id=company_id, readonly=False, check_access=True
        ) as (tx, pool):
            Asset = pool.get("inqilab.asset")
            Maintenance = pool.get("inqilab.asset.maintenance")
            found = Maintenance.search(
                [("id", "=", maintenance_id), ("company", "=", company_id)]
            )
            if not found:
                raise BffNotFoundError("Asset maintenance record not found in active company")
            rec = found[0]
            tx.database.lock_records(tx.connection, Asset._table, [rec.asset.id])
            rec = Maintenance(rec.id)
            if rec.state != "pending":
                raise BffValidationError(
                    f"Cannot reject maintenance in state '{rec.state}'"
                )
            with tx.set_context(_allow_maintenance_state=True, _skip_asset_audit=True):
                Maintenance.write(
                    [rec],
                    {
                        "approved_by": user_id,
                        "approved_by_subject": actor_subject,
                        "rejection_reason": reason.strip() if reason else None,
                    },
                )
                Maintenance.reject([rec])
            self._write_asset_audit(
                pool,
                company_id=company_id,
                asset_id=rec.asset.id,
                event_type="maintenance_rejected",
                user_id=user_id,
                actor_subject=actor_subject,
                maintenance_id=rec.id,
                detail=reason.strip() if reason else None,
            )
            return self._serialize_maintenance(Maintenance(rec.id))

    def start_asset_maintenance(
        self,
        db_name: str,
        user_id: int,
        company_id: int,
        *,
        maintenance_id: int,
        actor_subject: str,
        start_date: date | None = None,
        service_provider_id: int | None = None,
        technician_employee_id: int | None = None,
        technician_name: str | None = None,
    ) -> dict[str, Any]:
        with self._tx(
            db_name, user_id, company_id=company_id, readonly=False, check_access=True
        ) as (tx, pool):
            Asset = pool.get("inqilab.asset")
            Party = pool.get("party.party")
            Employee = pool.get("company.employee")
            Maintenance = pool.get("inqilab.asset.maintenance")
            found = Maintenance.search(
                [("id", "=", maintenance_id), ("company", "=", company_id)]
            )
            if not found:
                raise BffNotFoundError("Asset maintenance record not found in active company")
            rec = found[0]
            tx.database.lock_records(tx.connection, Asset._table, [rec.asset.id])
            rec = Maintenance(rec.id)
            if rec.state != "approved":
                raise BffValidationError(
                    f"Cannot start maintenance in state '{rec.state}'"
                )
            updates: dict[str, Any] = {
                "executed_by": user_id,
                "executed_by_subject": actor_subject,
            }
            if start_date is not None:
                updates["start_date"] = start_date
            if service_provider_id is not None:
                if not Party.search([("id", "=", service_provider_id)]):
                    raise BffValidationError("Service provider party not found")
                updates["service_provider"] = service_provider_id
            if technician_employee_id is not None:
                if not Employee.search(
                    [("id", "=", technician_employee_id), ("company", "=", company_id)]
                ):
                    raise BffValidationError(
                        "Technician employee not found in active company"
                    )
                updates["technician_employee"] = technician_employee_id
            if technician_name is not None:
                updates["technician_name"] = technician_name.strip()

            with tx.set_context(_allow_maintenance_state=True, _skip_asset_audit=True):
                Maintenance.write([rec], updates)
                Maintenance.start([rec])
            self._write_asset_audit(
                pool,
                company_id=company_id,
                asset_id=rec.asset.id,
                event_type="maintenance_started",
                user_id=user_id,
                actor_subject=actor_subject,
                maintenance_id=rec.id,
            )
            return self._serialize_maintenance(Maintenance(rec.id))

    def complete_asset_maintenance(
        self,
        db_name: str,
        user_id: int,
        company_id: int,
        *,
        maintenance_id: int,
        actual_completion_date: date,
        actor_subject: str,
        operational_cost: Decimal | None = None,
        notes: str | None = None,
    ) -> dict[str, Any]:
        with self._tx(
            db_name, user_id, company_id=company_id, readonly=False, check_access=True
        ) as (tx, pool):
            Asset = pool.get("inqilab.asset")
            Maintenance = pool.get("inqilab.asset.maintenance")
            found = Maintenance.search(
                [("id", "=", maintenance_id), ("company", "=", company_id)]
            )
            if not found:
                raise BffNotFoundError("Asset maintenance record not found in active company")
            rec = found[0]
            tx.database.lock_records(tx.connection, Asset._table, [rec.asset.id])
            rec = Maintenance(rec.id)
            if rec.state != "in_progress":
                raise BffValidationError(
                    f"Cannot complete maintenance in state '{rec.state}'"
                )
            updates: dict[str, Any] = {
                "actual_completion_date": actual_completion_date,
                "executed_by": user_id,
                "executed_by_subject": actor_subject,
            }
            if operational_cost is not None:
                updates["operational_cost"] = operational_cost
            if notes is not None:
                updates["notes"] = notes.strip()
            with tx.set_context(_allow_maintenance_state=True, _skip_asset_audit=True):
                Maintenance.write([rec], updates)
                Maintenance.complete([rec])
            self._write_asset_audit(
                pool,
                company_id=company_id,
                asset_id=rec.asset.id,
                event_type="maintenance_completed",
                user_id=user_id,
                actor_subject=actor_subject,
                maintenance_id=rec.id,
                detail=f"actual_completion_date={actual_completion_date.isoformat()};operational_cost={operational_cost}",
            )
            return self._serialize_maintenance(Maintenance(rec.id))

    def cancel_asset_maintenance(
        self,
        db_name: str,
        user_id: int,
        company_id: int,
        *,
        maintenance_id: int,
        actor_subject: str,
        reason: str | None = None,
    ) -> dict[str, Any]:
        with self._tx(
            db_name, user_id, company_id=company_id, readonly=False, check_access=True
        ) as (tx, pool):
            Asset = pool.get("inqilab.asset")
            Maintenance = pool.get("inqilab.asset.maintenance")
            found = Maintenance.search(
                [("id", "=", maintenance_id), ("company", "=", company_id)]
            )
            if not found:
                raise BffNotFoundError("Asset maintenance record not found in active company")
            rec = found[0]
            tx.database.lock_records(tx.connection, Asset._table, [rec.asset.id])
            rec = Maintenance(rec.id)
            if rec.state not in ("pending", "approved"):
                raise BffValidationError(
                    f"Cannot cancel maintenance in state '{rec.state}'"
                )
            with tx.set_context(_allow_maintenance_state=True, _skip_asset_audit=True):
                Maintenance.write(
                    [rec],
                    {
                        "executed_by": user_id,
                        "executed_by_subject": actor_subject,
                        "cancellation_reason": reason.strip() if reason else None,
                    },
                )
                Maintenance.cancel([rec])
            self._write_asset_audit(
                pool,
                company_id=company_id,
                asset_id=rec.asset.id,
                event_type="maintenance_cancelled",
                user_id=user_id,
                actor_subject=actor_subject,
                maintenance_id=rec.id,
                detail=reason.strip() if reason else None,
            )
            return self._serialize_maintenance(Maintenance(rec.id))


    # ------------------------------------------------------------------
    # Physical Asset Reports & Exports (M2-1.5 — MOD-04, read-only)
    # ------------------------------------------------------------------
    def run_asset_report(
        self,
        db_name: str,
        user_id: int,
        company_id: int,
        *,
        report_key: str,
        filters: dict[str, Any],
    ) -> dict[str, Any]:
        from .asset_reports import REPORT_RUNNERS

        runner = REPORT_RUNNERS.get(report_key)
        if runner is None:
            raise BffNotFoundError(f"Unknown asset report '{report_key}'")

        clean_filters = {k: v for k, v in filters.items() if v is not None}
        with self._tx(
            db_name, user_id, company_id=company_id, readonly=True, check_access=True
        ) as (tx, _):
            cursor = tx.connection.cursor()
            return runner(cursor, company_id, **clean_filters)

    def export_asset_report(
        self,
        db_name: str,
        user_id: int,
        company_id: int,
        *,
        report_key: str,
        export_format: str,
        filters: dict[str, Any],
    ) -> tuple[bytes, str, str]:
        from .asset_reports import (
            MAX_EXPORT_ROWS,
            REPORT_RUNNERS,
            render_csv,
            render_pdf,
            render_xlsx,
        )

        fmt = export_format.lower().strip()
        if fmt not in ("csv", "xlsx", "pdf"):
            raise BffValidationError("Export format must be 'csv', 'xlsx', or 'pdf'")
        runner = REPORT_RUNNERS.get(report_key)
        if runner is None:
            raise BffNotFoundError(f"Unknown asset report '{report_key}'")

        clean_filters = {k: v for k, v in filters.items() if v is not None}
        clean_filters["offset"] = 0
        # Export uses bounded MAX_EXPORT_ROWS; temporarily bypass page clamp by paging
        with self._tx(
            db_name, user_id, company_id=company_id, readonly=True, check_access=True
        ) as (tx, _):
            cursor = tx.connection.cursor()
            all_items: list[dict[str, Any]] = []
            columns: list[str] = []
            page_offset = 0
            while len(all_items) < MAX_EXPORT_ROWS:
                clean_filters["offset"] = page_offset
                clean_filters["limit"] = 200
                page = runner(cursor, company_id, **clean_filters)
                if not columns:
                    columns = page["columns"]
                batch = page["items"]
                if not batch:
                    break
                remaining = MAX_EXPORT_ROWS - len(all_items)
                all_items.extend(batch[:remaining])
                if len(batch) < 200:
                    break
                page_offset += 200

        if fmt == "csv":
            return (
                render_csv(columns, all_items),
                "text/csv; charset=utf-8",
                f"asset-{report_key}.csv",
            )
        if fmt == "pdf":
            return (
                render_pdf(
                    f"Inqilab Asset Report: {report_key}",
                    columns,
                    all_items,
                    company_label=f"Company #{company_id}",
                ),
                "application/pdf",
                f"asset-{report_key}.pdf",
            )
        return (
            render_xlsx(report_key, columns, all_items),
            "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            f"asset-{report_key}.xlsx",
        )


    # ------------------------------------------------------------------
    # Physical Asset Attachments (M2-1.6 — private storage + metadata)
    # ------------------------------------------------------------------
    @staticmethod
    def _serialize_attachment(rec: Any) -> dict[str, Any]:
        return {
            "id": rec.id,
            "company_id": rec.company.id,
            "tenant_id": rec.tenant_id,
            "asset_id": rec.asset.id,
            "asset_code": rec.asset.asset_code,
            "maintenance_id": rec.maintenance.id if rec.maintenance else None,
            "category": rec.category,
            "original_filename": rec.original_filename,
            "storage_object_key": rec.storage_object_key,
            "mime_type": rec.mime_type,
            "file_size": rec.file_size,
            "sha256_checksum": rec.sha256_checksum,
            "uploaded_by": rec.uploaded_by_subject,
            "uploaded_at": rec.uploaded_at.isoformat() if rec.uploaded_at else None,
            "deleted_by": rec.deleted_by_subject,
            "deleted_at": rec.deleted_at.isoformat() if rec.deleted_at else None,
            "deletion_reason": rec.deletion_reason,
            "state": rec.state,
        }

    def create_asset_attachment(
        self,
        db_name: str,
        user_id: int,
        company_id: int,
        *,
        tenant_id: str,
        asset_id: int,
        maintenance_id: int | None,
        category: str,
        filename: str | None,
        content_type: str | None,
        data: bytes,
        actor_subject: str,
        storage_backend: Any,
        max_upload_bytes: int,
    ) -> dict[str, Any]:
        from datetime import timezone as _tz

        from .asset_storage import (
            AssetStorageValidationError,
            generate_object_key,
            validate_and_prepare_upload,
        )

        allowed_categories = {
            "photo",
            "supporting_document",
            "purchase_invoice",
            "maintenance_attachment",
        }
        if category not in allowed_categories:
            raise BffValidationError(f"Unsupported attachment category '{category}'")

        try:
            safe_name, mime, ext, sha256_hex = validate_and_prepare_upload(
                filename=filename,
                content_type=content_type,
                data=data,
                max_upload_bytes=max_upload_bytes,
            )
        except AssetStorageValidationError as exc:
            raise BffValidationError(str(exc)) from exc

        object_key = generate_object_key(tenant_id, company_id, asset_id, ext)
        uploaded_to_storage = False

        try:
            with self._tx(
                db_name, user_id, company_id=company_id, readonly=False, check_access=True
            ) as (_, pool):
                Asset = pool.get("inqilab.asset")
                Maintenance = pool.get("inqilab.asset.maintenance")
                Attachment = pool.get("inqilab.asset.attachment")

                found_assets = Asset.search(
                    [("id", "=", asset_id), ("company", "=", company_id)]
                )
                if not found_assets:
                    raise BffNotFoundError("Physical asset not found in active company")
                asset = found_assets[0]

                if maintenance_id is not None:
                    found_maint = Maintenance.search(
                        [("id", "=", maintenance_id), ("company", "=", company_id)]
                    )
                    if not found_maint or found_maint[0].asset.id != asset.id:
                        raise BffValidationError(
                            "Maintenance record not found for this asset in active company"
                        )

                storage_backend.put_bytes(object_key, data, mime)
                uploaded_to_storage = True

                now_utc = datetime.now(_tz.utc).replace(tzinfo=None)
                (rec,) = Attachment.create(
                    [
                        {
                            "company": company_id,
                            "tenant_id": tenant_id,
                            "asset": asset.id,
                            "maintenance": maintenance_id,
                            "category": category,
                            "original_filename": safe_name,
                            "storage_object_key": object_key,
                            "mime_type": mime,
                            "file_size": len(data),
                            "sha256_checksum": sha256_hex,
                            "uploaded_by": user_id,
                            "uploaded_by_subject": actor_subject,
                            "uploaded_at": now_utc,
                        }
                    ]
                )
                self._write_asset_audit(
                    pool,
                    company_id=company_id,
                    asset_id=asset.id,
                    event_type="attachment_uploaded",
                    user_id=user_id,
                    actor_subject=actor_subject,
                    maintenance_id=maintenance_id,
                    attachment_id=rec.id,
                    detail=f"category={category};filename={safe_name};size={len(data)}",
                )
                return self._serialize_attachment(rec)
        except Exception:
            if uploaded_to_storage:
                try:
                    storage_backend.delete_object(object_key)
                except Exception as cleanup_exc:
                    from uuid import uuid4

                    from .security import emit_audit_event

                    emit_audit_event(
                        event_type="asset_attachment_orphan_cleanup_failed",
                        outcome="error",
                        correlation_id=str(uuid4()),
                        subject=actor_subject,
                        tenant_id=tenant_id,
                        detail={
                            "asset_id": str(asset_id),
                            "company_id": str(company_id),
                            "object_key": object_key,
                            "error": str(cleanup_exc),
                        },
                    )
            raise

    def list_asset_attachments(
        self,
        db_name: str,
        user_id: int,
        company_id: int,
        *,
        tenant_id: str,
        asset_id: int,
        include_archived: bool = False,
        offset: int = 0,
        limit: int = 50,
    ) -> dict[str, Any]:
        safe_limit = max(1, min(limit, 200))
        safe_offset = max(0, offset)
        with self._tx(
            db_name, user_id, company_id=company_id, readonly=True, check_access=True
        ) as (_, pool):
            Asset = pool.get("inqilab.asset")
            if not Asset.search([("id", "=", asset_id), ("company", "=", company_id)]):
                raise BffNotFoundError("Physical asset not found in active company")
            Attachment = pool.get("inqilab.asset.attachment")
            states = ["active", "archived"] if include_archived else ["active"]
            domain = [
                ("asset", "=", asset_id),
                ("company", "=", company_id),
                ("tenant_id", "=", tenant_id),
                ("state", "in", states),
            ]
            total = Attachment.search_count(domain)
            rows = Attachment.search(
                domain, offset=safe_offset, limit=safe_limit, order=[("id", "DESC")]
            )
            return {
                "total": total,
                "offset": safe_offset,
                "limit": safe_limit,
                "items": [self._serialize_attachment(r) for r in rows],
            }

    def list_maintenance_attachments(
        self,
        db_name: str,
        user_id: int,
        company_id: int,
        *,
        tenant_id: str,
        maintenance_id: int,
        offset: int = 0,
        limit: int = 50,
    ) -> dict[str, Any]:
        safe_limit = max(1, min(limit, 200))
        safe_offset = max(0, offset)
        with self._tx(
            db_name, user_id, company_id=company_id, readonly=True, check_access=True
        ) as (_, pool):
            Maintenance = pool.get("inqilab.asset.maintenance")
            if not Maintenance.search(
                [("id", "=", maintenance_id), ("company", "=", company_id)]
            ):
                raise BffNotFoundError("Asset maintenance record not found in active company")
            Attachment = pool.get("inqilab.asset.attachment")
            domain = [
                ("maintenance", "=", maintenance_id),
                ("company", "=", company_id),
                ("tenant_id", "=", tenant_id),
                ("state", "in", ["active", "archived"]),
            ]
            total = Attachment.search_count(domain)
            rows = Attachment.search(
                domain, offset=safe_offset, limit=safe_limit, order=[("id", "DESC")]
            )
            return {
                "total": total,
                "offset": safe_offset,
                "limit": safe_limit,
                "items": [self._serialize_attachment(r) for r in rows],
            }

    def get_asset_attachment(
        self,
        db_name: str,
        user_id: int,
        company_id: int,
        *,
        tenant_id: str,
        attachment_id: int,
    ) -> dict[str, Any]:
        with self._tx(
            db_name, user_id, company_id=company_id, readonly=True, check_access=True
        ) as (_, pool):
            Attachment = pool.get("inqilab.asset.attachment")
            found = Attachment.search(
                [
                    ("id", "=", attachment_id),
                    ("company", "=", company_id),
                    ("tenant_id", "=", tenant_id),
                ]
            )
            if not found:
                raise BffNotFoundError("Asset attachment not found in active company")
            return self._serialize_attachment(found[0])

    def download_asset_attachment(
        self,
        db_name: str,
        user_id: int,
        company_id: int,
        *,
        tenant_id: str,
        attachment_id: int,
        actor_subject: str,
        storage_backend: Any,
    ) -> tuple[bytes, str, str]:
        with self._tx(
            db_name, user_id, company_id=company_id, readonly=False, check_access=True
        ) as (_, pool):
            Attachment = pool.get("inqilab.asset.attachment")
            found = Attachment.search(
                [
                    ("id", "=", attachment_id),
                    ("company", "=", company_id),
                    ("tenant_id", "=", tenant_id),
                ]
            )
            if not found:
                raise BffNotFoundError("Asset attachment not found in active company")
            rec = found[0]
            if rec.state == "deleted":
                raise BffNotFoundError("Asset attachment has been deleted")
            payload = storage_backend.get_bytes(rec.storage_object_key)
            self._write_asset_audit(
                pool,
                company_id=company_id,
                asset_id=rec.asset.id,
                event_type="attachment_downloaded",
                user_id=user_id,
                actor_subject=actor_subject,
                maintenance_id=rec.maintenance.id if rec.maintenance else None,
                attachment_id=rec.id,
            )
            return payload, rec.mime_type, rec.original_filename

    def create_attachment_signed_url(
        self,
        db_name: str,
        user_id: int,
        company_id: int,
        *,
        tenant_id: str,
        attachment_id: int,
        expires_in: int,
        actor_subject: str,
        storage_backend: Any,
    ) -> dict[str, Any]:
        from .asset_storage import MAX_SIGNED_URL_TTL_SECONDS

        ttl = max(1, min(int(expires_in), MAX_SIGNED_URL_TTL_SECONDS))
        with self._tx(
            db_name, user_id, company_id=company_id, readonly=False, check_access=True
        ) as (_, pool):
            Attachment = pool.get("inqilab.asset.attachment")
            found = Attachment.search(
                [
                    ("id", "=", attachment_id),
                    ("company", "=", company_id),
                    ("tenant_id", "=", tenant_id),
                ]
            )
            if not found:
                raise BffNotFoundError("Asset attachment not found in active company")
            rec = found[0]
            if rec.state != "active":
                raise BffValidationError(
                    f"Cannot issue signed URL for attachment in state '{rec.state}'"
                )
            signed_url = storage_backend.create_signed_download_url(
                rec.storage_object_key, expires_in=ttl
            )
            self._write_asset_audit(
                pool,
                company_id=company_id,
                asset_id=rec.asset.id,
                event_type="attachment_signed_url_issued",
                user_id=user_id,
                actor_subject=actor_subject,
                maintenance_id=rec.maintenance.id if rec.maintenance else None,
                attachment_id=rec.id,
                detail=f"expires_in={ttl}",
            )
            return {
                "attachment_id": rec.id,
                "signed_url": signed_url,
                "expires_in": ttl,
            }

    def delete_asset_attachment(
        self,
        db_name: str,
        user_id: int,
        company_id: int,
        *,
        tenant_id: str,
        attachment_id: int,
        actor_subject: str,
        reason: str | None = None,
        archive_only: bool = False,
    ) -> dict[str, Any]:
        from datetime import timezone as _tz

        with self._tx(
            db_name, user_id, company_id=company_id, readonly=False, check_access=True
        ) as (tx, pool):
            Attachment = pool.get("inqilab.asset.attachment")
            found = Attachment.search(
                [
                    ("id", "=", attachment_id),
                    ("company", "=", company_id),
                    ("tenant_id", "=", tenant_id),
                ]
            )
            if not found:
                raise BffNotFoundError("Asset attachment not found in active company")
            rec = found[0]
            if rec.state == "deleted":
                raise BffValidationError("Attachment is already deleted")

            now_utc = datetime.now(_tz.utc).replace(tzinfo=None)
            with tx.set_context(_allow_attachment_state=True):
                if archive_only:
                    if rec.state == "archived":
                        raise BffValidationError("Attachment is already archived")
                    Attachment.archive([rec])
                    ev_type = "attachment_archived"
                else:
                    Attachment.write(
                        [rec],
                        {
                            "deleted_by_subject": actor_subject,
                            "deleted_at": now_utc,
                            "deletion_reason": reason.strip() if reason else None,
                        },
                    )
                    Attachment.soft_delete([rec])
                    ev_type = "attachment_deleted"
            self._write_asset_audit(
                pool,
                company_id=company_id,
                asset_id=rec.asset.id,
                event_type=ev_type,
                user_id=user_id,
                actor_subject=actor_subject,
                maintenance_id=rec.maintenance.id if rec.maintenance else None,
                attachment_id=rec.id,
                detail=reason.strip() if reason else None,
            )
            return self._serialize_attachment(Attachment(rec.id))
