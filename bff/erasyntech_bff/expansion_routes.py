"""INQILAB-FEATURE-EXPANSION-01 FastAPI router.

Implements:
1. Procurement & Supplier Management (Suppliers, Requisitions, POs, GRNs, Returns + Approvals)
2. Stock Management (Multi-Warehouse Locations, Transfers, Reorder Alerts, Batches/Lots, Expiry Alerts, Stock Adjustments with approval, Barcodes/QR & scanning)
3. Asset Management (Warranty Tracking, Inspections, Disposals/Write-offs with approval, QR Code & Label SVG)
4. Administration & Reporting (Advanced Reports, Operational Stock Valuation [NO depreciation/accounting], Activity Logs, CSV/XLSX/PDF Exports, Scheduled Reports)

Every endpoint enforces:
- Authenticated server-side session + CSRF on mutations
- TenantResolver + EntitlementService (MOD-04 / MOD-05 / MOD-21)
- Explicit deny-by-default Permission guards
- Server-side company_id scoping
- Audit event emission
"""
from __future__ import annotations

from datetime import date, datetime, timezone
from decimal import Decimal
import re
from typing import Any, Callable
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from pydantic import BaseModel, Field

from .label_export import (
    render_barcode_data_uri,
    render_barcode_svg,
    render_csv_bytes,
    render_pdf_bytes,
    render_qr_data_uri,
    render_qr_svg,
    render_xlsx_bytes,
)
from .security import Permission, emit_audit_event

_ALLOWED_EXPORT_FORMATS = frozenset({"csv", "xlsx", "pdf"})
_SAFE_CODE_RE = re.compile(r"^[A-Za-z0-9._-]+$")
_SCHEDULER_MODE = "externally_triggered"
_SCHEDULER_NOTE = (
    "Schedules are externally triggered via POST /api/v1/reports/schedules/run-due "
    "(e.g. Render Cron Job or operator scheduler); no autonomous in-process cron thread runs on web workers."
)


def _ensure_not_self_approval(requested_by: str | None, approver: str, label: str) -> None:
    """Enforce maker-checker separation using authenticated server-side identities."""
    if requested_by and requested_by.strip().lower() == approver.strip().lower():
        raise HTTPException(
            status_code=403,
            detail=f"Self-approval is prohibited for {label}; a different authorized approver is required.",
        )


# ---------------------------------------------------------------------------
# Request schemas
# ---------------------------------------------------------------------------

class SupplierCreateReq(BaseModel):
    code: str = Field(min_length=1, max_length=64)
    name: str = Field(min_length=1, max_length=200)
    contact_name: str | None = Field(default=None, max_length=120)
    email: str | None = Field(default=None, max_length=200)
    phone: str | None = Field(default=None, max_length=64)
    address: str | None = Field(default=None, max_length=1000)
    tax_note: str | None = Field(default=None, max_length=128)


class SupplierUpdateReq(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=200)
    contact_name: str | None = Field(default=None, max_length=120)
    email: str | None = Field(default=None, max_length=200)
    phone: str | None = Field(default=None, max_length=64)
    address: str | None = Field(default=None, max_length=1000)
    tax_note: str | None = Field(default=None, max_length=128)
    active: bool | None = None


class RequisitionLineReq(BaseModel):
    product_id: int = Field(gt=0)
    quantity: float = Field(gt=0)
    estimated_unit_price: Decimal = Field(default=Decimal("0"), ge=0)
    notes: str | None = Field(default=None, max_length=500)


class RequisitionCreateReq(BaseModel):
    request_date: date
    department: str | None = Field(default=None, max_length=120)
    justification: str | None = Field(default=None, max_length=1000)
    lines: list[RequisitionLineReq] = Field(min_length=1)


class POLineReq(BaseModel):
    product_id: int = Field(gt=0)
    quantity: float = Field(gt=0)
    unit_price: Decimal = Field(ge=0)
    notes: str | None = Field(default=None, max_length=500)


class POCreateReq(BaseModel):
    supplier_id: int = Field(gt=0)
    order_date: date
    expected_date: date | None = None
    requisition_id: int | None = Field(default=None, gt=0)
    notes: str | None = Field(default=None, max_length=1000)
    lines: list[POLineReq] = Field(min_length=1)


class GRNLineReq(BaseModel):
    product_id: int = Field(gt=0)
    quantity: float = Field(gt=0)
    unit_price: Decimal = Field(default=Decimal("0"), ge=0)
    lot_number: str | None = Field(default=None, max_length=64)
    expiry_date: date | None = None


class GRNCreateReq(BaseModel):
    purchase_order_id: int = Field(gt=0)
    receipt_date: date
    destination_location_id: int = Field(gt=0)
    notes: str | None = Field(default=None, max_length=1000)
    idempotency_key: str | None = Field(default=None, max_length=128)
    lines: list[GRNLineReq] = Field(min_length=1)


class ReturnLineReq(BaseModel):
    product_id: int = Field(gt=0)
    quantity: float = Field(gt=0)
    notes: str | None = Field(default=None, max_length=500)


class PurchaseReturnCreateReq(BaseModel):
    supplier_id: int = Field(gt=0)
    source_location_id: int = Field(gt=0)
    return_date: date
    reason: str = Field(min_length=1, max_length=1000)
    lines: list[ReturnLineReq] = Field(min_length=1)


class RejectReasonReq(BaseModel):
    reason: str | None = Field(default=None, max_length=1000)


