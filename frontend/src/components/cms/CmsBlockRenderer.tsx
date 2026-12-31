import React from "react";

function str(v: unknown): string {
  return typeof v === "string" ? v : "";
}

function safeUrl(v: unknown): string | null {
  const s = str(v).trim();
  if (!s) return null;
  if (s.startsWith("/") || s.startsWith("https://") || s.startsWith("http://")) return s;
  return null;
}

export function renderCmsBlock(blk: Record<string, unknown>, idx: number): React.ReactNode {
  const type = str(blk.type).toLowerCase();
  const text = str(blk.text) || str(blk.content) || str(blk.heading);

  if (type === "site_settings") return null;

  if (type === "heading" || (!type && typeof blk.heading === "string")) {
    const heading = str(blk.heading) || text;
    return heading ? (
      <h2 key={idx} className="text-2xl font-semibold tracking-tight text-slate-900 dark:text-white">
        {heading}
      </h2>
    ) : null;
  }

  if (type === "quote") {
    return text ? (
      <blockquote
        key={idx}
        className="border-l-4 border-slate-300 pl-4 italic text-slate-600 dark:border-slate-600 dark:text-slate-300"
      >
        {text}
      </blockquote>
    ) : null;
  }

  if (type === "button") {
    const label = str(blk.label) || text || "Learn more";
    const href = safeUrl(blk.url) || safeUrl(blk.href);
    if (!href) return null;
    return (
      <div key={idx}>
        <a
          href={href}
          className="inline-flex items-center rounded-md bg-slate-900 px-4 py-2 text-sm font-medium text-white hover:bg-slate-700 dark:bg-white dark:text-slate-900 dark:hover:bg-slate-200"
        >
          {label}
        </a>
      </div>
    );
  }

  if (type === "list") {
    const items = Array.isArray(blk.items)
      ? blk.items.filter((i): i is string => typeof i === "string" && i.trim().length > 0)
      : [];
    if (text && items.length === 0) return <p key={idx}>{text}</p>;
    return items.length ? (
      <ul key={idx} className="list-disc space-y-1 pl-6">
        {items.map((item, i) => (
          <li key={i}>{item}</li>
        ))}
      </ul>
    ) : null;
  }

  if (type === "image") {
    const url = safeUrl(blk.url);
    const alt = str(blk.alt) || str(blk.alt_text_en) || str(blk.caption);
    if (url) {
      return (
        <figure key={idx} className="space-y-2">
          {/* Media bytes are served from the BFF media store; url embeds the resolved CDN location when available. */}
          {/* eslint-disable-next-line @next/next/no-img-element */}
          <img src={url} alt={alt} className="max-h-96 w-auto rounded-lg object-contain" />
          {str(blk.caption) ? <figcaption className="text-sm text-slate-500">{str(blk.caption)}</figcaption> : null}
        </figure>
      );
    }
    const assetId = str(blk.asset_id);
    return assetId ? (
      <p key={idx} className="text-sm italic text-slate-500">
        Image asset {assetId}
        {alt ? ` — ${alt}` : ""}
      </p>
    ) : null;
  }

  // paragraph (default) and legacy blocks
  if (type === "paragraph" || !type) {
    if (typeof blk.heading === "string" && !text) {
      return (
        <h2 key={idx} className="text-2xl font-semibold text-slate-900 dark:text-white">
          {blk.heading}
        </h2>
      );
    }
    return text ? <p key={idx}>{text}</p> : null;
  }

  return text ? <p key={idx}>{text}</p> : null;
}

export function CmsBlockRenderer({ blocks }: { blocks: Array<Record<string, unknown>> }) {
  return (
    <div className="space-y-4 text-slate-700 dark:text-slate-200">
      {blocks.map((blk, idx) => (
        <React.Fragment key={idx}>{renderCmsBlock(blk, idx)}</React.Fragment>
      ))}
    </div>
  );
}
