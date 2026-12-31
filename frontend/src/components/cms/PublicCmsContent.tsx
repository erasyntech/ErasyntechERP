"use client";

import React, { useEffect, useState } from "react";
import { useLocale } from "@/components/i18n/LocaleProvider";
import type { PublicCmsPageDto } from "@/lib/bff-client";
import { CmsBlockRenderer } from "@/components/cms/CmsBlockRenderer";
import { PublicShell } from "@/components/layout/PublicShell";

/**
 * Renders the published CMS revision for `slug` when one exists; otherwise
 * renders the supplied fallback (the page's existing built-in UI). Published
 * CMS content therefore always wins over hardcoded copy — the fallback is
 * only a pre-seeding safety net, never an override.
 */
export function PublicCmsContent({
  slug,
  fallback,
  withShell = false,
}: {
  slug: string;
  fallback: React.ReactNode;
  /** Wrap the CMS branch in PublicShell (for pages outside the (public) group, e.g. home). */
  withShell?: boolean;
}) {
  const { locale } = useLocale();
  const [page, setPage] = useState<PublicCmsPageDto | null>(null);

  useEffect(() => {
    let cancelled = false;
    fetch(`/api/v1/public/cms/pages/${encodeURIComponent(slug)}?locale=${encodeURIComponent(locale)}`, {
      credentials: "include",
    })
      .then(async (res) => {
        if (cancelled) return;
        if (!res.ok) return;
        const payload = (await res.json()) as PublicCmsPageDto | { redirect: true; to_slug: string };
        if ("redirect" in payload && payload.redirect) return;
        setPage(payload as PublicCmsPageDto);
      })
      .catch(() => {
        /* built-in fallback remains rendered */
      });
    return () => {
      cancelled = true;
    };
  }, [locale, slug]);

  if (!page) {
    return <>{fallback}</>;
  }

  const article = (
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
  return withShell ? <PublicShell>{article}</PublicShell> : article;
}
