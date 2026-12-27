"""Stock operations: Reorder rules, Batch/Lot & Expiry tracking, Stock Adjustment approval, Barcodes, Scheduled Reports."""

from __future__ import annotations

import secrets
from datetime import date
from decimal import Decimal

from trytond.exceptions import UserError
from trytond.model import ModelSQL, ModelView, Unique, Workflow, fields
from trytond.pool import Pool
from trytond.transaction import Transaction

from .asset import _normalize_required_code


class StockReorderRule(ModelSQL, ModelView):
    """Minimum stock / reorder point rule per product and location."""

    __name__ = "inqilab.stock.reorder.rule"

    company = fields.Many2One("company.company", "Company", required=True)
    product = fields.Many2One("product.product", "Product", required=True)
    location = fields.Many2One(
        "stock.location",
        "Location",
        required=True,
        domain=[("type", "in", ["warehouse", "storage"])],
    )
    min_quantity = fields.Float("Minimum Quantity", required=True)
    reorder_quantity = fields.Float("Reorder Quantity", required=True)
    active = fields.Boolean("Active")

    @classmethod
    def __setup__(cls):
        super().__setup__()
        t = cls.__table__()
        cls._sql_constraints = [
            (
                "company_prod_loc_uniq",
                Unique(t, t.company, t.product, t.location),
                "inqilab_asset.msg_reorder_rule_unique",
            ),
        ]

    @staticmethod
    def default_active():
        return True

    @staticmethod
    def default_company():
        return Transaction().context.get("company")
    @classmethod
    def validate(cls, records):
        super().validate(records)
        for rec in records:
            if rec.min_quantity < 0 or rec.reorder_quantity <= 0:
                raise UserError("Min quantity must be >= 0 and reorder quantity must be > 0.")


class StockLotMeta(ModelSQL, ModelView):
    """Company-scoped batch / lot and expiry date tracking."""

    __name__ = "inqilab.stock.lot.meta"

    company = fields.Many2One("company.company", "Company", required=True)
    product = fields.Many2One("product.product", "Product", required=True)
    location = fields.Many2One(
        "stock.location",
        "Location",
        domain=[("type", "in", ["warehouse", "storage"])],
    )
    lot_number = fields.Char("Batch / Lot Number", required=True)
    manufacturing_date = fields.Date("Manufacturing Date")
    expiry_date = fields.Date("Expiry Date")
    quantity = fields.Float("Tracked Quantity")
    notes = fields.Text("Notes")

    @classmethod
    def __setup__(cls):
        super().__setup__()
        t = cls.__table__()
        cls._sql_constraints = [
            (
                "company_prod_lot_uniq",
                Unique(t, t.company, t.product, t.lot_number),
                "inqilab_asset.msg_lot_number_unique",
            ),
        ]

    @staticmethod
    def default_company():
        return Transaction().context.get("company")
    @staticmethod
    def default_quantity():
        return 0.0

    @classmethod
    def create(cls, vlist):
        prepared = []
        for vals in vlist:
            v = vals.copy()
            v["lot_number"] = _normalize_required_code(v.get("lot_number"))
            if "company" not in v or v["company"] is None:
                v["company"] = Transaction().context.get("company")
            prepared.append(v)
        return super().create(prepared)

    @classmethod
    def validate(cls, records):
        super().validate(records)
        for rec in records:
            if rec.manufacturing_date and rec.expiry_date and rec.expiry_date < rec.manufacturing_date:
                raise UserError("Expiry date cannot precede manufacturing date.")

    def get_expiry_status(self, today: date | None = None) -> str:
        if not self.expiry_date:
            return "none"
        ref = today or date.today()
        if self.expiry_date < ref:
            return "expired"
        if (self.expiry_date - ref).days <= 30:
            return "expiring_soon"
        return "ok"


