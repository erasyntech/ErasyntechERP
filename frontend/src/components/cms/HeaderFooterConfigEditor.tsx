"use client";

import React, { useMemo } from "react";
import { Button } from "@/components/ui/Button";

export type FooterLinkItem = { label_en: string; label_bn: string; url: string; visible: boolean };
export type FooterColumnItem = { heading_en: string; heading_bn: string; links: FooterLinkItem[] };
export type FooterConfigState = {
  layout: "4col" | "3col";
  columns: FooterColumnItem[];
  social_links: FooterLinkItem[];
  contact: { email: string; phone: string; address_en: string; address_bn: string };
};
export type HeaderConfigState = {
  layout: "default" | "centered";
  logo_position: "left" | "center";
  logo_size: "sm" | "md" | "lg";
  sticky: boolean;
  show_sign_in: boolean;
  show_get_started: boolean;
  show_locale_switcher: boolean;
  show_theme_toggle: boolean;
  mobile_nav_enabled: boolean;
};

export const DEFAULT_HEADER_CONFIG: HeaderConfigState = {
  layout: "default",
  logo_position: "left",
  logo_size: "md",
  sticky: true,
  show_sign_in: true,
  show_get_started: true,
  show_locale_switcher: true,
  show_theme_toggle: true,
  mobile_nav_enabled: true,
};


export const DEFAULT_FOOTER_CONFIG: FooterConfigState = {
  layout: "4col",
  columns: [],
  social_links: [],
  contact: { email: "", phone: "", address_en: "", address_bn: "" },
};

export function parseHeaderConfig(raw: string | undefined): HeaderConfigState {
  if (!raw) return { ...DEFAULT_HEADER_CONFIG };
  try {
    const p = JSON.parse(raw) as Record<string, unknown>;
    return {
      layout: p.layout === "centered" ? "centered" : "default",
      logo_position: p.logo_position === "center" ? "center" : "left",
      logo_size: p.logo_size === "sm" || p.logo_size === "lg" ? p.logo_size : "md",
      sticky: p.sticky !== false,
      show_sign_in: p.show_sign_in !== false,
      show_get_started: p.show_get_started !== false,
      show_locale_switcher: p.show_locale_switcher !== false,
      show_theme_toggle: p.show_theme_toggle !== false,
      mobile_nav_enabled: p.mobile_nav_enabled !== false,
    };
  } catch {
    return { ...DEFAULT_HEADER_CONFIG };
  }
}

export function parseFooterConfig(raw: string | undefined): FooterConfigState {
  if (!raw) return { ...DEFAULT_FOOTER_CONFIG, contact: { ...DEFAULT_FOOTER_CONFIG.contact } };
  try {
    const p = JSON.parse(raw) as Record<string, unknown>;
    const cols = Array.isArray(p.columns) ? (p.columns as Array<Record<string, unknown>>) : [];
    const social = Array.isArray(p.social_links) ? (p.social_links as Array<Record<string, unknown>>) : [];
    const c = (p.contact ?? {}) as Record<string, unknown>;
    const mapLink = (l: Record<string, unknown>): FooterLinkItem => ({
      label_en: String(l.label_en ?? ""),
      label_bn: String(l.label_bn ?? ""),
      url: String(l.url ?? ""),
      visible: l.visible !== false,
    });
    return {
      layout: p.layout === "3col" ? "3col" : "4col",
      columns: cols.map((col) => ({
        heading_en: String(col.heading_en ?? ""),
        heading_bn: String(col.heading_bn ?? ""),
        links: Array.isArray(col.links) ? (col.links as Array<Record<string, unknown>>).map(mapLink) : [],
      })),
      social_links: social.map(mapLink),
      contact: {
        email: String(c.email ?? ""),
        phone: String(c.phone ?? ""),
        address_en: String(c.address_en ?? ""),
        address_bn: String(c.address_bn ?? ""),
      },
    };
  } catch {
    return { ...DEFAULT_FOOTER_CONFIG, contact: { ...DEFAULT_FOOTER_CONFIG.contact } };
  }
}

