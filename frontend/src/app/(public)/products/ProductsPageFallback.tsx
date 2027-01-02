"use client";
import { PublicCmsContent, PublicCmsSection } from "@/components/cms/PublicCmsContent";

import React from "react";
import Link from "next/link";
import { ArrowRight, Package } from "lucide-react";
import { useLocale } from "@/components/i18n/LocaleProvider";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/Card";
import { MARKETPLACE_MODULES } from "@/lib/demo-data";

const COPY = {
  "en-US": {
    badge: "Erasyntech ERP · Modular Platform",
    title: "Erasyntech ERP — the modular cloud ERP platform",
    subtitle:
      "One platform, isolated tenant databases, industry-ready packages. Modules shown here are illustrative Phase-1 previews; live activation requires a subscribed organization workspace.",
    viewDetails: "View module",
    browseMarketplace: "Open Full Marketplace",
    viewPricing: "Contact Sales",
    integrityNotice:
      "Modular capabilities are provisioned per subscribed organization workspace. Contact Sales for availability and onboarding.",
    inqilabBadge: "Authenticated Workspace · Inqilab Inventory",
    inqilabTitle: "Inqilab Inventory Workspace",
    inqilabDescription:
      "Consumables, asset register, assignments & transfers, maintenance tracking, and reports & exports for an authenticated organization.",
    inqilabOpenWorkspace: "Open Inqilab Workspace",
    inqilabAuthNote:
      "Requires organization sign-in. This is an authenticated workspace — not a public demo.",
  },
  "bn-BD": {
    badge: "ইরাসিনটেক ইআরপি · মডুলার প্ল্যাটফর্ম",
    title: "ইরাসিনটেক ইআরপি — মডুলার ক্লাউড ইআরপি প্ল্যাটফর্ম",
    subtitle:
      "একটি প্ল্যাটফর্ম, পৃথক টেন্যান্ট ডাটাবেস, শিল্প-উপযোগী প্যাকেজ। মডুলোগুলো দর্শনীয় ফেজ-১ প্রিভিউ; সক্রিয়করণের জন্য সাবস্ক্রাইব করা প্রতিষ্ঠান ওয়ার্কস্পেস প্রয়োজন।",
    viewDetails: "মডিউল দেখুন",
    browseMarketplace: "সম্পূর্ণ মার্কেটপ্লেস দেখুন",
    viewPricing: "দর্শনীয় মূল্য দেখুন",
    integrityNotice:
      "বর্তমান অবস্থা: ফেজ-১ ব্যবহারকারী ইন্টারফেস ভিত্তি। ট্রিটন ব্যাকএন্ড মডুলাই সংযুক্ত নয়। মার্কেটপ্লেস Listing দর্শনীয় প্রিভিউ।",
    inqilabBadge: "প্রমাণীকৃত ওয়ার্কস্পেস · ইনকিলাব ইনভেন্টরি",
    inqilabTitle: "ইনকিলাব ইনভেন্টরি ওয়ার্কস্পেস",
    inqilabDescription:
      "ব্যবহার্য মজুদ, সম্পদ নিবন্ধন, বরাদ্দ ও স্থানান্তর, রক্ষণাবেক্ষণ ট্র্যাকিং এবং প্রতিবেদন ও রপ্তানি প্রমাণীকৃত প্রতিষ্ঠানের জন্য।",
    inqilabOpenWorkspace: "ইনকিলাব ওয়ার্কস্পেস খুলুন",
    inqilabAuthNote:
      "প্রতিষ্ঠান সাইন ইন প্রয়োজন। এটি একটি প্রমাণীকৃত ওয়ার্কস্পেস — সাধারণ জনসাধারণের ডেমো নয়।",
  },
} as const;

