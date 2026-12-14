"use client";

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
    badge: "ERP Modules & Products",
    title: "Integrated business modules for every department",
    subtitle:
      "Browse our modular ERP suite. Activate individual modules or combine them into an industry-ready package.",
    viewDetails: "View module",
    browseMarketplace: "Open Full Marketplace",
    viewPricing: "Compare Plans",
  },
  "bn-BD": {
    badge: "ইআরপি মডিউল ও পণ্যসমূহ",
    title: "প্রতিটি বিভাগের জন্য সমন্বিত ব্যবসায়িক মডিউল",
    subtitle:
      "আমাদের মডিউলার ইআরপি স্যুট দেখুন। আলাদাভাবে মডিউল সক্রিয় করুন অথবা শিল্প-উপযোগী প্যাকেজে একত্রিত করুন।",
    viewDetails: "মডিউল দেখুন",
    browseMarketplace: "সম্পূর্ণ মার্কেটপ্লেস দেখুন",
    viewPricing: "প্ল্যান তুলনা করুন",
  },
} as const;

export default function ProductsPage() {
  const { locale } = useLocale();
  const c = COPY[locale];

  return (
    <div className="mx-auto max-w-7xl space-y-10 px-4 py-10 sm:px-6 lg:px-8">
      <div className="flex flex-col items-start justify-between gap-6 md:flex-row md:items-end">
        <div className="max-w-2xl space-y-3">
          <Badge tone="info">{c.badge}</Badge>
          <h1 className="text-3xl font-bold tracking-tight text-slate-900 dark:text-white">
            {c.title}
          </h1>
          <p className="text-sm text-slate-600 dark:text-slate-400">{c.subtitle}</p>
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
                className="inline-flex items-center gap-1.5 text-sm font-medium text-teal-700 hover:text-teal-800 dark:text-teal-400"
              >
                {c.viewDetails}
                <ArrowRight className="h-4 w-4" aria-hidden="true" />
              </Link>
            </CardContent>
          </Card>
        ))}
      </div>
    </div>
  );
}
