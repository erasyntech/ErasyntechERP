import React from "react";
import { Card, CardContent } from "./Card";
import { cn } from "@/lib/utils";

export interface StatCardProps {
  label: string;
  value: React.ReactNode;
  sublabel?: string;
  badge?: React.ReactNode;
  icon?: React.ReactNode;
  className?: string;
}

export function StatCard({
  label,
  value,
  sublabel,
  badge,
  icon,
  className,
}: StatCardProps) {
  return (
    <Card className={cn("transition-colors", className)}>
      <CardContent className="p-5">
        <div className="flex items-center justify-between gap-2">
          <span className="text-xs font-medium uppercase tracking-wider text-slate-500 dark:text-slate-400">
            {label}
          </span>
          <div className="flex items-center gap-2">
            {badge}
            {icon && (
              <span className="text-slate-400 dark:text-slate-500">{icon}</span>
            )}
          </div>
        </div>
        <div className="mt-2.5 text-2xl font-bold tracking-tight text-slate-900 dark:text-slate-100">
          {value}
        </div>
        {sublabel && (
          <p className="mt-1 text-xs text-slate-500 dark:text-slate-400">
            {sublabel}
          </p>
        )}
      </CardContent>
    </Card>
  );
}
