"use client";

import React, { useCallback, useEffect, useState } from "react";
import { useAuth } from "@/components/auth/AuthContext";
import {
  InqilabButton,
  InqilabCard,
  InqilabFeedbackBanner,
} from "@/components/inqilab/InqilabPrimitives";
import { InqilabWorkspaceShell } from "@/components/inqilab/InqilabWorkspaceShell";
import { EmptyState, ErrorState, LoadingState } from "@/components/ui/States";
import { bffApi } from "@/lib/bff-client";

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
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  const [products, setProducts] = useState<Array<Record<string, unknown>>>([]);
  const [uoms, setUoms] = useState<Array<Record<string, unknown>>>([]);
  const [locations, setLocations] = useState<Array<Record<string, unknown>>>([]);
  const [moves, setMoves] = useState<Array<Record<string, unknown>>>([]);

  const [prodName, setProdName] = useState("");
  const [prodCode, setProdCode] = useState("");
  const [prodUomId, setProdUomId] = useState("");
  const [prodPrice, setProdPrice] = useState("0");
  const [submitting, setSubmitting] = useState(false);

  const [shipKind, setShipKind] = useState<"in" | "out" | "internal">("in");
  const [shipFrom, setShipFrom] = useState("");
  const [shipTo, setShipTo] = useState("");
  const [shipProd, setShipProd] = useState("");
  const [shipQty, setShipQty] = useState("1");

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
    if (!shipFrom || !shipTo || !shipProd) return;
    setSubmitting(true);
    setError(null);
    setSuccess(null);
    try {
      await bffApi.inqilab.createShipment({
        kind: shipKind,
        from_location_id: Number(shipFrom),
        to_location_id: Number(shipTo),
        moves: [{ product_id: Number(shipProd), quantity: Number(shipQty) || 1 }],
      });
      setSuccess(`Stock shipment (${shipKind}) recorded.`);
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to create shipment");
    } finally {
      setSubmitting(false);
    }
  };

  const canCreateConsumable = hasPermission("product:consumable:create");
  const canWriteInventory = hasPermission("inventory:write");

  return (
    <InqilabWorkspaceShell
      title="Consumable Inventory"
      subtitle="Consumable products, stock locations, and receiving/issuing shipments"
    >
      <InqilabFeedbackBanner
        error={error}
        success={success}
        onClear={() => {
          setError(null);
          setSuccess(null);
        }}
      />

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
              <div className="flex gap-2">
                <input
                  type="number"
                  step="0.01"
                  min="0"
                  placeholder="Price"
                  aria-label="List price"
                  value={prodPrice}
                  onChange={(e) => setProdPrice(e.target.value)}
                  className="w-24 rounded-lg border border-[#E5E7EB] px-3 py-2 text-sm"
                />
                <InqilabButton type="submit" isLoading={submitting} className="flex-1">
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
                <option value="in">Receive (In)</option>
                <option value="out">Issue (Out)</option>
                <option value="internal">Internal Transfer</option>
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
              <div className="flex min-w-0 flex-wrap gap-2 sm:col-span-2">
                <select
                  required
                  aria-label="To location"
                  value={shipTo}
                  onChange={(e) => setShipTo(e.target.value)}
                  className="min-w-0 flex-1 rounded-lg border border-[#E5E7EB] bg-[#FFFFFF] px-3 py-2 text-sm"
                >
                  <option value="">To location...</option>
                  {locations.map((l) => (
                    <option key={String(l.id)} value={String(l.id)}>
                      {String(l.name)} ({String(l.type)})
                    </option>
                  ))}
                </select>
                <input
                  type="number"
                  min="1"
                  aria-label="Quantity"
                  value={shipQty}
                  onChange={(e) => setShipQty(e.target.value)}
                  className="w-20 rounded-lg border border-[#E5E7EB] px-3 py-2 text-sm"
                />
                <InqilabButton type="submit" isLoading={submitting}>
                  Save
                </InqilabButton>
              </div>
            </form>
          </InqilabCard>
          )}
        </div>
      )}

      {loading ? (
        <LoadingState label="Loading consumable inventory..." />
      ) : error && products.length === 0 ? (
        <ErrorState description={error} onRetry={() => void load()} />
      ) : (
        <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
          <InqilabCard>
            <h2 className="mb-3 text-sm font-semibold text-[#111827]">
              Consumable Products ({products.length})
            </h2>
            {products.length === 0 ? (
              <EmptyState title="No products" description="Add a consumable product to begin tracking stock." />
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-left text-sm">
                  <thead>
                    <tr className="border-b border-[#E5E7EB] text-xs uppercase text-[#6B7280]">
                      <th className="py-2 pr-3">ID</th>
                      <th className="py-2 pr-3">Code</th>
                      <th className="py-2 pr-3">Name</th>
                      <th className="py-2">Price</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[#E5E7EB]">
                    {products.map((p) => (
                      <tr key={String(p.id)}>
                        <td className="py-2 pr-3 text-xs text-[#6B7280]">{String(p.id)}</td>
                        <td className="py-2 pr-3 font-mono text-xs text-[#B91C1C]">
                          {p.code ? String(p.code) : "—"}
                        </td>
                        <td className="py-2 pr-3 font-medium">{resolveProductName(p)}</td>
                        <td className="py-2">{p.list_price ? String(p.list_price) : "0.00"}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </InqilabCard>

          <InqilabCard>
            <h2 className="mb-3 text-sm font-semibold text-[#111827]">
              Recent Stock Moves ({moves.length})
            </h2>
            {moves.length === 0 ? (
              <EmptyState title="No stock moves" description="Stock movements will appear after receiving or issuing items." />
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-left text-sm">
                  <thead>
                    <tr className="border-b border-[#E5E7EB] text-xs uppercase text-[#6B7280]">
                      <th className="py-2 pr-3">ID</th>
                      <th className="py-2 pr-3">Product</th>
                      <th className="py-2 pr-3">Qty</th>
                      <th className="py-2">State</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[#E5E7EB]">
                    {moves.map((m) => (
                      <tr key={String(m.id)}>
                        <td className="py-2 pr-3 text-xs text-[#6B7280]">{String(m.id)}</td>
                        <td className="py-2 pr-3 font-medium">
                          {typeof m.product === "object" && m.product
                            ? String((m.product as Record<string, unknown>).name)
                            : String(m.product ?? "—")}
                        </td>
                        <td className="py-2 pr-3">{String(m.quantity ?? "—")}</td>
                        <td className="py-2 text-xs capitalize text-[#6B7280]">
                          {String(m.state ?? "—")}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </InqilabCard>
        </div>
      )}
    </InqilabWorkspaceShell>
  );
}
