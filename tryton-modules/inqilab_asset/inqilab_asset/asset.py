"""Physical Fixed Asset Register models for Inqilab Inventory (no depreciation)."""

from __future__ import annotations

from sql import Null
from trytond.exceptions import UserError
from trytond.model import ModelSQL, ModelView, Unique, Workflow, fields
from trytond.pool import Pool
from trytond.pyson import Eval
from trytond.transaction import Transaction


ALLOWED_LOCATION_TYPES = frozenset({"warehouse", "storage"})


def _normalize_optional_code(val: str | None) -> str | None:
    if val is None:
        return None
    cleaned = val.strip().upper()
    return cleaned if cleaned else None


def _normalize_required_code(val: str | None) -> str:
    if val is None or not val.strip():
        raise UserError("Code cannot be empty.")
    return val.strip().upper()


class AssetCategory(ModelSQL, ModelView):
    """Company-scoped Physical Fixed Asset Category."""

    __name__ = "inqilab.asset.category"

    company = fields.Many2One("company.company", "Company", required=True)
    name = fields.Char("Name", required=True)
    code = fields.Char("Code", required=True)
    description = fields.Text("Description")
    active = fields.Boolean("Active")

    @classmethod
    def __setup__(cls):
        super().__setup__()
        t = cls.__table__()
        cls._sql_constraints = [
            (
                "company_code_uniq",
                Unique(t, t.company, t.code),
                "inqilab_asset.msg_category_code_unique",
            ),
        ]

    @staticmethod
    def default_active():
        return True

    @staticmethod
    def default_company():
        return Transaction().context.get("company")

    @classmethod
    def create(cls, vlist):
        normalized = []
        for vals in vlist:
            v = vals.copy()
            v["code"] = _normalize_required_code(v.get("code"))
            if "company" not in v or v["company"] is None:
                v["company"] = Transaction().context.get("company")
            normalized.append(v)
        return super().create(normalized)

    @classmethod
    def write(cls, *args):
        actions = iter(args)
        new_args = []
        for records, values in zip(actions, actions):
            v = values.copy()
            if "code" in v:
                v["code"] = _normalize_required_code(v["code"])
            new_args.extend([records, v])
        return super().write(*new_args)


class Asset(Workflow, ModelSQL, ModelView):
    """Physical Fixed Asset Register record (strictly separate from consumables)."""

    __name__ = "inqilab.asset"
    _transition_state = "status"

    company = fields.Many2One("company.company", "Company", required=True)
    asset_code = fields.Char("Asset Code", required=True, readonly=True)
    name = fields.Char("Name", required=True)
    category = fields.Many2One(
        "inqilab.asset.category",
        "Category",
        required=True,
        domain=[("company", "=", Eval("company", -1))],
    )
    product = fields.Many2One(
        "product.product",
        "Product",
        domain=[("template.type", "=", "assets")],
    )
    serial_number = fields.Char("Serial Number")
    brand = fields.Char("Brand")
    model_name = fields.Char("Model")
    description = fields.Text("Description")
    purchase_reference = fields.Char("Purchase Reference")
    purchase_date = fields.Date("Purchase Date")
    location = fields.Many2One(
        "stock.location",
        "Location",
        required=True,
        domain=[("type", "in", ["warehouse", "storage"])],
    )
    status = fields.Selection(
        [
            ("registered", "Registered"),
            ("active", "Active"),
            ("retired", "Retired"),
            ("disposed", "Disposed"),
        ],
        "Status",
        required=True,
        readonly=True,
    )

    @classmethod
    def __setup__(cls):
        super().__setup__()
        t = cls.__table__()
        cls._sql_constraints = [
            (
                "company_asset_code_uniq",
                Unique(t, t.company, t.asset_code),
                "inqilab_asset.msg_asset_code_unique",
            ),
            (
                "company_serial_number_uniq",
                Unique(t, t.company, t.serial_number),
                "inqilab_asset.msg_asset_serial_unique",
            ),
        ]
        cls._transitions |= {
            ("registered", "active"),
            ("registered", "retired"),
            ("active", "retired"),
            ("retired", "disposed"),
            ("registered", "disposed"),
        }

    @staticmethod
    def default_status():
        return "registered"

    @staticmethod
    def default_company():
        return Transaction().context.get("company")

    @classmethod
    def validate(cls, assets):
        super().validate(assets)
        for asset in assets:
            if asset.category and asset.category.company != asset.company:
                raise UserError("Asset category must belong to the same company.")
            if asset.product and asset.product.template.type != "assets":
                raise UserError(
                    "Only fixed-asset products (template.type='assets') may be linked to a physical asset."
                )
            if asset.location and asset.location.type not in ALLOWED_LOCATION_TYPES:
                raise UserError(
                    "Physical asset location must be a warehouse or storage location."
                )

    @classmethod
    def create(cls, vlist):
        pool = Pool()
        Sequence = pool.get("ir.sequence.strict")
        ModelData = pool.get("ir.model.data")
        seq_id = ModelData.get_id("inqilab_asset", "seq_asset")
        prepared = []
        for vals in vlist:
            v = vals.copy()
            if "status" in v and v["status"] != "registered":
                raise UserError("Assets must be created in 'registered' status.")
            v["status"] = "registered"
            if "company" not in v or v["company"] is None:
                v["company"] = Transaction().context.get("company")
            if "serial_number" in v:
                v["serial_number"] = _normalize_optional_code(v["serial_number"])
            if not v.get("asset_code"):
                with Transaction().set_context(company=v["company"]):
                    v["asset_code"] = Sequence(seq_id).get()
            prepared.append(v)
        return super().create(prepared)

    @classmethod
    def write(cls, *args):
        allow_status = bool(Transaction().context.get("_allow_status_transition"))
        actions = iter(args)
        new_args = []
        for records, values in zip(actions, actions):
            if any(r.status == "disposed" for r in records):
                raise UserError("Disposed assets are immutable and cannot be modified.")
            if "status" in values and not allow_status:
                raise UserError("Asset status can only be changed via workflow transitions.")
            v = values.copy()
            if "serial_number" in v:
                v["serial_number"] = _normalize_optional_code(v["serial_number"])
            new_args.extend([records, v])
        return super().write(*new_args)

    @classmethod
    def delete(cls, records):
        if any(r.status == "disposed" for r in records):
            raise UserError("Disposed assets are immutable and cannot be deleted.")
        return super().delete(records)

    @classmethod
    def copy(cls, records, default=None):
        if any(r.status == "disposed" for r in records):
            raise UserError("Disposed assets are immutable and cannot be copied.")
        return super().copy(records, default=default)

    @classmethod
    @ModelView.button
    @Workflow.transition("active")
    def activate(cls, assets):
        pass

    @classmethod
    @ModelView.button
    @Workflow.transition("retired")
    def retire(cls, assets):
        pass

    @classmethod
    @ModelView.button
    @Workflow.transition("disposed")
    def dispose(cls, assets):
        pass
