"use client";

import React, { useCallback, useEffect, useState } from "react";
import { Download } from "lucide-react";
import { useAuth } from "@/components/auth/AuthContext";
import {
  InqilabButton,
  InqilabCard,
  InqilabFeedbackBanner,
} from "@/components/inqilab/InqilabPrimitives";
import { InqilabAdvancedReportsPanel } from "@/components/inqilab/InqilabAdvancedReportsPanel";
import { InqilabWorkspaceShell } from "@/components/inqilab/InqilabWorkspaceShell";
import { EmptyState, ErrorState, LoadingState } from "@/components/ui/States";
import { bffApi } from "@/lib/bff-client";

const REPORT_TABS = [
  { key: "register", label: "Asset Register" },
  { key: "category-summary", label: "Category Summary" },
  { key: "location-summary", label: "Location Summary" },
  { key: "assignments", label: "Assignments" },
  { key: "transfers", label: "Transfer History" },
  { key: "maintenance-history", label: "Maintenance History" },
  { key: "maintenance-cost-summary", label: "Maintenance Cost" },
  { key: "availability", label: "Status & Availability" },
] as const;

export default function InqilabReportsPage() {
  const { hasPermission } = useAuth();
  const [reportKey, setReportKey] = useState<string>("register");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [data, setData] = useState<Record<string, unknown> | null>(null);

  const [dateFrom, setDateFrom] = useState("");
  const [dateTo, setDateTo] = useState("");
  const [statusFilter, setStatusFilter] = useState("");
  const [offset, setOffset] = useState(0);

  const canExport = hasPermission("asset:report:export");

  const filterParams = useCallback(
    () => ({
      date_from: dateFrom || undefined,
      date_to: dateTo || undefined,
      status: statusFilter || undefined,
      offset,
      limit: 25,
    }),
    [dateFrom, dateTo, statusFilter, offset]
  );

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await bffApi.inqilab.runReport(reportKey, filterParams());
      setData(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load report");
    } finally {
      setLoading(false);
    }
  }, [reportKey, filterParams]);

  useEffect(() => {
    let cancelled = false;
    Promise.resolve().then(() => {
      if (!cancelled) void load();
    });
    return () => {
      cancelled = true;
    };
  }, [load]);

  const columns = (data?.columns as string[] | undefined) ?? [];
  const items = (data?.items as Array<Record<string, unknown>> | undefined) ?? [];
  const total = Number(data?.total ?? 0);
  const summary = (data?.summary as Record<string, unknown> | undefined) ?? {};

  return (
    <InqilabWorkspaceShell
      title="Asset Reports & Exports"
      subtitle="Operational asset reports with CSV, Excel XLSX and PDF exports"
      actions={
        canExport ? (
          <div className="flex gap-2">
            <a href={bffApi.inqilab.exportReportUrl(reportKey, "csv", filterParams())}>
              <InqilabButton variant="outline" size="sm">
                <Download className="h-3.5 w-3.5" aria-hidden="true" />
                Export CSV
              </InqilabButton>
            </a>
            <a href={bffApi.inqilab.exportReportUrl(reportKey, "xlsx", filterParams())}>
              <InqilabButton variant="outline" size="sm">
                <Download className="h-3.5 w-3.5" aria-hidden="true" />
                Export XLSX
              </InqilabButton>
            </a>
            <a href={bffApi.inqilab.exportReportUrl(reportKey, "pdf", filterParams())}>
              <InqilabButton size="sm">
                <Download className="h-3.5 w-3.5" aria-hidden="true" />
                Export PDF
              </InqilabButton>
            </a>
          </div>
        ) : null
      }
    >
      <InqilabFeedbackBanner error={error} onClear={() => setError(null)} />

      <div className="flex flex-wrap gap-1.5 border-b border-[#E5E7EB] pb-3">
        {REPORT_TABS.map((t) => (
          <button
            key={t.key}
            type="button"
            onClick={() => {
              setOffset(0);
              setReportKey(t.key);
            }}
            className={`rounded-lg px-3 py-1.5 text-xs font-medium transition-colors cursor-pointer ${
              reportKey === t.key
                ? "bg-[#B91C1C] text-[#FFFFFF]"
                : "border border-[#E5E7EB] bg-[#FFFFFF] text-[#111827] hover:bg-[#FEF2F2] hover:text-[#B91C1C]"
            }`}
          >
            {t.label}
          </button>
        ))}
      </div>

      <InqilabCard>
        <div className="mb-4 flex flex-wrap items-end justify-between gap-3">
          <div className="flex flex-wrap items-end gap-3">
            <div>
              <label className="block text-xs text-[#6B7280]" htmlFor="rep-from">
                Date From
              </label>
              <input
                id="rep-from"
                type="date"
                value={dateFrom}
                onChange={(e) => {
                  setOffset(0);
                  setDateFrom(e.target.value);
                }}
                className="rounded-lg border border-[#E5E7EB] px-3 py-1.5 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs text-[#6B7280]" htmlFor="rep-to">
                Date To
              </label>
              <input
                id="rep-to"
                type="date"
                value={dateTo}
                onChange={(e) => {
                  setOffset(0);
                  setDateTo(e.target.value);
                }}
                className="rounded-lg border border-[#E5E7EB] px-3 py-1.5 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs text-[#6B7280]" htmlFor="rep-status">
                Status
              </label>
              <input
                id="rep-status"
                type="text"
                placeholder="e.g. active"
                value={statusFilter}
                onChange={(e) => {
                  setOffset(0);
                  setStatusFilter(e.target.value);
                }}
                className="w-36 rounded-lg border border-[#E5E7EB] px-3 py-1.5 text-sm"
              />
            </div>
          </div>

          <div className="flex items-center gap-2 text-xs text-[#6B7280]">
            <span>Total: {total}</span>
            <InqilabButton
              variant="outline"
              size="sm"
              disabled={offset === 0}
              onClick={() => setOffset(Math.max(0, offset - 25))}
            >
              Prev
            </InqilabButton>
            <InqilabButton
              variant="outline"
              size="sm"
              disabled={offset + 25 >= total}
              onClick={() => setOffset(offset + 25)}
            >
              Next
            </InqilabButton>
          </div>
        </div>

        {reportKey === "maintenance-cost-summary" && Array.isArray(summary.totals_by_currency) && (
          <div className="mb-4 flex flex-wrap gap-3">
            {(summary.totals_by_currency as Array<Record<string, unknown>>).map((c) => (
              <div
                key={String(c.currency_code)}
                className="rounded-lg border border-[#FECACA] bg-[#FEF2F2] px-4 py-2 text-xs"
              >
                <span className="font-semibold text-[#B91C1C]">
                  {String(c.currency_code)}:
                </span>{" "}
                <span className="font-mono font-bold text-[#111827]">
                  {String(c.total_operational_cost)}
                </span>
              </div>
            ))}
          </div>
        )}

        {loading ? (
          <LoadingState label="Generating report..." />
        ) : error ? (
          <ErrorState description={error} onRetry={() => void load()} />
        ) : items.length === 0 ? (
          <EmptyState title="No matching records" description="Adjust your date or status filters." />
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead>
                <tr className="border-b border-[#E5E7EB] text-xs uppercase text-[#6B7280]">
                  {columns.map((col) => (
                    <th key={col} className="py-2 pr-3 whitespace-nowrap">
                      {col.replace(/_/g, " ")}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody className="divide-y divide-[#E5E7EB]">
                {items.map((row, idx) => (
                  <tr key={String(row.id ?? row.asset_id ?? row.category_id ?? idx)}>
                    {columns.map((col) => (
                      <td key={col} className="py-2 pr-3 text-xs whitespace-nowrap">
                        {row[col] !== null && row[col] !== undefined ? String(row[col]) : "—"}
                      </td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </InqilabCard>
      <InqilabAdvancedReportsPanel />
    </InqilabWorkspaceShell>
  );
}
