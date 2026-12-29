"use client";

import React, { useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { ArrowLeft, Plus, RefreshCw } from "lucide-react";
import { useAuth } from "@/components/auth/AuthContext";
import { PageHeader } from "@/components/layout/PageHeader";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/Card";
import { DataTable, type ColumnDef } from "@/components/ui/DataTable";
import { Dialog } from "@/components/ui/Dialog";
import { FormField, Input } from "@/components/ui/Input";
import { StatCard } from "@/components/ui/StatCard";
import { ErrorState } from "@/components/ui/States";
import {
  bffApi,
  BffApiError,
  type DashboardSummaryResponse,
} from "@/lib/bff-client";
import { ERP_MODULE_DASHBOARDS } from "@/lib/module-dashboards";
import { ERP_NAVIGATION_ITEMS } from "@/lib/navigation";
import type { NavGroupId } from "@/types/erp";

const MODULE_ENDPOINTS: Partial<Record<NavGroupId, string>> = {
  organization: "/api/v1/organization/parties",
  accounting: "/api/v1/accounting/invoices",
  sales: "/api/v1/sales/orders",
  purchase: "/api/v1/purchases/orders",
  inventory: "/api/v1/products",
  manufacturing: "/api/v1/manufacturing/orders",
  shipment: "/api/v1/inventory/moves",
  projects: "/api/v1/projects",
  timesheets: "/api/v1/timesheets",
  administration: "/api/v1/admin/users",
};

export function ModuleFoundationView({ moduleId }: { moduleId: NavGroupId }) {
  const navItem = ERP_NAVIGATION_ITEMS.find((item) => item.id === moduleId);
  const moduleConfig =
    moduleId !== "dashboard" && moduleId !== "settings"
      ? ERP_MODULE_DASHBOARDS[moduleId]
      : undefined;

  const { status, hasPermission } = useAuth();
  const endpoint = MODULE_ENDPOINTS[moduleId];

  const [rows, setRows] = useState<Record<string, unknown>[]>([]);
  const [total, setTotal] = useState(0);
  const [summary, setSummary] = useState<DashboardSummaryResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [filterText, setFilterText] = useState("");
  const [createOpen, setCreateOpen] = useState(false);
  const [partyName, setPartyName] = useState("");
  const [partyCity, setPartyCity] = useState("");
  const [creating, setCreating] = useState(false);

  async function loadData() {
    if (status !== "authenticated" || !endpoint) {
      return;
    }
    setLoading(true);
    setError(null);
    try {
      const res = await bffApi.listEndpoint(endpoint, 0, 25);
      setRows(res.items);
      setTotal(res.total);
    } catch (err) {
      if (err instanceof BffApiError) {
        setError(err.message);
      } else {
        setError("Failed to fetch module records from BFF.");
      }
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    if (status !== "authenticated") {
      return;
    }
    let cancelled = false;

    bffApi
      .getDashboardSummary()
      .then((s) => {
        if (!cancelled) setSummary(s);
      })
      .catch(() => {});

    if (!endpoint) {
      return () => {
        cancelled = true;
      };
    }

    bffApi
      .listEndpoint(endpoint, 0, 25)
      .then((res) => {
        if (!cancelled) {
          setRows(res.items);
          setTotal(res.total);
          setError(null);
        }
      })
      .catch((err: unknown) => {
        if (!cancelled) {
          setError(
            err instanceof BffApiError
              ? err.message
              : "Failed to fetch module records from BFF."
          );
        }
      });
    return () => {
      cancelled = true;
    };
  }, [status, endpoint]);

  const filteredRows = useMemo(() => {
    const q = filterText.trim().toLowerCase();
    if (!q) return rows;
    return rows.filter((r) => JSON.stringify(r).toLowerCase().includes(q));
  }, [rows, filterText]);

  const columns: ColumnDef<Record<string, unknown>>[] = useMemo(() => {
    const first = rows[0];
    if (!first) {
      return [
        { key: "id", header: "ID", render: (r) => String(r.id ?? "—") },
        {
          key: "name",
          header: "Record",
          render: (r) => String(r.rec_name ?? r.name ?? "—"),
        },
      ];
    }
    return Object.keys(first)
      .slice(0, 5)
      .map((key) => ({
        key,
        header: key.replace(/_/g, " "),
        render: (r: Record<string, unknown>) => {
          const val = r[key];
          if (val && typeof val === "object" && "name" in val) {
            return String((val as { name: unknown }).name);
          }
          return val === null || val === undefined ? "—" : String(val);
        },
      }));
  }, [rows]);

  if (!navItem) return null;

  const canCreateParty =
    moduleId === "organization" &&
    status === "authenticated" &&
    hasPermission("party:write");

  return (
    <div className="space-y-6">
      <PageHeader
        title={navItem.label}
        description={moduleConfig?.subtitle ?? navItem.description}
        breadcrumbs={[
          { label: "ERP Workspace", href: "/erp" },
          { label: navItem.label },
        ]}
        badge={
          status === "authenticated" && endpoint ? (
            <Badge tone="success">BFF Connected</Badge>
          ) : (
            <Badge tone="warning">Auth Required / Preview</Badge>
          )
        }
        actions={
          <>
            <Link href="/erp">
              <Button variant="outline" size="sm">
                <ArrowLeft className="h-3.5 w-3.5" aria-hidden="true" />
                Back to Workspace
              </Button>
            </Link>
            <Button
              variant="outline"
              size="sm"
              onClick={() => void loadData()}
              disabled={status !== "authenticated" || !endpoint}
            >
              <RefreshCw className="h-3.5 w-3.5" aria-hidden="true" />
              Refresh
            </Button>
            {canCreateParty && (
              <Button size="sm" onClick={() => setCreateOpen(true)}>
                <Plus className="h-3.5 w-3.5" aria-hidden="true" />
                New Party
              </Button>
            )}
          </>
        }
      />

      {/* Module-specific KPI Summary */}
      {moduleConfig && (
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
          {moduleConfig.metrics.map((metric) => {
            const liveCount =
              status === "authenticated" && summary && metric.bffCountKey
                ? summary.counts[metric.bffCountKey]
                : null;
            return (
              <StatCard
                key={metric.label}
                label={metric.label}
                value={
                  liveCount !== null
                    ? liveCount
                    : status === "authenticated"
                      ? "—"
                      : "Sign in required"
                }
                sublabel={
                  liveCount !== null
                    ? `Company #${summary?.company_id} (Live Tryton)`
                    : `${navItem.label} preview metric`
                }
                badge={
                  <Badge tone={liveCount !== null ? "success" : "neutral"}>
                    {liveCount !== null
                      ? "Live"
                      : status === "authenticated"
                        ? "Ready"
                        : "Sign in required"}
                  </Badge>
                }
              />
            );
          })}
        </div>
      )}

      {/* Module-specific Focus Areas */}
      <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
        {moduleConfig?.focusAreas.map((area) => (
          <Card key={area.title}>
            <CardHeader className="pb-2">
              <CardTitle className="text-sm">{area.title}</CardTitle>
            </CardHeader>
            <CardContent className="text-xs text-slate-600 dark:text-slate-400">
              {area.detail}
            </CardContent>
          </Card>
        ))}
      </div>

      {error ? (
        <ErrorState description={error} onRetry={() => void loadData()} />
      ) : (
        <DataTable<Record<string, unknown>>
          columns={columns}
          rows={filteredRows}
          getRowKey={(row) => String(row.id ?? Math.random())}
          isLoading={loading}
          emptyTitle={
            status === "authenticated"
              ? `No ${navItem.label.toLowerCase()} records found`
              : `Sign in to view ${navItem.label.toLowerCase()} records`
          }
          emptyDescription={
            status === "authenticated"
              ? `Connected to ${endpoint ?? "BFF"}.`
              : "Protected ERP endpoints deny unauthenticated access by default."
          }
          toolbar={
            <div className="relative w-full sm:max-w-xs">
              <Input
                type="search"
                value={filterText}
                onChange={(e) => setFilterText(e.target.value)}
                placeholder={`Filter ${navItem.label.toLowerCase()}...`}
                aria-label={`Filter ${navItem.label}`}
              />
            </div>
          }
          footerNote={
            status === "authenticated"
              ? `Showing ${filteredRows.length} of ${total} record(s).`
              : "Sign in to load live company records."
          }
        />
      )}

      <Dialog
        open={createOpen}
        onClose={() => setCreateOpen(false)}
        title="Create Party"
        description="Creates a new partner or organization record in your active workspace."
      >
        <form
          className="space-y-4"
          onSubmit={async (e) => {
            e.preventDefault();
            if (!partyName.trim()) return;
            setCreating(true);
            try {
              await bffApi.createParty(partyName.trim(), partyCity.trim());
              setPartyName("");
              setPartyCity("");
              setCreateOpen(false);
              await loadData();
            } catch (err) {
              setError(err instanceof Error ? err.message : "Create failed");
            } finally {
              setCreating(false);
            }
          }}
        >
          <FormField id="party-name" label="Party Name" required>
            <Input
              id="party-name"
              value={partyName}
              onChange={(e) => setPartyName(e.target.value)}
              placeholder="Acme Partner Ltd"
            />
          </FormField>
          <FormField id="party-city" label="City">
            <Input
              id="party-city"
              value={partyCity}
              onChange={(e) => setPartyCity(e.target.value)}
              placeholder="Dhaka"
            />
          </FormField>
          <div className="flex justify-end gap-2">
            <Button
              variant="outline"
              size="sm"
              onClick={() => setCreateOpen(false)}
            >
              Cancel
            </Button>
            <Button type="submit" size="sm" isLoading={creating}>
              Save Party
            </Button>
          </div>
        </form>
      </Dialog>
    </div>
  );
}
