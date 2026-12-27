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
    # Physical Fixed Asset Register (M2-1.2 — inqilab_asset, no depreciation)
    # ------------------------------------------------------------------
    @staticmethod
    def _serialize_asset(asset: Any) -> dict[str, Any]:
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
            "location": {"id": asset.location.id, "name": asset.location.rec_name, "type": asset.location.type},
            "status": asset.status,
            "warranty_provider": getattr(asset, "warranty_provider", None),
            "warranty_start_date": asset.warranty_start_date.isoformat() if getattr(asset, "warranty_start_date", None) else None,
            "warranty_end_date": asset.warranty_end_date.isoformat() if getattr(asset, "warranty_end_date", None) else None,
            "warranty_terms": getattr(asset, "warranty_terms", None),
            "warranty_status": asset.get_warranty_status() if hasattr(asset, "get_warranty_status") else "none",
        }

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
        return self.list_records(
            db_name,
            user_id,
            company_id,
            "inqilab.asset",
            ["id", "asset_code", "name", "category", "product", "serial_number", "brand", "model_name", "location", "status"],
            domain=domain,
            offset=offset,
            limit=limit,
        )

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
    # Physical Fixed Asset Register (M2-1.2 — inqilab_asset, no depreciation)
    # ------------------------------------------------------------------
    @staticmethod
    def _serialize_asset(asset: Any) -> dict[str, Any]:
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
            "location": {"id": asset.location.id, "name": asset.location.rec_name, "type": asset.location.type},
            "status": asset.status,
            "warranty_provider": getattr(asset, "warranty_provider", None),
            "warranty_start_date": asset.warranty_start_date.isoformat() if getattr(asset, "warranty_start_date", None) else None,
            "warranty_end_date": asset.warranty_end_date.isoformat() if getattr(asset, "warranty_end_date", None) else None,
            "warranty_terms": getattr(asset, "warranty_terms", None),
            "warranty_status": asset.get_warranty_status() if hasattr(asset, "get_warranty_status") else "none",
        }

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
        return self.list_records(
            db_name,
            user_id,
            company_id,
            "inqilab.asset",
            ["id", "asset_code", "name", "category", "product", "serial_number", "brand", "model_name", "location", "status"],
            domain=domain,
            offset=offset,
            limit=limit,
        )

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
                with tx.set_context(_allow_assignment_state=True):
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
            with tx.set_context(_allow_assignment_state=True):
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
            with tx.set_context(_allow_assignment_state=True):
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
            with tx.set_context(_allow_assignment_state=True):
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
                with tx.set_context(_allow_transfer_state=True):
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
            with tx.set_context(_allow_transfer_state=True):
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
            with tx.set_context(_allow_transfer_state=True):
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
            with tx.set_context(_allow_maintenance_state=True):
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
            with tx.set_context(_allow_maintenance_state=True):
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

            with tx.set_context(_allow_maintenance_state=True):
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
            with tx.set_context(_allow_maintenance_state=True):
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
            with tx.set_context(_allow_maintenance_state=True):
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
            render_xlsx,
        )

        fmt = export_format.lower().strip()
        if fmt not in ("csv", "xlsx"):
            raise BffValidationError("Export format must be 'csv' or 'xlsx'")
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
