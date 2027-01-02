"use client";

import React, { useMemo, useState } from "react";
import Link from "next/link";
import { ArrowRight, CheckCircle2, Search } from "lucide-react";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/Card";
import { DemoBanner } from "@/components/ui/DemoBanner";
import { Input } from "@/components/ui/Input";
import { cn } from "@/lib/utils";
import { useLocale } from "@/components/i18n/LocaleProvider";
import { PublicCmsContent, PublicCmsSection } from "@/components/cms/PublicCmsContent";
import { MARKETPLACE_MODULES, type MarketplaceCategory } from "@/lib/demo-data";

const CATEGORIES: readonly ("All" | MarketplaceCategory)[] = [
  "All",
  "Core Finance",
  "Commercial",
  "Supply Chain",
  "Operations",
  "People",
];

export function MarketplacePageFallback() {
  const [query, setQuery] = useState("");
  const [selectedCategory, setSelectedCategory] = useState<"All" | MarketplaceCategory>("All");
  const { t } = useLocale();

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    return MARKETPLACE_MODULES.filter((mod) => {
      const catMatch =
        selectedCategory === "All" || mod.category === selectedCategory;
      const textMatch =
        !q ||
        mod.name.toLowerCase().includes(q) ||
        mod.shortDescription.toLowerCase().includes(q) ||
        mod.trytonDomains.some((d) => d.toLowerCase().includes(q));
      return catMatch && textMatch;
    });
  }, [query, selectedCategory]);

  return (
    <div className="mx-auto max-w-7xl space-y-8 px-4 py-10 sm:px-6 lg:px-8">
      <PublicCmsSection
        slug="marketplace"
        sectionKey="hero"
        fallback={
          <div className="space-y-3">
            <Badge tone="info">ERP Service Marketplace</Badge>
            <h1 className="text-3xl font-bold tracking-tight text-slate-900 dark:text-white">
              Modular ERP Services
            </h1>
            <p className="max-w-2xl text-sm text-slate-600 dark:text-slate-400">
              Discover all 10 Erasyntech ERP modules. Inspect capabilities and
              choose the right combination for your organization.
            </p>
          </div>
        }
      />

      <PublicCmsSection
        slug="marketplace"
        sectionKey="category_filters"
        fallback={
          <div
            role="group"
            aria-label="Filter modules by category"
            className="flex flex-wrap gap-1.5"
          >
            {CATEGORIES.map((cat) => (
              <button
                key={cat}
                type="button"
                onClick={() => setSelectedCategory(cat)}
                className={cn(
                  "rounded-lg px-3 py-1.5 text-xs font-medium transition-colors cursor-pointer",
                  selectedCategory === cat
                    ? "bg-slate-900 text-white dark:bg-teal-500 dark:text-slate-950"
                    : "border border-slate-200 bg-white text-slate-700 hover:bg-slate-100 dark:border-slate-800 dark:bg-slate-900 dark:text-slate-300 dark:hover:bg-slate-800"
                )}
              >
                {cat}
              </button>
            ))}
          </div>
        }
      />

      <PublicCmsSection
        slug="marketplace"
        sectionKey="module_cards"
        fallback={
          <div className="grid grid-cols-1 gap-6 md:grid-cols-2 lg:grid-cols-3">
            {filtered.map((mod) => (
              <Card key={mod.slug} className="flex min-w-0 flex-col justify-between">
                <div>
                  <CardHeader className="pb-3">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <Badge tone="info">{mod.category}</Badge>
                      <span className="text-xs font-semibold text-[#001A99] dark:text-slate-300">
                        Contact Sales
                      </span>
                    </div>
                    <CardTitle className="pt-2 text-lg">{mod.name}</CardTitle>
                  </CardHeader>
                  <CardContent className="space-y-4 text-xs">
                    <p className="text-slate-600 dark:text-slate-400">
                      {mod.shortDescription}
                    </p>

                    <ul className="space-y-1.5 text-slate-700 dark:text-slate-300">
                      {mod.keyCapabilities.slice(0, 3).map((cap) => (
                        <li key={cap} className="flex items-start gap-2">
                          <CheckCircle2
                            className="mt-0.5 h-3.5 w-3.5 shrink-0 text-teal-600 dark:text-teal-400"
                            aria-hidden="true"
                          />
                          <span>{cap}</span>
                        </li>
                      ))}
                    </ul>
                  </CardContent>
                </div>

                <div className="flex flex-wrap items-center justify-between gap-2 border-t border-slate-100 px-5 py-3 dark:border-slate-800">
                  <div className="flex items-center gap-2">
                    <Badge tone="neutral">
                      {t("marketing.previewBackendPending")}
                    </Badge>
                  </div>
                  <Link href={`/marketplace/${mod.slug}`}>
                    <Button size="sm" variant="primary">
                      Overview & Preview
                      <ArrowRight className="h-3.5 w-3.5" aria-hidden="true" />
                    </Button>
                  </Link>
                  {mod.workspaceHref && (
                    <Link
                      href={mod.workspaceHref}
                      className="text-xs font-medium text-slate-500 hover:text-teal-600 dark:text-slate-400"
                    >
                      Open in ERP
                    </Link>
                  )}
                </div>
              </Card>
            ))}
          </div>
        }
      />

      <DemoBanner
        title="Available Modules"
        description="Contact Sales for module availability, tailored packaging, and commercial quotations."
      />

      <PublicCmsSection
        slug="marketplace"
        sectionKey="search"
        fallback={
          <div
            role="form"
            className="mt-8 flex flex-col gap-4 md:flex-row md:items-center md:justify-between"
          >
            <div>
              <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400" aria-hidden="true" />
              <Input
                type="search"
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                placeholder="Search modules..."
                aria-label="Search marketplace modules"
                className="pl-9"
              />
            </div>
            <div>
              <p className="text-sm text-slate-600 dark:text-slate-400">
                Select a category to filter modules:
              </p>
              <span className="text-sm font-medium text-slate-700 dark:text-slate-300">
                {selectedCategory === "All" ? "All modules" : selectedCategory}
              </span>
            </div>
          </div>
        }
      />

      <DemoBanner
        title="Available Modules"
        description="Contact Sales for module availability, tailored packaging, and commercial quotations."
      />
    </div>
  );
}

