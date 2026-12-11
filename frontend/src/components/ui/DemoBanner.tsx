import React from "react";
import { Info } from "lucide-react";
import { Badge } from "./Badge";
import { cn } from "@/lib/utils";

export interface DemoBannerProps {
  title?: string;
  description: string;
  badgeLabel?: string;
  className?: string;
  actions?: React.ReactNode;
}

export function DemoBanner({
  title = "Frontend Demo / Illustrative Data",
  description,
  badgeLabel = "Demo Mode",
  className,
  actions,
}: DemoBannerProps) {
  return (
    <div
      role="note"
      className={cn(
        "flex flex-col gap-3 rounded-xl border border-amber-200 bg-amber-50/70 px-4 py-3 text-xs text-amber-950 sm:flex-row sm:items-center sm:justify-between dark:border-amber-900/60 dark:bg-amber-950/30 dark:text-amber-100",
        className
      )}
    >
      <div className="flex items-start gap-2.5">
        <Info
          className="mt-0.5 h-4 w-4 shrink-0 text-amber-700 dark:text-amber-400"
          aria-hidden="true"
        />
        <div>
          <div className="flex flex-wrap items-center gap-2">
            <span className="font-semibold">{title}</span>
            <Badge tone="warning">{badgeLabel}</Badge>
          </div>
          <p className="mt-0.5 text-amber-900/90 dark:text-amber-200/90">
            {description}
          </p>
        </div>
      </div>
      {actions && <div className="shrink-0">{actions}</div>}
    </div>
  );
}
