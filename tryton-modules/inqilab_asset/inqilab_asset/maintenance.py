"""Physical Fixed Asset Maintenance models & lifecycle (M2-1.4 — operational cost only)."""

from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal

from trytond.exceptions import UserError
from trytond.model import ModelSQL, ModelView, Workflow, fields
from trytond.pool import Pool
from trytond.pyson import Eval
from trytond.transaction import Transaction

from .asset import ALLOWED_LOCATION_TYPES

NON_MAINTAINABLE_ASSET_STATUSES = frozenset({"retired", "disposed"})
ACTIVE_MAINTENANCE_STATES = frozenset({"pending", "approved", "in_progress"})
BLOCKING_MAINTENANCE_STATES = frozenset({"approved", "in_progress"})
TERMINAL_MAINTENANCE_STATES = frozenset({"completed", "rejected", "cancelled"})


def _validate_service_provider_and_technician(
    *,
    company_id: int,
    start_date,
    service_provider,
    technician_employee,
    technician_name: str | None,
) -> None:
    if service_provider is not None and not service_provider.active:
        raise UserError("Selected service provider party is inactive.")
    if technician_employee is not None:
        if technician_employee.company.id != company_id:
            raise UserError("Technician employee must belong to the same company as the asset.")
        if technician_employee.start_date and start_date < technician_employee.start_date:
            raise UserError("Technician employee is not yet active on the maintenance start date.")
        if technician_employee.end_date and start_date > technician_employee.end_date:
            raise UserError("Technician employee is no longer active on the maintenance start date.")
    if technician_name is not None and not technician_name.strip():
        raise UserError("Technician name cannot be blank when provided.")


def _asset_has_blocking_maintenance(asset_id: int) -> bool:
    Maintenance = Pool().get("inqilab.asset.maintenance")
    return bool(
        Maintenance.search(
            [("asset", "=", asset_id), ("state", "in", list(BLOCKING_MAINTENANCE_STATES))],
            limit=1,
        )
    )


def _record_maintenance_audit(rec, event_type: str, detail: str | None = None) -> None:
    tx = Transaction()
    if tx.context.get("_skip_asset_audit"):
        return
    Audit = Pool().get("inqilab.asset.audit")
    actor_uid = tx.user if tx.user and tx.user > 0 else None
    actor_subject = (
        getattr(rec, "executed_by_subject", None)
        or getattr(rec, "approved_by_subject", None)
        or getattr(rec, "requested_by_subject", None)
        or tx.context.get("_audit_actor_subject")
        or (f"tryton-uid:{tx.user}" if tx.user else "system")
    )
    Audit.create(
        [
            {
                "company": rec.company.id,
                "asset": rec.asset.id,
                "maintenance": rec.id,
                "event_type": event_type,
                "actor_user": actor_uid,
                "actor_subject": str(actor_subject),
                "detail": detail,
                "occurred_at": datetime.now(timezone.utc).replace(tzinfo=None),
            }
        ]
    )


