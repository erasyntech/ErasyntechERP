"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import {
  ArrowUpRight,
  BarChart3,
  Building2,
  Calculator,
  CheckCircle2,
  Clock,
  Factory,
  FolderKanban,
  Layers,
  Package,
  ShieldAlert,
  ShieldCheck,
  ShoppingBag,
  ShoppingCart,
  Truck,
  type LucideIcon,
} from "lucide-react";
import { useAuth } from "@/components/auth/AuthContext";
import { Badge } from "@/components/ui/Badge";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/Card";
import { DataTable, type ColumnDef } from "@/components/ui/DataTable";
import { EmptyState, ErrorState, LoadingState } from "@/components/ui/States";
import { bffApi, type DashboardSummaryResponse } from "@/lib/bff-client";
import {
  ERP_DEMO_ACTIVITY,
  ERP_DEMO_TASKS,
  ERP_DEMO_TRANSACTIONS,
  type DemoActivityEvent,
  type DemoBusinessTransaction,
} from "@/lib/demo-data";
import { PHASE1_UI_BOUNDARY } from "@/lib/erp-boundary";
import { ERP_NAVIGATION_ITEMS } from "@/lib/navigation";
import type { NavGroupId } from "@/types/erp";

const MODULE_ICONS: Partial<Record<NavGroupId, LucideIcon>> = {
  organization: Building2,
  accounting: Calculator,
  sales: ShoppingBag,
  purchase: ShoppingCart,
  inventory: Package,
  manufacturing: Factory,
  shipment: Truck,
  projects: FolderKanban,
  timesheets: Clock,
  reports: BarChart3,
  administration: ShieldCheck,
};

const AVAILABLE_ADDONS = new Set<NavGroupId>(["manufacturing", "shipment"]);

export function BusinessOverviewBanner() {
  const { status, session } = useAuth();

  if (status === "authenticated" && session) {
    return (
      <div className="rounded-xl border border-emerald-200 bg-emerald-50/70 p-4 dark:border-emerald-900/60 dark:bg-emerald-950/30">
        <div className="flex flex-col gap-2 sm:flex-row sm:items-center sm:justify-between">
          <div className="flex items-start gap-3">
            <Layers
              className="mt-0.5 h-5 w-5 shrink-0 text-emerald-700 dark:text-emerald-400"
              aria-hidden="true"
            />
            <div>
              <h2 className="text-sm font-semibold text-emerald-950 dark:text-emerald-100">
                Connected to Tryton ERP via Python BFF
              </h2>
              <p className="mt-0.5 text-xs text-emerald-800 dark:text-emerald-300">
                Active Tenant: <code>{session.context.tenant_id}</code> · Company
                #{session.context.company_id} · Role:{" "}
                <strong>{session.user.role}</strong>
              </p>
            </div>
          </div>
          <Badge tone="success" className="self-start sm:self-center">
            Live BFF Connected
          </Badge>
        </div>
      </div>
    );
  }

  return (
    <div className="rounded-xl border border-teal-200 bg-teal-50/70 p-4 dark:border-teal-900/60 dark:bg-teal-950/30">
      <div className="flex flex-col gap-2 sm:flex-row sm:items-center sm:justify-between">
        <div className="flex items-start gap-3">
          <Layers
            className="mt-0.5 h-5 w-5 shrink-0 text-teal-700 dark:text-teal-400"
            aria-hidden="true"
          />
          <div>
            <h2 className="text-sm font-semibold text-teal-950 dark:text-teal-100">
              Preview Mode — Sign in for live Tryton ERP data
            </h2>
            <p className="mt-0.5 text-xs text-teal-800 dark:text-teal-300">
              Operational panels below show clearly labeled demo previews.{" "}
              <Link href="/login" className="font-semibold underline">
                Sign in via the BFF
              </Link>{" "}
              to load live tenant records.
            </p>
          </div>
        </div>
        <Badge tone="info" className="self-start sm:self-center">
          Unauthenticated Preview
        </Badge>
      </div>
    </div>
  );
}

