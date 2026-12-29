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

type ProcTab = "requisitions" | "pos" | "grns" | "returns" | "approvals";

export default function InqilabProcurementPage() {
  const { hasPermission } = useAuth();
  const canWrite = hasPermission("procurement:write");
  const canApprove = hasPermission("procurement:approve");

  const [tab, setTab] = useState<ProcTab>("requisitions");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  const [reqs, setReqs] = useState<Array<Record<string, unknown>>>([]);
  const [pos, setPos] = useState<Array<Record<string, unknown>>>([]);
  const [grns, setGrns] = useState<Array<Record<string, unknown>>>([]);
  const [returns, setReturns] = useState<Array<Record<string, unknown>>>([]);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [rRes, pRes, gRes, rtRes] = await Promise.all([
        bffFetch<{ items: Array<Record<string, unknown>> }>("/api/v1/inventory/procurement/requisitions"),
        bffFetch<{ items: Array<Record<string, unknown>> }>("/api/v1/inventory/procurement/purchase-orders"),
        bffFetch<{ items: Array<Record<string, unknown>> }>("/api/v1/inventory/procurement/grns"),
        bffFetch<{ items: Array<Record<string, unknown>> }>("/api/v1/inventory/procurement/returns"),
      ]);
      setReqs(rRes.items ?? []);
      setPos(pRes.items ?? []);
      setGrns(gRes.items ?? []);
      setReturns(rtRes.items ?? []);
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

  const doAction = async (path: string, msg: string) => {
    setError(null);
    setSuccess(null);
    try {
      await bffFetch(path, { method: "POST", body: JSON.stringify({}) });
      setSuccess(msg);
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Action failed");
    }
  };

  const pendingReqs = reqs.filter((r) => r.state === "submitted");
  const pendingPos = pos.filter((p) => p.state === "submitted");

  const tabs: Array<{ key: ProcTab; label: string }> = [
    { key: "requisitions", label: `Requisitions (${reqs.length})` },
    { key: "pos", label: `Purchase Orders (${pos.length})` },
    { key: "grns", label: `Goods Received (${grns.length})` },
    { key: "returns", label: `Purchase Returns (${returns.length})` },
    { key: "approvals", label: `Approval Queue (${pendingReqs.length + pendingPos.length})` },
  ];

  return (
    <InqilabWorkspaceShell
      title="Procurement Workspace"
      subtitle="Non-GL requisitions, purchase orders, GRNs, returns, and maker-checker approvals"
    >
      <InqilabFeedbackBanner
        error={error}
        success={success}
        onClear={() => {
          setError(null);
          setSuccess(null);
        }}
      />

      <div role="tablist" aria-label="Procurement sections" className="flex flex-wrap gap-2 border-b border-[#E5E7EB] pb-2">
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
        <LoadingState label="Loading procurement records..." />
      ) : error && reqs.length === 0 && pos.length === 0 ? (
        <ErrorState description={error} onRetry={() => void load()} />
      ) : tab === "requisitions" ? (
        <InqilabCard>
          <h2 className="mb-3 text-sm font-semibold text-[#111827]">Purchase Requisitions</h2>
          {reqs.length === 0 ? (
            <EmptyState title="No requisitions" description="Submitted purchase requisitions will appear here." />
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead className="border-b border-[#E5E7EB] text-[#6B7280]">
                  <tr>
                    <th className="py-2 pr-3">Number</th>
                    <th className="py-2 pr-3">Warehouse</th>
                    <th className="py-2 pr-3">Requested By</th>
                    <th className="py-2 pr-3">State</th>
                    {(canWrite || canApprove) && <th className="py-2">Actions</th>}
                  </tr>
                </thead>
                <tbody className="divide-y divide-[#E5E7EB]">
                  {reqs.map((r) => (
                    <tr key={String(r.id)}>
                      <td className="py-2 pr-3 font-mono font-semibold text-[#B91C1C]">{String(r.req_number)}</td>
                      <td className="py-2 pr-3">{String((r.warehouse as Record<string, unknown>)?.name ?? "—")}</td>
                      <td className="py-2 pr-3">{String(r.requested_by)}</td>
                      <td className="py-2 pr-3"><InqilabStatusBadge status={String(r.state)} /></td>
                      {(canWrite || canApprove) && (
                        <td className="py-2 flex flex-wrap gap-1.5">
                          {canWrite && r.state === "draft" && (
                            <InqilabButton size="sm" onClick={() => void doAction(`/api/v1/inventory/procurement/requisitions/${r.id}/submit`, "Requisition submitted.")}>
                              Submit
                            </InqilabButton>
                          )}
                          {canApprove && r.state === "submitted" && (
                            <>
                              <InqilabButton size="sm" onClick={() => void doAction(`/api/v1/inventory/procurement/requisitions/${r.id}/approve`, "Requisition approved.")}>
                                Approve
                              </InqilabButton>
                              <InqilabButton variant="outline" size="sm" onClick={() => void doAction(`/api/v1/inventory/procurement/requisitions/${r.id}/reject`, "Requisition rejected.")}>
                                Reject
                              </InqilabButton>
                            </>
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
      ) : tab === "pos" ? (
        <InqilabCard>
          <h2 className="mb-3 text-sm font-semibold text-[#111827]">Purchase Orders</h2>
          {pos.length === 0 ? (
            <EmptyState title="No purchase orders" description="Approved requisitions or direct POs appear here." />
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead className="border-b border-[#E5E7EB] text-[#6B7280]">
                  <tr>
                    <th className="py-2 pr-3">PO Number</th>
                    <th className="py-2 pr-3">Supplier</th>
                    <th className="py-2 pr-3">Warehouse</th>
                    <th className="py-2 pr-3">State</th>
                    {(canWrite || canApprove) && <th className="py-2">Actions</th>}
                  </tr>
                </thead>
                <tbody className="divide-y divide-[#E5E7EB]">
                  {pos.map((p) => (
                    <tr key={String(p.id)}>
                      <td className="py-2 pr-3 font-mono font-semibold text-[#B91C1C]">{String(p.po_number)}</td>
                      <td className="py-2 pr-3">{String((p.supplier as Record<string, unknown>)?.name ?? "—")}</td>
                      <td className="py-2 pr-3">{String((p.warehouse as Record<string, unknown>)?.name ?? "—")}</td>
                      <td className="py-2 pr-3"><InqilabStatusBadge status={String(p.state)} /></td>
                      {(canWrite || canApprove) && (
                        <td className="py-2 flex flex-wrap gap-1.5">
                          {canWrite && p.state === "draft" && (
                            <InqilabButton size="sm" onClick={() => void doAction(`/api/v1/inventory/procurement/purchase-orders/${p.id}/submit`, "PO submitted.")}>
                              Submit
                            </InqilabButton>
                          )}
                          {canApprove && p.state === "submitted" && (
                            <InqilabButton size="sm" onClick={() => void doAction(`/api/v1/inventory/procurement/purchase-orders/${p.id}/approve`, "PO approved.")}>
                              Approve
                            </InqilabButton>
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
      ) : tab === "grns" ? (
        <InqilabCard>
          <h2 className="mb-3 text-sm font-semibold text-[#111827]">Goods Received Notes (GRN)</h2>
          {grns.length === 0 ? (
            <EmptyState title="No GRNs" description="Goods received notes linked to approved POs appear here." />
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead className="border-b border-[#E5E7EB] text-[#6B7280]">
                  <tr>
                    <th className="py-2 pr-3">GRN Number</th>
                    <th className="py-2 pr-3">PO</th>
                    <th className="py-2 pr-3">Supplier</th>
                    <th className="py-2 pr-3">State</th>
                    {canWrite && <th className="py-2">Action</th>}
                  </tr>
                </thead>
                <tbody className="divide-y divide-[#E5E7EB]">
                  {grns.map((g) => (
                    <tr key={String(g.id)}>
                      <td className="py-2 pr-3 font-mono font-semibold text-[#B91C1C]">{String(g.grn_number)}</td>
                      <td className="py-2 pr-3 font-mono">{String(g.po_number)}</td>
                      <td className="py-2 pr-3">{String((g.supplier as Record<string, unknown>)?.name ?? "—")}</td>
                      <td className="py-2 pr-3"><InqilabStatusBadge status={String(g.state)} /></td>
                      {canWrite && (
                        <td className="py-2">
                          {g.state === "draft" && (
                            <InqilabButton size="sm" onClick={() => void doAction(`/api/v1/inventory/procurement/grns/${g.id}/post`, "GRN posted & stock updated.")}>
                              Post GRN
                            </InqilabButton>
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
      ) : tab === "returns" ? (
        <InqilabCard>
          <h2 className="mb-3 text-sm font-semibold text-[#111827]">Purchase Returns</h2>
          {returns.length === 0 ? (
            <EmptyState title="No purchase returns" description="Returns linked to posted GRNs appear here." />
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead className="border-b border-[#E5E7EB] text-[#6B7280]">
                  <tr>
                    <th className="py-2 pr-3">Return Number</th>
                    <th className="py-2 pr-3">GRN</th>
                    <th className="py-2 pr-3">Supplier</th>
                    <th className="py-2 pr-3">State</th>
                    {canWrite && <th className="py-2">Action</th>}
                  </tr>
                </thead>
                <tbody className="divide-y divide-[#E5E7EB]">
                  {returns.map((rt) => (
                    <tr key={String(rt.id)}>
                      <td className="py-2 pr-3 font-mono font-semibold text-[#B91C1C]">{String(rt.return_number)}</td>
                      <td className="py-2 pr-3 font-mono">{String(rt.grn_number)}</td>
                      <td className="py-2 pr-3">{String((rt.supplier as Record<string, unknown>)?.name ?? "—")}</td>
                      <td className="py-2 pr-3"><InqilabStatusBadge status={String(rt.state)} /></td>
                      {canWrite && (
                        <td className="py-2">
                          {rt.state === "draft" && (
                            <InqilabButton size="sm" onClick={() => void doAction(`/api/v1/inventory/procurement/returns/${rt.id}/post`, "Return posted & stock deducted.")}>
                              Post Return
                            </InqilabButton>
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
      ) : (
        <InqilabCard>
          <h2 className="mb-3 text-sm font-semibold text-[#111827]">
            Pending Approvals ({pendingReqs.length + pendingPos.length})
          </h2>
          {pendingReqs.length === 0 && pendingPos.length === 0 ? (
            <EmptyState title="Queue is clear" description="No requisitions or POs awaiting approval." />
          ) : (
            <ul className="space-y-2 text-xs">
              {pendingReqs.map((r) => (
                <li key={`req-${r.id}`} className="flex flex-wrap items-center justify-between gap-2 rounded border border-[#E5E7EB] px-3 py-2">
                  <span><strong className="font-mono text-[#B91C1C]">{String(r.req_number)}</strong> — Requisition by {String(r.requested_by)}</span>
                  {canApprove && (
                    <InqilabButton size="sm" onClick={() => void doAction(`/api/v1/inventory/procurement/requisitions/${r.id}/approve`, "Requisition approved.")}>
                      Approve
                    </InqilabButton>
                  )}
                </li>
              ))}
              {pendingPos.map((p) => (
                <li key={`po-${p.id}`} className="flex flex-wrap items-center justify-between gap-2 rounded border border-[#E5E7EB] px-3 py-2">
                  <span><strong className="font-mono text-[#B91C1C]">{String(p.po_number)}</strong> — Purchase Order by {String(p.requested_by)}</span>
                  {canApprove && (
                    <InqilabButton size="sm" onClick={() => void doAction(`/api/v1/inventory/procurement/purchase-orders/${p.id}/approve`, "PO approved.")}>
                      Approve
                    </InqilabButton>
                  )}
                </li>
              ))}
            </ul>
          )}
        </InqilabCard>
      )}
    </InqilabWorkspaceShell>
  );
}
