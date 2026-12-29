"use client";

import React, { useCallback, useEffect, useState } from "react";
import { Mail, RefreshCw } from "lucide-react";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/Card";
import { bffFetch, BffApiError } from "@/lib/bff-client";

export type ContactEnquiryStatus = "new" | "in_review" | "resolved" | "spam";

export interface ContactEnquiryItem {
  id: string;
  name: string;
  email: string;
  company: string | null;
  subject: string;
  message: string;
  status: ContactEnquiryStatus;
  reviewed_by: string | null;
  created_at: string;
  updated_at: string;
}

const STATUS_OPTIONS: Array<{ value: "" | ContactEnquiryStatus; label: string }> = [
  { value: "", label: "All" },
  { value: "new", label: "New" },
  { value: "in_review", label: "In Review" },
  { value: "resolved", label: "Resolved" },
  { value: "spam", label: "Spam" },
];

const PAGE_SIZE = 10;

function statusTone(status: ContactEnquiryStatus): "info" | "warning" | "success" | "danger" {
  if (status === "resolved") return "success";
  if (status === "in_review") return "warning";
  if (status === "spam") return "danger";
  return "info";
}

export function ContactEnquiriesPanel() {
  const [items, setItems] = useState<ContactEnquiryItem[]>([]);
  const [total, setTotal] = useState(0);
  const [statusFilter, setStatusFilter] = useState<"" | ContactEnquiryStatus>("");
  const [offset, setOffset] = useState(0);
  const [selected, setSelected] = useState<ContactEnquiryItem | null>(null);
  const [loading, setLoading] = useState(true);
  const [updatingId, setUpdatingId] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const params = new URLSearchParams({
        offset: String(offset),
        limit: String(PAGE_SIZE),
      });
      if (statusFilter) params.set("status", statusFilter);
      const data = await bffFetch<{ items: ContactEnquiryItem[]; total: number }>(
        `/api/v1/admin/contact-enquiries?${params.toString()}`
      );
      setItems(data.items ?? []);
      setTotal(data.total ?? 0);
    } catch (err) {
      if (err instanceof BffApiError && err.status === 403) {
        setError("403 Forbidden: Super Admin access is required to view contact enquiries.");
      } else if (err instanceof BffApiError && err.status === 401) {
        setError("Authentication required. Please sign in again.");
      } else {
        setError("Unable to load contact enquiries right now.");
      }
    } finally {
      setLoading(false);
    }
  }, [offset, statusFilter]);

  useEffect(() => {
    let cancelled = false;
    const params = new URLSearchParams({
      offset: String(offset),
      limit: String(PAGE_SIZE),
    });
    if (statusFilter) params.set("status", statusFilter);
    void (async () => {
      try {
        const data = await bffFetch<{ items: ContactEnquiryItem[]; total: number }>(
          `/api/v1/admin/contact-enquiries?${params.toString()}`
        );
        if (cancelled) return;
        setItems(data.items ?? []);
        setTotal(data.total ?? 0);
        setError(null);
      } catch (err) {
        if (cancelled) return;
        if (err instanceof BffApiError && err.status === 403) {
          setError("403 Forbidden: Super Admin access is required to view contact enquiries.");
        } else if (err instanceof BffApiError && err.status === 401) {
          setError("Authentication required. Please sign in again.");
        } else {
          setError("Unable to load contact enquiries right now.");
        }
      } finally {
        if (!cancelled) setLoading(false);
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [offset, statusFilter]);

  const handleStatusUpdate = async (id: string, nextStatus: ContactEnquiryStatus) => {
    setUpdatingId(id);
    setError(null);
    setNotice(null);
    try {
      const updated = await bffFetch<ContactEnquiryItem>(
        `/api/v1/admin/contact-enquiries/${encodeURIComponent(id)}`,
        {
          method: "PATCH",
          body: JSON.stringify({ status: nextStatus }),
        }
      );
      setItems((prev) => prev.map((it) => (it.id === id ? updated : it)));
      if (selected?.id === id) setSelected(updated);
      setNotice(`Enquiry status updated to ${nextStatus.replace("_", " ")}.`);
    } catch (err) {
      if (err instanceof BffApiError && err.status === 403) {
        setError("403 Forbidden: You do not have permission to update enquiries.");
      } else {
        setError("Failed to update enquiry status.");
      }
    } finally {
      setUpdatingId(null);
    }
  };

  return (
    <Card>
      <CardHeader className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <CardTitle className="flex items-center gap-2 text-base">
          <Mail className="h-4 w-4 text-teal-600" aria-hidden="true" />
          Contact Enquiries
        </CardTitle>
        <div className="flex flex-wrap items-center gap-2">
          <div className="flex flex-wrap gap-1" role="group" aria-label="Filter enquiries by status">
            {STATUS_OPTIONS.map((opt) => (
              <Button
                key={opt.label}
                size="sm"
                variant={statusFilter === opt.value ? "primary" : "outline"}
                onClick={() => {
                  setOffset(0);
                  setStatusFilter(opt.value);
                }}
              >
                {opt.label}
              </Button>
            ))}
          </div>
          <Button size="sm" variant="outline" onClick={() => void load()} aria-label="Refresh enquiries">
            <RefreshCw className="h-3.5 w-3.5" aria-hidden="true" />
          </Button>
        </div>
      </CardHeader>
      <CardContent className="space-y-4">
        {notice && (
          <div role="status" className="rounded-lg border border-emerald-200 bg-emerald-50 p-3 text-sm text-emerald-800 dark:border-emerald-800 dark:bg-emerald-950/40 dark:text-emerald-300">
            {notice}
          </div>
        )}
        {error && (
          <div role="alert" className="rounded-lg border border-red-200 bg-red-50 p-3 text-sm text-red-700 dark:border-red-800 dark:bg-red-950/40 dark:text-red-300">
            {error}
          </div>
        )}
        {loading ? (
          <p className="py-6 text-center text-sm text-slate-500">Loading enquiries...</p>
        ) : items.length === 0 ? (
          <p className="py-6 text-center text-sm text-slate-500">No contact enquiries found.</p>
        ) : (
          <div className="space-y-3">
            {items.map((item) => (
              <div
                key={item.id}
                className="flex flex-col gap-3 rounded-lg border border-slate-200 p-4 sm:flex-row sm:items-center sm:justify-between dark:border-slate-800"
              >
                <div className="min-w-0 space-y-1">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="font-medium text-slate-900 dark:text-white">{item.subject}</span>
                    <Badge tone={statusTone(item.status)}>{item.status.replace("_", " ")}</Badge>
                  </div>
                  <p className="text-xs text-slate-500">
                    {item.name} ({item.email}){item.company ? ` · ${item.company}` : ""} ·{" "}
                    {item.created_at.slice(0, 10)}
                  </p>
                </div>
                <div className="flex flex-wrap items-center gap-2">
                  <Button size="sm" variant="outline" onClick={() => setSelected(item)}>
                    View
                  </Button>
                  <select
                    aria-label={`Update status for ${item.subject}`}
                    value={item.status}
                    disabled={updatingId === item.id}
                    onChange={(e) => void handleStatusUpdate(item.id, e.target.value as ContactEnquiryStatus)}
                    className="rounded-lg border border-slate-300 px-2 py-1.5 text-xs dark:border-slate-700 dark:bg-slate-900"
                  >
                    <option value="new">New</option>
                    <option value="in_review">In Review</option>
                    <option value="resolved">Resolved</option>
                    <option value="spam">Spam</option>
                  </select>
                </div>
              </div>
            ))}
          </div>
        )}

        {total > PAGE_SIZE && (
          <div className="flex items-center justify-between border-t border-slate-200 pt-3 text-xs text-slate-500 dark:border-slate-800">
            <span>
              Showing {offset + 1}–{Math.min(offset + PAGE_SIZE, total)} of {total}
            </span>
            <div className="flex gap-2">
              <Button
                size="sm"
                variant="outline"
                disabled={offset === 0}
                onClick={() => setOffset(Math.max(0, offset - PAGE_SIZE))}
              >
                Previous
              </Button>
              <Button
                size="sm"
                variant="outline"
                disabled={offset + PAGE_SIZE >= total}
                onClick={() => setOffset(offset + PAGE_SIZE)}
              >
                Next
              </Button>
            </div>
          </div>
        )}

        {selected && (
          <div
            role="dialog"
            aria-modal="true"
            aria-label="Enquiry Detail"
            className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4"
          >
            <Card className="w-full max-w-lg">
              <CardHeader>
                <CardTitle className="text-base">{selected.subject}</CardTitle>
              </CardHeader>
              <CardContent className="space-y-3 text-sm">
                <p className="text-slate-600 dark:text-slate-300">
                  <strong>From:</strong> {selected.name} ({selected.email})
                  {selected.company ? ` — ${selected.company}` : ""}
                </p>
                <p className="whitespace-pre-wrap rounded-lg border border-slate-200 bg-slate-50 p-3 dark:border-slate-800 dark:bg-slate-900">
                  {selected.message}
                </p>
                <div className="flex justify-end">
                  <Button size="sm" variant="outline" onClick={() => setSelected(null)}>
                    Close
                  </Button>
                </div>
              </CardContent>
            </Card>
          </div>
        )}
      </CardContent>
    </Card>
  );
}
