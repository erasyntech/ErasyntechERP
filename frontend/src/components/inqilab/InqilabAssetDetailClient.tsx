"use client";

import React, { useCallback, useEffect, useState } from "react";
import Image from "next/image";
import Link from "next/link";
import { Download, Image as ImageIcon, Link2, Trash2, Upload } from "lucide-react";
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

  const canUpload = hasPermission("asset:attachment:upload");
  const canDelete = hasPermission("asset:attachment:delete");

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