function reorder<T>(arr: T[], from: number, dir: -1 | 1): T[] {
  const to = from + dir;
  if (to < 0 || to >= arr.length) return arr;
  const next = [...arr];
  const a = next[from];
  const b = next[to];
  if (a === undefined || b === undefined) return arr;
  next[from] = b;
  next[to] = a;
  return next;
}

const inputCls =
  "w-full rounded-lg border border-slate-300 px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-900";
const checkCls = "h-4 w-4 rounded border-slate-300";

export function HeaderConfigEditor({
  value,
  onChange,
}: {
  value: string | undefined;
  onChange: (nextJson: string) => void;
}) {
  const state = useMemo(() => parseHeaderConfig(value), [value]);
  const update = (patch: Partial<HeaderConfigState>) => onChange(JSON.stringify({ ...state, ...patch }));

  return (
    <div className="space-y-4 rounded-lg border border-slate-200 p-4 dark:border-slate-700">
      <h3 className="text-sm font-semibold">Header configuration</h3>
      <div className="grid gap-3 sm:grid-cols-3">
        <label className="space-y-1 text-xs font-medium">
          Header layout
          <select
            aria-label="Header layout"
            className={inputCls}
            value={state.layout}
            onChange={(e) => update({ layout: e.target.value === "centered" ? "centered" : "default" })}
          >
            <option value="default">Default (left logo)</option>
            <option value="centered">Centered</option>
          </select>
        </label>
        <label className="space-y-1 text-xs font-medium">
          Logo position
          <select
            aria-label="Logo position"
            className={inputCls}
            value={state.logo_position}
            onChange={(e) => update({ logo_position: e.target.value === "center" ? "center" : "left" })}
          >
            <option value="left">Left</option>
            <option value="center">Center</option>
          </select>
        </label>
        <label className="space-y-1 text-xs font-medium">
          Logo size
          <select
            aria-label="Logo size"
            className={inputCls}
            value={state.logo_size}
            onChange={(e) => update({ logo_size: (e.target.value as "sm" | "md" | "lg") ?? "md" })}
          >
            <option value="sm">Small</option>
            <option value="md">Medium</option>
            <option value="lg">Large</option>
          </select>
        </label>
      </div>
      <div className="grid gap-2 sm:grid-cols-3">
        {(
          [
            ["sticky", "Sticky header"],
            ["show_sign_in", "Show Sign in button"],
            ["show_get_started", "Show Get started button"],
            ["show_locale_switcher", "Show language switcher"],
            ["show_theme_toggle", "Show theme toggle"],
            ["mobile_nav_enabled", "Enable mobile navigation"],
          ] as const
        ).map(([key, label]) => (
          <label key={key} className="flex items-center gap-2 text-xs font-medium">
            <input
              type="checkbox"
              className={checkCls}
              checked={Boolean(state[key])}
              onChange={(e) => update({ [key]: e.target.checked } as Partial<HeaderConfigState>)}
            />
            {label}
          </label>
        ))}
      </div>
      <p className="text-[11px] text-slate-500">
        Navigation links are managed in the Navigation module (public_header / public_footer). Header CTAs use the
        labels and link configured above.
      </p>
    </div>
  );
}

