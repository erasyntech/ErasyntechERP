"use client";

import React from "react";
import Link from "next/link";
import { ArrowLeft, CreditCard } from "lucide-react";
import { useAuth } from "@/components/auth/AuthContext";
import { PageHeader } from "@/components/layout/PageHeader";
import { Button } from "@/components/ui/Button";
import { Card, CardContent } from "@/components/ui/Card";

export default function PortalSubscriptionPage() {
  const { status } = useAuth();

  return (
    <div className="space-y-6">
      <PageHeader
        breadcrumbs={[
          { label: "Customer Portal", href: "/portal" },
          { label: "Subscription" },
        ]}
        title="Subscription Management"
        description="Manage your organization's active SaaS plan and renewal details."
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
          <CreditCard className="h-8 w-8 text-slate-400" aria-hidden="true" />
          <p className="text-sm font-medium text-slate-900 dark:text-white">
            {status === "authenticated"
              ? "Subscription information unavailable"
              : "Sign in required"}
          </p>
          <p className="max-w-md text-xs text-slate-500">
            {status === "authenticated"
              ? "Subscription plan details will appear here once your organization's subscription is active."
              : "Sign in to view your organization's subscription details."}
          </p>
          {status !== "authenticated" && (
            <Link href="/login?next=/portal/subscription">
              <Button size="sm">Sign In</Button>
            </Link>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
