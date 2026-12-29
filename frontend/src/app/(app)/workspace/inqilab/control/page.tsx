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
import { bffFetch, buildBffUrl } from "@/lib/bff-client";

type ControlTab = "reports" | "valuation" | "audit" | "approvals" | "schedules";

const REPORT_OPTIONS = [
  { key: "on-hand", label: "Stock On Hand" },
  { key: "movements", label: "Stock Movements" },
  { key: "batches", label: "Batch & Lot Register (FEFO)" },
  { key: "expiry-alerts", label: "Expired & Near-Expiry" },
  { key: "procurement-summary", label: "Procurement & GRN Summary" },
  { key: "purchase-returns", label: "Purchase Returns" },
  { key: "adjustments", label: "Stock Adjustments" },
  { key: "transfers", label: "Warehouse Transfers" },
  { key: "low-stock", label: "Low-Stock & Reorder Alerts" },
];

export default function InqilabControlPage() {
  const { hasPermission } = useAuth();
  const canExport = hasPermission("asset:report:export");
  const canManageSchedules = hasPermission("report:schedule:manage");
  const canReadAudit = hasPermission("inventory:audit:read");

  const [tab, setTab] = useState<ControlTab>("reports");
  const [reportKey, setReportKey] = useState("on-hand");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  const [reportData, setReportData] = useState<Record<string, unknown> | null>(null);
  const [valuationData, setValuationData] = useState<Record<string, unknown> | null>(null);
  const [auditEvents, setAuditEvents] = useState<Array<Record<string, unknown>>>([]);
  const [queue, setQueue] = useState<Array<Record<string, unknown>>>([]);
  const [schedules, setSchedules] = useState<Array<Record<string, unknown>>>([]);

  const [schedName, setSchedName] = useState("");
  const [schedReport, setSchedReport] = useState("on-hand");
  const [schedFormat, setSchedFormat] = useState<"csv" | "xlsx" | "pdf">("csv");
  const [schedFreq, setSchedFreq] = useState<"daily" | "weekly" | "monthly">("weekly");

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [repRes, valRes, qRes, sRes, aRes] = await Promise.all([
        bffFetch<Record<string, unknown>>(`/api/v1/inventory/reports/${reportKey}`),
        bffFetch<Record<string, unknown>>("/api/v1/inventory/reports/operational-valuation"),
        bffFetch<{ items: Array<Record<string, unknown>> }>("/api/v1/inventory/approvals/queue"),
        bffFetch<{ items: Array<Record<string, unknown>> }>("/api/v1/inventory/report-schedules"),
        canReadAudit
          ? bffFetch<{ items: Array<Record<string, unknown>> }>("/api/v1/inventory/audit")
          : Promise.resolve({ items: [] }),
      ]);
      setReportData(repRes);
      setValuationData(valRes);
      setQueue(qRes.items ?? []);
      setSchedules(sRes.items ?? []);
      setAuditEvents(aRes.items ?? []);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load reporting data");
    } finally {
      setLoading(false);
    }
  }, [reportKey, canReadAudit]);

  useEffect(() => {
    let cancelled = false;
    Promise.resolve().then(() => {
      if (!cancelled) void load();
    });
    return () => {
      cancelled = true;
    };
  }, [load]);

  const handleCreateSchedule = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!schedName.trim()) return;
    setError(null);
    setSuccess(null);
    try {
      await bffFetch("/api/v1/inventory/report-schedules", {
        method: "POST",
        body: JSON.stringify({
          name: schedName.trim(),
          report_key: schedReport,
          export_format: schedFormat,
          frequency: schedFreq,
          timezone: "UTC",
        }),
      });
      setSchedName("");
      setSuccess("Report schedule saved.");
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to create schedule");
    }
  };

  const handleToggleSchedule = async (id: number, enabled: boolean) => {
    setError(null);
    setSuccess(null);
    try {
      await bffFetch(`/api/v1/inventory/report-schedules/${id}`, {
        method: "PATCH",
        body: JSON.stringify({ enabled: !enabled }),
      });
      setSuccess(`Schedule ${enabled ? "disabled" : "enabled"}.`);
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to update schedule");
    }
  };

  const tabs: Array<{ key: ControlTab; label: string }> = [
    { key: "reports", label: "Advanced Reports" },
    { key: "valuation", label: "Operational Valuation" },
    ...(canReadAudit ? [{ key: "audit" as ControlTab, label: "Activity & Audit" }] : []),
    { key: "approvals", label: `Approval Queue (${queue.length})` },
    { key: "schedules", label: `Scheduled Reports (${schedules.length})` },
  ];

  const cols = (reportData?.columns as string[] | undefined) ?? [];
  const rows = (reportData?.items as Array<Record<string, unknown>> | undefined) ?? [];

  return (
    <InqilabWorkspaceShell
      title="Advanced Reports & Control"
      subtitle="Inventory analytics, non-GL operational valuation, approvals, audit log, and schedules"
    >
      <InqilabFeedbackBanner
        error={error}
        success={success}
        onClear={() => {
          setError(null);
          setSuccess(null);
        }}
      />

      <div role="tablist" aria-label="Control sections" className="flex flex-wrap gap-2 border-b border-[#E5E7EB] pb-2">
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
        <LoadingState label="Loading reports and control data..." />
      ) : error && !reportData ? (
        <ErrorState description={error} onRetry={() => void load()} />
      ) : tab === "reports" ? (
        <InqilabCard>
          <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
            <select
              aria-label="Report type"
              value={reportKey}
              onChange={(e) => setReportKey(e.target.value)}
              className="rounded-lg border border-[#E5E7EB] bg-[#FFFFFF] px-3 py-1.5 text-xs"
            >
              {REPORT_OPTIONS.map((o) => (
                <option key={o.key} value={o.key}>{o.label}</option>
              ))}
            </select>
            {canExport && (
              <div className="flex flex-wrap gap-2">
                {(["csv", "xlsx", "pdf"] as const).map((fmt) => (
                  <a
                    key={fmt}
                    href={buildBffUrl(`/api/v1/inventory/reports/${reportKey}/export?format=${fmt}`)}
                  >
                    <InqilabButton variant="outline" size="sm">
                      Export {fmt.toUpperCase()}
                    </InqilabButton>
                  </a>
                ))}
              </div>
            )}
          </div>
          {rows.length === 0 ? (
            <EmptyState title="No data" description="No records match this report." />
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead className="border-b border-[#E5E7EB] text-[#6B7280]">
                  <tr>
                    {cols.map((c) => (
                      <th key={c} className="py-2 pr-3">{c}</th>
                    ))}
                  </tr>
                </thead>
                <tbody className="divide-y divide-[#E5E7EB]">
                  {rows.map((row, idx) => (
                    <tr key={idx}>
                      {cols.map((c) => (
                        <td key={c} className="py-2 pr-3">{String(row[c] ?? "—")}</td>
                      ))}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </InqilabCard>
      ) : tab === "valuation" ? (
        <InqilabCard>
          <p className="mb-3 rounded border border-amber-200 bg-amber-50 px-3 py-2 text-xs text-amber-800">
            {String(valuationData?.disclaimer ?? "Operational informational valuation only (non-GL, non-audited; OD-04 excluded).")}
          </p>
          <p className="mb-3 text-sm font-semibold text-[#111827]">
            Total Operational Value:{" "}
            <span className="font-mono text-[#B91C1C]">
              {String(valuationData?.currency ?? "")} {String(valuationData?.total_operational_value ?? 0)}
            </span>
          </p>
          {canExport && (
            <div className="mb-4 flex gap-2">
              {(["csv", "xlsx", "pdf"] as const).map((fmt) => (
                <a key={fmt} href={buildBffUrl(`/api/v1/inventory/reports/operational-valuation/export?format=${fmt}`)}>
                  <InqilabButton variant="outline" size="sm">Export {fmt.toUpperCase()}</InqilabButton>
                </a>
              ))}
            </div>
          )}
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="border-b border-[#E5E7EB] text-[#6B7280]">
                <tr>
                  <th className="py-2 pr-3">Product</th>
                  <th className="py-2 pr-3">Location</th>
                  <th className="py-2 pr-3 text-right">Qty</th>
                  <th className="py-2 pr-3 text-right">Unit Cost Ref</th>
                  <th className="py-2 text-right">Operational Value</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#E5E7EB]">
                {((valuationData?.items as Array<Record<string, unknown>>) ?? []).map((item, idx) => (
                  <tr key={idx}>
                    <td className="py-2 pr-3">{String(item.product_name)}</td>
                    <td className="py-2 pr-3">{String(item.location_name)}</td>
                    <td className="py-2 pr-3 text-right font-mono">{String(item.quantity)}</td>
                    <td className="py-2 pr-3 text-right font-mono">{String(item.unit_cost_ref)}</td>
                    <td className="py-2 text-right font-mono font-semibold">{String(item.operational_value)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </InqilabCard>
      ) : tab === "audit" && canReadAudit ? (
        <InqilabCard>
          <h2 className="mb-3 text-sm font-semibold text-[#111827]">Activity & Audit Log ({auditEvents.length})</h2>
          {auditEvents.length === 0 ? (
            <EmptyState title="No audit events" description="Inventory and procurement actions are logged here." />
          ) : (
            <ul className="space-y-1.5 text-xs">
              {auditEvents.map((ev) => (
                <li key={String(ev.id)} className="flex flex-wrap justify-between gap-2 rounded border border-[#E5E7EB] px-3 py-2">
                  <span>
                    <strong className="font-mono text-[#B91C1C]">{String(ev.event_type)}</strong> ·{" "}
                    {String(ev.entity_type)} #{String(ev.entity_id)} by {String(ev.actor)}
                  </span>
                  <span className="text-[#6B7280]">{ev.occurred_at ? String(ev.occurred_at).slice(0, 19) : ""}</span>
                </li>
              ))}
            </ul>
          )}
        </InqilabCard>
      ) : tab === "approvals" ? (
        <InqilabCard>
          <h2 className="mb-3 text-sm font-semibold text-[#111827]">Central Approval Queue ({queue.length})</h2>
          {queue.length === 0 ? (
            <EmptyState title="No pending approvals" description="All adjustments, transfers, requisitions, and POs are up to date." />
          ) : (
            <ul className="space-y-2 text-xs">
              {queue.map((item) => (
                <li key={`${item.kind}-${item.id}`} className="flex flex-wrap items-center justify-between gap-2 rounded border border-[#E5E7EB] px-3 py-2">
                  <span>
                    <strong className="font-mono text-[#B91C1C]">{String(item.ref)}</strong> ({String(item.kind)}) — by {String(item.requested_by)}
                  </span>
                  <InqilabStatusBadge status={String(item.state)} />
                </li>
              ))}
            </ul>
          )}
        </InqilabCard>
      ) : (
        <div className="space-y-6">
          {canManageSchedules && (
            <InqilabCard>
              <h2 className="mb-3 text-sm font-semibold text-[#111827]">Create Report Schedule</h2>
              <form onSubmit={handleCreateSchedule} className="grid grid-cols-1 gap-3 sm:grid-cols-5">
                <input type="text" required placeholder="Schedule name" aria-label="Schedule name" value={schedName} onChange={(e) => setSchedName(e.target.value)} className="rounded-lg border border-[#E5E7EB] px-3 py-2 text-sm" />
                <select aria-label="Schedule report" value={schedReport} onChange={(e) => setSchedReport(e.target.value)} className="rounded-lg border border-[#E5E7EB] bg-[#FFFFFF] px-3 py-2 text-sm">
                  {REPORT_OPTIONS.map((o) => (
                    <option key={o.key} value={o.key}>{o.label}</option>
                  ))}
                  <option value="operational-valuation">Operational Valuation</option>
                </select>
                <select aria-label="Schedule format" value={schedFormat} onChange={(e) => setSchedFormat(e.target.value as "csv" | "xlsx" | "pdf")} className="rounded-lg border border-[#E5E7EB] bg-[#FFFFFF] px-3 py-2 text-sm">
                  <option value="csv">CSV</option>
                  <option value="xlsx">XLSX</option>
                  <option value="pdf">PDF</option>
                </select>
                <select aria-label="Schedule frequency" value={schedFreq} onChange={(e) => setSchedFreq(e.target.value as "daily" | "weekly" | "monthly")} className="rounded-lg border border-[#E5E7EB] bg-[#FFFFFF] px-3 py-2 text-sm">
                  <option value="daily">Daily</option>
                  <option value="weekly">Weekly</option>
                  <option value="monthly">Monthly</option>
                </select>
                <InqilabButton type="submit">Save Schedule</InqilabButton>
              </form>
              <p className="mt-2 text-[11px] text-[#6B7280]">
                Schedules store validated configuration and idempotency keys. Automated cron delivery requires a dedicated background worker at deployment.
              </p>
            </InqilabCard>
          )}
          <InqilabCard>
            <h2 className="mb-3 text-sm font-semibold text-[#111827]">Configured Schedules ({schedules.length})</h2>
            {schedules.length === 0 ? (
              <EmptyState title="No schedules configured" description="Create a schedule above to define recurring report exports." />
            ) : (
              <ul className="space-y-2 text-xs">
                {schedules.map((s) => (
                  <li key={String(s.id)} className="flex flex-wrap items-center justify-between gap-2 rounded border border-[#E5E7EB] px-3 py-2">
                    <span>
                      <strong>{String(s.name)}</strong> — {String(s.report_key)} ({String(s.export_format).toUpperCase()}, {String(s.frequency)})
                    </span>
                    {canManageSchedules && (
                      <InqilabButton variant="outline" size="sm" onClick={() => void handleToggleSchedule(Number(s.id), Boolean(s.enabled))}>
                        {s.enabled ? "Disable" : "Enable"}
                      </InqilabButton>
                    )}
                  </li>
                ))}
              </ul>
            )}
          </InqilabCard>
        </div>
      )}
    </InqilabWorkspaceShell>
  );
}
