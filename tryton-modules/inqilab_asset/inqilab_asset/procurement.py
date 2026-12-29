"""Phase 3C-1 Non-GL Supplier Management model (reuses party.party).

Strictly avoids Tryton `purchase`, `account`, `account_invoice`, and `stock_supply`.
No GL or financial postings (OD-04 excluded).
"""

from __future__ import annotations

import re

from trytond.exceptions import UserError
from trytond.model import ModelSQL, ModelView, Unique, Workflow, fields
from trytond.transaction import Transaction

from .stock_control import _emit_inventory_audit

_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _normalize_code(raw: str | None) -> str:
    if raw is None or not raw.strip():
        raise UserError("Supplier code is required.")
    return raw.strip().upper()


class Supplier(ModelSQL, ModelView):
    """Company-scoped supplier profile linked 1:1 to a Tryton party.party."""

    __name__ = "inqilab.supplier"

    company = fields.Many2One("company.company", "Company", required=True)
    party = fields.Many2One("party.party", "Party", required=True)
    supplier_code = fields.Char("Supplier Code", required=True)
    name = fields.Char("Supplier Name", required=True)
    contact_person = fields.Char("Contact Person")
    phone = fields.Char("Phone")
    email = fields.Char("Email")
    address = fields.Text("Address")
    notes = fields.Text("Notes")
    active = fields.Boolean("Active")

    @classmethod
    def __setup__(cls):
        super().__setup__()
        t = cls.__table__()
        cls._sql_constraints = [
            (
                "company_supplier_code_uniq",
                Unique(t, t.company, t.supplier_code),
                "A supplier with this code already exists in this company.",
            ),
            (
                "company_party_uniq",
                Unique(t, t.company, t.party),
                "This party is already registered as a supplier in this company.",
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
            if not rec.supplier_code or not rec.supplier_code.strip():
                raise UserError("Supplier code is required.")
            if not rec.name or not rec.name.strip():
                raise UserError("Supplier name is required.")
            if rec.email and not _EMAIL_RE.match(rec.email.strip()):
                raise UserError("Invalid supplier email address.")

    @classmethod
    def create(cls, vlist):
        prepared = []
        for vals in vlist:
            v = vals.copy()
            v["supplier_code"] = _normalize_code(v.get("supplier_code"))
            if "name" in v and v["name"] is not None:
                v["name"] = v["name"].strip()
            if "email" in v and v["email"] is not None:
                v["email"] = v["email"].strip() or None
            if "company" not in v or v["company"] is None:
                v["company"] = Transaction().context.get("company")
            prepared.append(v)
        records = super().create(prepared)
        for rec in records:
            _emit_inventory_audit(
                company_id=rec.company.id,
                entity_type="supplier",
                entity_id=rec.id,
                event_type="supplier_created",
                detail=f"code={rec.supplier_code};party_id={rec.party.id};name={rec.name}",
            )
        return records

    @classmethod
    def write(cls, *args):
        actions = iter(args)
        new_args = []
        for records, values in zip(actions, actions):
            v = values.copy()
            if "supplier_code" in v:
                v["supplier_code"] = _normalize_code(v["supplier_code"])
            if "name" in v and v["name"] is not None:
                v["name"] = v["name"].strip()
            if "email" in v and v["email"] is not None:
                v["email"] = v["email"].strip() or None
            new_args.extend([records, v])
        super().write(*new_args)
        actions = iter(new_args)
        for records, values in zip(actions, actions):
            for rec in records:
                ev = "supplier_updated"
                if "active" in values and len(values) == 1:
                    ev = "supplier_activated" if values["active"] else "supplier_deactivated"
                _emit_inventory_audit(
                    company_id=rec.company.id,
                    entity_type="supplier",
                    entity_id=rec.id,
                    event_type=ev,
                    detail=f"code={rec.supplier_code};fields={sorted(values.keys())};active={rec.active}",
                )


class PurchaseRequisition(Workflow, ModelSQL, ModelView):
    """Non-GL purchase requisition with maker-checker approval workflow."""

    __name__ = "inqilab.purchase.requisition"
    _transition_state = "state"

    company = fields.Many2One("company.company", "Company", required=True)
    req_number = fields.Char("Requisition Number", required=True)
    warehouse = fields.Many2One(
        "stock.location",
        "Warehouse",
        required=True,
        domain=[("type", "=", "warehouse")],
    )
    notes = fields.Text("Notes")
    rejection_reason = fields.Text("Rejection Reason")
    requested_by = fields.Char("Requested By", required=True, readonly=True)
    approved_by = fields.Char("Approved By", readonly=True)
    lines = fields.One2Many("inqilab.purchase.requisition.line", "requisition", "Lines")
    state = fields.Selection(
        [
            ("draft", "Draft"),
            ("submitted", "Submitted"),
            ("approved", "Approved"),
            ("rejected", "Rejected"),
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
                "company_req_number_uniq",
                Unique(t, t.company, t.req_number),
                "Requisition number must be unique per company.",
            ),
        ]
        cls._transitions |= {
            ("draft", "submitted"),
            ("draft", "cancelled"),
            ("submitted", "approved"),
            ("submitted", "rejected"),
            ("submitted", "cancelled"),
        }

    @staticmethod
    def default_state():
        return "draft"

    @classmethod
    @ModelView.button
    @Workflow.transition("submitted")
    def submit(cls, records):
        for rec in records:
            _emit_inventory_audit(
                company_id=rec.company.id,
                entity_type="purchase_requisition",
                entity_id=rec.id,
                event_type="requisition_submitted",
                detail=f"req_number={rec.req_number}",
            )

    @classmethod
    @ModelView.button
    @Workflow.transition("approved")
    def approve(cls, records):
        for rec in records:
            _emit_inventory_audit(
                company_id=rec.company.id,
                entity_type="purchase_requisition",
                entity_id=rec.id,
                event_type="requisition_approved",
                detail=f"req_number={rec.req_number};by={rec.approved_by}",
            )

    @classmethod
    @ModelView.button
    @Workflow.transition("rejected")
    def reject(cls, records):
        for rec in records:
            _emit_inventory_audit(
                company_id=rec.company.id,
                entity_type="purchase_requisition",
                entity_id=rec.id,
                event_type="requisition_rejected",
                detail=f"req_number={rec.req_number};reason={rec.rejection_reason or ''}",
            )

    @classmethod
    @ModelView.button
    @Workflow.transition("cancelled")
    def cancel(cls, records):
        for rec in records:
            _emit_inventory_audit(
                company_id=rec.company.id,
                entity_type="purchase_requisition",
                entity_id=rec.id,
                event_type="requisition_cancelled",
                detail=f"req_number={rec.req_number}",
            )


class PurchaseRequisitionLine(ModelSQL, ModelView):
    __name__ = "inqilab.purchase.requisition.line"

    requisition = fields.Many2One(
        "inqilab.purchase.requisition", "Requisition", required=True, ondelete="CASCADE"
    )
    product = fields.Many2One(
        "product.product",
        "Product",
        required=True,
        domain=[("template.type", "=", "goods")],
    )
    requested_qty = fields.Float("Requested Quantity", required=True)
    notes = fields.Char("Notes")

    @classmethod
    def validate(cls, records):
        super().validate(records)
        for rec in records:
            if rec.requested_qty is None or float(rec.requested_qty) <= 0:
                raise UserError("Requested quantity must be greater than zero.")


class PurchaseOrder(Workflow, ModelSQL, ModelView):
    """Non-GL purchase order (unique PO number per company, no accounting/GL)."""

    __name__ = "inqilab.purchase.order"
    _transition_state = "state"

    company = fields.Many2One("company.company", "Company", required=True)
    po_number = fields.Char("PO Number", required=True)
    requisition = fields.Many2One("inqilab.purchase.requisition", "Requisition")
    supplier = fields.Many2One("inqilab.supplier", "Supplier", required=True)
    warehouse = fields.Many2One(
        "stock.location",
        "Warehouse",
        required=True,
        domain=[("type", "=", "warehouse")],
    )
    notes = fields.Text("Notes")
    rejection_reason = fields.Text("Rejection Reason")
    requested_by = fields.Char("Requested By", required=True, readonly=True)
    approved_by = fields.Char("Approved By", readonly=True)
    lines = fields.One2Many("inqilab.purchase.order.line", "purchase_order", "Lines")
    state = fields.Selection(
        [
            ("draft", "Draft"),
            ("submitted", "Submitted"),
            ("approved", "Approved"),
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
                "company_po_number_uniq",
                Unique(t, t.company, t.po_number),
                "PO number must be unique per company.",
            ),
        ]
        cls._transitions |= {
            ("draft", "submitted"),
            ("draft", "cancelled"),
            ("submitted", "approved"),
            ("submitted", "cancelled"),
            ("approved", "partially_received"),
            ("approved", "received"),
            ("approved", "cancelled"),
            ("partially_received", "received"),
        }

    @staticmethod
    def default_state():
        return "draft"

    @classmethod
    @ModelView.button
    @Workflow.transition("submitted")
    def submit(cls, records):
        for rec in records:
            _emit_inventory_audit(
                company_id=rec.company.id,
                entity_type="purchase_order",
                entity_id=rec.id,
                event_type="po_submitted",
                detail=f"po_number={rec.po_number}",
            )

    @classmethod
    @ModelView.button
    @Workflow.transition("approved")
    def approve(cls, records):
        for rec in records:
            _emit_inventory_audit(
                company_id=rec.company.id,
                entity_type="purchase_order",
                entity_id=rec.id,
                event_type="po_approved",
                detail=f"po_number={rec.po_number};by={rec.approved_by}",
            )

    @classmethod
    @ModelView.button
    @Workflow.transition("cancelled")
    def cancel(cls, records):
        for rec in records:
            _emit_inventory_audit(
                company_id=rec.company.id,
                entity_type="purchase_order",
                entity_id=rec.id,
                event_type="po_cancelled",
                detail=f"po_number={rec.po_number}",
            )


class PurchaseOrderLine(ModelSQL, ModelView):
    __name__ = "inqilab.purchase.order.line"

    purchase_order = fields.Many2One(
        "inqilab.purchase.order", "Purchase Order", required=True, ondelete="CASCADE"
    )
    product = fields.Many2One(
        "product.product",
        "Product",
        required=True,
        domain=[("template.type", "=", "goods")],
    )
    ordered_qty = fields.Float("Ordered Quantity", required=True)
    received_qty = fields.Float("Received Quantity", required=True, readonly=True)

    @staticmethod
    def default_received_qty():
        return 0.0

    @classmethod
    def validate(cls, records):
        super().validate(records)
        for rec in records:
            if float(rec.ordered_qty or 0.0) <= 0:
                raise UserError("Ordered quantity must be greater than zero.")
            if float(rec.received_qty or 0.0) < 0:
                raise UserError("Received quantity cannot be negative.")
            if float(rec.received_qty or 0.0) > float(rec.ordered_qty or 0.0) + 1e-9:
                raise UserError("Received quantity cannot exceed ordered quantity.")


class GoodsReceivedNote(Workflow, ModelSQL, ModelView):
    """Goods Received Note (GRN) linked to an approved Purchase Order (non-GL)."""

    __name__ = "inqilab.goods.received_note"
    _transition_state = "state"

    company = fields.Many2One("company.company", "Company", required=True)
    grn_number = fields.Char("GRN Number", required=True)
    purchase_order = fields.Many2One("inqilab.purchase.order", "Purchase Order", required=True)
    supplier = fields.Many2One("inqilab.supplier", "Supplier", required=True)
    warehouse = fields.Many2One(
        "stock.location",
        "Warehouse",
        required=True,
        domain=[("type", "=", "warehouse")],
    )
    notes = fields.Text("Notes")
    posted_by = fields.Char("Posted By", readonly=True)
    lines = fields.One2Many("inqilab.goods.received_note.line", "grn", "Lines")
    state = fields.Selection(
        [
            ("draft", "Draft"),
            ("posted", "Posted"),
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
                "company_grn_number_uniq",
                Unique(t, t.company, t.grn_number),
                "GRN number must be unique per company.",
            ),
        ]
        cls._transitions |= {
            ("draft", "posted"),
            ("draft", "cancelled"),
        }

    @staticmethod
    def default_state():
        return "draft"

    @classmethod
    @ModelView.button
    @Workflow.transition("posted")
    def post(cls, records):
        for rec in records:
            _emit_inventory_audit(
                company_id=rec.company.id,
                entity_type="grn",
                entity_id=rec.id,
                event_type="grn_posted",
                detail=f"grn_number={rec.grn_number};po={rec.purchase_order.po_number}",
            )


class GoodsReceivedNoteLine(ModelSQL, ModelView):
    __name__ = "inqilab.goods.received_note.line"

    grn = fields.Many2One(
        "inqilab.goods.received_note", "GRN", required=True, ondelete="CASCADE"
    )
    po_line = fields.Many2One("inqilab.purchase.order.line", "PO Line", required=True)
    product = fields.Many2One(
        "product.product",
        "Product",
        required=True,
        domain=[("template.type", "=", "goods")],
    )
    received_qty = fields.Float("Received Quantity", required=True)
    rejected_qty = fields.Float("Rejected Quantity")
    returned_qty = fields.Float("Returned Quantity", readonly=True)

    @staticmethod
    def default_rejected_qty():
        return 0.0

    @staticmethod
    def default_returned_qty():
        return 0.0


class PurchaseReturn(Workflow, ModelSQL, ModelView):
    """Non-GL purchase return linked to a posted GRN."""

    __name__ = "inqilab.purchase.return"
    _transition_state = "state"

    company = fields.Many2One("company.company", "Company", required=True)
    return_number = fields.Char("Return Number", required=True)
    grn = fields.Many2One("inqilab.goods.received_note", "GRN", required=True)
    supplier = fields.Many2One("inqilab.supplier", "Supplier", required=True)
    warehouse = fields.Many2One(
        "stock.location",
        "Warehouse",
        required=True,
        domain=[("type", "=", "warehouse")],
    )
    notes = fields.Text("Notes")
    posted_by = fields.Char("Posted By", readonly=True)
    lines = fields.One2Many("inqilab.purchase.return.line", "purchase_return", "Lines")
    state = fields.Selection(
        [
            ("draft", "Draft"),
            ("posted", "Posted"),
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
                "company_return_number_uniq",
                Unique(t, t.company, t.return_number),
                "Return number must be unique per company.",
            ),
        ]
        cls._transitions |= {
            ("draft", "posted"),
            ("draft", "cancelled"),
        }

    @staticmethod
    def default_state():
        return "draft"

    @classmethod
    @ModelView.button
    @Workflow.transition("posted")
    def post(cls, records):
        for rec in records:
            _emit_inventory_audit(
                company_id=rec.company.id,
                entity_type="purchase_return",
                entity_id=rec.id,
                event_type="purchase_return_posted",
                detail=f"return_number={rec.return_number};grn={rec.grn.grn_number}",
            )


class PurchaseReturnLine(ModelSQL, ModelView):
    __name__ = "inqilab.purchase.return.line"

    purchase_return = fields.Many2One(
        "inqilab.purchase.return", "Purchase Return", required=True, ondelete="CASCADE"
    )
    grn_line = fields.Many2One("inqilab.goods.received_note.line", "GRN Line", required=True)
    product = fields.Many2One(
        "product.product",
        "Product",
        required=True,
        domain=[("template.type", "=", "goods")],
    )
    return_qty = fields.Float("Return Quantity", required=True)
    reason = fields.Char("Reason", required=True)

    @classmethod
    def validate(cls, records):
        super().validate(records)
        for rec in records:
            if float(rec.return_qty or 0.0) <= 0:
                raise UserError("Return quantity must be greater than zero.")
