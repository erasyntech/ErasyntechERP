import React from "react";
import type { Metadata } from "next";
import { notFound, permanentRedirect } from "next/navigation";
import type { PublicCmsPageDto } from "@/lib/bff-client";
import { CmsBlockRenderer } from "@/components/cms/CmsBlockRenderer";

const BFF_ORIGIN = process.env.BFF_INTERNAL_URL || "http://127.0.0.1:8000";

export type UrlLocale = "en" | "bn";

function mapUrlLocale(urlLocale: UrlLocale): "en-US" | "bn-BD" {
  return urlLocale === "bn" ? "bn-BD" : "en-US";
}

type FetchOutcome =
  | { kind: "page"; data: PublicCmsPageDto }
  | { kind: "redirect"; toSlug: string }
  | { kind: "not_found" };

export async function fetchPublicCmsPage(
  urlLocale: UrlLocale,
  slugParts: string[]
): Promise<FetchOutcome> {
  const slug = slugParts[slugParts.length - 1] ?? "";
  if (!slug) {
    return { kind: "not_found" };
  }
  const locale = mapUrlLocale(urlLocale);
  try {
    const res = await fetch(
      `${BFF_ORIGIN}/api/v1/public/cms/pages/${encodeURIComponent(slug)}?locale=${encodeURIComponent(locale)}`,
      { next: { revalidate: 60, tags: [`cms-page:${slug}`] } }
    );
    if (!res.ok) return { kind: "not_found" };
    const payload = (await res.json()) as
      | PublicCmsPageDto
      | { redirect: true; to_slug: string };
    if ("redirect" in payload && payload.redirect) {
      return { kind: "redirect", toSlug: payload.to_slug };
    }
    return { kind: "page", data: payload as PublicCmsPageDto };
  } catch {
    return { kind: "not_found" };
  }
}

export async function buildLocalizedCmsMetadata(
  urlLocale: UrlLocale,
  slugParts: string[]
): Promise<Metadata> {
  const outcome = await fetchPublicCmsPage(urlLocale, slugParts);
  if (outcome.kind !== "page") {
    return { title: "Erasyntech ERP" };
  }
  const page = outcome.data;
  const prefix = urlLocale === "bn" ? "/bn" : "/en";
  const ogTitle = page.seo_title || page.title;
  const ogDescription = page.seo_description || page.excerpt;
  return {
    title: ogTitle,
    description: ogDescription,
    openGraph: {
      title: ogTitle,
      description: ogDescription,
      type: "website",
      images: page.og_image_url ? [{ url: page.og_image_url }] : undefined,
    },
    twitter: {
      card: page.og_image_url ? "summary_large_image" : "summary",
      title: ogTitle,
      description: ogDescription,
      images: page.og_image_url ? [page.og_image_url] : undefined,
    },
    alternates: {
      canonical: `${prefix}/${page.localized_slug}`,
      languages: {
        "en-US": `/en/${page.slug}`,
        "bn-BD": `/bn/${page.localized_slug}`,
        "x-default": `/en/${page.slug}`,
      },
    },
  };
}

export async function LocalizedCmsPageView({
  urlLocale,
  slugParts,
}: {
  urlLocale: UrlLocale;
  slugParts: string[];
}) {
  const outcome = await fetchPublicCmsPage(urlLocale, slugParts);

  if (outcome.kind === "redirect") {
    const prefix = urlLocale === "bn" ? "/bn" : "/en";
    permanentRedirect(`${prefix}/${outcome.toSlug}`);
  }
  if (outcome.kind === "not_found") {
    notFound();
  }

  const page = outcome.data;

  return (
    <article className="mx-auto max-w-4xl space-y-6 px-4 py-12 sm:px-6 lg:px-8">
      {page.fallback_locale_used && (
        <div className="rounded-lg border border-amber-300 bg-amber-50 px-4 py-3 text-sm text-amber-900 dark:border-amber-800 dark:bg-amber-950/40 dark:text-amber-200">
          This page is currently shown in English while the Bengali translation is being reviewed.
        </div>
      )}
      <header className="space-y-2">
        <h1 className="text-3xl font-bold tracking-tight text-slate-900 dark:text-white">
          {page.title}
        </h1>
        {page.excerpt && (
          <p className="text-base text-slate-600 dark:text-slate-300">{page.excerpt}</p>
        )}
      </header>
      <CmsBlockRenderer blocks={page.blocks} />
    </article>
  );
}
