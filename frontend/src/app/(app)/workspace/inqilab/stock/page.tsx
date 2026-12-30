"use client";

import React from "react";
import Link from "next/link";
import { InqilabButton, InqilabCard } from "@/components/inqilab/InqilabPrimitives";
import { InqilabWorkspaceShell } from "@/components/inqilab/InqilabWorkspaceShell";

export default function InqilabStockOpsRedirectPage() {
  return (
    <InqilabWorkspaceShell
      title="Stock Operations"
      subtitle="Use the canonical Warehouse and Inventory Control workspaces"
    >
      <InqilabCard>
        <div className="space-y-4 py-4">
          <h2 className="text-base font-semibold text-[#111827]">
            Consolidated into Warehouse &amp; Inventory Control
          </h2>
          <p className="text-sm text-[#6B7280]">
            Stock locations, inter-warehouse transfers, batches, reorder rules, adjustments,
            and inventory audit logs are managed through the canonical Warehouse and
            Inventory Control modules.
          </p>
          <div className="flex flex-wrap gap-3">
            <Link href="/workspace/inqilab/warehouse">
              <InqilabButton size="sm">Open Warehouse</InqilabButton>
            </Link>
            <Link href="/workspace/inqilab/control">
              <InqilabButton size="sm" variant="outline">
                Open Inventory Control
              </InqilabButton>
            </Link>
          </div>
        </div>
      </InqilabCard>
    </InqilabWorkspaceShell>
  );
}
