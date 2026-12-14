import React from "react";
import type { Metadata } from "next";
import {
  buildLocalizedCmsMetadata,
  LocalizedCmsPageView,
} from "@/components/cms/LocalizedCmsPageView";

export const revalidate = 60;

export async function generateMetadata({
  params,
}: {
  params: Promise<{ slug: string[] }>;
}): Promise<Metadata> {
  const { slug } = await params;
  return buildLocalizedCmsMetadata("bn", slug);
}

export default async function BanglaCmsPage({
  params,
}: {
  params: Promise<{ slug: string[] }>;
}) {
  const { slug } = await params;
  return <LocalizedCmsPageView urlLocale="bn" slugParts={slug} />;
}
