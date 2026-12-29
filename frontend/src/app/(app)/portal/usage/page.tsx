"use client";

import React from "react";
import Link from "next/link";
import { Activity, ArrowLeft } from "lucide-react";
import { useAuth } from "@/components/auth/AuthContext";
import { PageHeader } from "@/components/layout/PageHeader";
import { Button } from "@/components/ui/Button";
import { Card, CardContent } from "@/components/ui/Card";

export default function PortalUsagePage() {
  const { status } = useAuth();

  return (
    <div className="space-y-6">
      <PageHeader
        breadcrumbs={[
          { label: "Customer Portal", href: "/portal" },
          { label: "Usage & Quotas" },
        ]}
        title="Usage & Quotas"
        description="Monitor user seats and storage consumption for your organization."
        actions={
          <Link href="/portal">
            <Button variant="outline" size="sm">
              <ArrowLeft className="h-4 w-4" aria-hidden="true" />
              Portal
            </Button>
          </Link>
        }
      />

      <Card>
        <CardContent className="flex flex-col items-center justify-center gap-3 py-12 text-center">
          <Activity className="h-8 w-8 text-slate-400" aria-hidden="true" />
          <p className="text-sm font-medium text-slate-900 dark:text-white">
            {status === "authenticated"
              ? "Usage information unavailable"
              : "Sign in required"}
          </p>
          <p className="max-w-md text-xs text-slate-500">
            {status === "authenticated"
              ? "Seat and storage usage metrics will appear here once connected."
              : "Sign in to view your organization's usage metrics."}
          </p>
          {status !== "authenticated" && (
            <Link href="/login?next=/portal/usage">
              <Button size="sm">Sign In</Button>
            </Link>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
