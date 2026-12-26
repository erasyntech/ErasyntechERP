"""Physical Fixed Asset Register models for Inqilab Inventory (no depreciation)."""

from __future__ import annotations

import secrets
from datetime import date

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


def _generate_opaque_qr_token() -> str:
    """Opaque random identifier — exposes zero private or tenant data."""
    return f"QR-{secrets.token_urlsafe(12).upper().replace('_', '').replace('-', '')[:16]}"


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
    qr_token = fields.Char("QR Token", readonly=True)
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
    warranty_provider = fields.Char("Warranty Provider")
    warranty_start_date = fields.Date("Warranty Start Date")
    warranty_end_date = fields.Date("Warranty End Date")
    warranty_terms = fields.Text("Warranty Terms")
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
            (
                "qr_token_uniq",
                Unique(t, t.qr_token),
                "inqilab_asset.msg_asset_qr_unique",
            ),
        ]
        cls._transitions |= {
            ("registered", "active"),
            ("registered", "retired"),
            ("active", "retired"),
            ("retired", "disposed"),
            ("registered", "disposed"),
            ("active", "disposed"),
        }

    @staticmethod
    def default_status():
        return "registered"

    @staticmethod
    def default_company():
        return Transaction().context.get("company")

    def get_warranty_status(self, today: date | None = None) -> str:
        if not self.warranty_end_date:
            return "none"
        ref = today or date.today()
        if self.warranty_end_date < ref:
            return "expired"
        if (self.warranty_end_date - ref).days <= 30:
            return "expiring_soon"
        return "active"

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
                    "Warranty end date cannot precede warranty start date."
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
            if not v.get("qr_token"):
                v["qr_token"] = _generate_opaque_qr_token()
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


class AssetInspection(ModelSQL, ModelView):
    """Company-scoped physical asset inspection log."""

    __name__ = "inqilab.asset.inspection"

    company = fields.Many2One("company.company", "Company", required=True)
    asset = fields.Many2One(
        "inqilab.asset",
        "Asset",
        required=True,
        domain=[("company", "=", Eval("company", -1))],
    )
    inspection_date = fields.Date("Inspection Date", required=True)
    inspector_name = fields.Char("Inspector Name", required=True)
    condition_rating = fields.Selection(
        [
            ("good", "Good"),
            ("fair", "Fair"),
            ("poor", "Poor"),
            ("damaged", "Damaged"),
        ],
        "Condition Rating",
        required=True,
    )
    findings = fields.Text("Findings")
    recommended_action = fields.Text("Recommended Action")
    next_inspection_date = fields.Date("Next Inspection Date")
    recorded_by_subject = fields.Char("Recorded By", readonly=True)

    @staticmethod
    def default_company():
        return Transaction().context.get("company")

    @staticmethod
    def default_condition_rating():
        return "good"

    @classmethod
    def validate(cls, records):
        super().validate(records)
        for rec in records:
            if rec.asset and rec.asset.company != rec.company:
                raise UserError("Inspection asset must belong to the same company.")
            if rec.next_inspection_date and rec.next_inspection_date < rec.inspection_date:
                raise UserError("Next inspection date cannot precede inspection date.")


class AssetDisposal(Workflow, ModelSQL, ModelView):
    """Asset disposal & write-off approval workflow (operational only; no GL/accounting)."""

    __name__ = "inqilab.asset.disposal"
    _transition_state = "state"

    company = fields.Many2One("company.company", "Company", required=True)
    reference = fields.Char("Reference", required=True, readonly=True)
    asset = fields.Many2One(
        "inqilab.asset",
        "Asset",
        required=True,
        domain=[("company", "=", Eval("company", -1))],
    )
    disposal_type = fields.Selection(
        [
            ("disposal", "Disposal"),
            ("write_off", "Write-off"),
            ("scrapped", "Scrapped"),
            ("donation", "Donation"),
        ],
        "Disposal Type",
        required=True,
    )
    request_date = fields.Date("Request Date", required=True)
    reason = fields.Text("Reason", required=True)
    rejection_reason = fields.Text("Rejection Reason")
    requested_by_subject = fields.Char("Requested By", readonly=True)
    approved_by_subject = fields.Char("Approved By", readonly=True)
    completed_at = fields.DateTime("Completed At", readonly=True)
    state = fields.Selection(
        [
            ("requested", "Pending Approval"),
            ("approved", "Approved"),
            ("rejected", "Rejected"),
            ("completed", "Completed"),
        ],
        "State",
        required=True,
        readonly=True,
    )

    @classmethod
    def __setup__(cls):
        super().__setup__()
        cls._transitions |= {
            ("requested", "approved"),
            ("requested", "rejected"),
            ("approved", "completed"),
        }

    @staticmethod
    def default_state():
        return "requested"

    @staticmethod
    def default_company():
        return Transaction().context.get("company")

    @classmethod
    def validate(cls, records):
        super().validate(records)
        for rec in records:
            if rec.asset and rec.asset.company != rec.company:
                raise UserError("Disposal asset must belong to the same company.")
            if rec.state == "requested" and rec.asset and rec.asset.status == "disposed":
                raise UserError("Asset is already disposed.")

    @classmethod
    def create(cls, vlist):
        pool = Pool()
        Sequence = pool.get("ir.sequence.strict")
        ModelData = pool.get("ir.model.data")
        seq_id = ModelData.get_id("inqilab_asset", "seq_disposal")
        prepared = []
        for vals in vlist:
            v = vals.copy()
            v["state"] = "requested"
            if "company" not in v or v["company"] is None:
                v["company"] = Transaction().context.get("company")
            if not v.get("reference"):
                with Transaction().set_context(company=v["company"]):
                    v["reference"] = Sequence(seq_id).get()
            prepared.append(v)
        return super().create(prepared)

    @classmethod
    @ModelView.button
    @Workflow.transition("approved")
    def approve(cls, records):
        pass

    @classmethod
    @ModelView.button
    @Workflow.transition("rejected")
    def reject(cls, records):
        pass

    @classmethod
    @ModelView.button
    @Workflow.transition("completed")
    def complete(cls, records):
        AssetModel = Pool().get("inqilab.asset")
        for rec in records:
            if rec.asset.status != "disposed":
                with Transaction().set_context(_allow_status_transition=True):
                    AssetModel.dispose([rec.asset])
