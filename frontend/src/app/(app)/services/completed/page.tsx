"use client";

import React from "react";
import Link from "next/link";
import { ArrowLeft, CheckCircle2 } from "lucide-react";
import { PageHeader } from "@/components/layout/PageHeader";
import { Button } from "@/components/ui/Button";
import { Card, CardContent } from "@/components/ui/Card";

export default function ServiceCompletedPage() {
  return (
    <div className="space-y-6">
      <PageHeader
        breadcrumbs={[
          { label: "Customer Portal", href: "/portal" },
          { label: "Custom Solutions", href: "/portal/custom-services" },
          { label: "Completed Services" },
        ]}
        title="Completed Services"
        description="Browse delivered custom ERP solutions."
        actions={
          <Link href="/portal/custom-services">
            <Button variant="outline" size="sm">
              <ArrowLeft className="h-4 w-4" aria-hidden="true" />
              Back
            </Button>
          </Link>
        }
      />

      <Card>
        <CardContent className="flex flex-col items-center justify-center gap-3 py-12 text-center">
          <CheckCircle2 className="h-8 w-8 text-[#0033CC] dark:text-[#00D4FF]" aria-hidden="true" />
          <p className="text-sm font-medium text-slate-900 dark:text-white">
            Completed service records are not currently available online.
          </p>
          <Link href="/contact">
            <Button size="sm" variant="outline">Contact Sales</Button>
          </Link>
        </CardContent>
      </Card>
    </div>
  );
}