export function ProductsPageFallback() {
  const { locale } = useLocale();
  const c = COPY[locale];

  return (
    <div className="mx-auto max-w-7xl space-y-10 px-4 py-10 sm:px-6 lg:px-8">
      <PublicCmsSection
        slug="products"
        sectionKey="hero"
        fallback={
          <div className="flex flex-col items-start justify-between gap-6 md:flex-row md:items-end">
            <div className="max-w-2xl space-y-3">
              <Badge tone="info">{c.badge}</Badge>
              <h1 className="text-3xl font-bold tracking-tight text-slate-900 dark:text-white">
                {c.title}
              </h1>
              <p className="text-sm text-slate-600 dark:text-slate-400">{c.subtitle}</p>
              <p className="text-xs text-slate-500 dark:text-slate-500/70 bg-slate-100/50 dark:bg-slate-800/30 rounded-lg px-3 py-2 border border-slate-200/50 dark:border-slate-700/50">
                {c.integrityNotice}
              </p>
            </div>
            <div className="flex flex-wrap gap-3">
              <Link href="/marketplace">
                <Button variant="outline">{c.browseMarketplace}</Button>
              </Link>
              <Link href="/pricing">
                <Button>{c.viewPricing}</Button>
              </Link>
            </div>
          </div>
        }
      />

      {/* Inqilab Inventory Workspace */}
      <PublicCmsSection
        slug="products"
        sectionKey="inqilab"
        fallback={
          <section
            className="mt-8 border border-slate-200 rounded-xl bg-slate-50 dark:border-slate-700 dark:bg-slate-900 p-6 md:p-8"
          >
            <div className="flex flex-col md:flex-row md:items-center gap-6">
              <div className="flex h-12 w-12 items-center justify-center rounded-lg bg-[#EEF2FF] text-[#001A99] dark:bg-[#080D24] dark:text-[#00D4FF]">
                <Package className="h-6 w-6" aria-hidden="true" />
              </div>
              <div className="space-y-2">
                <div className="flex flex-wrap items-center gap-2">
                  <Badge tone="info">{c.inqilabBadge}</Badge>
                  <Badge tone="neutral">Inventory & Assets</Badge>
                </div>
                <h2 className="text-xl font-bold text-slate-900 dark:text-white">
                  {c.inqilabTitle}
                </h2>
                <p className="text-sm text-slate-600 dark:text-slate-400">
                  {c.inqilabDescription}
                </p>
                <p className="text-xs text-slate-500 dark:text-slate-500/70 bg-amber-50/50 dark:bg-amber-900/20 rounded-lg px-3 py-2 border border-amber-200/50 dark:border-amber-500/50">
                  {c.inqilabAuthNote}
                </p>
              </div>
              <div className="ml-auto md:ml-0">
                <Link href="/workspace/inqilab">
                  <Button>{c.inqilabOpenWorkspace}</Button>
                </Link>
              </div>
            </div>
          </section>
        }
      />

      <PublicCmsSection
        slug="products"
        sectionKey="product_cards"
        fallback={
          <div className="grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
            {MARKETPLACE_MODULES.map((mod) => (
              <Card key={mod.slug} className="flex flex-col justify-between">
                <CardHeader>
                  <div className="mb-2 flex items-center justify-between gap-2">
                    <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-slate-100 text-slate-700 dark:bg-slate-800 dark:text-slate-200">
                      <Package className="h-4 w-4" aria-hidden="true" />
                    </div>
                    <Badge tone="neutral">{mod.category}</Badge>
                  </div>
                  <CardTitle>{mod.name}</CardTitle>
                </CardHeader>
                <CardContent className="flex flex-1 flex-col justify-between gap-4">
                  <p className="text-sm text-slate-600 dark:text-slate-400">
                    {mod.shortDescription}
                  </p>
                  <Link
                    href={`/marketplace/${mod.slug}`}
                    className="inline-flex items-center gap-1.5 text-sm font-medium text-[#001A99] hover:text-[#001A99] dark:text-[#00D4FF]"
                  >
                    {c.viewDetails}
                    <ArrowRight className="h-4 w-4" aria-hidden="true" />
                  </Link>
                </CardContent>
              </Card>
            ))}
          </div>
        }
      />
    </div>
  );
}

