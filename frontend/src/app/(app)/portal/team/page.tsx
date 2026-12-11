"use client";

import React, { useState } from "react";
import Link from "next/link";
import { ArrowLeft, CheckCircle2, Plus, Settings2, ShieldCheck } from "lucide-react";
import { PageHeader } from "@/components/layout/PageHeader";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { DataTable, type ColumnDef } from "@/components/ui/DataTable";
import { DemoBanner } from "@/components/ui/DemoBanner";
import { Dialog } from "@/components/ui/Dialog";
import { FormField, Input } from "@/components/ui/Input";
import { Select } from "@/components/ui/Select";
import {
  DEMO_TEAM_MEMBERS,
  type DemoTeamMember,
} from "@/lib/demo-data";

const ROLE_PERMISSIONS_SUMMARY: Record<
  DemoTeamMember["role"],
  readonly string[]
> = {
  "Tenant Admin": [
    "Full workspace & billing oversight (Demo)",
    "User & role management",
    "All active ERP modules",
  ],
  "Finance Manager": [
    "Accounting & general ledger",
    "Sales & Purchase invoice approval",
    "Financial reports",
  ],
  "Operations User": [
    "Inventory & stock moves",
    "Sales & Purchase order entry",
    "Timesheets",
  ],
  Viewer: ["Read-only dashboards & reports"],
};

