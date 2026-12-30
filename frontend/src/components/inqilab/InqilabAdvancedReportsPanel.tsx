"use client";

import React from "react";
import { InqilabCard } from "@/components/inqilab/InqilabPrimitives";

export function InqilabAdvancedReportsPanel() {
  return (
    <InqilabCard>
      <div className="py-4">
        <h2 className="text-sm font-semibold text-[#111827]">
          Advanced Inventory Reports — Not available yet.
        </h2>
        <p className="mt-1 text-xs text-[#6B7280]">
          Advanced operational reports and scheduled exports are deferred for
          this Preview release. Core Asset Register reports and CSV, XLSX, and
          PDF exports remain available above.
        </p>
      </div>
    </InqilabCard>
  );
}
