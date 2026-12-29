"""Phase 3D-1 Advanced Warehouse, Inter-Warehouse Transfer, Batch/Lot & Expiry models.

Strictly non-GL / non-accounting (OD-04 excluded). Zero dependency on `account`,
`purchase`, `account_invoice`, or `stock_supply`.
"""

from __future__ import annotations

from trytond.exceptions import UserError
from trytond.model import ModelSQL, ModelView, Unique, Workflow, fields

from .stock_control import _emit_inventory_audit


class StockBatch(ModelSQL, ModelView):
    """Company- and product-scoped batch/lot with optional manufacture/expiry dates & barcode."""

    __name__ = "inqilab.stock.batch"

    company = fields.Many2One("company.company", "Company", required=True)
    product = fields.Many2One(
        "product.product",
        "Product",
        required=True,
        domain=[("template.type", "=", "goods")],
    )
    lot_number = fields.Char("Batch / Lot Number", required=True)
    barcode = fields.Char("Barcode")
    manufacture_date = fields.Date("Manufacture Date")
    expiry_date = fields.Date("Expiry Date")
    notes = fields.Text("Notes")
    active = fields.Boolean("Active")

    @classmethod
    def __setup__(cls):
        super().__setup__()
        t = cls.__table__()
        cls._sql_constraints = [
            (
                "company_product_lot_uniq",
                Unique(t, t.company, t.product, t.lot_number),
                "Batch/Lot number must be unique per company and product.",
            ),
        ]

    @staticmethod
    def default_active():
        return True

    @classmethod
    def validate(cls, records):
        super().validate(records)
        for rec in records:
            if rec.product and rec.product.template.type != "goods":
                raise UserError("Batches apply only to consumable ('goods') products.")
            if not rec.lot_number or not rec.lot_number.strip():
                raise UserError("Batch/Lot number is required.")
            if (
                rec.manufacture_date
                and rec.expiry_date
                and rec.expiry_date < rec.manufacture_date
            ):
                raise UserError("Expiry date cannot be earlier than manufacture date.")

    @classmethod
    def create(cls, vlist):
        prepared = []
        for vals in vlist:
            v = vals.copy()
            if v.get("lot_number"):
                v["lot_number"] = v["lot_number"].strip().upper()
            if v.get("barcode") is not None:
                v["barcode"] = v["barcode"].strip().upper() or None
            prepared.append(v)
        records = super().create(prepared)
        for rec in records:
            _emit_inventory_audit(
                company_id=rec.company.id,
                entity_type="stock_batch",
                entity_id=rec.id,
                event_type="batch_created",
                detail=f"lot={rec.lot_number};product_id={rec.product.id}",
            )
        return records


class InterWarehouseTransfer(Workflow, ModelSQL, ModelView):
    """Approved inter-warehouse consumable stock transfer with dispatch & partial/full receipt."""

    __name__ = "inqilab.stock.transfer"
    _transition_state = "state"

    company = fields.Many2One("company.company", "Company", required=True)
    transfer_number = fields.Char("Transfer Number", required=True)
    from_warehouse = fields.Many2One(
        "stock.location",
        "Source Warehouse",
        required=True,
        domain=[("type", "=", "warehouse")],
    )
    to_warehouse = fields.Many2One(
        "stock.location",
        "Destination Warehouse",
        required=True,
        domain=[("type", "=", "warehouse")],
    )
    notes = fields.Text("Notes")
    requested_by = fields.Char("Requested By", required=True, readonly=True)
    approved_by = fields.Char("Approved By", readonly=True)
    dispatched_by = fields.Char("Dispatched By", readonly=True)
    received_by = fields.Char("Received By", readonly=True)
    lines = fields.One2Many("inqilab.stock.transfer.line", "transfer", "Lines")
    state = fields.Selection(
        [
            ("draft", "Draft"),
            ("submitted", "Submitted"),
            ("approved", "Approved"),
            ("dispatched", "Dispatched"),
            ("partially_received", "Partially Received"),
            ("received", "Received"),
            ("cancelled", "Cancelled"),
        ],
        "State",
        required=True,
        readonly=True,
    )

    @classmethod
    def __setup__(cls):
        super().__setup__()
        t = cls.__table__()
        cls._sql_constraints = [
            (
                "company_transfer_number_uniq",
                Unique(t, t.company, t.transfer_number),
                "Transfer number must be unique per company.",
            ),
        ]
        cls._transitions |= {
            ("draft", "submitted"),
            ("draft", "cancelled"),
            ("submitted", "approved"),
            ("submitted", "cancelled"),
            ("approved", "dispatched"),
            ("approved", "cancelled"),
            ("dispatched", "partially_received"),
            ("dispatched", "received"),
            ("partially_received", "received"),
        }

    @staticmethod
    def default_state():
        return "draft"

    @classmethod
    def validate(cls, records):
        super().validate(records)
        for rec in records:
            if rec.from_warehouse and rec.to_warehouse and rec.from_warehouse.id == rec.to_warehouse.id:
                raise UserError("Source and destination warehouse must be different.")

    @classmethod
    @ModelView.button
    @Workflow.transition("submitted")
    def submit(cls, records):
        for rec in records:
            _emit_inventory_audit(
                company_id=rec.company.id,
                entity_type="stock_transfer",
                entity_id=rec.id,
                event_type="transfer_submitted",
                detail=f"number={rec.transfer_number}",
            )

    @classmethod
    @ModelView.button
    @Workflow.transition("approved")
    def approve(cls, records):
        for rec in records:
            _emit_inventory_audit(
                company_id=rec.company.id,
                entity_type="stock_transfer",
                entity_id=rec.id,
                event_type="transfer_approved",
                detail=f"number={rec.transfer_number};by={rec.approved_by}",
            )

    @classmethod
    @ModelView.button
    @Workflow.transition("dispatched")
    def dispatch(cls, records):
        for rec in records:
            _emit_inventory_audit(
                company_id=rec.company.id,
                entity_type="stock_transfer",
                entity_id=rec.id,
                event_type="transfer_dispatched",
                detail=f"number={rec.transfer_number};by={rec.dispatched_by}",
            )

    @classmethod
    @ModelView.button
    @Workflow.transition("cancelled")
    def cancel(cls, records):
        for rec in records:
            _emit_inventory_audit(
                company_id=rec.company.id,
                entity_type="stock_transfer",
                entity_id=rec.id,
                event_type="transfer_cancelled",
                detail=f"number={rec.transfer_number}",
            )


class InterWarehouseTransferLine(ModelSQL, ModelView):
    __name__ = "inqilab.stock.transfer.line"

    transfer = fields.Many2One(
        "inqilab.stock.transfer", "Transfer", required=True, ondelete="CASCADE"
    )
    product = fields.Many2One(
        "product.product",
        "Product",
        required=True,
        domain=[("template.type", "=", "goods")],
    )
    batch = fields.Many2One("inqilab.stock.batch", "Batch / Lot")
    requested_qty = fields.Float("Requested Quantity", required=True)
    dispatched_qty = fields.Float("Dispatched Quantity", readonly=True)
    received_qty = fields.Float("Received Quantity", readonly=True)

    @staticmethod
    def default_dispatched_qty():
        return 0.0

    @staticmethod
    def default_received_qty():
        return 0.0

    @classmethod
    def validate(cls, records):
        super().validate(records)
        for rec in records:
            if float(rec.requested_qty or 0.0) <= 0:
                raise UserError("Requested transfer quantity must be greater than zero.")