export default function PortalTeamPage() {
  const [team, setTeam] = useState<DemoTeamMember[]>([...DEMO_TEAM_MEMBERS]);
  const [inviteOpen, setInviteOpen] = useState(false);
  const [inviteName, setInviteName] = useState("");
  const [inviteEmail, setInviteEmail] = useState("");
  const [inviteRole, setInviteRole] =
    useState<DemoTeamMember["role"]>("Operations User");
  const [managingMember, setManagingMember] = useState<DemoTeamMember | null>(
    null
  );
  const [managedRole, setManagedRole] =
    useState<DemoTeamMember["role"]>("Operations User");

  const teamCols: ColumnDef<DemoTeamMember>[] = [
    {
      key: "name",
      header: "Team Member",
      render: (r) => (
        <div>
          <p className="font-medium text-slate-900 dark:text-slate-100">
            {r.name}
          </p>
          <p className="text-xs text-slate-500 dark:text-slate-400">
            {r.email}
          </p>
        </div>
      ),
    },
    { key: "role", header: "Role", render: (r) => r.role },
    {
      key: "status",
      header: "Access Status",
      render: (r) => (
        <Badge tone={r.status === "Active" ? "success" : "warning"}>
          {r.status}
        </Badge>
      ),
    },
    {
      key: "actions",
      header: "Permissions",
      align: "right",
      render: (r) => (
        <Button
          variant="outline"
          size="sm"
          onClick={() => {
            setManagingMember(r);
            setManagedRole(r.role);
          }}
        >
          <Settings2 className="h-3.5 w-3.5" aria-hidden="true" />
          Manage Permissions
        </Button>
      ),
    },
  ];

  return (
    <div className="space-y-6">
      <PageHeader
        title="Team Management"
        description="Manage workspace team members, roles, access status, and permissions."
        breadcrumbs={[
          { label: "Customer Portal", href: "/portal" },
          { label: "Team Management" },
        ]}
        badge={<Badge tone="info">{team.length} Members (Demo)</Badge>}
        actions={
          <div className="flex flex-wrap gap-2">
            <Link href="/portal">
              <Button variant="outline" size="sm">
                <ArrowLeft className="h-3.5 w-3.5" aria-hidden="true" />
                Back to Portal
              </Button>
            </Link>
            <Button size="sm" onClick={() => setInviteOpen(true)}>
              <Plus className="h-3.5 w-3.5" aria-hidden="true" />
              Invite Member (Demo)
            </Button>
          </div>
        }
      />

      <DemoBanner
        title="Demo Team Directory"
        description="Inviting members and updating roles here updates your local preview only."
      />

      <DataTable
        columns={teamCols}
        rows={team}
        getRowKey={(r) => r.id}
        footerNote="Demo team directory."
      />

      <Dialog
        open={inviteOpen}
        onClose={() => setInviteOpen(false)}
        title="Invite Team Member (Demo)"
        description="Adds a simulated user invitation to the local preview directory."
      >
        <form
          className="space-y-4"
          onSubmit={(e) => {
            e.preventDefault();
            if (!inviteName.trim() || !inviteEmail.includes("@")) return;
            setTeam((prev) => [
              ...prev,
              {
                id: `usr-${Date.now()}`,
                name: inviteName.trim(),
                email: inviteEmail.trim(),
                role: inviteRole,
                status: "Invited (Demo)",
              },
            ]);
            setInviteName("");
            setInviteEmail("");
            setInviteOpen(false);
          }}
        >
          <FormField id="team-inv-name" label="Full Name" required>
            <Input
              id="team-inv-name"
              value={inviteName}
              onChange={(e) => setInviteName(e.target.value)}
              placeholder="Nadia Chowdhury"
            />
          </FormField>
          <FormField id="team-inv-email" label="Work Email" required>
            <Input
              id="team-inv-email"
              type="email"
              value={inviteEmail}
              onChange={(e) => setInviteEmail(e.target.value)}
              placeholder="nadia@company.com"
            />
          </FormField>
          <FormField id="team-inv-role" label="Workspace Role">
            <Select
              id="team-inv-role"
              value={inviteRole}
              onChange={(e) =>
                setInviteRole(e.target.value as DemoTeamMember["role"])
              }
            >
              <option value="Tenant Admin">Tenant Admin</option>
              <option value="Finance Manager">Finance Manager</option>
              <option value="Operations User">Operations User</option>
              <option value="Viewer">Viewer</option>
            </Select>
          </FormField>
          <div className="flex justify-end gap-2">
            <Button
              variant="outline"
              size="sm"
              onClick={() => setInviteOpen(false)}
            >
              Cancel
            </Button>
            <Button type="submit" size="sm">
              Add Demo Invite
            </Button>
          </div>
        </form>
      </Dialog>

      <Dialog
        open={Boolean(managingMember)}
        onClose={() => setManagingMember(null)}
        title={
          managingMember
            ? `Manage Permissions — ${managingMember.name} (Demo)`
            : "Manage Permissions"
        }
        description="Update simulated role assignment and inspect granted capabilities."
      >
        {managingMember && (
          <div className="space-y-4">
            <FormField id="team-perm-role" label="Assigned Role (Demo)">
              <Select
                id="team-perm-role"
                value={managedRole}
                onChange={(e) =>
                  setManagedRole(e.target.value as DemoTeamMember["role"])
                }
              >
                <option value="Tenant Admin">Tenant Admin</option>
                <option value="Finance Manager">Finance Manager</option>
                <option value="Operations User">Operations User</option>
                <option value="Viewer">Viewer</option>
              </Select>
            </FormField>

            <div className="rounded-lg border border-slate-200 bg-slate-50 p-3 text-xs dark:border-slate-800 dark:bg-slate-950/60">
              <p className="flex items-center gap-1.5 font-semibold text-slate-800 dark:text-slate-200">
                <ShieldCheck className="h-3.5 w-3.5 text-teal-600" />
                Role Capabilities Preview
              </p>
              <ul className="mt-2 space-y-1 text-slate-600 dark:text-slate-400">
                {ROLE_PERMISSIONS_SUMMARY[managedRole].map((perm) => (
                  <li key={perm} className="flex items-center gap-1.5">
                    <CheckCircle2 className="h-3 w-3 text-teal-600" />
                    <span>{perm}</span>
                  </li>
                ))}
              </ul>
            </div>

            <div className="flex justify-end gap-2">
              <Button
                variant="outline"
                size="sm"
                onClick={() => setManagingMember(null)}
              >
                Cancel
              </Button>
              <Button
                size="sm"
                onClick={() => {
                  setTeam((prev) =>
                    prev.map((m) =>
                      m.id === managingMember.id
                        ? { ...m, role: managedRole }
                        : m
                    )
                  );
                  setManagingMember(null);
                }}
              >
                Save Demo Role
              </Button>
            </div>
          </div>
        )}
      </Dialog>
    </div>
  );
}
