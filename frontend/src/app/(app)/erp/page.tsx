"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import {
  BarChart3,
  Building2,
  Calculator,
  Clock,
  Factory,
  FolderKanban,
  Layers,
  Package,
  Search,
  ShieldCheck,
  ShoppingBag,
  ShoppingCart,
  Truck,
  type LucideIcon,
} from "lucide-react";
import { useAuth } from "@/components/auth/AuthContext";
import { PageHeader } from "@/components/layout/PageHeader";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { Input } from "@/components/ui/Input";
import { Select } from "@/components/ui/Select";
import {
  SquareDashboardTile,
  type SquareDashboardTileProps,
  type TileAccent,
} from "@/components/ui/SquareDashboardTile";
import { bffApi, type DashboardSummaryResponse } from "@/lib/bff-client";
import { ERP_MODULE_DASHBOARDS } from "@/lib/module-dashboards";
import { ERP_NAVIGATION_ITEMS } from "@/lib/navigation";
import type { NavGroupId } from "@/types/erp";

const DEMO_ERP_COMPANIES = [
  { id: "1", label: "Dhaka HQ (Preview)" },
  { id: "2", label: "Chittagong Branch (Preview)" },
] as const;

type ErpModuleId = Exclude<NavGroupId, "dashboard" | "settings">;

const MODULE_ORDER: readonly ErpModuleId[] = [
  "organization",
  "accounting",
  "sales",
  "purchase",
  "inventory",
  "manufacturing",
  "shipment",
  "projects",
  "timesheets",
  "reports",
  "administration",
];

const MODULE_META: Record<ErpModuleId, { icon: LucideIcon; accent: TileAccent }> = {
  organization: { icon: Building2, accent: "navy" },
  accounting: { icon: Calculator, accent: "teal" },
  sales: { icon: ShoppingBag, accent: "emerald" },
  purchase: { icon: ShoppingCart, accent: "sky" },
  inventory: { icon: Package, accent: "indigo" },
  manufacturing: { icon: Factory, accent: "amber" },
  shipment: { icon: Truck, accent: "slate" },
  projects: { icon: FolderKanban, accent: "teal" },
  timesheets: { icon: Clock, accent: "sky" },
  reports: { icon: BarChart3, accent: "indigo" },
  administration: { icon: ShieldCheck, accent: "rose" },
};

