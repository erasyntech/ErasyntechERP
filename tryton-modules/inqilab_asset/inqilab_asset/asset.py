"""Physical Fixed Asset Register models for Inqilab Inventory (no depreciation)."""

from __future__ import annotations

from datetime import datetime, timezone
import json

from sql import Null
from trytond.exceptions import UserError
from trytond.model import ModelSQL, ModelView, Unique, Workflow, fields
from trytond.pool import Pool
from trytond.pyson import Eval
from trytond.transaction import Transaction


ALLOWED_LOCATION_TYPES = frozenset({"warehouse", "storage"})

_AUDITABLE_ASSET_FIELDS = frozenset(
    {
        "name",
        "category",
        "product",
        "serial_number",
        "brand",
        "model_name",
        "description",
        "purchase_reference",
        "purchase_date",
        "location",
        "warranty_start_date",
        "warranty_end_date",
        "warranty_provider",
        "warranty_reference",
        "warranty_notes",
    }
)

DISPOSAL_METHODS = (
    (None, ""),
    ("scrap", "Scrap"),
    ("donation", "Donation"),
    ("sale", "Sale"),
    ("lost", "Lost / Missing"),
    ("write_off", "Operational Write-Off (Non-GL)"),
    ("other", "Other"),
)


def _safe_audit_value(val):
    if val is None or isinstance(val, (bool, int, float, str)):
        return val
    if hasattr(val, "id"):
        return val.id
    return str(val)


def _emit_asset_audit(
    *,
    company_id: int,
    asset_id: int,
    event_type: str,
    detail: dict | None = None,
) -> None:
    tx = Transaction()
    if tx.context.get("_skip_asset_audit"):
        return
    Audit = Pool().get("inqilab.asset.audit")
    actor_uid = tx.user if tx.user and tx.user > 0 else None
    actor_subject = (
        tx.context.get("_audit_actor_subject")
        or (f"tryton-uid:{tx.user}" if tx.user else "system")
    )
    Audit.create(
        [
            {
                "company": company_id,
                "asset": asset_id,
                "event_type": event_type,
                "actor_user": actor_uid,
                "actor_subject": str(actor_subject),
                "detail": json.dumps(detail, sort_keys=True) if detail is not None else None,
                "occurred_at": datetime.now(timezone.utc).replace(tzinfo=None),
            }
        ]
    )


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
    warranty_start_date = fields.Date("Warranty Start Date")
    warranty_end_date = fields.Date("Warranty End Date")
    warranty_provider = fields.Char("Warranty Provider")
    warranty_reference = fields.Char("Warranty Reference")
    warranty_notes = fields.Text("Warranty Notes")
    disposal_reason = fields.Text("Disposal Reason", readonly=True)
    disposal_method = fields.Selection(
        list(DISPOSAL_METHODS),
        "Disposal Method",
        readonly=True,
    )
    disposal_notes = fields.Text("Disposal Notes", readonly=True)
    disposal_date = fields.Date("Disposal Date", readonly=True)
    disposed_by = fields.Char("Disposed By", readonly=True)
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
            if (
                asset.warranty_start_date
                and asset.warranty_end_date
                and asset.warranty_end_date < asset.warranty_start_date
            ):
                raise UserError(
                    "Warranty end date cannot be earlier than warranty start date."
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
        records = super().create(prepared)
        for rec in records:
            _emit_asset_audit(
                company_id=rec.company.id,
                asset_id=rec.id,
                event_type="asset_created",
                detail={
                    "asset_code": rec.asset_code,
                    "name": rec.name,
                    "status": rec.status,
                    "category_id": rec.category.id if rec.category else None,
                    "location_id": rec.location.id if rec.location else None,
                },
            )
        return records

    @classmethod
    def write(cls, *args):
        allow_status = bool(Transaction().context.get("_allow_status_transition"))
        allow_disposal_meta = bool(Transaction().context.get("_allow_disposal_metadata"))
        skip_audit = bool(Transaction().context.get("_skip_asset_audit"))
        disposal_keys = frozenset(
            {"disposal_reason", "disposal_method", "disposal_notes", "disposal_date", "disposed_by"}
        )
        actions = iter(args)
        new_args = []
        change_snapshots = []
        for records, values in zip(actions, actions):
            if any(r.status == "disposed" for r in records):
                raise UserError("Disposed assets are immutable and cannot be modified.")
            if "status" in values and not allow_status:
                raise UserError("Asset status can only be changed via workflow transitions.")
            if any(k in values for k in disposal_keys) and not allow_disposal_meta:
                raise UserError("Disposal metadata can only be recorded via the disposal workflow.")
            v = values.copy()
            if "serial_number" in v:
                v["serial_number"] = _normalize_optional_code(v["serial_number"])
            if not skip_audit:
                changed_keys = [k for k in v if k in _AUDITABLE_ASSET_FIELDS]
                if changed_keys:
                    for rec in records:
                        before = {k: _safe_audit_value(getattr(rec, k, None)) for k in changed_keys}
                        change_snapshots.append((rec, before, {k: _safe_audit_value(v[k]) for k in changed_keys}))
            new_args.extend([records, v])
        super().write(*new_args)
        if not skip_audit and change_snapshots:
            for rec, before, after in change_snapshots:
                diff = {
                    k: {"before": before[k], "after": after[k]}
                    for k in after
                    if before[k] != after[k]
                }
                if diff:
                    _emit_asset_audit(
                        company_id=rec.company.id,
                        asset_id=rec.id,
                        event_type="asset_updated",
                        detail={"changes": diff},
                    )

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
        for asset in assets:
            _emit_asset_audit(
                company_id=asset.company.id,
                asset_id=asset.id,
                event_type="asset_activated",
                detail={"asset_code": asset.asset_code, "to_status": "active"},
            )

    @classmethod
    @ModelView.button
    @Workflow.transition("retired")
    def retire(cls, assets):
        for asset in assets:
            _emit_asset_audit(
                company_id=asset.company.id,
                asset_id=asset.id,
                event_type="asset_retired",
                detail={"asset_code": asset.asset_code, "to_status": "retired"},
            )

    @classmethod
    @ModelView.button
    @Workflow.transition("disposed")
    def dispose(cls, assets):
        for asset in assets:
            detail = {
                "asset_code": asset.asset_code,
                "to_status": "disposed",
            }
            if asset.disposal_method:
                detail["disposal_method"] = asset.disposal_method
            if asset.disposal_reason:
                detail["disposal_reason"] = asset.disposal_reason
            if asset.disposal_date:
                detail["disposal_date"] = asset.disposal_date.isoformat()
            if asset.disposed_by:
                detail["disposed_by"] = asset.disposed_by
            _emit_asset_audit(
                company_id=asset.company.id,
                asset_id=asset.id,
                event_type="asset_disposed",
                detail=detail,
            )
