// Marketplace detail page: Client Component with useLocale()
// Kept as Client to resolve Server/Client boundary error from GitHub Actions.
// generateStaticParams remains functional for static directory generation.

"use client";

import React from "react";
import Link from "next/link";
import { notFound } from "next/navigation";
import { useLocale } from "@/components/i18n/LocaleProvider";
import { ArrowLeft, CheckCircle2, Layers, Sparkles } from "lucide-react";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/Card";
import { DemoBanner } from "@/components/ui/DemoBanner";
import { StatCard } from "@/components/ui/StatCard";
import { MARKETPLACE_MODULES } from "@/lib/demo-data";

export function generateStaticParams() {
  return MARKETPLACE_MODULES.map((mod) => ({ slug: mod.slug }));
}

export default function MarketplaceModuleDetailPage({
  params,
}: {
  params: { slug: string };
}) {
  const { t } = useLocale();
  const { slug } = params;
  const mod = MARKETPLACE_MODULES.find((m) => m.slug === slug);

  if (!mod) {
    notFound();
  }

  return (
    <div className="mx-auto max-w-6xl space-y-8 px-4 py-10 sm:px-6 lg:px-8">
      <div>
        <Link
          href="/marketplace"
          className="inline-flex items-center gap-1.5 text-xs font-medium text-slate-600 hover:text-teal-600 dark:text-slate-400"
        >
          <ArrowLeft className="h-3.5 w-3.5" aria-hidden="true" />
          Back to Marketplace
        </Link>

        <div className="mt-4 flex flex-col justify-between gap-4 sm:flex-row sm:items-start">
          <div className="space-y-2">
            <div className="flex flex-wrap items-center gap-2">
              <Badge tone="info">{mod.category}</Badge>
              <Badge tone="neutral">
                {t("marketing.previewBackendPending")}
              </Badge>
            </div>
            <h1 className="text-3xl font-bold tracking-tight text-slate-900 dark:text-white">
              {mod.name}
            </h1>
            <p className="max-w-2xl text-sm text-slate-600 dark:text-slate-400">
              {mod.overview}
            </p>
          </div>

          <Card className="w-full shrink-0 sm:w-72">
            <CardContent className="space-y-3 p-5">
              <div className="flex items-baseline justify-between">
                <span className="text-xs font-medium text-slate-500">
                  Illustrative Add-on
                </span>
                <Badge tone="warning">Demo Price</Badge>
              </div>
              <p className="text-2xl font-bold text-slate-900 dark:text-white">
                ${mod.illustrativeMonthlyUsd}
                <span className="text-xs font-normal text-slate-500">
                  {" "}
                  / month (demo)
                </span>
              </p>
              <p className="text-xs text-slate-500 dark:text-slate-400">
                Included in:{" "}
                <strong className="text-slate-700 dark:text-slate-200">
                  {mod.includedInTiers.join(", ")}
                </strong>
              </p>
              <div className="flex flex-col gap-2 pt-1">
                <Link href="/onboarding">
                  <Button className="w-full" size="sm">
                    Select in Onboarding (Demo)
                  </Button>
                </Link>
                {mod.workspaceHref && (
                  <Link href={mod.workspaceHref}>
                    <Button variant="outline" className="w-full" size="sm">
                      Open ERP Module View
                    </Button>
                  </Link>
                )}
              </div>
            </CardContent>
          </Card>
        </div>
      </div>

      <DemoBanner
        title="Interactive Module Preview (Demo)"
        description="The metrics and sample rows below are illustrative previews. Live company records appear in your ERP Workspace after signing in."
      />

      {/* Capabilities, Benefits, Features */}
      <div className="grid grid-cols-1 gap-6 md:grid-cols-3">
        <Card>
          <CardHeader>
            <CardTitle className="text-sm">Key Capabilities</CardTitle>
          </CardHeader>
          <CardContent>
            <ul className="space-y-2 text-xs text-slate-600 dark:text-slate-300">
              {mod.keyCapabilities.map((item) => (
                <li key={item} className="flex items-start gap-2">
                  <CheckCircle2
                    className="mt-0.5 h-3.5 w-3.5 shrink-0 text-teal-600 dark:text-teal-400"
                    aria-hidden="true"
                  />
                  <span>{item}</span>
                </li>
              ))}
            </ul>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="text-sm">Business Benefits</CardTitle>
          </CardHeader>
          <CardContent>
            <ul className="space-y-2 text-xs text-slate-600 dark:text-slate-300">
              {mod.benefits.map((item) => (
                <li key={item} className="flex items-start gap-2">
                  <Sparkles
                    className="mt-0.5 h-3.5 w-3.5 shrink-0 text-teal-600 dark:text-teal-400"
                    aria-hidden="true"
                  />
                  <span>{item}</span>
                </li>
              ))}
            </ul>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="text-sm">Included Features</CardTitle>
          </CardHeader>
          <CardContent>
            <ul className="space-y-2 text-xs text-slate-600 dark:text-slate-300">
              {mod.features.map((item) => (
                <li key={item} className="flex items-start gap-2">
                  <Layers
                    className="mt-0.5 h-3.5 w-3.5 shrink-0 text-teal-600 dark:text-teal-400"
                    aria-hidden="true"
                  />
                  <span>{item}</span>
                </li>
              ))}
            </ul>
          </CardContent>
        </Card>
      </div>

      {/* Interactive Dashboard Preview */}
      <Card>
        <CardHeader className="flex flex-row items-center justify-between border-b border-slate-100 pb-4 dark:border-slate-800">
          <div>
            <CardTitle className="text-base">
              {mod.demoPreview.headline}
            </CardTitle>
            <p className="mt-0.5 text-xs text-slate-500 dark:text-slate-400">
              Simulated workspace snapshot for evaluation purposes
            </p>
          </div>
          <Badge tone="warning">Demo Preview</Badge>
        </CardHeader>
        <CardContent className="space-y-6 pt-5">
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
            {mod.demoPreview.metrics.map((metric) => (
              <StatCard
                key={metric.label}
                label={metric.label}
                value={metric.value}
                sublabel={metric.note}
              />
            ))}
          </div>

          <div className="overflow-x-auto rounded-lg border border-slate-200 dark:border-slate-800">
            <table className="w-full border-collapse text-left text-xs">
              <thead>
                <tr className="border-b border-slate-200 bg-slate-50 font-semibold uppercase tracking-wider text-slate-500 dark:border-slate-800 dark:bg-slate-950 dark:text-slate-400">
                  {mod.demoPreview.sampleColumns.map((col) => (
                    <th key={col} className="px-4 py-2.5">
                      {col}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                {mod.demoPreview.sampleRows.map((row, idx) => (
                  <tr key={idx}>
                    {row.map((cell, cIdx) => (
                      <td
                        key={cIdx}
                        className="px-4 py-2.5 text-slate-700 dark:text-slate-300"
                      >
                        {cell}
                      </td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}