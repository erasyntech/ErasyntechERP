"use client";

import React, { createContext, useContext, useEffect, useState } from "react";
import { useLocale } from "@/components/i18n/LocaleProvider";
import type { PublicCmsPageDto } from "@/lib/bff-client";
import { CmsBlockRenderer } from "@/components/cms/CmsBlockRenderer";
import { PublicShell } from "@/components/layout/PublicShell";

/**
 * PublicCmsContext provides the page data to PublicCmsSection components.
 * When `page` prop is provided externally (build-time snapshot), the runtime
 * fetch is skipped and the provided data is used directly. This enables
 * CMS content to appear in the initial HTML without client hydration.
 */
const PublicCmsContext = createContext<{
  slug: string;
  page: PublicCmsPageDto | null;
  /** Internal: true when page data was provided via build-time snapshot. */
  __static: boolean;
} | null>(null);

/**
 * Fetches a published CMS page from the BFF API.
 * If `__static` is true, the fetch is skipped (data is expected to be
 * provided via the `page` prop from a build-time snapshot).
 */
function useFetchPublicCmsPage(slug: string, __static: boolean): PublicCmsPageDto | null {
  const { locale } = useLocale();

  const [page, setPage] = useState<PublicCmsPageDto | null>(null);

  useEffect(() => {
    if (__static) {
      // Build-time snapshot mode: page data is already provided via context.
      // Do not fetch; keep the initial value (or the prop-provided value).
      return;
    }
    if (!slug) return;
    let cancelled = false;
    fetch(`/api/v1/public/cms/pages/${encodeURIComponent(slug)}?locale=${encodeURIComponent(locale)}`, {
      credentials: "include",
    })
      .then(async (res) => {
        if (cancelled || !res.ok) return;
        const payload = (await res.json()) as PublicCmsPageDto | { redirect: true; to_slug: string };
        if (cancelled || ("redirect" in payload && payload.redirect)) return;
        setPage(payload as PublicCmsPageDto);
      })
      .catch(() => {
        /* built-in fallback remains rendered */
      });
    return () => {
      cancelled = true;
    };
  }, [locale, slug, __static]);

  return page;
}

/**
 * Renders only the CMS blocks matching `sectionKey` when the published page
 * contains section-keyed blocks; otherwise renders `fallback` for that section.
 *
 * If the parent PublicCmsContext has `__static: true`, the `page` object
 * will be populated from the build-time snapshot rather than fetched at runtime.
 */
export function PublicCmsSection({
  slug,
  sectionKey,
  fallback,
  ...props
}: {
  slug: string;
  sectionKey: string;
  fallback: React.ReactNode;
  [key: string]: any;
}) {
  const ctx = useContext(PublicCmsContext);
  const standalonePage = useFetchPublicCmsPage(ctx && ctx.slug === slug ? "" : slug, ctx ? ctx.__static === true : false);
  const page = ctx && ctx.slug === slug ? ctx.page : standalonePage;

  if (!page) {
    return <>{fallback}</>;
  }

  const matchingBlocks = (page.blocks ?? []).filter(
    (b) => typeof b === "object" && b !== null && String((b as Record<string, unknown>).section_key ?? "") === sectionKey,
  );

  if (matchingBlocks.length === 0) {
    return <>{fallback}</>;
  }

  return <CmsBlockRenderer blocks={matchingBlocks} {...props} />;
}

/**
 * Renders the published CMS revision for `slug` when one exists; otherwise
 * renders the supplied fallback (the page's existing built-in UI).
 *
 * When `page` is provided via PublicCmsContext (build-time snapshot mode),
 * the runtime API fetch is skipped and the supplied data is used directly,
 * enabling CMS-published content in the initial HTML.
 *
 * When no `page` is available and `__static` is not set, the runtime API
 * fetch proceeds as before, with the built-in fallback.
 *
 * Usage:
 *   <!-- Runtime mode (default): -->
 *   <PublicCmsContent slug="contact" fallback={<ContactPageFallback />} />
 *
 *   <!-- Build-time snapshot mode: provide `page` from static generation. -->
 *   <PublicCmsContent slug="contact" page={staticPage} />
 */
/**
 * Assign section keys to CMS blocks authored without them, following the
 * sequences editors actually produce: a hero block plus its optional
 * heading and following features block form the "hero" section
 * (rendered as the split hero). Other blocks (cards, pricing, lists,
 * paragraphs…) stay unkeyed and are not rendered in sectioned mode —
 * their fallback counterparts (already approved source content) show,
 * so the page layout never swaps after CMS data loads.
 */
