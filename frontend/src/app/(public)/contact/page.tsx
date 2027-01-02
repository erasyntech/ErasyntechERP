// Next.js statically pre-renders the page for each generateStaticParams entry.
export const generateStaticParams = () => [
  { locale: "en-US" },
  { locale: "bn-BD" },
];

import { PublicCmsContent } from "@/components/cms/PublicCmsContent";
import { fetchPublicCmsPage } from "@/components/cms/LocalizedCmsPageView";
import type { PublicCmsPageDto } from "@/lib/bff-client";
import { ContactPageFallback } from "./ContactPageClient";

type Params = { params: Promise<{ locale?: string }> };

export default async function ContactPage({ params }: Params) {
  const { locale: localeParam } = await params;
  const locale = localeParam ?? "en-US";
  // Build-time CMS snapshot (en-US) so SSG HTML already shows the final
  // sectioned layout; client refetch only on locale mismatch.
  const outcome = await fetchPublicCmsPage("en", ["contact"]);
  const snapshot: PublicCmsPageDto | null = outcome.kind === "page" ? outcome.data : null;
  return (
    <PublicCmsContent slug="contact" preferSectionedLayout page={snapshot} fallback={<ContactPageFallback locale={locale} />} />
  );
}
