"""Phase 3B-2 Stock Control models: Reorder Rules, Adjustment Approval, Inventory Audit.

Strictly non-GL / non-accounting (OD-04 excluded). Keeps `inqilab.inventory.audit`
completely separate from `inqilab.asset.audit`.
"""

from __future__ import annotations

from datetime import datetime, timezone

from trytond.exceptions import UserError
from trytond.model import ModelSQL, ModelView, Unique, Workflow, fields
from trytond.pool import Pool
from trytond.pyson import Eval
from trytond.transaction import Transaction

from .asset import ALLOWED_LOCATION_TYPES

TERMINAL_ADJUSTMENT_STATES = frozenset({"approved", "rejected", "cancelled"})

ADJUSTMENT_REASON_CODES = (
    ("count_variance", "Count Variance"),
    ("damage", "Damaged Stock"),
    ("loss", "Lost / Shrinkage"),
    ("expiry", "Expired Stock"),
    ("correction", "Data Correction"),
    ("found", "Found Stock"),
    ("other", "Other"),
)


def _emit_inventory_audit(
    *,
    company_id: int,
    entity_type: str,
    entity_id: int,
    event_type: str,
    detail: str | None = None,
) -> None:
    tx = Transaction()
    if tx.context.get("_skip_inventory_audit"):
        return
    Audit = Pool().get("inqilab.inventory.audit")
    actor_uid = tx.user if tx.user and tx.user > 0 else None
    actor_subject = (
        tx.context.get("_audit_actor_subject")
        or (f"tryton-uid:{tx.user}" if tx.user else "system")
    )
    Audit.create(
        [
            {
                "company": company_id,
                "entity_type": entity_type,
                "entity_id": int(entity_id),
                "event_type": event_type,
                "actor_user": actor_uid,
                "actor_subject": str(actor_subject),
                "detail": detail,
                "occurred_at": datetime.now(timezone.utc).replace(tzinfo=None),
            }
        ]
    )


class StockReorderRule(ModelSQL, ModelView):
    """Company- and location-scoped minimum stock & reorder threshold rule."""

    __name__ = "inqilab.stock.reorder_rule"

    company = fields.Many2One("company.company", "Company", required=True)
    product = fields.Many2One(
        "product.product",
        "Product",
        required=True,
        domain=[("template.type", "=", "goods")],
    )
    location = fields.Many2One(
        "stock.location",
        "Location",
        required=True,
        domain=[("type", "in", ["warehouse", "storage"])],
    )
    min_qty = fields.Float("Minimum Quantity", required=True)
    reorder_qty = fields.Float("Reorder Threshold", required=True)
    target_qty = fields.Float("Target Quantity", required=True)
    active = fields.Boolean("Active")

    @classmethod
    def __setup__(cls):
        super().__setup__()
        t = cls.__table__()
        cls._sql_constraints = [
            (
                "company_product_location_uniq",
                Unique(t, t.company, t.product, t.location),
                "A reorder rule already exists for this company, product, and location.",
            ),
        ]

    @staticmethod
    def default_active():
        return True

    @staticmethod
    def default_company():
        return Transaction().context.get("company")

    @classmethod
    def validate(cls, rules):
        super().validate(rules)
        for rec in rules:
            if rec.product and rec.product.template.type != "goods":
                raise UserError("Reorder rules apply only to consumable ('goods') products.")
            if rec.location and rec.location.type not in ALLOWED_LOCATION_TYPES:
                raise UserError("Reorder rule location must be a warehouse or storage location.")
            if rec.min_qty < 0 or rec.reorder_qty < 0 or rec.target_qty < 0:
                raise UserError("Reorder rule quantities cannot be negative.")
            if rec.reorder_qty < rec.min_qty:
                raise UserError("Reorder threshold cannot be less than minimum quantity.")
            if rec.target_qty > 0 and rec.target_qty < rec.reorder_qty:
                raise UserError("Target quantity cannot be less than reorder threshold.")

    @classmethod
    def create(cls, vlist):
        records = super().create(vlist)
        for rec in records:
            _emit_inventory_audit(
                company_id=rec.company.id,
                entity_type="reorder_rule",
                entity_id=rec.id,
                event_type="reorder_rule_created",
                detail=f"product_id={rec.product.id};location_id={rec.location.id};min={rec.min_qty};reorder={rec.reorder_qty};target={rec.target_qty}",
            )
        return records

    @classmethod
    def write(cls, *args):
        super().write(*args)
        actions = iter(args)
        for records, values in zip(actions, actions):
            for rec in records:
                _emit_inventory_audit(
                    company_id=rec.company.id,
                    entity_type="reorder_rule",
                    entity_id=rec.id,
                    event_type="reorder_rule_updated",
                    detail=f"fields={sorted(values.keys())};active={rec.active}",
                )


