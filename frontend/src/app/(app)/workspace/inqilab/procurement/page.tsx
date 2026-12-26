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

type Tab = "suppliers" | "requisitions" | "orders" | "grns" | "returns";

export default function InqilabProcurementPage() {
  const { hasPermission } = useAuth();
  const canWrite = hasPermission("procurement:write");
  const canApprove = hasPermission("procurement:approve");

  const [tab, setTab] = useState<Tab>("suppliers");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  const [suppliers, setSuppliers] = useState<Array<Record<string, unknown>>>([]);
  const [requisitions, setRequisitions] = useState<Array<Record<string, unknown>>>([]);
  const [orders, setOrders] = useState<Array<Record<string, unknown>>>([]);
  const [grns, setGrns] = useState<Array<Record<string, unknown>>>([]);
  const [returns, setReturns] = useState<Array<Record<string, unknown>>>([]);
  const [products, setProducts] = useState<Array<Record<string, unknown>>>([]);
  const [locations, setLocations] = useState<Array<Record<string, unknown>>>([]);

  const [supCode, setSupCode] = useState("");
  const [supName, setSupName] = useState("");
  const [supEmail, setSupEmail] = useState("");
  const [supPhone, setSupPhone] = useState("");

  const [prDept, setPrDept] = useState("");
  const [prProd, setPrProd] = useState("");
  const [prQty, setPrQty] = useState("1");

  const [poSup, setPoSup] = useState("");
  const [poProd, setPoProd] = useState("");
  const [poQty, setPoQty] = useState("1");
  const [poPrice, setPoPrice] = useState("0");

  const [grnPo, setGrnPo] = useState("");
  const [grnLoc, setGrnLoc] = useState("");
  const [grnProd, setGrnProd] = useState("");
  const [grnQty, setGrnQty] = useState("1");
  const [grnLot, setGrnLot] = useState("");
  const [grnExpiry, setGrnExpiry] = useState("");

  const [retSup, setRetSup] = useState("");
  const [retLoc, setRetLoc] = useState("");
  const [retProd, setRetProd] = useState("");
  const [retQty, setRetQty] = useState("1");
  const [retReason, setRetReason] = useState("");

  const today = new Date().toISOString().slice(0, 10);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [s, pr, po, g, rt, p, l] = await Promise.all([
        bffApi.inqilabExpansion.listSuppliers(),
        bffApi.inqilabExpansion.listRequisitions(),
        bffApi.inqilabExpansion.listPOs(),
        bffApi.inqilabExpansion.listGRNs(),
        bffApi.inqilabExpansion.listReturns(),
        bffApi.inqilab.listProducts(0, 100),
        bffApi.inqilabExpansion.listLocations(),
      ]);
      setSuppliers(s.items);
      setRequisitions(pr.items);
      setOrders(po.items);
      setGrns(g.items);
      setReturns(rt.items);
      setProducts(p.items);
      setLocations(l.items);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load procurement data");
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
      title="Procurement & Supplier Management"
      subtitle="Vendors, requisitions, purchase orders, GRNs, returns, and approval workflows (operational only — no GL/accounting)"
    >
      <InqilabFeedbackBanner error={error} success={success} onClear={() => { setError(null); setSuccess(null); }} />

      <div className="flex flex-wrap gap-2">
        {(["suppliers", "requisitions", "orders", "grns", "returns"] as Tab[]).map((t) => (
          <InqilabButton
            key={t}
            size="sm"
            variant={tab === t ? "primary" : "outline"}
            onClick={() => setTab(t)}
          >
            {t === "grns" ? "GRNs" : t.charAt(0).toUpperCase() + t.slice(1)}
          </InqilabButton>
        ))}
      </div>

      {loading ? (
        <LoadingState label="Loading procurement records..." />
      ) : tab === "suppliers" ? (
        <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
          {canWrite && (
            <InqilabCard>
              <h2 className="mb-3 text-sm font-semibold">Add Supplier / Vendor</h2>
              <form
                onSubmit={(e) => {
                  e.preventDefault();
                  void runAction(
                    () => bffApi.inqilabExpansion.createSupplier({ code: supCode, name: supName, email: supEmail || null, phone: supPhone || null }),
                    "Supplier created."
                  ).then(() => { setSupCode(""); setSupName(""); setSupEmail(""); setSupPhone(""); });
                }}
                className="grid grid-cols-1 gap-3 sm:grid-cols-2"
              >
                <input required placeholder="Vendor Code" value={supCode} onChange={(e) => setSupCode(e.target.value)} className="rounded-lg border border-[#E5E7EB] px-3 py-2 text-sm" />
                <input required placeholder="Vendor Name" value={supName} onChange={(e) => setSupName(e.target.value)} className="rounded-lg border border-[#E5E7EB] px-3 py-2 text-sm" />
                <input placeholder="Email" value={supEmail} onChange={(e) => setSupEmail(e.target.value)} className="rounded-lg border border-[#E5E7EB] px-3 py-2 text-sm" />
                <input placeholder="Phone" value={supPhone} onChange={(e) => setSupPhone(e.target.value)} className="rounded-lg border border-[#E5E7EB] px-3 py-2 text-sm" />
                <InqilabButton type="submit" className="sm:col-span-2">Create Supplier</InqilabButton>
              </form>
            </InqilabCard>
          )}
          <InqilabCard>
            <h2 className="mb-3 text-sm font-semibold">Suppliers ({suppliers.length})</h2>
            {suppliers.length === 0 ? <EmptyState title="No suppliers" description="Add a vendor to begin procurement." /> : (
              <table className="w-full text-left text-sm">
                <thead><tr className="border-b text-xs uppercase text-[#6B7280]"><th className="py-2">Code</th><th className="py-2">Name</th><th className="py-2">Contact</th></tr></thead>
                <tbody className="divide-y">{suppliers.map((s) => (
                  <tr key={String(s.id)}><td className="py-2 font-mono text-xs">{String(s.code)}</td><td className="py-2 font-medium">{String(s.name)}</td><td className="py-2 text-xs text-[#6B7280]">{String(s.phone || s.email || "—")}</td></tr>
                ))}</tbody>
              </table>
            )}
          </InqilabCard>
        </div>
      ) : tab === "requisitions" ? (
        <div className="space-y-4">
          {canWrite && (
            <InqilabCard>
              <h2 className="mb-3 text-sm font-semibold">New Purchase Requisition</h2>
              <form
                onSubmit={(e) => {
                  e.preventDefault();
                  void runAction(
                    () => bffApi.inqilabExpansion.createRequisition({ request_date: today, department: prDept || null, lines: [{ product_id: Number(prProd), quantity: Number(prQty) }] }),
                    "Requisition created."
                  );
                }}
                className="flex flex-wrap gap-3"
              >
                <input placeholder="Department" value={prDept} onChange={(e) => setPrDept(e.target.value)} className="rounded-lg border px-3 py-2 text-sm" />
                <select required value={prProd} onChange={(e) => setPrProd(e.target.value)} className="rounded-lg border px-3 py-2 text-sm">
                  <option value="">Select product...</option>
                  {products.map((p) => <option key={String(p.id)} value={String(p.id)}>{prodLabel(p)}</option>)}
                </select>
                <input required type="number" min="0.01" step="0.01" value={prQty} onChange={(e) => setPrQty(e.target.value)} className="w-24 rounded-lg border px-3 py-2 text-sm" />
                <InqilabButton type="submit">Create PR</InqilabButton>
              </form>
            </InqilabCard>
          )}
          <InqilabCard>
            <h2 className="mb-3 text-sm font-semibold">Purchase Requisitions ({requisitions.length})</h2>
            {requisitions.length === 0 ? <EmptyState title="No requisitions" description="Create a PR to start the approval workflow." /> : (
              <div className="space-y-2">{requisitions.map((r) => (
                <div key={String(r.id)} className="flex flex-wrap items-center justify-between gap-2 rounded-lg border p-3">
                  <div>
                    <span className="font-mono text-xs font-semibold text-[#B91C1C]">{String(r.reference)}</span>{" "}
                    <InqilabStatusBadge status={String(r.state)} />
                    <p className="text-xs text-[#6B7280]">{String(r.department || "General")} · {String(r.request_date)}</p>
                  </div>
                  <div className="flex gap-2">
                    {canWrite && r.state === "draft" && <InqilabButton size="sm" onClick={() => void runAction(() => bffApi.inqilabExpansion.transitionRequisition(Number(r.id), "submit"), "PR submitted.")}>Submit</InqilabButton>}
                    {canApprove && r.state === "submitted" && <>
                      <InqilabButton size="sm" onClick={() => void runAction(() => bffApi.inqilabExpansion.transitionRequisition(Number(r.id), "approve"), "PR approved.")}>Approve</InqilabButton>
                      <InqilabButton size="sm" variant="outline" onClick={() => void runAction(() => bffApi.inqilabExpansion.transitionRequisition(Number(r.id), "reject", "Rejected via UI"), "PR rejected.")}>Reject</InqilabButton>
                    </>}
                  </div>
                </div>
              ))}</div>
            )}
          </InqilabCard>
        </div>
      ) : tab === "orders" ? (
        <div className="space-y-4">
          {canWrite && (
            <InqilabCard>
              <h2 className="mb-3 text-sm font-semibold">New Purchase Order</h2>
              <form
                onSubmit={(e) => {
                  e.preventDefault();
                  void runAction(
                    () => bffApi.inqilabExpansion.createPO({ supplier_id: Number(poSup), order_date: today, lines: [{ product_id: Number(poProd), quantity: Number(poQty), unit_price: poPrice }] }),
                    "Purchase order created."
                  );
                }}
                className="flex flex-wrap gap-3"
              >
                <select required value={poSup} onChange={(e) => setPoSup(e.target.value)} className="rounded-lg border px-3 py-2 text-sm">
                  <option value="">Supplier...</option>
                  {suppliers.map((s) => <option key={String(s.id)} value={String(s.id)}>{String(s.name)}</option>)}
                </select>
                <select required value={poProd} onChange={(e) => setPoProd(e.target.value)} className="rounded-lg border px-3 py-2 text-sm">
                  <option value="">Product...</option>
                  {products.map((p) => <option key={String(p.id)} value={String(p.id)}>{prodLabel(p)}</option>)}
                </select>
                <input required type="number" min="0.01" step="0.01" value={poQty} onChange={(e) => setPoQty(e.target.value)} placeholder="Qty" className="w-24 rounded-lg border px-3 py-2 text-sm" />
                <input required type="number" min="0" step="0.01" value={poPrice} onChange={(e) => setPoPrice(e.target.value)} placeholder="Unit Price" className="w-28 rounded-lg border px-3 py-2 text-sm" />
                <InqilabButton type="submit">Create PO</InqilabButton>
              </form>
            </InqilabCard>
          )}
          <InqilabCard>
            <h2 className="mb-3 text-sm font-semibold">Purchase Orders ({orders.length})</h2>
            {orders.length === 0 ? <EmptyState title="No purchase orders" description="Create a PO from a supplier." /> : (
              <div className="space-y-2">{orders.map((o) => (
                <div key={String(o.id)} className="flex flex-wrap items-center justify-between gap-2 rounded-lg border p-3">
                  <div>
                    <span className="font-mono text-xs font-semibold text-[#B91C1C]">{String(o.reference)}</span>{" "}
                    <InqilabStatusBadge status={String(o.state)} />
                    <p className="text-xs text-[#6B7280]">{String(o.supplier_name)} · Total: {String(o.total_amount)} · {String(o.order_date)}</p>
                  </div>
                  <div className="flex gap-2">
                    {canWrite && o.state === "draft" && <InqilabButton size="sm" onClick={() => void runAction(() => bffApi.inqilabExpansion.transitionPO(Number(o.id), "submit"), "PO submitted.")}>Submit</InqilabButton>}
                    {canApprove && o.state === "submitted" && <>
                      <InqilabButton size="sm" onClick={() => void runAction(() => bffApi.inqilabExpansion.transitionPO(Number(o.id), "approve"), "PO approved.")}>Approve</InqilabButton>
                      <InqilabButton size="sm" variant="outline" onClick={() => void runAction(() => bffApi.inqilabExpansion.transitionPO(Number(o.id), "reject", "Rejected via UI"), "PO rejected.")}>Reject</InqilabButton>
                    </>}
                  </div>
                </div>
              ))}</div>
            )}
          </InqilabCard>
        </div>
      ) : tab === "grns" ? (
        <div className="space-y-4">
          {canWrite && (
            <InqilabCard>
              <h2 className="mb-3 text-sm font-semibold">Create Goods Received Note (GRN)</h2>
              <form
                onSubmit={(e) => {
                  e.preventDefault();
                  void runAction(
                    () => bffApi.inqilabExpansion.createGRN({
                      purchase_order_id: Number(grnPo),
                      destination_location_id: Number(grnLoc),
                      receipt_date: today,
                      lines: [{ product_id: Number(grnProd), quantity: Number(grnQty), lot_number: grnLot || null, expiry_date: grnExpiry || null }],
                    }),
                    "GRN created."
                  );
                }}
                className="flex flex-wrap gap-3"
              >
                <select required value={grnPo} onChange={(e) => setGrnPo(e.target.value)} className="rounded-lg border px-3 py-2 text-sm">
                  <option value="">Approved PO...</option>
                  {orders.filter((o) => o.state === "approved" || o.state === "partially_received").map((o) => <option key={String(o.id)} value={String(o.id)}>{String(o.reference)}</option>)}
                </select>
                <select required value={grnLoc} onChange={(e) => setGrnLoc(e.target.value)} className="rounded-lg border px-3 py-2 text-sm">
                  <option value="">Destination...</option>
                  {locations.map((l) => <option key={String(l.id)} value={String(l.id)}>{String(l.name)}</option>)}
                </select>
                <select required value={grnProd} onChange={(e) => setGrnProd(e.target.value)} className="rounded-lg border px-3 py-2 text-sm">
                  <option value="">Product...</option>
                  {products.map((p) => <option key={String(p.id)} value={String(p.id)}>{prodLabel(p)}</option>)}
                </select>
                <input required type="number" min="0.01" step="0.01" value={grnQty} onChange={(e) => setGrnQty(e.target.value)} className="w-20 rounded-lg border px-3 py-2 text-sm" />
                <input placeholder="Lot/Batch (optional)" value={grnLot} onChange={(e) => setGrnLot(e.target.value)} className="w-36 rounded-lg border px-3 py-2 text-sm" />
                <input type="date" aria-label="Expiry date" value={grnExpiry} onChange={(e) => setGrnExpiry(e.target.value)} className="rounded-lg border px-3 py-2 text-sm" />
                <InqilabButton type="submit">Create GRN</InqilabButton>
              </form>
            </InqilabCard>
          )}
          <InqilabCard>
            <h2 className="mb-3 text-sm font-semibold">GRNs ({grns.length})</h2>
            {grns.length === 0 ? <EmptyState title="No GRNs" description="Receive goods against an approved purchase order." /> : (
              <div className="space-y-2">{grns.map((g) => (
                <div key={String(g.id)} className="flex flex-wrap items-center justify-between gap-2 rounded-lg border p-3">
                  <div>
                    <span className="font-mono text-xs font-semibold text-[#B91C1C]">{String(g.reference)}</span>{" "}
                    <InqilabStatusBadge status={String(g.state)} />
                    <p className="text-xs text-[#6B7280]">PO: {String(g.purchase_order_ref)} → {String(g.destination_location_name)} · {String(g.receipt_date)}</p>
                  </div>
                  {canWrite && g.state === "draft" && (
                    <InqilabButton size="sm" onClick={() => void runAction(() => bffApi.inqilabExpansion.receiveGRN(Number(g.id)), "GRN received & stock updated.")}>
                      Receive Stock
                    </InqilabButton>
                  )}
                </div>
              ))}</div>
            )}
          </InqilabCard>
        </div>
      ) : (
        <div className="space-y-4">
          {canWrite && (
            <InqilabCard>
              <h2 className="mb-3 text-sm font-semibold">New Purchase Return</h2>
              <form
                onSubmit={(e) => {
                  e.preventDefault();
                  void runAction(
                    () => bffApi.inqilabExpansion.createReturn({
                      supplier_id: Number(retSup),
                      source_location_id: Number(retLoc),
                      return_date: today,
                      reason: retReason,
                      lines: [{ product_id: Number(retProd), quantity: Number(retQty) }],
                    }),
                    "Purchase return created."
                  );
                }}
                className="flex flex-wrap gap-3"
              >
                <select required value={retSup} onChange={(e) => setRetSup(e.target.value)} className="rounded-lg border px-3 py-2 text-sm">
                  <option value="">Supplier...</option>
                  {suppliers.map((s) => <option key={String(s.id)} value={String(s.id)}>{String(s.name)}</option>)}
                </select>
                <select required value={retLoc} onChange={(e) => setRetLoc(e.target.value)} className="rounded-lg border px-3 py-2 text-sm">
                  <option value="">Source location...</option>
                  {locations.map((l) => <option key={String(l.id)} value={String(l.id)}>{String(l.name)}</option>)}
                </select>
                <select required value={retProd} onChange={(e) => setRetProd(e.target.value)} className="rounded-lg border px-3 py-2 text-sm">
                  <option value="">Product...</option>
                  {products.map((p) => <option key={String(p.id)} value={String(p.id)}>{prodLabel(p)}</option>)}
                </select>
                <input required type="number" min="0.01" step="0.01" value={retQty} onChange={(e) => setRetQty(e.target.value)} className="w-20 rounded-lg border px-3 py-2 text-sm" />
                <input required placeholder="Return reason" value={retReason} onChange={(e) => setRetReason(e.target.value)} className="rounded-lg border px-3 py-2 text-sm" />
                <InqilabButton type="submit">Create Return</InqilabButton>
              </form>
            </InqilabCard>
          )}
          <InqilabCard>
            <h2 className="mb-3 text-sm font-semibold">Purchase Returns ({returns.length})</h2>
            {returns.length === 0 ? <EmptyState title="No returns" description="Record returns for damaged or rejected vendor deliveries." /> : (
              <div className="space-y-2">{returns.map((rt) => (
                <div key={String(rt.id)} className="flex flex-wrap items-center justify-between gap-2 rounded-lg border p-3">
                  <div>
                    <span className="font-mono text-xs font-semibold text-[#B91C1C]">{String(rt.reference)}</span>{" "}
                    <InqilabStatusBadge status={String(rt.state)} />
                    <p className="text-xs text-[#6B7280]">{String(rt.supplier_name)} · {String(rt.reason)}</p>
                  </div>
                  <div className="flex gap-2">
                    {canWrite && rt.state === "draft" && <InqilabButton size="sm" onClick={() => void runAction(() => bffApi.inqilabExpansion.transitionReturn(Number(rt.id), "submit"), "Return submitted.")}>Submit</InqilabButton>}
                    {canApprove && rt.state === "submitted" && <InqilabButton size="sm" onClick={() => void runAction(() => bffApi.inqilabExpansion.transitionReturn(Number(rt.id), "approve"), "Return approved.")}>Approve</InqilabButton>}
                    {canWrite && rt.state === "approved" && <InqilabButton size="sm" onClick={() => void runAction(() => bffApi.inqilabExpansion.transitionReturn(Number(rt.id), "complete"), "Return completed.")}>Complete Return</InqilabButton>}
                  </div>
                </div>
              ))}</div>
            )}
          </InqilabCard>
        </div>
      )}
    </InqilabWorkspaceShell>
  );
}
