import React from "react";
import Link from "next/link";
import { ArrowUpRight, type LucideIcon } from "lucide-react";
import { Badge, type BadgeTone } from "@/components/ui/Badge";
import { cn } from "@/lib/utils";

export type TileAccent =
  | "teal"
  | "navy"
  | "sky"
  | "emerald"
  | "indigo"
  | "amber"
  | "slate"
  | "rose";

const ACCENT_STYLES: Record<
  TileAccent,
  {
    iconBg: string;
    iconText: string;
    borderHover: string;
    topBar: string;
  }
> = {
  teal: {
    iconBg: "bg-teal-50 dark:bg-teal-950/60",
    iconText: "text-teal-700 dark:text-teal-300",
    borderHover: "hover:border-teal-500/70 dark:hover:border-teal-400/70",
    topBar: "bg-teal-600 dark:bg-teal-400",
  },
  navy: {
    iconBg: "bg-slate-100 dark:bg-slate-800",
    iconText: "text-slate-900 dark:text-slate-100",
    borderHover: "hover:border-slate-500/70 dark:hover:border-slate-400/70",
    topBar: "bg-slate-900 dark:bg-slate-300",
  },
  sky: {
    iconBg: "bg-sky-50 dark:bg-sky-950/60",
    iconText: "text-sky-700 dark:text-sky-300",
    borderHover: "hover:border-sky-500/70 dark:hover:border-sky-400/70",
    topBar: "bg-sky-600 dark:bg-sky-400",
  },
  emerald: {
    iconBg: "bg-emerald-50 dark:bg-emerald-950/60",
    iconText: "text-emerald-700 dark:text-emerald-300",
    borderHover: "hover:border-emerald-500/70 dark:hover:border-emerald-400/70",
    topBar: "bg-emerald-600 dark:bg-emerald-400",
  },
  indigo: {
    iconBg: "bg-indigo-50 dark:bg-indigo-950/60",
    iconText: "text-indigo-700 dark:text-indigo-300",
    borderHover: "hover:border-indigo-500/70 dark:hover:border-indigo-400/70",
    topBar: "bg-indigo-600 dark:bg-indigo-400",
  },
  amber: {
    iconBg: "bg-amber-50 dark:bg-amber-950/60",
    iconText: "text-amber-700 dark:text-amber-300",
    borderHover: "hover:border-amber-500/70 dark:hover:border-amber-400/70",
    topBar: "bg-amber-600 dark:bg-amber-400",
  },
  slate: {
    iconBg: "bg-slate-100 dark:bg-slate-800/80",
    iconText: "text-slate-700 dark:text-slate-300",
    borderHover: "hover:border-slate-400 dark:hover:border-slate-500",
    topBar: "bg-slate-600 dark:bg-slate-400",
  },
  rose: {
    iconBg: "bg-rose-50 dark:bg-rose-950/60",
    iconText: "text-rose-700 dark:text-rose-300",
    borderHover: "hover:border-rose-500/70 dark:hover:border-rose-400/70",
    topBar: "bg-rose-600 dark:bg-rose-400",
  },
};

export interface SquareDashboardTileProps {
  id: string;
  title: string;
  description: string;
  icon: LucideIcon;
  accent?: TileAccent;
  statusLabel?: string;
  statusTone?: BadgeTone;
  metricLabel?: string;
  metricValue?: string;
  href: string;
  actionLabel?: string;
  className?: string;
}

export function SquareDashboardTile({
  id,
  title,
  description,
  icon: Icon,
  accent = "teal",
  statusLabel,
  statusTone = "neutral",
  metricLabel,
  metricValue,
  href,
  actionLabel = "Open",
  className,
}: SquareDashboardTileProps) {
  const styles = ACCENT_STYLES[accent];

  return (
    <Link
      href={href}
      data-tile-id={id}
      aria-label={`${title} — ${description}`}
      className={cn(
        "group relative flex min-h-[220px] flex-col justify-between overflow-hidden rounded-xl border border-slate-200 bg-white p-5 shadow-xs transition-all duration-200 hover:-translate-y-0.5 hover:shadow-md active:translate-y-0 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-teal-600 sm:aspect-square dark:border-slate-800 dark:bg-slate-900",
        styles.borderHover,
        className
      )}
    >
      {/* Subtle top accent bar */}
      <span
        aria-hidden="true"
        className={cn(
          "absolute inset-x-0 top-0 h-0.5 opacity-80 transition-opacity group-hover:opacity-100",
          styles.topBar
        )}
      />

      {/* Top row: Icon + Status Badge */}
      <div className="flex items-start justify-between gap-2">
        <div
          className={cn(
            "flex h-11 w-11 shrink-0 items-center justify-center rounded-xl transition-transform duration-200 group-hover:scale-105",
            styles.iconBg,
            styles.iconText
          )}
        >
          <Icon className="h-5 w-5" aria-hidden="true" />
        </div>
        {statusLabel && <Badge tone={statusTone}>{statusLabel}</Badge>}
      </div>

      {/* Middle: Title & Description */}
      <div className="my-auto py-3">
        <h3 className="text-base font-semibold tracking-tight text-slate-900 transition-colors group-hover:text-teal-700 dark:text-slate-100 dark:group-hover:text-teal-300">
          {title}
        </h3>
        <p className="mt-1.5 line-clamp-3 text-xs leading-relaxed text-slate-500 dark:text-slate-400">
          {description}
        </p>
      </div>

      {/* Bottom: Metric + Clickable Affordance */}
      <div className="flex items-end justify-between gap-2 border-t border-slate-100 pt-3 dark:border-slate-800">
        <div className="min-w-0">
          {metricValue ? (
            <>
              <p className="truncate text-sm font-bold text-slate-900 dark:text-white">
                {metricValue}
              </p>
              {metricLabel && (
                <p className="truncate text-[11px] text-slate-500 dark:text-slate-400">
                  {metricLabel}
                </p>
              )}
            </>
          ) : (
            <span className="text-[11px] font-medium text-slate-400 dark:text-slate-500">
              Dedicated dashboard
            </span>
          )}
        </div>

        <span className="inline-flex shrink-0 items-center gap-1 text-xs font-semibold text-teal-700 transition-transform duration-200 group-hover:translate-x-0.5 dark:text-teal-400">
          {actionLabel}
          <ArrowUpRight className="h-3.5 w-3.5" aria-hidden="true" />
        </span>
      </div>
    </Link>
  );
}