class StockAdjustmentRequest(Workflow, ModelSQL, ModelView):
    """Maker-checker approval workflow for consumable stock quantity adjustments."""

    __name__ = "inqilab.stock.adjustment_request"
    _transition_state = "state"

    company = fields.Many2One("company.company", "Company", required=True)
    location = fields.Many2One(
        "stock.location",
        "Location",
        required=True,
        domain=[("type", "in", ["warehouse", "storage"])],
    )
    product = fields.Many2One(
        "product.product",
        "Product",
        required=True,
        domain=[("template.type", "=", "goods")],
    )
    adjustment_qty = fields.Float("Adjustment Quantity (Delta)", required=True)
    expected_on_hand = fields.Float("Expected On-Hand", readonly=True)
    resulting_qty = fields.Float("Resulting Quantity", readonly=True)
    reason_code = fields.Selection(
        list(ADJUSTMENT_REASON_CODES),
        "Reason Code",
        required=True,
    )
    notes = fields.Text("Notes")
    rejection_reason = fields.Text("Rejection Reason")
    cancellation_reason = fields.Text("Cancellation Reason")
    requested_by = fields.Char("Requested By", required=True, readonly=True)
    approved_by = fields.Char("Approved/Decided By", readonly=True)
    requested_at = fields.DateTime("Requested At", required=True, readonly=True)
    decided_at = fields.DateTime("Decided At", readonly=True)
    state = fields.Selection(
        [
            ("pending", "Pending Approval"),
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
        cls._transitions |= {
            ("pending", "approved"),
            ("pending", "rejected"),
            ("pending", "cancelled"),
        }

    @staticmethod
    def default_state():
        return "pending"

    @staticmethod
    def default_company():
        return Transaction().context.get("company")

    @classmethod
    def validate(cls, records):
        super().validate(records)
        for rec in records:
            if rec.product and rec.product.template.type != "goods":
                raise UserError("Stock adjustments apply only to consumable ('goods') products.")
            if rec.location and rec.location.type not in ALLOWED_LOCATION_TYPES:
                raise UserError("Adjustment location must be a warehouse or storage location.")
            if abs(float(rec.adjustment_qty or 0.0)) < 1e-9:
                raise UserError("Adjustment quantity delta must be non-zero.")

    @classmethod
    def create(cls, vlist):
        prepared = []
        now = datetime.now(timezone.utc).replace(tzinfo=None)
        for vals in vlist:
            v = vals.copy()
            if "company" not in v or v["company"] is None:
                v["company"] = Transaction().context.get("company")
            if "state" in v and v["state"] != "pending":
                raise UserError("Adjustment requests must be created in 'pending' state.")
            v["state"] = "pending"
            v.setdefault("requested_at", now)
            prepared.append(v)
        records = super().create(prepared)
        for rec in records:
            _emit_inventory_audit(
                company_id=rec.company.id,
                entity_type="adjustment_request",
                entity_id=rec.id,
                event_type="adjustment_requested",
                detail=f"product_id={rec.product.id};location_id={rec.location.id};delta={rec.adjustment_qty};reason={rec.reason_code}",
            )
        return records

    @classmethod
    def write(cls, *args):
        allow_state = bool(Transaction().context.get("_allow_adjustment_state"))
        actions = iter(args)
        for records, values in zip(actions, actions):
            if any(r.state in TERMINAL_ADJUSTMENT_STATES for r in records):
                raise UserError("Approved, rejected, or cancelled adjustment requests are immutable.")
            if "state" in values and not allow_state:
                raise UserError("Adjustment state can only be changed via workflow transitions.")
        return super().write(*args)

    @classmethod
    def delete(cls, records):
        raise UserError("Stock adjustment request history cannot be deleted.")

    @classmethod
    @ModelView.button
    @Workflow.transition("approved")
    def approve(cls, records):
        for rec in records:
            _emit_inventory_audit(
                company_id=rec.company.id,
                entity_type="adjustment_request",
                entity_id=rec.id,
                event_type="adjustment_approved",
                detail=f"product_id={rec.product.id};location_id={rec.location.id};delta={rec.adjustment_qty};by={rec.approved_by}",
            )

    @classmethod
    @ModelView.button
    @Workflow.transition("rejected")
    def reject(cls, records):
        for rec in records:
            _emit_inventory_audit(
                company_id=rec.company.id,
                entity_type="adjustment_request",
                entity_id=rec.id,
                event_type="adjustment_rejected",
                detail=f"reason={rec.rejection_reason or ''};by={rec.approved_by}",
            )

    @classmethod
    @ModelView.button
    @Workflow.transition("cancelled")
    def cancel(cls, records):
        for rec in records:
            _emit_inventory_audit(
                company_id=rec.company.id,
                entity_type="adjustment_request",
                entity_id=rec.id,
                event_type="adjustment_cancelled",
                detail=f"reason={rec.cancellation_reason or ''}",
            )


class InventoryAuditLog(ModelSQL, ModelView):
    """Strictly append-only consumable/stock audit trail (separate from inqilab.asset.audit)."""

    __name__ = "inqilab.inventory.audit"

    company = fields.Many2One("company.company", "Company", required=True)
    entity_type = fields.Char("Entity Type", required=True, readonly=True)
    entity_id = fields.Integer("Entity ID", required=True, readonly=True)
    event_type = fields.Char("Event Type", required=True, readonly=True)
    actor_user = fields.Many2One("res.user", "Actor User", readonly=True)
    actor_subject = fields.Char("Actor Subject", required=True, readonly=True)
    detail = fields.Text("Detail", readonly=True)
    occurred_at = fields.DateTime("Occurred At", required=True, readonly=True)

    @classmethod
    def write(cls, *args):
        raise UserError("Inventory audit log records are append-only and cannot be modified.")

    @classmethod
    def delete(cls, records):
        raise UserError("Inventory audit log records are append-only and cannot be deleted.")
