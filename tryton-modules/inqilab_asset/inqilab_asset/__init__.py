from trytond.pool import Pool

from . import asset, assignment, attachment, maintenance


def register():
    Pool.register(
        asset.AssetCategory,
        asset.Asset,
        assignment.AssetAssignment,
        assignment.AssetTransfer,
        maintenance.AssetMaintenance,
        attachment.AssetAttachment,
        assignment.AssetAuditLog,
        module="inqilab_asset",
        type_="model",
    )
