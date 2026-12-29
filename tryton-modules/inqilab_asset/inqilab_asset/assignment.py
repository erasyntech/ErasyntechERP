"""Physical Fixed Asset Assignment, Transfer, and Audit models (M2-1.3)."""

from __future__ import annotations

from datetime import datetime, timezone

from trytond.exceptions import UserError
from trytond.model import ModelSQL, ModelView, Workflow, fields
from trytond.pool import Pool
from trytond.pyson import Eval
from trytond.transaction import Transaction

from .asset import ALLOWED_LOCATION_TYPES

NON_ASSIGNABLE_ASSET_STATUSES = frozenset({"retired", "disposed"})


def _validate_employee_for_company(employee, company_id: int, effective_date) -> None:
    if not employee or employee.company.id != company_id:
        raise UserError("Assignee employee must belong to the same company as the asset.")
    if employee.start_date and effective_date < employee.start_date:
        raise UserError("Assignee employee is not yet active on the effective date.")
    if employee.end_date and effective_date > employee.end_date:
        raise UserError("Assignee employee is no longer active on the effective date.")


def _validate_asset_assignable(asset) -> None:
    if asset.status in NON_ASSIGNABLE_ASSET_STATUSES:
        raise UserError(
            f"Asset '{asset.asset_code}' in status '{asset.status}' cannot be assigned or transferred."
        )


def _validate_location(location) -> None:
    if not location or location.type not in ALLOWED_LOCATION_TYPES:
        raise UserError("Location must be a warehouse or storage location.")


def _actor_for_record(rec) -> tuple[int | None, str]:
    tx = Transaction()
    uid = tx.user if tx.user and tx.user > 0 else None
    subj = (
        getattr(rec, "executed_by_subject", None)
        or getattr(rec, "approved_by_subject", None)
        or getattr(rec, "requested_by_subject", None)
        or tx.context.get("_audit_actor_subject")
        or (f"tryton-uid:{tx.user}" if tx.user else "system")
    )
    return uid, str(subj)


def _record_audit(
    *,
    company_id: int,
    asset_id: int,
    event_type: str,
    actor_user_id: int | None,
    actor_subject: str,
    assignment_id: int | None = None,
    transfer_id: int | None = None,
    detail: str | None = None,
) -> None:
    Audit = Pool().get("inqilab.asset.audit")
    Audit.create(
        [
            {
                "company": company_id,
                "asset": asset_id,
                "event_type": event_type,
                "actor_user": actor_user_id,
                "actor_subject": actor_subject,
                "assignment": assignment_id,
                "transfer": transfer_id,
                "detail": detail,
                "occurred_at": datetime.now(timezone.utc).replace(tzinfo=None),
            }
        ]
    )


