"use client";

import React from "react";
import Link from "next/link";
import { ArrowLeft, CreditCard, Receipt } from "lucide-react";
import { PageHeader } from "@/components/layout/PageHeader";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { DataTable, type ColumnDef } from "@/components/ui/DataTable";
import { DemoBanner } from "@/components/ui/DemoBanner";
import { StatCard } from "@/components/ui/StatCard";
import {
  DEMO_BILLING_HISTORY,
  PORTAL_SUBSCRIPTION_DEMO,
  type DemoBillingInvoice,
} from "@/lib/demo-data";

export default function PortalBillingPage() {
  const billingCols: ColumnDef<DemoBillingInvoice>[] = [
    { key: "id", header: "Invoice Reference", render: (r) => r.id },
    { key: "issuedDate", header: "Issued Date", render: (r) => r.issuedDate },
    { key: "period", header: "Billing Period", render: (r) => r.period },
    { key: "plan", header: "Description", render: (r) => r.plan },
    {
      key: "amount",
      header: "Amount",
      align: "right",
      render: (r) => r.amountUsd,
    },
    {
      key: "status",
      header: "Payment Status",
      render: (r) => (
        <Badge tone={r.status === "Illustrative Paid" ? "success" : "warning"}>
          {r.status}
        </Badge>
      ),
    },
  ];

  return (
    <div className="space-y-6">
      <PageHeader
        title="Billing & Payments"
        description="Illustrative invoice history, billing summary, and payment status."
        breadcrumbs={[
          { label: "Customer Portal", href: "/portal" },
          { label: "Billing & Payments" },
        ]}
        badge={<Badge tone="warning">Illustrative Only</Badge>}
        actions={
          <Link href="/portal">
            <Button variant="outline" size="sm">
              <ArrowLeft className="h-3.5 w-3.5" aria-hidden="true" />
              Back to Portal
            </Button>
          </Link>
        }
      />

      <DemoBanner
        title="Simulated Billing & Payment Records"
        description="All invoices and payment statuses below are illustrative demo data. No real payment gateway is connected."
      />

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
        <StatCard
          label="Current Plan (Demo)"
          value={PORTAL_SUBSCRIPTION_DEMO.planName}
          sublabel={PORTAL_SUBSCRIPTION_DEMO.billingCycle}
          icon={<CreditCard className="h-4 w-4" aria-hidden="true" />}
        />
        <StatCard
          label="Next Renewal (Demo)"
          value={PORTAL_SUBSCRIPTION_DEMO.nextRenewalDate}
          sublabel="Auto-renewal simulation"
        />
        <StatCard
          label="Total Demo Invoices"
          value={DEMO_BILLING_HISTORY.length}
          sublabel="Illustrative history"
          icon={<Receipt className="h-4 w-4" aria-hidden="true" />}
        />
      </div>

      <DataTable
        columns={billingCols}
        rows={DEMO_BILLING_HISTORY}
        getRowKey={(r) => r.id}
        footerNote="Illustrative billing records only. No real financial transaction or invoice ledger is connected."
      />
    </div>
  );
}
