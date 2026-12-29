"use client";

import React from "react";
import Link from "next/link";
import { ArrowLeft, Receipt } from "lucide-react";
import { useAuth } from "@/components/auth/AuthContext";
import { PageHeader } from "@/components/layout/PageHeader";
import { Button } from "@/components/ui/Button";
import { Card, CardContent } from "@/components/ui/Card";

export default function PortalBillingPage() {
  const { status } = useAuth();

  return (
    <div className="space-y-6">
      <PageHeader
        breadcrumbs={[
          { label: "Customer Portal", href: "/portal" },
          { label: "Billing" },
        ]}
        title="Billing & Invoices"
        description="View invoice history and billing status for your organization."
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
          <Receipt className="h-8 w-8 text-slate-400" aria-hidden="true" />
          <p className="text-sm font-medium text-slate-900 dark:text-white">
            {status === "authenticated"
              ? "No billing information available"
              : "Sign in required"}
          </p>
          <p className="max-w-md text-xs text-slate-500">
            {status === "authenticated"
              ? "Billing records and invoices will appear here once your organization's billing account is connected."
              : "Sign in to view your organization's billing information."}
          </p>
          {status !== "authenticated" && (
            <Link href="/login?next=/portal/billing">
              <Button size="sm">Sign In</Button>
            </Link>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
