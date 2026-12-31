"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { CmsBlockRenderer } from "@/components/cms/CmsBlockRenderer";

type PreviewPage = { title?: string; blocks?: Array<Record<string, unknown>>; locale?: string };

/**
 * Static-hosting preview renderer: exchanges the single-use preview token
 * through the Pages Functions proxy (the exchange endpoint treats the token
 * itself as the credential and marks it consumed server-side).
 */
export function PublicPreviewClient() {
  const [params] = useState(() => {
    if (typeof window === "undefined") return { token: "", locale: "en-US" };
    const p = new URLSearchParams(window.location.search);
    return { token: p.get("token") ?? "", locale: p.get("locale") ?? "en-US" };
  });
  const [state, setState] = useState<"loading" | "ready" | "error">(params.token ? "loading" : "error");
  const [detail, setDetail] = useState(params.token ? "" : "Missing Preview Token");
  const [page, setPage] = useState<PreviewPage | null>(null);

  useEffect(() => {
    if (!params.token) return;
    let cancelled = false;
    fetch("/api/v1/admin/cms/preview/exchange", {
      method: "POST",
      credentials: "include",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ token: params.token, locale: params.locale }),
    })
      .then(async (res) => {
        if (cancelled) return;
        const payload = (await res.json().catch(() => ({}))) as Record<string, unknown>;
        if (!res.ok) {
          setDetail(
            res.status === 410
              ? "Already Used — this single-use preview link was already consumed."
              : res.status === 401
                ? "Expired or Invalid preview token."
                : String(payload.detail ?? "Preview unavailable.")
          );
          setState("error");
          return;
        }
        setPage(payload as PreviewPage);
        setState("ready");
      })
      .catch(() => {
        if (!cancelled) {
          setDetail("Preview unavailable.");
          setState("error");
        }
      });
    return () => {
      cancelled = true;
    };
  }, [params.locale, params.token]);

  if (state === "loading") {
    return (
      <article className="mx-auto max-w-4xl px-4 py-12">
        <p className="text-sm text-slate-500">Loading preview…</p>
      </article>
    );
  }
  if (state === "error" || !page) {
    return (
      <article className="mx-auto max-w-2xl px-4 py-16 text-center">
        <h1 className="text-lg font-semibold">Preview Unavailable</h1>
        <p className="mt-2 text-sm text-slate-500">{detail}</p>
        <Link href="/admin/cms" className="mt-4 inline-block text-sm font-medium underline">
          Back to CMS Admin
        </Link>
      </article>
    );
  }

  return (
    <article className="mx-auto max-w-4xl space-y-6 px-4 py-12 sm:px-6 lg:px-8">
      <div className="rounded-lg border border-amber-300 bg-amber-50 px-4 py-3 text-sm text-amber-950 dark:border-amber-800 dark:bg-amber-950/40 dark:text-amber-100">
        Single-Use CMS Preview · Locale: {page.locale ?? ""}
      </div>
      <header>
        <h1 className="text-3xl font-bold tracking-tight text-slate-900 dark:text-white">{page.title || "Untitled Preview"}</h1>
      </header>
      <CmsBlockRenderer blocks={Array.isArray(page.blocks) ? page.blocks : []} />
    </article>
  );
}
