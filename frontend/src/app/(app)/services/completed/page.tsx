import React from "react";
import Link from "next/link";
import { ArrowLeft, CheckCircle2 } from "lucide-react";
import { PageHeader } from "@/components/layout/PageHeader";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/Card";
import { DemoBanner } from "@/components/ui/DemoBanner";
import { INITIAL_CUSTOM_SERVICE_REQUESTS } from "@/lib/demo-data";

export default function CompletedSolutionsPage() {
  const completed = INITIAL_CUSTOM_SERVICE_REQUESTS.filter(
    (r) => r.status === "Completed"
  );

  return (
    <div className="space-y-6">
      <PageHeader
        title="Completed"
        description="Delivered and finalized custom ERP solutions for your workspace."
        breadcrumbs={[
          { label: "ERP Workspace", href: "/erp" },
          { label: "Custom Solutions", href: "/services" },
          { label: "Completed" },
        ]}
        actions={
          <Link href="/services">
            <Button variant="outline" size="sm">
              <ArrowLeft className="h-3.5 w-3.5" aria-hidden="true" />
              Back to Custom Solutions
            </Button>
          </Link>
        }
      />

      <DemoBanner
        title="Demo Completed Solutions"
        description="Completed solution entries below are demonstration examples."
      />

      <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
        {completed.map((req) => (
          <Card key={req.id}>
            <CardHeader className="pb-2">
              <div className="flex items-center justify-between gap-2">
                <Badge tone="info">{req.targetModule}</Badge>
                <Badge tone="success">{req.status}</Badge>
              </div>
              <CardTitle className="flex items-center gap-2 pt-2 text-base">
                <CheckCircle2
                  className="h-4 w-4 text-emerald-600"
                  aria-hidden="true"
                />
                {req.title}
              </CardTitle>
            </CardHeader>
            <CardContent className="space-y-2 text-xs text-slate-600 dark:text-slate-400">
              <p>{req.requirements}</p>
              <p className="pt-2 text-[11px] text-slate-500">
                Delivered: {req.updatedAt}
              </p>
            </CardContent>
          </Card>
        ))}
      </div>
    </div>
  );
}
