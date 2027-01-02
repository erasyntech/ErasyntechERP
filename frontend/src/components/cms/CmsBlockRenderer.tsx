import React from "react";
import { ArrowRight, Database, Layers, ShieldCheck } from "lucide-react";

function str(v: unknown): string {
  return typeof v === "string" ? v : "";
}

function safeUrl(v: unknown): string | null {
  const s = str(v).trim();
  if (!s) return null;
  if (s.startsWith("/") || s.startsWith("https://") || s.startsWith("http://")) return s;
  return null;
}

const PANEL_ICONS = [Database, Layers, ShieldCheck];

function HighlightedTitle({ title }: { title: string }) {
  const cut = title.lastIndexOf(", ");
  if (cut < 0) return <>{title}</>;
  return (
    <>
      {title.slice(0, cut + 1) + " "}
      <span className="bg-gradient-to-r from-[#0033CC] to-[#5A00D6] bg-clip-text text-transparent dark:from-[#00D4FF] dark:to-[#5A00D6]">
        {title.slice(cut + 2)}
      </span>
    </>
  );
}

function HeroSection({
  blk,
  panelTitle,
  panelItems,
}: {
  blk: Record<string, unknown>;
  panelTitle?: string | null;
  panelItems?: Array<Record<string, unknown>> | null;
}) {
  const title = str(blk.title) || str(blk.heading) || str(blk.text);
  const subtitle = str(blk.subtitle);
  const ctaHref = safeUrl(blk.cta_url) || safeUrl(blk.cta_href);
  const ctaLabel = str(blk.cta_label);
  const secondaryHref = safeUrl(blk.secondary_cta_url);
  const secondaryLabel = str(blk.secondary_cta_label);
  const eyebrow = str(blk.eyebrow) || str(blk.badge);
  const img = safeUrl(blk.image_url);
  const hasPanel = Boolean(panelItems && panelItems.length);
  const textCol = hasPanel || img ? "lg:col-span-7" : "lg:col-span-12";
  return (
    <section className="mx-auto grid w-full max-w-7xl gap-10 px-4 sm:px-6 lg:grid-cols-12 lg:items-center lg:px-8">
      <div className={`space-y-6 ${textCol}`}>
        {eyebrow ? (
          <span className="inline-flex items-center gap-2 rounded-full border border-[#0033CC]/30 bg-[#EEF2FF] px-3 py-1 text-xs font-medium text-[#001A99] dark:border-[#0033CC]/60 dark:bg-[#080D24] dark:text-[#00D4FF]">
            {eyebrow}
          </span>
        ) : null}
        {title ? (
          <h2 className="text-4xl font-bold tracking-tight text-slate-900 sm:text-5xl dark:text-white">
            <HighlightedTitle title={title} />
          </h2>
        ) : null}
        {subtitle ? (
          <p className="max-w-2xl text-base leading-relaxed text-slate-600 dark:text-slate-300">{subtitle}</p>
        ) : null}
        {ctaHref && ctaLabel ? (
          <div className="flex flex-wrap items-center gap-3">
            <a
              href={ctaHref}
              className="inline-flex items-center gap-2 rounded-lg bg-gradient-to-r from-[#0033CC] to-[#5A00D6] px-5 py-2.5 text-sm font-medium text-white shadow-sm transition hover:from-[#001A99] hover:to-[#5A00D6] focus-visible:ring-2 focus-visible:ring-[#00D4FF] focus-visible:ring-offset-2"
            >
              {ctaLabel}
              <ArrowRight className="h-4 w-4" aria-hidden="true" />
            </a>
            {secondaryHref && secondaryLabel ? (
              <a
                href={secondaryHref}
                className="inline-flex items-center rounded-lg border border-slate-300 bg-white px-5 py-2.5 text-sm font-medium text-slate-700 transition hover:bg-slate-50 dark:border-slate-700 dark:bg-transparent dark:text-slate-200 dark:hover:bg-slate-800"
              >
                {secondaryLabel}
              </a>
            ) : null}
          </div>
        ) : null}
      </div>
      {hasPanel ? (
        <div className="lg:col-span-5">
          <div className="rounded-2xl border border-slate-200 bg-slate-900 p-6 text-slate-100 shadow-sm dark:border-slate-800">
            {panelTitle ? (
              <h3 className="mb-4 text-base font-semibold text-white">{panelTitle}</h3>
            ) : null}
            <div className="space-y-4 text-xs">
              {panelItems!.map((it, i) => {
                const Icon = PANEL_ICONS[i % PANEL_ICONS.length] ?? Database;
                return (
                  <div key={i} className="flex items-start gap-3 rounded-lg border border-slate-800 bg-slate-950/60 p-3">
                    {str(it.icon) ? (
                      <span className="mt-0.5 text-base" aria-hidden>{str(it.icon)}</span>
                    ) : (
                      <Icon className="mt-0.5 h-4 w-4 shrink-0 text-[#00D4FF]" aria-hidden="true" />
                    )}
                    <div>
                      {str(it.title) ? <p className="font-semibold text-white">{str(it.title)}</p> : null}
                      {str(it.text) ? <p className="mt-0.5 leading-relaxed text-slate-300">{str(it.text)}</p> : null}
                    </div>
                  </div>
                );
              })}
            </div>
          </div>
        </div>
      ) : img ? (
        <div className="lg:col-span-5">
          {/* eslint-disable-next-line @next/next/no-img-element */}
          <img src={img} alt="" className="max-h-96 w-auto rounded-lg object-contain" />
        </div>
      ) : null}
    </section>
  );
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
          className="inline-flex items-center rounded-md px-4 py-2 text-sm font-medium text-white"
          style={{ background: "var(--cms-primary, #0f172a)" }}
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

  if (type === "richtext") {
    const paras = text.split(/\n\s*\n/).filter((t) => t.trim());
    return paras.length ? (
      <div key={idx} className="space-y-3">
        {paras.map((t, i) => (
          <p key={i}>{t}</p>
        ))}
      </div>
    ) : null;
  }

  if (type === "hero") {
    return <HeroSection key={idx} blk={blk} />;
  }

  if (type === "features" || type === "cards") {
    const items = Array.isArray(blk.items) ? (blk.items as Array<Record<string, unknown>>) : [];
    if (!items.length) return null;
    return (
      <div key={idx} className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {items.map((it, i) => (
          <div key={i} className="rounded-xl border border-slate-200 p-4 dark:border-slate-700">
            {str(it.icon) ? <p className="text-lg" aria-hidden>{str(it.icon)}</p> : null}
            <h3 className="font-semibold text-slate-900 dark:text-white">{str(it.title)}</h3>
            <p className="mt-1 text-sm text-slate-600 dark:text-slate-300">{str(it.text)}</p>
          </div>
        ))}
      </div>
    );
  }

  if (type === "statistics") {
    const items = Array.isArray(blk.items) ? (blk.items as Array<Record<string, unknown>>) : [];
    if (!items.length) return null;
    return (
      <div key={idx} className="grid gap-4 grid-cols-2 lg:grid-cols-4">
        {items.map((it, i) => (
          <div key={i} className="rounded-xl bg-slate-50 p-4 text-center dark:bg-slate-900">
            <p className="text-2xl font-bold text-slate-900 dark:text-white">{str(it.value)}</p>
            <p className="text-xs uppercase tracking-wide text-slate-500">{str(it.label)}</p>
          </div>
        ))}
      </div>
    );
  }

  if (type === "testimonials") {
    const items = Array.isArray(blk.items) ? (blk.items as Array<Record<string, unknown>>) : [];
    if (!items.length) return null;
    return (
      <div key={idx} className="grid gap-4 sm:grid-cols-2">
        {items.map((it, i) => (
          <figure key={i} className="rounded-xl border border-slate-200 p-4 dark:border-slate-700">
            <blockquote className="italic text-slate-700 dark:text-slate-200">“{str(it.quote)}”</blockquote>
            {str(it.author) ? <figcaption className="mt-2 text-sm font-medium text-slate-500">{str(it.author)}</figcaption> : null}
          </figure>
        ))}
      </div>
    );
  }

  if (type === "faq") {
    const items = Array.isArray(blk.items) ? (blk.items as Array<Record<string, unknown>>) : [];
    if (!items.length) return null;
    return (
      <div key={idx} className="space-y-2">
        {items.map((it, i) => (
          <details key={i} className="rounded-lg border border-slate-200 p-3 dark:border-slate-700">
            <summary className="cursor-pointer font-medium text-slate-900 dark:text-white">{str(it.question)}</summary>
            <p className="mt-2 text-sm text-slate-600 dark:text-slate-300">{str(it.answer)}</p>
          </details>
        ))}
      </div>
    );
  }

  if (type === "announcement") {
    const href = safeUrl(blk.link_url);
    return text ? (
      <div key={idx} className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-amber-300 bg-amber-50 px-4 py-3 text-sm text-amber-950 dark:border-amber-700 dark:bg-amber-950/40 dark:text-amber-100">
        <span>{text}</span>
        {href && str(blk.link_label) ? (
          <a href={href} className="font-medium underline underline-offset-2">{str(blk.link_label)}</a>
        ) : null}
      </div>
    ) : null;
  }

  if (type === "pricing") {
    const tiers = Array.isArray(blk.tiers) ? (blk.tiers as Array<Record<string, unknown>>) : [];
    if (!tiers.length) return null;
    return (
      <div key={idx} className="grid gap-4 sm:grid-cols-3">
        {tiers.map((t, i) => (
          <div
            key={i}
            className={`rounded-xl border p-5 dark:border-slate-700 ${t.featured === true ? "border-2 shadow-md" : "border-slate-200"}`}
            style={t.featured === true ? { borderColor: "var(--cms-primary, #0f172a)" } : undefined}
          >
            <h3 className="font-semibold text-slate-900 dark:text-white">{str(t.name)}</h3>
            <p className="mt-1 text-2xl font-bold">{str(t.price)}</p>
            <ul className="mt-3 list-disc space-y-1 pl-5 text-sm text-slate-600 dark:text-slate-300">
              {(Array.isArray(t.features) ? (t.features as unknown[]) : [])
                .filter((f): f is string => typeof f === "string")
                .map((f, j) => (<li key={j}>{f}</li>))}
            </ul>
            {safeUrl(t.cta_url) && str(t.cta_label) ? (
              <a href={safeUrl(t.cta_url) as string} className="mt-4 inline-flex items-center rounded-md px-4 py-2 text-sm font-medium text-white" style={{ background: "var(--cms-primary, #0f172a)" }}>
                {str(t.cta_label)}
              </a>
            ) : null}
          </div>
        ))}
      </div>
    );
  }

  // Button blocks should also honour the CMS primary brand colour when set.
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
  const out: React.ReactNode[] = [];
  for (let i = 0; i < blocks.length; i++) {
    const blk = blocks[i];
    // Split-hero pairing (reference design): a hero block immediately
    // followed by a features/cards block — optionally with an
    // intervening heading that titles the panel — renders as the
    // two-column hero with the features as the dark navy side panel.
    // All copy still comes verbatim from the CMS blocks.
    if (blk && str(blk.type).toLowerCase() === "hero") {
      const next = blocks[i + 1];
      const nextType = next ? str(next.type).toLowerCase() : "";
      const afterNext = blocks[i + 2];
      const afterType = afterNext ? str(afterNext.type).toLowerCase() : "";
      if (next && (nextType === "features" || nextType === "cards")) {
        const items = Array.isArray(next.items) ? (next.items as Array<Record<string, unknown>>) : [];
        if (items.length) {
          out.push(<HeroSection key={i} blk={blk} panelItems={items} />);
          i += 1;
          continue;
        }
      } else if (next && afterNext && nextType === "heading" && (afterType === "features" || afterType === "cards")) {
        const items = Array.isArray(afterNext.items) ? (afterNext.items as Array<Record<string, unknown>>) : [];
        if (items.length) {
          out.push(
            <HeroSection key={i} blk={blk} panelTitle={str(next.heading) || undefined} panelItems={items} />,
          );
          i += 2;
          continue;
        }
      }
    }
    if (blk) out.push(<React.Fragment key={i}>{renderCmsBlock(blk, i)}</React.Fragment>);
  }
  return <div className="space-y-10 text-slate-700 dark:text-slate-200">{out}</div>;
}
