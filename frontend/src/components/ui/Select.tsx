import React from "react";
import { cn } from "@/lib/utils";

export interface SelectProps
  extends React.SelectHTMLAttributes<HTMLSelectElement> {
  hasError?: boolean;
}

export const Select = React.forwardRef<HTMLSelectElement, SelectProps>(
  ({ className, hasError = false, children, ...props }, ref) => {
    return (
      <select
        ref={ref}
        aria-invalid={hasError || undefined}
        className={cn(
          "flex h-9 w-full rounded-lg border bg-white px-3 py-1.5 text-sm text-slate-900 transition-colors focus-visible:outline-2 focus-visible:outline-offset-0 focus-visible:outline-teal-600 disabled:cursor-not-allowed disabled:opacity-50 dark:bg-slate-950 dark:text-slate-100",
          hasError
            ? "border-red-500 focus-visible:outline-red-600 dark:border-red-500"
            : "border-slate-300 dark:border-slate-700",
          className
        )}
        {...props}
      >
        {children}
      </select>
    );
  }
);
Select.displayName = "Select";

export interface TextareaProps
  extends React.TextareaHTMLAttributes<HTMLTextAreaElement> {
  hasError?: boolean;
}

export const Textarea = React.forwardRef<HTMLTextAreaElement, TextareaProps>(
  ({ className, hasError = false, ...props }, ref) => {
    return (
      <textarea
        ref={ref}
        aria-invalid={hasError || undefined}
        className={cn(
          "flex min-h-[96px] w-full rounded-lg border bg-white px-3 py-2 text-sm text-slate-900 placeholder:text-slate-400 transition-colors focus-visible:outline-2 focus-visible:outline-offset-0 focus-visible:outline-teal-600 disabled:cursor-not-allowed disabled:opacity-50 dark:bg-slate-950 dark:text-slate-100 dark:placeholder:text-slate-500",
          hasError
            ? "border-red-500 focus-visible:outline-red-600 dark:border-red-500"
            : "border-slate-300 dark:border-slate-700",
          className
        )}
        {...props}
      />
    );
  }
);
Textarea.displayName = "Textarea";
