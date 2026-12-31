"use client";

import React, { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import type { PublicCmsPageDto } from "@/lib/bff-client";
import { CmsBlockRenderer } from "@/components/cms/CmsBlockRenderer";

/**
 * Static-hosting (Cloudflare Pages) delivery for published CMS pages under
 * /en/* and /bn/*. The SSR deployment keeps using LocalizedCmsPageView with
 * server metadata; this client shell is staged only into the static export
 * (see scripts/build-static.mjs) and reads the published revision from the
 * public BFF API through the Pages Functions proxy. Drafts are never
 * reachable here: the public API only returns published revisions.
 */
export function PublicCmsDelivery({ urlLocale }: { urlLocale: "en" | "bn" }) {
  const router = useRouter();
  const [slug] = useState(() => {
    if (typeof window === "undefined") return "";
    const parts = window.location.pathname.split("/").filter(Boolean);
    return parts.length > 1 ? parts[parts.length - 1] : "";
  });
  const [page, setPage] = useState<PublicCmsPageDto | null>(null);
  const [state, setState] = useState<"loading" | "ready" | "not-found" | "error">(slug ? "loading" : "not-found");

  useEffect(() => {
    if (!slug) return;
    let cancelled = false;
    const locale = urlLocale === "bn" ? "bn-BD" : "en-US";
    fetch(`/api/v1/public/cms/pages/${encodeURIComponent(slug)}?locale=${encodeURIComponent(locale)}`, {
      credentials: "include",
    })
      .then(async (res) => {
        if (cancelled) return;
        if (!res.ok) {
          setState("not-found");
          return;
        }
        const payload = (await res.json()) as PublicCmsPageDto | { redirect: true; to_slug: string };
        if ("redirect" in payload && payload.redirect) {
          router.replace(`/${urlLocale}/${payload.to_slug}`);
          return;
        }
        const data = payload as PublicCmsPageDto;
        document.title = data.seo_title || data.title;
        setPage(data);
        setState("ready");
      })
      .catch(() => {
        if (!cancelled) setState("error");
      });
    return () => {
      cancelled = true;
    };
  }, [router, slug, urlLocale]);

  if (state === "loading") {
    return (
      <article className="mx-auto max-w-4xl px-4 py-12 sm:px-6 lg:px-8">
        <p className="text-sm text-slate-500">Loading…</p>
      </article>
    );
  }
  if (state === "not-found") {
    return (
      <article className="mx-auto max-w-4xl px-4 py-12 sm:px-6 lg:px-8">
        <h1 className="text-2xl font-bold">404 — This page could not be found.</h1>
      </article>
    );
  }
  if (state === "error" || !page) {
    return (
      <article className="mx-auto max-w-4xl px-4 py-12 sm:px-6 lg:px-8">
        <h1 className="text-2xl font-bold">Content temporarily unavailable.</h1>
        <p className="mt-2 text-sm text-slate-500">Please refresh in a moment.</p>
      </article>
    );
  }

  return (
    <article className="mx-auto max-w-4xl space-y-6 px-4 py-12 sm:px-6 lg:px-8">
      {page.fallback_locale_used && (
        <div className="rounded-lg border border-amber-300 bg-amber-50 px-4 py-3 text-sm text-amber-900 dark:border-amber-800 dark:bg-amber-950/40 dark:text-amber-200">
          This page is currently shown in English while the Bengali translation is being reviewed.
        </div>
      )}
      <header className="space-y-2">
        <h1 className="text-3xl font-bold tracking-tight text-slate-900 dark:text-white">{page.title}</h1>
        {page.excerpt ? <p className="text-base text-slate-600 dark:text-slate-300">{page.excerpt}</p> : null}
      </header>
      <CmsBlockRenderer blocks={page.blocks} />
    </article>
  );
}
