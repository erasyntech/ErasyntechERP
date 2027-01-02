"use client";

import { PublicCmsContent, PublicCmsSection } from "@/components/cms/PublicCmsContent";

import React, { useState } from "react";
import Link from "next/link";
import { Check, Minus } from "lucide-react";
import { useLocale } from "@/components/i18n/LocaleProvider";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/Card";
import { DemoBanner } from "@/components/ui/DemoBanner";
import { MARKETPLACE_MODULES, PRICING_TIERS } from "@/lib/demo-data";
import { cn } from "@/lib/utils";

const PRICING_COPY = {
  "en-US": {
    badge: "Modular SaaS Plans",
    title: "Plans & Pricing",
    subtitle:
      "Four modular tiers designed for growing companies, mid-market operations, and enterprise deployments.",
    monthly: "Monthly",
    yearly: "Yearly",
  },
  "bn-BD": {
    badge: "মডুলার SaaS প্ল্যান",
    title: "প্ল্যান ও মূল্য",
    subtitle:
      "বর্ধনশীল কোম্পানি, মাঝারি ব্যবসা এবং এন্টারপ্রাইজ স্থাপনার জন্য চারটি মডুলার টিয়ার।",
    monthly: "মাসিক",
    yearly: "বার্ষিক",
  },
} as const;