export function KpiGrid() {
  const { status } = useAuth();
  const [summary, setSummary] = useState<DashboardSummaryResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (status !== "authenticated") {
      return;
    }
    let cancelled = false;
    bffApi
      .getDashboardSummary()
      .then((data) => {
        if (!cancelled) {
          setSummary(data);
          setError(null);
          setLoading(false);
        }
      })
      .catch((err: Error) => {
        if (!cancelled) {
          setError(err.message);
          setLoading(false);
        }
      });
    return () => {
      cancelled = true;
    };
  }, [status]);

  if (status === "authenticated") {
    if (loading) return <LoadingState label="Loading live ERP metrics..." />;
    if (error) return <ErrorState description={error} />;
    if (summary) {
      const cards = [
        {
          id: "sales",
          label: "Sales Orders",
          val: summary.counts.sales,
          note: "Tryton sale.sale",
        },
        {
          id: "purchases",
          label: "Purchase Orders",
          val: summary.counts.purchases,
          note: "Tryton purchase.purchase",
        },
        {
          id: "products",
          label: "Products & Inventory",
          val: summary.counts.products,
          note: "Tryton product.product",
        },
        {
          id: "invoices",
          label: "Invoices (AR/AP)",
          val: summary.counts.invoices,
          note: "Tryton account.invoice",
        },
      ];
      return (
        <section aria-label="Live ERP Summary">
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
            {cards.map((c) => (
              <Card key={c.id}>
                <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                  <CardTitle className="text-sm font-medium text-slate-600 dark:text-slate-300">
                    {c.label}
                  </CardTitle>
                  <Badge tone={c.val !== null ? "success" : "neutral"}>
                    {c.val !== null ? "Live" : "Restricted"}
                  </Badge>
                </CardHeader>
                <CardContent>
                  <div className="text-2xl font-bold tracking-tight text-slate-900 dark:text-slate-100">
                    {c.val !== null ? c.val : "—"}
                  </div>
                  <p className="mt-1 text-xs text-slate-500 dark:text-slate-400">
                    {c.val !== null
                      ? `Company #${summary.company_id} · ${c.note}`
                      : "Permission or entitlement not granted"}
                  </p>
                </CardContent>
              </Card>
            ))}
          </div>
        </section>
      );
    }
  }

  const kpis = PHASE1_UI_BOUNDARY.getDashboardKpiSlots();

  return (
    <section aria-label="Business KPI Overview">
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        {kpis.map((kpi) => (
          <Card key={kpi.id}>
            <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
              <CardTitle className="text-sm font-medium text-slate-600 dark:text-slate-300">
                {kpi.label}
              </CardTitle>
              <Badge tone="neutral">Sign in required</Badge>
            </CardHeader>
            <CardContent>
              <div className="text-2xl font-bold tracking-tight text-slate-900 dark:text-slate-100">
                {kpi.valueLabel}
              </div>
              <p className="mt-1 text-xs text-slate-500 dark:text-slate-400">
                {kpi.statusNote}
              </p>
            </CardContent>
          </Card>
        ))}
      </div>
    </section>
  );
}