class AssetAssignment(Workflow, ModelSQL, ModelView):
    """Company-scoped physical asset assignment to a company.employee."""

    __name__ = "inqilab.asset.assignment"
    _transition_state = "state"

    company = fields.Many2One("company.company", "Company", required=True)
    asset = fields.Many2One(
        "inqilab.asset",
        "Asset",
        required=True,
        domain=[("company", "=", Eval("company", -1))],
    )
    employee = fields.Many2One(
        "company.employee",
        "Employee",
        required=True,
        domain=[("company", "=", Eval("company", -1))],
    )
    location = fields.Many2One(
        "stock.location",
        "Location",
        required=True,
        domain=[("type", "in", ["warehouse", "storage"])],
    )
    effective_date = fields.Date("Effective Date", required=True)
    return_date = fields.Date("Return Date")
    notes = fields.Text("Notes")
    rejection_reason = fields.Text("Rejection Reason")
    requested_by = fields.Many2One("res.user", "Requested By", readonly=True)
    approved_by = fields.Many2One("res.user", "Approved By", readonly=True)
    executed_by = fields.Many2One("res.user", "Executed By", readonly=True)
    requested_by_subject = fields.Char("Requested By Subject", readonly=True)
    approved_by_subject = fields.Char("Approved By Subject", readonly=True)
    executed_by_subject = fields.Char("Executed By Subject", readonly=True)
    state = fields.Selection(
        [
            ("pending", "Pending Approval"),
            ("active", "Active"),
            ("returned", "Returned"),
            ("rejected", "Rejected"),
        ],
        "State",
        required=True,
        readonly=True,
    )

    @classmethod
    def __setup__(cls):
        super().__setup__()
        cls._transitions |= {
            ("pending", "active"),
            ("pending", "rejected"),
            ("active", "returned"),
        }

    @classmethod
    def __register__(cls, module_name):
        super().__register__(module_name)
        cursor = Transaction().connection.cursor()
        cursor.execute(
            "CREATE UNIQUE INDEX IF NOT EXISTS "
            "idx_inqilab_asset_one_active_assignment "
            f"ON {cls._table} (asset) WHERE state = 'active'"
        )

    @staticmethod
    def default_state():
        return "pending"

    @staticmethod
    def default_company():
        return Transaction().context.get("company")

    @classmethod
    def validate(cls, assignments):
        super().validate(assignments)
        for rec in assignments:
            if rec.asset.company != rec.company:
                raise UserError("Assignment asset must belong to the same company.")
            _validate_employee_for_company(rec.employee, rec.company.id, rec.effective_date)
            _validate_location(rec.location)
            if rec.return_date and rec.return_date < rec.effective_date:
                raise UserError("Return date cannot be earlier than effective date.")

    @classmethod
    def create(cls, vlist):
        allow_direct = bool(Transaction().context.get("_allow_assignment_state"))
        prepared = []
        for vals in vlist:
            v = vals.copy()
            if "company" not in v or v["company"] is None:
                v["company"] = Transaction().context.get("company")
            if not allow_direct:
                if "state" in v and v["state"] != "pending":
                    raise UserError("Assignments must be created in 'pending' state.")
                v["state"] = "pending"
            prepared.append(v)
        records = super().create(prepared)
        if not Transaction().context.get("_skip_asset_audit"):
            for rec in records:
                uid, subj = _actor_for_record(rec)
                _record_audit(
                    company_id=rec.company.id,
                    asset_id=rec.asset.id,
                    event_type="assignment_created",
                    actor_user_id=uid,
                    actor_subject=subj,
                    assignment_id=rec.id,
                    detail=f"state={rec.state};employee_id={rec.employee.id};location_id={rec.location.id}",
                )
        return records

    @classmethod
    def write(cls, *args):
        allow_state = bool(Transaction().context.get("_allow_assignment_state"))
        actions = iter(args)
        for records, values in zip(actions, actions):
            if any(r.state in ("returned", "rejected") for r in records):
                raise UserError("Historical returned/rejected assignments are immutable.")
            if "state" in values and not allow_state:
                raise UserError("Assignment state can only be changed via workflow transitions.")
        return super().write(*args)

    @classmethod
    def delete(cls, records):
        raise UserError("Assignment history records cannot be deleted.")

    @classmethod
    @ModelView.button
    @Workflow.transition("active")
    def approve(cls, assignments):
        tx = Transaction()
        pool = Pool()
        Asset = pool.get("inqilab.asset")
        Maintenance = pool.get("inqilab.asset.maintenance")
        for rec in assignments:
            tx.database.lock_records(tx.connection, Asset._table, [rec.asset.id])
            asset = Asset(rec.asset.id)
            _validate_asset_assignable(asset)
            if Maintenance.search(
                [("asset", "=", asset.id), ("state", "in", ["approved", "in_progress"])],
                limit=1,
            ):
                raise UserError(
                    f"Asset '{asset.asset_code}' is undergoing maintenance and cannot be assigned."
                )
            _validate_employee_for_company(rec.employee, rec.company.id, rec.effective_date)
            existing_active = cls.search(
                [("asset", "=", asset.id), ("state", "=", "active"), ("id", "!=", rec.id)]
            )
            if existing_active:
                raise UserError(
                    f"Asset '{asset.asset_code}' already has an active assignment."
                )
            if not tx.context.get("_skip_asset_audit"):
                uid, subj = _actor_for_record(rec)
                _record_audit(
                    company_id=rec.company.id,
                    asset_id=rec.asset.id,
                    event_type="assignment_approved",
                    actor_user_id=uid,
                    actor_subject=subj,
                    assignment_id=rec.id,
                    detail=f"employee_id={rec.employee.id};location_id={rec.location.id}",
                )

    @classmethod
    @ModelView.button
    @Workflow.transition("rejected")
    def reject(cls, assignments):
        if not Transaction().context.get("_skip_asset_audit"):
            for rec in assignments:
                uid, subj = _actor_for_record(rec)
                _record_audit(
                    company_id=rec.company.id,
                    asset_id=rec.asset.id,
                    event_type="assignment_rejected",
                    actor_user_id=uid,
                    actor_subject=subj,
                    assignment_id=rec.id,
                    detail=f"employee_id={rec.employee.id}",
                )

    @classmethod
    @ModelView.button
    @Workflow.transition("returned")
    def return_asset(cls, assignments):
        for rec in assignments:
            if not rec.return_date:
                raise UserError("Return date is required when returning an assigned asset.")
            if rec.return_date < rec.effective_date:
                raise UserError("Return date cannot be earlier than effective date.")
            if not Transaction().context.get("_skip_asset_audit"):
                uid, subj = _actor_for_record(rec)
                _record_audit(
                    company_id=rec.company.id,
                    asset_id=rec.asset.id,
                    event_type="assignment_returned",
                    actor_user_id=uid,
                    actor_subject=subj,
                    assignment_id=rec.id,
                    detail=f"return_date={rec.return_date};employee_id={rec.employee.id}",
                )


