"use client";

import React from "react";
import Link from "next/link";
import { ArrowLeft, Building2, Database, Globe2 } from "lucide-react";
import { useAuth } from "@/components/auth/AuthContext";
import { LocaleSwitcher } from "@/components/i18n/LocaleSwitcher";
import { PageHeader } from "@/components/layout/PageHeader";
import { useTheme } from "@/components/theme/ThemeProvider";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/Card";
import type { ThemeMode } from "@/types/erp";

const THEME_OPTIONS: readonly { mode: ThemeMode; label: string }[] = [
  { mode: "light", label: "Light" },
  { mode: "dark", label: "Dark" },
  { mode: "system", label: "System" },
];

export default function PortalWorkspaceSettingsPage() {
  const { status, session } = useAuth();
  const { theme, resolvedTheme, setTheme } = useTheme();

  return (
    <div className="space-y-6">
      <PageHeader
        title="Workspace Settings"
        description="Company information, tenant isolation details, localization, and appearance configuration."
        breadcrumbs={[
          { label: "Customer Portal", href: "/portal" },
          { label: "Workspace Settings" },
        ]}
        badge={
          <Badge tone={status === "authenticated" ? "success" : "neutral"}>
            {status === "authenticated" ? "Connected" : "Preview"}
          </Badge>
        }
        actions={
          <Link href="/portal">
            <Button variant="outline" size="sm">
              <ArrowLeft className="h-3.5 w-3.5" aria-hidden="true" />
              Back to Portal
            </Button>
          </Link>
        }
      />

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2 text-base">
              <Building2 className="h-4 w-4 text-teal-600" aria-hidden="true" />
              Company & Tenant Information
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-3 text-xs">
            <div className="flex justify-between border-b border-slate-100 pb-2 dark:border-slate-800">
              <span className="text-slate-500">Tenant ID</span>
              <span className="font-mono font-medium text-slate-900 dark:text-slate-100">
                {status === "authenticated" && session
                  ? session.context.tenant_id
                  : "demo-tenant-001 (Preview)"}
              </span>
            </div>
            <div className="flex justify-between border-b border-slate-100 pb-2 dark:border-slate-800">
              <span className="text-slate-500">Active Company</span>
              <span className="font-medium text-slate-900 dark:text-slate-100">
                {status === "authenticated" && session
                  ? `Company #${session.context.company_id}`
                  : "Dhaka HQ (Demo)"}
              </span>
            </div>
            <div className="flex justify-between">
              <span className="flex items-center gap-1.5 text-slate-500">
                <Database className="h-3.5 w-3.5 text-teal-600" />
                Isolation Model
              </span>
              <span className="font-medium text-slate-900 dark:text-slate-100">
                Database per Customer
              </span>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2 text-base">
              <Globe2 className="h-4 w-4 text-teal-600" aria-hidden="true" />
              Localization & Theme Preferences
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-4 text-xs">
            <div className="flex items-center justify-between">
              <span className="font-medium text-slate-700 dark:text-slate-300">
                Interface Language
              </span>
              <LocaleSwitcher />
            </div>

            <div className="space-y-2 border-t border-slate-100 pt-3 dark:border-slate-800">
              <p className="font-medium text-slate-700 dark:text-slate-300">
                Color Theme (Active: {resolvedTheme})
              </p>
              <div className="flex flex-wrap gap-2">
                {THEME_OPTIONS.map((opt) => (
                  <Button
                    key={opt.mode}
                    variant={theme === opt.mode ? "primary" : "outline"}
                    size="sm"
                    onClick={() => setTheme(opt.mode)}
                  >
                    {opt.label}
                  </Button>
                ))}
              </div>
            </div>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
