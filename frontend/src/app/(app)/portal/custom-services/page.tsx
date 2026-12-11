import React from "react";
import Link from "next/link";
import {
  ArrowLeft,
  CheckCircle2,
  ClipboardList,
  Clock,
  FileText,
  PlusCircle,
} from "lucide-react";
import { PageHeader } from "@/components/layout/PageHeader";
import { Button } from "@/components/ui/Button";
import {
  SquareDashboardTile,
  type SquareDashboardTileProps,
} from "@/components/ui/SquareDashboardTile";

const CUSTOM_SOLUTION_TILES: readonly SquareDashboardTileProps[] = [
  {
    id: "request-solution",
    title: "Request a Solution",
    description: "Submit a new custom ERP feature or workflow request.",
    icon: PlusCircle,
    accent: "teal",
    href: "/services/request",
    actionLabel: "Start Request",
  },
  {
    id: "my-requests",
    title: "My Requests",
    description: "Review submitted solution requests and current status.",
    icon: ClipboardList,
    accent: "navy",
    href: "/services/requests",
    actionLabel: "View Requests",
  },
  {
    id: "quotations",
    title: "Quotations",
    description: "Inspect scope summaries, estimates, and timelines.",
    icon: FileText,
    accent: "amber",
    href: "/services/quotations",
    actionLabel: "View Quotations",
  },
  {
    id: "in-progress",
    title: "In Progress",
    description: "Track active custom solutions currently in delivery.",
    icon: Clock,
    accent: "sky",
    href: "/services/progress",
    actionLabel: "Track Progress",
  },
  {
    id: "completed",
    title: "Completed",
    description: "Browse delivered and finalized custom solutions.",
    icon: CheckCircle2,
    accent: "emerald",
    href: "/services/completed",
    actionLabel: "View Completed",
  },
];

export default function PortalCustomServicesPage() {
  return (
    <div className="space-y-6">
      <PageHeader
        title="Custom Solutions"
        description="Request, review, and track tailored ERP solutions for your business."
        breadcrumbs={[
          { label: "Customer Portal", href: "/portal" },
          { label: "Custom Solutions" },
        ]}
        actions={
          <Link href="/portal">
            <Button variant="outline" size="sm">
              <ArrowLeft className="h-3.5 w-3.5" aria-hidden="true" />
              Back to Portal
            </Button>
          </Link>
        }
      />

      <section aria-label="Custom Solutions Navigation">
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-5">
          {CUSTOM_SOLUTION_TILES.map((tile) => (
            <SquareDashboardTile key={tile.id} {...tile} />
          ))}
        </div>
      </section>
    </div>
  );
}
