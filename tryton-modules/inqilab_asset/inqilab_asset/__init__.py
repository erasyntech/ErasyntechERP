from trytond.pool import Pool

from . import asset, assignment, attachment, maintenance, procurement, stock_ops


def register():
    Pool.register(
        asset.AssetCategory,
        asset.Asset,
        asset.AssetInspection,
        asset.AssetDisposal,
        assignment.AssetAssignment,
        assignment.AssetTransfer,
        maintenance.AssetMaintenance,
        attachment.AssetAttachment,
        assignment.AssetAuditLog,
        procurement.Supplier,
        procurement.PurchaseRequisition,
        procurement.PurchaseRequisitionLine,
        procurement.PurchaseOrder,
        procurement.PurchaseOrderLine,
        procurement.GoodsReceipt,
        procurement.GoodsReceiptLine,
        procurement.PurchaseReturn,
        procurement.PurchaseReturnLine,
        stock_ops.StockReorderRule,
        stock_ops.StockLotMeta,
        stock_ops.StockAdjustment,
        stock_ops.StockAdjustmentLine,
        stock_ops.ProductBarcode,
        stock_ops.ScheduledReport,
        stock_ops.StockTransferIdempotency,
        module="inqilab_asset",
        type_="model",
    )
