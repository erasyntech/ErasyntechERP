import React from "react";
import Link from "next/link";
import { ArrowLeft, CheckCircle2, FileText } from "lucide-react";
import { PageHeader } from "@/components/layout/PageHeader";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/Card";
import { DemoBanner } from "@/components/ui/DemoBanner";
import { INITIAL_CUSTOM_SERVICE_REQUESTS } from "@/lib/demo-data";

export default function QuotationsPage() {
  const quotedRequests = INITIAL_CUSTOM_SERVICE_REQUESTS.filter(
    (r) => Boolean(r.quotation)
  );

  return (
    <div className="space-y-6">
      <PageHeader
        title="Quotations"
        description="Illustrative scope summaries, estimated timelines, and included services."
        breadcrumbs={[
          { label: "ERP Workspace", href: "/erp" },
          { label: "Custom Solutions", href: "/services" },
          { label: "Quotations" },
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
        title="Simulated Quotations Only"
        description="All quoted amounts, timelines, and statuses below are demonstration data. No real quotation is issued and no payment is taken."
      />

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        {quotedRequests.map((req) => {
          const q = req.quotation!;
          return (
            <Card key={req.id}>
              <CardHeader className="border-b border-slate-100 pb-4 dark:border-slate-800">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <CardTitle className="flex items-center gap-2 text-base">
                    <FileText
                      className="h-4 w-4 text-teal-600"
                      aria-hidden="true"
                    />
                    {req.title}
                  </CardTitle>
                  <Badge tone="warning">{q.paymentStatus}</Badge>
                </div>
              </CardHeader>
              <CardContent className="space-y-4 pt-4 text-xs">
                <p className="text-slate-600 dark:text-slate-400">
                  {q.scopeSummary}
                </p>

                <div className="grid grid-cols-2 gap-4 rounded-lg bg-slate-50 p-3 dark:bg-slate-950/60">
                  <div>
                    <span className="text-slate-500">Quoted Amount</span>
                    <p className="mt-0.5 text-sm font-bold text-slate-900 dark:text-white">
                      {q.estimatedCostUsd}
                    </p>
                  </div>
                  <div>
                    <span className="text-slate-500">Estimated Delivery</span>
                    <p className="mt-0.5 text-sm font-bold text-slate-900 dark:text-white">
                      {q.estimatedWeeks} weeks
                    </p>
                  </div>
                </div>

                <div>
                  <p className="font-semibold text-slate-800 dark:text-slate-200">
                    Included Services
                  </p>
                  <ul className="mt-1.5 space-y-1 text-slate-600 dark:text-slate-400">
                    {q.includedServices.map((item) => (
                      <li key={item} className="flex items-center gap-1.5">
                        <CheckCircle2
                          className="h-3.5 w-3.5 text-teal-600"
                          aria-hidden="true"
                        />
                        <span>{item}</span>
                      </li>
                    ))}
                  </ul>
                </div>
              </CardContent>
            </Card>
          );
        })}
      </div>
    </div>
  );
}
