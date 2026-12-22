import React from "react";
import Link from "next/link";
import { AlertTriangle, Eye } from "lucide-react";
import type { PreviewExchangeResult } from "@/lib/cms-preview";

function describePreviewError(result: Extract<PreviewExchangeResult, { ok: false }>): {
  heading: string;
  description: string;
} {
  if (result.status === 400) {
    return {
      heading: "Missing Preview Token",
      description:
        "No preview token was provided. Return to CMS Admin and click Preview to issue a single-use preview link.",
    };
  }
  if (result.status === 410) {
    return {
      heading: "Preview Link Already Used",
      description:
        "This single-use preview token has already been consumed and cannot be replayed. Return to CMS Admin to generate a fresh preview.",
    };
  }
  if (result.status === 401) {
    return {
      heading: "Preview Link Expired or Invalid",
      description: `${result.detail}. Return to CMS Admin to generate a new preview token.`,
    };
  }
  return {
    heading: "Preview Unavailable",
    description: result.detail || "Unable to load preview content right now.",
  };
}

function renderBlock(blk: Record<string, unknown>, idx: number) {
  if (typeof blk.text === "string") {
    return <p key={idx}>{blk.text}</p>;
  }
  if (typeof blk.content === "string") {
    return <p key={idx}>{blk.content}</p>;
  }
  if (typeof blk.heading === "string") {
    return (
      <h2 key={idx} className="text-xl font-semibold text-slate-900 dark:text-white">
        {blk.heading}
      </h2>
    );
  }
  return null;
}

export function CmsPreviewView({
  result,
  locale,
}: {
  result: PreviewExchangeResult;
  locale: string;
}) {
  if (!result.ok) {
    const { heading, description } = describePreviewError(result);
    return (
      <section className="mx-auto max-w-2xl px-4 py-16 sm:px-6 lg:px-8">
        <div
          role="alert"
          className="rounded-xl border border-red-300 bg-red-50 p-6 text-red-900 dark:border-red-800 dark:bg-red-950/40 dark:text-red-200"
        >
          <div className="flex items-start gap-3">
            <AlertTriangle className="mt-0.5 h-5 w-5 shrink-0" />
            <div className="space-y-2">
              <h1 className="text-lg font-semibold">{heading}</h1>
              <p className="text-sm">{description}</p>
              <div className="pt-2">
                <Link
                  href="/admin/cms"
                  className="inline-flex items-center rounded-md border border-red-400 bg-white px-3 py-1.5 text-sm font-medium text-red-900 hover:bg-red-100 dark:border-red-700 dark:bg-slate-900 dark:text-red-100 dark:hover:bg-red-950"
                >
                  Back to CMS Admin
                </Link>
              </div>
            </div>
          </div>
        </div>
      </section>
    );
  }

  const page = result.data;

  return (
    <article className="mx-auto max-w-4xl space-y-6 px-4 py-12 sm:px-6 lg:px-8">
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-lg border border-amber-300 bg-amber-50 px-4 py-3 text-sm text-amber-950 dark:border-amber-800 dark:bg-amber-950/40 dark:text-amber-200">
        <div className="flex items-center gap-2">
          <Eye className="h-4 w-4 shrink-0" />
          <span className="font-medium">Single-Use CMS Preview</span>
          <span className="text-xs opacity-80">
            Locale: {page.locale || locale} · Revision: {page.revision_id}
          </span>
        </div>
        <Link
          href="/admin/cms"
          className="text-xs font-medium underline underline-offset-2 hover:opacity-80"
        >
          Back to CMS Admin
        </Link>
      </div>

      <header className="space-y-2">
        <h1 className="text-3xl font-bold tracking-tight text-slate-900 dark:text-white">
          {page.title || "Untitled Preview"}
        </h1>
      </header>

      <div className="space-y-4 text-slate-700 dark:text-slate-200">
        {Array.isArray(page.blocks) && page.blocks.length > 0 ? (
          page.blocks.map((blk, idx) => (
            <div key={idx}>{renderBlock(blk, idx)}</div>
          ))
        ) : (
          <p className="text-sm text-slate-500 dark:text-slate-400">
            This revision has no content blocks yet.
          </p>
        )}
      </div>
    </article>
  );
}
