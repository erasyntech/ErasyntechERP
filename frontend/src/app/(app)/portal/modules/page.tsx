import React from "react";
import Link from "next/link";
import { ArrowLeft, ArrowUpRight, CheckCircle2 } from "lucide-react";
import { PageHeader } from "@/components/layout/PageHeader";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/Card";
import { DemoBanner } from "@/components/ui/DemoBanner";
import {
  MARKETPLACE_MODULES,
  PORTAL_MODULE_METRICS_DEMO,
} from "@/lib/demo-data";

const PURCHASED_SLUGS = new Set([
  "accounting",
  "sales",
  "purchase",
  "inventory",
  "crm",
  "hr",
  "timesheets",
]);

export default function PortalModulesPage() {
  const purchasedModules = MARKETPLACE_MODULES.filter((m) =>
    PURCHASED_SLUGS.has(m.slug)
  );

  return (
    <div className="space-y-6">
      <PageHeader
        title="My Modules"
        description="Active and purchased ERP modules enabled for your tenant workspace."
        breadcrumbs={[
          { label: "Customer Portal", href: "/portal" },
          { label: "My Modules" },
        ]}
        badge={<Badge tone="success">{purchasedModules.length} Active</Badge>}
        actions={
          <Link href="/portal">
            <Button variant="outline" size="sm">
              <ArrowLeft className="h-3.5 w-3.5" aria-hidden="true" />
              Back to Portal
            </Button>
          </Link>
        }
      />

      <DemoBanner
        title="Purchased Module Entitlements (Demo)"
        description="Module activation status and preview metrics below represent demo workspace entitlements."
      />

      <div className="grid grid-cols-1 gap-4 md:grid-cols-2 xl:grid-cols-3">
        {purchasedModules.map((mod) => {
          const metric = PORTAL_MODULE_METRICS_DEMO[mod.slug];
          return (
            <Card key={mod.slug} className="flex flex-col justify-between">
              <CardHeader className="pb-2">
                <div className="flex items-center justify-between gap-2">
                  <Badge tone="info">{mod.category}</Badge>
                  <Badge tone="success">Active</Badge>
                </div>
                <CardTitle className="flex items-center gap-2 pt-2 text-base">
                  <CheckCircle2
                    className="h-4 w-4 text-emerald-600 dark:text-emerald-400"
                    aria-hidden="true"
                  />
                  {mod.name}
                </CardTitle>
              </CardHeader>
              <CardContent className="space-y-3 text-xs">
                <p className="text-slate-600 dark:text-slate-400">
                  {mod.shortDescription}
                </p>
                {metric && (
                  <div className="rounded-lg bg-slate-50 px-3 py-2 font-medium text-slate-700 dark:bg-slate-800/60 dark:text-slate-300">
                    {metric}
                  </div>
                )}
              </CardContent>
              <div className="flex items-center justify-end border-t border-slate-100 px-5 py-3 dark:border-slate-800">
                <Link href={mod.workspaceHref ?? "/erp"}>
                  <Button size="sm" variant="outline">
                    Open Module
                    <ArrowUpRight className="h-3.5 w-3.5" aria-hidden="true" />
                  </Button>
                </Link>
              </div>
            </Card>
          );
        })}
      </div>
    </div>
  );
}
