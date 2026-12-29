"use client";

import React from "react";
import Link from "next/link";
import { ArrowLeft, Compass } from "lucide-react";
import { useAuth } from "@/components/auth/AuthContext";
import { PageHeader } from "@/components/layout/PageHeader";
import { Button } from "@/components/ui/Button";
import { Card, CardContent } from "@/components/ui/Card";

export default function PortalExplorePage() {
  const { status } = useAuth();

  return (
    <div className="space-y-6">
      <PageHeader
        breadcrumbs={[
          { label: "Customer Portal", href: "/portal" },
          { label: "Explore Modules" },
        ]}
        title="Explore Modules"
        description="Discover additional ERP modules available for your organization."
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
          <Compass className="h-8 w-8 text-slate-400" aria-hidden="true" />
          <p className="text-sm font-medium text-slate-900 dark:text-white">
            {status === "authenticated"
              ? "No additional modules or content available."
              : "Sign in required"}
          </p>
          <p className="max-w-md text-xs text-slate-500">
            {status === "authenticated"
              ? "Additional module recommendations will appear here when available for your subscription."
              : "Sign in to view additional modules available for your organization."}
          </p>
          {status !== "authenticated" && (
            <Link href="/login?next=/portal/explore">
              <Button size="sm">Sign In</Button>
            </Link>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
