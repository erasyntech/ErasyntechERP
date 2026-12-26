"""Procurement & Supplier Management models for Inqilab Inventory (operational only; no accounting/GL)."""

from __future__ import annotations

from decimal import Decimal

from trytond.exceptions import UserError
from trytond.model import ModelSQL, ModelView, Unique, Workflow, fields
from trytond.pool import Pool
from trytond.pyson import Eval
from trytond.transaction import Transaction

from .asset import _normalize_required_code


class Supplier(ModelSQL, ModelView):
    """Company-scoped vendor/supplier master record (linked optionally to party.party)."""

    __name__ = "inqilab.supplier"

    company = fields.Many2One("company.company", "Company", required=True)
    code = fields.Char("Vendor Code", required=True)
    name = fields.Char("Name", required=True)
    party = fields.Many2One("party.party", "Party")
    contact_name = fields.Char("Contact Person")
    email = fields.Char("Email")
    phone = fields.Char("Phone")
    address = fields.Text("Address")
    tax_note = fields.Char("Tax / BIN Reference")
    active = fields.Boolean("Active")

    @classmethod
    def __setup__(cls):
        super().__setup__()
        t = cls.__table__()
        cls._sql_constraints = [
            (
                "company_vendor_code_uniq",
                Unique(t, t.company, t.code),
                "inqilab_asset.msg_supplier_code_unique",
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
        Party = Pool().get("party.party")
        prepared = []
        for vals in vlist:
            v = vals.copy()
            v["code"] = _normalize_required_code(v.get("code"))
            if "company" not in v or v["company"] is None:
                v["company"] = Transaction().context.get("company")
            if not v.get("party") and v.get("name"):
                party, = Party.create([{"name": v["name"].strip()}])
                v["party"] = party.id
            prepared.append(v)
        return super().create(prepared)


class PurchaseRequisition(Workflow, ModelSQL, ModelView):
    """Purchase requisition with submit -> approve/reject -> ordered workflow."""

    __name__ = "inqilab.purchase.requisition"
    _transition_state = "state"

    company = fields.Many2One("company.company", "Company", required=True)
    reference = fields.Char("Reference", required=True, readonly=True)
    request_date = fields.Date("Request Date", required=True)
    department = fields.Char("Department")
    justification = fields.Text("Justification")
    rejection_reason = fields.Text("Rejection Reason")
    requested_by_subject = fields.Char("Requested By", readonly=True)
    approved_by_subject = fields.Char("Approved By", readonly=True)
    lines = fields.One2Many("inqilab.purchase.requisition.line", "requisition", "Lines")
    state = fields.Selection(
        [
            ("draft", "Draft"),
            ("submitted", "Submitted"),
            ("approved", "Approved"),
            ("rejected", "Rejected"),
            ("ordered", "Ordered"),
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
            ("approved", "ordered"),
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
        seq_id = pool.get("ir.model.data").get_id("inqilab_asset", "seq_requisition")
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
                raise UserError("Requisition must contain at least one line.")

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
    @Workflow.transition("ordered")
    def mark_ordered(cls, records):
        pass


class PurchaseRequisitionLine(ModelSQL, ModelView):
    __name__ = "inqilab.purchase.requisition.line"

    requisition = fields.Many2One(
        "inqilab.purchase.requisition", "Requisition", required=True, ondelete="CASCADE"
    )
    product = fields.Many2One("product.product", "Product", required=True)
    quantity = fields.Float("Quantity", required=True)
    estimated_unit_price = fields.Numeric("Estimated Unit Price", digits=(16, 4))
    notes = fields.Char("Notes")

    @classmethod
    def validate(cls, lines):
        super().validate(lines)
        for line in lines:
            if line.quantity is None or line.quantity <= 0:
                raise UserError("Requisition line quantity must be greater than zero.")
            if line.estimated_unit_price is not None and line.estimated_unit_price < 0:
                raise UserError("Estimated unit price cannot be negative.")


class PurchaseOrder(Workflow, ModelSQL, ModelView):
    """Operational purchase order with approval workflow (no accounting/GL posting)."""

    __name__ = "inqilab.purchase.order"
    _transition_state = "state"

    company = fields.Many2One("company.company", "Company", required=True)
    reference = fields.Char("Reference", required=True, readonly=True)
    supplier = fields.Many2One(
        "inqilab.supplier",
        "Supplier",
        required=True,
        domain=[("company", "=", Eval("company", -1))],
    )
    requisition = fields.Many2One(
        "inqilab.purchase.requisition",
        "Requisition",
        domain=[("company", "=", Eval("company", -1))],
    )
    order_date = fields.Date("Order Date", required=True)
    expected_date = fields.Date("Expected Delivery Date")
    notes = fields.Text("Notes")
    rejection_reason = fields.Text("Rejection Reason")
    requested_by_subject = fields.Char("Requested By", readonly=True)
    approved_by_subject = fields.Char("Approved By", readonly=True)
    total_amount = fields.Numeric("Total Amount", digits=(16, 2), readonly=True)
    lines = fields.One2Many("inqilab.purchase.order.line", "order", "Lines")
    state = fields.Selection(
        [
            ("draft", "Draft"),
            ("submitted", "Submitted"),
            ("approved", "Approved"),
            ("rejected", "Rejected"),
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
        cls._transitions |= {
            ("draft", "submitted"),
            ("submitted", "approved"),
            ("submitted", "rejected"),
            ("approved", "partially_received"),
            ("approved", "received"),
            ("partially_received", "received"),
            ("draft", "cancelled"),
            ("submitted", "cancelled"),
            ("approved", "cancelled"),
        }

    @staticmethod
    def default_state():
        return "draft"

    @staticmethod
    def default_company():
        return Transaction().context.get("company")

    @staticmethod
    def default_total_amount():
        return Decimal("0.00")

    @classmethod
    def validate(cls, records):
        super().validate(records)
        for rec in records:
            if rec.supplier and rec.supplier.company != rec.company:
                raise UserError("Supplier must belong to the same company.")
            if rec.requisition and rec.requisition.company != rec.company:
                raise UserError("Requisition must belong to the same company.")

    @classmethod
    def create(cls, vlist):
        pool = Pool()
        seq_id = pool.get("ir.model.data").get_id("inqilab_asset", "seq_po")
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
    def recompute_total(cls, records):
        for rec in records:
            total = sum(
                (Decimal(str(ln.quantity or 0)) * (ln.unit_price or Decimal("0")))
                for ln in rec.lines
            )
            cls.write([rec], {"total_amount": total.quantize(Decimal("0.01"))})

    @classmethod
    @ModelView.button
    @Workflow.transition("submitted")
    def submit(cls, records):
        for rec in records:
            if not rec.lines:
                raise UserError("Purchase order must contain at least one line.")
        cls.recompute_total(records)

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
    @Workflow.transition("partially_received")
    def mark_partially_received(cls, records):
        pass

    @classmethod
    @ModelView.button
    @Workflow.transition("received")
    def mark_received(cls, records):
        pass

    @classmethod
    @ModelView.button
    @Workflow.transition("cancelled")
    def cancel(cls, records):
        pass


class PurchaseOrderLine(ModelSQL, ModelView):
    __name__ = "inqilab.purchase.order.line"

    order = fields.Many2One(
        "inqilab.purchase.order", "Order", required=True, ondelete="CASCADE"
    )
    product = fields.Many2One("product.product", "Product", required=True)
    quantity = fields.Float("Quantity", required=True)
    received_quantity = fields.Float("Received Quantity", readonly=True)
    unit_price = fields.Numeric("Unit Price", digits=(16, 4), required=True)
    notes = fields.Char("Notes")

    @staticmethod
    def default_received_quantity():
        return 0.0

    @classmethod
    def validate(cls, lines):
        super().validate(lines)
        for line in lines:
            if line.quantity is None or line.quantity <= 0:
                raise UserError("Purchase order line quantity must be greater than zero.")
            if line.unit_price is None or line.unit_price < 0:
                raise UserError("Unit price cannot be negative.")


class GoodsReceipt(Workflow, ModelSQL, ModelView):
    """Goods Received Note (GRN) — posts real Tryton stock.move entries into target location."""

    __name__ = "inqilab.goods.receipt"
    _transition_state = "state"

    company = fields.Many2One("company.company", "Company", required=True)
    reference = fields.Char("Reference", required=True, readonly=True)
    purchase_order = fields.Many2One(
        "inqilab.purchase.order",
        "Purchase Order",
        required=True,
        domain=[("company", "=", Eval("company", -1))],
    )
    receipt_date = fields.Date("Receipt Date", required=True)
    destination_location = fields.Many2One(
        "stock.location",
        "Destination Location",
        required=True,
        domain=[("type", "in", ["warehouse", "storage"])],
    )
    notes = fields.Text("Notes")
    idempotency_key = fields.Char("Idempotency Key")
    received_by_subject = fields.Char("Received By", readonly=True)
    lines = fields.One2Many("inqilab.goods.receipt.line", "receipt", "Lines")
    state = fields.Selection(
        [
            ("draft", "Draft"),
            ("received", "Received"),
        ],
        "State",
        required=True,
        readonly=True,
    )

    @classmethod
    def __setup__(cls):
        super().__setup__()
        cls._transitions |= {("draft", "received")}

    @staticmethod
    def default_state():
        return "draft"

    @staticmethod
    def default_company():
        return Transaction().context.get("company")

    @classmethod
    def validate(cls, records):
        super().validate(records)
        for rec in records:
            if rec.purchase_order and rec.purchase_order.company != rec.company:
                raise UserError("Purchase order must belong to the same company.")
            if rec.destination_location and rec.destination_location.type not in {"warehouse", "storage"}:
                raise UserError("GRN destination location must be a warehouse or storage location.")

    @classmethod
    def create(cls, vlist):
        pool = Pool()
        seq_id = pool.get("ir.model.data").get_id("inqilab_asset", "seq_grn")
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
    @Workflow.transition("received")
    def receive(cls, records):
        pool = Pool()
        Location = pool.get("stock.location")
        Move = pool.get("stock.move")
        LotMeta = pool.get("inqilab.stock.lot.meta")
        PO = pool.get("inqilab.purchase.order")
        POLine = pool.get("inqilab.purchase.order.line")
        supplier_locs = Location.search([("type", "=", "supplier")], limit=1)
        if not supplier_locs:
            raise UserError("No supplier stock location configured.")
        supplier_loc = supplier_locs[0]

        for rec in records:
            if rec.purchase_order.state not in {"approved", "partially_received"}:
                raise UserError("GRN can only receive against an approved or partially received PO.")
            if not rec.lines:
                raise UserError("GRN must contain at least one line.")
            po_line_by_prod = {pl.product.id: pl for pl in rec.purchase_order.lines}
            planned_by_prod: dict[int, float] = {}
            for ln in rec.lines:
                if ln.quantity <= 0:
                    raise UserError("GRN line quantity must be greater than zero.")
                if ln.product.id not in po_line_by_prod:
                    raise UserError(
                        f"Product '{ln.product.rec_name}' is not on purchase order {rec.purchase_order.reference}."
                    )
                planned_by_prod[ln.product.id] = planned_by_prod.get(ln.product.id, 0.0) + float(ln.quantity)
            for pid, add_qty in planned_by_prod.items():
                pl = po_line_by_prod[pid]
                already = float(pl.received_quantity or 0.0)
                ordered = float(pl.quantity or 0.0)
                if already + add_qty > ordered + 1e-9:
                    raise UserError(
                        f"Over-receipt rejected for '{pl.product.rec_name}': ordered {ordered}, already received {already}, attempted {add_qty}."
                    )
            to_create_moves = []
            for ln in rec.lines:
                if ln.quantity <= 0:
                    raise UserError("GRN line quantity must be greater than zero.")
                to_create_moves.append(
                    {
                        "company": rec.company.id,
                        "product": ln.product.id,
                        "unit": ln.product.default_uom.id,
                        "quantity": ln.quantity,
                        "from_location": supplier_loc.id,
                        "to_location": rec.destination_location.id,
                        "planned_date": rec.receipt_date,
                        "effective_date": rec.receipt_date,
                        "unit_price": ln.unit_price or Decimal("0"),
                        "currency": rec.company.currency.id,
                    }
                )
                if ln.lot_number:
                    existing = LotMeta.search([
                        ("company", "=", rec.company.id),
                        ("product", "=", ln.product.id),
                        ("lot_number", "=", ln.lot_number.strip().upper()),
                    ], limit=1)
                    if not existing:
                        LotMeta.create([{
                            "company": rec.company.id,
                            "product": ln.product.id,
                            "location": rec.destination_location.id,
                            "lot_number": ln.lot_number.strip().upper(),
                            "expiry_date": ln.expiry_date,
                            "quantity": ln.quantity,
                        }])
                # Update matching PO line received_quantity
                po_lines = [pl for pl in rec.purchase_order.lines if pl.product.id == ln.product.id]
                if po_lines:
                    pl = po_lines[0]
                    POLine.write([pl], {"received_quantity": (pl.received_quantity or 0.0) + ln.quantity})
            moves = Move.create(to_create_moves)
            Move.do(moves)
            all_received = all(
                (pl.received_quantity or 0.0) >= (pl.quantity or 0.0)
                for pl in rec.purchase_order.lines
            )
            if all_received:
                PO.mark_received([rec.purchase_order])
            elif rec.purchase_order.state == "approved":
                PO.mark_partially_received([rec.purchase_order])


class GoodsReceiptLine(ModelSQL, ModelView):
    __name__ = "inqilab.goods.receipt.line"

    receipt = fields.Many2One(
        "inqilab.goods.receipt", "Receipt", required=True, ondelete="CASCADE"
    )
    product = fields.Many2One("product.product", "Product", required=True)
    quantity = fields.Float("Quantity", required=True)
    unit_price = fields.Numeric("Unit Price", digits=(16, 4))
    lot_number = fields.Char("Batch / Lot Number")
    expiry_date = fields.Date("Expiry Date")


class PurchaseReturn(Workflow, ModelSQL, ModelView):
    """Purchase return with approval workflow — posts outbound stock.move back to supplier."""

    __name__ = "inqilab.purchase.return"
    _transition_state = "state"

    company = fields.Many2One("company.company", "Company", required=True)
    reference = fields.Char("Reference", required=True, readonly=True)
    supplier = fields.Many2One(
        "inqilab.supplier",
        "Supplier",
        required=True,
        domain=[("company", "=", Eval("company", -1))],
    )
    source_location = fields.Many2One(
        "stock.location",
        "Source Location",
        required=True,
        domain=[("type", "in", ["warehouse", "storage"])],
    )
    return_date = fields.Date("Return Date", required=True)
    reason = fields.Text("Reason", required=True)
    rejection_reason = fields.Text("Rejection Reason")
    requested_by_subject = fields.Char("Requested By", readonly=True)
    approved_by_subject = fields.Char("Approved By", readonly=True)
    lines = fields.One2Many("inqilab.purchase.return.line", "purchase_return", "Lines")
    state = fields.Selection(
        [
            ("draft", "Draft"),
            ("submitted", "Submitted"),
            ("approved", "Approved"),
            ("rejected", "Rejected"),
            ("returned", "Returned"),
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
            ("approved", "returned"),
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
        seq_id = pool.get("ir.model.data").get_id("inqilab_asset", "seq_purchase_return")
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
                raise UserError("Purchase return must contain at least one line.")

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
    @Workflow.transition("returned")
    def complete_return(cls, records):
        pool = Pool()
        Location = pool.get("stock.location")
        Move = pool.get("stock.move")
        supplier_locs = Location.search([("type", "=", "supplier")], limit=1)
        if not supplier_locs:
            raise UserError("No supplier stock location configured.")
        supplier_loc = supplier_locs[0]
        for rec in records:
            # Verify sufficient on-hand stock at source location before returning
            done_moves = Move.search([("company", "=", rec.company.id), ("state", "=", "done")])
            on_hand_by_prod: dict[int, float] = {}
            for dm in done_moves:
                pid = dm.product.id
                q = float(dm.quantity or 0.0)
                if dm.to_location and dm.to_location.id == rec.source_location.id:
                    on_hand_by_prod[pid] = on_hand_by_prod.get(pid, 0.0) + q
                if dm.from_location and dm.from_location.id == rec.source_location.id:
                    on_hand_by_prod[pid] = on_hand_by_prod.get(pid, 0.0) - q
            req_by_prod: dict[int, float] = {}
            for ln in rec.lines:
                req_by_prod[ln.product.id] = req_by_prod.get(ln.product.id, 0.0) + float(ln.quantity)
            for pid, need_qty in req_by_prod.items():
                avail = on_hand_by_prod.get(pid, 0.0)
                if need_qty > avail + 1e-9:
                    raise UserError(
                        f"Insufficient stock for purchase return at '{rec.source_location.name}': available {avail}, requested {need_qty}."
                    )
            moves = Move.create([
                {
                    "company": rec.company.id,
                    "product": ln.product.id,
                    "unit": ln.product.default_uom.id,
                    "quantity": ln.quantity,
                    "from_location": rec.source_location.id,
                    "to_location": supplier_loc.id,
                    "planned_date": rec.return_date,
                    "effective_date": rec.return_date,
                    "unit_price": Decimal("0"),
                    "currency": rec.company.currency.id,
                }
                for ln in rec.lines
            ])
            Move.do(moves)


class PurchaseReturnLine(ModelSQL, ModelView):
    __name__ = "inqilab.purchase.return.line"

    purchase_return = fields.Many2One(
        "inqilab.purchase.return", "Purchase Return", required=True, ondelete="CASCADE"
    )
    product = fields.Many2One("product.product", "Product", required=True)
    quantity = fields.Float("Quantity", required=True)
    notes = fields.Char("Notes")

    @classmethod
    def validate(cls, lines):
        super().validate(lines)
        for line in lines:
            if line.quantity is None or line.quantity <= 0:
                raise UserError("Return line quantity must be greater than zero.")
