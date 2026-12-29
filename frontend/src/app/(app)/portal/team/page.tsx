"use client";

import React from "react";
import Link from "next/link";
import { ArrowLeft, Users } from "lucide-react";
import { useAuth } from "@/components/auth/AuthContext";
import { PageHeader } from "@/components/layout/PageHeader";
import { Button } from "@/components/ui/Button";
import { Card, CardContent } from "@/components/ui/Card";

export default function PortalTeamPage() {
  const { status } = useAuth();

  return (
    <div className="space-y-6">
      <PageHeader
        breadcrumbs={[
          { label: "Customer Portal", href: "/portal" },
          { label: "Team & Access" },
        ]}
        title="Team & Access"
        description="Manage organization members and role assignments."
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
          <Users className="h-8 w-8 text-slate-400" aria-hidden="true" />
          <p className="text-sm font-medium text-slate-900 dark:text-white">
            {status === "authenticated"
              ? "No team information available"
              : "Sign in required"}
          </p>
          <p className="max-w-md text-xs text-slate-500">
            {status === "authenticated"
              ? "Team directory and role management will appear here once connected."
              : "Sign in to view your organization's team directory."}
          </p>
          {status !== "authenticated" && (
            <Link href="/login?next=/portal/team">
              <Button size="sm">Sign In</Button>
            </Link>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
