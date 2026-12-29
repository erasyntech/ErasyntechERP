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
import { bffFetch } from "@/lib/bff-client";

type WarehouseTab = "transfers" | "batches" | "expiry" | "barcode";

export default function InqilabWarehousePage() {
  const { hasPermission } = useAuth();
  const canWrite = hasPermission("inventory:write");
  const canApprove = hasPermission("inventory:transfer:approve");

  const [tab, setTab] = useState<WarehouseTab>("transfers");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  const [transfers, setTransfers] = useState<Array<Record<string, unknown>>>([]);
  const [batches, setBatches] = useState<Array<Record<string, unknown>>>([]);
  const [alerts, setAlerts] = useState<Array<Record<string, unknown>>>([]);
  const [barcodeQuery, setBarcodeQuery] = useState("");
  const [barcodeResult, setBarcodeResult] = useState<Record<string, unknown> | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [trRes, bRes, aRes] = await Promise.all([
        bffFetch<{ items: Array<Record<string, unknown>> }>("/api/v1/inventory/transfers"),
        bffFetch<{ items: Array<Record<string, unknown>> }>("/api/v1/inventory/batches"),
        bffFetch<{ items: Array<Record<string, unknown>> }>("/api/v1/inventory/batches/expiry-alerts"),
      ]);
      setTransfers(trRes.items ?? []);
      setBatches(bRes.items ?? []);
      setAlerts(aRes.items ?? []);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load warehouse data");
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

  const doTransferAction = async (id: number, action: string) => {
    setError(null);
    setSuccess(null);
    try {
      await bffFetch(`/api/v1/inventory/transfers/${id}/${action}`, { method: "POST" });
      setSuccess(`Transfer #${id} ${action} succeeded.`);
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : `Failed to ${action} transfer`);
    }
  };

  const handleBarcodeLookup = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!barcodeQuery.trim()) return;
    setError(null);
    setBarcodeResult(null);
    try {
      const res = await bffFetch<Record<string, unknown>>(
        `/api/v1/inventory/barcode/${encodeURIComponent(barcodeQuery.trim())}`
      );
      setBarcodeResult(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Barcode not found");
    }
  };

  const tabs: Array<{ key: WarehouseTab; label: string }> = [
    { key: "transfers", label: `Transfers (${transfers.length})` },
    { key: "batches", label: `Batch & Lot Register (${batches.length})` },
    { key: "expiry", label: `Expiry Monitoring (${alerts.length})` },
    { key: "barcode", label: "Barcode Lookup" },
  ];

  return (
    <InqilabWorkspaceShell
      title="Warehouse & Stock Control"
      subtitle="Inter-warehouse transfers, batch/lot tracking, expiry alerts, and barcode lookup"
    >
      <InqilabFeedbackBanner
        error={error}
        success={success}
        onClear={() => {
          setError(null);
          setSuccess(null);
        }}
      />

      <div role="tablist" aria-label="Warehouse sections" className="flex flex-wrap gap-2 border-b border-[#E5E7EB] pb-2">
        {tabs.map((t) => (
          <button
            key={t.key}
            role="tab"
            type="button"
            aria-selected={tab === t.key}
            onClick={() => setTab(t.key)}
            className={`rounded-lg px-3 py-1.5 text-xs font-semibold cursor-pointer ${
              tab === t.key
                ? "bg-[#B91C1C] text-[#FFFFFF]"
                : "border border-[#E5E7EB] bg-[#FFFFFF] text-[#111827] hover:bg-[#FEF2F2] hover:text-[#B91C1C]"
            }`}
          >
            {t.label}
          </button>
        ))}
      </div>

      {loading ? (
        <LoadingState label="Loading warehouse data..." />
      ) : error && transfers.length === 0 && batches.length === 0 ? (
        <ErrorState description={error} onRetry={() => void load()} />
      ) : tab === "transfers" ? (
        <InqilabCard>
          <h2 className="mb-3 text-sm font-semibold text-[#111827]">Inter-Warehouse Transfers</h2>
          {transfers.length === 0 ? (
            <EmptyState title="No transfers" description="Create an inter-warehouse stock transfer to track movement." />
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead className="border-b border-[#E5E7EB] text-[#6B7280]">
                  <tr>
                    <th className="py-2 pr-3">Number</th>
                    <th className="py-2 pr-3">From → To</th>
                    <th className="py-2 pr-3">State</th>
                    {(canWrite || canApprove) && <th className="py-2">Actions</th>}
                  </tr>
                </thead>
                <tbody className="divide-y divide-[#E5E7EB]">
                  {transfers.map((tr) => (
                    <tr key={String(tr.id)}>
                      <td className="py-2 pr-3 font-mono font-semibold text-[#B91C1C]">{String(tr.transfer_number)}</td>
                      <td className="py-2 pr-3">
                        {String((tr.from_warehouse as Record<string, unknown>)?.name ?? "—")} →{" "}
                        {String((tr.to_warehouse as Record<string, unknown>)?.name ?? "—")}
                      </td>
                      <td className="py-2 pr-3"><InqilabStatusBadge status={String(tr.state)} /></td>
                      {(canWrite || canApprove) && (
                        <td className="py-2 flex flex-wrap gap-1.5">
                          {canWrite && tr.state === "draft" && (
                            <InqilabButton size="sm" onClick={() => void doTransferAction(Number(tr.id), "submit")}>Submit</InqilabButton>
                          )}
                          {canApprove && tr.state === "submitted" && (
                            <InqilabButton size="sm" onClick={() => void doTransferAction(Number(tr.id), "approve")}>Approve</InqilabButton>
                          )}
                          {canWrite && tr.state === "approved" && (
                            <InqilabButton size="sm" onClick={() => void doTransferAction(Number(tr.id), "dispatch")}>Dispatch</InqilabButton>
                          )}
                          {canWrite && (tr.state === "dispatched" || tr.state === "partially_received") && (
                            <InqilabButton size="sm" onClick={() => void doTransferAction(Number(tr.id), "receive")}>Receive</InqilabButton>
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
      ) : tab === "batches" ? (
        <InqilabCard>
          <h2 className="mb-3 text-sm font-semibold text-[#111827]">Batch & Lot Register</h2>
          {batches.length === 0 ? (
            <EmptyState title="No batches registered" description="Register lot/batch records with expiry dates and barcodes." />
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead className="border-b border-[#E5E7EB] text-[#6B7280]">
                  <tr>
                    <th className="py-2 pr-3">Lot Number</th>
                    <th className="py-2 pr-3">Product</th>
                    <th className="py-2 pr-3">Barcode</th>
                    <th className="py-2 pr-3">Expiry</th>
                    <th className="py-2">Status</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[#E5E7EB]">
                  {batches.map((b) => (
                    <tr key={String(b.id)}>
                      <td className="py-2 pr-3 font-mono font-semibold text-[#B91C1C]">{String(b.lot_number)}</td>
                      <td className="py-2 pr-3">{String((b.product as Record<string, unknown>)?.name ?? "—")}</td>
                      <td className="py-2 pr-3 font-mono">{String(b.barcode ?? "—")}</td>
                      <td className="py-2 pr-3">{String(b.expiry_date ?? "—")}</td>
                      <td className="py-2"><InqilabStatusBadge status={String(b.expiry_status)} /></td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </InqilabCard>
      ) : tab === "expiry" ? (
        <InqilabCard>
          <h2 className="mb-3 text-sm font-semibold text-[#111827]">Expiry Monitoring Alerts</h2>
          {alerts.length === 0 ? (
            <EmptyState title="No expiry alerts" description="All active batches are outside the 30-day expiry window." />
          ) : (
            <ul className="space-y-2 text-xs">
              {alerts.map((a) => (
                <li key={String(a.id)} className="flex flex-wrap items-center justify-between gap-2 rounded border border-[#E5E7EB] px-3 py-2">
                  <span>
                    <strong className="font-mono text-[#B91C1C]">{String(a.lot_number)}</strong> —{" "}
                    {String((a.product as Record<string, unknown>)?.name ?? "—")} (Expires: {String(a.expiry_date)})
                  </span>
                  <InqilabStatusBadge status={String(a.expiry_status)} />
                </li>
              ))}
            </ul>
          )}
        </InqilabCard>
      ) : (
        <InqilabCard>
          <h2 className="mb-3 text-sm font-semibold text-[#111827]">Barcode Lookup</h2>
          <form onSubmit={handleBarcodeLookup} className="flex flex-wrap gap-2">
            <input
              type="text"
              placeholder="Scan or enter barcode / asset code..."
              aria-label="Barcode lookup input"
              value={barcodeQuery}
              onChange={(e) => setBarcodeQuery(e.target.value)}
              className="flex-1 min-w-[200px] rounded-lg border border-[#E5E7EB] px-3 py-2 text-sm"
            />
            <InqilabButton type="submit">Lookup</InqilabButton>
          </form>
          {barcodeResult && (
            <div className="mt-4 rounded-lg border border-[#E5E7EB] bg-[#F9FAFB] p-3 text-xs">
              <p className="font-semibold text-[#111827]">
                Match Kind: <span className="uppercase text-[#B91C1C]">{String(barcodeResult.kind)}</span> ({String(barcodeResult.code)})
              </p>
              <pre className="mt-2 overflow-x-auto text-[11px] text-[#4B5563]">
                {JSON.stringify(barcodeResult.item, null, 2)}
              </pre>
            </div>
          )}
        </InqilabCard>
      )}
    </InqilabWorkspaceShell>
  );
}
