"use client";

import React, { useCallback, useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { AlertTriangle, CheckCircle2, Eye, FileText, Globe, Plus, ShieldAlert } from "lucide-react";
import { PageHeader } from "@/components/layout/PageHeader";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/Card";
import {
  bffApi,
  type AdminCmsPageDto,
  type CmsAuditEventDto,
  type CmsLocalizationItemDto,
} from "@/lib/bff-client";

function formatDhakaTime(utcIso: string | null): string {
  if (!utcIso) return "Immediate";
  try {
    return new Intl.DateTimeFormat("en-GB", {
      timeZone: "Asia/Dhaka",
      dateStyle: "medium",
      timeStyle: "short",
    }).format(new Date(utcIso)) + " (Asia/Dhaka)";
  } catch {
    return utcIso;
  }
}

function statusTone(status: AdminCmsPageDto["status"]): "neutral" | "warning" | "info" | "success" | "danger" {
  if (status === "PUBLISHED") return "success";
  if (status === "APPROVED") return "info";
  if (status === "IN_REVIEW") return "warning";
  if (status === "ARCHIVED") return "danger";
  return "neutral";
}

export function CmsAdminClient({
  platformPermissions = [],
}: {
  platformPermissions?: string[];
} = {}) {
  const permSet = new Set(platformPermissions);
  const canPreview = permSet.has("cms:preview:create");
  const canWriteDraft = permSet.has("cms:page:write");
  const canSubmitReview = permSet.has("cms:page:submit_review");
  const canReview = permSet.has("cms:page:review");
  const canPublish = permSet.has("cms:page:publish");
  const canEmergencyUnpublish = permSet.has("cms:page:emergency_unpublish");

  const router = useRouter();
  const [pages, setPages] = useState<AdminCmsPageDto[]>([]);
  const [locItems, setLocItems] = useState<CmsLocalizationItemDto[]>([]);
  const [auditItems, setAuditItems] = useState<CmsAuditEventDto[]>([]);
  const [activeTab, setActiveTab] = useState<"pages" | "queue" | "localization" | "audit">("pages");
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [previewingPageId, setPreviewingPageId] = useState<string | null>(null);
  const [confirmDeletePage, setConfirmDeletePage] = useState<AdminCmsPageDto | null>(null);
  const [deletingPageId, setDeletingPageId] = useState<string | null>(null);
  const [rejectingPage, setRejectingPage] = useState<AdminCmsPageDto | null>(null);
  const [rejectReason, setRejectReason] = useState("");
  const [submittingReject, setSubmittingReject] = useState(false);

  const [newSlug, setNewSlug] = useState("");
  const [newTitle, setNewTitle] = useState("");
  const [newBody, setNewBody] = useState("");

  const loadAll = useCallback(async () => {
    try {
      setError(null);
      const [pRes, lRes] = await Promise.all([
        bffApi.cms.listPages(),
        bffApi.cms.localizationCompleteness(),
      ]);
      setPages(pRes.items);
      setLocItems(lRes.items);
      try {
        const aRes = await bffApi.cms.listAudit();
        setAuditItems(aRes.items);
      } catch {
        setAuditItems([]);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load CMS data");
    }
  }, []);

  useEffect(() => {
    let cancelled = false;
    Promise.all([bffApi.cms.listPages(), bffApi.cms.localizationCompleteness()])
      .then(async ([pRes, lRes]) => {
        if (cancelled) return;
        setPages(pRes.items);
        setLocItems(lRes.items);
        try {
          const aRes = await bffApi.cms.listAudit();
          if (!cancelled) setAuditItems(aRes.items);
        } catch {
          if (!cancelled) setAuditItems([]);
        }
      })
      .catch((err) => {
        if (!cancelled) {
          setError(err instanceof Error ? err.message : "Failed to load CMS data");
        }
      });
    return () => {
      cancelled = true;
    };
  }, []);

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newSlug.trim() || !newTitle.trim()) return;
    try {
      await bffApi.cms.createPage({
        page_type: "standard",
        slug: newSlug.trim(),
        title_en: newTitle.trim(),
        blocks: [{ type: "paragraph", text: newBody.trim() || newTitle.trim() }],
      });
      setNewSlug("");
      setNewTitle("");
      setNewBody("");
      setNotice("Draft page created.");
      await loadAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Create failed");
    }
  };

  const handlePreview = async (pageId: string) => {
    setError(null);
    setNotice(null);
    setPreviewingPageId(pageId);

    // Open synchronously in the click handler so popup blockers allow the new tab.
    let previewWindow: Window | null = null;
    if (typeof window !== "undefined" && typeof window.open === "function") {
      try {
        previewWindow = window.open("about:blank", "_blank");
        if (previewWindow) {
          previewWindow.opener = null;
        }
      } catch {
        previewWindow = null;
      }
    }

    try {
      const tok = await bffApi.cms.createPreviewToken(pageId);
      if (!tok?.token) {
        throw new Error("Preview token was not returned by the server");
      }
      const previewUrl = `/preview?token=${encodeURIComponent(tok.token)}&locale=en-US`;
      setNotice(`Single-use preview token issued (expires ${formatDhakaTime(tok.expires_at)}).`);

      if (previewWindow && !previewWindow.closed) {
        if (typeof previewWindow.location?.replace === "function") {
          previewWindow.location.replace(previewUrl);
        } else {
          previewWindow.location.href = previewUrl;
        }
      } else {
        // Fallback to same-tab navigation if a popup blocker prevented opening a new tab.
        router.push(previewUrl);
      }
    } catch (err) {
      if (previewWindow && !previewWindow.closed) {
        previewWindow.close();
      }
      setError(err instanceof Error ? err.message : "Preview token failed");
    } finally {
      setPreviewingPageId(null);
    }
  };

  const handleEmergencyUnpublish = async (pageId: string) => {
    try {
      await bffApi.cms.emergencyUnpublish(pageId, "Admin emergency unpublish");
      setNotice("Page emergency-unpublished and added to revocation blocklist.");
      await loadAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Emergency unpublish failed");
    }
  };

  return (
    <div className="mx-auto max-w-6xl space-y-6 p-6">
      <PageHeader
        title="CMS Administration"
        description="Manage website pages, bilingual localization (en-US / bn-BD), publishing queue, and audit trail."
        breadcrumbs={[
          { label: "Admin", href: "/admin" },
          { label: "CMS" },
        ]}
      />

      {error && (
        <div className="flex items-center gap-2 rounded-lg border border-red-300 bg-red-50 px-4 py-3 text-sm text-red-800 dark:border-red-800 dark:bg-red-950/40 dark:text-red-200">
          <AlertTriangle className="h-4 w-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}
      {notice && (
        <div className="flex items-center gap-2 rounded-lg border border-teal-300 bg-teal-50 px-4 py-3 text-sm text-teal-900 dark:border-teal-800 dark:bg-teal-950/40 dark:text-teal-200">
          <CheckCircle2 className="h-4 w-4 shrink-0" />
          <span>{notice}</span>
        </div>
      )}

      <div className="flex flex-wrap gap-2 border-b border-slate-200 pb-3 dark:border-slate-800">
        {(
          [
            ["pages", "Website Pages"],
            ["queue", "Publishing Queue"],
            ["localization", "Localization Manager"],
            ["audit", "Audit Log"],
          ] as const
        ).map(([id, label]) => (
          <Button
            key={id}
            size="sm"
            variant={activeTab === id ? "primary" : "outline"}
            onClick={() => setActiveTab(id)}
          >
            {label}
          </Button>
        ))}
      </div>

      {activeTab === "pages" && (
        <div className="space-y-6">
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2 text-base">
                <Plus className="h-4 w-4" /> Create Draft Page
              </CardTitle>
            </CardHeader>
            <CardContent>
              <form onSubmit={handleCreate} className="grid grid-cols-1 gap-3 sm:grid-cols-4">
                <input
                  className="rounded-lg border border-slate-300 px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-900"
                  placeholder="Slug (e.g. about-us)"
                  value={newSlug}
                  onChange={(e) => setNewSlug(e.target.value)}
                />
                <input
                  className="rounded-lg border border-slate-300 px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-900"
                  placeholder="English Title"
                  value={newTitle}
                  onChange={(e) => setNewTitle(e.target.value)}
                />
                <input
                  className="rounded-lg border border-slate-300 px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-900"
                  placeholder="Initial content block"
                  value={newBody}
                  onChange={(e) => setNewBody(e.target.value)}
                />
                <Button type="submit" size="sm">Save Draft</Button>
              </form>
            </CardContent>
          </Card>

          {pages.length === 0 ? (
            <Card>
              <CardContent className="py-10 text-center text-sm text-slate-500">
                <FileText className="mx-auto mb-2 h-8 w-8 text-slate-400" />
                No website pages created yet. Create your first draft page above.
              </CardContent>
            </Card>
          ) : (
            <div className="space-y-3">
              {pages.map((p) => (
                <Card key={p.id}>
                  <CardContent className="flex flex-wrap items-center justify-between gap-4 py-4">
                    <div>
                      <div className="flex items-center gap-2">
                        <span className="font-medium text-slate-900 dark:text-white">
                          {p.translations["en-US"]?.title ?? p.slug}
                        </span>
                        <Badge tone={statusTone(p.status)}>{p.status}</Badge>
                        <span className="text-xs text-slate-500">v{p.version}</span>
                      </div>
                      <p className="text-xs text-slate-500">
                        /en/{p.slug} · Scheduled: {formatDhakaTime(p.scheduled_publish_at)}
                      </p>
                    </div>
                    <div className="flex flex-wrap gap-2">
                      {canPreview && (
                        <Button
                          size="sm"
                          variant="outline"
                          disabled={previewingPageId === p.id}
                          onClick={() => handlePreview(p.id)}
                        >
                          <Eye className="mr-1 h-3.5 w-3.5" />{" "}
                          {previewingPageId === p.id ? "Opening..." : "Preview"}
                        </Button>
                      )}
                      {p.status === "DRAFT" && (canSubmitReview || canWriteDraft) && (
                        <>
                          {canSubmitReview && (
                            <Button size="sm" onClick={() => bffApi.cms.submitReview(p.id).then(loadAll)}>
                              Submit Review
                            </Button>
                          )}
                          {canWriteDraft && (
                            <Button
                              size="sm"
                              variant="outline"
                              disabled={deletingPageId === p.id}
                              onClick={() => setConfirmDeletePage(p)}
                              className="border-red-300 text-red-700 hover:bg-red-50 dark:border-red-800 dark:text-red-300"
                            >
                              {deletingPageId === p.id ? "Deleting..." : "Delete Draft"}
                            </Button>
                          )}
                        </>
                      )}
                      {p.status === "IN_REVIEW" && canReview && (
                        <>
                          <Button size="sm" onClick={() => bffApi.cms.approvePage(p.id).then(loadAll)}>
                            Approve
                          </Button>
                          <Button
                            size="sm"
                            variant="outline"
                            onClick={() => {
                              setRejectingPage(p);
                              setRejectReason("");
                            }}
                            className="border-red-300 text-red-700 hover:bg-red-50 dark:border-red-800 dark:text-red-300"
                          >
                            Reject
                          </Button>
                        </>
                      )}
                      {p.status === "APPROVED" && canPublish && (
                        <Button size="sm" onClick={() => bffApi.cms.publishPage(p.id).then(loadAll)}>
                          Publish
                        </Button>
                      )}
                      {p.status === "PUBLISHED" && canEmergencyUnpublish && (
                        <Button size="sm" variant="outline" onClick={() => handleEmergencyUnpublish(p.id)}>
                          <ShieldAlert className="mr-1 h-3.5 w-3.5 text-red-600" /> Emergency Unpublish
                        </Button>
                      )}
                    </div>
                  </CardContent>
                </Card>
              ))}
            </div>
          )}
        </div>
      )}

      {confirmDeletePage && (
        <div
          role="dialog"
          aria-modal="true"
          aria-labelledby="delete-draft-dialog-title"
          className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4"
        >
          <Card className="w-full max-w-md">
            <CardHeader>
              <CardTitle id="delete-draft-dialog-title" className="text-base">
                Delete Draft?
              </CardTitle>
            </CardHeader>
            <CardContent className="space-y-4">
              <p className="text-sm text-slate-600 dark:text-slate-300">
                The draft{" "}
                <strong className="text-slate-900 dark:text-white">
                  {confirmDeletePage.translations["en-US"]?.title ?? confirmDeletePage.slug}
                </strong>{" "}
                will be safely archived (soft-deleted). Revision history and audit logs will be preserved.
              </p>
              <div className="flex justify-end gap-2">
                <Button
                  size="sm"
                  variant="outline"
                  disabled={deletingPageId !== null}
                  onClick={() => setConfirmDeletePage(null)}
                >
                  Cancel
                </Button>
                <Button
                  size="sm"
                  disabled={deletingPageId !== null}
                  className="bg-red-600 text-white hover:bg-red-700"
                  onClick={async () => {
                    const target = confirmDeletePage;
                    setDeletingPageId(target.id);
                    setError(null);
                    setNotice(null);
                    try {
                      await bffApi.cms.deleteDraft(target.id);
                      setConfirmDeletePage(null);
                      setNotice(
                        `Draft "${target.translations["en-US"]?.title ?? target.slug}" deleted.`
                      );
                      await loadAll();
                    } catch (err) {
                      setError(
                        err instanceof Error ? err.message : "Failed to delete draft"
                      );
                    } finally {
                      setDeletingPageId(null);
                    }
                  }}
                >
                  {deletingPageId === confirmDeletePage.id ? "Deleting..." : "Delete Draft"}
                </Button>
              </div>
            </CardContent>
          </Card>
        </div>
      )}

      {rejectingPage && (
        <div
          role="dialog"
          aria-modal="true"
          aria-labelledby="reject-page-dialog-title"
          className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4"
        >
          <Card className="w-full max-w-md">
            <CardHeader>
              <CardTitle id="reject-page-dialog-title" className="text-base">
                Reject Page & Return to Draft
              </CardTitle>
            </CardHeader>
            <CardContent className="space-y-4">
              <p className="text-sm text-slate-600 dark:text-slate-300">
                Provide a reason for returning{" "}
                <strong className="text-slate-900 dark:text-white">
                  {rejectingPage.translations["en-US"]?.title ?? rejectingPage.slug}
                </strong>{" "}
                to DRAFT.
              </p>
              <textarea
                rows={3}
                value={rejectReason}
                onChange={(e) => setRejectReason(e.target.value)}
                placeholder="Required rejection reason..."
                aria-label="Rejection reason"
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-900"
              />
              <div className="flex justify-end gap-2">
                <Button
                  size="sm"
                  variant="outline"
                  disabled={submittingReject}
                  onClick={() => {
                    setRejectingPage(null);
                    setRejectReason("");
                  }}
                >
                  Cancel
                </Button>
                <Button
                  size="sm"
                  disabled={submittingReject || !rejectReason.trim()}
                  className="bg-red-600 text-white hover:bg-red-700"
                  onClick={async () => {
                    if (!rejectReason.trim()) return;
                    const target = rejectingPage;
                    setSubmittingReject(true);
                    setError(null);
                    setNotice(null);
                    try {
                      await bffApi.cms.rejectPage(target.id, rejectReason.trim());
                      setRejectingPage(null);
                      setRejectReason("");
                      setNotice(
                        `Page "${target.translations["en-US"]?.title ?? target.slug}" rejected and returned to DRAFT.`
                      );
                      await loadAll();
                    } catch (err) {
                      setError(
                        err instanceof Error ? err.message : "Failed to reject page"
                      );
                    } finally {
                      setSubmittingReject(false);
                    }
                  }}
                >
                  {submittingReject ? "Rejecting..." : "Confirm Reject"}
                </Button>
              </div>
            </CardContent>
          </Card>
        </div>
      )}

      {activeTab === "queue" && (
        <Card>
          <CardContent className="py-6">
            {pages.filter((p) => p.status === "IN_REVIEW" || p.status === "APPROVED").length === 0 ? (
              <p className="text-center text-sm text-slate-500">
                All caught up — no content revisions awaiting review or publication.
              </p>
            ) : (
              <ul className="space-y-2 text-sm">
                {pages
                  .filter((p) => p.status === "IN_REVIEW" || p.status === "APPROVED")
                  .map((p) => (
                    <li key={p.id} className="flex items-center justify-between border-b pb-2 dark:border-slate-800">
                      <span>{p.slug}</span>
                      <Badge tone={statusTone(p.status)}>{p.status}</Badge>
                    </li>
                  ))}
              </ul>
            )}
          </CardContent>
        </Card>
      )}

      {activeTab === "localization" && (
        <Card>
          <CardContent className="py-6">
            {locItems.length === 0 ? (
              <p className="text-center text-sm text-slate-500">
                <Globe className="mx-auto mb-2 h-6 w-6 text-slate-400" />
                No localization entries tracked yet.
              </p>
            ) : (
              <div className="space-y-2 text-sm">
                {locItems.map((item) => (
                  <div key={item.page_id} className="flex items-center justify-between border-b pb-2 dark:border-slate-800">
                    <span>{item.slug}</span>
                    <span>
                      bn-BD: {item.bn_completeness_pct}% ({item.bn_status}) ·{" "}
                      {item.bangla_approved ? "Bangla Approved" : "Awaiting Bangla Review"}
                    </span>
                  </div>
                ))}
              </div>
            )}
          </CardContent>
        </Card>
      )}

      {activeTab === "audit" && (
        <Card>
          <CardContent className="py-6">
            {auditItems.length === 0 ? (
              <p className="text-center text-sm text-slate-500">No CMS audit events recorded or insufficient audit permission.</p>
            ) : (
              <div className="space-y-2 text-xs">
                {auditItems.map((ev) => (
                  <div key={ev.id} className="flex items-center justify-between border-b pb-2 dark:border-slate-800">
                    <span>
                      {ev.event_type} · {ev.actor_id} ({ev.actor_role}) → {ev.outcome}
                    </span>
                    <span className="text-slate-500">{formatDhakaTime(ev.created_at)}</span>
                  </div>
                ))}
              </div>
            )}
          </CardContent>
        </Card>
      )}
    </div>
  );
}
