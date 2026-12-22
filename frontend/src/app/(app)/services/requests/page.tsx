import React from "react";
import Link from "next/link";
import { ArrowLeft } from "lucide-react";
import { PageHeader } from "@/components/layout/PageHeader";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/Card";
import { DemoBanner } from "@/components/ui/DemoBanner";
import { INITIAL_CUSTOM_SERVICE_REQUESTS } from "@/lib/demo-data";

export default function MyRequestsPage() {
  return (
    <div className="space-y-6">
      <PageHeader
        title="My Requests"
        description="Submitted custom solution requests and their current review status."
        breadcrumbs={[
          { label: "ERP Workspace", href: "/erp" },
          { label: "Custom Solutions", href: "/services" },
          { label: "My Requests" },
        ]}
        actions={
          <div className="flex flex-wrap gap-2">
            <Link href="/services">
              <Button variant="outline" size="sm">
                <ArrowLeft className="h-3.5 w-3.5" aria-hidden="true" />
                Back to Custom Solutions
              </Button>
            </Link>
            <Link href="/services/request">
              <Button size="sm">Request a Solution</Button>
            </Link>
          </div>
        }
      />

      <DemoBanner
        title="Demo Requests List"
        description="The requests below are sample demonstration entries. Live request tracking will appear once connected to the backend."
      />

      <div className="grid grid-cols-1 gap-4 md:grid-cols-2 lg:grid-cols-3">
        {INITIAL_CUSTOM_SERVICE_REQUESTS.map((req) => (
          <Card key={req.id} className="flex flex-col justify-between">
            <CardHeader className="pb-2">
              <div className="flex items-start justify-between gap-2">
                <Badge tone="info">{req.targetModule}</Badge>
                <Badge
                  tone={
                    req.status === "Completed"
                      ? "success"
                      : req.status === "Quotation available"
                        ? "warning"
                        : "neutral"
                  }
                >
                  {req.status}
                </Badge>
              </div>
              <CardTitle className="pt-2 text-base">{req.title}</CardTitle>
            </CardHeader>
            <CardContent className="space-y-3 text-xs">
              <p className="text-slate-600 dark:text-slate-400">
                {req.shortDescription}
              </p>
              <div className="flex items-center justify-between border-t border-slate-100 pt-3 text-slate-500 dark:border-slate-800 dark:text-slate-400">
                <span>{req.industry}</span>
                <span>Updated {req.updatedAt}</span>
              </div>
            </CardContent>
          </Card>
        ))}
      </div>
    </div>
  );
}
