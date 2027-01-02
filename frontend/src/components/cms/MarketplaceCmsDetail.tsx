"use client";

import React, { useEffect, useState } from "react";
import { MARKETPLACE_MODULES } from "@/lib/demo-data";
import { useLocale } from "@/components/i18n/LocaleProvider";
import type { PublicCmsPageDto } from "@/lib/bff-client";
import { CmsBlockRenderer } from "@/components/cms/CmsBlockRenderer";
import { MarketplaceDetail } from "@/app/(public)/marketplace/[slug]/MarketplaceDetail";

/**
 * Static-hosting marketplace detail shell: published CMS content for the
 * module slug wins; the existing demo catalogue detail is the fallback.
 * (SSR deployment uses the server page's CMS-first logic instead.)
 */
export function MarketplaceCmsDetail({ slug }: { slug: string }) {
  const { locale } = useLocale();
  const [page, setPage] = useState<PublicCmsPageDto | null>(null);

  useEffect(() => {
    let cancelled = false;
    fetch(`/api/v1/public/cms/pages/${encodeURIComponent(slug)}?locale=${encodeURIComponent(locale)}`, {
      credentials: "include",
    })
      .then(async (res) => {
        if (cancelled || !res.ok) return;
        const payload = (await res.json()) as PublicCmsPageDto | { redirect: true; to_slug: string };
        if ("redirect" in payload && payload.redirect) return;
        setPage(payload as PublicCmsPageDto);
      })
      .catch(() => undefined);
    return () => {
      cancelled = true;
    };
  }, [locale, slug]);

  if (page) {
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

  const mod = MARKETPLACE_MODULES.find((m) => m.slug === slug);
  if (!mod) {
    return (
      <article className="mx-auto max-w-4xl px-4 py-12">
        <h1 className="text-2xl font-bold">404 — This page could not be found.</h1>
      </article>
    );
  }
  return <MarketplaceDetail mod={mod} />;
}
