"use client";

import React from "react";
import { AlertCircle, CheckCircle2, Loader2 } from "lucide-react";
import { cn } from "@/lib/utils";

export function InqilabCard({
  children,
  className,
}: {
  children: React.ReactNode;
  className?: string;
}) {
  return (
    <div
      className={cn(
        "min-w-0 rounded-xl border border-[#E5E7EB] bg-[#FFFFFF] p-5 text-[#111827]",
        className
      )}
    >
      {children}
    </div>
  );
}

export function InqilabButton({
  variant = "primary",
  size = "md",
  isLoading = false,
  className,
  disabled,
  children,
  type = "button",
  ...props
}: React.ButtonHTMLAttributes<HTMLButtonElement> & {
  variant?: "primary" | "outline" | "danger" | "ghost";
  size?: "sm" | "md";
  isLoading?: boolean;
}) {
  const variants = {
    primary: "bg-[#B91C1C] text-[#FFFFFF] hover:bg-[#7F1D1D]",
    outline:
      "border border-[#E5E7EB] bg-[#FFFFFF] text-[#111827] hover:bg-[#F9FAFB]",
    danger: "bg-[#7F1D1D] text-[#FFFFFF] hover:bg-[#991B1B]",
    ghost: "text-[#6B7280] hover:bg-[#F9FAFB] hover:text-[#111827]",
  };
  const sizes = {
    sm: "h-8 px-3 text-xs",
    md: "h-9 px-4 text-sm",
  };
  return (
    <button
      type={type}
      disabled={disabled || isLoading}
      className={cn(
        "inline-flex items-center justify-center gap-2 rounded-lg font-medium transition-colors focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#B91C1C] disabled:pointer-events-none disabled:opacity-50 cursor-pointer",
        variants[variant],
        sizes[size],
        className
      )}
      {...props}
    >
      {isLoading && <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" />}
      {children}
    </button>
  );
}

export function InqilabStatusBadge({ status }: { status: string }) {
  const norm = status.toLowerCase();
  const styles =
    norm === "active" || norm === "completed" || norm === "available"
      ? "border-emerald-200 bg-emerald-50 text-emerald-800"
      : norm === "pending" || norm === "approved" || norm === "assigned"
        ? "border-amber-200 bg-amber-50 text-amber-800"
        : norm === "in_progress" || norm === "in_maintenance" || norm === "archived"
          ? "border-[#FECACA] bg-[#FEF2F2] text-[#B91C1C]"
          : "border-[#E5E7EB] bg-[#F9FAFB] text-[#6B7280]";
  return (
    <span
      className={cn(
        "inline-flex items-center rounded-full border px-2.5 py-0.5 text-xs font-medium capitalize",
        styles
      )}
    >
      {status.replace(/_/g, " ")}
    </span>
  );
}

export function InqilabFeedbackBanner({
  error,
  success,
  onClear,
}: {
  error?: string | null;
  success?: string | null;
  onClear?: () => void;
}) {
  if (!error && !success) return null;
  return (
    <div
      role={error ? "alert" : "status"}
      className={cn(
        "flex items-center justify-between gap-3 rounded-lg border px-4 py-3 text-sm",
        error
          ? "border-[#FECACA] bg-[#FEF2F2] text-[#7F1D1D]"
          : "border-emerald-200 bg-emerald-50 text-emerald-900"
      )}
    >
      <span className="flex items-center gap-2">
        {error ? (
          <AlertCircle className="h-4 w-4 shrink-0 text-[#B91C1C]" aria-hidden="true" />
        ) : (
          <CheckCircle2 className="h-4 w-4 shrink-0 text-emerald-700" aria-hidden="true" />
        )}
        <span>{error || success}</span>
      </span>
      {onClear && (
        <button
          type="button"
          onClick={onClear}
          className="text-xs font-medium underline hover:no-underline cursor-pointer"
        >
          Dismiss
        </button>
      )}
    </div>
  );
}
