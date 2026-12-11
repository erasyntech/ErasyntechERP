"use client";

import React, { useState } from "react";
import Link from "next/link";
import {
  Activity,
  Building2,
  Compass,
  CreditCard,
  Layers,
  Receipt,
  Settings,
  Users,
  Wrench,
} from "lucide-react";
import { useAuth } from "@/components/auth/AuthContext";
import { PageHeader } from "@/components/layout/PageHeader";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { DemoBanner } from "@/components/ui/DemoBanner";
import { Select } from "@/components/ui/Select";
import {
  SquareDashboardTile,
  type SquareDashboardTileProps,
} from "@/components/ui/SquareDashboardTile";
import {
  DEMO_BILLING_HISTORY,
  DEMO_TEAM_MEMBERS,
  INITIAL_CUSTOM_SERVICE_REQUESTS,
  MARKETPLACE_MODULES,
  PORTAL_SUBSCRIPTION_DEMO,
} from "@/lib/demo-data";

const DEMO_PORTAL_WORKSPACES = [
  { id: "ws-1", label: "Dhaka HQ Workspace (Demo)" },
  { id: "ws-2", label: "Chittagong Branch (Demo)" },
] as const;

export default function CustomerPortalPage() {
  const { status, session, switchCompany } = useAuth();
  const [demoWorkspace, setDemoWorkspace] = useState("ws-1");

  const purchasedCount = 7;
  const availableCount = MARKETPLACE_MODULES.length - purchasedCount;

  const portalTiles: readonly SquareDashboardTileProps[] = [
    {
      id: "my-subscription",
      title: "My Subscription",
      description:
        "Review your current SaaS plan, billing cycle, renewal schedule, and user seat allowance.",
      icon: CreditCard,
      accent: "teal",
      statusLabel: PORTAL_SUBSCRIPTION_DEMO.status,
      statusTone: "success",
      metricValue: PORTAL_SUBSCRIPTION_DEMO.planName,
      metricLabel: "Renews Jan 2027 (Demo)",
      href: "/portal/subscription",
      actionLabel: "Manage Plan",
    },
    {
      id: "my-modules",
      title: "My Modules",
      description:
        "Inspect purchased ERP modules, active entitlements, and launch directly into module workspaces.",
      icon: Layers,
      accent: "navy",
      statusLabel: `${purchasedCount} Active`,
      statusTone: "success",
      metricValue: `${purchasedCount} / ${MARKETPLACE_MODULES.length}`,
      metricLabel: "Enabled modules",
      href: "/portal/modules",
      actionLabel: "View Modules",
    },
    {
      id: "explore-services",
      title: "Explore Services",
      description:
        "Discover additional Tryton ERP modules, preview features, and review illustrative add-on pricing.",
      icon: Compass,
      accent: "sky",
      statusLabel: `${availableCount} Available`,
      statusTone: "info",
      metricValue: `${availableCount} Add-ons`,
      metricLabel: "Marketplace catalog",
      href: "/portal/explore",
      actionLabel: "Explore",
    },
    {
      id: "usage-resources",
      title: "Usage & Resources",
      description:
        "Monitor workspace seat utilization, database storage allocation, and legal entity limits.",
      icon: Activity,
      accent: "emerald",
      statusLabel: "Demo Metrics",
      statusTone: "neutral",
      metricValue: `${PORTAL_SUBSCRIPTION_DEMO.storageUsedGb} / ${PORTAL_SUBSCRIPTION_DEMO.storageLimitGb} GB`,
      metricLabel: "Storage used (Demo)",
      href: "/portal/usage",
      actionLabel: "View Usage",
    },
    {
      id: "billing-payments",
      title: "Billing & Payments",
      description:
        "Access illustrative invoice history, billing summaries, and simulated payment statuses.",
      icon: Receipt,
      accent: "amber",
      statusLabel: "Illustrative",
      statusTone: "warning",
      metricValue: `${DEMO_BILLING_HISTORY.length} Invoices`,
      metricLabel: "Demo billing history",
      href: "/portal/billing",
      actionLabel: "View Billing",
    },
    {
      id: "team-management",
      title: "Team Management",
      description:
        "Manage workspace employees, assign roles, review access status, and invite team members.",
      icon: Users,
      accent: "indigo",
      statusLabel: `${DEMO_TEAM_MEMBERS.length} Seats`,
      statusTone: "info",
      metricValue: `${DEMO_TEAM_MEMBERS.length} / ${PORTAL_SUBSCRIPTION_DEMO.userLimit}`,
      metricLabel: "Active & invited (Demo)",
      href: "/portal/team",
      actionLabel: "Manage Team",
    },
    {
      id: "custom-services",
      title: "Custom Services",
      description:
        "Submit custom ERP requests, review simulated quotations, and track development milestones.",
      icon: Wrench,
      accent: "rose",
      statusLabel: "Demo Portal",
      statusTone: "warning",
      metricValue: `${INITIAL_CUSTOM_SERVICE_REQUESTS.length} Requests`,
      metricLabel: "Active & quoted (Demo)",
      href: "/portal/custom-services",
      actionLabel: "View Requests",
    },
    {
      id: "workspace-settings",
      title: "Workspace Settings",
      description:
        "Configure company details, tenant isolation context, localization, and workspace preferences.",
      icon: Settings,
      accent: "slate",
      statusLabel: status === "authenticated" ? "BFF Linked" : "Preview",
      statusTone: status === "authenticated" ? "success" : "neutral",
      metricValue:
        status === "authenticated" && session
          ? `Company #${session.context.company_id}`
          : "Dhaka HQ (Demo)",
      metricLabel: "Active workspace",
      href: "/portal/workspace",
      actionLabel: "Configure",
    },
  ];

  return (
    <div className="space-y-6">
      <PageHeader
        title="Customer Portal"
        description="Select a control center tile to open its dedicated dashboard for subscriptions, modules, usage, billing, team, or workspace settings."
        breadcrumbs={[
          { label: "ERP Workspace", href: "/erp" },
          { label: "Customer Portal" },
        ]}
        badge={
          <Badge tone={status === "authenticated" ? "success" : "warning"}>
            {status === "authenticated" ? "Connected" : "Demo Preview"}
          </Badge>
        }
        actions={
          <div className="flex flex-wrap items-center gap-2">
            {status === "authenticated" && session ? (
              <Select
                aria-label="Select authorized company"
                value={String(session.context.company_id)}
                onChange={(e) => void switchCompany(Number(e.target.value))}
                className="h-8 w-44 text-xs"
              >
                {session.context.allowed_company_ids.map((cid) => (
                  <option key={cid} value={cid}>
                    Company #{cid}
                  </option>
                ))}
              </Select>
            ) : (
              <Select
                aria-label="Select demo workspace"
                value={demoWorkspace}
                onChange={(e) => setDemoWorkspace(e.target.value)}
                className="h-8 w-52 text-xs"
              >
                {DEMO_PORTAL_WORKSPACES.map((ws) => (
                  <option key={ws.id} value={ws.id}>
                    {ws.label}
                  </option>
                ))}
              </Select>
            )}
            <Link href="/erp">
              <Button size="sm">
                <Building2 className="h-3.5 w-3.5" aria-hidden="true" />
                ERP Workspace
              </Button>
            </Link>
          </div>
        }
      />

      <DemoBanner
        title="Customer Portal Preview"
        description="Each tile below opens a dedicated dashboard. Subscription, billing, usage, and team data are simulated demo previews."
      />

      <section aria-label="Customer Portal Tiles">
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">
          {portalTiles.map((tile) => (
            <SquareDashboardTile key={tile.id} {...tile} />
          ))}
        </div>
      </section>
    </div>
  );
}
