"use client";

import React, { useMemo, useState } from "react";
import Link from "next/link";
import { ArrowLeft, Layers, Shield, Users } from "lucide-react";
import { LocaleSwitcher } from "@/components/i18n/LocaleSwitcher";
import { ThemeToggle } from "@/components/theme/ThemeToggle";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { DataTable, type ColumnDef } from "@/components/ui/DataTable";
import { Input } from "@/components/ui/Input";
import { StatCard } from "@/components/ui/StatCard";
import { Tabs } from "@/components/ui/Tabs";
import { ContactEnquiriesPanel } from "@/components/admin/ContactEnquiriesPanel";

export interface AdminUserRecord {
  id: number;
  login: string;
  name: string;
  active: boolean;
}

export interface AdminCatalogueEntry {
  slug: string;
  mod_id: string;
  entitled: boolean;
}

export interface AdminOverviewData {
  authorized: boolean;
  operator: {
    subject: string;
    display_name: string;
    role: string;
    tenant_id: string;
  };
  users: {
    items: AdminUserRecord[];
    total: number;
    offset: number;
    limit: number;
  };
  module_catalogue: AdminCatalogueEntry[];
}

export function AdminDashboardClient({
  initialOverview,
}: {
  initialOverview: AdminOverviewData;
}) {
  const [activeTab, setActiveTab] = useState("users");
  const [userQuery, setUserQuery] = useState("");

  const users = initialOverview.users.items;
  const catalogue = initialOverview.module_catalogue;

  const filteredUsers = useMemo(() => {
    const q = userQuery.trim().toLowerCase();
    if (!q) return users;
    return users.filter(
      (u) =>
        u.name.toLowerCase().includes(q) || u.login.toLowerCase().includes(q)
    );
  }, [users, userQuery]);

  const userCols: ColumnDef<AdminUserRecord>[] = [
    { key: "id", header: "ID", render: (u) => u.id },
    { key: "name", header: "Name", render: (u) => u.name },
    {
      key: "login",
      header: "Login",
      render: (u) => <code className="text-xs">{u.login}</code>,
    },
    {
      key: "active",
      header: "Status",
      render: (u) => (
        <Badge tone={u.active ? "success" : "danger"}>
          {u.active ? "Active" : "Inactive"}
        </Badge>
      ),
    },
  ];

  const catalogueCols: ColumnDef<AdminCatalogueEntry>[] = [
    { key: "mod_id", header: "Module ID", render: (m) => m.mod_id },
    { key: "slug", header: "Slug", render: (m) => m.slug },
    {
      key: "entitled",
      header: "Tenant Entitlement",
      render: (m) => (
        <Badge tone={m.entitled ? "success" : "neutral"}>
          {m.entitled ? "Entitled" : "Not Entitled"}
        </Badge>
      ),
    },
  ];

  return (
    <div className="min-h-screen bg-slate-50 text-slate-900 dark:bg-slate-950 dark:text-slate-100">
      <header className="sticky top-0 z-30 border-b border-slate-800 bg-slate-950 text-white">
        <div className="mx-auto flex h-16 max-w-7xl items-center justify-between gap-4 px-4 sm:px-6 lg:px-8">
          <div className="flex items-center gap-3">
            <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-amber-500 text-slate-950">
              <Shield className="h-4 w-4" aria-hidden="true" />
            </div>
            <div>
              <div className="flex items-center gap-2">
                <span className="text-sm font-semibold tracking-tight">
                  Erasyntech Super Admin
                </span>
                <Badge tone="success">Server Authorized</Badge>
              </div>
              <p className="text-[11px] text-slate-400">
                Operator: {initialOverview.operator.display_name} (
                {initialOverview.operator.role})
              </p>
            </div>
          </div>

          <div className="flex items-center gap-2">
            <LocaleSwitcher />
            <ThemeToggle />
            <Link href="/erp">
              <Button variant="outline" size="sm">
                <ArrowLeft className="h-3.5 w-3.5" aria-hidden="true" />
                ERP Workspace
              </Button>
            </Link>
          </div>
        </div>
      </header>

      <main className="mx-auto max-w-7xl space-y-6 px-4 py-8 sm:px-6 lg:px-8">
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
          <StatCard
            label="Tenant Users (Tryton)"
            value={initialOverview.users.total}
            sublabel={`Tenant ${initialOverview.operator.tenant_id}`}
            icon={<Users className="h-4 w-4" aria-hidden="true" />}
          />
          <StatCard
            label="Active Catalogue Modules"
            value={`${catalogue.filter((c) => c.entitled).length} / ${catalogue.length}`}
            sublabel="Blocked MOD-09 Payroll & Healthcare excluded"
            icon={<Layers className="h-4 w-4" aria-hidden="true" />}
          />
        </div>

        <Tabs
          ariaLabel="Super Admin management sections"
          activeId={activeTab}
          onChange={setActiveTab}
          items={[
            { id: "users", label: "Tenant Users", badge: users.length },
            {
              id: "catalogue",
              label: "Module Entitlements",
              badge: catalogue.length,
            },
            {
              id: "enquiries",
              label: "Contact Enquiries",
            },
          ]}
        />

        {activeTab === "users" && (
          <DataTable
            columns={userCols}
            rows={filteredUsers}
            getRowKey={(u) => String(u.id)}
            toolbar={
              <Input
                type="search"
                value={userQuery}
                onChange={(e) => setUserQuery(e.target.value)}
                placeholder="Search users by name or login..."
                aria-label="Search tenant users"
                className="sm:max-w-xs"
              />
            }
            footerNote="Authoritative Tryton res.user records retrieved via BFF."
          />
        )}

        {activeTab === "catalogue" && (
          <DataTable
            columns={catalogueCols}
            rows={catalogue}
            getRowKey={(m) => m.mod_id}
            footerNote="Server-authoritative entitlement status for active modules."
          />
        )}

        {activeTab === "enquiries" && <ContactEnquiriesPanel />}
      </main>
    </div>
  );
}