class StockAdjustment(Workflow, ModelSQL, ModelView):
    """Stock adjustment with approval workflow (no accounting/GL posting)."""

    __name__ = "inqilab.stock.adjustment"
    _transition_state = "state"

    company = fields.Many2One("company.company", "Company", required=True)
    reference = fields.Char("Reference", required=True, readonly=True)
    location = fields.Many2One(
        "stock.location",
        "Location",
        required=True,
        domain=[("type", "in", ["warehouse", "storage"])],
    )
    adjustment_date = fields.Date("Adjustment Date", required=True)
    reason = fields.Text("Reason", required=True)
    idempotency_key = fields.Char("Idempotency Key")
    rejection_reason = fields.Text("Rejection Reason")
    requested_by_subject = fields.Char("Requested By", readonly=True)
    approved_by_subject = fields.Char("Approved By", readonly=True)
    lines = fields.One2Many("inqilab.stock.adjustment.line", "adjustment", "Lines")
    state = fields.Selection(
        [
            ("draft", "Draft"),
            ("submitted", "Submitted"),
            ("approved", "Approved"),
            ("rejected", "Rejected"),
            ("applied", "Applied"),
        ],
        "State",
        required=True,
        readonly=True,
    )

    @classmethod
    def __setup__(cls):
        super().__setup__()
        cls._transitions |= {
            ("draft", "submitted"),
            ("submitted", "approved"),
            ("submitted", "rejected"),
            ("approved", "applied"),
        }

    @staticmethod
    def default_state():
        return "draft"

    @staticmethod
    def default_company():
        return Transaction().context.get("company")
    @classmethod
    def create(cls, vlist):
        pool = Pool()
        seq_id = pool.get("ir.model.data").get_id("inqilab_asset", "seq_adjustment")
        Sequence = pool.get("ir.sequence.strict")
        prepared = []
        for vals in vlist:
            v = vals.copy()
            v["state"] = "draft"
            if "company" not in v or v["company"] is None:
                v["company"] = Transaction().context.get("company")
            if not v.get("reference"):
                with Transaction().set_context(company=v["company"]):
                    v["reference"] = Sequence(seq_id).get()
            prepared.append(v)
        return super().create(prepared)

    @classmethod
    @ModelView.button
    @Workflow.transition("submitted")
    def submit(cls, records):
        for rec in records:
            if not rec.lines:
                raise UserError("Adjustment must contain at least one line.")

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
    @Workflow.transition("applied")
    def apply(cls, records):
        pool = Pool()
        Location = pool.get("stock.location")
        Move = pool.get("stock.move")
        lost_found_locs = Location.search([("type", "=", "lost_found")], limit=1)
        if not lost_found_locs:
            raise UserError("No lost_found stock location configured for adjustments.")
        lost_found = lost_found_locs[0]

        for rec in records:
            moves_to_create = []
            for ln in rec.lines:
                delta = float(ln.quantity_delta or 0.0)
                if delta == 0:
                    continue
                if delta > 0:
                    from_loc, to_loc, qty = lost_found.id, rec.location.id, delta
                else:
                    from_loc, to_loc, qty = rec.location.id, lost_found.id, abs(delta)
                moves_to_create.append({
                    "company": rec.company.id,
                    "product": ln.product.id,
                    "unit": ln.product.default_uom.id,
                    "quantity": qty,
                    "from_location": from_loc,
                    "to_location": to_loc,
                    "planned_date": rec.adjustment_date,
                    "effective_date": rec.adjustment_date,
                })
            if moves_to_create:
                created = Move.create(moves_to_create)
                Move.do(created)


class StockAdjustmentLine(ModelSQL, ModelView):
    __name__ = "inqilab.stock.adjustment.line"

    adjustment = fields.Many2One(
        "inqilab.stock.adjustment", "Adjustment", required=True, ondelete="CASCADE"
    )
    product = fields.Many2One("product.product", "Product", required=True)
    quantity_delta = fields.Float("Quantity Delta (+/-)", required=True)
    notes = fields.Char("Notes")

    @classmethod
    def validate(cls, lines):
        super().validate(lines)
        for line in lines:
            if line.quantity_delta is None or line.quantity_delta == 0:
                raise UserError("Adjustment delta must be non-zero.")