export function OperationalOverviewSection() {
  const txCols: ColumnDef<DemoBusinessTransaction>[] = [
    { key: "ref", header: "Document", render: (r) => r.reference },
    { key: "module", header: "Module", render: (r) => r.module },
    { key: "party", header: "Counterparty / Route", render: (r) => r.party },
    { key: "amount", header: "Amount / Qty", align: "right", render: (r) => r.amount },
    {
      key: "status",
      header: "Status",
      render: (r) => <Badge tone="info">{r.status}</Badge>,
    },
  ];

  return (
    <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
      <div className="space-y-4 lg:col-span-7">
        <DataTable
          columns={txCols}
          rows={ERP_DEMO_TRANSACTIONS}
          getRowKey={(r) => r.id}
          toolbar={
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div>
                <h3 className="text-sm font-semibold text-slate-900 dark:text-slate-100">
                  Sales, Purchase & Accounting Transactions
                </h3>
                <p className="text-xs text-slate-500 dark:text-slate-400">
                  Recent commercial and ledger activity (Demo Preview)
                </p>
              </div>
              <Badge tone="warning">Demo Preview</Badge>
            </div>
          }
          footerNote="Sample transaction preview. Live Tryton records load inside each module view after BFF sign-in."
        />
      </div>

      <div className="space-y-4 lg:col-span-5">
        <Card className="h-full">
          <CardHeader className="flex flex-row items-center justify-between border-b border-slate-100 pb-3 dark:border-slate-800">
            <div>
              <CardTitle className="text-sm">
                Inventory & Manufacturing Snapshot
              </CardTitle>
              <p className="mt-0.5 text-xs text-slate-500 dark:text-slate-400">
                Warehouse stock & production readiness (Demo)
              </p>
            </div>
            <Badge tone="warning">Demo Preview</Badge>
          </CardHeader>
          <CardContent className="space-y-4 pt-4 text-xs">
            <div className="grid grid-cols-2 gap-3">
              <div className="rounded-lg border border-slate-200 bg-slate-50/70 p-3 dark:border-slate-800 dark:bg-slate-950/50">
                <span className="text-slate-500 dark:text-slate-400">
                  Active SKUs (Demo)
                </span>
                <p className="mt-1 text-lg font-bold text-slate-900 dark:text-white">
                  1,240
                </p>
                <p className="text-[11px] text-slate-500">4 Warehouses</p>
              </div>
              <div className="rounded-lg border border-slate-200 bg-slate-50/70 p-3 dark:border-slate-800 dark:bg-slate-950/50">
                <span className="text-slate-500 dark:text-slate-400">
                  Pending Moves (Demo)
                </span>
                <p className="mt-1 text-lg font-bold text-slate-900 dark:text-white">
                  18
                </p>
                <p className="text-[11px] text-amber-600 dark:text-amber-400">
                  1 low-stock alert
                </p>
              </div>
            </div>

            <div className="rounded-lg border border-slate-200 p-3 dark:border-slate-800">
              <div className="flex items-center justify-between">
                <span className="font-semibold text-slate-800 dark:text-slate-200">
                  Manufacturing Overview (Add-on Demo)
                </span>
                <Badge tone="neutral">Available Add-on</Badge>
              </div>
              <p className="mt-1 text-slate-500 dark:text-slate-400">
                12 sample work orders · 91% on-schedule in Marketplace preview.
              </p>
              <Link
                href="/manufacturing"
                className="mt-2 inline-block font-medium text-teal-700 hover:underline dark:text-teal-400"
              >
                Inspect Manufacturing →
              </Link>
            </div>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}

export function AnalyticsPlaceholderCard() {
  return (
    <Card className="h-full">
      <CardHeader className="flex flex-row items-center justify-between">
        <div>
          <CardTitle>Financial & Operational Analytics</CardTitle>
          <p className="mt-0.5 text-xs text-slate-500 dark:text-slate-400">
            Verified Tryton report series container
          </p>
        </div>
        <Badge tone="neutral">Awaiting Live Reports</Badge>
      </CardHeader>
      <CardContent>
        <EmptyState
          title="No live chart series connected yet"
          description="Revenue, cash-flow, and inventory turnover charts will bind to verified Tryton reports once Accounting and Stock modules are populated."
        />
      </CardContent>
    </Card>
  );
}

export function RecentActivityCard() {
  const cols: ColumnDef<DemoActivityEvent>[] = [
    { key: "desc", header: "Activity", render: (r) => r.description },
    { key: "mod", header: "Module", render: (r) => r.module },
    { key: "ts", header: "Timestamp", render: (r) => r.timestamp },
    {
      key: "status",
      header: "Status",
      render: (r) => (
        <Badge
          tone={
            r.status === "Completed (Demo)"
              ? "success"
              : r.status === "Pending (Demo)"
                ? "warning"
                : "neutral"
          }
        >
          {r.status}
        </Badge>
      ),
    },
  ];

  return (
    <DataTable
      columns={cols}
      rows={ERP_DEMO_ACTIVITY}
      getRowKey={(r) => r.id}
      toolbar={
        <div className="flex items-center justify-between">
          <div>
            <h3 className="text-sm font-semibold text-slate-900 dark:text-slate-100">
              Recent Activity Timeline
            </h3>
            <p className="text-xs text-slate-500 dark:text-slate-400">
              Cross-module workflow events (Demo Data)
            </p>
          </div>
          <Badge tone="warning">Demo</Badge>
        </div>
      }
      footerNote="Simulated activity timeline. Live audit events connect via Tryton workflow hooks."
    />
  );
}

export function ModuleShortcutsCard({
  filterQuery = "",
}: {
  filterQuery?: string;
}) {
  const priorityOrder: NavGroupId[] = [
    "accounting",
    "sales",
    "purchase",
    "inventory",
    "organization",
    "manufacturing",
    "shipment",
    "projects",
    "timesheets",
    "reports",
    "administration",
  ];

  const allModules = priorityOrder
    .map((id) => ERP_NAVIGATION_ITEMS.find((item) => item.id === id))
    .filter((item): item is NonNullable<typeof item> => Boolean(item));

  const q = filterQuery.trim().toLowerCase();
  const visibleModules = q
    ? allModules.filter(
        (m) =>
          m.label.toLowerCase().includes(q) ||
          m.description.toLowerCase().includes(q)
      )
    : allModules;

  return (
    <Card>
      <CardHeader className="flex flex-row flex-wrap items-center justify-between gap-2">
        <div>
          <CardTitle>ERP Module Launcher</CardTitle>
          <p className="mt-0.5 text-xs text-slate-500 dark:text-slate-400">
            All 11 business domains — core & commercial modules prioritized
            first
          </p>
        </div>
        <Badge tone="info">{visibleModules.length} Modules</Badge>
      </CardHeader>
      <CardContent>
        <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">
          {visibleModules.map((mod) => {
            const Icon = MODULE_ICONS[mod.id] ?? Layers;
            const isAddOn = AVAILABLE_ADDONS.has(mod.id);
            return (
              <Link
                key={mod.id}
                href={mod.href}
                className="group flex flex-col justify-between rounded-xl border border-slate-200 p-3.5 transition-colors hover:border-teal-500/60 hover:bg-slate-50 dark:border-slate-800 dark:hover:border-teal-500/60 dark:hover:bg-slate-800/50"
              >
                <div>
                  <div className="flex items-center justify-between gap-2">
                    <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-slate-100 text-slate-700 group-hover:bg-teal-50 group-hover:text-teal-700 dark:bg-slate-800 dark:text-slate-300 dark:group-hover:bg-teal-950/60 dark:group-hover:text-teal-300">
                      <Icon className="h-4 w-4" aria-hidden="true" />
                    </div>
                    <Badge tone={isAddOn ? "warning" : "success"}>
                      {isAddOn ? "Available" : "Active"}
                    </Badge>
                  </div>
                  <p className="mt-2.5 text-sm font-semibold text-slate-900 group-hover:text-teal-700 dark:text-slate-100 dark:group-hover:text-teal-300">
                    {mod.label}
                  </p>
                  <p className="mt-1 line-clamp-2 text-xs text-slate-500 dark:text-slate-400">
                    {mod.description}
                  </p>
                </div>

                <div className="mt-3 flex items-center justify-between border-t border-slate-100 pt-2 text-[11px] font-medium text-teal-700 dark:border-slate-800 dark:text-teal-400">
                  <span>Open module</span>
                  <ArrowUpRight className="h-3.5 w-3.5" aria-hidden="true" />
                </div>
              </Link>
            );
          })}
        </div>
      </CardContent>
    </Card>
  );
}

export function AlertsCard() {
  const systemAlerts = PHASE1_UI_BOUNDARY.getPlaceholderNotifications();

  return (
    <Card className="h-full">
      <CardHeader className="flex flex-row items-center justify-between">
        <div>
          <CardTitle>Pending Tasks & Alerts</CardTitle>
          <p className="mt-0.5 text-xs text-slate-500 dark:text-slate-400">
            Approvals, low-stock notices & system status (Demo)
          </p>
        </div>
        <ShieldAlert className="h-4 w-4 text-amber-500" aria-hidden="true" />
      </CardHeader>
      <CardContent className="space-y-3">
        <ul className="space-y-2.5">
          {ERP_DEMO_TASKS.map((task) => (
            <li
              key={task.id}
              className="rounded-lg border border-slate-200 bg-slate-50/70 p-3 text-xs dark:border-slate-800 dark:bg-slate-950/60"
            >
              <div className="flex items-center justify-between gap-2">
                <Badge tone={task.severity === "warning" ? "warning" : "info"}>
                  {task.category}
                </Badge>
                <Link
                  href={task.href}
                  className="font-medium text-teal-700 hover:underline dark:text-teal-400"
                >
                  Open {task.module} →
                </Link>
              </div>
              <p className="mt-1.5 font-semibold text-slate-900 dark:text-slate-100">
                {task.title}
              </p>
              <p className="mt-0.5 text-slate-600 dark:text-slate-400">
                {task.detail}
              </p>
            </li>
          ))}
        </ul>

        <div className="border-t border-slate-100 pt-3 dark:border-slate-800">
          <p className="mb-2 text-[11px] font-semibold uppercase tracking-wider text-slate-400">
            System Notifications
          </p>
          <ul className="space-y-2">
            {systemAlerts.map((alert) => (
              <li
                key={alert.id}
                className="flex items-start gap-2 rounded-lg bg-slate-50 p-2.5 text-xs dark:bg-slate-800/50"
              >
                <CheckCircle2
                  className="mt-0.5 h-3.5 w-3.5 shrink-0 text-teal-600"
                  aria-hidden="true"
                />
                <div>
                  <span className="font-medium text-slate-800 dark:text-slate-200">
                    {alert.title}
                  </span>
                  <p className="text-slate-500 dark:text-slate-400">
                    {alert.message}
                  </p>
                </div>
              </li>
            ))}
          </ul>
        </div>
      </CardContent>
    </Card>
  );
}
