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
import { EmptyState, LoadingState } from "@/components/ui/States";
import { bffApi } from "@/lib/bff-client";

type StockTab = "locations" | "transfers" | "reorder" | "lots" | "adjustments" | "barcodes";

export default function InqilabStockOpsPage() {
  const { hasPermission } = useAuth();
  const canWrite = hasPermission("inventory:write");
  const canReqAdj = hasPermission("stock:adjust:request");
  const canApproveAdj = hasPermission("stock:adjust:approve");

  const [tab, setTab] = useState<StockTab>("locations");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  const [locations, setLocations] = useState<Array<Record<string, unknown>>>([]);
  const [products, setProducts] = useState<Array<Record<string, unknown>>>([]);
  const [rules, setRules] = useState<Array<Record<string, unknown>>>([]);
  const [alerts, setAlerts] = useState<Array<Record<string, unknown>>>([]);
  const [lots, setLots] = useState<Array<Record<string, unknown>>>([]);
  const [expiryAlerts, setExpiryAlerts] = useState<Array<Record<string, unknown>>>([]);
  const [adjustments, setAdjustments] = useState<Array<Record<string, unknown>>>([]);
  const [barcodes, setBarcodes] = useState<Array<Record<string, unknown>>>([]);

  const [locName, setLocName] = useState("");
  const [locType, setLocType] = useState<"warehouse" | "storage">("storage");
  const [trProd, setTrProd] = useState("");
  const [trQty, setTrQty] = useState("1");
  const [trFrom, setTrFrom] = useState("");
  const [trTo, setTrTo] = useState("");
  const [rProd, setRProd] = useState("");
  const [rLoc, setRLoc] = useState("");
  const [rMin, setRMin] = useState("5");
  const [rQty, setRQty] = useState("20");
  const [lotProd, setLotProd] = useState("");
  const [lotNum, setLotNum] = useState("");
  const [lotExp, setLotExp] = useState("");
  const [adjLoc, setAdjLoc] = useState("");
  const [adjProd, setAdjProd] = useState("");
  const [adjDelta, setAdjDelta] = useState("1");
  const [adjReason, setAdjReason] = useState("");
  const [bcProd, setBcProd] = useState("");
  const [bcFmt, setBcFmt] = useState<"code128" | "qr">("qr");
  const [scanInput, setScanInput] = useState("");
  const [scanResult, setScanResult] = useState<Record<string, unknown> | null>(null);

  const today = new Date().toISOString().slice(0, 10);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [l, p, rr, ra, lt, ea, ad, bc] = await Promise.all([
        bffApi.inqilabExpansion.listLocations(),
        bffApi.inqilab.listProducts(0, 100),
        bffApi.inqilabExpansion.listReorderRules(),
        bffApi.inqilabExpansion.listReorderAlerts(),
        bffApi.inqilabExpansion.listLots(),
        bffApi.inqilabExpansion.listExpiryAlerts(30),
        bffApi.inqilabExpansion.listAdjustments(),
        bffApi.inqilabExpansion.listBarcodes(),
      ]);
      setLocations(l.items);
      setProducts(p.items);
      setRules(rr.items);
      setAlerts(ra.items);
      setLots(lt.items);
      setExpiryAlerts(ea.items);
      setAdjustments(ad.items);
      setBarcodes(bc.items);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load stock operations");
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

  const prodLabel = (p: Record<string, unknown>) =>
    String(p.name || p.rec_name || p.code || `Product #${String(p.id)}`);

  const runAction = async (fn: () => Promise<unknown>, okMsg: string) => {
    setError(null);
    setSuccess(null);
    try {
      await fn();
      setSuccess(okMsg);
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Action failed");
    }
  };

  return (
    <InqilabWorkspaceShell
      title="Stock Operations, Lots & Barcodes"
      subtitle="Multi-warehouse locations, transfers, reorder/expiry alerts, adjustments, and opaque QR/barcode scanning"
    >
      <InqilabFeedbackBanner error={error} success={success} onClear={() => { setError(null); setSuccess(null); }} />

      <div className="flex flex-wrap gap-2">
        {(["locations", "transfers", "reorder", "lots", "adjustments", "barcodes"] as StockTab[]).map((t) => (
          <InqilabButton key={t} size="sm" variant={tab === t ? "primary" : "outline"} onClick={() => setTab(t)}>
            {t === "reorder" ? `Reorder Alerts (${alerts.length})` : t === "lots" ? `Batches & Expiry (${expiryAlerts.length})` : t.charAt(0).toUpperCase() + t.slice(1)}
          </InqilabButton>
        ))}
      </div>

      {loading ? <LoadingState label="Loading stock operations..." /> : tab === "locations" ? (
        <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
          {canWrite && (
            <InqilabCard>
              <h2 className="mb-3 text-sm font-semibold">Add Warehouse / Store Location</h2>
              <form
                onSubmit={(e) => {
                  e.preventDefault();
                  void runAction(() => bffApi.inqilabExpansion.createLocation({ name: locName, type: locType }), "Location created.").then(() => setLocName(""));
                }}
                className="flex flex-wrap gap-3"
              >
                <input required placeholder="Location Name" value={locName} onChange={(e) => setLocName(e.target.value)} className="flex-1 rounded-lg border px-3 py-2 text-sm" />
                <select value={locType} onChange={(e) => setLocType(e.target.value as "warehouse" | "storage")} className="rounded-lg border px-3 py-2 text-sm">
                  <option value="storage">Storage</option>
                  <option value="warehouse">Warehouse</option>
                </select>
                <InqilabButton type="submit">Add Location</InqilabButton>
              </form>
            </InqilabCard>
          )}
          <InqilabCard>
            <h2 className="mb-3 text-sm font-semibold">Locations ({locations.length})</h2>
            <table className="w-full text-left text-sm">
              <thead><tr className="border-b text-xs uppercase text-[#6B7280]"><th className="py-2">ID</th><th className="py-2">Name</th><th className="py-2">Type</th></tr></thead>
              <tbody className="divide-y">{locations.map((l) => (
                <tr key={String(l.id)}><td className="py-2 text-xs text-[#6B7280]">{String(l.id)}</td><td className="py-2 font-medium">{String(l.name)}</td><td className="py-2 capitalize text-xs">{String(l.type)}</td></tr>
              ))}</tbody>
            </table>
          </InqilabCard>
        </div>
      ) : tab === "transfers" ? (
        <InqilabCard>
          <h2 className="mb-3 text-sm font-semibold">Inter-Warehouse Stock Transfer</h2>
          {canWrite ? (
            <form
              onSubmit={(e) => {
                e.preventDefault();
                void runAction(() => bffApi.inqilabExpansion.transferStock({ product_id: Number(trProd), quantity: Number(trQty), from_location_id: Number(trFrom), to_location_id: Number(trTo), effective_date: today }), "Stock transfer completed.");
              }}
              className="flex flex-wrap gap-3"
            >
              <select required value={trProd} onChange={(e) => setTrProd(e.target.value)} className="rounded-lg border px-3 py-2 text-sm">
                <option value="">Product...</option>
                {products.map((p) => <option key={String(p.id)} value={String(p.id)}>{prodLabel(p)}</option>)}
              </select>
              <input required type="number" min="0.01" step="0.01" value={trQty} onChange={(e) => setTrQty(e.target.value)} className="w-24 rounded-lg border px-3 py-2 text-sm" />
              <select required value={trFrom} onChange={(e) => setTrFrom(e.target.value)} className="rounded-lg border px-3 py-2 text-sm">
                <option value="">From...</option>
                {locations.map((l) => <option key={String(l.id)} value={String(l.id)}>{String(l.name)}</option>)}
              </select>
              <select required value={trTo} onChange={(e) => setTrTo(e.target.value)} className="rounded-lg border px-3 py-2 text-sm">
                <option value="">To...</option>
                {locations.map((l) => <option key={String(l.id)} value={String(l.id)}>{String(l.name)}</option>)}
              </select>
              <InqilabButton type="submit">Execute Transfer</InqilabButton>
            </form>
          ) : <p className="text-sm text-[#6B7280]">Read-only access.</p>}
        </InqilabCard>
      ) : tab === "reorder" ? (
        <div className="space-y-4">
          {canWrite && (
            <InqilabCard>
              <h2 className="mb-3 text-sm font-semibold">Add Reorder Rule</h2>
              <form
                onSubmit={(e) => {
                  e.preventDefault();
                  void runAction(() => bffApi.inqilabExpansion.createReorderRule({ product_id: Number(rProd), location_id: Number(rLoc), min_quantity: Number(rMin), reorder_quantity: Number(rQty) }), "Reorder rule saved.");
                }}
                className="flex flex-wrap gap-3"
              >
                <select required value={rProd} onChange={(e) => setRProd(e.target.value)} className="rounded-lg border px-3 py-2 text-sm"><option value="">Product...</option>{products.map((p) => <option key={String(p.id)} value={String(p.id)}>{prodLabel(p)}</option>)}</select>
                <select required value={rLoc} onChange={(e) => setRLoc(e.target.value)} className="rounded-lg border px-3 py-2 text-sm"><option value="">Location...</option>{locations.map((l) => <option key={String(l.id)} value={String(l.id)}>{String(l.name)}</option>)}</select>
                <input type="number" min="0" value={rMin} onChange={(e) => setRMin(e.target.value)} placeholder="Min Qty" className="w-24 rounded-lg border px-3 py-2 text-sm" />
                <input type="number" min="1" value={rQty} onChange={(e) => setRQty(e.target.value)} placeholder="Reorder Qty" className="w-28 rounded-lg border px-3 py-2 text-sm" />
                <InqilabButton type="submit">Save Rule</InqilabButton>
              </form>
            </InqilabCard>
          )}
          <InqilabCard>
            <h2 className="mb-3 text-sm font-semibold">Active Reorder Alerts ({alerts.length}) · Rules ({rules.length})</h2>
            {alerts.length === 0 ? <EmptyState title="No low-stock alerts" description="All tracked items are above minimum thresholds." /> : (
              <table className="w-full text-left text-sm">
                <thead><tr className="border-b text-xs uppercase text-[#6B7280]"><th className="py-2">Product</th><th className="py-2">Location</th><th className="py-2">On Hand</th><th className="py-2">Min</th><th className="py-2">Suggested Order</th></tr></thead>
                <tbody className="divide-y">{alerts.map((a, i) => (
                  <tr key={i}><td className="py-2 font-medium">{String(a.product_name)}</td><td className="py-2">{String(a.location_name)}</td><td className="py-2 font-semibold text-[#B91C1C]">{String(a.on_hand)}</td><td className="py-2">{String(a.min_quantity)}</td><td className="py-2">{String(a.suggested_order_quantity)}</td></tr>
                ))}</tbody>
              </table>
            )}
          </InqilabCard>
        </div>
      ) : tab === "lots" ? (
        <div className="space-y-4">
          {canWrite && (
            <InqilabCard>
              <h2 className="mb-3 text-sm font-semibold">Register Batch / Lot & Expiry</h2>
              <form
                onSubmit={(e) => {
                  e.preventDefault();
                  void runAction(() => bffApi.inqilabExpansion.createLot({ product_id: Number(lotProd), lot_number: lotNum, expiry_date: lotExp || null }), "Lot registered.");
                }}
                className="flex flex-wrap gap-3"
              >
                <select required value={lotProd} onChange={(e) => setLotProd(e.target.value)} className="rounded-lg border px-3 py-2 text-sm"><option value="">Product...</option>{products.map((p) => <option key={String(p.id)} value={String(p.id)}>{prodLabel(p)}</option>)}</select>
                <input required placeholder="Lot / Batch #" value={lotNum} onChange={(e) => setLotNum(e.target.value)} className="rounded-lg border px-3 py-2 text-sm" />
                <input type="date" aria-label="Expiry Date" value={lotExp} onChange={(e) => setLotExp(e.target.value)} className="rounded-lg border px-3 py-2 text-sm" />
                <InqilabButton type="submit">Register Lot</InqilabButton>
              </form>
            </InqilabCard>
          )}
          <InqilabCard>
            <h2 className="mb-3 text-sm font-semibold">Tracked Lots ({lots.length}) · Expiring/Expired ({expiryAlerts.length})</h2>
            {lots.length === 0 ? <EmptyState title="No lots registered" description="Register batches to track expiry dates." /> : (
              <table className="w-full text-left text-sm">
                <thead><tr className="border-b text-xs uppercase text-[#6B7280]"><th className="py-2">Lot #</th><th className="py-2">Product</th><th className="py-2">Expiry</th><th className="py-2">Status</th></tr></thead>
                <tbody className="divide-y">{lots.map((l) => (
                  <tr key={String(l.id)}><td className="py-2 font-mono text-xs">{String(l.lot_number)}</td><td className="py-2 font-medium">{String(l.product_name)}</td><td className="py-2 text-xs">{String(l.expiry_date || "—")}</td><td className="py-2"><InqilabStatusBadge status={String(l.expiry_status)} /></td></tr>
                ))}</tbody>
              </table>
            )}
          </InqilabCard>
        </div>
      ) : tab === "adjustments" ? (
        <div className="space-y-4">
          {canReqAdj && (
            <InqilabCard>
              <h2 className="mb-3 text-sm font-semibold">Request Stock Adjustment</h2>
              <form
                onSubmit={(e) => {
                  e.preventDefault();
                  void runAction(() => bffApi.inqilabExpansion.createAdjustment({ location_id: Number(adjLoc), adjustment_date: today, reason: adjReason, lines: [{ product_id: Number(adjProd), quantity_delta: Number(adjDelta) }] }), "Adjustment created.");
                }}
                className="flex flex-wrap gap-3"
              >
                <select required value={adjLoc} onChange={(e) => setAdjLoc(e.target.value)} className="rounded-lg border px-3 py-2 text-sm"><option value="">Location...</option>{locations.map((l) => <option key={String(l.id)} value={String(l.id)}>{String(l.name)}</option>)}</select>
                <select required value={adjProd} onChange={(e) => setAdjProd(e.target.value)} className="rounded-lg border px-3 py-2 text-sm"><option value="">Product...</option>{products.map((p) => <option key={String(p.id)} value={String(p.id)}>{prodLabel(p)}</option>)}</select>
                <input required type="number" step="0.01" value={adjDelta} onChange={(e) => setAdjDelta(e.target.value)} placeholder="+/- Qty" className="w-24 rounded-lg border px-3 py-2 text-sm" />
                <input required placeholder="Reason" value={adjReason} onChange={(e) => setAdjReason(e.target.value)} className="rounded-lg border px-3 py-2 text-sm" />
                <InqilabButton type="submit">Create Adjustment</InqilabButton>
              </form>
            </InqilabCard>
          )}
          <InqilabCard>
            <h2 className="mb-3 text-sm font-semibold">Stock Adjustments ({adjustments.length})</h2>
            {adjustments.length === 0 ? <EmptyState title="No adjustments" description="Create an adjustment request when physical counts differ." /> : (
              <div className="space-y-2">{adjustments.map((a) => (
                <div key={String(a.id)} className="flex flex-wrap items-center justify-between gap-2 rounded-lg border p-3">
                  <div>
                    <span className="font-mono text-xs font-semibold text-[#B91C1C]">{String(a.reference)}</span>{" "}
                    <InqilabStatusBadge status={String(a.state)} />
                    <p className="text-xs text-[#6B7280]">{String(a.location_name)} · {String(a.reason)}</p>
                  </div>
                  <div className="flex gap-2">
                    {canReqAdj && a.state === "draft" && <InqilabButton size="sm" onClick={() => void runAction(() => bffApi.inqilabExpansion.transitionAdjustment(Number(a.id), "submit"), "Submitted.")}>Submit</InqilabButton>}
                    {canApproveAdj && a.state === "submitted" && <InqilabButton size="sm" onClick={() => void runAction(() => bffApi.inqilabExpansion.transitionAdjustment(Number(a.id), "approve"), "Approved.")}>Approve</InqilabButton>}
                    {canApproveAdj && a.state === "approved" && <InqilabButton size="sm" onClick={() => void runAction(() => bffApi.inqilabExpansion.transitionAdjustment(Number(a.id), "apply"), "Applied to stock.")}>Apply</InqilabButton>}
                  </div>
                </div>
              ))}</div>
            )}
          </InqilabCard>
        </div>
      ) : (
        <div className="space-y-4">
          <InqilabCard>
            <h2 className="mb-3 text-sm font-semibold">Scan Barcode / Asset QR Token</h2>
            <form
              onSubmit={(e) => {
                e.preventDefault();
                setError(null);
                bffApi.inqilabExpansion.scanCode(scanInput.trim()).then(setScanResult).catch((err) => setError(err instanceof Error ? err.message : "Code not found"));
              }}
              className="flex flex-wrap gap-3"
            >
              <input required placeholder="Enter or scan opaque code (BC-... / QR-...)" value={scanInput} onChange={(e) => setScanInput(e.target.value)} className="flex-1 rounded-lg border px-3 py-2 font-mono text-sm" />
              <InqilabButton type="submit">Lookup</InqilabButton>
            </form>
            {scanResult && <pre className="mt-3 overflow-x-auto rounded bg-[#F9FAFB] p-3 text-xs">{JSON.stringify(scanResult, null, 2)}</pre>}
          </InqilabCard>
          {canWrite && (
            <InqilabCard>
              <h2 className="mb-3 text-sm font-semibold">Generate Product Barcode / QR</h2>
              <form
                onSubmit={(e) => {
                  e.preventDefault();
                  void runAction(() => bffApi.inqilabExpansion.createBarcode({ product_id: Number(bcProd), code_format: bcFmt }), "Opaque code generated.");
                }}
                className="flex flex-wrap gap-3"
              >
                <select required value={bcProd} onChange={(e) => setBcProd(e.target.value)} className="rounded-lg border px-3 py-2 text-sm"><option value="">Product...</option>{products.map((p) => <option key={String(p.id)} value={String(p.id)}>{prodLabel(p)}</option>)}</select>
                <select value={bcFmt} onChange={(e) => setBcFmt(e.target.value as "code128" | "qr")} className="rounded-lg border px-3 py-2 text-sm"><option value="qr">QR Code</option><option value="code128">Code 128 Barcode</option></select>
                <InqilabButton type="submit">Generate</InqilabButton>
              </form>
            </InqilabCard>
          )}
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {barcodes.map((b) => (
              <InqilabCard key={String(b.id)} className="text-center">
                <p className="text-sm font-semibold">{String(b.product_name)}</p>
                <p className="font-mono text-xs text-[#6B7280]">{String(b.code)}</p>
                <div className="mt-2 flex justify-center">
                  {/* eslint-disable-next-line @next/next/no-img-element */}
                  <img
                    src={String(b.image_data_uri)}
                    alt={`${String(b.code_format).toUpperCase()} ${String(b.code)}`}
                    className="max-h-36 max-w-full"
                  />
                </div>
              </InqilabCard>
            ))}
          </div>
        </div>
      )}
    </InqilabWorkspaceShell>
  );
}
