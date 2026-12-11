import React from "react";
import Link from "next/link";
import { ArrowLeft, CalendarClock, CreditCard, ShieldCheck, Users } from "lucide-react";
import { PageHeader } from "@/components/layout/PageHeader";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/Card";
import { DemoBanner } from "@/components/ui/DemoBanner";
import { PORTAL_SUBSCRIPTION_DEMO } from "@/lib/demo-data";

export default function PortalSubscriptionPage() {
  return (
    <div className="space-y-6">
      <PageHeader
        title="My Subscription"
        description="Current SaaS plan, billing cycle, renewal schedule, and user seat allowance."
        breadcrumbs={[
          { label: "Customer Portal", href: "/portal" },
          { label: "My Subscription" },
        ]}
        badge={<Badge tone="success">{PORTAL_SUBSCRIPTION_DEMO.status}</Badge>}
        actions={
          <div className="flex flex-wrap gap-2">
            <Link href="/portal">
              <Button variant="outline" size="sm">
                <ArrowLeft className="h-3.5 w-3.5" aria-hidden="true" />
                Back to Portal
              </Button>
            </Link>
            <Link href="/pricing">
              <Button size="sm">Manage Subscription (Demo)</Button>
            </Link>
          </div>
        }
      />

      <DemoBanner
        title="Illustrative Subscription State"
        description="Plan details, renewal dates, and commercial pricing are illustrative demo values."
      />

      <Card>
        <CardHeader className="flex flex-row flex-wrap items-center justify-between gap-2 border-b border-slate-100 pb-4 dark:border-slate-800">
          <div className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-teal-50 text-teal-700 dark:bg-teal-950/60 dark:text-teal-300">
              <CreditCard className="h-5 w-5" aria-hidden="true" />
            </div>
            <div>
              <CardTitle className="text-lg">
                {PORTAL_SUBSCRIPTION_DEMO.planName}
              </CardTitle>
              <p className="text-xs text-slate-500 dark:text-slate-400">
                {PORTAL_SUBSCRIPTION_DEMO.billingCycle}
              </p>
            </div>
          </div>
          <Badge tone="success">{PORTAL_SUBSCRIPTION_DEMO.status}</Badge>
        </CardHeader>

        <CardContent className="grid grid-cols-1 gap-4 pt-5 sm:grid-cols-2 lg:grid-cols-4">
          <div className="rounded-lg border border-slate-200 p-4 dark:border-slate-800">
            <span className="text-xs text-slate-500 dark:text-slate-400">
              Billing Cycle
            </span>
            <p className="mt-1 text-sm font-semibold text-slate-900 dark:text-white">
              Monthly (Illustrative)
            </p>
          </div>
          <div className="rounded-lg border border-slate-200 p-4 dark:border-slate-800">
            <span className="flex items-center gap-1 text-xs text-slate-500 dark:text-slate-400">
              <CalendarClock className="h-3.5 w-3.5 text-teal-600" />
              Next Renewal Date
            </span>
            <p className="mt-1 text-sm font-semibold text-slate-900 dark:text-white">
              {PORTAL_SUBSCRIPTION_DEMO.nextRenewalDate}
            </p>
          </div>
          <div className="rounded-lg border border-slate-200 p-4 dark:border-slate-800">
            <span className="flex items-center gap-1 text-xs text-slate-500 dark:text-slate-400">
              <Users className="h-3.5 w-3.5 text-teal-600" />
              User Allowance
            </span>
            <p className="mt-1 text-sm font-semibold text-slate-900 dark:text-white">
              Up to {PORTAL_SUBSCRIPTION_DEMO.userLimit} users
            </p>
          </div>
          <div className="rounded-lg border border-slate-200 p-4 dark:border-slate-800">
            <span className="flex items-center gap-1 text-xs text-slate-500 dark:text-slate-400">
              <ShieldCheck className="h-3.5 w-3.5 text-teal-600" />
              Database Topology
            </span>
            <p className="mt-1 text-sm font-semibold text-slate-900 dark:text-white">
              Database per Customer
            </p>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
