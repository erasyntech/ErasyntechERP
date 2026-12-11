"use client";

import React from "react";
import { LocaleSwitcher } from "@/components/i18n/LocaleSwitcher";
import { PageHeader } from "@/components/layout/PageHeader";
import { useTheme } from "@/components/theme/ThemeProvider";
import { Button } from "@/components/ui/Button";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/Card";
import type { ThemeMode } from "@/types/erp";

const THEME_OPTIONS: readonly { mode: ThemeMode; label: string }[] = [
  { mode: "light", label: "Light" },
  { mode: "dark", label: "Dark" },
  { mode: "system", label: "System" },
];

export default function SettingsPage() {
  const { theme, resolvedTheme, setTheme } = useTheme();

  return (
    <div className="space-y-6">
      <PageHeader
        title="Settings"
        description="Manage your display theme, language preferences, and regional settings."
        breadcrumbs={[
          { label: "ERP Workspace", href: "/erp" },
          { label: "Settings" },
        ]}
      />

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle>Theme & Appearance</CardTitle>
            <CardDescription>
              Select light, dark, or OS-synchronized theme mode. Active:{" "}
              <strong>{resolvedTheme}</strong>.
            </CardDescription>
          </CardHeader>
          <CardContent className="flex flex-wrap gap-2">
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
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Language & Regional Preferences</CardTitle>
            <CardDescription>
              Choose your preferred interface language for Erasyntech ERP.
            </CardDescription>
          </CardHeader>
          <CardContent className="flex items-center justify-between text-sm">
            <span className="text-slate-600 dark:text-slate-300">
              Interface Language
            </span>
            <LocaleSwitcher />
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
