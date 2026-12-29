"use client";

import React from "react";
import Link from "next/link";
import { ArrowLeft, PlusCircle } from "lucide-react";
import { PageHeader } from "@/components/layout/PageHeader";
import { Button } from "@/components/ui/Button";
import { Card, CardContent } from "@/components/ui/Card";

export default function ServiceRequestPage() {
  return (
    <div className="space-y-6">
      <PageHeader
        breadcrumbs={[
          { label: "Customer Portal", href: "/portal" },
          { label: "Custom Solutions", href: "/portal/custom-services" },
          { label: "Request a Solution" },
        ]}
        title="Request a Solution"
        description="Submit a custom ERP feature or workflow inquiry to our team."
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
          <PlusCircle className="h-8 w-8 text-[#0033CC] dark:text-[#00D4FF]" aria-hidden="true" />
          <p className="text-sm font-medium text-slate-900 dark:text-white">
            Online service requests are not currently available.
          </p>
          <p className="max-w-md text-xs text-slate-500">
            To discuss custom workflows or tailored ERP engineering, please contact our sales team directly.
          </p>
          <Link href="/contact">
            <Button size="sm">Contact Sales</Button>
          </Link>
        </CardContent>
      </Card>
    </div>
  );
}
