// Marketplace detail route: Server Component.
// generateStaticParams() must live in a Server Component page; the
// interactive UI (useLocale) lives in MarketplaceDetail.tsx (Client
// Component) so "use client" and generateStaticParams no longer collide.

import { notFound } from "next/navigation";
import { MARKETPLACE_MODULES } from "@/lib/demo-data";
import { MarketplaceDetail } from "./MarketplaceDetail";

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

  return <MarketplaceDetail mod={mod} />;
}