class StockLocationCreateReq(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    code: str | None = Field(default=None, max_length=32)
    type: str = Field(pattern="^(warehouse|storage)$")
    parent_id: int | None = Field(default=None, gt=0)


class StockTransferCreateReq(BaseModel):
    product_id: int = Field(gt=0)
    quantity: float = Field(gt=0)
    from_location_id: int = Field(gt=0)
    to_location_id: int = Field(gt=0)
    effective_date: date
    idempotency_key: str | None = Field(default=None, max_length=128)


class ReorderRuleCreateReq(BaseModel):
    product_id: int = Field(gt=0)
    location_id: int = Field(gt=0)
    min_quantity: float = Field(ge=0)
    reorder_quantity: float = Field(gt=0)


class LotCreateReq(BaseModel):
    product_id: int = Field(gt=0)
    lot_number: str = Field(min_length=1, max_length=64)
    location_id: int | None = Field(default=None, gt=0)
    manufacturing_date: date | None = None
    expiry_date: date | None = None
    quantity: float = Field(default=0.0, ge=0)
    notes: str | None = Field(default=None, max_length=500)


class StockAdjustmentLineReq(BaseModel):
    product_id: int = Field(gt=0)
    quantity_delta: float
    notes: str | None = Field(default=None, max_length=500)


class StockAdjustmentCreateReq(BaseModel):
    location_id: int = Field(gt=0)
    adjustment_date: date
    reason: str = Field(min_length=1, max_length=1000)
    idempotency_key: str | None = Field(default=None, max_length=128)
    lines: list[StockAdjustmentLineReq] = Field(min_length=1)


class AssetWarrantyUpdateReq(BaseModel):
    warranty_provider: str | None = Field(default=None, max_length=200)
    warranty_start_date: date | None = None
    warranty_end_date: date | None = None
    warranty_terms: str | None = Field(default=None, max_length=2000)


class BarcodeCreateReq(BaseModel):
    product_id: int = Field(gt=0)
    code: str | None = Field(default=None, max_length=64)
    code_format: str = Field(default="code128", pattern="^(code128|qr)$")


class AssetInspectionCreateReq(BaseModel):
    inspection_date: date
    inspector_name: str = Field(min_length=1, max_length=120)
    condition_rating: str = Field(pattern="^(good|fair|poor|damaged)$")
    findings: str | None = Field(default=None, max_length=2000)
    recommended_action: str | None = Field(default=None, max_length=1000)
    next_inspection_date: date | None = None


class AssetDisposalCreateReq(BaseModel):
    asset_id: int = Field(gt=0)
    disposal_type: str = Field(pattern="^(disposal|write_off|scrapped|donation)$")
    request_date: date
    reason: str = Field(min_length=1, max_length=1000)


class ScheduledReportCreateReq(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    report_key: str = Field(pattern="^(stock_valuation|reorder_alerts|expiry_alerts|purchase_orders|disposals|inspections|activity_logs)$")
    export_format: str = Field(default="pdf", pattern="^(csv|xlsx|pdf)$")
    frequency: str = Field(default="weekly", pattern="^(daily|weekly|monthly)$")
    recipients: str | None = Field(default=None, max_length=500)


class ScheduledReportUpdateReq(BaseModel):
    active: bool | None = None
    frequency: str | None = Field(default=None, pattern="^(daily|weekly|monthly)$")
    export_format: str | None = Field(default=None, pattern="^(csv|xlsx|pdf)$")
    recipients: str | None = Field(default=None, max_length=500)


# ---------------------------------------------------------------------------
# Tryton transaction helper
# ---------------------------------------------------------------------------

def _run_tryton(ctx: Any, fn: Callable[[Any], Any], *, readonly: bool = False) -> Any:
    """Execute a scoped Tryton Pool operation using the authenticated tenant DB & company."""
    from trytond.exceptions import UserError
    from trytond.model.modelstorage import AccessError
    from trytond.pool import Pool
    from trytond.transaction import Transaction, _TransactionLockError, _TransactionLockRecordsError

    locked_tables = {
        "ir_sequence_strict",
        "ir_sequence",
        "inqilab_asset",
        "stock_move",
        "inqilab_purchase_order",
        "inqilab_purchase_order_line",
        "inqilab_purchase_requisition",
        "inqilab_goods_receipt",
        "inqilab_purchase_return",
        "inqilab_stock_adjustment",
        "inqilab_asset_disposal",
    }
    tx_context = {
        "_check_access": True,
        "company": ctx.session.company_id,
        "_companies": (ctx.session.company_id,),
    }
    try:
        for attempt in range(5):
            try:
                with Transaction().start(
                    ctx.db_name,
                    ctx.session.tryton_user_id,
                    readonly=readonly,
                    context=tx_context,
                ) as transaction:
                    if not readonly:
                        transaction._locked_tables.update(locked_tables)
                    pool = Pool()
                    result = fn(pool)
                    if not readonly:
                        transaction.commit()
                    return result
            except _TransactionLockError as exc:
                locked_tables.update(getattr(exc, "tables", ()))
                if attempt == 4:
                    raise HTTPException(status_code=409, detail="Concurrent lock conflict; please retry") from None
            except _TransactionLockRecordsError:
                if attempt == 4:
                    raise HTTPException(status_code=409, detail="Concurrent lock conflict; please retry") from None
    except AccessError:
        raise HTTPException(status_code=403, detail="Access denied by Tryton authorization") from None
    except UserError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from None
    except KeyError as exc:
        raise HTTPException(
            status_code=503,
            detail=f"Required Tryton model not activated: {exc}",
        ) from None


def _iso(val: Any) -> str | None:
    if val is None:
        return None
    if hasattr(val, "isoformat"):
        return val.isoformat()
    return str(val)


def _num(val: Any) -> str:
    return "0.00" if val is None else f"{Decimal(str(val)):.2f}"


def _rec_id(obj: Any) -> int | None:
    return obj.id if obj is not None else None


def _rec_name(obj: Any) -> str | None:
    return getattr(obj, "rec_name", None) or getattr(obj, "name", None) if obj is not None else None


def _compute_product_stock_map(pool: Any, company_id: int) -> dict[tuple[int, int], float]:
    """Compute operational on-hand stock per (product_id, location_id) from done stock.move rows."""
    Move = pool.get("stock.move")
    moves = Move.search([("company", "=", company_id), ("state", "=", "done")])
    bal: dict[tuple[int, int], float] = {}
    for m in moves:
        qty = float(m.quantity or 0.0)
        pid = m.product.id
        if m.to_location and m.to_location.type in ("warehouse", "storage"):
            key = (pid, m.to_location.id)
            bal[key] = bal.get(key, 0.0) + qty
        if m.from_location and m.from_location.type in ("warehouse", "storage"):
            key = (pid, m.from_location.id)
            bal[key] = bal.get(key, 0.0) - qty
    return bal


def create_expansion_router(
    *,
    require_access: Callable[..., Any],
) -> APIRouter:
    router = APIRouter(prefix="/api/v1", tags=["inqilab-expansion"])

    def _audit(ctx: Any, event_type: str, detail: dict[str, Any] | None = None) -> None:
        emit_audit_event(
            event_type=event_type,
            outcome="allow",
            correlation_id=ctx.correlation_id,
            subject=ctx.session.subject,
            tenant_id=str(ctx.session.tenant_id),
            detail=detail,
        )

    # ------------------------------------------------------------------
    # 1. Procurement & Supplier Management
    # ------------------------------------------------------------------

    @router.get("/procurement/suppliers")
    def list_suppliers(
        ctx: Any = Depends(require_access(Permission.PROCUREMENT_READ, mod_id="MOD-04")),
    ) -> dict[str, Any]:
        def op(pool: Any):
            S = pool.get("inqilab.supplier")
            recs = S.search([("company", "=", ctx.session.company_id)], order=[("name", "ASC")])
            return [
                {
                    "id": r.id,
                    "code": r.code,
                    "name": r.name,
                    "contact_name": r.contact_name,
                    "email": r.email,
                    "phone": r.phone,
                    "address": r.address,
                    "tax_note": r.tax_note,
                    "active": bool(r.active),
                }
                for r in recs
            ]
        items = _run_tryton(ctx, op, readonly=True)
        return {"items": items, "total": len(items)}

    @router.post("/procurement/suppliers", status_code=201)
    def create_supplier(
        body: SupplierCreateReq,
        ctx: Any = Depends(require_access(Permission.PROCUREMENT_WRITE, mod_id="MOD-04")),
    ) -> dict[str, Any]:
        def op(pool: Any):
            S = pool.get("inqilab.supplier")
            rec, = S.create([{
                "company": ctx.session.company_id,
                "code": body.code,
                "name": body.name,
                "contact_name": body.contact_name,
                "email": body.email,
                "phone": body.phone,
                "address": body.address,
                "tax_note": body.tax_note,
            }])
            return {"id": rec.id, "code": rec.code, "name": rec.name, "active": bool(rec.active)}
        res = _run_tryton(ctx, op)
        _audit(ctx, "supplier_created", {"supplier_id": res["id"]})
        return res

    @router.patch("/procurement/suppliers/{supplier_id}")
    def update_supplier(
        supplier_id: int,
        body: SupplierUpdateReq,
        ctx: Any = Depends(require_access(Permission.PROCUREMENT_WRITE, mod_id="MOD-04")),
    ) -> dict[str, Any]:
        def op(pool: Any):
            S = pool.get("inqilab.supplier")
            found = S.search([("id", "=", supplier_id), ("company", "=", ctx.session.company_id)])
            if not found:
                raise HTTPException(status_code=404, detail="Supplier not found")
            updates = body.model_dump(exclude_unset=True)
            if updates:
                S.write(found, updates)
            r = found[0]
            return {"id": r.id, "code": r.code, "name": r.name, "active": bool(r.active)}
        res = _run_tryton(ctx, op)
        _audit(ctx, "supplier_updated", {"supplier_id": supplier_id})
        return res

    def _ser_pr(r: Any) -> dict[str, Any]:
        return {
            "id": r.id,
            "reference": r.reference,
            "request_date": _iso(r.request_date),
            "department": r.department,
            "justification": r.justification,
            "state": r.state,
            "requested_by": r.requested_by_subject,
            "approved_by": r.approved_by_subject,
            "rejection_reason": r.rejection_reason,
            "lines": [
                {
                    "id": ln.id,
                    "product_id": _rec_id(ln.product),
                    "product_name": _rec_name(ln.product),
                    "quantity": float(ln.quantity or 0),
                    "estimated_unit_price": _num(ln.estimated_unit_price),
                    "notes": ln.notes,
                }
                for ln in r.lines
            ],
        }

    @router.get("/procurement/requisitions")
    def list_requisitions(
        ctx: Any = Depends(require_access(Permission.PROCUREMENT_READ, mod_id="MOD-04")),
    ) -> dict[str, Any]:
        items = _run_tryton(
            ctx,
            lambda p: [_ser_pr(r) for r in p.get("inqilab.purchase.requisition").search([("company", "=", ctx.session.company_id)], order=[("id", "DESC")])],
            readonly=True,
        )
        return {"items": items, "total": len(items)}

    @router.post("/procurement/requisitions", status_code=201)
    def create_requisition(
        body: RequisitionCreateReq,
        ctx: Any = Depends(require_access(Permission.PROCUREMENT_WRITE, mod_id="MOD-04")),
    ) -> dict[str, Any]:
        def op(pool: Any):
            PR = pool.get("inqilab.purchase.requisition")
            rec, = PR.create([{
                "company": ctx.session.company_id,
                "request_date": body.request_date,
                "department": body.department,
                "justification": body.justification,
                "requested_by_subject": ctx.session.subject,
                "lines": [("create", [{
                    "product": ln.product_id,
                    "quantity": ln.quantity,
                    "estimated_unit_price": ln.estimated_unit_price,
                    "notes": ln.notes,
                } for ln in body.lines])],
            }])
            return _ser_pr(rec)
        res = _run_tryton(ctx, op)
        _audit(ctx, "requisition_created", {"requisition_id": res["id"]})
        return res

    @router.post("/procurement/requisitions/{req_id}/{action}")
    def transition_requisition(
        req_id: int,
        action: str,
        body: RejectReasonReq | None = None,
        ctx: Any = Depends(require_access(Permission.PROCUREMENT_READ, mod_id="MOD-04")),
    ) -> dict[str, Any]:
        if action not in {"submit", "approve", "reject"}:
            raise HTTPException(status_code=400, detail="Invalid requisition action")
        needed = Permission.PROCUREMENT_WRITE if action == "submit" else Permission.PROCUREMENT_APPROVE
        if needed not in ctx.session.permissions:
            raise HTTPException(status_code=403, detail="Insufficient permissions")

        def op(pool: Any):
            PR = pool.get("inqilab.purchase.requisition")
            found = PR.search([("id", "=", req_id), ("company", "=", ctx.session.company_id)])
            if not found:
                raise HTTPException(status_code=404, detail="Requisition not found")
            rec = found[0]
            if action == "submit":
                PR.submit([rec])
            elif action == "approve":
                _ensure_not_self_approval(rec.requested_by_subject, ctx.session.subject, "purchase requisition")
                PR.write([rec], {"approved_by_subject": ctx.session.subject})
                PR.approve([rec])
            else:
                PR.write([rec], {
                    "approved_by_subject": ctx.session.subject,
                    "rejection_reason": body.reason if body else None,
                })
                PR.reject([rec])
            return _ser_pr(rec)
        res = _run_tryton(ctx, op)
        _audit(ctx, f"requisition_{action}", {"requisition_id": req_id})
        return res

    def _ser_po(r: Any) -> dict[str, Any]:
        return {
            "id": r.id,
            "reference": r.reference,
            "supplier_id": _rec_id(r.supplier),
            "supplier_name": _rec_name(r.supplier),
            "requisition_id": _rec_id(r.requisition),
            "order_date": _iso(r.order_date),
            "expected_date": _iso(r.expected_date),
            "total_amount": _num(r.total_amount),
            "state": r.state,
            "requested_by": r.requested_by_subject,
            "approved_by": r.approved_by_subject,
            "rejection_reason": r.rejection_reason,
            "lines": [
                {
                    "id": ln.id,
                    "product_id": _rec_id(ln.product),
                    "product_name": _rec_name(ln.product),
                    "quantity": float(ln.quantity or 0),
                    "received_quantity": float(ln.received_quantity or 0),
                    "unit_price": _num(ln.unit_price),
                    "notes": ln.notes,
                }
                for ln in r.lines
            ],
        }

    @router.get("/procurement/orders")
    def list_pos(
        ctx: Any = Depends(require_access(Permission.PROCUREMENT_READ, mod_id="MOD-04")),
    ) -> dict[str, Any]:
        items = _run_tryton(
            ctx,
            lambda p: [_ser_po(r) for r in p.get("inqilab.purchase.order").search([("company", "=", ctx.session.company_id)], order=[("id", "DESC")])],
            readonly=True,
        )
        return {"items": items, "total": len(items)}

    @router.post("/procurement/orders", status_code=201)
    def create_po(
        body: POCreateReq,
        ctx: Any = Depends(require_access(Permission.PROCUREMENT_WRITE, mod_id="MOD-04")),
    ) -> dict[str, Any]:
        def op(pool: Any):
            PO = pool.get("inqilab.purchase.order")
            rec, = PO.create([{
                "company": ctx.session.company_id,
                "supplier": body.supplier_id,
                "requisition": body.requisition_id,
                "order_date": body.order_date,
                "expected_date": body.expected_date,
                "notes": body.notes,
                "requested_by_subject": ctx.session.subject,
                "lines": [("create", [{
                    "product": ln.product_id,
                    "quantity": ln.quantity,
                    "unit_price": ln.unit_price,
                    "notes": ln.notes,
                } for ln in body.lines])],
            }])
            PO.recompute_total([rec])
            if body.requisition_id:
                PR = pool.get("inqilab.purchase.requisition")
                pr_found = PR.search([("id", "=", body.requisition_id), ("company", "=", ctx.session.company_id)])
                if pr_found and pr_found[0].state == "approved":
                    PR.mark_ordered(pr_found)
            return _ser_po(rec)
        res = _run_tryton(ctx, op)
        _audit(ctx, "po_created", {"po_id": res["id"]})
        return res

    @router.post("/procurement/orders/{po_id}/{action}")
    def transition_po(
        po_id: int,
        action: str,
        body: RejectReasonReq | None = None,
        ctx: Any = Depends(require_access(Permission.PROCUREMENT_READ, mod_id="MOD-04")),
    ) -> dict[str, Any]:
        if action not in {"submit", "approve", "reject", "cancel"}:
            raise HTTPException(status_code=400, detail="Invalid PO action")
        needed = Permission.PROCUREMENT_WRITE if action == "submit" else Permission.PROCUREMENT_APPROVE
        if needed not in ctx.session.permissions:
            raise HTTPException(status_code=403, detail="Insufficient permissions")

        def op(pool: Any):
            PO = pool.get("inqilab.purchase.order")
            found = PO.search([("id", "=", po_id), ("company", "=", ctx.session.company_id)])
            if not found:
                raise HTTPException(status_code=404, detail="Purchase order not found")
            rec = found[0]
            if action == "submit":
                PO.submit([rec])
            elif action == "approve":
                _ensure_not_self_approval(rec.requested_by_subject, ctx.session.subject, "purchase order")
                PO.write([rec], {"approved_by_subject": ctx.session.subject})
                PO.approve([rec])
            elif action == "reject":
                PO.write([rec], {"approved_by_subject": ctx.session.subject, "rejection_reason": body.reason if body else None})
                PO.reject([rec])
            else:
                PO.cancel([rec])
            return _ser_po(rec)
        res = _run_tryton(ctx, op)
        _audit(ctx, f"po_{action}", {"po_id": po_id})
        return res

    def _ser_grn(r: Any) -> dict[str, Any]:
        return {
            "id": r.id,
            "reference": r.reference,
            "purchase_order_id": _rec_id(r.purchase_order),
            "purchase_order_ref": r.purchase_order.reference if r.purchase_order else None,
            "receipt_date": _iso(r.receipt_date),
            "destination_location_id": _rec_id(r.destination_location),
            "destination_location_name": _rec_name(r.destination_location),
            "state": r.state,
            "received_by": r.received_by_subject,
            "lines": [
                {
                    "id": ln.id,
                    "product_id": _rec_id(ln.product),
                    "product_name": _rec_name(ln.product),
                    "quantity": float(ln.quantity or 0),
                    "unit_price": _num(ln.unit_price),
                    "lot_number": ln.lot_number,
                    "expiry_date": _iso(ln.expiry_date),
                }
                for ln in r.lines
            ],
        }

    @router.get("/procurement/grns")
    def list_grns(
        ctx: Any = Depends(require_access(Permission.PROCUREMENT_READ, mod_id="MOD-04")),
    ) -> dict[str, Any]:
        items = _run_tryton(
            ctx,
            lambda p: [_ser_grn(r) for r in p.get("inqilab.goods.receipt").search([("company", "=", ctx.session.company_id)], order=[("id", "DESC")])],
            readonly=True,
        )
        return {"items": items, "total": len(items)}

    @router.post("/procurement/grns", status_code=201)
    def create_grn(
        body: GRNCreateReq,
        ctx: Any = Depends(require_access(Permission.PROCUREMENT_WRITE, mod_id="MOD-04")),
    ) -> dict[str, Any]:
        def op(pool: Any):
            GRN = pool.get("inqilab.goods.receipt")
            if body.idempotency_key:
                existing = GRN.search([
                    ("company", "=", ctx.session.company_id),
                    ("idempotency_key", "=", body.idempotency_key.strip()),
                ], limit=1)
                if existing:
                    return _ser_grn(existing[0])
            rec, = GRN.create([{
                "company": ctx.session.company_id,
                "purchase_order": body.purchase_order_id,
                "receipt_date": body.receipt_date,
                "destination_location": body.destination_location_id,
                "notes": body.notes,
                "idempotency_key": body.idempotency_key.strip() if body.idempotency_key else None,
                "received_by_subject": ctx.session.subject,
                "lines": [("create", [{
                    "product": ln.product_id,
                    "quantity": ln.quantity,
                    "unit_price": ln.unit_price,
                    "lot_number": ln.lot_number,
                    "expiry_date": ln.expiry_date,
                } for ln in body.lines])],
            }])
            return _ser_grn(rec)
        res = _run_tryton(ctx, op)
        _audit(ctx, "grn_created", {"grn_id": res["id"]})
        return res

    @router.post("/procurement/grns/{grn_id}/receive")
    def receive_grn(
        grn_id: int,
        ctx: Any = Depends(require_access(Permission.PROCUREMENT_WRITE, mod_id="MOD-04")),
    ) -> dict[str, Any]:
        def op(pool: Any):
            GRN = pool.get("inqilab.goods.receipt")
            found = GRN.search([("id", "=", grn_id), ("company", "=", ctx.session.company_id)])
            if not found:
                raise HTTPException(status_code=404, detail="GRN not found")
            GRN.receive(found)
            return _ser_grn(found[0])
        res = _run_tryton(ctx, op)
        _audit(ctx, "grn_received", {"grn_id": grn_id})
        return res

    def _ser_prn(r: Any) -> dict[str, Any]:
        return {
            "id": r.id,
            "reference": r.reference,
            "supplier_id": _rec_id(r.supplier),
            "supplier_name": _rec_name(r.supplier),
            "source_location_id": _rec_id(r.source_location),
            "source_location_name": _rec_name(r.source_location),
            "return_date": _iso(r.return_date),
            "reason": r.reason,
            "state": r.state,
            "lines": [
                {
                    "id": ln.id,
                    "product_id": _rec_id(ln.product),
                    "product_name": _rec_name(ln.product),
                    "quantity": float(ln.quantity or 0),
                }
                for ln in r.lines
            ],
        }

    @router.get("/procurement/returns")
    def list_returns(
        ctx: Any = Depends(require_access(Permission.PROCUREMENT_READ, mod_id="MOD-04")),
    ) -> dict[str, Any]:
        items = _run_tryton(
            ctx,
            lambda p: [_ser_prn(r) for r in p.get("inqilab.purchase.return").search([("company", "=", ctx.session.company_id)], order=[("id", "DESC")])],
            readonly=True,
        )
        return {"items": items, "total": len(items)}

    @router.post("/procurement/returns", status_code=201)
    def create_return(
        body: PurchaseReturnCreateReq,
        ctx: Any = Depends(require_access(Permission.PROCUREMENT_WRITE, mod_id="MOD-04")),
    ) -> dict[str, Any]:
        def op(pool: Any):
            PRN = pool.get("inqilab.purchase.return")
            rec, = PRN.create([{
                "company": ctx.session.company_id,
                "supplier": body.supplier_id,
                "source_location": body.source_location_id,
                "return_date": body.return_date,
                "reason": body.reason,
                "requested_by_subject": ctx.session.subject,
                "lines": [("create", [{"product": ln.product_id, "quantity": ln.quantity, "notes": ln.notes} for ln in body.lines])],
            }])
            return _ser_prn(rec)
        res = _run_tryton(ctx, op)
        _audit(ctx, "purchase_return_created", {"return_id": res["id"]})
        return res

    @router.post("/procurement/returns/{ret_id}/{action}")
    def transition_return(
        ret_id: int,
        action: str,
        body: RejectReasonReq | None = None,
        ctx: Any = Depends(require_access(Permission.PROCUREMENT_READ, mod_id="MOD-04")),
    ) -> dict[str, Any]:
        if action not in {"submit", "approve", "reject", "complete"}:
            raise HTTPException(status_code=400, detail="Invalid return action")
        needed = Permission.PROCUREMENT_WRITE if action in {"submit", "complete"} else Permission.PROCUREMENT_APPROVE
        if needed not in ctx.session.permissions:
            raise HTTPException(status_code=403, detail="Insufficient permissions")

        def op(pool: Any):
            PRN = pool.get("inqilab.purchase.return")
            found = PRN.search([("id", "=", ret_id), ("company", "=", ctx.session.company_id)])
            if not found:
                raise HTTPException(status_code=404, detail="Purchase return not found")
            rec = found[0]
            if action == "submit":
                PRN.submit([rec])
            elif action == "approve":
                _ensure_not_self_approval(rec.requested_by_subject, ctx.session.subject, "purchase return")
                PRN.write([rec], {"approved_by_subject": ctx.session.subject})
                PRN.approve([rec])
            elif action == "reject":
                PRN.write([rec], {"approved_by_subject": ctx.session.subject, "rejection_reason": body.reason if body else None})
                PRN.reject([rec])
            else:
                PRN.complete_return([rec])
            return _ser_prn(rec)
        res = _run_tryton(ctx, op)
        _audit(ctx, f"purchase_return_{action}", {"return_id": ret_id})
        return res

    # ------------------------------------------------------------------
    # 2. Stock Management
    # ------------------------------------------------------------------

    @router.get("/stock/locations")
    def list_stock_locations(
        ctx: Any = Depends(require_access(Permission.INVENTORY_READ, mod_id="MOD-04")),
    ) -> dict[str, Any]:
        def op(pool: Any):
            Loc = pool.get("stock.location")
            recs = Loc.search([("type", "in", ["warehouse", "storage"])], order=[("name", "ASC")])
            return [{"id": r.id, "name": r.name, "code": r.code, "type": r.type, "parent_id": _rec_id(r.parent)} for r in recs]
        items = _run_tryton(ctx, op, readonly=True)
        return {"items": items, "total": len(items)}

    @router.post("/stock/locations", status_code=201)
    def create_stock_location(
        body: StockLocationCreateReq,
        ctx: Any = Depends(require_access(Permission.INVENTORY_WRITE, mod_id="MOD-04")),
    ) -> dict[str, Any]:
        def op(pool: Any):
            Loc = pool.get("stock.location")
            vals: dict[str, Any] = {"name": body.name.strip(), "type": body.type, "code": body.code}
            if body.parent_id:
                vals["parent"] = body.parent_id
            if body.type == "warehouse":
                st_in, st_out, st_stor = Loc.create([
                    {"name": f"{body.name.strip()} Input", "type": "storage"},
                    {"name": f"{body.name.strip()} Output", "type": "storage"},
                    {"name": f"{body.name.strip()} Storage", "type": "storage"},
                ])
                vals["input_location"] = st_in.id
                vals["output_location"] = st_out.id
                vals["storage_location"] = st_stor.id
            rec, = Loc.create([vals])
            return {"id": rec.id, "name": rec.name, "code": rec.code, "type": rec.type}
        res = _run_tryton(ctx, op)
        _audit(ctx, "stock_location_created", {"location_id": res["id"]})
        return res

    @router.post("/stock/transfers", status_code=201)
    def create_inter_warehouse_transfer(
        body: StockTransferCreateReq,
        ctx: Any = Depends(require_access(Permission.INVENTORY_WRITE, mod_id="MOD-04")),
    ) -> dict[str, Any]:
        if body.from_location_id == body.to_location_id:
            raise HTTPException(status_code=422, detail="Source and destination locations must differ")
        idem_key = body.idempotency_key.strip() if body.idempotency_key and body.idempotency_key.strip() else None

        def op(pool: Any):
            from trytond.backend import DatabaseIntegrityError
            from trytond.model.modelsql import SQLConstraintError

            Product = pool.get("product.product")
            Location = pool.get("stock.location")
            Move = pool.get("stock.move")
            Idem = pool.get("inqilab.stock.transfer.idempotency")

            if idem_key is not None:
                existing = Idem.search([
                    ("company", "=", ctx.session.company_id),
                    ("idempotency_key", "=", idem_key),
                ], limit=1)
                if existing:
                    raise HTTPException(status_code=409, detail="Duplicate stock transfer request rejected")

            from_locs = Location.search([("id", "=", body.from_location_id)], limit=1)
            to_locs = Location.search([("id", "=", body.to_location_id)], limit=1)
            if not from_locs or from_locs[0].type not in ("warehouse", "storage"):
                raise HTTPException(status_code=422, detail="Source location must be warehouse or storage")
            if not to_locs or to_locs[0].type not in ("warehouse", "storage"):
                raise HTTPException(status_code=422, detail="Destination location must be warehouse or storage")
            prods = Product.search([("id", "=", body.product_id)])
            if not prods:
                raise HTTPException(status_code=404, detail="Product not found")
            prod = prods[0]
            bal = _compute_product_stock_map(pool, ctx.session.company_id)
            available = bal.get((prod.id, body.from_location_id), 0.0)
            if float(body.quantity) > available + 1e-9:
                raise HTTPException(
                    status_code=422,
                    detail=f"Insufficient stock at source location: available {available}, requested {body.quantity}",
                )
            mv, = Move.create([{
                "company": ctx.session.company_id,
                "product": prod.id,
                "unit": prod.default_uom.id,
                "quantity": body.quantity,
                "from_location": body.from_location_id,
                "to_location": body.to_location_id,
                "planned_date": body.effective_date,
                "effective_date": body.effective_date,
            }])
            Move.do([mv])
            if idem_key is not None:
                try:
                    Idem.create([{
                        "company": ctx.session.company_id,
                        "idempotency_key": idem_key,
                        "move": mv.id,
                        "created_by_subject": ctx.session.subject,
                    }])
                except (DatabaseIntegrityError, SQLConstraintError) as exc:
                    raise HTTPException(status_code=409, detail="Duplicate stock transfer request rejected") from exc
            return {
                "id": mv.id,
                "product_id": prod.id,
                "quantity": float(mv.quantity),
                "state": mv.state,
                "idempotency_key": idem_key,
            }
        try:
            res = _run_tryton(ctx, op)
        except HTTPException:
            raise
        except Exception as exc:
            msg = str(exc).lower()
            if idem_key is not None and ("unique" in msg or "duplicate" in msg or "constraint" in msg):
                raise HTTPException(status_code=409, detail="Duplicate stock transfer request rejected") from exc
            raise
        _audit(ctx, "stock_transfer_executed", {"move_id": res["id"]})
        return res

    @router.get("/stock/reorder-rules")
    def list_reorder_rules(
        ctx: Any = Depends(require_access(Permission.INVENTORY_READ, mod_id="MOD-04")),
    ) -> dict[str, Any]:
        def op(pool: Any):
            R = pool.get("inqilab.stock.reorder.rule")
            recs = R.search([("company", "=", ctx.session.company_id)])
            return [
                {
                    "id": r.id,
                    "product_id": _rec_id(r.product),
                    "product_name": _rec_name(r.product),
                    "location_id": _rec_id(r.location),
                    "location_name": _rec_name(r.location),
                    "min_quantity": float(r.min_quantity),
                    "reorder_quantity": float(r.reorder_quantity),
                    "active": bool(r.active),
                }
                for r in recs
            ]
        items = _run_tryton(ctx, op, readonly=True)
        return {"items": items, "total": len(items)}

    @router.post("/stock/reorder-rules", status_code=201)
    def create_reorder_rule(
        body: ReorderRuleCreateReq,
        ctx: Any = Depends(require_access(Permission.INVENTORY_WRITE, mod_id="MOD-04")),
    ) -> dict[str, Any]:
        def op(pool: Any):
            R = pool.get("inqilab.stock.reorder.rule")
            rec, = R.create([{
                "company": ctx.session.company_id,
                "product": body.product_id,
                "location": body.location_id,
                "min_quantity": body.min_quantity,
                "reorder_quantity": body.reorder_quantity,
            }])
            return {"id": rec.id, "product_id": rec.product.id, "location_id": rec.location.id}
        res = _run_tryton(ctx, op)
        _audit(ctx, "reorder_rule_created", {"rule_id": res["id"]})
        return res

    @router.get("/stock/reorder-alerts")
    def list_reorder_alerts(
        ctx: Any = Depends(require_access(Permission.INVENTORY_READ, mod_id="MOD-04")),
    ) -> dict[str, Any]:
        def op(pool: Any):
            R = pool.get("inqilab.stock.reorder.rule")
            rules = R.search([("company", "=", ctx.session.company_id), ("active", "=", True)])
            bal = _compute_product_stock_map(pool, ctx.session.company_id)
            alerts = []
            for r in rules:
                on_hand = bal.get((r.product.id, r.location.id), 0.0)
                if on_hand <= float(r.min_quantity):
                    alerts.append({
                        "rule_id": r.id,
                        "product_id": r.product.id,
                        "product_name": _rec_name(r.product),
                        "location_id": r.location.id,
                        "location_name": _rec_name(r.location),
                        "on_hand": on_hand,
                        "min_quantity": float(r.min_quantity),
                        "suggested_order_quantity": float(r.reorder_quantity),
                    })
            return alerts
        items = _run_tryton(ctx, op, readonly=True)
        return {"items": items, "total": len(items)}

    @router.get("/stock/lots")
    def list_lots(
        ctx: Any = Depends(require_access(Permission.INVENTORY_READ, mod_id="MOD-04")),
    ) -> dict[str, Any]:
        def op(pool: Any):
            L = pool.get("inqilab.stock.lot.meta")
            recs = L.search([("company", "=", ctx.session.company_id)], order=[("expiry_date", "ASC")])
            return [
                {
                    "id": r.id,
                    "product_id": _rec_id(r.product),
                    "product_name": _rec_name(r.product),
                    "location_id": _rec_id(r.location),
                    "location_name": _rec_name(r.location),
                    "lot_number": r.lot_number,
                    "manufacturing_date": _iso(r.manufacturing_date),
                    "expiry_date": _iso(r.expiry_date),
                    "quantity": float(r.quantity or 0),
                    "expiry_status": r.get_expiry_status(),
                    "notes": r.notes,
                }
                for r in recs
            ]
        items = _run_tryton(ctx, op, readonly=True)
        return {"items": items, "total": len(items)}

    @router.post("/stock/lots", status_code=201)
    def create_lot(
        body: LotCreateReq,
        ctx: Any = Depends(require_access(Permission.INVENTORY_WRITE, mod_id="MOD-04")),
    ) -> dict[str, Any]:
        def op(pool: Any):
            L = pool.get("inqilab.stock.lot.meta")
            rec, = L.create([{
                "company": ctx.session.company_id,
                "product": body.product_id,
                "location": body.location_id,
                "lot_number": body.lot_number,
                "manufacturing_date": body.manufacturing_date,
                "expiry_date": body.expiry_date,
                "quantity": body.quantity,
                "notes": body.notes,
            }])
            return {"id": rec.id, "lot_number": rec.lot_number, "expiry_status": rec.get_expiry_status()}
        res = _run_tryton(ctx, op)
        _audit(ctx, "lot_created", {"lot_id": res["id"]})
        return res

    @router.get("/stock/expiry-alerts")
    def list_expiry_alerts(
        days: int = Query(default=30, ge=1, le=365),
        ctx: Any = Depends(require_access(Permission.INVENTORY_READ, mod_id="MOD-04")),
    ) -> dict[str, Any]:
        def op(pool: Any):
            L = pool.get("inqilab.stock.lot.meta")
            recs = L.search([("company", "=", ctx.session.company_id), ("expiry_date", "!=", None)], order=[("expiry_date", "ASC")])
            today = date.today()
            alerts = []
            for r in recs:
                delta = (r.expiry_date - today).days
                if delta <= days:
                    alerts.append({
                        "lot_id": r.id,
                        "lot_number": r.lot_number,
                        "product_id": r.product.id,
                        "product_name": _rec_name(r.product),
                        "expiry_date": _iso(r.expiry_date),
                        "days_remaining": delta,
                        "expiry_status": "expired" if delta < 0 else "expiring_soon",
                    })
            return alerts
        items = _run_tryton(ctx, op, readonly=True)
        return {"items": items, "total": len(items)}

    def _ser_adj(r: Any) -> dict[str, Any]:
        return {
            "id": r.id,
            "reference": r.reference,
            "location_id": _rec_id(r.location),
            "location_name": _rec_name(r.location),
            "adjustment_date": _iso(r.adjustment_date),
            "reason": r.reason,
            "state": r.state,
            "requested_by": r.requested_by_subject,
            "approved_by": r.approved_by_subject,
            "lines": [
                {"id": ln.id, "product_id": _rec_id(ln.product), "product_name": _rec_name(ln.product), "quantity_delta": float(ln.quantity_delta)}
                for ln in r.lines
            ],
        }

    @router.get("/stock/adjustments")
    def list_adjustments(
        ctx: Any = Depends(require_access(Permission.INVENTORY_READ, mod_id="MOD-04")),
    ) -> dict[str, Any]:
        items = _run_tryton(
            ctx,
            lambda p: [_ser_adj(r) for r in p.get("inqilab.stock.adjustment").search([("company", "=", ctx.session.company_id)], order=[("id", "DESC")])],
            readonly=True,
        )
        return {"items": items, "total": len(items)}

    @router.post("/stock/adjustments", status_code=201)
    def create_adjustment(
        body: StockAdjustmentCreateReq,
        ctx: Any = Depends(require_access(Permission.STOCK_ADJUST_REQUEST, mod_id="MOD-04")),
    ) -> dict[str, Any]:
        def op(pool: Any):
            A = pool.get("inqilab.stock.adjustment")
            if body.idempotency_key:
                existing = A.search([
                    ("company", "=", ctx.session.company_id),
                    ("idempotency_key", "=", body.idempotency_key.strip()),
                ], limit=1)
                if existing:
                    return _ser_adj(existing[0])
            rec, = A.create([{
                "company": ctx.session.company_id,
                "location": body.location_id,
                "adjustment_date": body.adjustment_date,
                "reason": body.reason,
                "idempotency_key": body.idempotency_key.strip() if body.idempotency_key else None,
                "requested_by_subject": ctx.session.subject,
                "lines": [("create", [{"product": ln.product_id, "quantity_delta": ln.quantity_delta, "notes": ln.notes} for ln in body.lines])],
            }])
            return _ser_adj(rec)
        res = _run_tryton(ctx, op)
        _audit(ctx, "stock_adjustment_created", {"adjustment_id": res["id"]})
        return res

    @router.post("/stock/adjustments/{adj_id}/{action}")
    def transition_adjustment(
        adj_id: int,
        action: str,
        body: RejectReasonReq | None = None,
        ctx: Any = Depends(require_access(Permission.INVENTORY_READ, mod_id="MOD-04")),
    ) -> dict[str, Any]:
        if action not in {"submit", "approve", "reject", "apply"}:
            raise HTTPException(status_code=400, detail="Invalid adjustment action")
        needed = Permission.STOCK_ADJUST_REQUEST if action == "submit" else Permission.STOCK_ADJUST_APPROVE
        if needed not in ctx.session.permissions:
            raise HTTPException(status_code=403, detail="Insufficient permissions")

        def op(pool: Any):
            A = pool.get("inqilab.stock.adjustment")
            found = A.search([("id", "=", adj_id), ("company", "=", ctx.session.company_id)])
            if not found:
                raise HTTPException(status_code=404, detail="Stock adjustment not found")
            rec = found[0]
            if action == "submit":
                A.submit([rec])
            elif action == "approve":
                _ensure_not_self_approval(rec.requested_by_subject, ctx.session.subject, "stock adjustment")
                A.write([rec], {"approved_by_subject": ctx.session.subject})
                A.approve([rec])
            elif action == "reject":
                A.write([rec], {"approved_by_subject": ctx.session.subject, "rejection_reason": body.reason if body else None})
                A.reject([rec])
            else:
                A.apply([rec])
            return _ser_adj(rec)
        res = _run_tryton(ctx, op)
        _audit(ctx, f"stock_adjustment_{action}", {"adjustment_id": adj_id})
        return res

    @router.get("/stock/barcodes")
    def list_barcodes(
        ctx: Any = Depends(require_access(Permission.INVENTORY_READ, mod_id="MOD-04")),
    ) -> dict[str, Any]:
        def op(pool: Any):
            B = pool.get("inqilab.product.barcode")
            recs = B.search([("company", "=", ctx.session.company_id)])
            return [
                {
                    "id": r.id,
                    "product_id": r.product.id,
                    "product_name": _rec_name(r.product),
                    "code": r.code,
                    "code_format": r.code_format,
                    "svg": render_qr_svg(r.code) if r.code_format == "qr" else render_barcode_svg(r.code),
                    "image_data_uri": render_qr_data_uri(r.code) if r.code_format == "qr" else render_barcode_data_uri(r.code),
                }
                for r in recs
            ]
        items = _run_tryton(ctx, op, readonly=True)
        return {"items": items, "total": len(items)}

    @router.post("/stock/barcodes", status_code=201)
    def create_barcode(
        body: BarcodeCreateReq,
        ctx: Any = Depends(require_access(Permission.INVENTORY_WRITE, mod_id="MOD-04")),
    ) -> dict[str, Any]:
        def op(pool: Any):
            B = pool.get("inqilab.product.barcode")
            rec, = B.create([{
                "company": ctx.session.company_id,
                "product": body.product_id,
                "code": body.code,
                "code_format": body.code_format,
            }])
            return {
                "id": rec.id,
                "product_id": rec.product.id,
                "code": rec.code,
                "code_format": rec.code_format,
                "svg": render_qr_svg(rec.code) if rec.code_format == "qr" else render_barcode_svg(rec.code),
                "image_data_uri": render_qr_data_uri(rec.code) if rec.code_format == "qr" else render_barcode_data_uri(rec.code),
            }
        res = _run_tryton(ctx, op)
        _audit(ctx, "barcode_created", {"barcode_id": res["id"]})
        return res

    @router.get("/stock/barcodes/scan/{code}")
    def scan_code(
        code: str,
        ctx: Any = Depends(require_access(Permission.INVENTORY_READ, mod_id="MOD-04")),
    ) -> dict[str, Any]:
        if not _SAFE_CODE_RE.match(code):
            raise HTTPException(status_code=400, detail="Invalid code format")

        def op(pool: Any):
            B = pool.get("inqilab.product.barcode")
            b_found = B.search([("code", "=", code.upper()), ("company", "=", ctx.session.company_id)], limit=1)
            if b_found:
                r = b_found[0]
                return {"kind": "product", "code": r.code, "product_id": r.product.id, "product_name": _rec_name(r.product)}
            A = pool.get("inqilab.asset")
            a_found = A.search([("qr_token", "=", code.upper()), ("company", "=", ctx.session.company_id)], limit=1)
            if a_found:
                a = a_found[0]
                return {"kind": "asset", "code": a.qr_token, "asset_id": a.id, "asset_code": a.asset_code, "name": a.name, "status": a.status}
            raise HTTPException(status_code=404, detail="Code not found")
        return _run_tryton(ctx, op, readonly=True)

    # ------------------------------------------------------------------
    # 3. Asset Management Extensions (Warranty, Inspection, Disposal, QR)
    # ------------------------------------------------------------------

    @router.get("/assets/warranties")
    def list_asset_warranties(
        ctx: Any = Depends(require_access(Permission.ASSET_READ, mod_id="MOD-21")),
    ) -> dict[str, Any]:
        def op(pool: Any):
            A = pool.get("inqilab.asset")
            recs = A.search([("company", "=", ctx.session.company_id)], order=[("warranty_end_date", "ASC")])
            return [
                {
                    "asset_id": a.id,
                    "asset_code": a.asset_code,
                    "name": a.name,
                    "status": a.status,
                    "warranty_provider": a.warranty_provider,
                    "warranty_start_date": _iso(a.warranty_start_date),
                    "warranty_end_date": _iso(a.warranty_end_date),
                    "warranty_terms": a.warranty_terms,
                    "warranty_status": a.get_warranty_status(),
                }
                for a in recs
            ]
        items = _run_tryton(ctx, op, readonly=True)
        return {"items": items, "total": len(items)}

    @router.get("/assets/{asset_id}/qr")
    def get_asset_qr_label(
        asset_id: int,
        ctx: Any = Depends(require_access(Permission.ASSET_READ, mod_id="MOD-21")),
    ) -> dict[str, Any]:
        def op(pool: Any):
            A = pool.get("inqilab.asset")
            found = A.search([("id", "=", asset_id), ("company", "=", ctx.session.company_id)])
            if not found:
                raise HTTPException(status_code=404, detail="Asset not found")
            a = found[0]
            token = a.qr_token or a.asset_code
            return {
                "asset_id": a.id,
                "asset_code": a.asset_code,
                "name": a.name,
                "qr_token": token,
                "qr_svg": render_qr_svg(token),
                "qr_data_uri": render_qr_data_uri(token),
                "barcode_svg": render_barcode_svg(a.asset_code),
                "barcode_data_uri": render_barcode_data_uri(a.asset_code),
            }
        return _run_tryton(ctx, op, readonly=True)

    @router.patch("/assets/{asset_id}/warranty")
    def update_asset_warranty(
        asset_id: int,
        body: AssetWarrantyUpdateReq,
        ctx: Any = Depends(require_access(Permission.ASSET_WRITE, mod_id="MOD-21")),
    ) -> dict[str, Any]:
        if body.warranty_start_date and body.warranty_end_date and body.warranty_end_date < body.warranty_start_date:
            raise HTTPException(status_code=422, detail="Warranty end date cannot precede warranty start date")

        def op(pool: Any):
            A = pool.get("inqilab.asset")
            found = A.search([("id", "=", asset_id), ("company", "=", ctx.session.company_id)])
            if not found:
                raise HTTPException(status_code=404, detail="Asset not found")
            asset = found[0]
            updates = body.model_dump(exclude_unset=True)
            if updates:
                A.write([asset], updates)
            return {
                "asset_id": asset.id,
                "asset_code": asset.asset_code,
                "warranty_provider": asset.warranty_provider,
                "warranty_start_date": _iso(asset.warranty_start_date),
                "warranty_end_date": _iso(asset.warranty_end_date),
                "warranty_terms": asset.warranty_terms,
                "warranty_status": asset.get_warranty_status(),
            }
        res = _run_tryton(ctx, op)
        _audit(ctx, "asset_warranty_updated", {"asset_id": asset_id})
        return res

    @router.get("/assets/{asset_id}/inspections")
    def list_asset_inspections(
        asset_id: int,
        ctx: Any = Depends(require_access(Permission.ASSET_READ, mod_id="MOD-21")),
    ) -> dict[str, Any]:
        def op(pool: Any):
            I = pool.get("inqilab.asset.inspection")
            recs = I.search([("asset", "=", asset_id), ("company", "=", ctx.session.company_id)], order=[("inspection_date", "DESC")])
            return [
                {
                    "id": r.id,
                    "asset_id": r.asset.id,
                    "inspection_date": _iso(r.inspection_date),
                    "inspector_name": r.inspector_name,
                    "condition_rating": r.condition_rating,
                    "findings": r.findings,
                    "recommended_action": r.recommended_action,
                    "next_inspection_date": _iso(r.next_inspection_date),
                    "recorded_by": r.recorded_by_subject,
                }
                for r in recs
            ]
        items = _run_tryton(ctx, op, readonly=True)
        return {"items": items, "total": len(items)}

    @router.post("/assets/{asset_id}/inspections", status_code=201)
    def create_asset_inspection(
        asset_id: int,
        body: AssetInspectionCreateReq,
        ctx: Any = Depends(require_access(Permission.ASSET_INSPECT, mod_id="MOD-21")),
    ) -> dict[str, Any]:
        def op(pool: Any):
            I = pool.get("inqilab.asset.inspection")
            rec, = I.create([{
                "company": ctx.session.company_id,
                "asset": asset_id,
                "inspection_date": body.inspection_date,
                "inspector_name": body.inspector_name,
                "condition_rating": body.condition_rating,
                "findings": body.findings,
                "recommended_action": body.recommended_action,
                "next_inspection_date": body.next_inspection_date,
                "recorded_by_subject": ctx.session.subject,
            }])
            return {"id": rec.id, "asset_id": rec.asset.id, "condition_rating": rec.condition_rating}
        res = _run_tryton(ctx, op)
        _audit(ctx, "asset_inspection_recorded", {"asset_id": asset_id, "inspection_id": res["id"]})
        return res

    def _ser_disp(r: Any) -> dict[str, Any]:
        return {
            "id": r.id,
            "reference": r.reference,
            "asset_id": r.asset.id,
            "asset_code": r.asset.asset_code,
            "asset_name": r.asset.name,
            "disposal_type": r.disposal_type,
            "request_date": _iso(r.request_date),
            "reason": r.reason,
            "state": r.state,
            "requested_by": r.requested_by_subject,
            "approved_by": r.approved_by_subject,
            "rejection_reason": r.rejection_reason,
            "completed_at": _iso(r.completed_at),
        }

    @router.get("/assets/disposals")
    def list_disposals(
        ctx: Any = Depends(require_access(Permission.ASSET_READ, mod_id="MOD-21")),
    ) -> dict[str, Any]:
        items = _run_tryton(
            ctx,
            lambda p: [_ser_disp(r) for r in p.get("inqilab.asset.disposal").search([("company", "=", ctx.session.company_id)], order=[("id", "DESC")])],
            readonly=True,
        )
        return {"items": items, "total": len(items)}

    @router.post("/assets/disposals", status_code=201)
    def create_disposal(
        body: AssetDisposalCreateReq,
        ctx: Any = Depends(require_access(Permission.ASSET_DISPOSE_REQUEST, mod_id="MOD-21")),
    ) -> dict[str, Any]:
        def op(pool: Any):
            D = pool.get("inqilab.asset.disposal")
            rec, = D.create([{
                "company": ctx.session.company_id,
                "asset": body.asset_id,
                "disposal_type": body.disposal_type,
                "request_date": body.request_date,
                "reason": body.reason,
                "requested_by_subject": ctx.session.subject,
            }])
            return _ser_disp(rec)
        res = _run_tryton(ctx, op)
        _audit(ctx, "asset_disposal_requested", {"disposal_id": res["id"]})
        return res

    @router.post("/assets/disposals/{disposal_id}/{action}")
    def transition_disposal(
        disposal_id: int,
        action: str,
        body: RejectReasonReq | None = None,
        ctx: Any = Depends(require_access(Permission.ASSET_READ, mod_id="MOD-21")),
    ) -> dict[str, Any]:
        if action not in {"approve", "reject", "complete"}:
            raise HTTPException(status_code=400, detail="Invalid disposal action")
        if Permission.ASSET_DISPOSE_APPROVE not in ctx.session.permissions:
            raise HTTPException(status_code=403, detail="Insufficient permissions")

        def op(pool: Any):
            D = pool.get("inqilab.asset.disposal")
            found = D.search([("id", "=", disposal_id), ("company", "=", ctx.session.company_id)])
            if not found:
                raise HTTPException(status_code=404, detail="Disposal request not found")
            rec = found[0]
            if action == "approve":
                _ensure_not_self_approval(rec.requested_by_subject, ctx.session.subject, "asset disposal")
                D.write([rec], {"approved_by_subject": ctx.session.subject})
                D.approve([rec])
            elif action == "reject":
                D.write([rec], {"approved_by_subject": ctx.session.subject, "rejection_reason": body.reason if body else None})
                D.reject([rec])
            else:
                D.write([rec], {"completed_at": datetime.now(timezone.utc).replace(tzinfo=None)})
                D.complete([rec])
            return _ser_disp(rec)
        res = _run_tryton(ctx, op)
        _audit(ctx, f"asset_disposal_{action}", {"disposal_id": disposal_id})
        return res

    # ------------------------------------------------------------------
    # 4. Administration, Stock Valuation (NO depreciation/GL), Reports, Exports, Schedules
    # ------------------------------------------------------------------

    def _build_advanced_report(pool: Any, company_id: int, report_key: str) -> tuple[str, list[str], list[list[Any]]]:
        if report_key == "stock_valuation":
            # Operational valuation only: on-hand qty * weighted average / list price (NO depreciation/GL posting).
            Product = pool.get("product.product")
            bal = _compute_product_stock_map(pool, company_id)
            qty_by_prod: dict[int, float] = {}
            for (pid, _lid), q in bal.items():
                qty_by_prod[pid] = qty_by_prod.get(pid, 0.0) + q
            prods = Product.search([("id", "in", list(qty_by_prod.keys()))]) if qty_by_prod else []
            rows: list[list[Any]] = []
            for p in prods:
                qty = qty_by_prod.get(p.id, 0.0)
                unit_cost = Decimal(str(p.template.list_price or 0))
                total_val = (Decimal(str(qty)) * unit_cost).quantize(Decimal("0.01"))
                rows.append([p.id, p.code or "", _rec_name(p) or "", qty, f"{unit_cost:.2f}", f"{total_val:.2f}"])
            return ("Stock Valuation (Operational — No Depreciation/Accounting)", ["Product ID", "Code", "Product", "On Hand Qty", "Unit Price", "Estimated Value"], rows)
        if report_key == "reorder_alerts":
            R = pool.get("inqilab.stock.reorder.rule")
            bal = _compute_product_stock_map(pool, company_id)
            rows = []
            for r in R.search([("company", "=", company_id), ("active", "=", True)]):
                on_hand = bal.get((r.product.id, r.location.id), 0.0)
                if on_hand <= float(r.min_quantity):
                    rows.append([r.id, _rec_name(r.product) or "", _rec_name(r.location) or "", on_hand, float(r.min_quantity), float(r.reorder_quantity)])
            return ("Minimum Stock / Reorder Alerts", ["Rule ID", "Product", "Location", "On Hand", "Min Qty", "Reorder Qty"], rows)
        if report_key == "expiry_alerts":
            L = pool.get("inqilab.stock.lot.meta")
            today = date.today()
            rows = []
            for r in L.search([("company", "=", company_id), ("expiry_date", "!=", None)], order=[("expiry_date", "ASC")]):
                days_rem = (r.expiry_date - today).days
                if days_rem <= 30:
                    rows.append([r.lot_number, _rec_name(r.product) or "", _iso(r.expiry_date), days_rem, "expired" if days_rem < 0 else "expiring_soon"])
            return ("Batch & Expiry Alerts (30 Days)", ["Lot Number", "Product", "Expiry Date", "Days Remaining", "Status"], rows)
        if report_key == "purchase_orders":
            PO = pool.get("inqilab.purchase.order")
            rows = [[r.reference, _rec_name(r.supplier) or "", _iso(r.order_date), _num(r.total_amount), r.state] for r in PO.search([("company", "=", company_id)], order=[("id", "DESC")])]
            return ("Purchase Orders Summary", ["Reference", "Supplier", "Order Date", "Total Amount", "State"], rows)
        if report_key == "disposals":
            D = pool.get("inqilab.asset.disposal")
            rows = [[r.reference, r.asset.asset_code, r.asset.name, r.disposal_type, _iso(r.request_date), r.state] for r in D.search([("company", "=", company_id)], order=[("id", "DESC")])]
            return ("Asset Disposals & Write-offs", ["Reference", "Asset Code", "Asset", "Type", "Request Date", "State"], rows)
        if report_key == "inspections":
            I = pool.get("inqilab.asset.inspection")
            rows = [[r.asset.asset_code, r.asset.name, _iso(r.inspection_date), r.inspector_name, r.condition_rating] for r in I.search([("company", "=", company_id)], order=[("inspection_date", "DESC")])]
            return ("Asset Inspections", ["Asset Code", "Asset", "Date", "Inspector", "Condition"], rows)
        if report_key == "activity_logs":
            A = pool.get("inqilab.asset.audit")
            rows = [[_iso(r.occurred_at), r.event_type, r.actor_subject or "", r.asset.asset_code if r.asset else "", r.detail or ""] for r in A.search([("company", "=", company_id)], order=[("id", "DESC")], limit=200)]
            return ("User Activity Logs", ["Occurred At", "Event", "Actor", "Asset", "Detail"], rows)
        raise HTTPException(status_code=404, detail=f"Unknown report key: {report_key}")

    @router.get("/reports/stock-valuation")
    def get_stock_valuation(
        ctx: Any = Depends(require_access(Permission.INVENTORY_READ, mod_id="MOD-04")),
    ) -> dict[str, Any]:
        title, headers, rows = _run_tryton(ctx, lambda p: _build_advanced_report(p, ctx.session.company_id, "stock_valuation"), readonly=True)
        total_value = sum((Decimal(str(r[5])) for r in rows), Decimal("0.00"))
        return {
            "title": title,
            "operational_only": True,
            "includes_depreciation": False,
            "includes_accounting_entries": False,
            "headers": headers,
            "items": [dict(zip(headers, r)) for r in rows],
            "total_estimated_value": f"{total_value:.2f}",
        }

    @router.get("/reports/advanced/{report_key}")
    def get_advanced_report(
        report_key: str,
        ctx: Any = Depends(require_access(Permission.ASSET_READ, mod_id="MOD-21")),
    ) -> dict[str, Any]:
        title, headers, rows = _run_tryton(ctx, lambda p: _build_advanced_report(p, ctx.session.company_id, report_key), readonly=True)
        return {"report_key": report_key, "title": title, "headers": headers, "items": [dict(zip(headers, r)) for r in rows], "total": len(rows)}

    @router.get("/reports/advanced/{report_key}/export")
    def export_advanced_report(
        report_key: str,
        format: str = Query(default="csv"),
        ctx: Any = Depends(require_access(Permission.ASSET_REPORT_EXPORT, mod_id="MOD-21")),
    ) -> Response:
        fmt = format.lower().strip()
        if fmt not in _ALLOWED_EXPORT_FORMATS:
            raise HTTPException(status_code=400, detail="Unsupported export format (use csv, xlsx, or pdf)")
        title, headers, rows = _run_tryton(ctx, lambda p: _build_advanced_report(p, ctx.session.company_id, report_key), readonly=True)
        if fmt == "csv":
            data = render_csv_bytes(headers, rows)
            media = "text/csv; charset=utf-8"
        elif fmt == "xlsx":
            data = render_xlsx_bytes(report_key, headers, rows)
            media = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        else:
            data = render_pdf_bytes(title, headers, rows)
            media = "application/pdf"
        _audit(ctx, "report_exported", {"report_key": report_key, "format": fmt})
        return Response(
            content=data,
            media_type=media,
            headers={"Content-Disposition": f'attachment; filename="{report_key}.{fmt}"'},
        )

    @router.get("/admin/activity-logs")
    def list_activity_logs(
        limit: int = Query(default=100, ge=1, le=500),
        ctx: Any = Depends(require_access(Permission.ACTIVITY_LOG_READ, mod_id="MOD-21")),
    ) -> dict[str, Any]:
        def op(pool: Any):
            A = pool.get("inqilab.asset.audit")
            recs = A.search([("company", "=", ctx.session.company_id)], order=[("id", "DESC")], limit=limit)
            return [
                {
                    "id": r.id,
                    "occurred_at": _iso(r.occurred_at),
                    "event_type": r.event_type,
                    "actor_subject": r.actor_subject,
                    "asset_code": r.asset.asset_code if r.asset else None,
                    "detail": r.detail,
                }
                for r in recs
            ]
        items = _run_tryton(ctx, op, readonly=True)
        return {"items": items, "total": len(items)}

    @router.get("/reports/schedules")
    def list_report_schedules(
        ctx: Any = Depends(require_access(Permission.REPORT_SCHEDULE, mod_id="MOD-21")),
    ) -> dict[str, Any]:
        def op(pool: Any):
            S = pool.get("inqilab.scheduled.report")
            recs = S.search([("company", "=", ctx.session.company_id)], order=[("id", "DESC")])
            return [
                {
                    "id": r.id,
                    "name": r.name,
                    "report_key": r.report_key,
                    "export_format": r.export_format,
                    "frequency": r.frequency,
                    "recipients": r.recipients,
                    "active": bool(r.active),
                    "last_run_at": _iso(r.last_run_at),
                    "next_run_at": _iso(r.next_run_at),
                    "last_status": r.last_status,
                    "run_count": int(r.run_count or 0),
                    "timezone": r.timezone or "UTC",
                    "delivery_status": "not_configured",
                    "execution_mode": _SCHEDULER_MODE,
                }
                for r in recs
            ]
        items = _run_tryton(ctx, op, readonly=True)
        return {
            "items": items,
            "total": len(items),
            "execution_mode": _SCHEDULER_MODE,
            "scheduler_note": _SCHEDULER_NOTE,
        }

    @router.post("/reports/schedules", status_code=201)
    def create_report_schedule(
        body: ScheduledReportCreateReq,
        ctx: Any = Depends(require_access(Permission.REPORT_SCHEDULE, mod_id="MOD-21")),
    ) -> dict[str, Any]:
        def op(pool: Any):
            S = pool.get("inqilab.scheduled.report")
            rec, = S.create([{
                "company": ctx.session.company_id,
                "name": body.name,
                "report_key": body.report_key,
                "export_format": body.export_format,
                "frequency": body.frequency,
                "recipients": body.recipients,
                "created_by_subject": ctx.session.subject,
            }])
            return {"id": rec.id, "name": rec.name, "active": bool(rec.active)}
        res = _run_tryton(ctx, op)
        _audit(ctx, "report_schedule_created", {"schedule_id": res["id"]})
        return res

    @router.patch("/reports/schedules/{schedule_id}")
    def update_report_schedule(
        schedule_id: int,
        body: ScheduledReportUpdateReq,
        ctx: Any = Depends(require_access(Permission.REPORT_SCHEDULE, mod_id="MOD-21")),
    ) -> dict[str, Any]:
        def op(pool: Any):
            S = pool.get("inqilab.scheduled.report")
            found = S.search([("id", "=", schedule_id), ("company", "=", ctx.session.company_id)])
            if not found:
                raise HTTPException(status_code=404, detail="Schedule not found")
            updates = body.model_dump(exclude_unset=True)
            if updates:
                S.write(found, updates)
            r = found[0]
            return {"id": r.id, "name": r.name, "active": bool(r.active), "frequency": r.frequency}
        res = _run_tryton(ctx, op)
        _audit(ctx, "report_schedule_updated", {"schedule_id": schedule_id})
        return res

    @router.post("/reports/schedules/{schedule_id}/run")
    def run_report_schedule_now(
        schedule_id: int,
        ctx: Any = Depends(require_access(Permission.REPORT_SCHEDULE, mod_id="MOD-21")),
    ) -> dict[str, Any]:
        def op(pool: Any):
            S = pool.get("inqilab.scheduled.report")
            found = S.search([("id", "=", schedule_id), ("company", "=", ctx.session.company_id)])
            if not found:
                raise HTTPException(status_code=404, detail="Schedule not found")
            rec = found[0]
            title, headers, rows = _build_advanced_report(pool, ctx.session.company_id, rec.report_key)
            now = datetime.now(timezone.utc).replace(tzinfo=None)
            S.write([rec], {"last_run_at": now, "last_status": f"ok ({len(rows)} rows)", "run_count": int(rec.run_count or 0) + 1})
            return {
                "id": rec.id,
                "title": title,
                "row_count": len(rows),
                "export_format": rec.export_format,
                "last_run_at": _iso(now),
                "delivery_status": "not_configured",
                "execution_mode": _SCHEDULER_MODE,
            }
        res = _run_tryton(ctx, op)
        _audit(ctx, "report_schedule_executed", {"schedule_id": schedule_id})
        return res

    @router.post("/reports/schedules/run-due")
    def run_due_report_schedules(
        ctx: Any = Depends(require_access(Permission.REPORT_SCHEDULE, mod_id="MOD-21")),
    ) -> dict[str, Any]:
        """Idempotent scheduler runner: executes only active schedules whose next_run_at <= now."""
        from datetime import timedelta

        def _next_at(base: datetime, freq: str) -> datetime:
            if freq == "daily":
                return base + timedelta(days=1)
            if freq == "monthly":
                return base + timedelta(days=30)
            return base + timedelta(days=7)

        def op(pool: Any):
            S = pool.get("inqilab.scheduled.report")
            now = datetime.now(timezone.utc).replace(tzinfo=None)
            recs = S.search([("company", "=", ctx.session.company_id), ("active", "=", True)])
            executed = []
            skipped = []
            failed = []
            for rec in recs:
                if rec.next_run_at and rec.next_run_at > now:
                    skipped.append(rec.id)
                    continue
                try:
                    _title, _headers, rows = _build_advanced_report(pool, ctx.session.company_id, rec.report_key)
                except Exception as exc:
                    err_text = str(exc)[:500]
                    S.write([rec], {
                        "last_run_at": now,
                        "last_status": "error",
                        "last_error": err_text,
                    })
                    failed.append({"id": rec.id, "error": err_text})
                    continue
                nxt = _next_at(now, rec.frequency)
                S.write([rec], {
                    "last_run_at": now,
                    "next_run_at": nxt,
                    "last_status": f"ok ({len(rows)} rows)",
                    "run_count": int(rec.run_count or 0) + 1,
                    "last_error": None,
                })
                executed.append({"id": rec.id, "row_count": len(rows), "next_run_at": _iso(nxt)})
            return {
                "executed": executed,
                "skipped": skipped,
                "failed": failed,
                "delivery_status": "not_configured",
                "execution_mode": _SCHEDULER_MODE,
                "scheduler_note": _SCHEDULER_NOTE,
            }
        res = _run_tryton(ctx, op)
        _audit(ctx, "report_schedules_run_due", {"executed_count": len(res["executed"])})
        return res

    return router
