from trytond.pool import Pool

from . import (
    advanced_stock,
    asset,
    assignment,
    attachment,
    maintenance,
    procurement,
    reporting_control,
    stock_control,
)


def register():
    Pool.register(
        asset.AssetCategory,
        asset.Asset,
        assignment.AssetAssignment,
        assignment.AssetTransfer,
        maintenance.AssetMaintenance,
        attachment.AssetAttachment,
        assignment.AssetAuditLog,
        stock_control.StockReorderRule,
        stock_control.StockAdjustmentRequest,
        stock_control.InventoryAuditLog,
        procurement.Supplier,
        procurement.PurchaseRequisition,
        procurement.PurchaseRequisitionLine,
        procurement.PurchaseOrder,
        procurement.PurchaseOrderLine,
        procurement.GoodsReceivedNote,
        procurement.GoodsReceivedNoteLine,
        procurement.PurchaseReturn,
        procurement.PurchaseReturnLine,
        advanced_stock.StockBatch,
        advanced_stock.InterWarehouseTransfer,
        advanced_stock.InterWarehouseTransferLine,
        reporting_control.ReportSchedule,
        module="inqilab_asset",
        type_="model",
    )
