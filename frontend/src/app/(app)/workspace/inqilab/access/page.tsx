"use client";

import React, { useCallback, useEffect, useState } from "react";
import { ShieldCheck, UserPlus } from "lucide-react";
import { useAuth } from "@/components/auth/AuthContext";
import {
  InqilabButton,
  InqilabCard,
  InqilabFeedbackBanner,
  InqilabStatusBadge,
} from "@/components/inqilab/InqilabPrimitives";
import { InqilabWorkspaceShell } from "@/components/inqilab/InqilabWorkspaceShell";
import { EmptyState, LoadingState } from "@/components/ui/States";
import { bffFetch } from "@/lib/bff-client";

interface RoleTemplate {
  id: string;
  label: string;
  tryton_group: string;
  requires_mfa_step_up: boolean;
}

interface ManagedUser {
  id: string;
  email: string;
  display_name: string;
  tryton_login: string;
  role_template: string;
  tryton_group: string;
  granted_permissions: string[];
  status: string;
  created_by: string;
  created_at: string;
}

interface AccessAuditEvent {
  id: string;
  occurred_at: string;
  actor_subject: string;
  target_email: string;
  event_type: string;
  detail: Record<string, unknown>;
}

export default function InqilabUserAccessPage() {
  const { hasPermission } = useAuth();
  const canManage = hasPermission("inqilab:access:manage");

  const [tab, setTab] = useState<"users" | "audit">("users");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  const [roles, setRoles] = useState<RoleTemplate[]>([]);
  const [modulePerms, setModulePerms] = useState<Record<string, string[]>>({});
  const [users, setUsers] = useState<ManagedUser[]>([]);
  const [audit, setAudit] = useState<AccessAuditEvent[]>([]);

  const [email, setEmail] = useState("");
  const [displayName, setDisplayName] = useState("");
  const [trytonLogin, setTrytonLogin] = useState("");
  const [roleTemplate, setRoleTemplate] = useState("inqilab_read_only");
  const [selectedPerms, setSelectedPerms] = useState<string[]>([]);
  const [submitting, setSubmitting] = useState(false);

  const loadAll = useCallback(async () => {
    if (!canManage) {
      setLoading(false);
      return;
    }
    setLoading(true);
    setError(null);
    try {
      const [metaRes, usersRes, auditRes] = await Promise.all([
        bffFetch<{ role_templates: RoleTemplate[]; module_permissions: Record<string, string[]> }>(
          "/api/v1/inqilab/access/meta"
        ),
        bffFetch<{ items: ManagedUser[] }>("/api/v1/inqilab/access/users"),
        bffFetch<{ items: AccessAuditEvent[] }>("/api/v1/inqilab/access/audit"),
      ]);
      setRoles(metaRes.role_templates ?? []);
      setModulePerms(metaRes.module_permissions ?? {});
      setUsers(usersRes.items ?? []);
      setAudit(auditRes.items ?? []);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load user access data");
    } finally {
      setLoading(false);
    }
  }, [canManage]);

  useEffect(() => {
    let cancelled = false;
    Promise.resolve().then(() => {
      if (!cancelled) void loadAll();
    });
    return () => {
      cancelled = true;
    };
  }, [loadAll]);

  const togglePerm = (perm: string) => {
    setSelectedPerms((prev) =>
      prev.includes(perm) ? prev.filter((p) => p !== perm) : [...prev, perm]
    );
  };

  const handleCreateUser = async (e: React.FormEvent) => {
    e.preventDefault();
    setSubmitting(true);
    setError(null);
    setSuccess(null);
    try {
      await bffFetch("/api/v1/inqilab/access/users", {
        method: "POST",
        body: JSON.stringify({
          email: email.trim(),
          display_name: displayName.trim(),
          tryton_login: trytonLogin.trim(),
          role_template: roleTemplate,
          granted_permissions: selectedPerms,
        }),
      });
      setEmail("");
      setDisplayName("");
      setTrytonLogin("");
      setSelectedPerms([]);
      setSuccess("User invitation created and audited.");
      await loadAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to create user");
    } finally {
      setSubmitting(false);
    }
  };

  const handleStatusChange = async (targetEmail: string, action: "suspend" | "reactivate") => {
    setError(null);
    setSuccess(null);
    try {
      await bffFetch(`/api/v1/inqilab/access/users/${encodeURIComponent(targetEmail)}/${action}`, {
        method: "POST",
      });
      setSuccess(`User ${action === "suspend" ? "suspended" : "reactivated"}.`);
      await loadAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : `Failed to ${action} user`);
    }
  };

  return (
    <InqilabWorkspaceShell
      title="Users & Access Management"
      subtitle="Manage Inqilab staff, Manager roles, module permissions, and access audit history"
    >
      <InqilabFeedbackBanner
        error={error}
        success={success}
        onClear={() => {
          setError(null);
          setSuccess(null);
        }}
      />

      {!canManage ? (
        <InqilabCard>
          <p className="py-6 text-center text-sm text-[#6B7280]">
            403 Forbidden: Inqilab Manager access (`inqilab:access:manage`) is required.
          </p>
        </InqilabCard>
      ) : (
        <>
          <div className="flex flex-wrap gap-2">
            <InqilabButton
              size="sm"
              variant={tab === "users" ? "primary" : "outline"}
              onClick={() => setTab("users")}
            >
              Users &amp; Roles ({users.length})
            </InqilabButton>
            <InqilabButton
              size="sm"
              variant={tab === "audit" ? "primary" : "outline"}
              onClick={() => setTab("audit")}
            >
              Access Audit ({audit.length})
            </InqilabButton>
          </div>

          {loading ? (
            <LoadingState label="Loading access directory..." />
          ) : tab === "users" ? (
            <div className="space-y-6">
              <InqilabCard>
                <div className="mb-3 flex items-center gap-2">
                  <UserPlus className="h-4 w-4 text-[#B91C1C]" aria-hidden="true" />
                  <h2 className="text-sm font-semibold text-[#111827]">Add User / Manager</h2>
                </div>
                {roleTemplate === "inqilab_manager" && (
                  <div className="mb-3 flex items-center gap-2 rounded-lg border border-amber-300 bg-amber-50 px-3 py-2 text-xs text-amber-900">
                    <ShieldCheck className="h-4 w-4 shrink-0" aria-hidden="true" />
                    <span>
                      Creating an Inqilab Manager requires verified MFA step-up on your session.
                    </span>
                  </div>
                )}
                <form onSubmit={(e) => void handleCreateUser(e)} className="space-y-4">
                  <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-4">
                    <input
                      required
                      type="email"
                      placeholder="Work email"
                      value={email}
                      onChange={(e) => setEmail(e.target.value)}
                      className="rounded-lg border border-[#E5E7EB] px-3 py-2 text-sm"
                    />
                    <input
                      required
                      placeholder="Display name"
                      value={displayName}
                      onChange={(e) => setDisplayName(e.target.value)}
                      className="rounded-lg border border-[#E5E7EB] px-3 py-2 text-sm"
                    />
                    <input
                      required
                      placeholder="Tryton login"
                      value={trytonLogin}
                      onChange={(e) => setTrytonLogin(e.target.value)}
                      className="rounded-lg border border-[#E5E7EB] px-3 py-2 text-sm"
                    />
                    <select
                      aria-label="Role template"
                      value={roleTemplate}
                      onChange={(e) => setRoleTemplate(e.target.value)}
                      className="rounded-lg border border-[#E5E7EB] px-3 py-2 text-sm"
                    >
                      {roles.map((r) => (
                        <option key={r.id} value={r.id}>
                          {r.label}
                        </option>
                      ))}
                    </select>
                  </div>

                  {Object.keys(modulePerms).length > 0 && (
                    <div className="rounded-lg border border-[#E5E7EB] p-3">
                      <p className="mb-2 text-xs font-semibold text-[#111827]">
                        Module Permissions (bounded by your authority)
                      </p>
                      <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-3">
                        {Object.entries(modulePerms).map(([mod, perms]) => (
                          <div key={mod} className="space-y-1">
                            <p className="text-[11px] font-semibold uppercase text-[#6B7280]">
                              {mod}
                            </p>
                            {perms.map((p) => (
                              <label key={p} className="flex items-center gap-2 text-xs">
                                <input
                                  type="checkbox"
                                  checked={selectedPerms.includes(p)}
                                  onChange={() => togglePerm(p)}
                                />
                                <span>{p}</span>
                              </label>
                            ))}
                          </div>
                        ))}
                      </div>
                    </div>
                  )}

                  <InqilabButton type="submit" size="sm" disabled={submitting}>
                    {submitting ? "Creating..." : "Create User Invitation"}
                  </InqilabButton>
                </form>
              </InqilabCard>

              <InqilabCard>
                <h2 className="mb-3 text-sm font-semibold text-[#111827]">
                  Company User Directory ({users.length})
                </h2>
                {users.length === 0 ? (
                  <EmptyState
                    title="No managed users yet"
                    description="Invite staff or an additional Inqilab Manager using the form above."
                  />
                ) : (
                  <div className="overflow-x-auto">
                    <table className="w-full text-left text-sm">
                      <thead>
                        <tr className="border-b border-[#E5E7EB] text-xs uppercase text-[#6B7280]">
                          <th className="py-2 pr-3">User</th>
                          <th className="py-2 pr-3">Role Template</th>
                          <th className="py-2 pr-3">Status</th>
                          <th className="py-2 pr-3">Permissions</th>
                          <th className="py-2">Actions</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-[#E5E7EB]">
                        {users.map((u) => (
                          <tr key={u.id}>
                            <td className="py-2.5 pr-3">
                              <p className="font-medium text-[#111827]">{u.display_name}</p>
                              <p className="text-xs text-[#6B7280]">{u.email}</p>
                            </td>
                            <td className="py-2.5 pr-3 text-xs">{u.tryton_group}</td>
                            <td className="py-2.5 pr-3">
                              <InqilabStatusBadge status={u.status} />
                            </td>
                            <td className="py-2.5 pr-3 text-xs text-[#6B7280]">
                              {u.granted_permissions.length} assigned
                            </td>
                            <td className="py-2.5">
                              {u.status === "suspended" ? (
                                <InqilabButton
                                  size="sm"
                                  variant="outline"
                                  onClick={() => void handleStatusChange(u.email, "reactivate")}
                                >
                                  Reactivate
                                </InqilabButton>
                              ) : (
                                <InqilabButton
                                  size="sm"
                                  variant="outline"
                                  onClick={() => void handleStatusChange(u.email, "suspend")}
                                >
                                  Suspend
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
            </div>
          ) : (
            <InqilabCard>
              <h2 className="mb-3 text-sm font-semibold text-[#111827]">
                Access Management Audit History
              </h2>
              {audit.length === 0 ? (
                <p className="py-6 text-center text-sm text-[#6B7280]">
                  No access management events recorded yet.
                </p>
              ) : (
                <div className="space-y-2 text-xs">
                  {audit.map((ev) => (
                    <div
                      key={ev.id}
                      className="flex flex-wrap items-center justify-between gap-2 rounded border border-[#E5E7EB] p-2.5"
                    >
                      <span>
                        <strong>{ev.event_type}</strong> · {ev.actor_subject} → {ev.target_email}
                      </span>
                      <span className="text-[#6B7280]">{ev.occurred_at.slice(0, 19)}Z</span>
                    </div>
                  ))}
                </div>
              )}
            </InqilabCard>
          )}
        </>
      )}
    </InqilabWorkspaceShell>
  );
}
