"use client";

import React, { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { ArrowRight, Boxes, CheckCircle2, Package, Wrench } from "lucide-react";
import { useAuth } from "@/components/auth/AuthContext";
import { useLocale } from "@/components/i18n/LocaleProvider";
import {
  InqilabButton,
  InqilabCard,
  InqilabFeedbackBanner,
  InqilabStatusBadge,
} from "@/components/inqilab/InqilabPrimitives";
import { InqilabWorkspaceShell } from "@/components/inqilab/InqilabWorkspaceShell";
import { EmptyState, ErrorState, LoadingState } from "@/components/ui/States";
import { formatNumber } from "@/i18n/formatters";
import { bffApi } from "@/lib/bff-client";

export default function InqilabDashboardPage() {
  const { hasPermission } = useAuth();
  const { locale } = useLocale();
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [availability, setAvailability] = useState<Record<string, unknown> | null>(null);
  const [categories, setCategories] = useState<Record<string, unknown> | null>(null);
  const [productCount, setProductCount] = useState<number>(0);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [availRes, catRes, prodRes] = await Promise.all([
        bffApi.inqilab.runReport("availability", { limit: 10 }),
        bffApi.inqilab.runReport("category-summary", { limit: 10 }),
        hasPermission("product:read")
          ? bffApi.inqilab.listProducts(0, 1)
          : Promise.resolve({ total: 0, items: [], offset: 0, limit: 1 }),
      ]);
      setAvailability(availRes);
      setCategories(catRes);
      setProductCount(prodRes.total);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load dashboard");
    } finally {
      setLoading(false);
    }
  }, [hasPermission]);

  useEffect(() => {
    let cancelled = false;
    Promise.resolve().then(() => {
      if (!cancelled) void load();
    });
    return () => {
      cancelled = true;
    };
  }, [load]);

  const availSummary = (availability?.summary as Record<string, number> | undefined) ?? {};
  const availItems = (availability?.items as Array<Record<string, unknown>> | undefined) ?? [];
  const catItems = (categories?.items as Array<Record<string, unknown>> | undefined) ?? [];

  return (
    <InqilabWorkspaceShell
      title="Inventory Dashboard"
      subtitle="Physical assets, availability, maintenance, and consumable stock overview"
      actions={
        hasPermission("asset:write") ? (
          <Link href="/workspace/inqilab/assets">
            <InqilabButton size="sm">Manage Assets</InqilabButton>
          </Link>
        ) : null
      }
    >
      <InqilabFeedbackBanner error={error} onClear={() => setError(null)} />

      {loading ? (
        <LoadingState label="Loading inventory metrics..." />
      ) : error ? (
        <ErrorState description={error} onRetry={() => void load()} />
      ) : (
        <>
          <section
            aria-label="Key Inventory Metrics"
            className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-5"
          >
            <InqilabCard>
              <div className="flex items-center justify-between">
                <span className="text-xs font-medium uppercase tracking-wide text-[#6B7280]">
                  Total Assets
                </span>
                <Package className="h-4 w-4 text-[#B91C1C]" aria-hidden="true" />
              </div>
              <p className="mt-2 text-2xl font-bold text-[#111827]">
                {formatNumber(availSummary.total_assets ?? 0, locale)}
              </p>
            </InqilabCard>

            <InqilabCard>
              <div className="flex items-center justify-between">
                <span className="text-xs font-medium uppercase tracking-wide text-[#6B7280]">
                  Available
                </span>
                <CheckCircle2 className="h-4 w-4 text-emerald-600" aria-hidden="true" />
              </div>
              <p className="mt-2 text-2xl font-bold text-[#111827]">
                {formatNumber(availSummary.available_count ?? 0, locale)}
              </p>
            </InqilabCard>

            <InqilabCard>
              <div className="flex items-center justify-between">
                <span className="text-xs font-medium uppercase tracking-wide text-[#6B7280]">
                  Assigned
                </span>
                <ArrowRight className="h-4 w-4 text-amber-600" aria-hidden="true" />
              </div>
              <p className="mt-2 text-2xl font-bold text-[#111827]">
                {formatNumber(availSummary.assigned_count ?? 0, locale)}
              </p>
            </InqilabCard>

            <InqilabCard>
              <div className="flex items-center justify-between">
                <span className="text-xs font-medium uppercase tracking-wide text-[#6B7280]">
                  In Maintenance
                </span>
                <Wrench className="h-4 w-4 text-[#B91C1C]" aria-hidden="true" />
              </div>
              <p className="mt-2 text-2xl font-bold text-[#111827]">
                {formatNumber(availSummary.in_maintenance_count ?? 0, locale)}
              </p>
            </InqilabCard>

            <InqilabCard>
              <div className="flex items-center justify-between">
                <span className="text-xs font-medium uppercase tracking-wide text-[#6B7280]">
                  Consumable SKUs
                </span>
                <Boxes className="h-4 w-4 text-[#B91C1C]" aria-hidden="true" />
              </div>
              <p className="mt-2 text-2xl font-bold text-[#111827]">
                {formatNumber(productCount, locale)}
              </p>
            </InqilabCard>
          </section>

          <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
            <InqilabCard>
              <div className="mb-4 flex items-center justify-between">
                <h2 className="text-sm font-semibold text-[#111827]">
                  Asset Availability Snapshot
                </h2>
                <Link
                  href="/workspace/inqilab/reports"
                  className="text-xs font-medium text-[#B91C1C] hover:text-[#7F1D1D]"
                >
                  View full report →
                </Link>
              </div>
              {availItems.length === 0 ? (
                <EmptyState
                  title="No physical assets yet"
                  description="Register your first physical asset in the Asset Register."
                />
              ) : (
                <div className="overflow-x-auto">
                  <table className="w-full text-left text-sm">
                    <thead>
                      <tr className="border-b border-[#E5E7EB] text-xs uppercase text-[#6B7280]">
                        <th className="py-2 pr-3">Code</th>
                        <th className="py-2 pr-3">Asset</th>
                        <th className="py-2 pr-3">Custodian</th>
                        <th className="py-2">Availability</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-[#E5E7EB]">
                      {availItems.map((row) => (
                        <tr key={String(row.asset_id)}>
                          <td className="py-2.5 pr-3 font-mono text-xs text-[#B91C1C]">
                            <Link href={`/workspace/inqilab/assets/detail?id=${row.asset_id}`}>
                              {String(row.asset_code)}
                            </Link>
                          </td>
                          <td className="py-2.5 pr-3 font-medium text-[#111827]">
                            {String(row.asset_name)}
                          </td>
                          <td className="py-2.5 pr-3 text-[#6B7280]">
                            {row.assigned_employee_name ? String(row.assigned_employee_name) : "—"}
                          </td>
                          <td className="py-2.5">
                            <InqilabStatusBadge status={String(row.availability_status)} />
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </InqilabCard>

            <InqilabCard>
              <div className="mb-4 flex items-center justify-between">
                <h2 className="text-sm font-semibold text-[#111827]">
                  Category Breakdown
                </h2>
                <Link
                  href="/workspace/inqilab/assets"
                  className="text-xs font-medium text-[#B91C1C] hover:text-[#7F1D1D]"
                >
                  Manage categories →
                </Link>
              </div>
              {catItems.length === 0 ? (
                <EmptyState
                  title="No categories configured"
                  description="Create asset categories to organize your register."
                />
              ) : (
                <div className="overflow-x-auto">
                  <table className="w-full text-left text-sm">
                    <thead>
                      <tr className="border-b border-[#E5E7EB] text-xs uppercase text-[#6B7280]">
                        <th className="py-2 pr-3">Code</th>
                        <th className="py-2 pr-3">Category</th>
                        <th className="py-2 pr-3">Total</th>
                        <th className="py-2">Active</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-[#E5E7EB]">
                      {catItems.map((c) => (
                        <tr key={String(c.category_id)}>
                          <td className="py-2.5 pr-3 font-mono text-xs text-[#6B7280]">
                            {String(c.category_code)}
                          </td>
                          <td className="py-2.5 pr-3 font-medium text-[#111827]">
                            {String(c.category_name)}
                          </td>
                          <td className="py-2.5 pr-3">
                            {formatNumber(Number(c.total_assets ?? 0), locale)}
                          </td>
                          <td className="py-2.5">
                            {formatNumber(Number(c.active_count ?? 0), locale)}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </InqilabCard>
          </div>
        </>
      )}
    </InqilabWorkspaceShell>
  );
}
