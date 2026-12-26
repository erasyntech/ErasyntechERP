"use client";

import React, { useCallback, useEffect, useState } from "react";
import { useAuth } from "@/components/auth/AuthContext";
import {
  InqilabButton,
  InqilabCard,
  InqilabFeedbackBanner,
  InqilabStatusBadge,
} from "@/components/inqilab/InqilabPrimitives";
import { bffApi } from "@/lib/bff-client";

export function InqilabAssetLifecycleExtras({ assetId }: { assetId: number }) {
  const { hasPermission } = useAuth();
  const canInspect = hasPermission("asset:inspect");
  const canWriteAsset = hasPermission("asset:write");
  const canDispose = hasPermission("asset:dispose:request");

  const [qr, setQr] = useState<{ qr_token: string; asset_code: string; name: string; qr_data_uri: string; barcode_data_uri: string } | null>(null);
  const [wProvider, setWProvider] = useState("");
  const [wStart, setWStart] = useState("");
  const [wEnd, setWEnd] = useState("");
  const [wTerms, setWTerms] = useState("");
  const [wStatus, setWStatus] = useState<string>("none");
  const [inspections, setInspections] = useState<Array<Record<string, unknown>>>([]);
  const [inspector, setInspector] = useState("");
  const [rating, setRating] = useState<"good" | "fair" | "poor" | "damaged">("good");
  const [findings, setFindings] = useState("");

  const [dispType, setDispType] = useState<"disposal" | "write_off" | "scrapped" | "donation">("disposal");
  const [dispReason, setDispReason] = useState("");
  const [msg, setMsg] = useState<string | null>(null);
  const [err, setErr] = useState<string | null>(null);

  const today = new Date().toISOString().slice(0, 10);

  const load = useCallback(async () => {
    if (!Number.isFinite(assetId) || assetId <= 0) return;
    try {
      const [assetRes, qRes, iRes] = await Promise.all([
        bffApi.inqilab.getAsset(assetId),
        bffApi.inqilabExpansion.getAssetQr(assetId),
        bffApi.inqilabExpansion.listInspections(assetId),
      ]);
      setWProvider(typeof assetRes.warranty_provider === "string" ? assetRes.warranty_provider : "");
      setWStart(typeof assetRes.warranty_start_date === "string" ? assetRes.warranty_start_date : "");
      setWEnd(typeof assetRes.warranty_end_date === "string" ? assetRes.warranty_end_date : "");
      setWTerms(typeof assetRes.warranty_terms === "string" ? assetRes.warranty_terms : "");
      setWStatus(typeof assetRes.warranty_status === "string" ? assetRes.warranty_status : "none");
      setQr(qRes);
      setInspections(iRes.items);
    } catch {
      // Non-fatal if extension models aren't migrated on legacy DB
    }
  }, [assetId]);

  useEffect(() => {
    let cancelled = false;
    Promise.resolve().then(() => {
      if (!cancelled) void load();
    });
    return () => {
      cancelled = true;
    };
  }, [load]);

  return (
    <div className="space-y-6">
      <InqilabFeedbackBanner error={err} success={msg} onClear={() => { setErr(null); setMsg(null); }} />

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        {qr && (
          <InqilabCard>
            <div className="mb-3 flex items-center justify-between">
              <h2 className="text-sm font-semibold text-[#111827]">QR Code &amp; Printable Label</h2>
              <InqilabButton size="sm" variant="outline" onClick={() => window.print()}>
                Print Label
              </InqilabButton>
            </div>
            <div className="flex flex-col items-center gap-2 rounded-lg border border-dashed border-[#E5E7EB] p-4 text-center">
              <p className="text-xs font-semibold">{qr.asset_code} — {qr.name}</p>
              {/* eslint-disable-next-line @next/next/no-img-element */}
              <img src={qr.qr_data_uri} alt={`QR Code ${qr.qr_token}`} className="h-36 w-36" />
              {/* eslint-disable-next-line @next/next/no-img-element */}
              <img src={qr.barcode_data_uri} alt={`Barcode ${qr.asset_code}`} className="h-16 max-w-full" />
              <p className="font-mono text-[11px] text-[#6B7280]">Opaque token: {qr.qr_token}</p>
            </div>
          </InqilabCard>
        )}

        <InqilabCard>
          <h2 className="mb-3 text-sm font-semibold text-[#111827]">
            Asset Inspections ({inspections.length})
          </h2>
          {canInspect && (
            <form
              onSubmit={(e) => {
                e.preventDefault();
                bffApi.inqilabExpansion
                  .createInspection(assetId, {
                    inspection_date: today,
                    inspector_name: inspector,
                    condition_rating: rating,
                    findings: findings || null,
                  })
                  .then(() => {
                    setInspector("");
                    setFindings("");
                    setMsg("Inspection recorded.");
                    return load();
                  })
                  .catch((ex) => setErr(ex instanceof Error ? ex.message : "Failed to record inspection"));
              }}
              className="mb-4 grid grid-cols-1 gap-2 sm:grid-cols-2"
            >
              <input required placeholder="Inspector name" value={inspector} onChange={(e) => setInspector(e.target.value)} className="rounded-lg border px-3 py-1.5 text-sm" />
              <select value={rating} onChange={(e) => setRating(e.target.value as "good" | "fair" | "poor" | "damaged")} className="rounded-lg border px-3 py-1.5 text-sm">
                <option value="good">Good</option>
                <option value="fair">Fair</option>
                <option value="poor">Poor</option>
                <option value="damaged">Damaged</option>
              </select>
              <input placeholder="Findings / notes" value={findings} onChange={(e) => setFindings(e.target.value)} className="rounded-lg border px-3 py-1.5 text-sm sm:col-span-2" />
              <InqilabButton type="submit" size="sm" className="sm:col-span-2">Record Inspection</InqilabButton>
            </form>
          )}
          <div className="space-y-2 text-xs">
            {inspections.map((i) => (
              <div key={String(i.id)} className="flex items-center justify-between rounded border p-2">
                <span><strong>{String(i.inspector_name)}</strong> · {String(i.inspection_date)} {i.findings ? `— ${String(i.findings)}` : ""}</span>
                <InqilabStatusBadge status={String(i.condition_rating)} />
              </div>
            ))}
          </div>
        </InqilabCard>
      </div>

      {canWriteAsset && (
        <InqilabCard>
          <div className="mb-3 flex items-center justify-between gap-2">
            <h2 className="text-sm font-semibold text-[#111827]">Warranty Tracking</h2>
            <InqilabStatusBadge status={wStatus} />
          </div>
          <form
            onSubmit={(e) => {
              e.preventDefault();
              bffApi.inqilabExpansion
                .updateAssetWarranty(assetId, {
                  warranty_provider: wProvider || null,
                  warranty_start_date: wStart || null,
                  warranty_end_date: wEnd || null,
                  warranty_terms: wTerms || null,
                })
                .then((updated) => {
                  setWStatus(typeof updated.warranty_status === "string" ? updated.warranty_status : "none");
                  setMsg("Warranty updated.");
                  return load();
                })
                .catch((ex) => setErr(ex instanceof Error ? ex.message : "Failed to update warranty"));
            }}
            className="grid grid-cols-1 gap-2 sm:grid-cols-2 lg:grid-cols-4"
          >
            <input placeholder="Warranty provider" value={wProvider} onChange={(e) => setWProvider(e.target.value)} className="rounded-lg border px-3 py-1.5 text-sm" />
            <input type="date" aria-label="Warranty start date" value={wStart} onChange={(e) => setWStart(e.target.value)} className="rounded-lg border px-3 py-1.5 text-sm" />
            <input type="date" aria-label="Warranty end date" value={wEnd} onChange={(e) => setWEnd(e.target.value)} className="rounded-lg border px-3 py-1.5 text-sm" />
            <input placeholder="Terms / coverage notes" value={wTerms} onChange={(e) => setWTerms(e.target.value)} className="rounded-lg border px-3 py-1.5 text-sm" />
            <InqilabButton type="submit" size="sm" className="sm:col-span-2 lg:col-span-4">Save Warranty</InqilabButton>
          </form>
        </InqilabCard>
      )}

      {canDispose && (
        <InqilabCard>
          <h2 className="mb-2 text-sm font-semibold text-[#111827]">Request Disposal / Write-off</h2>
          <p className="mb-3 text-xs text-[#6B7280]">Requires approval workflow before marking asset disposed (operational only — no GL/depreciation).</p>
          <form
            onSubmit={(e) => {
              e.preventDefault();
              bffApi.inqilabExpansion
                .createDisposal({
                  asset_id: assetId,
                  disposal_type: dispType,
                  request_date: today,
                  reason: dispReason,
                })
                .then(() => { setDispReason(""); setMsg("Disposal request submitted for approval."); })
                .catch((ex) => setErr(ex instanceof Error ? ex.message : "Failed to submit disposal"));
            }}
            className="flex flex-wrap gap-3"
          >
            <select value={dispType} onChange={(e) => setDispType(e.target.value as "disposal" | "write_off" | "scrapped" | "donation")} className="rounded-lg border px-3 py-2 text-sm">
              <option value="disposal">Disposal</option>
              <option value="write_off">Write-off</option>
              <option value="scrapped">Scrapped</option>
              <option value="donation">Donation</option>
            </select>
            <input required placeholder="Reason for disposal / write-off" value={dispReason} onChange={(e) => setDispReason(e.target.value)} className="flex-1 rounded-lg border px-3 py-2 text-sm" />
            <InqilabButton type="submit" size="sm">Request Disposal</InqilabButton>
          </form>
        </InqilabCard>
      )}
    </div>
  );
}
