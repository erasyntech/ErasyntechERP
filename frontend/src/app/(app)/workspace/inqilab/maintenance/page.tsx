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

export default function InqilabMaintenancePage() {
  const { hasPermission } = useAuth();
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  const [assets, setAssets] = useState<Array<Record<string, unknown>>>([]);
  const [records, setRecords] = useState<Array<Record<string, unknown>>>([]);

  const [assetId, setAssetId] = useState("");
  const [maintType, setMaintType] = useState("corrective");
  const [title, setTitle] = useState("");
  const [startDate, setStartDate] = useState(new Date().toISOString().slice(0, 10));
  const [techName, setTechName] = useState("");
  const [estCost, setEstCost] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const canRequest = hasPermission("asset:maintenance:request");
  const canApprove = hasPermission("asset:maintenance:approve");
  const canExecute = hasPermission("asset:maintenance:execute");

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [aRes, mRep] = await Promise.all([
        bffApi.inqilab.listAssets({ limit: 100 }),
        bffApi.inqilab.runReport("maintenance-history", { limit: 50 }),
      ]);
      setAssets(aRes.items);
      setRecords((mRep.items as Array<Record<string, unknown>>) ?? []);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load maintenance records");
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

  const handleRequest = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!assetId || !title.trim()) return;
    setSubmitting(true);
    setError(null);
    setSuccess(null);
    try {
      await bffApi.inqilab.createMaintenance(Number(assetId), {
        maintenance_type: maintType,
        title: title.trim(),
        start_date: startDate,
        technician_name: techName.trim() || null,
        operational_cost: estCost.trim() || null,
      });
      setTitle("");
      setTechName("");
      setEstCost("");
      setSuccess("Maintenance request submitted.");
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to submit maintenance");
    } finally {
      setSubmitting(false);
    }
  };

  const runAction = async (fn: () => Promise<unknown>, msg: string) => {
    setError(null);
    setSuccess(null);
    try {
      await fn();
      setSuccess(msg);
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Action failed");
    }
  };

  return (
    <InqilabWorkspaceShell
      title="Maintenance Management"
      subtitle="Controlled maintenance approvals, execution, and operational cost tracking (no GL posting)"
    >
      <InqilabFeedbackBanner
        error={error}
        success={success}
        onClear={() => {
          setError(null);
          setSuccess(null);
        }}
      />

      {canRequest && (
        <InqilabCard>
          <h2 className="mb-3 text-sm font-semibold text-[#111827]">
            Submit Maintenance Request
          </h2>
          <form onSubmit={handleRequest} className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-3">
            <select
              required
              aria-label="Asset"
              value={assetId}
              onChange={(e) => setAssetId(e.target.value)}
              className="rounded-lg border border-[#E5E7EB] bg-[#FFFFFF] px-3 py-2 text-sm"
            >
              <option value="">Select asset...</option>
              {assets.map((a) => (
                <option key={String(a.id)} value={String(a.id)}>
                  {String(a.asset_code)} — {String(a.name)}
                </option>
              ))}
            </select>
            <select
              aria-label="Maintenance type"
              value={maintType}
              onChange={(e) => setMaintType(e.target.value)}
              className="rounded-lg border border-[#E5E7EB] bg-[#FFFFFF] px-3 py-2 text-sm"
            >
              <option value="corrective">Corrective</option>
              <option value="preventive">Preventive</option>
              <option value="inspection">Inspection</option>
              <option value="calibration">Calibration</option>
            </select>
            <input
              type="text"
              required
              placeholder="Maintenance title *"
              aria-label="Maintenance title"
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              className="rounded-lg border border-[#E5E7EB] px-3 py-2 text-sm"
            />
            <input
              type="date"
              required
              aria-label="Start date"
              value={startDate}
              onChange={(e) => setStartDate(e.target.value)}
              className="rounded-lg border border-[#E5E7EB] px-3 py-2 text-sm"
            />
            <input
              type="text"
              placeholder="Technician name"
              aria-label="Technician name"
              value={techName}
              onChange={(e) => setTechName(e.target.value)}
              className="rounded-lg border border-[#E5E7EB] px-3 py-2 text-sm"
            />
            <div className="flex gap-2">
              <input
                type="number"
                step="0.01"
                min="0"
                placeholder="Operational cost"
                aria-label="Operational cost"
                value={estCost}
                onChange={(e) => setEstCost(e.target.value)}
                className="flex-1 rounded-lg border border-[#E5E7EB] px-3 py-2 text-sm"
              />
              <InqilabButton type="submit" isLoading={submitting}>
                Submit
              </InqilabButton>
            </div>
          </form>
        </InqilabCard>
      )}

      {loading ? (
        <LoadingState label="Loading maintenance records..." />
      ) : error && records.length === 0 ? (
        <ErrorState description={error} onRetry={() => void load()} />
      ) : (
        <InqilabCard>
          <div className="mb-3 flex items-center justify-between">
            <h2 className="text-sm font-semibold text-[#111827]">
              Maintenance Records ({records.length})
            </h2>
            <span className="text-xs text-[#6B7280]">
              Operational cost tracking only (not posted to accounting ledger)
            </span>
          </div>
          {records.length === 0 ? (
            <EmptyState
              title="No maintenance records"
              description="Submit a maintenance request above to track repairs or inspections."
            />
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-left text-sm">
                <thead>
                  <tr className="border-b border-[#E5E7EB] text-xs uppercase text-[#6B7280]">
                    <th className="py-2 pr-3">Asset</th>
                    <th className="py-2 pr-3">Title</th>
                    <th className="py-2 pr-3">Type</th>
                    <th className="py-2 pr-3">Start</th>
                    <th className="py-2 pr-3">Cost</th>
                    <th className="py-2 pr-3">State</th>
                    <th className="py-2">Actions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[#E5E7EB]">
                  {records.map((m) => {
                    const st = String(m.state);
                    const id = Number(m.id);
                    return (
                      <tr key={String(m.id)}>
                        <td className="py-2.5 pr-3 font-medium">
                          <span className="font-mono text-xs text-[#B91C1C]">
                            {String(m.asset_code)}
                          </span>{" "}
                          {String(m.asset_name)}
                        </td>
                        <td className="py-2.5 pr-3">{String(m.title)}</td>
                        <td className="py-2.5 pr-3 text-xs capitalize text-[#6B7280]">
                          {String(m.maintenance_type)}
                        </td>
                        <td className="py-2.5 pr-3 text-xs">{String(m.start_date)}</td>
                        <td className="py-2.5 pr-3 text-xs">
                          {m.operational_cost
                            ? `${String(m.operational_cost)} ${String(m.currency_code ?? "")}`
                            : "—"}
                        </td>
                        <td className="py-2.5 pr-3">
                          <InqilabStatusBadge status={st} />
                        </td>
                        <td className="py-2.5">
                          <div className="flex flex-wrap gap-1.5">
                            {canApprove && st === "pending" && (
                              <>
                                <InqilabButton
                                  size="sm"
                                  onClick={() =>
                                    void runAction(
                                      () => bffApi.inqilab.approveMaintenance(id),
                                      "Maintenance approved."
                                    )
                                  }
                                >
                                  Approve
                                </InqilabButton>
                                <InqilabButton
                                  variant="danger"
                                  size="sm"
                                  onClick={() =>
                                    void runAction(
                                      () => bffApi.inqilab.rejectMaintenance(id),
                                      "Maintenance rejected."
                                    )
                                  }
                                >
                                  Reject
                                </InqilabButton>
                              </>
                            )}
                            {canExecute && st === "approved" && (
                              <InqilabButton
                                size="sm"
                                onClick={() =>
                                  void runAction(
                                    () => bffApi.inqilab.startMaintenance(id),
                                    "Maintenance started."
                                  )
                                }
                              >
                                Start
                              </InqilabButton>
                            )}
                            {canExecute && st === "in_progress" && (
                              <InqilabButton
                                size="sm"
                                onClick={() =>
                                  void runAction(
                                    () =>
                                      bffApi.inqilab.completeMaintenance(id, {
                                        actual_completion_date: new Date()
                                          .toISOString()
                                          .slice(0, 10),
                                      }),
                                    "Maintenance completed."
                                  )
                                }
                              >
                                Complete
                              </InqilabButton>
                            )}
                            {canApprove && (st === "pending" || st === "approved") && (
                              <InqilabButton
                                variant="outline"
                                size="sm"
                                onClick={() =>
                                  void runAction(
                                    () => bffApi.inqilab.cancelMaintenance(id),
                                    "Maintenance cancelled."
                                  )
                                }
                              >
                                Cancel
                              </InqilabButton>
                            )}
                          </div>
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          )}
        </InqilabCard>
      )}
    </InqilabWorkspaceShell>
  );
}