function synthesizeSectionKeys(
  blocks: Array<Record<string, unknown>>,
): Array<Record<string, unknown>> {
  const out: Array<Record<string, unknown>> = [];
  let i = 0;
  while (i < blocks.length) {
    const blk = blocks[i]!;
    const type = String(blk.type ?? "").toLowerCase();
    if (type === "hero") {
      out.push({ ...blk, section_key: "hero" });
      const next = blocks[i + 1];
      const after = blocks[i + 2];
      const nextType = next ? String(next.type ?? "").toLowerCase() : "";
      const afterType = after ? String(after.type ?? "").toLowerCase() : "";
      if (next && nextType === "features") {
        out.push({ ...next, section_key: "hero" });
        i += 2;
      } else if (next && after && nextType === "heading" && afterType === "features") {
        out.push({ ...next, section_key: "hero" }, { ...after, section_key: "hero" });
        i += 3;
      } else {
        i += 1;
      }
    } else {
      out.push(blk);
      i += 1;
    }
  }
  return out;
}

export function PublicCmsContent({
  slug,
  fallback,
  page,
  withShell = false,
  preferSectionedLayout = false,
}: {
  slug: string;
  fallback: React.ReactNode;
  /** Optional page data from build-time snapshot. When provided, runtime fetch is skipped. */
  page?: PublicCmsPageDto | null;
  /** Wrap the CMS branch in PublicShell (for pages outside the (public) group, e.g. home). */
  withShell?: boolean;
  /**
   * Render the fallback layout with CMS blocks mapped onto its sections
   * (synthesizing section keys when the CMS revision has none), instead
   * of replacing the whole page with the CMS article. Sections without a
   * CMS counterpart keep their approved fallback content.
   */
  preferSectionedLayout?: boolean;
}) {
  const { locale } = useLocale();

  // Static snapshot mode only when the snapshot matches the active
  // locale; on mismatch the runtime fetch runs (locale switch) and the
  // fallback shows meanwhile — never wrong-locale snapshot content.
  const snapshotMatches = !!page && page.locale === locale;
  const __static = snapshotMatches;

  const runtimePage = useFetchPublicCmsPage(slug, snapshotMatches);
  const fetchedPage = snapshotMatches ? page : runtimePage;
  const effectivePage =
    fetchedPage && preferSectionedLayout
      ? { ...fetchedPage, blocks: synthesizeSectionKeys(fetchedPage.blocks ?? []) }
      : fetchedPage;
  const ctxValue = {
    slug,
    page: effectivePage,
    __static,
  };

  if (!ctxValue.page) {
    // No CMS data available yet – render the built-in fallback.
    return (
      <PublicCmsContext.Provider value={ctxValue}>
        {fallback}
      </PublicCmsContext.Provider>
    );
  }

  const hasSectionKeys = (ctxValue.page?.blocks ?? []).some(
    (b) => typeof b === "object" && b !== null && Boolean((b as Record<string, unknown>).section_key),
  );

  if (preferSectionedLayout || hasSectionKeys) {
    // Render the fallback layout; CMS blocks override their matching
    // sections and untouched sections keep approved fallback content.
    const sectioned = (
      <PublicCmsContext.Provider value={ctxValue}>{fallback}</PublicCmsContext.Provider>
    );
    return withShell ? <PublicShell>{sectioned}</PublicShell> : sectioned;
  }

  const article = (
    <article className="mx-auto max-w-6xl space-y-10 px-4 py-12 sm:px-6 lg:px-8">
      {ctxValue.page.fallback_locale_used && (
        <div className="rounded-lg border border-amber-300 bg-amber-50 px-4 py-3 text-sm text-amber-900 dark:border-amber-800 dark:bg-amber-950/40 dark:text-amber-200">
          This page is currently shown in English while the Bengali translation is being reviewed.
        </div>
      )}
      <header className="space-y-2">
        <h1 className="text-3xl font-bold tracking-tight text-slate-900 dark:text-white">
          {ctxValue.page.title}
        </h1>
        {ctxValue.page.excerpt ? <p className="text-base text-slate-600 dark:text-slate-300">{ctxValue.page.excerpt}</p> : null}
      </header>
      <CmsBlockRenderer blocks={ctxValue.page.blocks} />
    </article>
  );
  return withShell ? <PublicShell>{article}</PublicShell> : article;
}