export function FooterConfigEditor({
  value,
  onChange,
}: {
  value: string | undefined;
  onChange: (nextJson: string) => void;
}) {
  const state = useMemo(() => parseFooterConfig(value), [value]);
  const emit = (next: FooterConfigState) => onChange(JSON.stringify(next));

  const setColumns = (columns: FooterColumnItem[]) => emit({ ...state, columns });
  const setSocial = (social_links: FooterLinkItem[]) => emit({ ...state, social_links });
  const setContact = (patch: Partial<FooterConfigState["contact"]>) =>
    emit({ ...state, contact: { ...state.contact, ...patch } });

  return (
    <div className="space-y-4 rounded-lg border border-slate-200 p-4 dark:border-slate-700">
      <h3 className="text-sm font-semibold">Footer configuration</h3>
      <div className="grid gap-3 sm:grid-cols-2">
        <label className="space-y-1 text-xs font-medium">
          Footer layout
          <select
            aria-label="Footer layout"
            className={inputCls}
            value={state.layout}
            onChange={(e) => emit({ ...state, layout: e.target.value === "3col" ? "3col" : "4col" })}
          >
            <option value="4col">4 columns (with brand)</option>
            <option value="3col">3 columns (with brand)</option>
          </select>
        </label>
      </div>

      <div className="space-y-3">
        <div className="flex items-center justify-between">
          <h4 className="text-xs font-semibold uppercase tracking-wider text-slate-600 dark:text-slate-300">
            Footer columns
          </h4>
          <Button
            size="sm"
            variant="outline"
            onClick={() =>
              setColumns([
                ...state.columns,
                { heading_en: "Column", heading_bn: "কলাম", links: [{ label_en: "", label_bn: "", url: "", visible: true }] },
              ])
            }
          >
            + Add column
          </Button>
        </div>
        {state.columns.length === 0 ? (
          <p className="text-xs text-slate-500">No structured columns yet; the default footer link groups are used as a safe fallback.</p>
        ) : null}
        {state.columns.map((col, ci) => (
          <div key={ci} className="space-y-2 rounded-lg border border-slate-200 p-3 dark:border-slate-700">
            <div className="flex flex-wrap items-end gap-2">
              <label className="flex-1 space-y-1 text-[11px] font-medium">
                Column heading (EN)
                <input
                  className={inputCls}
                  value={col.heading_en}
                  onChange={(e) =>
                    setColumns(state.columns.map((c, i) => (i === ci ? { ...c, heading_en: e.target.value } : c)))
                  }
                />
              </label>
              <label className="flex-1 space-y-1 text-[11px] font-medium">
                Column heading (BN)
                <input
                  className={inputCls}
                  value={col.heading_bn}
                  onChange={(e) =>
                    setColumns(state.columns.map((c, i) => (i === ci ? { ...c, heading_bn: e.target.value } : c)))
                  }
                />
              </label>
              <div className="flex gap-1">
                <Button size="sm" variant="outline" onClick={() => setColumns(reorder(state.columns, ci, -1))} disabled={ci === 0}>
                  ↑
                </Button>
                <Button size="sm" variant="outline" onClick={() => setColumns(reorder(state.columns, ci, 1))} disabled={ci === state.columns.length - 1}>
                  ↓
                </Button>
                <Button size="sm" variant="outline" onClick={() => setColumns(state.columns.filter((_, i) => i !== ci))}>
                  Remove
                </Button>
              </div>
            </div>
            <div className="space-y-2 pl-1">
              {col.links.map((l, li) => (
                <div key={li} className="grid grid-cols-1 gap-2 sm:grid-cols-[1fr_1fr_1fr_auto_auto] sm:items-center">
                  <input
                    aria-label="Link label EN"
                    placeholder="Label (EN)"
                    className={inputCls}
                    value={l.label_en}
                    onChange={(e) =>
                      setColumns(
                        state.columns.map((c, i) =>
                          i === ci
                            ? { ...c, links: c.links.map((x, j) => (j === li ? { ...x, label_en: e.target.value } : x)) }
                            : c
                        )
                      )
                    }
                  />
                  <input
                    aria-label="Link label BN"
                    placeholder="Label (BN)"
                    className={inputCls}
                    value={l.label_bn}
                    onChange={(e) =>
                      setColumns(
                        state.columns.map((c, i) =>
                          i === ci
                            ? { ...c, links: c.links.map((x, j) => (j === li ? { ...x, label_bn: e.target.value } : x)) }
                            : c
                        )
                      )
                    }
                  />
                  <input
                    aria-label="Link URL"
                    placeholder="/path"
                    className={inputCls}
                    value={l.url}
                    onChange={(e) =>
                      setColumns(
                        state.columns.map((c, i) =>
                          i === ci
                            ? { ...c, links: c.links.map((x, j) => (j === li ? { ...x, url: e.target.value } : x)) }
                            : c
                        )
                      )
                    }
                  />
                  <label className="flex items-center gap-1 text-[11px]">
                    <input
                      type="checkbox"
                      className={checkCls}
                      checked={l.visible}
                      onChange={(e) =>
                        setColumns(
                          state.columns.map((c, i) =>
                            i === ci
                              ? { ...c, links: c.links.map((x, j) => (j === li ? { ...x, visible: e.target.checked } : x)) }
                              : c
                          )
                        )
                      }
                    />
                    Visible
                  </label>
                  <div className="flex gap-1">
                    <Button
                      size="sm"
                      variant="outline"
                      onClick={() =>
                        setColumns(
                          state.columns.map((c, i) => (i === ci ? { ...c, links: reorder(c.links, li, -1) } : c))
                        )
                      }
                      disabled={li === 0}
                    >
                      ↑
                    </Button>
                    <Button
                      size="sm"
                      variant="outline"
                      onClick={() =>
                        setColumns(
                          state.columns.map((c, i) => (i === ci ? { ...c, links: reorder(c.links, li, 1) } : c))
                        )
                      }
                      disabled={li === col.links.length - 1}
                    >
                      ↓
                    </Button>
                    <Button
                      size="sm"
                      variant="outline"
                      onClick={() =>
                        setColumns(
                          state.columns.map((c, i) => (i === ci ? { ...c, links: c.links.filter((_, j) => j !== li) } : c))
                        )
                      }
                    >
                      ×
                    </Button>
                  </div>
                </div>
              ))}
              <Button
                size="sm"
                variant="outline"
                onClick={() =>
                  setColumns(
                    state.columns.map((c, i) =>
                      i === ci ? { ...c, links: [...c.links, { label_en: "", label_bn: "", url: "", visible: true }] } : c
                    )
                  )
                }
              >
                + Add link
              </Button>
            </div>
          </div>
        ))}
      </div>

      <div className="space-y-2">
        <div className="flex items-center justify-between">
          <h4 className="text-xs font-semibold uppercase tracking-wider text-slate-600 dark:text-slate-300">
            Social links
          </h4>
          <Button
            size="sm"
            variant="outline"
            onClick={() => setSocial([...state.social_links, { label_en: "", label_bn: "", url: "", visible: true }])}
          >
            + Add social link
          </Button>
        </div>
        {state.social_links.map((l, si) => (
          <div key={si} className="grid grid-cols-1 gap-2 sm:grid-cols-[1fr_1fr_1fr_auto]">
            <input
              aria-label="Social label EN"
              placeholder="Label (EN)"
              className={inputCls}
              value={l.label_en}
              onChange={(e) => setSocial(state.social_links.map((x, i) => (i === si ? { ...x, label_en: e.target.value } : x)))}
            />
            <input
              aria-label="Social label BN"
              placeholder="Label (BN)"
              className={inputCls}
              value={l.label_bn}
              onChange={(e) => setSocial(state.social_links.map((x, i) => (i === si ? { ...x, label_bn: e.target.value } : x)))}
            />
            <input
              aria-label="Social URL"
              placeholder="https://..."
              className={inputCls}
              value={l.url}
              onChange={(e) => setSocial(state.social_links.map((x, i) => (i === si ? { ...x, url: e.target.value } : x)))}
            />
            <Button size="sm" variant="outline" onClick={() => setSocial(state.social_links.filter((_, i) => i !== si))}>
              Remove
            </Button>
          </div>
        ))}
      </div>

      <div className="grid gap-3 sm:grid-cols-2">
        <label className="space-y-1 text-xs font-medium">
          Contact email
          <input className={inputCls} value={state.contact.email} onChange={(e) => setContact({ email: e.target.value })} />
        </label>
        <label className="space-y-1 text-xs font-medium">
          Contact phone
          <input className={inputCls} value={state.contact.phone} onChange={(e) => setContact({ phone: e.target.value })} />
        </label>
        <label className="space-y-1 text-xs font-medium">
          Address (EN)
          <input className={inputCls} value={state.contact.address_en} onChange={(e) => setContact({ address_en: e.target.value })} />
        </label>
        <label className="space-y-1 text-xs font-medium">
          Address (BN)
          <input className={inputCls} value={state.contact.address_bn} onChange={(e) => setContact({ address_bn: e.target.value })} />
        </label>
      </div>
    </div>
  );
}
