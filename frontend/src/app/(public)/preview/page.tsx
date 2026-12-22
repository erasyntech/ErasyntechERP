import React from "react";
import type { Metadata } from "next";
import { exchangePreviewToken } from "@/lib/cms-preview";
import { CmsPreviewView } from "@/components/cms/CmsPreviewView";

export const dynamic = "force-dynamic";

export const metadata: Metadata = {
  title: "CMS Preview — Erasyntech ERP",
  robots: {
    index: false,
    follow: false,
  },
};

export default async function CmsPreviewPage({
  searchParams,
}: {
  searchParams: Promise<{ token?: string | string[]; locale?: string | string[] }>;
}) {
  const params = await searchParams;
  const token = typeof params.token === "string" ? params.token : "";
  const locale =
    typeof params.locale === "string" && params.locale.trim()
      ? params.locale.trim()
      : "en-US";

  const result = await exchangePreviewToken(token, locale);

  return <CmsPreviewView result={result} locale={locale} />;
}