class AssetTransfer(Workflow, ModelSQL, ModelView):
    """Company-scoped employee and/or location transfer request & execution."""

    __name__ = "inqilab.asset.transfer"
    _transition_state = "state"

    company = fields.Many2One("company.company", "Company", required=True)
    asset = fields.Many2One(
        "inqilab.asset",
        "Asset",
        required=True,
        domain=[("company", "=", Eval("company", -1))],
    )
    transfer_type = fields.Selection(
        [
            ("employee", "Employee Transfer"),
            ("location", "Location Transfer"),
            ("both", "Employee & Location Transfer"),
        ],
        "Transfer Type",
        required=True,
    )
    from_employee = fields.Many2One("company.employee", "From Employee", readonly=True)
    to_employee = fields.Many2One(
        "company.employee",
        "To Employee",
        domain=[("company", "=", Eval("company", -1))],
    )
    from_location = fields.Many2One("stock.location", "From Location", required=True, readonly=True)
    to_location = fields.Many2One(
        "stock.location",
        "To Location",
        domain=[("type", "in", ["warehouse", "storage"])],
    )
    effective_date = fields.Date("Effective Date", required=True)
    reason = fields.Text("Reason")
    rejection_reason = fields.Text("Rejection Reason")
    requested_by = fields.Many2One("res.user", "Requested By", readonly=True)
    approved_by = fields.Many2One("res.user", "Approved By", readonly=True)
    executed_by = fields.Many2One("res.user", "Executed By", readonly=True)
    requested_by_subject = fields.Char("Requested By Subject", readonly=True)
    approved_by_subject = fields.Char("Approved By Subject", readonly=True)
    executed_by_subject = fields.Char("Executed By Subject", readonly=True)
    state = fields.Selection(
        [
            ("pending", "Pending Approval"),
            ("completed", "Completed"),
            ("rejected", "Rejected"),
        ],
        "State",
        required=True,
        readonly=True,
    )

    @classmethod
    def __setup__(cls):
        super().__setup__()
        cls._transitions |= {
            ("pending", "completed"),
            ("pending", "rejected"),
        }

    @classmethod
    def __register__(cls, module_name):
        super().__register__(module_name)
        cursor = Transaction().connection.cursor()
        cursor.execute(
            "CREATE UNIQUE INDEX IF NOT EXISTS "
            "idx_inqilab_asset_one_pending_transfer "
            f"ON {cls._table} (asset) WHERE state = 'pending'"
        )

    @staticmethod
    def default_state():
        return "pending"

    @staticmethod
    def default_company():
        return Transaction().context.get("company")

    @classmethod
    def validate(cls, transfers):
        super().validate(transfers)
        for rec in transfers:
            if rec.asset.company != rec.company:
                raise UserError("Transfer asset must belong to the same company.")
            if not rec.to_employee and not rec.to_location:
                raise UserError("Transfer must specify a target employee, a target location, or both.")
            if rec.to_employee:
                _validate_employee_for_company(rec.to_employee, rec.company.id, rec.effective_date)
            if rec.to_location:
                _validate_location(rec.to_location)

    @classmethod
    def create(cls, vlist):
        allow_state = bool(Transaction().context.get("_allow_transfer_state"))
        prepared = []
        for vals in vlist:
            v = vals.copy()
            if "company" not in v or v["company"] is None:
                v["company"] = Transaction().context.get("company")
            if not allow_state:
                if "state" in v and v["state"] != "pending":
                    raise UserError("Transfers must be created in 'pending' state.")
                v["state"] = "pending"
            prepared.append(v)
        records = super().create(prepared)
        if not Transaction().context.get("_skip_asset_audit"):
            for rec in records:
                uid, subj = _actor_for_record(rec)
                _record_audit(
                    company_id=rec.company.id,
                    asset_id=rec.asset.id,
                    event_type="transfer_created",
                    actor_user_id=uid,
                    actor_subject=subj,
                    transfer_id=rec.id,
                    detail=f"type={rec.transfer_type};from_location_id={rec.from_location.id};to_location_id={rec.to_location.id if rec.to_location else None}",
                )
        return records

    @classmethod
    def write(cls, *args):
        allow_state = bool(Transaction().context.get("_allow_transfer_state"))
        actions = iter(args)
        for records, values in zip(actions, actions):
            if any(r.state in ("completed", "rejected") for r in records):
                raise UserError("Completed/rejected transfer records are immutable.")
            if "state" in values and not allow_state:
                raise UserError("Transfer state can only be changed via workflow transitions.")
        return super().write(*args)

    @classmethod
    def delete(cls, records):
        raise UserError("Transfer history records cannot be deleted.")

    @classmethod
    @ModelView.button
    @Workflow.transition("completed")
    def approve(cls, transfers):
        tx = Transaction()
        pool = Pool()
        Asset = pool.get("inqilab.asset")
        Assignment = pool.get("inqilab.asset.assignment")
        Maintenance = pool.get("inqilab.asset.maintenance")

        for rec in transfers:
            tx.database.lock_records(tx.connection, Asset._table, [rec.asset.id])
            asset = Asset(rec.asset.id)
            _validate_asset_assignable(asset)
            if Maintenance.search(
                [("asset", "=", asset.id), ("state", "in", ["approved", "in_progress"])],
                limit=1,
            ):
                raise UserError(
                    f"Asset '{asset.asset_code}' is undergoing maintenance and cannot be transferred."
                )
            if rec.to_location:
                _validate_location(rec.to_location)
                Asset.write([asset], {"location": rec.to_location.id})

            target_location_id = rec.to_location.id if rec.to_location else asset.location.id

            if rec.to_employee:
                _validate_employee_for_company(rec.to_employee, rec.company.id, rec.effective_date)
                active_assignments = Assignment.search(
                    [("asset", "=", asset.id), ("state", "=", "active")]
                )
                if active_assignments:
                    with tx.set_context(_allow_assignment_state=True):
                        Assignment.write(
                            active_assignments,
                            {
                                "return_date": rec.effective_date,
                                "executed_by": rec.executed_by.id if rec.executed_by else None,
                                "executed_by_subject": rec.executed_by_subject,
                            },
                        )
                        Assignment.return_asset(active_assignments)
                with tx.set_context(_allow_assignment_state=True):
                    Assignment.create(
                        [
                            {
                                "company": rec.company.id,
                                "asset": asset.id,
                                "employee": rec.to_employee.id,
                                "location": target_location_id,
                                "effective_date": rec.effective_date,
                                "notes": rec.reason,
                                "requested_by": rec.requested_by.id if rec.requested_by else None,
                                "approved_by": rec.approved_by.id if rec.approved_by else None,
                                "executed_by": rec.executed_by.id if rec.executed_by else None,
                                "requested_by_subject": rec.requested_by_subject,
                                "approved_by_subject": rec.approved_by_subject,
                                "executed_by_subject": rec.executed_by_subject,
                                "state": "active",
                            }
                        ]
                    )
            if not tx.context.get("_skip_asset_audit"):
                uid, subj = _actor_for_record(rec)
                _record_audit(
                    company_id=rec.company.id,
                    asset_id=rec.asset.id,
                    event_type="transfer_approved",
                    actor_user_id=uid,
                    actor_subject=subj,
                    transfer_id=rec.id,
                    detail=f"type={rec.transfer_type};from_location_id={rec.from_location.id};to_location_id={target_location_id}",
                )

    @classmethod
    @ModelView.button
    @Workflow.transition("rejected")
    def reject(cls, transfers):
        if not Transaction().context.get("_skip_asset_audit"):
            for rec in transfers:
                uid, subj = _actor_for_record(rec)
                _record_audit(
                    company_id=rec.company.id,
                    asset_id=rec.asset.id,
                    event_type="transfer_rejected",
                    actor_user_id=uid,
                    actor_subject=subj,
                    transfer_id=rec.id,
                    detail=f"type={rec.transfer_type}",
                )


class AssetAuditLog(ModelSQL, ModelView):
    """Append-only operational audit history for M2-1.3 asset actions."""

    __name__ = "inqilab.asset.audit"

    company = fields.Many2One("company.company", "Company", required=True)
    asset = fields.Many2One("inqilab.asset", "Asset", required=True)
    event_type = fields.Char("Event Type", required=True)
    actor_user = fields.Many2One("res.user", "Actor User")
    actor_subject = fields.Char("Actor Subject", required=True)
    assignment = fields.Many2One("inqilab.asset.assignment", "Assignment")
    transfer = fields.Many2One("inqilab.asset.transfer", "Transfer")
    maintenance = fields.Many2One("inqilab.asset.maintenance", "Maintenance")
    attachment = fields.Many2One("inqilab.asset.attachment", "Attachment")
    detail = fields.Text("Detail")
    occurred_at = fields.DateTime("Occurred At", required=True)

    @classmethod
    def write(cls, *args):
        raise UserError("Asset audit log entries are append-only.")

    @classmethod
    def delete(cls, records):
        raise UserError("Asset audit log entries are append-only.")