class ProductBarcode(ModelSQL, ModelView):
    """Unique opaque barcode / QR code mapped to a product (exposes zero private data)."""

    __name__ = "inqilab.product.barcode"

    company = fields.Many2One("company.company", "Company", required=True)
    product = fields.Many2One("product.product", "Product", required=True)
    code = fields.Char("Barcode / QR Code", required=True)
    code_format = fields.Selection(
        [("code128", "Code 128 Barcode"), ("qr", "QR Code")],
        "Format",
        required=True,
    )

    @classmethod
    def __setup__(cls):
        super().__setup__()
        t = cls.__table__()
        cls._sql_constraints = [
            (
                "barcode_code_uniq",
                Unique(t, t.code),
                "inqilab_asset.msg_barcode_unique",
            ),
        ]

    @staticmethod
    def default_company():
        return Transaction().context.get("company")
    @staticmethod
    def default_code_format():
        return "code128"

    @classmethod
    def create(cls, vlist):
        prepared = []
        for vals in vlist:
            v = vals.copy()
            if "company" not in v or v["company"] is None:
                v["company"] = Transaction().context.get("company")
            if not v.get("code"):
                fmt = v.get("code_format") or "code128"
                prefix = "QRP" if fmt == "qr" else "BC"
                v["code"] = f"{prefix}-{secrets.token_urlsafe(9).upper().replace('_', '').replace('-', '')[:12]}"
            else:
                v["code"] = _normalize_required_code(v["code"])
            prepared.append(v)
        return super().create(prepared)


class ScheduledReport(ModelSQL, ModelView):
    """Company-scoped scheduled report definition."""

    __name__ = "inqilab.scheduled.report"

    company = fields.Many2One("company.company", "Company", required=True)
    name = fields.Char("Schedule Name", required=True)
    report_key = fields.Char("Report Key", required=True)
    export_format = fields.Selection(
        [("csv", "CSV"), ("xlsx", "Excel (XLSX)"), ("pdf", "PDF")],
        "Format",
        required=True,
    )
    frequency = fields.Selection(
        [("daily", "Daily"), ("weekly", "Weekly"), ("monthly", "Monthly")],
        "Frequency",
        required=True,
    )
    recipients = fields.Char("Recipients (comma-separated)")
    timezone = fields.Char("Timezone")
    next_run_at = fields.DateTime("Next Run At")
    last_error = fields.Text("Last Error", readonly=True)
    run_count = fields.Integer("Run Count", readonly=True)
    active = fields.Boolean("Active")
    last_run_at = fields.DateTime("Last Run At", readonly=True)
    last_status = fields.Char("Last Status", readonly=True)
    created_by_subject = fields.Char("Created By", readonly=True)

    @staticmethod
    def default_timezone():
        return "UTC"

    @staticmethod
    def default_run_count():
        return 0

    @staticmethod
    def default_active():
        return True

    @staticmethod
    def default_company():
        return Transaction().context.get("company")
    @staticmethod
    def default_export_format():
        return "pdf"

    @staticmethod
    def default_frequency():
        return "weekly"


class StockTransferIdempotency(ModelSQL, ModelView):
    """Database-backed idempotency registry for inter-warehouse stock transfers."""

    __name__ = "inqilab.stock.transfer.idempotency"

    company = fields.Many2One("company.company", "Company", required=True)
    idempotency_key = fields.Char("Idempotency Key", required=True)
    move = fields.Many2One("stock.move", "Stock Move", required=True)
    created_by_subject = fields.Char("Created By", readonly=True)

    @classmethod
    def __setup__(cls):
        super().__setup__()
        t = cls.__table__()
        cls._sql_constraints = [
            (
                "company_transfer_idempotency_uniq",
                Unique(t, t.company, t.idempotency_key),
                "inqilab_asset.msg_transfer_idempotency_unique",
            ),
        ]

    @staticmethod
    def default_company():
        return Transaction().context.get("company")
