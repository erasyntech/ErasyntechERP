"""Phase 3E Scheduled Report Configuration model (non-GL, OD-04 excluded).

Stores validated, company-scoped report schedule definitions and idempotency keys.
Does NOT assume an unavailable background worker exists; scheduler execution is
documented as a deployment dependency.
"""

from __future__ import annotations

from trytond.exceptions import UserError
from trytond.model import ModelSQL, ModelView, fields

from .stock_control import _emit_inventory_audit

ALLOWED_REPORT_KEYS = (
    ("on-hand", "Stock On Hand"),
    ("movements", "Stock Movements"),
    ("batches", "Batch & Lot Register"),
    ("expiry-alerts", "Expired & Near-Expiry Stock"),
    ("procurement-summary", "Procurement & GRN Summary"),
    ("purchase-returns", "Purchase Returns Summary"),
    ("adjustments", "Stock Adjustments"),
    ("transfers", "Warehouse Transfers"),
    ("low-stock", "Low-Stock & Reorder Alerts"),
    ("operational-valuation", "Operational Stock Valuation (Non-GL)"),
)


class ReportSchedule(ModelSQL, ModelView):
    """Company-scoped scheduled report configuration with duplicate-execution guard."""

    __name__ = "inqilab.report.schedule"

    company = fields.Many2One("company.company", "Company", required=True)
    name = fields.Char("Schedule Name", required=True)
    report_key = fields.Selection(list(ALLOWED_REPORT_KEYS), "Report Key", required=True)
    export_format = fields.Selection(
        [("csv", "CSV"), ("xlsx", "XLSX"), ("pdf", "PDF")],
        "Export Format",
        required=True,
    )
    frequency = fields.Selection(
        [("daily", "Daily"), ("weekly", "Weekly"), ("monthly", "Monthly")],
        "Frequency",
        required=True,
    )
    timezone = fields.Char("Timezone", required=True)
    filters_json = fields.Text("Filters JSON")
    enabled = fields.Boolean("Enabled")
    created_by = fields.Char("Created By", required=True, readonly=True)
    last_run_at = fields.DateTime("Last Run At", readonly=True)
    last_run_key = fields.Char("Last Run Idempotency Key", readonly=True)

    @staticmethod
    def default_enabled():
        return True

    @staticmethod
    def default_timezone():
        return "UTC"

    @staticmethod
    def default_export_format():
        return "csv"

    @classmethod
    def validate(cls, records):
        super().validate(records)
        for rec in records:
            if not rec.name or not rec.name.strip():
                raise UserError("Schedule name is required.")
            if not rec.timezone or not rec.timezone.strip():
                raise UserError("Timezone is required.")

    @classmethod
    def create(cls, vlist):
        records = super().create(vlist)
        for rec in records:
            _emit_inventory_audit(
                company_id=rec.company.id,
                entity_type="report_schedule",
                entity_id=rec.id,
                event_type="report_schedule_created",
                detail=f"report={rec.report_key};format={rec.export_format};freq={rec.frequency}",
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
                    entity_type="report_schedule",
                    entity_id=rec.id,
                    event_type="report_schedule_updated",
                    detail=f"fields={sorted(values.keys())};enabled={rec.enabled}",
                )
