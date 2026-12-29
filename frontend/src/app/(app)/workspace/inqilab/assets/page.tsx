"use client";

import React, { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { useAuth } from "@/components/auth/AuthContext";
import {
  InqilabButton,
  InqilabCard,
  InqilabFeedbackBanner,
  InqilabStatusBadge,
} from "@/components/inqilab/InqilabPrimitives";
import { InqilabWorkspaceShell } from "@/components/inqilab/InqilabWorkspaceShell";
import { EmptyState, ErrorState, LoadingState } from "@/components/ui/States";
import { bffApi } from "@/lib/bff-client";

export default function InqilabAssetsPage() {
  const { hasPermission } = useAuth();
  const [tab, setTab] = useState<"assets" | "categories">("assets");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  const [assets, setAssets] = useState<Array<Record<string, unknown>>>([]);
  const [totalAssets, setTotalAssets] = useState(0);
  const [categories, setCategories] = useState<Array<Record<string, unknown>>>([]);
  const [locations, setLocations] = useState<Array<Record<string, unknown>>>([]);

  const [statusFilter, setStatusFilter] = useState("");
  const [catFilter, setCatFilter] = useState("");
  const [offset, setOffset] = useState(0);

  // Create asset form
  const [assetName, setAssetName] = useState("");
  const [assetCatId, setAssetCatId] = useState("");
  const [assetLocId, setAssetLocId] = useState("");
  const [assetSerial, setAssetSerial] = useState("");
  const [assetBrand, setAssetBrand] = useState("");
  const [assetModel, setAssetModel] = useState("");
  const [assetPurchaseDate, setAssetPurchaseDate] = useState("");

  // Create category form
  const [catName, setCatName] = useState("");
  const [catCode, setCatCode] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const canWrite = hasPermission("asset:write");

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [aRes, cRes, lRes] = await Promise.all([
        bffApi.inqilab.listAssets({
          offset,
          limit: 20,
          status: statusFilter || undefined,
          category_id: catFilter || undefined,
        }),
        bffApi.inqilab.listCategories(0, 100),
        hasPermission("inventory:read")
          ? bffApi.inqilab.listLocations(0, 100)
          : Promise.resolve({ items: [], total: 0, offset: 0, limit: 100 }),
      ]);
      setAssets(aRes.items);
      setTotalAssets(aRes.total);
      setCategories(cRes.items);
      setLocations(
        lRes.items.filter(
          (l) => l.type === "warehouse" || l.type === "storage"
        )
      );
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load assets");
    } finally {
      setLoading(false);
    }
  }, [offset, statusFilter, catFilter, hasPermission]);

  useEffect(() => {
    let cancelled = false;
    Promise.resolve().then(() => {
      if (!cancelled) void load();
    });
    return () => {
      cancelled = true;
    };
  }, [load]);

  const handleCreateAsset = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!assetName.trim() || !assetCatId || !assetLocId) return;
    setSubmitting(true);
    setError(null);
    setSuccess(null);
    try {
      const created = await bffApi.inqilab.createAsset({
        name: assetName.trim(),
        category_id: Number(assetCatId),
        location_id: Number(assetLocId),
        serial_number: assetSerial.trim() || null,
        brand: assetBrand.trim() || null,
        model_name: assetModel.trim() || null,
        purchase_date: assetPurchaseDate || null,
      });
      setAssetName("");
      setAssetSerial("");
      setAssetBrand("");
      setAssetModel("");
      setSuccess(`Registered physical asset ${String(created.asset_code)}.`);
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to register asset");
    } finally {
      setSubmitting(false);
    }
  };

  const handleCreateCategory = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!catName.trim() || !catCode.trim()) return;
    setSubmitting(true);
    setError(null);
    setSuccess(null);
    try {
      await bffApi.inqilab.createCategory({
        name: catName.trim(),
        code: catCode.trim(),
      });
      setCatName("");
      setCatCode("");
      setSuccess("Asset category created.");
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to create category");
    } finally {
      setSubmitting(false);
    }
  };

  const handleTransition = async (assetId: number, action: "activate" | "retire" | "dispose") => {
    setError(null);
    setSuccess(null);
    try {
      const res = await bffApi.inqilab.transitionAsset(assetId, action);
      setSuccess(`Asset ${String(res.asset_code)} transitioned to ${String(res.status)}.`);
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Transition failed");
    }
  };

  return (
    <InqilabWorkspaceShell
      title="Physical Asset Register"
      subtitle="Register fixed assets, manage categories, and control lifecycle states"
    >
      <InqilabFeedbackBanner
        error={error}
        success={success}
        onClear={() => {
          setError(null);
          setSuccess(null);
        }}
      />

      <div className="flex gap-2 border-b border-[#E5E7EB]">
        <button
          type="button"
          onClick={() => setTab("assets")}
          className={`border-b-2 px-4 py-2 text-sm font-medium cursor-pointer ${
            tab === "assets"
              ? "border-[#B91C1C] text-[#B91C1C]"
              : "border-transparent text-[#6B7280] hover:text-[#111827]"
          }`}
        >
          Assets ({totalAssets})
        </button>
        <button
          type="button"
          onClick={() => setTab("categories")}
          className={`border-b-2 px-4 py-2 text-sm font-medium cursor-pointer ${
            tab === "categories"
              ? "border-[#B91C1C] text-[#B91C1C]"
              : "border-transparent text-[#6B7280] hover:text-[#111827]"
          }`}
        >
          Categories ({categories.length})
        </button>
      </div>

      {tab === "assets" ? (
        <>
          {canWrite && (
            <InqilabCard>
              <h2 className="mb-3 text-sm font-semibold text-[#111827]">
                Register New Physical Asset
              </h2>
              <form onSubmit={handleCreateAsset} className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-4">
                <input
                  type="text"
                  required
                  placeholder="Asset name *"
                  aria-label="Asset name"
                  value={assetName}
                  onChange={(e) => setAssetName(e.target.value)}
                  className="rounded-lg border border-[#E5E7EB] px-3 py-2 text-sm"
                />
                <select
                  required
                  aria-label="Asset category"
                  value={assetCatId}
                  onChange={(e) => setAssetCatId(e.target.value)}
                  className="rounded-lg border border-[#E5E7EB] bg-[#FFFFFF] px-3 py-2 text-sm"
                >
                  <option value="">Select category *</option>
                  {categories.map((c) => (
                    <option key={String(c.id)} value={String(c.id)}>
                      {String(c.code)} — {String(c.name)}
                    </option>
                  ))}
                </select>
                <select
                  required
                  aria-label="Asset location"
                  value={assetLocId}
                  onChange={(e) => setAssetLocId(e.target.value)}
                  className="rounded-lg border border-[#E5E7EB] bg-[#FFFFFF] px-3 py-2 text-sm"
                >
                  <option value="">Select location *</option>
                  {locations.map((l) => (
                    <option key={String(l.id)} value={String(l.id)}>
                      {String(l.name)} ({String(l.type)})
                    </option>
                  ))}
                </select>
                <input
                  type="text"
                  placeholder="Serial number"
                  aria-label="Serial number"
                  value={assetSerial}
                  onChange={(e) => setAssetSerial(e.target.value)}
                  className="rounded-lg border border-[#E5E7EB] px-3 py-2 text-sm"
                />
                <input
                  type="text"
                  placeholder="Brand"
                  aria-label="Brand"
                  value={assetBrand}
                  onChange={(e) => setAssetBrand(e.target.value)}
                  className="rounded-lg border border-[#E5E7EB] px-3 py-2 text-sm"
                />
                <input
                  type="text"
                  placeholder="Model"
                  aria-label="Model"
                  value={assetModel}
                  onChange={(e) => setAssetModel(e.target.value)}
                  className="rounded-lg border border-[#E5E7EB] px-3 py-2 text-sm"
                />
                <input
                  type="date"
                  aria-label="Purchase date"
                  value={assetPurchaseDate}
                  onChange={(e) => setAssetPurchaseDate(e.target.value)}
                  className="rounded-lg border border-[#E5E7EB] px-3 py-2 text-sm"
                />
                <InqilabButton type="submit" isLoading={submitting}>
                  Register Asset
                </InqilabButton>
              </form>
            </InqilabCard>
          )}

          <InqilabCard>
            <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
              <div className="flex flex-wrap gap-2">
                <select
                  aria-label="Filter by status"
                  value={statusFilter}
                  onChange={(e) => {
                    setOffset(0);
                    setStatusFilter(e.target.value);
                  }}
                  className="rounded-lg border border-[#E5E7EB] bg-[#FFFFFF] px-3 py-1.5 text-sm"
                >
                  <option value="">All statuses</option>
                  <option value="registered">Registered</option>
                  <option value="active">Active</option>
                  <option value="retired">Retired</option>
                  <option value="disposed">Disposed</option>
                </select>
                <select
                  aria-label="Filter by category"
                  value={catFilter}
                  onChange={(e) => {
                    setOffset(0);
                    setCatFilter(e.target.value);
                  }}
                  className="rounded-lg border border-[#E5E7EB] bg-[#FFFFFF] px-3 py-1.5 text-sm"
                >
                  <option value="">All categories</option>
                  {categories.map((c) => (
                    <option key={String(c.id)} value={String(c.id)}>
                      {String(c.name)}
                    </option>
                  ))}
                </select>
              </div>
              <div className="flex items-center gap-2 text-xs text-[#6B7280]">
                <InqilabButton
                  variant="outline"
                  size="sm"
                  disabled={offset === 0}
                  onClick={() => setOffset(Math.max(0, offset - 20))}
                >
                  Previous
                </InqilabButton>
                <InqilabButton
                  variant="outline"
                  size="sm"
                  disabled={offset + 20 >= totalAssets}
                  onClick={() => setOffset(offset + 20)}
                >
                  Next
                </InqilabButton>
              </div>
            </div>

            {loading ? (
              <LoadingState label="Loading physical assets..." />
            ) : error && assets.length === 0 ? (
              <ErrorState description={error} onRetry={() => void load()} />
            ) : assets.length === 0 ? (
              <EmptyState
                title="No assets found"
                description="Register a physical asset or adjust your filters."
              />
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-left text-sm">
                  <thead>
                    <tr className="border-b border-[#E5E7EB] text-xs uppercase text-[#6B7280]">
                      <th className="py-2 pr-3">Code</th>
                      <th className="py-2 pr-3">Name</th>
                      <th className="py-2 pr-3">Category</th>
                      <th className="py-2 pr-3">Serial</th>
                      <th className="py-2 pr-3">Location</th>
                      <th className="py-2 pr-3">Status</th>
                      <th className="py-2">Actions</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[#E5E7EB]">
                    {assets.map((a) => {
                      const cat = a.category as Record<string, unknown> | undefined;
                      const loc = a.location as Record<string, unknown> | undefined;
                      const st = String(a.status);
                      return (
                        <tr key={String(a.id)}>
                          <td className="py-2.5 pr-3 font-mono text-xs font-semibold text-[#B91C1C]">
                            <Link href={`/workspace/inqilab/assets/detail?id=${a.id}`}>
                              {String(a.asset_code)}
                            </Link>
                          </td>
                          <td className="py-2.5 pr-3 font-medium">
                            <Link
                              href={`/workspace/inqilab/assets/detail?id=${a.id}`}
                              className="hover:text-[#B91C1C] hover:underline"
                            >
                              {String(a.name)}
                            </Link>
                          </td>
                          <td className="py-2.5 pr-3 text-[#6B7280]">
                            {cat && typeof cat === "object" && cat.name
                              ? String(cat.name)
                              : typeof a.category === "string" && a.category.trim()
                                ? a.category
                                : "—"}
                          </td>
                          <td className="py-2.5 pr-3 font-mono text-xs text-[#6B7280]">
                            {a.serial_number ? String(a.serial_number) : "—"}
                          </td>
                          <td className="py-2.5 pr-3 text-[#6B7280]">
                            {loc && typeof loc === "object" && loc.name
                              ? String(loc.name)
                              : typeof a.location === "string" && a.location.trim()
                                ? a.location
                                : "—"}
                          </td>
                          <td className="py-2.5 pr-3">
                            <InqilabStatusBadge status={st} />
                          </td>
                          <td className="py-2.5">
                            <div className="flex flex-wrap gap-1.5">
                              <Link href={`/workspace/inqilab/assets/detail?id=${a.id}`}>
                                <InqilabButton variant="outline" size="sm">
                                  Details
                                </InqilabButton>
                              </Link>
                              {canWrite && st === "registered" && (
                                <InqilabButton
                                  size="sm"
                                  onClick={() => void handleTransition(Number(a.id), "activate")}
                                >
                                  Activate
                                </InqilabButton>
                              )}
                              {canWrite && (st === "registered" || st === "active") && (
                                <InqilabButton
                                  variant="outline"
                                  size="sm"
                                  onClick={() => void handleTransition(Number(a.id), "retire")}
                                >
                                  Retire
                                </InqilabButton>
                              )}
                              {canWrite && (st === "registered" || st === "retired") && (
                                <InqilabButton
                                  variant="danger"
                                  size="sm"
                                  onClick={() => void handleTransition(Number(a.id), "dispose")}
                                >
                                  Dispose
                                </InqilabButton>
                              )}
                            </div>
                          </td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
            )}
          </InqilabCard>
        </>
      ) : (
        <div className="space-y-6">
          {canWrite && (
            <InqilabCard>
              <h2 className="mb-3 text-sm font-semibold text-[#111827]">
                Create Asset Category
              </h2>
              <form onSubmit={handleCreateCategory} className="flex flex-wrap gap-3">
                <input
                  type="text"
                  required
                  placeholder="Category name"
                  aria-label="Category name"
                  value={catName}
                  onChange={(e) => setCatName(e.target.value)}
                  className="flex-1 min-w-[200px] rounded-lg border border-[#E5E7EB] px-3 py-2 text-sm"
                />
                <input
                  type="text"
                  required
                  placeholder="Code (e.g. AUD-01)"
                  aria-label="Category code"
                  value={catCode}
                  onChange={(e) => setCatCode(e.target.value)}
                  className="w-48 rounded-lg border border-[#E5E7EB] px-3 py-2 text-sm uppercase"
                />
                <InqilabButton type="submit" isLoading={submitting}>
                  Create Category
                </InqilabButton>
              </form>
            </InqilabCard>
          )}

          <InqilabCard>
            {categories.length === 0 ? (
              <EmptyState title="No categories" description="Create an asset category above." />
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-left text-sm">
                  <thead>
                    <tr className="border-b border-[#E5E7EB] text-xs uppercase text-[#6B7280]">
                      <th className="py-2 pr-3">Code</th>
                      <th className="py-2 pr-3">Name</th>
                      <th className="py-2">Active</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[#E5E7EB]">
                    {categories.map((c) => (
                      <tr key={String(c.id)}>
                        <td className="py-2.5 pr-3 font-mono text-xs font-semibold text-[#B91C1C]">
                          {String(c.code)}
                        </td>
                        <td className="py-2.5 pr-3 font-medium">{String(c.name)}</td>
                        <td className="py-2.5">
                          <InqilabStatusBadge status={c.active ? "active" : "inactive"} />
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </InqilabCard>
        </div>
      )}
    </InqilabWorkspaceShell>
  );
}
