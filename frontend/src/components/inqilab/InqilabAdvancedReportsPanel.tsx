"use client";

import React, { useCallback, useEffect, useState } from "react";
import { Download } from "lucide-react";
import { useAuth } from "@/components/auth/AuthContext";
import {
  InqilabButton,
  InqilabCard,
  InqilabFeedbackBanner,
} from "@/components/inqilab/InqilabPrimitives";
import { EmptyState } from "@/components/ui/States";
import { bffApi } from "@/lib/bff-client";

const ADV_KEYS = [
  { key: "stock_valuation", label: "Stock Valuation" },
  { key: "reorder_alerts", label: "Reorder Alerts" },
  { key: "expiry_alerts", label: "Expiry Alerts" },
  { key: "purchase_orders", label: "Purchase Orders" },
  { key: "disposals", label: "Disposals" },
  { key: "inspections", label: "Inspections" },
  { key: "activity_logs", label: "Activity Logs" },
] as const;

export function InqilabAdvancedReportsPanel() {
  const { hasPermission } = useAuth();
  const canExport = hasPermission("asset:report:export");
  const canSchedule = hasPermission("report:schedule");

  const [advKey, setAdvKey] = useState<string>("stock_valuation");
  const [advData, setAdvData] = useState<Record<string, unknown> | null>(null);
  const [schedules, setSchedules] = useState<Array<Record<string, unknown>>>([]);
  const [schedName, setSchedName] = useState("");
  const [schedFreq, setSchedFreq] = useState<"daily" | "weekly" | "monthly">("weekly");
  const [schedFmt, setSchedFmt] = useState<"csv" | "xlsx" | "pdf">("pdf");
  const [schedRecip, setSchedRecip] = useState("");
  const [msg, setMsg] = useState<string | null>(null);
  const [err, setErr] = useState<string | null>(null);

  const loadAdv = useCallback(async () => {
    try {
      const r = await bffApi.inqilabExpansion.getAdvancedReport(advKey);
      setAdvData(r);
      if (canSchedule) {
        const s = await bffApi.inqilabExpansion.listReportSchedules();
        setSchedules(s.items);
      }
    } catch (e) {
      setErr(e instanceof Error ? e.message : "Failed to load advanced report");
    }
  }, [advKey, canSchedule]);

  useEffect(() => {
    let cancelled = false;
    Promise.resolve().then(() => {
      if (!cancelled) void loadAdv();
    });
    return () => {
      cancelled = true;
    };
  }, [loadAdv]);

  const headers = (advData?.headers as string[] | undefined) ?? [];
  const items = (advData?.items as Array<Record<string, unknown>> | undefined) ?? [];

  return (
    <div className="space-y-6 pt-4">
      <InqilabFeedbackBanner error={err} success={msg} onClear={() => { setErr(null); setMsg(null); }} />

      <InqilabCard>
        <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
          <div>
            <h2 className="text-sm font-semibold text-[#111827]">
              Advanced Inventory Reports &amp; Operational Valuation
            </h2>
            <p className="text-xs text-[#6B7280]">
              Operational only — strictly excludes financial depreciation and GL/accounting entries.
            </p>
          </div>
          {canExport && (
            <div className="flex flex-wrap gap-2">
              <a href={bffApi.inqilabExpansion.exportAdvancedReportUrl(advKey, "csv")}>
                <InqilabButton variant="outline" size="sm"><Download className="h-3.5 w-3.5" aria-hidden="true" /> CSV</InqilabButton>
              </a>
              <a href={bffApi.inqilabExpansion.exportAdvancedReportUrl(advKey, "xlsx")}>
                <InqilabButton variant="outline" size="sm"><Download className="h-3.5 w-3.5" aria-hidden="true" /> Excel</InqilabButton>
              </a>
              <a href={bffApi.inqilabExpansion.exportAdvancedReportUrl(advKey, "pdf")}>
                <InqilabButton size="sm"><Download className="h-3.5 w-3.5" aria-hidden="true" /> PDF</InqilabButton>
              </a>
            </div>
          )}
        </div>

        <div className="mb-4 flex flex-wrap gap-2">
          {ADV_KEYS.map((k) => (
            <InqilabButton
              key={k.key}
              size="sm"
              variant={advKey === k.key ? "primary" : "outline"}
              onClick={() => setAdvKey(k.key)}
            >
              {k.label}
            </InqilabButton>
          ))}
        </div>

        {items.length === 0 ? (
          <EmptyState title="No records" description="No rows matched this operational report." />
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead>
                <tr className="border-b text-xs uppercase text-[#6B7280]">
                  {headers.map((h) => <th key={h} className="py-2 pr-3">{h}</th>)}
                </tr>
              </thead>
              <tbody className="divide-y">
                {items.map((row, idx) => (
                  <tr key={idx}>
                    {headers.map((h) => <td key={h} className="py-2 pr-3 text-xs">{String(row[h] ?? "—")}</td>)}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </InqilabCard>

      {canSchedule && (
        <InqilabCard>
          <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
            <div>
              <h2 className="text-sm font-semibold text-[#111827]">
                Scheduled Reports ({schedules.length}) — Externally Triggered
              </h2>
              <p className="text-xs text-[#6B7280]">
                Executed via external scheduler calling <code className="font-mono">POST /api/v1/reports/schedules/run-due</code>. No email delivery provider is configured.
              </p>
            </div>
            <InqilabButton
              size="sm"
              variant="outline"
              onClick={() => {
                bffApi.inqilabExpansion
                  .runDueReportSchedules()
                  .then((r) => {
                    const ex = Array.isArray(r.executed) ? r.executed.length : 0;
                    const sk = Array.isArray(r.skipped) ? r.skipped.length : 0;
                    setMsg(`Due schedules processed: ${ex} executed, ${sk} skipped.`);
                    return loadAdv();
                  })
                  .catch((ex) => setErr(ex instanceof Error ? ex.message : "Failed to run due schedules"));
              }}
            >
              Run Due Schedules
            </InqilabButton>
          </div>
          <form
            onSubmit={(e) => {
              e.preventDefault();
              bffApi.inqilabExpansion
                .createReportSchedule({
                  name: schedName,
                  report_key: advKey,
                  export_format: schedFmt,
                  frequency: schedFreq,
                  recipients: schedRecip || null,
                })
                .then(() => {
                  setSchedName("");
                  setSchedRecip("");
                  setMsg("Scheduled report created.");
                  return loadAdv();
                })
                .catch((ex) => setErr(ex instanceof Error ? ex.message : "Failed to save schedule"));
            }}
            className="mb-4 flex flex-wrap gap-3"
          >
            <input required placeholder="Schedule name" value={schedName} onChange={(e) => setSchedName(e.target.value)} className="rounded-lg border px-3 py-2 text-sm" />
            <select value={schedFreq} onChange={(e) => setSchedFreq(e.target.value as "daily" | "weekly" | "monthly")} className="rounded-lg border px-3 py-2 text-sm">
              <option value="daily">Daily</option>
              <option value="weekly">Weekly</option>
              <option value="monthly">Monthly</option>
            </select>
            <select value={schedFmt} onChange={(e) => setSchedFmt(e.target.value as "csv" | "xlsx" | "pdf")} className="rounded-lg border px-3 py-2 text-sm">
              <option value="pdf">PDF</option>
              <option value="xlsx">Excel (XLSX)</option>
              <option value="csv">CSV</option>
            </select>
            <input placeholder="Recipients (comma-separated)" value={schedRecip} onChange={(e) => setSchedRecip(e.target.value)} className="rounded-lg border px-3 py-2 text-sm" />
            <InqilabButton type="submit">Add Schedule</InqilabButton>
          </form>

          {schedules.length > 0 && (
            <div className="space-y-2">
              {schedules.map((s) => (
                <div key={String(s.id)} className="flex flex-wrap items-center justify-between gap-2 rounded border p-2 text-xs">
                  <span>
                    <strong>{String(s.name)}</strong> · {String(s.report_key)} · {String(s.frequency)} ({String(s.export_format).toUpperCase()})
                    {s.last_status ? ` · ${String(s.last_status)}` : ""}
                  </span>
                  <InqilabButton
                    size="sm"
                    variant="outline"
                    onClick={() => {
                      bffApi.inqilabExpansion
                        .runReportSchedule(Number(s.id))
                        .then(() => { setMsg("Schedule executed."); return loadAdv(); })
                        .catch((ex) => setErr(ex instanceof Error ? ex.message : "Run failed"));
                    }}
                  >
                    Run Now
                  </InqilabButton>
                </div>
              ))}
            </div>
          )}
        </InqilabCard>
      )}
    </div>
  );
}