export default function ErpDashboardPage() {
  const { status, session, switchCompany, isModuleEntitled } = useAuth();
  const [demoCompany, setDemoCompany] = useState("1");
  const [filterQuery, setFilterQuery] = useState("");
  const [summary, setSummary] = useState<DashboardSummaryResponse | null>(null);

  useEffect(() => {
    if (status !== "authenticated") return;
    let cancelled = false;
    bffApi
      .getDashboardSummary()
      .then((data) => {
        if (!cancelled) setSummary(data);
      })
      .catch(() => {
        // Summary stays null if BFF call fails; tiles gracefully fall back
      });
    return () => {
      cancelled = true;
    };
  }, [status]);

  const workspaceTitle =
    status === "authenticated" && session
      ? `ERP Workspace — Company #${session.context.company_id}`
      : "Unified ERP Workspace";

  const welcomeMessage =
    status === "authenticated" && session
      ? `Welcome back, ${session.user.display_name}. Select a business module tile to open its dashboard.`
      : "Select any ERP module tile below to open its dedicated operational dashboard.";

  const tiles: SquareDashboardTileProps[] = MODULE_ORDER.map((modId) => {
    const nav = ERP_NAVIGATION_ITEMS.find((item) => item.id === modId)!;
    const config = ERP_MODULE_DASHBOARDS[modId];
    const meta = MODULE_META[modId];
    const primaryMetric = config.metrics[0];

    let metricValue: string | undefined =
      status === "authenticated" ? primaryMetric?.demoValue : "Sign in required";
    let metricLabel = primaryMetric?.label;

    if (
      status === "authenticated" &&
      summary &&
      primaryMetric?.bffCountKey
    ) {
      const liveCount = summary.counts[primaryMetric.bffCountKey];
      if (liveCount !== null) {
        metricValue = `${liveCount} Live`;
        metricLabel = primaryMetric.label;
      }
    }

    const serverEntitled = isModuleEntitled(modId);
    const statusLabel =
      serverEntitled === null
        ? "Sign in required"
        : serverEntitled
          ? "Active"
          : "Available";
    const statusTone =
      serverEntitled === null
        ? ("neutral" as const)
        : serverEntitled
          ? ("success" as const)
          : ("warning" as const);

    const isInqilabInventorySession =
      status === "authenticated" &&
      session !== null &&
      (isModuleEntitled("inqilab_asset") === true ||
        session.user.role === "inqilab_manager" ||
        session.user.role === "inqilab_read_only");
    const tileHref =
      modId === "inventory" && isInqilabInventorySession
        ? "/workspace/inqilab"
        : nav.href;

    return {
      id: modId,
      title: nav.label,
      description: nav.description,
      icon: meta.icon,
      accent: meta.accent,
      statusLabel,
      statusTone,
      metricValue,
      metricLabel,
      href: tileHref,
      actionLabel: "Open Module",
    };
  });

  const q = filterQuery.trim().toLowerCase();
  const visibleTiles = q
    ? tiles.filter(
        (t) =>
          t.title.toLowerCase().includes(q) ||
          t.description.toLowerCase().includes(q)
      )
    : tiles;

  return (
    <div className="space-y-6">
      <PageHeader
        title={workspaceTitle}
        description={welcomeMessage}
        breadcrumbs={[{ label: "ERP Workspace" }]}
        badge={
          <Badge tone={status === "authenticated" ? "success" : "info"}>
            {status === "authenticated"
              ? "Connected"
              : "11 Business Modules"}
          </Badge>
        }
        actions={
          <div className="flex flex-wrap items-center gap-2">
            {status === "authenticated" && session ? (
              <Select
                aria-label="Select company"
                value={String(session.context.company_id)}
                onChange={(e) => void switchCompany(Number(e.target.value))}
                className="h-8 w-40 text-xs"
              >
                {session.context.allowed_company_ids.map((cid) => (
                  <option key={cid} value={cid}>
                    Company #{cid}
                  </option>
                ))}
              </Select>
            ) : (
              <Select
                aria-label="Select preview company"
                value={demoCompany}
                onChange={(e) => setDemoCompany(e.target.value)}
                className="h-8 w-48 text-xs"
              >
                {DEMO_ERP_COMPANIES.map((c) => (
                  <option key={c.id} value={c.id}>
                    {c.label}
                  </option>
                ))}
              </Select>
            )}
            <Link href="/portal">
              <Button variant="outline" size="sm">
                <Layers className="h-3.5 w-3.5" aria-hidden="true" />
                Customer Portal
              </Button>
            </Link>
            {status !== "authenticated" && (
              <Link href="/login">
                <Button size="sm">Sign In</Button>
              </Link>
            )}
          </div>
        }
      />

      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <p className="text-xs text-slate-500 dark:text-slate-400">
          {status === "authenticated"
            ? "Connected to your live workspace. Each tile opens a dedicated module dashboard."
            : "Sign in to access your organization's ERP modules and operational data."}
        </p>
        <div className="relative w-full sm:w-72">
          <Search
            className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400"
            aria-hidden="true"
          />
          <Input
            type="search"
            value={filterQuery}
            onChange={(e) => setFilterQuery(e.target.value)}
            placeholder="Filter ERP modules..."
            aria-label="Filter ERP modules"
            className="pl-9"
          />
        </div>
      </div>

      <section aria-label="ERP Module Launcher">
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">
          {visibleTiles.map((tile) => (
            <SquareDashboardTile key={tile.id} {...tile} />
          ))}
        </div>
      </section>
    </div>
  );
}
