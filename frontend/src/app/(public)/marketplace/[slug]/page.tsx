// Marketplace detail route: Server Component.
// generateStaticParams() must live in a Server Component page; the
// interactive UI (useLocale) lives in MarketplaceDetail.tsx (Client
// Component) so "use client" and generateStaticParams no longer collide.
// Published CMS content for the module slug wins over the built-in
// catalogue presentation (demo fallback preserved for pre-seed state).

import React from "react";
import { notFound } from "next/navigation";
import { MARKETPLACE_MODULES } from "@/lib/demo-data";
import { MarketplaceDetail } from "./MarketplaceDetail";
import { fetchPublicCmsPage } from "@/components/cms/LocalizedCmsPageView";
import { CmsBlockRenderer } from "@/components/cms/CmsBlockRenderer";

export function generateStaticParams() {
  return MARKETPLACE_MODULES.map((mod) => ({ slug: mod.slug }));
}

export default async function MarketplaceModuleDetailPage({
  params,
}: {
  params: Promise<{ slug: string }>;
}) {
  const { slug } = await params;
  const mod = MARKETPLACE_MODULES.find((m) => m.slug === slug);

  if (!mod) {
    notFound();
  }

  const outcome = await fetchPublicCmsPage("en", [slug]);
  if (outcome.kind === "page") {
    const page = outcome.data;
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

  return <MarketplaceDetail mod={mod} />;
}
