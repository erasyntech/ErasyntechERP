"use client";

import React, { useCallback, useEffect, useState } from "react";
import Image from "next/image";
import Link from "next/link";
import {
  Download,
  Image as ImageIcon,
  Link2,
  QrCode,
  ScanBarcode,
  ShieldCheck,
  Trash2,
  Upload,
} from "lucide-react";
import { AuthenticatedSvgImage } from "@/components/inqilab/AuthenticatedSvgImage";
import { useAuth } from "@/components/auth/AuthContext";
import {
  InqilabButton,
  InqilabCard,
  InqilabFeedbackBanner,
  InqilabStatusBadge,
} from "@/components/inqilab/InqilabPrimitives";
import { InqilabAssetLifecycleExtras } from "@/components/inqilab/InqilabAssetLifecycleExtras";
import { InqilabWorkspaceShell } from "@/components/inqilab/InqilabWorkspaceShell";
import { EmptyState, ErrorState, LoadingState } from "@/components/ui/States";
import { bffApi } from "@/lib/bff-client";

export function InqilabAssetDetailClient({ assetId }: { assetId: number }) {
  const { hasPermission } = useAuth();
  const isValidId = Number.isFinite(assetId) && assetId > 0;

  const [loading, setLoading] = useState(isValidId);
  const [error, setError] = useState<string | null>(
    isValidId ? null : "A valid asset ID is required."
  );
  const [success, setSuccess] = useState<string | null>(null);

  const [history, setHistory] = useState<Record<string, unknown> | null>(null);
  const [attachments, setAttachments] = useState<Array<Record<string, unknown>>>([]);
  const [uploadCategory, setUploadCategory] = useState("photo");
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [uploading, setUploading] = useState(false);

  const [warrantyStart, setWarrantyStart] = useState("");
  const [warrantyEnd, setWarrantyEnd] = useState("");
  const [warrantyProvider, setWarrantyProvider] = useState("");
  const [warrantyRef, setWarrantyRef] = useState("");
  const [warrantyNotes, setWarrantyNotes] = useState("");
  const [savingWarranty, setSavingWarranty] = useState(false);

  const [disposalMethod, setDisposalMethod] = useState<
    "scrap" | "donation" | "sale" | "lost" | "write_off" | "other"
  >("scrap");
  const [disposalReason, setDisposalReason] = useState("");
  const [disposalNotes, setDisposalNotes] = useState("");
  const [disposalDate, setDisposalDate] = useState("");
  const [disposing, setDisposing] = useState(false);
  const [exportingQr, setExportingQr] = useState(false);

  const canUpload = hasPermission("asset:attachment:upload");
  const canDelete = hasPermission("asset:attachment:delete");
  const canWriteAsset = hasPermission("asset:write");

  const load = useCallback(async () => {
    if (!Number.isFinite(assetId) || assetId <= 0) return;
    setLoading(true);
    setError(null);
    try {
      const [histRes, attRes] = await Promise.all([
        bffApi.inqilab.getAssetHistory(assetId),
        bffApi.inqilab.listAttachments(assetId, true),
      ]);
      setHistory(histRes);
      setAttachments(attRes.items);
      const loadedAsset = (histRes?.asset as Record<string, unknown> | undefined) ?? null;
      if (loadedAsset) {
        setWarrantyStart(loadedAsset.warranty_start_date ? String(loadedAsset.warranty_start_date) : "");
        setWarrantyEnd(loadedAsset.warranty_end_date ? String(loadedAsset.warranty_end_date) : "");
        setWarrantyProvider(loadedAsset.warranty_provider ? String(loadedAsset.warranty_provider) : "");
        setWarrantyRef(loadedAsset.warranty_reference ? String(loadedAsset.warranty_reference) : "");
        setWarrantyNotes(loadedAsset.warranty_notes ? String(loadedAsset.warranty_notes) : "");
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load asset details");
    } finally {
      setLoading(false);
    }
  }, [assetId]);

  useEffect(() => {
    if (!isValidId) return;
    let cancelled = false;
    Promise.resolve().then(() => {
      if (!cancelled) void load();
    });
    return () => {
      cancelled = true;
    };
  }, [isValidId, load]);

  const handleUpload = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedFile) return;
    setUploading(true);
    setError(null);
    setSuccess(null);
    try {
      const fd = new FormData();
      fd.append("file", selectedFile);
      fd.append("category", uploadCategory);
      await bffApi.inqilab.uploadAttachment(assetId, fd);
      setSelectedFile(null);
      setSuccess("Attachment uploaded securely to private storage.");
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Upload failed");
    } finally {
      setUploading(false);
    }
  };

  const handleSignedUrl = async (attId: number) => {
    setError(null);
    try {
      const res = await bffApi.inqilab.createSignedAttachmentUrl(attId, 60);
      setSuccess(`Signed URL issued (expires in ${res.expires_in}s).`);
      window.open(res.signed_url, "_blank", "noopener,noreferrer");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to issue signed URL");
    }
  };

  const handleDelete = async (attId: number, archiveOnly: boolean) => {
    setError(null);
    setSuccess(null);
    try {
      await bffApi.inqilab.deleteAttachment(attId, archiveOnly, archiveOnly ? undefined : "Removed via workspace");
      setSuccess(archiveOnly ? "Attachment archived." : "Attachment soft-deleted (audit retained).");
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to update attachment");
    }
  };

  const handleSaveWarranty = async (e: React.FormEvent) => {
    e.preventDefault();
    if (warrantyStart && warrantyEnd && warrantyEnd < warrantyStart) {
      setError("Warranty end date cannot be earlier than warranty start date.");
      return;
    }
    setSavingWarranty(true);
    setError(null);
    setSuccess(null);
    try {
      await bffApi.inqilab.updateAssetWarranty(assetId, {
        warranty_start_date: warrantyStart || null,
        warranty_end_date: warrantyEnd || null,
        warranty_provider: warrantyProvider.trim() || null,
        warranty_reference: warrantyRef.trim() || null,
        warranty_notes: warrantyNotes.trim() || null,
      });
      setSuccess("Warranty information saved.");
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to update warranty information");
    } finally {
      setSavingWarranty(false);
    }
  };

  const handleDispose = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!disposalReason.trim()) {
      setError("Disposal reason is required.");
      return;
    }
    setDisposing(true);
    setError(null);
    setSuccess(null);
    try {
      await bffApi.inqilab.disposeAsset(assetId, {
        disposal_method: disposalMethod,
        disposal_reason: disposalReason.trim(),
        disposal_notes: disposalNotes.trim() || null,
        disposal_date: disposalDate || null,
      });
      setDisposalReason("");
      setDisposalNotes("");
      setSuccess("Asset disposed (operational, non-GL). Audit record created.");
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to dispose asset");
    } finally {
      setDisposing(false);
    }
  };

  const handleDownloadQrLabelPdf = async () => {
    setExportingQr(true);
    setError(null);
    try {
      const blob = await bffApi.inqilab.exportQrLabelsPdf([assetId]);
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `${String(asset?.asset_code ?? `asset-${assetId}`)}-qr-label.pdf`;
      document.body.appendChild(a);
      a.click();
      a.remove();
      URL.revokeObjectURL(url);
      setSuccess("Printable QR label PDF downloaded.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to export QR label PDF");
    } finally {
      setExportingQr(false);
    }
  };

  const asset = (history?.asset as Record<string, unknown> | undefined) ?? null;
  const assignments = (history?.assignments as Array<Record<string, unknown>> | undefined) ?? [];
  const transfers = (history?.transfers as Array<Record<string, unknown>> | undefined) ?? [];
  const maintenance = (history?.maintenance as Array<Record<string, unknown>> | undefined) ?? [];
  const audits = (history?.audit_events as Array<Record<string, unknown>> | undefined) ?? [];
  const photos = attachments.filter((a) => a.category === "photo" && a.state === "active");

  return (
    <InqilabWorkspaceShell
      title={asset ? `${String(asset.asset_code)} — ${String(asset.name)}` : "Asset Details"}
      subtitle="Specifications, photo gallery, private attachments, and full audit timeline"
      actions={
        <Link href="/workspace/inqilab/assets">
          <InqilabButton variant="outline" size="sm">
            ← Back to Register
          </InqilabButton>
        </Link>
      }
    >
      <InqilabFeedbackBanner
        error={error}
        success={success}
        onClear={() => {
          setError(null);
          setSuccess(null);
        }}
      />

      {loading ? (
        <LoadingState label="Loading asset details..." />
      ) : error && !asset ? (
        <ErrorState
          description={error}
          onRetry={isValidId ? () => void load() : undefined}
        />
      ) : asset ? (
        <>
          <InqilabCard>
            <div className="flex flex-wrap items-start justify-between gap-4">
              <div>
                <p className="font-mono text-xs font-semibold text-[#B91C1C]">
                  {String(asset.asset_code)}
                </p>
                <h2 className="mt-1 text-xl font-bold text-[#111827]">
                  {String(asset.name)}
                </h2>
                <p className="mt-1 text-sm text-[#6B7280]">
                  Category:{" "}
                  {typeof asset.category === "object" && asset.category
                    ? String((asset.category as Record<string, unknown>).name)
                    : "—"}{" "}
                  · Location:{" "}
                  {typeof asset.location === "object" && asset.location
                    ? String((asset.location as Record<string, unknown>).name)
                    : "—"}
                </p>
              </div>
              <InqilabStatusBadge status={String(asset.status)} />
            </div>

            <dl className="mt-4 grid grid-cols-2 gap-4 border-t border-[#E5E7EB] pt-4 text-sm sm:grid-cols-4">
              <div>
                <dt className="text-xs text-[#6B7280]">Serial Number</dt>
                <dd className="font-mono text-xs font-medium">
                  {asset.serial_number ? String(asset.serial_number) : "—"}
                </dd>
              </div>
              <div>
                <dt className="text-xs text-[#6B7280]">Brand / Model</dt>
                <dd className="font-medium">
                  {[asset.brand, asset.model_name].filter(Boolean).join(" / ") || "—"}
                </dd>
              </div>
              <div>
                <dt className="text-xs text-[#6B7280]">Purchase Ref</dt>
                <dd className="font-medium">
                  {asset.purchase_reference ? String(asset.purchase_reference) : "—"}
                </dd>
              </div>
              <div>
                <dt className="text-xs text-[#6B7280]">Purchase Date</dt>
                <dd className="font-medium">
                  {asset.purchase_date ? String(asset.purchase_date) : "—"}
                </dd>
              </div>
            </dl>
          </InqilabCard>

          {/* QR Code, Barcode, Warranty & Disposal */}
          <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
            <InqilabCard>
              <div className="mb-3 flex items-center gap-2">
                <QrCode className="h-4 w-4 text-[#B91C1C]" aria-hidden="true" />
                <h2 className="text-sm font-semibold text-[#111827]">
                  Asset QR Code &amp; Barcode
                </h2>
              </div>
              <div className="flex flex-col items-center gap-3 rounded-lg border border-[#E5E7EB] bg-[#FFFFFF] p-4">
                <AuthenticatedSvgImage
                  url={bffApi.inqilab.assetQrUrl(assetId, "svg")}
                  alt={`QR code for ${String(asset.asset_code)}`}
                  className="h-36 w-36 object-contain"
                />
                <div className="w-full border-t border-[#E5E7EB] pt-3">
                  <div className="mb-1.5 flex items-center justify-center gap-1.5 text-[11px] font-medium text-[#374151]">
                    <ScanBarcode className="h-3.5 w-3.5 text-[#B91C1C]" aria-hidden="true" />
                    1D Barcode (Code 128)
                  </div>
                  <AuthenticatedSvgImage
                    url={bffApi.inqilab.assetBarcodeUrl(assetId, "svg")}
                    alt={`Barcode for ${String(asset.asset_code)}`}
                    className="mx-auto h-20 w-full max-w-[260px] object-contain"
                  />
                </div>
                <p className="font-mono text-xs font-semibold text-[#111827]">
                  {String(asset.asset_code)}
                </p>
                <div className="flex flex-wrap justify-center gap-2">
                  <a
                    href={bffApi.inqilab.assetQrUrl(assetId, "svg")}
                    download={`${String(asset.asset_code)}-qr.svg`}
                  >
                    <InqilabButton variant="outline" size="sm">
                      <Download className="h-3.5 w-3.5" aria-hidden="true" />
                      QR SVG
                    </InqilabButton>
                  </a>
                  <a
                    href={bffApi.inqilab.assetBarcodeUrl(assetId, "svg")}
                    download={`${String(asset.asset_code)}-barcode.svg`}
                  >
                    <InqilabButton variant="outline" size="sm">
                      <Download className="h-3.5 w-3.5" aria-hidden="true" />
                      Barcode SVG
                    </InqilabButton>
                  </a>
                  <InqilabButton
                    variant="outline"
                    size="sm"
                    disabled={exportingQr}
                    onClick={() => void handleDownloadQrLabelPdf()}
                  >
                    <Download className="h-3.5 w-3.5" aria-hidden="true" />
                    {exportingQr ? "Exporting..." : "Label PDF"}
                  </InqilabButton>
                </div>
                <p className="text-center text-[11px] text-[#6B7280]">
                  Encodes normalized asset code only.
                </p>
              </div>
            </InqilabCard>

            <InqilabCard>
              <div className="mb-3 flex items-center justify-between gap-2">
                <div className="flex items-center gap-2">
                  <ShieldCheck className="h-4 w-4 text-[#B91C1C]" aria-hidden="true" />
                  <h2 className="text-sm font-semibold text-[#111827]">
                    Warranty Information
                  </h2>
                </div>
                <InqilabStatusBadge
                  status={String(asset.warranty_status ?? "none")}
                />
              </div>

              {canWriteAsset && String(asset.status) !== "disposed" ? (
                <form onSubmit={handleSaveWarranty} className="space-y-2.5 text-xs">
                  <div className="grid grid-cols-1 gap-2 sm:grid-cols-2">
                    <label className="block">
                      <span className="text-[#6B7280]">Start Date</span>
                      <input
                        type="date"
                        value={warrantyStart}
                        onChange={(e) => setWarrantyStart(e.target.value)}
                        className="mt-1 w-full rounded border border-[#E5E7EB] px-2 py-1.5"
                      />
                    </label>
                    <label className="block">
                      <span className="text-[#6B7280]">End Date</span>
                      <input
                        type="date"
                        value={warrantyEnd}
                        onChange={(e) => setWarrantyEnd(e.target.value)}
                        className="mt-1 w-full rounded border border-[#E5E7EB] px-2 py-1.5"
                      />
                    </label>
                  </div>
                  <label className="block">
                    <span className="text-[#6B7280]">Provider</span>
                    <input
                      type="text"
                      maxLength={200}
                      value={warrantyProvider}
                      onChange={(e) => setWarrantyProvider(e.target.value)}
                      placeholder="Vendor / Manufacturer"
                      className="mt-1 w-full rounded border border-[#E5E7EB] px-2 py-1.5"
                    />
                  </label>
                  <label className="block">
                    <span className="text-[#6B7280]">Reference</span>
                    <input
                      type="text"
                      maxLength={128}
                      value={warrantyRef}
                      onChange={(e) => setWarrantyRef(e.target.value)}
                      placeholder="Warranty card / policy no."
                      className="mt-1 w-full rounded border border-[#E5E7EB] px-2 py-1.5"
                    />
                  </label>
                  <label className="block">
                    <span className="text-[#6B7280]">Notes</span>
                    <textarea
                      rows={2}
                      maxLength={2000}
                      value={warrantyNotes}
                      onChange={(e) => setWarrantyNotes(e.target.value)}
                      className="mt-1 w-full rounded border border-[#E5E7EB] px-2 py-1.5"
                    />
                  </label>
                  <InqilabButton type="submit" size="sm" disabled={savingWarranty}>
                    {savingWarranty ? "Saving..." : "Save Warranty"}
                  </InqilabButton>
                </form>
              ) : (
                <dl className="space-y-2 text-xs">
                  <div className="flex justify-between gap-2">
                    <dt className="text-[#6B7280]">Provider</dt>
                    <dd className="font-medium text-[#111827]">
                      {asset.warranty_provider ? String(asset.warranty_provider) : "—"}
                    </dd>
                  </div>
                  <div className="flex justify-between gap-2">
                    <dt className="text-[#6B7280]">Start / End</dt>
                    <dd className="font-medium text-[#111827]">
                      {asset.warranty_start_date ? String(asset.warranty_start_date) : "—"} →{" "}
                      {asset.warranty_end_date ? String(asset.warranty_end_date) : "—"}
                    </dd>
                  </div>
                  <div className="flex justify-between gap-2">
                    <dt className="text-[#6B7280]">Reference</dt>
                    <dd className="font-mono text-[#111827]">
                      {asset.warranty_reference ? String(asset.warranty_reference) : "—"}
                    </dd>
                  </div>
                  {asset.warranty_notes ? (
                    <p className="rounded border border-[#E5E7EB] bg-[#F9FAFB] p-2 text-[#4B5563]">
                      {String(asset.warranty_notes)}
                    </p>
                  ) : null}
                </dl>
              )}
            </InqilabCard>

            <InqilabCard>
              <h2 className="mb-3 text-sm font-semibold text-[#111827]">
                Asset Disposal (Operational / Non-GL)
              </h2>
              {String(asset.status) === "disposed" ? (
                <dl className="space-y-2 text-xs">
                  <div className="flex justify-between gap-2">
                    <dt className="text-[#6B7280]">Method</dt>
                    <dd className="font-medium text-[#111827]">
                      {asset.disposal_method ? String(asset.disposal_method) : "—"}
                    </dd>
                  </div>
                  <div className="flex justify-between gap-2">
                    <dt className="text-[#6B7280]">Date</dt>
                    <dd className="font-medium text-[#111827]">
                      {asset.disposal_date ? String(asset.disposal_date) : "—"}
                    </dd>
                  </div>
                  <div className="flex justify-between gap-2">
                    <dt className="text-[#6B7280]">Disposed By</dt>
                    <dd className="truncate font-medium text-[#111827]">
                      {asset.disposed_by ? String(asset.disposed_by) : "—"}
                    </dd>
                  </div>
                  <div>
                    <dt className="text-[#6B7280]">Reason</dt>
                    <dd className="mt-1 rounded border border-[#E5E7EB] bg-[#F9FAFB] p-2 text-[#111827]">
                      {asset.disposal_reason ? String(asset.disposal_reason) : "—"}
                    </dd>
                  </div>
                  {asset.disposal_notes ? (
                    <p className="text-[#4B5563]">{String(asset.disposal_notes)}</p>
                  ) : null}
                </dl>
              ) : canWriteAsset &&
                (String(asset.status) === "registered" || String(asset.status) === "retired") ? (
                <form onSubmit={handleDispose} className="space-y-2.5 text-xs">
                  <label className="block">
                    <span className="text-[#6B7280]">Method</span>
                    <select
                      value={disposalMethod}
                      onChange={(e) =>
                        setDisposalMethod(
                          e.target.value as
                            | "scrap"
                            | "donation"
                            | "sale"
                            | "lost"
                            | "write_off"
                            | "other"
                        )
                      }
                      className="mt-1 w-full rounded border border-[#E5E7EB] px-2 py-1.5"
                    >
                      <option value="scrap">Scrap</option>
                      <option value="donation">Donation</option>
                      <option value="sale">Sale</option>
                      <option value="lost">Lost / Missing</option>
                      <option value="write_off">Operational Write-Off (Non-GL)</option>
                      <option value="other">Other</option>
                    </select>
                  </label>
                  <label className="block">
                    <span className="text-[#6B7280]">Disposal Date</span>
                    <input
                      type="date"
                      value={disposalDate}
                      onChange={(e) => setDisposalDate(e.target.value)}
                      className="mt-1 w-full rounded border border-[#E5E7EB] px-2 py-1.5"
                    />
                  </label>
                  <label className="block">
                    <span className="text-[#6B7280]">Reason *</span>
                    <input
                      type="text"
                      required
                      maxLength={1000}
                      value={disposalReason}
                      onChange={(e) => setDisposalReason(e.target.value)}
                      placeholder="Required disposal reason"
                      className="mt-1 w-full rounded border border-[#E5E7EB] px-2 py-1.5"
                    />
                  </label>
                  <label className="block">
                    <span className="text-[#6B7280]">Notes</span>
                    <textarea
                      rows={2}
                      maxLength={2000}
                      value={disposalNotes}
                      onChange={(e) => setDisposalNotes(e.target.value)}
                      className="mt-1 w-full rounded border border-[#E5E7EB] px-2 py-1.5"
                    />
                  </label>
                  <InqilabButton type="submit" size="sm" disabled={disposing}>
                    {disposing ? "Disposing..." : "Dispose Asset"}
                  </InqilabButton>
                  <p className="text-[11px] text-[#6B7280]">
                    Financial write-offs and GL postings remain excluded (OD-04).
                  </p>
                </form>
              ) : (
                <p className="text-xs text-[#6B7280]">
                  {canWriteAsset
                    ? "Active assets must be retired before operational disposal."
                    : "Read-only view. Only authorized managers can dispose assets."}
                </p>
              )}
            </InqilabCard>
          </div>

          {/* Asset Photo Gallery */}
          <InqilabCard>
            <div className="mb-4 flex items-center gap-2">
              <ImageIcon className="h-4 w-4 text-[#B91C1C]" aria-hidden="true" />
              <h2 className="text-sm font-semibold text-[#111827]">
                Asset Photo Gallery ({photos.length})
              </h2>
            </div>
            {photos.length === 0 ? (
              <EmptyState
                title="No active asset photos"
                description="Upload an image with category 'Asset Photograph' below."
              />
            ) : (
              <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 md:grid-cols-3 lg:grid-cols-4">
                {photos.map((p) => (
                  <div
                    key={String(p.id)}
                    className="overflow-hidden rounded-lg border border-[#E5E7EB] bg-[#F9FAFB]"
                  >
                    <Image
                      src={bffApi.inqilab.downloadAttachmentUrl(Number(p.id))}
                      alt={String(p.original_filename)}
                      width={320}
                      height={160}
                      unoptimized
                      className="h-40 w-full object-cover"
                    />
                    <div className="flex items-center justify-between gap-2 bg-[#FFFFFF] p-2.5 text-xs">
                      <span className="truncate font-medium text-[#111827]">
                        {String(p.original_filename)}
                      </span>
                      <a
                        href={bffApi.inqilab.downloadAttachmentUrl(Number(p.id))}
                        className="font-medium text-[#B91C1C] hover:underline"
                      >
                        Download
                      </a>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </InqilabCard>

          {/* Attachments Upload & List */}
          <InqilabCard>
            <h2 className="mb-3 text-sm font-semibold text-[#111827]">
              Private Attachments ({attachments.length})
            </h2>
            {canUpload && (
              <form
                onSubmit={handleUpload}
                className="mb-5 flex flex-wrap items-center gap-3 rounded-lg border border-[#E5E7EB] bg-[#F9FAFB] p-3"
              >
                <select
                  aria-label="Attachment category"
                  value={uploadCategory}
                  onChange={(e) => setUploadCategory(e.target.value)}
                  className="rounded-lg border border-[#E5E7EB] bg-[#FFFFFF] px-3 py-2 text-sm"
                >
                  <option value="photo">Asset Photograph</option>
                  <option value="supporting_document">Supporting Document</option>
                  <option value="purchase_invoice">Purchase Invoice</option>
                  <option value="maintenance_attachment">Maintenance Attachment</option>
                </select>
                <input
                  type="file"
                  required
                  aria-label="Select file to upload"
                  onChange={(e) => setSelectedFile(e.target.files?.[0] ?? null)}
                  className="text-sm text-[#111827]"
                />
                <InqilabButton type="submit" isLoading={uploading} disabled={!selectedFile}>
                  <Upload className="h-4 w-4" aria-hidden="true" />
                  Upload File
                </InqilabButton>
              </form>
            )}

            {attachments.length === 0 ? (
              <EmptyState
                title="No attachments"
                description="Upload photos, supporting documents, or purchase invoices."
              />
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-left text-sm">
                  <thead>
                    <tr className="border-b border-[#E5E7EB] text-xs uppercase text-[#6B7280]">
                      <th className="py-2 pr-3">Filename</th>
                      <th className="py-2 pr-3">Category</th>
                      <th className="py-2 pr-3">Size</th>
                      <th className="py-2 pr-3">State</th>
                      <th className="py-2">Actions</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[#E5E7EB]">
                    {attachments.map((att) => (
                      <tr key={String(att.id)}>
                        <td className="py-2 pr-3 font-medium">
                          {String(att.original_filename)}
                        </td>
                        <td className="py-2 pr-3 text-xs text-[#6B7280]">
                          {String(att.category).replace(/_/g, " ")}
                        </td>
                        <td className="py-2 pr-3 text-xs text-[#6B7280]">
                          {String(att.file_size)} B
                        </td>
                        <td className="py-2 pr-3">
                          <InqilabStatusBadge status={String(att.state)} />
                        </td>
                        <td className="py-2">
                          <div className="flex flex-wrap gap-1.5">
                            {att.state !== "deleted" && (
                              <a href={bffApi.inqilab.downloadAttachmentUrl(Number(att.id))}>
                                <InqilabButton variant="outline" size="sm">
                                  <Download className="h-3.5 w-3.5" aria-hidden="true" />
                                  Download
                                </InqilabButton>
                              </a>
                            )}
                            {att.state === "active" && (
                              <InqilabButton
                                variant="outline"
                                size="sm"
                                onClick={() => void handleSignedUrl(Number(att.id))}
                              >
                                <Link2 className="h-3.5 w-3.5" aria-hidden="true" />
                                Signed URL
                              </InqilabButton>
                            )}
                            {canDelete && att.state === "active" && (
                              <InqilabButton
                                variant="outline"
                                size="sm"
                                onClick={() => void handleDelete(Number(att.id), true)}
                              >
                                Archive
                              </InqilabButton>
                            )}
                            {canDelete && att.state !== "deleted" && (
                              <InqilabButton
                                variant="danger"
                                size="sm"
                                onClick={() => void handleDelete(Number(att.id), false)}
                              >
                                <Trash2 className="h-3.5 w-3.5" aria-hidden="true" />
                                Delete
                              </InqilabButton>
                            )}
                          </div>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </InqilabCard>

          {/* Lifecycle & Audit Timeline */}
          <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
            <InqilabCard>
              <h2 className="mb-3 text-sm font-semibold text-[#111827]">
                Assignments ({assignments.length}) · Transfers ({transfers.length}) · Maintenance ({maintenance.length})
              </h2>
              <div className="space-y-2 text-xs text-[#6B7280]">
                {assignments.slice(0, 5).map((a) => (
                  <div key={`a-${a.id}`} className="flex items-center justify-between rounded border border-[#E5E7EB] p-2">
                    <span>
                      Assignment to{" "}
                      <strong className="text-[#111827]">
                        {String((a.employee as Record<string, unknown>)?.name ?? "—")}
                      </strong>{" "}
                      ({String(a.effective_date)})
                    </span>
                    <InqilabStatusBadge status={String(a.state)} />
                  </div>
                ))}
                {transfers.slice(0, 5).map((t) => (
                  <div key={`t-${t.id}`} className="flex items-center justify-between rounded border border-[#E5E7EB] p-2">
                    <span>
                      Transfer ({String(t.transfer_type)}) on {String(t.effective_date)}
                    </span>
                    <InqilabStatusBadge status={String(t.state)} />
                  </div>
                ))}
                {maintenance.slice(0, 5).map((m) => (
                  <div key={`m-${m.id}`} className="flex items-center justify-between rounded border border-[#E5E7EB] p-2">
                    <span>
                      Maintenance: <strong className="text-[#111827]">{String(m.title)}</strong>
                    </span>
                    <InqilabStatusBadge status={String(m.state)} />
                  </div>
                ))}
              </div>
            </InqilabCard>

            <InqilabCard>
              <h2 className="mb-3 text-sm font-semibold text-[#111827]">
                Audit Events ({audits.length})
              </h2>
              {audits.length === 0 ? (
                <EmptyState title="No audit events" description="Actions on this asset are logged here." />
              ) : (
                <ul className="space-y-2 text-xs">
                  {audits.slice(0, 12).map((ev) => (
                    <li
                      key={String(ev.id)}
                      className="flex items-center justify-between rounded border border-[#E5E7EB] px-3 py-2"
                    >
                      <span>
                        <span className="font-mono font-semibold text-[#B91C1C]">
                          {String(ev.event_type)}
                        </span>{" "}
                        by {String(ev.actor)}
                      </span>
                      <span className="text-[#6B7280]">
                        {ev.occurred_at ? String(ev.occurred_at).slice(0, 19) : ""}
                      </span>
                    </li>
                  ))}
                </ul>
              )}
            </InqilabCard>
          </div>
          {isValidId && <InqilabAssetLifecycleExtras assetId={assetId} />}
        </>
      ) : null}
    </InqilabWorkspaceShell>
  );
}
