import React from "react";
import Link from "next/link";
import { ArrowLeft, ArrowUpRight, CheckCircle2 } from "lucide-react";
import { PageHeader } from "@/components/layout/PageHeader";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/Card";
import { DemoBanner } from "@/components/ui/DemoBanner";
import { MARKETPLACE_MODULES } from "@/lib/demo-data";

const PURCHASED_SLUGS = new Set([
  "accounting",
  "sales",
  "purchase",
  "inventory",
  "crm",
  "hr",
  "timesheets",
]);

export default function PortalExplorePage() {
  const availableModules = MARKETPLACE_MODULES.filter(
    (m) => !PURCHASED_SLUGS.has(m.slug)
  );

  return (
    <div className="space-y-6">
      <PageHeader
        title="Explore Services"
        description="Available ERP add-on modules you can preview and request for your workspace."
        breadcrumbs={[
          { label: "Customer Portal", href: "/portal" },
          { label: "Explore Services" },
        ]}
        badge={
          <Badge tone="info">{availableModules.length} Available Add-ons</Badge>
        }
        actions={
          <div className="flex flex-wrap gap-2">
            <Link href="/portal">
              <Button variant="outline" size="sm">
                <ArrowLeft className="h-3.5 w-3.5" aria-hidden="true" />
                Back to Portal
              </Button>
            </Link>
            <Link href="/marketplace">
              <Button size="sm">Full Marketplace</Button>
            </Link>
          </div>
        }
      />

      <DemoBanner
        title="Illustrative Add-on Catalogue"
        description="Add-on module prices are illustrative demo values. Selecting a module opens its Marketplace preview rather than executing a live purchase."
      />

      <div className="grid grid-cols-1 gap-5 md:grid-cols-2">
        {availableModules.map((mod) => (
          <Card key={mod.slug} className="flex flex-col justify-between">
            <CardHeader className="pb-2">
              <div className="flex items-center justify-between gap-2">
                <Badge tone="info">{mod.category}</Badge>
                <span className="text-xs font-semibold text-slate-700 dark:text-slate-300">
                  ${mod.illustrativeMonthlyUsd}/mo{" "}
                  <span className="font-normal text-slate-400">(Demo)</span>
                </span>
              </div>
              <CardTitle className="pt-2 text-lg">{mod.name}</CardTitle>
            </CardHeader>
            <CardContent className="space-y-3 text-xs">
              <p className="text-slate-600 dark:text-slate-400">
                {mod.overview}
              </p>
              <ul className="space-y-1.5 text-slate-700 dark:text-slate-300">
                {mod.features.map((feat) => (
                  <li key={feat} className="flex items-center gap-2">
                    <CheckCircle2
                      className="h-3.5 w-3.5 shrink-0 text-teal-600"
                      aria-hidden="true"
                    />
                    <span>{feat}</span>
                  </li>
                ))}
              </ul>
            </CardContent>
            <div className="flex items-center justify-between border-t border-slate-100 px-5 py-3 dark:border-slate-800">
              <span className="text-[11px] text-slate-500">
                Included in: {mod.includedInTiers.join(", ")}
              </span>
              <Link href={`/marketplace/${mod.slug}`}>
                <Button size="sm" variant="outline">
                  Feature Preview
                  <ArrowUpRight className="h-3.5 w-3.5" aria-hidden="true" />
                </Button>
              </Link>
            </div>
          </Card>
        ))}
      </div>
    </div>
  );
}
