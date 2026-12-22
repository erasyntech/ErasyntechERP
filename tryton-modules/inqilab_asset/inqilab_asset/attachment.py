"""Physical Fixed Asset Attachment metadata model (M2-1.6)."""

from __future__ import annotations

from trytond.exceptions import UserError
from trytond.model import ModelSQL, ModelView, Unique, Workflow, fields
from trytond.pyson import Eval
from trytond.transaction import Transaction


class AssetAttachment(Workflow, ModelSQL, ModelView):
    """Tenant- and company-scoped metadata for private object-storage attachments."""

    __name__ = "inqilab.asset.attachment"
    _transition_state = "state"

    company = fields.Many2One("company.company", "Company", required=True)
    tenant_id = fields.Char("Tenant ID", required=True, readonly=True)
    asset = fields.Many2One(
        "inqilab.asset",
        "Asset",
        required=True,
        domain=[("company", "=", Eval("company", -1))],
    )
    maintenance = fields.Many2One(
        "inqilab.asset.maintenance",
        "Maintenance",
        domain=[("company", "=", Eval("company", -1))],
    )
    category = fields.Selection(
        [
            ("photo", "Asset Photograph"),
            ("supporting_document", "Supporting Document"),
            ("purchase_invoice", "Purchase Invoice / Reference"),
            ("maintenance_attachment", "Maintenance Attachment"),
        ],
        "Category",
        required=True,
    )
    original_filename = fields.Char("Original Filename", required=True)
    storage_object_key = fields.Char("Storage Object Key", required=True, readonly=True)
    mime_type = fields.Char("MIME Type", required=True)
    file_size = fields.Integer("File Size", required=True)
    sha256_checksum = fields.Char("SHA-256 Checksum", required=True)
    uploaded_by = fields.Many2One("res.user", "Uploaded By", readonly=True)
    uploaded_by_subject = fields.Char("Uploaded By Subject", required=True, readonly=True)
    uploaded_at = fields.DateTime("Uploaded At", required=True, readonly=True)
    deleted_by_subject = fields.Char("Deleted By Subject", readonly=True)
    deleted_at = fields.DateTime("Deleted At", readonly=True)
    deletion_reason = fields.Text("Deletion Reason")
    state = fields.Selection(
        [
            ("active", "Active"),
            ("archived", "Archived"),
            ("deleted", "Deleted"),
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
                "storage_object_key_uniq",
                Unique(t, t.storage_object_key),
                "inqilab_asset.msg_attachment_key_unique",
            ),
        ]
        cls._transitions |= {
            ("active", "archived"),
            ("active", "deleted"),
            ("archived", "deleted"),
        }

    @staticmethod
    def default_state():
        return "active"

    @staticmethod
    def default_company():
        return Transaction().context.get("company")

    @classmethod
    def validate(cls, records):
        super().validate(records)
        for rec in records:
            if rec.asset.company != rec.company:
                raise UserError("Attachment asset must belong to the same company.")
            if rec.maintenance:
                if rec.maintenance.company != rec.company:
                    raise UserError("Attachment maintenance record must belong to the same company.")
                if rec.maintenance.asset != rec.asset:
                    raise UserError("Attachment maintenance record must belong to the same asset.")
            if rec.file_size is None or rec.file_size <= 0:
                raise UserError("Attachment file size must be positive.")

    @classmethod
    def create(cls, vlist):
        prepared = []
        for vals in vlist:
            v = vals.copy()
            if "company" not in v or v["company"] is None:
                v["company"] = Transaction().context.get("company")
            if "state" in v and v["state"] != "active":
                raise UserError("Attachments must be created in 'active' state.")
            v["state"] = "active"
            prepared.append(v)
        return super().create(prepared)

    @classmethod
    def write(cls, *args):
        allow_state = bool(Transaction().context.get("_allow_attachment_state"))
        actions = iter(args)
        for records, values in zip(actions, actions):
            if any(r.state == "deleted" for r in records):
                raise UserError("Deleted attachment records are immutable.")
            if "state" in values and not allow_state:
                raise UserError("Attachment state can only be changed via workflow transitions.")
        return super().write(*args)

    @classmethod
    def delete(cls, records):
        raise UserError(
            "Attachment metadata records are retained for audit and cannot be hard-deleted."
        )

    @classmethod
    @ModelView.button
    @Workflow.transition("archived")
    def archive(cls, records):
        pass

    @classmethod
    @ModelView.button
    @Workflow.transition("deleted")
    def soft_delete(cls, records):
        pass