export function PricingPageFallback() {
  const { locale } = useLocale();
  const c = PRICING_COPY[locale];
  const { t } = useLocale();
  const [billing, setBilling] = useState<"monthly" | "yearly">("monthly");

  return (
    <div className="mx-auto max-w-7xl space-y-10 px-4 py-10 sm:px-6 lg:px-8">
      <PublicCmsSection
        slug="pricing"
        sectionKey="hero"
        fallback={
          <div className="flex flex-col items-start justify-between gap-6 md:flex-row md:items-end">
            <div className="space-y-3">
              <Badge tone="warning">{c.badge}</Badge>
              <h1 className="text-3xl font-bold tracking-tight text-slate-900 dark:text-white">
                {c.title}
              </h1>
              <p className="max-w-2xl text-sm text-slate-600 dark:text-slate-400">
                {c.subtitle}
              </p>
            </div>

            <div
              role="group"
              aria-label="Billing cycle selector"
              className="inline-flex rounded-lg border border-slate-200 bg-white p-1 dark:border-slate-800 dark:bg-slate-900"
            >
              <button
                type="button"
                onClick={() => setBilling("monthly")}
                className={cn(
                  "rounded-md px-3.5 py-1.5 text-xs font-medium transition-colors cursor-pointer",
                  billing === "monthly"
                    ? "bg-slate-900 text-white dark:bg-[#0033CC] dark:text-slate-950"
                    : "text-slate-600 hover:text-slate-900 dark:text-slate-300"
                )}
              >
                {c.monthly}
              </button>
              <button
                type="button"
                onClick={() => setBilling("yearly")}
                className={cn(
                  "rounded-md px-3.5 py-1.5 text-xs font-medium transition-colors cursor-pointer",
                  billing === "yearly"
                    ? "bg-slate-900 text-white dark:bg-[#0033CC] dark:text-slate-950"
                    : "text-slate-600 hover:text-slate-900 dark:text-slate-300"
                )}
              >
                {c.yearly}
              </button>
            </div>
          </div>
        }
      />

      <PublicCmsSection
        slug="pricing"
        sectionKey="tiers"
        fallback={
      <Card>
        <CardHeader>
          <CardTitle>Pricing Tiers</CardTitle>
        </CardHeader>
        <CardContent className="space-y-5 text-xs">
          {PRICING_TIERS.map((tier) => {
            const price =
              billing === "monthly"
                ? tier.illustrativeMonthlyUsd
                : tier.illustrativeYearlyUsd;

            return (
              <Card key={tier.id} className={cn(
                "flex flex-col justify-between",
                tier.highlighted && "border-[#0033CC] ring-1 ring-[#0033CC]/20 dark:border-[#0033CC]"
              )}>
                <div>
                  <CardHeader className="pb-3">
                    <div className="flex items-center justify-between">
                      <CardTitle className="text-lg">{tier.name}</CardTitle>
                      {tier.highlighted && (
                        <Badge tone="success">Recommended</Badge>
                      )}
                      <Badge tone="neutral">{t("marketing.illustrativeDemoPricing")}</Badge>
                    </div>
                    <p className="text-xs text-slate-500 dark:text-slate-400">
                      {tier.tagline}
                    </p>
                  </CardHeader>

                  <CardContent className="space-y-3">
                    <div>
                      <p className="text-2xl font-bold tracking-tight text-slate-900 dark:text-white">
                        {price !== null ? `$${price}` : "Custom"}
                      </p>
                      <p className="mt-1 text-[11px] text-slate-500 dark:text-slate-400">
                        {price !== null
                          ? `per workspace / month (${billing}, illustrative)`
                          : "Tailored commercial agreement"}
                      </p>
                    </div>

                    <div className="space-y-1.5 rounded-lg bg-slate-50 p-3 dark:bg-slate-800/50">
                      <p className="font-semibold text-slate-800 dark:text-slate-200">
                        Resource Limits
                      </p>
                      <p className="text-slate-600 dark:text-slate-400">
                        • {tier.userLimitLabel}
                      </p>
                      <p className="text-slate-600 dark:text-slate-400">
                        • {tier.storageLimitLabel}
                      </p>
                      <p className="text-slate-600 dark:text-slate-400">
                        • {tier.companyLimitLabel}
                      </p>
                    </div>

                    <div className="space-y-1.5">
                      <p className="font-semibold text-slate-800 dark:text-slate-200">
                        Included Modules
                      </p>
                      <ul className="space-y-1 text-slate-600 dark:text-slate-400">
                        {tier.includedModules.map((m) => (
                          <li key={m} className="flex items-center gap-1.5">
                            <Check
                              className="h-3.5 w-3.5 shrink-0 text-[#0033CC] dark:text-[#00D4FF]"
                              aria-hidden="true"
                            />
                            <span>{m}</span>
                          </li>
                        ))}
                      </ul>
                    </div>

                    <ul className="space-y-1 border-t border-slate-100 pt-3 text-slate-600 dark:border-slate-800 dark:text-slate-400">
                      {tier.highlights.map((h) => (
                        <li key={h}>• {h}</li>
                      ))}
                    </ul>
                  </CardContent>
                </div>

                <div className="border-t border-slate-100 p-5 dark:border-slate-800">
                  <Link
                    href={tier.id === "enterprise" ? "/contact" : "/onboarding"}
                  >
                    <Button
                      variant={tier.highlighted ? "primary" : "outline"}
                      className="w-full"
                      size="sm"
                    >
                      {tier.ctaLabel}
                    </Button>
                  </Link>
                </div>
              </Card>
            );
          })}
        </CardContent>
      </Card>
        }
      />

      {/* Module Inclusion Comparison Matrix (restored from HEAD) */}
      <Card>
        <CardHeader>
          <CardTitle className="text-base">
            Module Inclusion & Optional Add-on Matrix (Illustrative)
          </CardTitle>
        </CardHeader>
        <CardContent>
          <div className="overflow-x-auto">
            <table className="w-full border-collapse text-left text-xs">
              <thead>
                <tr className="border-b border-slate-200 bg-slate-50 font-semibold text-slate-600 dark:border-slate-800 dark:bg-slate-950 dark:text-slate-300">
                  <th className="px-4 py-3">ERP Module</th>
                  <th className="px-4 py-3">Add-on (Illustrative)</th>
                  <th className="px-4 py-3 text-center">Starter</th>
                  <th className="px-4 py-3 text-center">Business</th>
                  <th className="px-4 py-3 text-center">Professional</th>
                  <th className="px-4 py-3 text-center">Enterprise</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                {MARKETPLACE_MODULES.map((mod) => (
                  <tr key={mod.slug}>
                    <td className="px-4 py-2.5 font-medium text-slate-900 dark:text-slate-100">
                      <Link
                        href={`/marketplace/${mod.slug}`}
                        className="hover:text-[#0033CC] hover:underline"
                      >
                        {mod.name}
                      </Link>
                    </td>
                    <td className="px-4 py-2.5 text-slate-500">
                      ${mod.illustrativeMonthlyUsd}/mo
                    </td>
                    {(
                      [
                        "Starter",
                        "Business",
                        "Professional",
                        "Enterprise",
                      ] as const
                    ).map((tierName) => {
                      const included = mod.includedInTiers.includes(tierName);
                      return (
                        <td key={tierName} className="px-4 py-2.5 text-center">
                          {included ? (
                            <Check
                              className="mx-auto h-4 w-4 text-[#0033CC] dark:text-[#00D4FF]"
                              aria-label="Included"
                            />
                          ) : (
                            <Minus
                              className="mx-auto h-4 w-4 text-slate-300 dark:text-slate-700"
                              aria-label="Optional add-on"
                            />
                          )}
                        </td>
                      );
                    })}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </CardContent>
      </Card>

      <DemoBanner
        title="Commercial Pricing Information"
        description="Final subscription pricing and implementation scope are tailored to your organization's modules and user count. Contact Sales for a formal quotation."
      />
    </div>
  );
}

