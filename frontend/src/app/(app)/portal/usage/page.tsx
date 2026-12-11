import React from "react";
import Link from "next/link";
import { ArrowLeft, Database, Layers, Users } from "lucide-react";
import { PageHeader } from "@/components/layout/PageHeader";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/Card";
import { DemoBanner } from "@/components/ui/DemoBanner";
import { StatCard } from "@/components/ui/StatCard";
import {
  DEMO_TEAM_MEMBERS,
  MARKETPLACE_MODULES,
  PORTAL_SUBSCRIPTION_DEMO,
} from "@/lib/demo-data";

export default function PortalUsagePage() {
  const seatPercent = Math.round(
    (DEMO_TEAM_MEMBERS.length / PORTAL_SUBSCRIPTION_DEMO.userLimit) * 100
  );
  const storagePercent = Math.round(
    (PORTAL_SUBSCRIPTION_DEMO.storageUsedGb /
      PORTAL_SUBSCRIPTION_DEMO.storageLimitGb) *
      100
  );

  return (
    <div className="space-y-6">
      <PageHeader
        title="Usage & Resources"
        description="Workspace seat utilization, database storage allocation, and resource limits."
        breadcrumbs={[
          { label: "Customer Portal", href: "/portal" },
          { label: "Usage & Resources" },
        ]}
        badge={<Badge tone="neutral">Demo Metrics</Badge>}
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
        title="Illustrative Resource Telemetry"
        description="Seat counts, storage usage, and legal entity quotas shown here are frontend demo values."
      />

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
        <StatCard
          label="User Seats (Demo)"
          value={`${DEMO_TEAM_MEMBERS.length} / ${PORTAL_SUBSCRIPTION_DEMO.userLimit}`}
          sublabel={`${seatPercent}% of plan allowance`}
          icon={<Users className="h-4 w-4" aria-hidden="true" />}
        />
        <StatCard
          label="Storage Used (Demo)"
          value={`${PORTAL_SUBSCRIPTION_DEMO.storageUsedGb} GB`}
          sublabel={`of ${PORTAL_SUBSCRIPTION_DEMO.storageLimitGb} GB (${storagePercent}%)`}
          icon={<Database className="h-4 w-4" aria-hidden="true" />}
        />
        <StatCard
          label="Active Modules"
          value={`7 / ${MARKETPLACE_MODULES.length}`}
          sublabel="Enabled in workspace"
          icon={<Layers className="h-4 w-4" aria-hidden="true" />}
        />
      </div>

      <Card>
        <CardHeader>
          <CardTitle className="text-base">
            Resource Allocation Breakdown (Demo)
          </CardTitle>
        </CardHeader>
        <CardContent className="space-y-4 text-xs">
          <div className="space-y-1.5">
            <div className="flex justify-between">
              <span className="font-medium text-slate-700 dark:text-slate-300">
                User Seats
              </span>
              <span className="font-semibold">
                {DEMO_TEAM_MEMBERS.length} /{" "}
                {PORTAL_SUBSCRIPTION_DEMO.userLimit}
              </span>
            </div>
            <div className="h-2 w-full overflow-hidden rounded-full bg-slate-200 dark:bg-slate-800">
              <div
                className="h-full rounded-full bg-teal-600"
                style={{ width: `${seatPercent}%` }}
              />
            </div>
          </div>

          <div className="space-y-1.5">
            <div className="flex justify-between">
              <span className="font-medium text-slate-700 dark:text-slate-300">
                PostgreSQL & Document Storage
              </span>
              <span className="font-semibold">
                {PORTAL_SUBSCRIPTION_DEMO.storageUsedGb} /{" "}
                {PORTAL_SUBSCRIPTION_DEMO.storageLimitGb} GB
              </span>
            </div>
            <div className="h-2 w-full overflow-hidden rounded-full bg-slate-200 dark:bg-slate-800">
              <div
                className="h-full rounded-full bg-teal-600"
                style={{ width: `${storagePercent}%` }}
              />
            </div>
          </div>

          <div className="flex justify-between border-t border-slate-100 pt-3 dark:border-slate-800">
            <span className="text-slate-500">Legal Entities Configured</span>
            <span className="font-semibold text-slate-900 dark:text-slate-100">
              {PORTAL_SUBSCRIPTION_DEMO.legalEntitiesUsed} of{" "}
              {PORTAL_SUBSCRIPTION_DEMO.legalEntitiesLimit} (Demo)
            </span>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
