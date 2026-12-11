import React from "react";
import Link from "next/link";
import { ArrowLeft, CheckCircle2, Clock } from "lucide-react";
import { PageHeader } from "@/components/layout/PageHeader";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/Card";
import { DemoBanner } from "@/components/ui/DemoBanner";
import { INITIAL_CUSTOM_SERVICE_REQUESTS } from "@/lib/demo-data";

export default function InProgressSolutionsPage() {
  const inProgress = INITIAL_CUSTOM_SERVICE_REQUESTS.filter(
    (r) =>
      r.status === "Development in progress" || r.status === "Ready for review"
  );

  return (
    <div className="space-y-6">
      <PageHeader
        title="In Progress"
        description="Track custom solutions currently being built and prepared for your review."
        breadcrumbs={[
          { label: "ERP Workspace", href: "/erp" },
          { label: "Custom Solutions", href: "/services" },
          { label: "In Progress" },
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
        title="Simulated Delivery Progress"
        description="Delivery milestones shown here are demonstration data."
      />

      <div className="space-y-4">
        {inProgress.map((req) => (
          <Card key={req.id}>
            <CardHeader className="border-b border-slate-100 pb-4 dark:border-slate-800">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div>
                  <CardTitle className="text-base">{req.title}</CardTitle>
                  <p className="mt-0.5 text-xs text-slate-500 dark:text-slate-400">
                    {req.targetModule} · Updated {req.updatedAt}
                  </p>
                </div>
                <Badge tone="info">{req.status}</Badge>
              </div>
            </CardHeader>
            <CardContent className="pt-4">
              <ol className="grid grid-cols-1 gap-2 sm:grid-cols-2 lg:grid-cols-4">
                {req.milestones?.map((m) => (
                  <li
                    key={m.label}
                    className="flex items-center justify-between rounded-lg border border-slate-200 px-3 py-2.5 text-xs dark:border-slate-800"
                  >
                    <span className="flex items-center gap-2 font-medium text-slate-800 dark:text-slate-200">
                      {m.status === "Completed" ? (
                        <CheckCircle2
                          className="h-4 w-4 text-emerald-600"
                          aria-hidden="true"
                        />
                      ) : (
                        <Clock
                          className="h-4 w-4 text-amber-500"
                          aria-hidden="true"
                        />
                      )}
                      {m.label}
                    </span>
                    <Badge
                      tone={
                        m.status === "Completed"
                          ? "success"
                          : m.status === "In Progress"
                            ? "info"
                            : "neutral"
                      }
                    >
                      {m.status}
                    </Badge>
                  </li>
                ))}
              </ol>
            </CardContent>
          </Card>
        ))}
      </div>
    </div>
  );
}
