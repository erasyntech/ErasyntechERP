"use client";

import React, { useCallback, useEffect, useState } from "react";
import { useAuth } from "@/components/auth/AuthContext";
import {
  InqilabButton,
  InqilabCard,
  InqilabFeedbackBanner,
  InqilabStatusBadge,
} from "@/components/inqilab/InqilabPrimitives";
import { InqilabWorkspaceShell } from "@/components/inqilab/InqilabWorkspaceShell";
import { EmptyState, ErrorState, LoadingState } from "@/components/ui/States";
import { bffApi } from "@/lib/bff-client";

type TabKey = "overview" | "warehouses" | "shipments" | "counts" | "reorder" | "adjustments" | "audit";

function resolveProductName(product: Record<string, unknown>): string {
  const name = typeof product.name === "string" ? product.name.trim() : "";
  if (name) return name;
  const recName = typeof product.rec_name === "string" ? product.rec_name.trim() : "";
  if (recName) return recName;
  const code = typeof product.code === "string" ? product.code.trim() : "";
  if (code) return code;
  return product.id !== undefined && product.id !== null ? `Product #${String(product.id)}` : "—";
}

export default function InqilabConsumablesPage() {
  const { hasPermission } = useAuth();
  const [activeTab, setActiveTab] = useState<TabKey>("overview");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  const [products, setProducts] = useState<Array<Record<string, unknown>>>([]);
  const [uoms, setUoms] = useState<Array<Record<string, unknown>>>([]);
  const [locations, setLocations] = useState<Array<Record<string, unknown>>>([]);
  const [moves, setMoves] = useState<Array<Record<string, unknown>>>([]);
  const [onHand, setOnHand] = useState<Array<Record<string, unknown>>>([]);
  const [shipments, setShipments] = useState<Array<Record<string, unknown>>>([]);
  const [selectedShipment, setSelectedShipment] = useState<Record<string, unknown> | null>(null);
  const [counts, setCounts] = useState<Array<Record<string, unknown>>>([]);
  const [selectedCount, setSelectedCount] = useState<Record<string, unknown> | null>(null);
  const [reorderRules, setReorderRules] = useState<Array<Record<string, unknown>>>([]);
  const [lowStockAlerts, setLowStockAlerts] = useState<Array<Record<string, unknown>>>([]);
  const [adjustments, setAdjustments] = useState<Array<Record<string, unknown>>>([]);
  const [auditEvents, setAuditEvents] = useState<Array<Record<string, unknown>>>([]);

  // Reorder rule form
  const [ruleProdId, setRuleProdId] = useState("");
  const [ruleLocId, setRuleLocId] = useState("");
  const [ruleMin, setRuleMin] = useState("5");
  const [ruleReorder, setRuleReorder] = useState("10");
  const [ruleTarget, setRuleTarget] = useState("25");

  // Adjustment request form
  const [adjProdId, setAdjProdId] = useState("");
  const [adjLocId, setAdjLocId] = useState("");
  const [adjQty, setAdjQty] = useState("1");
  const [adjReason, setAdjReason] = useState<"count_variance" | "damage" | "loss" | "expiry" | "correction" | "found" | "other">("count_variance");
  const [adjNotes, setAdjNotes] = useState("");

  // Create product form
  const [prodName, setProdName] = useState("");
  const [prodCode, setProdCode] = useState("");
  const [prodUomId, setProdUomId] = useState("");
  const [prodPrice, setProdPrice] = useState("0");
  const [submitting, setSubmitting] = useState(false);

  // Fixed shipment form (sends `lines` + required party/warehouse IDs)
  const [shipKind, setShipKind] = useState<"in" | "out" | "internal">("internal");
  const [shipWarehouseId, setShipWarehouseId] = useState("");
  const [shipSupplierId, setShipSupplierId] = useState("");
  const [shipCustomerId, setShipCustomerId] = useState("");
  const [shipFrom, setShipFrom] = useState("");
  const [shipTo, setShipTo] = useState("");
  const [shipProd, setShipProd] = useState("");
  const [shipQty, setShipQty] = useState("1");

  // Warehouse / location form
  const [locName, setLocName] = useState("");
  const [locType, setLocType] = useState<"warehouse" | "storage" | "view">("storage");
  const [locCode, setLocCode] = useState("");

  // Count form
  const [countLocId, setCountLocId] = useState("");
  const [countProdId, setCountProdId] = useState("");
  const [countQty, setCountQty] = useState("0");

  const canCreateConsumable = hasPermission("product:consumable:create");
  const canWriteInventory = hasPermission("inventory:write");
  const canWriteWarehouse = hasPermission("inventory:warehouse:write");
  const canApproveAdjust = hasPermission("inventory:adjust:approve");
  const canReadAudit = hasPermission("inventory:audit:read");

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [pRes, uRes, lRes, mRes] = await Promise.all([
        bffApi.inqilab.listProducts(0, 50),
        bffApi.inqilab.listUoms(0, 50),
        bffApi.inqilab.listLocations(0, 50),
        bffApi.inqilab.listMoves(0, 25),
      ]);
      setProducts(
        pRes.items.map((p) => ({
          ...p,
          name: resolveProductName(p),
        }))
      );
      setUoms(uRes.items);
      const firstUom = uRes.items[0];
      if (firstUom) {
        setProdUomId((prev) => prev || String(firstUom.id));
      }
      setLocations(lRes.items);
      setMoves(mRes.items);

      // Load Phase 3B-1 visibility datasets gracefully
      const [ohRes, shRes, ctRes] = await Promise.all([
        typeof bffApi.inqilab.getOnHand === "function"
          ? bffApi.inqilab.getOnHand({ limit: 50 }).catch(() => ({ items: [] }))
          : Promise.resolve({ items: [] }),
        typeof bffApi.inqilab.listShipments === "function"
          ? bffApi.inqilab.listShipments({ limit: 50 }).catch(() => ({ items: [] }))
          : Promise.resolve({ items: [] }),
        typeof bffApi.inqilab.listCounts === "function"
          ? bffApi.inqilab.listCounts({ limit: 50 }).catch(() => ({ items: [] }))
          : Promise.resolve({ items: [] }),
      ]);
      setOnHand(ohRes.items as Array<Record<string, unknown>>);
      setShipments(shRes.items as Array<Record<string, unknown>>);
      setCounts(ctRes.items as Array<Record<string, unknown>>);

      // Load Phase 3B-2 datasets gracefully
      const [rrRes, alertRes, adjRes, audRes] = await Promise.all([
        typeof bffApi.inqilab.listReorderRules === "function"
          ? bffApi.inqilab.listReorderRules({ limit: 50 }).catch(() => ({ items: [] }))
          : Promise.resolve({ items: [] }),
        typeof bffApi.inqilab.getLowStockAlerts === "function"
          ? bffApi.inqilab.getLowStockAlerts().catch(() => ({ items: [] }))
          : Promise.resolve({ items: [] }),
        typeof bffApi.inqilab.listAdjustmentRequests === "function"
          ? bffApi.inqilab.listAdjustmentRequests({ limit: 50 }).catch(() => ({ items: [] }))
          : Promise.resolve({ items: [] }),
        canReadAudit && typeof bffApi.inqilab.listInventoryAudit === "function"
          ? bffApi.inqilab.listInventoryAudit({ limit: 50 }).catch(() => ({ items: [] }))
          : Promise.resolve({ items: [] }),
      ]);
      setReorderRules(rrRes.items as Array<Record<string, unknown>>);
      setLowStockAlerts(alertRes.items as Array<Record<string, unknown>>);
      setAdjustments(adjRes.items as Array<Record<string, unknown>>);
      setAuditEvents(audRes.items as Array<Record<string, unknown>>);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load consumables");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    let cancelled = false;
    Promise.resolve().then(() => {
      if (!cancelled) void load();
    });
    return () => {
      cancelled = true;
    };
  }, [load]);

  const handleCreateProduct = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!prodName.trim()) return;
    setSubmitting(true);
    setError(null);
    setSuccess(null);
    try {
      await bffApi.inqilab.createProduct({
        name: prodName.trim(),
        code: prodCode.trim() || null,
        list_price: prodPrice || "0",
        default_uom_id: Number(prodUomId || uoms[0]?.id || 1),
      });
      setProdName("");
      setProdCode("");
      setSuccess("Consumable product created.");
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to create product");
    } finally {
      setSubmitting(false);
    }
  };

  const handleCreateShipment = async (e: React.FormEvent) => {
    e.preventDefault();
    const productId = Number(shipProd);
    const quantity = Number(shipQty);
    if (!productId || !Number.isFinite(quantity) || quantity <= 0) {
      setError("Please select a product and enter a quantity greater than 0.");
      return;
    }

    const payload: {
      kind: "in" | "out" | "internal";
      lines: Array<{ product_id: number; quantity: number }>;
      supplier_id?: number;
      customer_id?: number;
      warehouse_id?: number;
      from_location_id?: number;
      to_location_id?: number;
    } = {
      kind: shipKind,
      lines: [{ product_id: productId, quantity }],
    };

    if (shipKind === "in") {
      if (!Number(shipSupplierId) || !Number(shipWarehouseId)) {
        setError("Inbound shipments require both Supplier ID and Warehouse.");
        return;
      }
      payload.supplier_id = Number(shipSupplierId);
      payload.warehouse_id = Number(shipWarehouseId);
    } else if (shipKind === "out") {
      if (!Number(shipCustomerId) || !Number(shipWarehouseId)) {
        setError("Outbound shipments require both Customer ID and Warehouse.");
        return;
      }
      payload.customer_id = Number(shipCustomerId);
      payload.warehouse_id = Number(shipWarehouseId);
    } else {
      if (!Number(shipFrom) || !Number(shipTo)) {
        setError("Internal transfers require both From and To locations.");
        return;
      }
      payload.from_location_id = Number(shipFrom);
      payload.to_location_id = Number(shipTo);
    }

    setSubmitting(true);
    setError(null);
    setSuccess(null);
    try {
      await bffApi.inqilab.createShipment(payload);
      setSuccess(`Stock shipment (${shipKind}) recorded.`);
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to create shipment");
    } finally {
      setSubmitting(false);
    }
  };

  const handleCreateLocation = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!locName.trim()) return;
    setSubmitting(true);
    setError(null);
    setSuccess(null);
    try {
      await bffApi.inqilab.createLocation({
        name: locName.trim(),
        type: locType,
        code: locCode.trim() || null,
      });
      setLocName("");
      setLocCode("");
      setSuccess(`Location (${locType}) created.`);
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to create location");
    } finally {
      setSubmitting(false);
    }
  };

  const handleToggleLocation = async (locId: number, currentActive: boolean) => {
    setError(null);
    setSuccess(null);
    try {
      await bffApi.inqilab.updateLocation(locId, { active: !currentActive });
      setSuccess(`Location ${currentActive ? "deactivated" : "activated"}.`);
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to update location");
    }
  };

  const handleCreateCount = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!Number(countLocId) || !Number(countProdId)) {
      setError("Select both location and product for the stock count.");
      return;
    }
    setSubmitting(true);
    setError(null);
    setSuccess(null);
    try {
      await bffApi.inqilab.createInventoryCount({
        location_id: Number(countLocId),
        lines: [{ product_id: Number(countProdId), quantity: Number(countQty) || 0 }],
      });
      setSuccess("Stock inventory count created.");
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to create stock count");
    } finally {
      setSubmitting(false);
    }
  };

  const handleConfirmCount = async (inventoryId: number) => {
    setError(null);
    setSuccess(null);
    try {
      await bffApi.inqilab.confirmInventoryCount(inventoryId);
      setSuccess(`Stock count #${inventoryId} confirmed.`);
      setSelectedCount(null);
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to confirm stock count");
    }
  };

  const handleCreateReorderRule = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!Number(ruleProdId) || !Number(ruleLocId)) {
      setError("Select both product and location for the reorder rule.");
      return;
    }
    setSubmitting(true);
    setError(null);
    setSuccess(null);
    try {
      await bffApi.inqilab.createReorderRule({
        product_id: Number(ruleProdId),
        location_id: Number(ruleLocId),
        min_qty: Number(ruleMin),
        reorder_qty: Number(ruleReorder),
        target_qty: Number(ruleTarget),
      });
      setSuccess("Reorder rule created.");
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to create reorder rule");
    } finally {
      setSubmitting(false);
    }
  };

  const handleToggleRule = async (ruleId: number, currentActive: boolean) => {
    setError(null);
    setSuccess(null);
    try {
      await bffApi.inqilab.updateReorderRule(ruleId, { active: !currentActive });
      setSuccess(`Reorder rule ${currentActive ? "deactivated" : "activated"}.`);
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to update reorder rule");
    }
  };

  const handleCreateAdjustment = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!Number(adjProdId) || !Number(adjLocId) || Number(adjQty) === 0) {
      setError("Select product, location, and a non-zero quantity delta.");
      return;
    }
    setSubmitting(true);
    setError(null);
    setSuccess(null);
    try {
      await bffApi.inqilab.createAdjustmentRequest({
        product_id: Number(adjProdId),
        location_id: Number(adjLocId),
        adjustment_qty: Number(adjQty),
        reason_code: adjReason,
        notes: adjNotes.trim() || null,
      });
      setAdjNotes("");
      setSuccess("Adjustment request submitted for approval.");
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to submit adjustment request");
    } finally {
      setSubmitting(false);
    }
  };

  const handleAdjustmentAction = async (
    requestId: number,
    action: "approve" | "reject" | "cancel"
  ) => {
    setError(null);
    setSuccess(null);
    try {
      if (action === "approve") await bffApi.inqilab.approveAdjustmentRequest(requestId);
      else if (action === "reject") await bffApi.inqilab.rejectAdjustmentRequest(requestId, "Rejected via workspace");
      else await bffApi.inqilab.cancelAdjustmentRequest(requestId, "Cancelled via workspace");
      setSuccess(`Adjustment request #${requestId} ${action}d.`);
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : `Failed to ${action} adjustment request`);
    }
  };

  const warehouses = locations.filter((l) => l.type === "warehouse");

  const tabs: Array<{ key: TabKey; label: string }> = [
    { key: "overview", label: "Products & On-Hand" },
    { key: "warehouses", label: "Warehouses & Stores" },
    { key: "shipments", label: "Transfers & Shipments" },
    { key: "counts", label: "Counts & Reconciliation" },
    { key: "reorder", label: `Reorder & Alerts (${lowStockAlerts.length})` },
    { key: "adjustments", label: "Adjustment Approvals" },
    ...(canReadAudit ? [{ key: "audit" as TabKey, label: "Audit Log" }] : []),
  ];

  return (
    <InqilabWorkspaceShell
      title="Consumable Inventory"
      subtitle="Consumable products, on-hand stock, warehouses, transfers, and reconciliation"
    >
      <InqilabFeedbackBanner
        error={error}
        success={success}
        onClear={() => {
          setError(null);
          setSuccess(null);
        }}
      />

      {/* Tab Navigation */}
      <div
        role="tablist"
        aria-label="Consumable inventory sections"
        className="flex flex-wrap gap-2 border-b border-[#E5E7EB] pb-2"
      >
        {tabs.map((tab) => (
          <button
            key={tab.key}
            role="tab"
            type="button"
            aria-selected={activeTab === tab.key}
            onClick={() => setActiveTab(tab.key)}
            className={`rounded-lg px-3 py-1.5 text-xs font-semibold transition-colors cursor-pointer ${
              activeTab === tab.key
                ? "bg-[#B91C1C] text-[#FFFFFF]"
                : "border border-[#E5E7EB] bg-[#FFFFFF] text-[#111827] hover:bg-[#FEF2F2] hover:text-[#B91C1C]"
            }`}
          >
            {tab.label}
          </button>
        ))}
      </div>

      {activeTab === "overview" && (
        <>
          {(canCreateConsumable || canWriteInventory) && (
            <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
              {canCreateConsumable && (
                <InqilabCard>
                  <h2 className="mb-3 text-sm font-semibold text-[#111827]">
                    Add Consumable Product
                  </h2>
                  <form onSubmit={handleCreateProduct} className="grid grid-cols-1 gap-3 sm:grid-cols-3">
                    <input
                      type="text"
                      required
                      placeholder="Product name"
                      aria-label="Product name"
                      value={prodName}
                      onChange={(e) => setProdName(e.target.value)}
                      className="rounded-lg border border-[#E5E7EB] px-3 py-2 text-sm"
                    />
                    <input
                      type="text"
                      placeholder="SKU / Code"
                      aria-label="SKU / Code"
                      value={prodCode}
                      onChange={(e) => setProdCode(e.target.value)}
                      className="rounded-lg border border-[#E5E7EB] px-3 py-2 text-sm"
                    />
                    <select
                      required
                      aria-label="Default unit of measure"
                      value={prodUomId}
                      onChange={(e) => setProdUomId(e.target.value)}
                      className="rounded-lg border border-[#E5E7EB] bg-[#FFFFFF] px-3 py-2 text-sm"
                    >
                      {uoms.map((u) => (
                        <option key={String(u.id)} value={String(u.id)}>
                          {String(u.name)}
                        </option>
                      ))}
                    </select>
                    <div className="flex gap-2 sm:col-span-3">
                      <input
                        type="number"
                        step="0.01"
                        min="0"
                        placeholder="Price"
                        aria-label="List price"
                        value={prodPrice}
                        onChange={(e) => setProdPrice(e.target.value)}
                        className="w-28 rounded-lg border border-[#E5E7EB] px-3 py-2 text-sm"
                      />
                      <InqilabButton type="submit" isLoading={submitting} className="flex-1 sm:flex-none">
                        Add
                      </InqilabButton>
                    </div>
                  </form>
                </InqilabCard>
              )}

              {canWriteInventory && (
                <InqilabCard>
                  <h2 className="mb-3 text-sm font-semibold text-[#111827]">
                    Record Stock Shipment
                  </h2>
                  <form onSubmit={handleCreateShipment} className="grid grid-cols-1 gap-3 sm:grid-cols-2">
                    <select
                      aria-label="Shipment type"
                      value={shipKind}
                      onChange={(e) => setShipKind(e.target.value as "in" | "out" | "internal")}
                      className="rounded-lg border border-[#E5E7EB] bg-[#FFFFFF] px-3 py-2 text-sm"
                    >
                      <option value="internal">Internal Transfer</option>
                      <option value="in">Receive (In)</option>
                      <option value="out">Issue (Out)</option>
                    </select>
                    <select
                      required
                      aria-label="Product"
                      value={shipProd}
                      onChange={(e) => setShipProd(e.target.value)}
                      className="rounded-lg border border-[#E5E7EB] bg-[#FFFFFF] px-3 py-2 text-sm"
                    >
                      <option value="">Select product...</option>
                      {products.map((p) => (
                        <option key={String(p.id)} value={String(p.id)}>
                          {resolveProductName(p)}
                        </option>
                      ))}
                    </select>

                    {shipKind === "internal" ? (
                      <>
                        <select
                          required
                          aria-label="From location"
                          value={shipFrom}
                          onChange={(e) => setShipFrom(e.target.value)}
                          className="rounded-lg border border-[#E5E7EB] bg-[#FFFFFF] px-3 py-2 text-sm"
                        >
                          <option value="">From location...</option>
                          {locations.map((l) => (
                            <option key={String(l.id)} value={String(l.id)}>
                              {String(l.name)} ({String(l.type)})
                            </option>
                          ))}
                        </select>
                        <select
                          required
                          aria-label="To location"
                          value={shipTo}
                          onChange={(e) => setShipTo(e.target.value)}
                          className="rounded-lg border border-[#E5E7EB] bg-[#FFFFFF] px-3 py-2 text-sm"
                        >
                          <option value="">To location...</option>
                          {locations.map((l) => (
                            <option key={String(l.id)} value={String(l.id)}>
                              {String(l.name)} ({String(l.type)})
                            </option>
                          ))}
                        </select>
                      </>
                    ) : (
                      <>
                        <select
                          required
                          aria-label="Warehouse"
                          value={shipWarehouseId}
                          onChange={(e) => setShipWarehouseId(e.target.value)}
                          className="rounded-lg border border-[#E5E7EB] bg-[#FFFFFF] px-3 py-2 text-sm"
                        >
                          <option value="">Select warehouse...</option>
                          {warehouses.map((w) => (
                            <option key={String(w.id)} value={String(w.id)}>
                              {String(w.name)}
                            </option>
                          ))}
                        </select>
                        {shipKind === "in" ? (
                          <input
                            type="number"
                            min="1"
                            required
                            placeholder="Supplier ID"
                            aria-label="Supplier ID"
                            value={shipSupplierId}
                            onChange={(e) => setShipSupplierId(e.target.value)}
                            className="rounded-lg border border-[#E5E7EB] px-3 py-2 text-sm"
                          />
                        ) : (
                          <input
                            type="number"
                            min="1"
                            required
                            placeholder="Customer ID"
                            aria-label="Customer ID"
                            value={shipCustomerId}
                            onChange={(e) => setShipCustomerId(e.target.value)}
                            className="rounded-lg border border-[#E5E7EB] px-3 py-2 text-sm"
                          />
                        )}
                      </>
                    )}

                    <input
                      type="number"
                      min="0.01"
                      step="0.01"
                      required
                      aria-label="Quantity"
                      value={shipQty}
                      onChange={(e) => setShipQty(e.target.value)}
                      className="rounded-lg border border-[#E5E7EB] px-3 py-2 text-sm"
                    />
                    <InqilabButton type="submit" isLoading={submitting}>
                      Record Shipment
                    </InqilabButton>
                  </form>
                </InqilabCard>
              )}
            </div>
          )}

          {loading ? (
            <LoadingState label="Loading consumable stock..." />
          ) : error && products.length === 0 ? (
            <ErrorState description={error} onRetry={() => void load()} />
          ) : (
            <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
              <InqilabCard>
                <h2 className="mb-3 text-sm font-semibold text-[#111827]">
                  Consumable Products ({products.length})
                </h2>
                {products.length === 0 ? (
                  <EmptyState title="No products yet" description="Create a consumable item to track stock." />
                ) : (
                  <div className="overflow-x-auto">
                    <table className="w-full text-left text-sm">
                      <thead className="border-b border-[#E5E7EB] text-xs text-[#6B7280]">
                        <tr>
                          <th className="py-2 pr-3">Code</th>
                          <th className="py-2 pr-3">Name</th>
                          <th className="py-2">Type</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-[#E5E7EB]">
                        {products.map((p) => (
                          <tr key={String(p.id)}>
                            <td className="py-2 pr-3 font-mono text-xs">{String(p.code ?? "—")}</td>
                            <td className="py-2 pr-3 font-medium">{resolveProductName(p)}</td>
                            <td className="py-2 text-xs text-[#6B7280]">{String(p.type ?? "goods")}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                )}
              </InqilabCard>

              <InqilabCard>
                <h2 className="mb-3 text-sm font-semibold text-[#111827]">
                  On-Hand Stock Balances ({onHand.length})
                </h2>
                {onHand.length === 0 ? (
                  <EmptyState title="No on-hand balances" description="Complete stock moves to see balances per location." />
                ) : (
                  <div className="overflow-x-auto">
                    <table className="w-full text-left text-sm">
                      <thead className="border-b border-[#E5E7EB] text-xs text-[#6B7280]">
                        <tr>
                          <th className="py-2 pr-3">Product</th>
                          <th className="py-2 pr-3">Location</th>
                          <th className="py-2 text-right">Qty</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-[#E5E7EB]">
                        {onHand.map((row, idx) => (
                          <tr key={`${row.product_id}-${row.location_id}-${idx}`}>
                            <td className="py-2 pr-3 font-medium">{String(row.product_name ?? "—")}</td>
                            <td className="py-2 pr-3 text-xs text-[#6B7280]">{String(row.location_name ?? "—")}</td>
                            <td className="py-2 text-right font-mono text-xs font-semibold">{String(row.quantity ?? 0)}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                )}
              </InqilabCard>
            </div>
          )}

          {!loading && moves.length > 0 && (
            <InqilabCard>
              <h2 className="mb-3 text-sm font-semibold text-[#111827]">
                Recent Stock Moves ({moves.length})
              </h2>
              <div className="overflow-x-auto">
                <table className="w-full text-left text-sm">
                  <thead className="border-b border-[#E5E7EB] text-xs text-[#6B7280]">
                    <tr>
                      <th className="py-2 pr-3">ID</th>
                      <th className="py-2 pr-3">Product</th>
                      <th className="py-2 pr-3">Quantity</th>
                      <th className="py-2">State</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[#E5E7EB]">
                    {moves.slice(0, 15).map((m) => (
                      <tr key={String(m.id)}>
                        <td className="py-2 pr-3 font-mono text-xs">#{String(m.id)}</td>
                        <td className="py-2 pr-3 text-xs">{String(m.product ?? "—")}</td>
                        <td className="py-2 pr-3 font-mono text-xs">{String(m.quantity ?? 0)}</td>
                        <td className="py-2">
                          <InqilabStatusBadge status={String(m.state ?? "draft")} />
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </InqilabCard>
          )}
        </>
      )}

      {activeTab === "warehouses" && (
        <div className="space-y-6">
          {canWriteWarehouse && (
            <InqilabCard>
              <h2 className="mb-3 text-sm font-semibold text-[#111827]">
                Add Warehouse / Store Location
              </h2>
              <form onSubmit={handleCreateLocation} className="grid grid-cols-1 gap-3 sm:grid-cols-4">
                <input
                  type="text"
                  required
                  placeholder="Location name"
                  aria-label="Location name"
                  value={locName}
                  onChange={(e) => setLocName(e.target.value)}
                  className="rounded-lg border border-[#E5E7EB] px-3 py-2 text-sm"
                />
                <input
                  type="text"
                  placeholder="Code (optional)"
                  aria-label="Location code"
                  value={locCode}
                  onChange={(e) => setLocCode(e.target.value)}
                  className="rounded-lg border border-[#E5E7EB] px-3 py-2 text-sm"
                />
                <select
                  aria-label="Location type"
                  value={locType}
                  onChange={(e) => setLocType(e.target.value as "warehouse" | "storage" | "view")}
                  className="rounded-lg border border-[#E5E7EB] bg-[#FFFFFF] px-3 py-2 text-sm"
                >
                  <option value="storage">Storage</option>
                  <option value="warehouse">Warehouse</option>
                  <option value="view">View</option>
                </select>
                <InqilabButton type="submit" isLoading={submitting}>
                  Create Location
                </InqilabButton>
              </form>
            </InqilabCard>
          )}
          <InqilabCard>
            <h2 className="mb-3 text-sm font-semibold text-[#111827]">
              Warehouses & Stores ({locations.length})
            </h2>
            {locations.length === 0 ? (
              <EmptyState title="No locations" description="No warehouses or storage locations found." />
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-left text-sm">
                  <thead className="border-b border-[#E5E7EB] text-xs text-[#6B7280]">
                    <tr>
                      <th className="py-2 pr-3">ID</th>
                      <th className="py-2 pr-3">Name</th>
                      <th className="py-2 pr-3">Type</th>
                      {canWriteWarehouse && <th className="py-2">Action</th>}
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[#E5E7EB]">
                    {locations.map((l) => {
                      const isActive = l.active !== false;
                      return (
                        <tr key={String(l.id)}>
                          <td className="py-2 pr-3 font-mono text-xs">#{String(l.id)}</td>
                          <td className="py-2 pr-3 font-medium">{String(l.name)}</td>
                          <td className="py-2 pr-3 text-xs text-[#6B7280]">{String(l.type)}</td>
                          {canWriteWarehouse && (
                            <td className="py-2">
                              <InqilabButton
                                variant="outline"
                                size="sm"
                                onClick={() => void handleToggleLocation(Number(l.id), isActive)}
                              >
                                {isActive ? "Deactivate" : "Activate"}
                              </InqilabButton>
                            </td>
                          )}
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
            )}
          </InqilabCard>
        </div>
      )}

      {activeTab === "shipments" && (
        <div className="space-y-6">
          <InqilabCard>
            <h2 className="mb-3 text-sm font-semibold text-[#111827]">
              Transfers & Shipments ({shipments.length})
            </h2>
            {shipments.length === 0 ? (
              <EmptyState title="No shipments recorded" description="Record an inbound, outbound, or internal transfer shipment." />
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-left text-sm">
                  <thead className="border-b border-[#E5E7EB] text-xs text-[#6B7280]">
                    <tr>
                      <th className="py-2 pr-3">Kind</th>
                      <th className="py-2 pr-3">Number</th>
                      <th className="py-2 pr-3">Lines</th>
                      <th className="py-2 pr-3">State</th>
                      <th className="py-2">Details</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[#E5E7EB]">
                    {shipments.map((s) => (
                      <tr key={`${s.kind}-${s.id}`}>
                        <td className="py-2 pr-3 uppercase text-xs font-semibold">{String(s.kind)}</td>
                        <td className="py-2 pr-3 font-mono text-xs">{String(s.number ?? `#${s.id}`)}</td>
                        <td className="py-2 pr-3 text-xs">{String(s.line_count ?? 0)}</td>
                        <td className="py-2 pr-3"><InqilabStatusBadge status={String(s.state)} /></td>
                        <td className="py-2">
                          <InqilabButton
                            variant="outline"
                            size="sm"
                            onClick={async () => {
                              try {
                                const detail = await bffApi.inqilab.getShipment(
                                  s.kind as "in" | "out" | "internal",
                                  Number(s.id)
                                );
                                setSelectedShipment(detail);
                              } catch (err) {
                                setError(err instanceof Error ? err.message : "Failed to load shipment detail");
                              }
                            }}
                          >
                            View
                          </InqilabButton>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </InqilabCard>

          {selectedShipment && (
            <InqilabCard>
              <div className="mb-3 flex items-center justify-between">
                <h3 className="text-sm font-semibold text-[#111827]">
                  Shipment Detail: {String(selectedShipment.number ?? `#${selectedShipment.id}`)} ({String(selectedShipment.kind)})
                </h3>
                <InqilabButton variant="outline" size="sm" onClick={() => setSelectedShipment(null)}>
                  Close
                </InqilabButton>
              </div>
              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs">
                  <thead className="border-b border-[#E5E7EB] text-[#6B7280]">
                    <tr>
                      <th className="py-1.5 pr-3">Product</th>
                      <th className="py-1.5 pr-3">From</th>
                      <th className="py-1.5 pr-3">To</th>
                      <th className="py-1.5 text-right">Qty</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[#E5E7EB]">
                    {((selectedShipment.lines as Array<Record<string, unknown>>) ?? []).map((ln) => (
                      <tr key={String(ln.id)}>
                        <td className="py-1.5 pr-3">{String(ln.product_name ?? "—")}</td>
                        <td className="py-1.5 pr-3">{String(ln.from_location ?? "—")}</td>
                        <td className="py-1.5 pr-3">{String(ln.to_location ?? "—")}</td>
                        <td className="py-1.5 text-right font-mono">{String(ln.quantity ?? 0)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </InqilabCard>
          )}
        </div>
      )}

      {activeTab === "counts" && (
        <div className="space-y-6">
          {canWriteInventory && (
            <InqilabCard>
              <h2 className="mb-3 text-sm font-semibold text-[#111827]">
                New Stock Count
              </h2>
              <form onSubmit={handleCreateCount} className="grid grid-cols-1 gap-3 sm:grid-cols-4">
                <select
                  required
                  aria-label="Count location"
                  value={countLocId}
                  onChange={(e) => setCountLocId(e.target.value)}
                  className="rounded-lg border border-[#E5E7EB] bg-[#FFFFFF] px-3 py-2 text-sm"
                >
                  <option value="">Select location...</option>
                  {locations.map((l) => (
                    <option key={String(l.id)} value={String(l.id)}>
                      {String(l.name)} ({String(l.type)})
                    </option>
                  ))}
                </select>
                <select
                  required
                  aria-label="Count product"
                  value={countProdId}
                  onChange={(e) => setCountProdId(e.target.value)}
                  className="rounded-lg border border-[#E5E7EB] bg-[#FFFFFF] px-3 py-2 text-sm"
                >
                  <option value="">Select product...</option>
                  {products.map((p) => (
                    <option key={String(p.id)} value={String(p.id)}>
                      {resolveProductName(p)}
                    </option>
                  ))}
                </select>
                <input
                  type="number"
                  min="0"
                  step="0.01"
                  required
                  aria-label="Counted quantity"
                  value={countQty}
                  onChange={(e) => setCountQty(e.target.value)}
                  className="rounded-lg border border-[#E5E7EB] px-3 py-2 text-sm"
                />
                <InqilabButton type="submit" isLoading={submitting}>
                  Create Count
                </InqilabButton>
              </form>
            </InqilabCard>
          )}

          <InqilabCard>
            <h2 className="mb-3 text-sm font-semibold text-[#111827]">
              Counts & Reconciliation ({counts.length})
            </h2>
            {counts.length === 0 ? (
              <EmptyState title="No stock counts yet" description="Create a physical count to compare expected vs counted quantities." />
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-left text-sm">
                  <thead className="border-b border-[#E5E7EB] text-xs text-[#6B7280]">
                    <tr>
                      <th className="py-2 pr-3">ID</th>
                      <th className="py-2 pr-3">Location</th>
                      <th className="py-2 pr-3">Date</th>
                      <th className="py-2 pr-3">State</th>
                      <th className="py-2">Actions</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[#E5E7EB]">
                    {counts.map((c) => (
                      <tr key={String(c.id)}>
                        <td className="py-2 pr-3 font-mono text-xs">#{String(c.id)}</td>
                        <td className="py-2 pr-3 text-xs">
                          {typeof c.location === "object" && c.location
                            ? String((c.location as Record<string, unknown>).name)
                            : "—"}
                        </td>
                        <td className="py-2 pr-3 text-xs">{String(c.date ?? "—")}</td>
                        <td className="py-2 pr-3"><InqilabStatusBadge status={String(c.state)} /></td>
                        <td className="py-2 flex flex-wrap gap-2">
                          <InqilabButton
                            variant="outline"
                            size="sm"
                            onClick={async () => {
                              try {
                                const detail = await bffApi.inqilab.getCount(Number(c.id));
                                setSelectedCount(detail);
                              } catch (err) {
                                setError(err instanceof Error ? err.message : "Failed to load count detail");
                              }
                            }}
                          >
                            Variance
                          </InqilabButton>
                          {canWriteInventory && String(c.state) === "draft" && (
                            <InqilabButton
                              size="sm"
                              onClick={() => void handleConfirmCount(Number(c.id))}
                            >
                              Confirm
                            </InqilabButton>
                          )}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </InqilabCard>

          {selectedCount && (
            <InqilabCard>
              <div className="mb-3 flex items-center justify-between">
                <h3 className="text-sm font-semibold text-[#111827]">
                  Reconciliation Variance — Count #{String(selectedCount.id)} (Total Variance:{" "}
                  <span className="font-mono text-[#B91C1C]">
                    {String(selectedCount.total_variance ?? 0)}
                  </span>
                  )
                </h3>
                <InqilabButton variant="outline" size="sm" onClick={() => setSelectedCount(null)}>
                  Close
                </InqilabButton>
              </div>
              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs">
                  <thead className="border-b border-[#E5E7EB] text-[#6B7280]">
                    <tr>
                      <th className="py-1.5 pr-3">Product</th>
                      <th className="py-1.5 pr-3 text-right">Expected</th>
                      <th className="py-1.5 pr-3 text-right">Counted</th>
                      <th className="py-1.5 text-right">Variance</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[#E5E7EB]">
                    {((selectedCount.lines as Array<Record<string, unknown>>) ?? []).map((ln) => (
                      <tr key={String(ln.id)}>
                        <td className="py-1.5 pr-3">{String(ln.product_name ?? "—")}</td>
                        <td className="py-1.5 pr-3 text-right font-mono">{String(ln.expected_quantity ?? 0)}</td>
                        <td className="py-1.5 pr-3 text-right font-mono">{String(ln.quantity ?? 0)}</td>
                        <td className="py-1.5 text-right font-mono font-semibold text-[#B91C1C]">
                          {String(ln.variance ?? 0)}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </InqilabCard>
          )}
        </div>
      )}
      {activeTab === "reorder" && (
        <div className="space-y-6">
          {canWriteInventory && (
            <InqilabCard>
              <h2 className="mb-3 text-sm font-semibold text-[#111827]">
                Create Reorder Rule
              </h2>
              <form onSubmit={handleCreateReorderRule} className="grid grid-cols-1 gap-3 sm:grid-cols-6">
                <select
                  required
                  aria-label="Rule product"
                  value={ruleProdId}
                  onChange={(e) => setRuleProdId(e.target.value)}
                  className="rounded-lg border border-[#E5E7EB] bg-[#FFFFFF] px-3 py-2 text-sm"
                >
                  <option value="">Product...</option>
                  {products.map((p) => (
                    <option key={String(p.id)} value={String(p.id)}>{resolveProductName(p)}</option>
                  ))}
                </select>
                <select
                  required
                  aria-label="Rule location"
                  value={ruleLocId}
                  onChange={(e) => setRuleLocId(e.target.value)}
                  className="rounded-lg border border-[#E5E7EB] bg-[#FFFFFF] px-3 py-2 text-sm"
                >
                  <option value="">Location...</option>
                  {locations.filter((l) => l.type === "warehouse" || l.type === "storage").map((l) => (
                    <option key={String(l.id)} value={String(l.id)}>{String(l.name)}</option>
                  ))}
                </select>
                <input type="number" min="0" step="0.01" required aria-label="Min qty" placeholder="Min" value={ruleMin} onChange={(e) => setRuleMin(e.target.value)} className="rounded-lg border border-[#E5E7EB] px-3 py-2 text-sm" />
                <input type="number" min="0" step="0.01" required aria-label="Reorder threshold" placeholder="Reorder" value={ruleReorder} onChange={(e) => setRuleReorder(e.target.value)} className="rounded-lg border border-[#E5E7EB] px-3 py-2 text-sm" />
                <input type="number" min="0" step="0.01" required aria-label="Target qty" placeholder="Target" value={ruleTarget} onChange={(e) => setRuleTarget(e.target.value)} className="rounded-lg border border-[#E5E7EB] px-3 py-2 text-sm" />
                <InqilabButton type="submit" isLoading={submitting}>Save Rule</InqilabButton>
              </form>
            </InqilabCard>
          )}
          <InqilabCard>
            <h2 className="mb-3 text-sm font-semibold text-[#111827]">
              Low Stock Alerts ({lowStockAlerts.length})
            </h2>
            {lowStockAlerts.length === 0 ? (
              <EmptyState title="No low stock alerts" description="All monitored consumables are above reorder thresholds." />
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs">
                  <thead className="border-b border-[#E5E7EB] text-[#6B7280]">
                    <tr>
                      <th className="py-2 pr-3">Product</th>
                      <th className="py-2 pr-3">Location</th>
                      <th className="py-2 pr-3 text-right">On-Hand</th>
                      <th className="py-2 pr-3 text-right">Threshold</th>
                      <th className="py-2 pr-3 text-right">Suggested Reorder</th>
                      <th className="py-2">Alert</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[#E5E7EB]">
                    {lowStockAlerts.map((a) => (
                      <tr key={String(a.id)}>
                        <td className="py-2 pr-3 font-medium">{String((a.product as Record<string, unknown>)?.name ?? "—")}</td>
                        <td className="py-2 pr-3">{String((a.location as Record<string, unknown>)?.name ?? "—")}</td>
                        <td className="py-2 pr-3 text-right font-mono">{String(a.on_hand ?? 0)}</td>
                        <td className="py-2 pr-3 text-right font-mono">{String(a.reorder_qty ?? 0)}</td>
                        <td className="py-2 pr-3 text-right font-mono font-semibold text-[#B91C1C]">{String(a.suggested_reorder_qty ?? 0)}</td>
                        <td className="py-2"><InqilabStatusBadge status={a.is_low_stock ? "expired" : "pending"} /></td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </InqilabCard>
          <InqilabCard>
            <h2 className="mb-3 text-sm font-semibold text-[#111827]">
              All Reorder Rules ({reorderRules.length})
            </h2>
            {reorderRules.length === 0 ? (
              <EmptyState title="No reorder rules configured" description="Add a rule above to monitor minimum stock levels." />
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs">
                  <thead className="border-b border-[#E5E7EB] text-[#6B7280]">
                    <tr>
                      <th className="py-2 pr-3">Product</th>
                      <th className="py-2 pr-3">Location</th>
                      <th className="py-2 pr-3 text-right">Min / Reorder / Target</th>
                      <th className="py-2 pr-3">Active</th>
                      {canWriteInventory && <th className="py-2">Action</th>}
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[#E5E7EB]">
                    {reorderRules.map((r) => (
                      <tr key={String(r.id)}>
                        <td className="py-2 pr-3 font-medium">{String((r.product as Record<string, unknown>)?.name ?? "—")}</td>
                        <td className="py-2 pr-3">{String((r.location as Record<string, unknown>)?.name ?? "—")}</td>
                        <td className="py-2 pr-3 text-right font-mono">{String(r.min_qty)} / {String(r.reorder_qty)} / {String(r.target_qty)}</td>
                        <td className="py-2 pr-3">{r.active ? "Yes" : "No"}</td>
                        {canWriteInventory && (
                          <td className="py-2">
                            <InqilabButton variant="outline" size="sm" onClick={() => void handleToggleRule(Number(r.id), Boolean(r.active))}>
                              {r.active ? "Deactivate" : "Activate"}
                            </InqilabButton>
                          </td>
                        )}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </InqilabCard>
        </div>
      )}

      {activeTab === "adjustments" && (
        <div className="space-y-6">
          {canWriteInventory && (
            <InqilabCard>
              <h2 className="mb-3 text-sm font-semibold text-[#111827]">
                New Stock Adjustment Request
              </h2>
              <form onSubmit={handleCreateAdjustment} className="grid grid-cols-1 gap-3 sm:grid-cols-6">
                <select required aria-label="Adjustment product" value={adjProdId} onChange={(e) => setAdjProdId(e.target.value)} className="rounded-lg border border-[#E5E7EB] bg-[#FFFFFF] px-3 py-2 text-sm">
                  <option value="">Product...</option>
                  {products.map((p) => (
                    <option key={String(p.id)} value={String(p.id)}>{resolveProductName(p)}</option>
                  ))}
                </select>
                <select required aria-label="Adjustment location" value={adjLocId} onChange={(e) => setAdjLocId(e.target.value)} className="rounded-lg border border-[#E5E7EB] bg-[#FFFFFF] px-3 py-2 text-sm">
                  <option value="">Location...</option>
                  {locations.filter((l) => l.type === "warehouse" || l.type === "storage").map((l) => (
                    <option key={String(l.id)} value={String(l.id)}>{String(l.name)}</option>
                  ))}
                </select>
                <input type="number" step="0.01" required aria-label="Adjustment delta" placeholder="+/- Qty" value={adjQty} onChange={(e) => setAdjQty(e.target.value)} className="rounded-lg border border-[#E5E7EB] px-3 py-2 text-sm" />
                <select aria-label="Reason code" value={adjReason} onChange={(e) => setAdjReason(e.target.value as typeof adjReason)} className="rounded-lg border border-[#E5E7EB] bg-[#FFFFFF] px-3 py-2 text-sm">
                  <option value="count_variance">Count Variance</option>
                  <option value="damage">Damaged Stock</option>
                  <option value="loss">Lost / Shrinkage</option>
                  <option value="expiry">Expired Stock</option>
                  <option value="correction">Data Correction</option>
                  <option value="found">Found Stock</option>
                  <option value="other">Other</option>
                </select>
                <input type="text" placeholder="Notes (optional)" aria-label="Adjustment notes" value={adjNotes} onChange={(e) => setAdjNotes(e.target.value)} className="rounded-lg border border-[#E5E7EB] px-3 py-2 text-sm" />
                <InqilabButton type="submit" isLoading={submitting}>Submit Request</InqilabButton>
              </form>
            </InqilabCard>
          )}
          <InqilabCard>
            <h2 className="mb-3 text-sm font-semibold text-[#111827]">
              Adjustment Requests & Approval History ({adjustments.length})
            </h2>
            {adjustments.length === 0 ? (
              <EmptyState title="No adjustment requests" description="Submitted stock adjustments and their approval outcomes appear here." />
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs">
                  <thead className="border-b border-[#E5E7EB] text-[#6B7280]">
                    <tr>
                      <th className="py-2 pr-3">ID</th>
                      <th className="py-2 pr-3">Product / Location</th>
                      <th className="py-2 pr-3 text-right">Delta</th>
                      <th className="py-2 pr-3">Reason</th>
                      <th className="py-2 pr-3">State</th>
                      <th className="py-2 pr-3">Requested / Decided By</th>
                      {(canApproveAdjust || canWriteInventory) && <th className="py-2">Actions</th>}
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[#E5E7EB]">
                    {adjustments.map((r) => (
                      <tr key={String(r.id)}>
                        <td className="py-2 pr-3 font-mono">#{String(r.id)}</td>
                        <td className="py-2 pr-3">
                          {String((r.product as Record<string, unknown>)?.name ?? "—")} ·{" "}
                          {String((r.location as Record<string, unknown>)?.name ?? "—")}
                        </td>
                        <td className="py-2 pr-3 text-right font-mono font-semibold">{String(r.adjustment_qty)}</td>
                        <td className="py-2 pr-3">{String(r.reason_code)}</td>
                        <td className="py-2 pr-3"><InqilabStatusBadge status={String(r.state)} /></td>
                        <td className="py-2 pr-3">{String(r.requested_by)} {r.approved_by ? `→ ${String(r.approved_by)}` : ""}</td>
                        {(canApproveAdjust || canWriteInventory) && (
                          <td className="py-2 flex flex-wrap gap-1.5">
                            {String(r.state) === "pending" && canApproveAdjust && (
                              <>
                                <InqilabButton size="sm" onClick={() => void handleAdjustmentAction(Number(r.id), "approve")}>Approve</InqilabButton>
                                <InqilabButton variant="outline" size="sm" onClick={() => void handleAdjustmentAction(Number(r.id), "reject")}>Reject</InqilabButton>
                              </>
                            )}
                            {String(r.state) === "pending" && canWriteInventory && (
                              <InqilabButton variant="outline" size="sm" onClick={() => void handleAdjustmentAction(Number(r.id), "cancel")}>Cancel</InqilabButton>
                            )}
                          </td>
                        )}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </InqilabCard>
        </div>
      )}

      {activeTab === "audit" && canReadAudit && (
        <InqilabCard>
          <h2 className="mb-3 text-sm font-semibold text-[#111827]">
            Inventory Audit Log ({auditEvents.length})
          </h2>
          {auditEvents.length === 0 ? (
            <EmptyState title="No inventory audit events" description="Reorder rules, adjustments, and stock-control decisions are logged here." />
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead className="border-b border-[#E5E7EB] text-[#6B7280]">
                  <tr>
                    <th className="py-2 pr-3">Event</th>
                    <th className="py-2 pr-3">Entity</th>
                    <th className="py-2 pr-3">Actor</th>
                    <th className="py-2 pr-3">Detail</th>
                    <th className="py-2">Occurred At</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[#E5E7EB]">
                  {auditEvents.map((ev) => (
                    <tr key={String(ev.id)}>
                      <td className="py-2 pr-3 font-mono font-semibold text-[#B91C1C]">{String(ev.event_type)}</td>
                      <td className="py-2 pr-3">{String(ev.entity_type)} #{String(ev.entity_id)}</td>
                      <td className="py-2 pr-3">{String(ev.actor)}</td>
                      <td className="py-2 pr-3 text-[#6B7280]">{String(ev.detail ?? "—")}</td>
                      <td className="py-2">{ev.occurred_at ? String(ev.occurred_at).slice(0, 19) : ""}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </InqilabCard>
      )}
    </InqilabWorkspaceShell>
  );
}
