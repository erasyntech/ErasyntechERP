"use client";

import React, { useCallback, useEffect, useState } from "react";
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

export default function InqilabSuppliersPage() {
  const { hasPermission } = useAuth();
  const canWrite = hasPermission("supplier:write");

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  const [suppliers, setSuppliers] = useState<Array<Record<string, unknown>>>([]);
  const [total, setTotal] = useState(0);
  const [search, setSearch] = useState("");
  const [activeFilter, setActiveFilter] = useState<"all" | "active" | "inactive">("all");
  const [selected, setSelected] = useState<Record<string, unknown> | null>(null);

  const [code, setCode] = useState("");
  const [name, setName] = useState("");
  const [contactPerson, setContactPerson] = useState("");
  const [phone, setPhone] = useState("");
  const [email, setEmail] = useState("");
  const [address, setAddress] = useState("");
  const [notes, setNotes] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await bffApi.inqilab.listSuppliers({
        search: search.trim() || undefined,
        active:
          activeFilter === "all" ? undefined : activeFilter === "active",
        limit: 50,
      });
      setSuppliers(res.items);
      setTotal(res.total);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load suppliers");
    } finally {
      setLoading(false);
    }
  }, [search, activeFilter]);

  useEffect(() => {
    let cancelled = false;
    Promise.resolve().then(() => {
      if (!cancelled) void load();
    });
    return () => {
      cancelled = true;
    };
  }, [load]);

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!code.trim() || !name.trim()) {
      setError("Supplier code and name are required.");
      return;
    }
    setSubmitting(true);
    setError(null);
    setSuccess(null);
    try {
      await bffApi.inqilab.createSupplier({
        supplier_code: code.trim(),
        name: name.trim(),
        contact_person: contactPerson.trim() || null,
        phone: phone.trim() || null,
        email: email.trim() || null,
        address: address.trim() || null,
        notes: notes.trim() || null,
      });
      setCode("");
      setName("");
      setContactPerson("");
      setPhone("");
      setEmail("");
      setAddress("");
      setNotes("");
      setSuccess("Supplier registered.");
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to create supplier");
    } finally {
      setSubmitting(false);
    }
  };

  const handleToggleActive = async (supplierId: number, currentActive: boolean) => {
    setError(null);
    setSuccess(null);
    try {
      await bffApi.inqilab.updateSupplier(supplierId, { active: !currentActive });
      setSuccess(`Supplier ${currentActive ? "deactivated" : "activated"}.`);
      if (selected && Number(selected.id) === supplierId) {
        const updated = await bffApi.inqilab.getSupplier(supplierId);
        setSelected(updated);
      }
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to update supplier");
    }
  };

  return (
    <InqilabWorkspaceShell
      title="Suppliers & Vendors"
      subtitle="Company-scoped supplier master linked to Tryton party identities (non-GL)"
    >
      <InqilabFeedbackBanner
        error={error}
        success={success}
        onClear={() => {
          setError(null);
          setSuccess(null);
        }}
      />

      {canWrite && (
        <InqilabCard>
          <h2 className="mb-3 text-sm font-semibold text-[#111827]">
            Register Supplier
          </h2>
          <form onSubmit={handleCreate} className="grid grid-cols-1 gap-3 sm:grid-cols-3">
            <input type="text" required placeholder="Supplier Code *" aria-label="Supplier Code" value={code} onChange={(e) => setCode(e.target.value)} className="rounded-lg border border-[#E5E7EB] px-3 py-2 text-sm" />
            <input type="text" required placeholder="Supplier Name *" aria-label="Supplier Name" value={name} onChange={(e) => setName(e.target.value)} className="rounded-lg border border-[#E5E7EB] px-3 py-2 text-sm" />
            <input type="text" placeholder="Contact Person" aria-label="Contact Person" value={contactPerson} onChange={(e) => setContactPerson(e.target.value)} className="rounded-lg border border-[#E5E7EB] px-3 py-2 text-sm" />
            <input type="text" placeholder="Phone" aria-label="Phone" value={phone} onChange={(e) => setPhone(e.target.value)} className="rounded-lg border border-[#E5E7EB] px-3 py-2 text-sm" />
            <input type="email" placeholder="Email" aria-label="Email" value={email} onChange={(e) => setEmail(e.target.value)} className="rounded-lg border border-[#E5E7EB] px-3 py-2 text-sm" />
            <input type="text" placeholder="Address" aria-label="Address" value={address} onChange={(e) => setAddress(e.target.value)} className="rounded-lg border border-[#E5E7EB] px-3 py-2 text-sm" />
            <input type="text" placeholder="Notes (optional)" aria-label="Notes" value={notes} onChange={(e) => setNotes(e.target.value)} className="rounded-lg border border-[#E5E7EB] px-3 py-2 text-sm sm:col-span-2" />
            <InqilabButton type="submit" isLoading={submitting}>Add Supplier</InqilabButton>
          </form>
        </InqilabCard>
      )}

      <InqilabCard>
        <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
          <h2 className="text-sm font-semibold text-[#111827]">
            Supplier Directory ({total})
          </h2>
          <div className="flex flex-wrap gap-2">
            <input
              type="search"
              placeholder="Search code, name, email..."
              aria-label="Search suppliers"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              className="rounded-lg border border-[#E5E7EB] px-3 py-1.5 text-xs"
            />
            <select
              aria-label="Status filter"
              value={activeFilter}
              onChange={(e) => setActiveFilter(e.target.value as "all" | "active" | "inactive")}
              className="rounded-lg border border-[#E5E7EB] bg-[#FFFFFF] px-2.5 py-1.5 text-xs"
            >
              <option value="all">All</option>
              <option value="active">Active</option>
              <option value="inactive">Inactive</option>
            </select>
            <InqilabButton variant="outline" size="sm" onClick={() => void load()}>
              Refresh
            </InqilabButton>
          </div>
        </div>

        {loading ? (
          <LoadingState label="Loading suppliers..." />
        ) : error && suppliers.length === 0 ? (
          <ErrorState description={error} onRetry={() => void load()} />
        ) : suppliers.length === 0 ? (
          <EmptyState title="No suppliers found" description="Add a supplier or adjust search filters." />
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="border-b border-[#E5E7EB] text-xs text-[#6B7280]">
                <tr>
                  <th className="py-2 pr-3">Code</th>
                  <th className="py-2 pr-3">Name</th>
                  <th className="py-2 pr-3">Contact</th>
                  <th className="py-2 pr-3">Phone / Email</th>
                  <th className="py-2 pr-3">Status</th>
                  <th className="py-2">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#E5E7EB]">
                {suppliers.map((s) => (
                  <tr key={String(s.id)}>
                    <td className="py-2 pr-3 font-mono text-xs font-semibold text-[#B91C1C]">
                      {String(s.supplier_code)}
                    </td>
                    <td className="py-2 pr-3 font-medium">{String(s.name)}</td>
                    <td className="py-2 pr-3 text-xs text-[#6B7280]">{String(s.contact_person ?? "—")}</td>
                    <td className="py-2 pr-3 text-xs text-[#6B7280]">
                      {[s.phone, s.email].filter(Boolean).join(" · ") || "—"}
                    </td>
                    <td className="py-2 pr-3">
                      <InqilabStatusBadge status={s.active ? "active" : "retired"} />
                    </td>
                    <td className="py-2 flex flex-wrap gap-1.5">
                      <InqilabButton
                        variant="outline"
                        size="sm"
                        onClick={async () => {
                          try {
                            const detail = await bffApi.inqilab.getSupplier(Number(s.id));
                            setSelected(detail);
                          } catch (err) {
                            setError(err instanceof Error ? err.message : "Failed to load supplier detail");
                          }
                        }}
                      >
                        Details
                      </InqilabButton>
                      {canWrite && (
                        <InqilabButton
                          variant="outline"
                          size="sm"
                          onClick={() => void handleToggleActive(Number(s.id), Boolean(s.active))}
                        >
                          {s.active ? "Deactivate" : "Activate"}
                        </InqilabButton>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </InqilabCard>

      {selected && (
        <InqilabCard>
          <div className="mb-3 flex items-center justify-between">
            <h3 className="text-sm font-semibold text-[#111827]">
              Supplier Detail: {String(selected.supplier_code)} — {String(selected.name)}
            </h3>
            <InqilabButton variant="outline" size="sm" onClick={() => setSelected(null)}>
              Close
            </InqilabButton>
          </div>
          <dl className="grid grid-cols-1 gap-3 text-xs sm:grid-cols-3">
            <div>
              <dt className="text-[#6B7280]">Party ID</dt>
              <dd className="font-mono font-medium">#{String(selected.party_id)}</dd>
            </div>
            <div>
              <dt className="text-[#6B7280]">Contact Person</dt>
              <dd className="font-medium">{String(selected.contact_person ?? "—")}</dd>
            </div>
            <div>
              <dt className="text-[#6B7280]">Phone / Email</dt>
              <dd className="font-medium">{[selected.phone, selected.email].filter(Boolean).join(" · ") || "—"}</dd>
            </div>
            <div className="sm:col-span-3">
              <dt className="text-[#6B7280]">Address</dt>
              <dd className="font-medium">{String(selected.address ?? "—")}</dd>
            </div>
          </dl>
          <h4 className="mt-4 mb-2 text-xs font-semibold text-[#111827]">
            Audit History ({((selected.audit_events as Array<Record<string, unknown>>) ?? []).length})
          </h4>
          {((selected.audit_events as Array<Record<string, unknown>>) ?? []).length === 0 ? (
            <p className="text-xs text-[#6B7280]">No audit events recorded.</p>
          ) : (
            <ul className="space-y-1.5 text-xs">
              {((selected.audit_events as Array<Record<string, unknown>>) ?? []).map((ev) => (
                <li key={String(ev.id)} className="flex justify-between rounded border border-[#E5E7EB] px-3 py-1.5">
                  <span>
                    <span className="font-mono font-semibold text-[#B91C1C]">{String(ev.event_type)}</span>{" "}
                    by {String(ev.actor)}
                  </span>
                  <span className="text-[#6B7280]">{ev.occurred_at ? String(ev.occurred_at).slice(0, 19) : ""}</span>
                </li>
              ))}
            </ul>
          )}
        </InqilabCard>
      )}
    </InqilabWorkspaceShell>
  );
}
