// Server Component: fetches the published CMS snapshot at build
// time so SSG HTML already contains the final sectioned layout
// (no fallback-to-CMS swap after hydration). Client refetch only
// happens when the active locale differs from the snapshot.
import React from "react";
import { PublicCmsContent } from "@/components/cms/PublicCmsContent";
import { fetchPublicCmsPage } from "@/components/cms/LocalizedCmsPageView";
import { MarketplacePageFallback } from "./MarketplacePageFallback";

export default async function Page() {
  const outcome = await fetchPublicCmsPage("en", ["marketplace"]);
  const snapshot = outcome.kind === "page" ? outcome.data : null;
  return <PublicCmsContent slug="marketplace" preferSectionedLayout page={snapshot} fallback={<MarketplacePageFallback />} />;
}
