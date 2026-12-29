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

export default function InqilabAssignmentsPage() {
  const { hasPermission } = useAuth();
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  const [assets, setAssets] = useState<Array<Record<string, unknown>>>([]);
  const [employees, setEmployees] = useState<Array<Record<string, unknown>>>([]);
  const [locations, setLocations] = useState<Array<Record<string, unknown>>>([]);
  const [assignments, setAssignments] = useState<Array<Record<string, unknown>>>([]);
  const [transfers, setTransfers] = useState<Array<Record<string, unknown>>>([]);

  const [asgnAssetId, setAsgnAssetId] = useState("");
  const [asgnEmpId, setAsgnEmpId] = useState("");
  const [asgnDate, setAsgnDate] = useState(new Date().toISOString().slice(0, 10));

  const [trAssetId, setTrAssetId] = useState("");
  const [trEmpId, setTrEmpId] = useState("");
  const [trLocId, setTrLocId] = useState("");
  const [trDate, setTrDate] = useState(new Date().toISOString().slice(0, 10));
  const [submitting, setSubmitting] = useState(false);

  const canRequest = hasPermission("asset:assign:request");
  const canApprove = hasPermission("asset:assign:approve");
  const canExecute = hasPermission("asset:assign:execute");

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [aRes, eRes, lRes, repAsgn, repTr] = await Promise.all([
        bffApi.inqilab.listAssets({ limit: 100 }),
        bffApi.inqilab.listEmployees(0, 100),
        hasPermission("inventory:read")
          ? bffApi.inqilab.listLocations(0, 100)
          : Promise.resolve({ items: [], total: 0, offset: 0, limit: 100 }),
        bffApi.inqilab.runReport("assignments", { limit: 50 }),
        bffApi.inqilab.runReport("transfers", { limit: 50 }),
      ]);
      setAssets(aRes.items);
      setEmployees(eRes.items);
      setLocations(lRes.items.filter((l) => l.type === "warehouse" || l.type === "storage"));
      setAssignments((repAsgn.items as Array<Record<string, unknown>>) ?? []);
      setTransfers((repTr.items as Array<Record<string, unknown>>) ?? []);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load assignments");
    } finally {
      setLoading(false);
    }
  }, [hasPermission]);

  useEffect(() => {
    let cancelled = false;
    Promise.resolve().then(() => {
      if (!cancelled) void load();
    });
    return () => {
      cancelled = true;
    };
  }, [load]);

  const handleRequestAssignment = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!asgnAssetId || !asgnEmpId) return;
    setSubmitting(true);
    setError(null);
    setSuccess(null);
    try {
      await bffApi.inqilab.createAssignment(Number(asgnAssetId), {
        employee_id: Number(asgnEmpId),
        effective_date: asgnDate,
      });
      setSuccess("Assignment request submitted.");
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Assignment request failed");
    } finally {
      setSubmitting(false);
    }
  };

  const handleRequestTransfer = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!trAssetId || (!trEmpId && !trLocId)) return;
    setSubmitting(true);
    setError(null);
    setSuccess(null);
    try {
      await bffApi.inqilab.createTransfer(Number(trAssetId), {
        to_employee_id: trEmpId ? Number(trEmpId) : null,
        to_location_id: trLocId ? Number(trLocId) : null,
        effective_date: trDate,
      });
      setSuccess("Transfer request submitted.");
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Transfer request failed");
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
      title="Asset Assignments & Transfers"
      subtitle="Assign assets to employees, transfer custodianship or locations, and approve requests"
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
        <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
          <InqilabCard>
            <h2 className="mb-3 text-sm font-semibold text-[#111827]">
              Request Asset Assignment
            </h2>
            <form onSubmit={handleRequestAssignment} className="grid grid-cols-1 gap-3 sm:grid-cols-2">
              <select
                required
                aria-label="Asset to assign"
                value={asgnAssetId}
                onChange={(e) => setAsgnAssetId(e.target.value)}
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
                required
                aria-label="Assignee employee"
                value={asgnEmpId}
                onChange={(e) => setAsgnEmpId(e.target.value)}
                className="rounded-lg border border-[#E5E7EB] bg-[#FFFFFF] px-3 py-2 text-sm"
              >
                <option value="">Select employee...</option>
                {employees.map((emp) => (
                  <option key={String(emp.id)} value={String(emp.id)}>
                    {String(emp.name)}
                  </option>
                ))}
              </select>
              <input
                type="date"
                required
                aria-label="Effective date"
                value={asgnDate}
                onChange={(e) => setAsgnDate(e.target.value)}
                className="rounded-lg border border-[#E5E7EB] px-3 py-2 text-sm"
              />
              <InqilabButton type="submit" isLoading={submitting}>
                Submit Assignment
              </InqilabButton>
            </form>
          </InqilabCard>

          <InqilabCard>
            <h2 className="mb-3 text-sm font-semibold text-[#111827]">
              Request Asset Transfer
            </h2>
            <form onSubmit={handleRequestTransfer} className="grid grid-cols-1 gap-3 sm:grid-cols-2">
              <select
                required
                aria-label="Asset to transfer"
                value={trAssetId}
                onChange={(e) => setTrAssetId(e.target.value)}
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
                aria-label="Target employee"
                value={trEmpId}
                onChange={(e) => setTrEmpId(e.target.value)}
                className="rounded-lg border border-[#E5E7EB] bg-[#FFFFFF] px-3 py-2 text-sm"
              >
                <option value="">Target employee (optional)</option>
                {employees.map((emp) => (
                  <option key={String(emp.id)} value={String(emp.id)}>
                    {String(emp.name)}
                  </option>
                ))}
              </select>
              <select
                aria-label="Target location"
                value={trLocId}
                onChange={(e) => setTrLocId(e.target.value)}
                className="rounded-lg border border-[#E5E7EB] bg-[#FFFFFF] px-3 py-2 text-sm"
              >
                <option value="">Target location (optional)</option>
                {locations.map((l) => (
                  <option key={String(l.id)} value={String(l.id)}>
                    {String(l.name)}
                  </option>
                ))}
              </select>
              <div className="flex min-w-0 flex-col gap-2 sm:flex-row sm:items-center">
                <input
                  type="date"
                  required
                  aria-label="Transfer effective date"
                  value={trDate}
                  onChange={(e) => setTrDate(e.target.value)}
                  className="min-w-0 flex-1 rounded-lg border border-[#E5E7EB] px-3 py-2 text-sm"
                />
                <InqilabButton
                  type="submit"
                  isLoading={submitting}
                  className="w-full shrink-0 sm:w-auto"
                >
                  Request
                </InqilabButton>
              </div>
            </form>
          </InqilabCard>
        </div>
      )}

      {loading ? (
        <LoadingState label="Loading assignments and transfers..." />
      ) : error && assignments.length === 0 && transfers.length === 0 ? (
        <ErrorState description={error} onRetry={() => void load()} />
      ) : (
        <div className="space-y-6">
          <InqilabCard>
            <h2 className="mb-3 text-sm font-semibold text-[#111827]">
              Assignment History ({assignments.length})
            </h2>
            {assignments.length === 0 ? (
              <EmptyState title="No assignments" description="Assignment requests will appear here." />
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-left text-sm">
                  <thead>
                    <tr className="border-b border-[#E5E7EB] text-xs uppercase text-[#6B7280]">
                      <th className="py-2 pr-3">Asset</th>
                      <th className="py-2 pr-3">Employee</th>
                      <th className="py-2 pr-3">Effective</th>
                      <th className="py-2 pr-3">Return</th>
                      <th className="py-2 pr-3">State</th>
                      <th className="py-2">Actions</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[#E5E7EB]">
                    {assignments.map((r) => {
                      const st = String(r.state);
                      return (
                        <tr key={String(r.id)}>
                          <td className="py-2 pr-3 font-medium">
                            <span className="font-mono text-xs text-[#B91C1C]">
                              {String(r.asset_code)}
                            </span>{" "}
                            {String(r.asset_name)}
                          </td>
                          <td className="py-2 pr-3">{String(r.employee_name)}</td>
                          <td className="py-2 pr-3 text-xs">{String(r.effective_date)}</td>
                          <td className="py-2 pr-3 text-xs">
                            {r.return_date ? String(r.return_date) : "—"}
                          </td>
                          <td className="py-2 pr-3">
                            <InqilabStatusBadge status={st} />
                          </td>
                          <td className="py-2">
                            <div className="flex flex-wrap gap-1.5">
                              {canApprove && st === "pending" && (
                                <>
                                  <InqilabButton
                                    size="sm"
                                    onClick={() =>
                                      void runAction(
                                        () => bffApi.inqilab.approveAssignment(Number(r.id)),
                                        "Assignment approved."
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
                                        () => bffApi.inqilab.rejectAssignment(Number(r.id)),
                                        "Assignment rejected."
                                      )
                                    }
                                  >
                                    Reject
                                  </InqilabButton>
                                </>
                              )}
                              {canExecute && st === "active" && (
                                <InqilabButton
                                  variant="outline"
                                  size="sm"
                                  onClick={() =>
                                    void runAction(
                                      () =>
                                        bffApi.inqilab.returnAssignment(Number(r.id), {
                                          return_date: new Date().toISOString().slice(0, 10),
                                        }),
                                      "Asset returned."
                                    )
                                  }
                                >
                                  Mark Returned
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

          <InqilabCard>
            <h2 className="mb-3 text-sm font-semibold text-[#111827]">
              Transfer History ({transfers.length})
            </h2>
            {transfers.length === 0 ? (
              <EmptyState title="No transfers" description="Employee and location transfers will appear here." />
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-left text-sm">
                  <thead>
                    <tr className="border-b border-[#E5E7EB] text-xs uppercase text-[#6B7280]">
                      <th className="py-2 pr-3">Asset</th>
                      <th className="py-2 pr-3">Type</th>
                      <th className="py-2 pr-3">To Employee</th>
                      <th className="py-2 pr-3">To Location</th>
                      <th className="py-2 pr-3">Date</th>
                      <th className="py-2 pr-3">State</th>
                      <th className="py-2">Actions</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[#E5E7EB]">
                    {transfers.map((t) => {
                      const st = String(t.state);
                      return (
                        <tr key={String(t.id)}>
                          <td className="py-2 pr-3 font-medium">
                            <span className="font-mono text-xs text-[#B91C1C]">
                              {String(t.asset_code)}
                            </span>{" "}
                            {String(t.asset_name)}
                          </td>
                          <td className="py-2 pr-3 text-xs capitalize">{String(t.transfer_type)}</td>
                          <td className="py-2 pr-3">
                            {t.to_employee_name ? String(t.to_employee_name) : "—"}
                          </td>
                          <td className="py-2 pr-3">
                            {t.to_location_name ? String(t.to_location_name) : "—"}
                          </td>
                          <td className="py-2 pr-3 text-xs">{String(t.effective_date)}</td>
                          <td className="py-2 pr-3">
                            <InqilabStatusBadge status={st} />
                          </td>
                          <td className="py-2">
                            {canApprove && st === "pending" && (
                              <div className="flex gap-1.5">
                                <InqilabButton
                                  size="sm"
                                  onClick={() =>
                                    void runAction(
                                      () => bffApi.inqilab.approveTransfer(Number(t.id)),
                                      "Transfer approved."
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
                                      () => bffApi.inqilab.rejectTransfer(Number(t.id)),
                                      "Transfer rejected."
                                    )
                                  }
                                >
                                  Reject
                                </InqilabButton>
                              </div>
                            )}
                          </td>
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
    </InqilabWorkspaceShell>
  );
}