class AssetMaintenance(Workflow, ModelSQL, ModelView):
    """Company-scoped physical asset maintenance request & execution (no GL/depreciation)."""

    __name__ = "inqilab.asset.maintenance"
    _transition_state = "state"

    company = fields.Many2One("company.company", "Company", required=True)
    asset = fields.Many2One(
        "inqilab.asset",
        "Asset",
        required=True,
        domain=[("company", "=", Eval("company", -1))],
    )
    maintenance_type = fields.Selection(
        [
            ("preventive", "Preventive"),
            ("corrective", "Corrective"),
            ("inspection", "Inspection"),
            ("calibration", "Calibration"),
        ],
        "Maintenance Type",
        required=True,
    )
    title = fields.Char("Title", required=True)
    description = fields.Text("Description")
    service_provider = fields.Many2One("party.party", "Service Provider")
    technician_employee = fields.Many2One(
        "company.employee",
        "Technician Employee",
        domain=[("company", "=", Eval("company", -1))],
    )
    technician_name = fields.Char("External Technician Name")
    location = fields.Many2One(
        "stock.location",
        "Maintenance Location",
        required=True,
        domain=[("type", "in", ["warehouse", "storage"])],
    )
    start_date = fields.Date("Start Date", required=True)
    expected_completion_date = fields.Date("Expected Completion Date")
    actual_completion_date = fields.Date("Actual Completion Date")
    operational_cost = fields.Numeric("Operational Cost", digits=(16, 2))
    currency = fields.Many2One("currency.currency", "Currency")
    notes = fields.Text("Notes")
    rejection_reason = fields.Text("Rejection Reason")
    cancellation_reason = fields.Text("Cancellation Reason")
    requested_by = fields.Many2One("res.user", "Requested By", readonly=True)
    approved_by = fields.Many2One("res.user", "Approved By", readonly=True)
    executed_by = fields.Many2One("res.user", "Executed By", readonly=True)
    requested_by_subject = fields.Char("Requested By Subject", readonly=True)
    approved_by_subject = fields.Char("Approved By Subject", readonly=True)
    executed_by_subject = fields.Char("Executed By Subject", readonly=True)
    state = fields.Selection(
        [
            ("pending", "Pending Approval"),
            ("approved", "Approved"),
            ("in_progress", "In Progress"),
            ("completed", "Completed"),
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
            ("approved", "in_progress"),
            ("approved", "cancelled"),
            ("in_progress", "completed"),
        }

    @classmethod
    def __register__(cls, module_name):
        super().__register__(module_name)
        cursor = Transaction().connection.cursor()
        cursor.execute(
            "CREATE UNIQUE INDEX IF NOT EXISTS "
            "idx_inqilab_asset_one_active_maintenance "
            f"ON {cls._table} (asset) WHERE state IN ('pending', 'approved', 'in_progress')"
        )

    @staticmethod
    def default_state():
        return "pending"

    @staticmethod
    def default_maintenance_type():
        return "corrective"

    @staticmethod
    def default_company():
        return Transaction().context.get("company")

    @classmethod
    def validate(cls, records):
        super().validate(records)
        for rec in records:
            if rec.asset.company != rec.company:
                raise UserError("Maintenance asset must belong to the same company.")
            if not rec.title or not rec.title.strip():
                raise UserError("Maintenance title cannot be empty.")
            if not rec.location or rec.location.type not in ALLOWED_LOCATION_TYPES:
                raise UserError("Maintenance location must be a warehouse or storage location.")
            _validate_service_provider_and_technician(
                company_id=rec.company.id,
                start_date=rec.start_date,
                service_provider=rec.service_provider,
                technician_employee=rec.technician_employee,
                technician_name=rec.technician_name,
            )
            if rec.expected_completion_date and rec.expected_completion_date < rec.start_date:
                raise UserError("Expected completion date cannot be earlier than start date.")
            if rec.actual_completion_date and rec.actual_completion_date < rec.start_date:
                raise UserError("Actual completion date cannot be earlier than start date.")
            if rec.operational_cost is not None and rec.operational_cost < Decimal("0"):
                raise UserError("Operational maintenance cost cannot be negative.")

    @classmethod
    def create(cls, vlist):
        allow_state = bool(Transaction().context.get("_allow_maintenance_state"))
        prepared = []
        for vals in vlist:
            v = vals.copy()
            if "company" not in v or v["company"] is None:
                v["company"] = Transaction().context.get("company")
            if not allow_state:
                if "state" in v and v["state"] != "pending":
                    raise UserError("Maintenance requests must be created in 'pending' state.")
                v["state"] = "pending"
            if "technician_name" in v and v["technician_name"] is not None:
                v["technician_name"] = v["technician_name"].strip()
            prepared.append(v)
        records = super().create(prepared)
        for rec in records:
            _record_maintenance_audit(
                rec,
                "maintenance_created",
                detail=f"type={rec.maintenance_type};state={rec.state}",
            )
        return records

    @classmethod
    def write(cls, *args):
        allow_state = bool(Transaction().context.get("_allow_maintenance_state"))
        actions = iter(args)
        for records, values in zip(actions, actions):
            if any(r.state in TERMINAL_MAINTENANCE_STATES for r in records):
                raise UserError("Completed, rejected, or cancelled maintenance records are immutable.")
            if "state" in values and not allow_state:
                raise UserError("Maintenance state can only be changed via workflow transitions.")
        return super().write(*args)

    @classmethod
    def delete(cls, records):
        raise UserError("Maintenance history records cannot be deleted.")

    @classmethod
    @ModelView.button
    @Workflow.transition("approved")
    def approve(cls, records):
        tx = Transaction()
        Asset = Pool().get("inqilab.asset")
        for rec in records:
            tx.database.lock_records(tx.connection, Asset._table, [rec.asset.id])
            asset = Asset(rec.asset.id)
            if asset.status in NON_MAINTAINABLE_ASSET_STATUSES:
                raise UserError(
                    f"Asset '{asset.asset_code}' in status '{asset.status}' cannot undergo maintenance."
                )
            _record_maintenance_audit(
                rec,
                "maintenance_approved",
                detail=f"type={rec.maintenance_type}",
            )

    @classmethod
    @ModelView.button
    @Workflow.transition("rejected")
    def reject(cls, records):
        for rec in records:
            _record_maintenance_audit(
                rec,
                "maintenance_rejected",
                detail=f"type={rec.maintenance_type}",
            )

    @classmethod
    @ModelView.button
    @Workflow.transition("in_progress")
    def start(cls, records):
        tx = Transaction()
        Asset = Pool().get("inqilab.asset")
        for rec in records:
            tx.database.lock_records(tx.connection, Asset._table, [rec.asset.id])
            asset = Asset(rec.asset.id)
            if asset.status in NON_MAINTAINABLE_ASSET_STATUSES:
                raise UserError(
                    f"Asset '{asset.asset_code}' in status '{asset.status}' cannot start maintenance."
                )
            _record_maintenance_audit(
                rec,
                "maintenance_started",
                detail=f"type={rec.maintenance_type}",
            )

    @classmethod
    @ModelView.button
    @Workflow.transition("completed")
    def complete(cls, records):
        for rec in records:
            if not rec.actual_completion_date:
                raise UserError("Actual completion date is required when completing maintenance.")
            if rec.actual_completion_date < rec.start_date:
                raise UserError("Actual completion date cannot be earlier than start date.")
            _record_maintenance_audit(
                rec,
                "maintenance_completed",
                detail=f"type={rec.maintenance_type};actual_completion_date={rec.actual_completion_date}",
            )

    @classmethod
    @ModelView.button
    @Workflow.transition("cancelled")
    def cancel(cls, records):
        for rec in records:
            _record_maintenance_audit(
                rec,
                "maintenance_cancelled",
                detail=f"type={rec.maintenance_type}",
            )
