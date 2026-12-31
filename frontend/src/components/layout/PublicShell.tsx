"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { Menu, X } from "lucide-react";
import { useAuth } from "@/components/auth/AuthContext";
import { LocaleSwitcher } from "@/components/i18n/LocaleSwitcher";
import { ThemeToggle } from "@/components/theme/ThemeToggle";
import { Button } from "@/components/ui/Button";
import { useLocale } from "@/components/i18n/LocaleProvider";
import { cn } from "@/lib/utils";

const PUBLIC_NAV = [
  { href: "/", label: { "en-US": "Overview", "bn-BD": "ওভারভিউ" } },
  { href: "/products", label: { "en-US": "Products", "bn-BD": "পণ্যসমূহ" } },
  { href: "/marketplace", label: { "en-US": "Marketplace", "bn-BD": "মার্কেটপ্লেস" } },
  { href: "/pricing", label: { "en-US": "Pricing", "bn-BD": "মূল্যতালিকা" } },
  { href: "/about", label: { "en-US": "About", "bn-BD": "আমাদের সম্পর্কে" } },
  { href: "/contact", label: { "en-US": "Contact", "bn-BD": "যোগাযোগ" } },
  { href: "/portal", label: { "en-US": "Customer Portal", "bn-BD": "কাস্টমার পোর্টাল" } },
  { href: "/erp", label: { "en-US": "ERP Workspace", "bn-BD": "ইআরপি ওয়ার্কস্পেস" } },
] as const;

const HEADER_ACTIONS = {
  "en-US": {
    signIn: "Sign In",
    account: "Account",
    getStarted: "Get Started",
  },
  "bn-BD": {
    signIn: "সাইন ইন",
    account: "অ্যাকাউন্ট",
    getStarted: "শুরু করুন",
  },
} as const;

const FOOTER_COPY = {
  "en-US": {
    tagline:
      "Modular cloud ERP for growing businesses, institutions, and multi-branch enterprises.",
    platformHeading: "Platform",
    marketplace: "ERP Service Marketplace",
    pricing: "Plans & Pricing",
    onboarding: "Hybrid Onboarding",
    workspacesHeading: "Workspaces",
    erpWorkspace: "Unified ERP Workspace",
    portal: "Customer Portal",
    contact: "Contact Us",
    accountHeading: "Account",
    signIn: "Sign In",
    createAccount: "Create Account",
    resetPassword: "Reset Password",
    privacy: "Privacy Policy",
    terms: "Terms of Service",
    copyright: "© 2026 Erasyntech. All rights reserved.",
    disclaimer:
      "Note: Contact Sales for final commercial pricing, tailored packaging, and implementation details.",
  },
  "bn-BD": {
    tagline:
      "ক্রমবর্ধমান ব্যবসা, শিক্ষা প্রতিষ্ঠান এবং বহু-শাখা এন্টারপ্রাইজের জন্য মডুলার ক্লাউড ইআরপি।",
    platformHeading: "প্ল্যাটফর্ম",
    marketplace: "ইআরপি সার্ভিস মার্কেটপ্লেস",
    pricing: "প্ল্যান ও মূল্যতালিকা",
    onboarding: "হাইব্রিড অনবোর্ডিং",
    workspacesHeading: "ওয়ার্কস্পেস",
    erpWorkspace: "একীভূত ইআরপি ওয়ার্কস্পেস",
    portal: "কাস্টমার পোর্টাল",
    contact: "যোগাযোগ করুন",
    accountHeading: "অ্যাকাউন্ট",
    signIn: "সাইন ইন",
    createAccount: "অ্যাকাউন্ট তৈরি করুন",
    resetPassword: "পাসওয়ার্ড রিসেট",
    privacy: "গোপনীয়তা নীতি",
    terms: "সেবার শর্তাবলি",
    copyright: "© ২০২৬ ইরাসিনটেক। সর্বস্বত্ব সংরক্ষিত।",
    disclaimer:
      "দ্রষ্টব্য: চূড়ান্ত বাণিজ্যিক মূল্য, কাস্টম প্যাকেজ এবং বাস্তবায়নের জন্য বিক্রয় দলের সাথে যোগাযোগ করুন।",
  },
} as const;

type CmsNavItem = { href: string; label: { "en-US": string; "bn-BD": string } };

function mapCmsNav(raw: unknown): CmsNavItem[] {
  if (!Array.isArray(raw)) return [];
  const out: CmsNavItem[] = [];
  for (const it of raw as Array<Record<string, unknown>>) {
    const url = typeof it.url === "string" ? it.url : "";
    const labelEn = typeof it.label_en === "string" && it.label_en ? it.label_en : typeof it.label === "string" ? it.label : "";
    const labelBn = typeof it.label_bn === "string" && it.label_bn ? it.label_bn : labelEn;
    const visible = it.visible !== false;
    if (url && labelEn && visible) out.push({ href: url, label: { "en-US": labelEn, "bn-BD": labelBn } });
  }
  return out;
}

type FooterLink = { label_en: string; label_bn: string; url: string; visible?: boolean };
type FooterColumn = { heading_en: string; heading_bn: string; links: FooterLink[] };
type FooterConfig = {
  columns?: FooterColumn[];
  social_links?: FooterLink[];
  contact?: { email?: string; phone?: string; address_en?: string; address_bn?: string };
  layout?: string;
  show_default_links?: boolean;
};
type HeaderConfig = {
  layout?: "default" | "centered";
  logo_position?: "left" | "center";
  logo_size?: "sm" | "md" | "lg";
  sticky?: boolean;
  show_sign_in?: boolean;
  show_get_started?: boolean;
  show_locale_switcher?: boolean;
  show_theme_toggle?: boolean;
  mobile_nav_enabled?: boolean;
};

function parseJsonSetting<T>(raw: string | undefined): T | null {
  if (!raw) return null;
  try {
    return JSON.parse(raw) as T;
  } catch {
    return null;
  }
}

export function PublicShell({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const { status } = useAuth();
  const { locale } = useLocale();
  const [mobileOpen, setMobileOpen] = useState(false);
  const [cmsNav, setCmsNav] = useState<CmsNavItem[] | null>(null);
  const [cmsFooterNav, setCmsFooterNav] = useState<CmsNavItem[]>([]);
  const [theme, setTheme] = useState<Record<string, string> | null>(null);
  const [logoUrl, setLogoUrl] = useState<string | null>(null);
  const actions = {
    ...HEADER_ACTIONS[locale],
    signIn: theme?.sign_in_label || HEADER_ACTIONS[locale].signIn,
    getStarted: theme?.get_started_label || HEADER_ACTIONS[locale].getStarted,
  };
  const f = {
    ...FOOTER_COPY[locale],
    platformHeading: theme?.footer_platform_heading || FOOTER_COPY[locale].platformHeading,
    workspacesHeading: theme?.footer_workspaces_heading || FOOTER_COPY[locale].workspacesHeading,
    accountHeading: theme?.footer_account_heading || FOOTER_COPY[locale].accountHeading,
    copyright: theme?.copyright_text || FOOTER_COPY[locale].copyright,
  };
  const headerConfig = parseJsonSetting<HeaderConfig>(theme?.header_config_json);
  const footerConfig = parseJsonSetting<FooterConfig>(theme?.footer_config_json);
  const logoSizeClass = headerConfig?.logo_size === "sm" ? "h-7 w-7" : headerConfig?.logo_size === "lg" ? "h-10 w-10" : "h-8 w-8";
  const stickyHeader = headerConfig?.sticky !== false;

  useEffect(() => {
    let cancelled = false;
    (async () => {
      try {
        const [hRes, fRes, tRes] = await Promise.allSettled([
          fetch("/api/v1/public/cms/navigation?location=public_header"),
          fetch("/api/v1/public/cms/navigation?location=public_footer"),
          fetch("/api/v1/public/cms/pages/__site_theme__?locale=en-US"),
        ]);
        if (cancelled) return;
        if (hRes.status === "fulfilled" && hRes.value.ok) {
          const data = (await hRes.value.json()) as { items?: unknown };
          const mapped = mapCmsNav(data.items);
          if (mapped.length) setCmsNav(mapped);
        }
        if (fRes.status === "fulfilled" && fRes.value.ok) {
          const data = (await fRes.value.json()) as { items?: unknown };
          setCmsFooterNav(mapCmsNav(data.items));
        }
        if (tRes.status === "fulfilled" && tRes.value.ok) {
          const data = (await tRes.value.json()) as { blocks?: Array<Record<string, unknown>> };
          const blk = (data.blocks ?? []).find((b) => b.type === "site_settings");
          const s = (blk?.settings ?? {}) as Record<string, unknown>;
          const settings: Record<string, string> = {};
          for (const k of ["site_name", "tagline", "primary_color", "accent_color", "logo_asset_id", "favicon_asset_id", "font_family", "footer_text", "sign_in_label", "get_started_label", "get_started_href", "footer_platform_heading", "footer_workspaces_heading", "footer_account_heading", "copyright_text", "header_config_json", "footer_config_json"]) {
            if (typeof s[k] === "string" && s[k]) settings[k] = s[k] as string;
          }
          if (Object.keys(settings).length) setTheme(settings);
          if (settings.logo_asset_id) {
            try {
              const mRes = await fetch(`/api/v1/public/cms/media/${encodeURIComponent(settings.logo_asset_id)}`);
              if (mRes.ok) {
                const mData = (await mRes.json()) as { cdn_url?: string | null };
                if (!cancelled && mData.cdn_url) setLogoUrl(mData.cdn_url);
              }
            } catch {
              /* logo is decorative; fallback to brand mark */
            }
          }
          if (!cancelled && settings.favicon_asset_id) {
            try {
              const fRes = await fetch(`/api/v1/public/cms/media/${encodeURIComponent(settings.favicon_asset_id)}`);
              if (fRes.ok) {
                const fData = (await fRes.json()) as { cdn_url?: string | null };
                if (!cancelled && fData.cdn_url) {
                  let link = document.querySelector<HTMLLinkElement>('link[rel="icon"]');
                  if (!link) {
                    link = document.createElement("link");
                    link.rel = "icon";
                    document.head.appendChild(link);
                  }
                  link.href = fData.cdn_url;
                }
              }
            } catch {
              /* favicon is decorative; default remains */
            }
          }
        }
      } catch {
        /* CMS chrome unavailable (e.g. static export) — built-in navigation remains */
      }
    })();
    return () => {
      cancelled = true;
    };
  }, []);

  const headerNav: readonly CmsNavItem[] = cmsNav ?? PUBLIC_NAV;
  const brandName = theme?.site_name || "Erasyntech ERP";
  const brandTagline = theme?.tagline || "Enterprise SaaS";
  const brandStyle = theme?.primary_color
    ? { background: `linear-gradient(90deg, ${theme.primary_color}, ${theme.accent_color || theme.primary_color})` }
    : undefined;

  return (
    <div
      className="flex min-h-screen flex-col bg-white text-slate-900 dark:bg-[#080D24] dark:text-slate-100"
      style={
        {
          fontFamily: theme?.font_family || undefined,
          "--cms-primary": theme?.primary_color || undefined,
          "--cms-accent": theme?.accent_color || undefined,
        } as React.CSSProperties
      }
    >
      <header className={cn("z-40 border-b border-slate-200/90 bg-white/95 backdrop-blur-xs dark:border-slate-800 dark:bg-[#080D24]/95", stickyHeader ? "sticky top-0" : "relative")}>
        <div className="mx-auto flex h-16 max-w-7xl items-center justify-between gap-4 px-4 sm:px-6 lg:px-8">
          <div className="flex items-center gap-8">
            <Link
              href="/"
              className="flex items-center gap-2.5 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#0033CC]"
            >
              {logoUrl ? (
                // eslint-disable-next-line @next/next/no-img-element
                <img src={logoUrl} alt="" className={cn(logoSizeClass, "rounded-lg object-contain")} />
              ) : (
                <div
                  style={brandStyle}
                  className={cn("flex items-center justify-center rounded-lg bg-gradient-to-r from-[#5A00D6] via-[#0033CC] to-[#00D4FF] text-sm font-bold text-white shadow-sm", logoSizeClass)}
                >
                  E
                </div>
              )}
              <div className="leading-tight">
                <span className="block text-sm font-semibold tracking-tight text-[#001A99] dark:text-white">
                  {brandName}
                </span>
                <span className="block text-[10px] font-medium uppercase tracking-wider text-black dark:text-[#00D4FF]">
                  {brandTagline}
                </span>
              </div>
            </Link>

            <nav
              aria-label="Public navigation"
              className="hidden items-center gap-1 lg:flex"
            >
              {headerNav.map((item) => {
                const active =
                  item.href === "/"
                    ? pathname === "/"
                    : pathname.startsWith(item.href);
                return (
                  <Link
                    key={item.href}
                    href={item.href}
                    aria-current={active ? "page" : undefined}
                    className={cn(
                      "rounded-lg px-3 py-1.5 text-sm font-medium transition-colors",
                      active
                        ? "bg-[#EEF2FF] text-[#001A99] dark:bg-[#080D24] dark:text-[#00D4FF]"
                        : "text-slate-600 hover:bg-slate-100 hover:text-[#001A99] dark:text-slate-300 dark:hover:bg-slate-800 dark:hover:text-white"
                    )}
                  >
                    {item.label[locale]}
                  </Link>
                );
              })}
            </nav>
          </div>

          <div className="flex items-center gap-2">
            <div className="hidden sm:flex sm:items-center sm:gap-2">
              {headerConfig?.show_locale_switcher !== false && <LocaleSwitcher />}
              {headerConfig?.show_theme_toggle !== false && <ThemeToggle />}
            </div>

            <div className="hidden items-center gap-2 sm:flex">
              {headerConfig?.show_sign_in !== false && (
                <Link href="/login">
                  <Button variant="outline" size="sm">
                    {status === "authenticated" ? actions.account : actions.signIn}
                  </Button>
                </Link>
              )}
              {headerConfig?.show_get_started !== false && (
                <Link href={theme?.get_started_href || "/register"}>
                  <Button size="sm">{actions.getStarted}</Button>
                </Link>
              )}
            </div>

            {headerConfig?.mobile_nav_enabled !== false && (
              <button
                type="button"
                onClick={() => setMobileOpen((prev) => !prev)}
                aria-label={mobileOpen ? "Close menu" : "Open menu"}
                aria-expanded={mobileOpen}
                className="inline-flex h-9 w-9 items-center justify-center rounded-lg border border-slate-200 text-slate-700 hover:bg-slate-100 lg:hidden dark:border-slate-700 dark:text-slate-200 dark:hover:bg-slate-800"
              >
                {mobileOpen ? (
                  <X className="h-5 w-5" aria-hidden="true" />
                ) : (
                  <Menu className="h-5 w-5" aria-hidden="true" />
                )}
              </button>
            )}
          </div>
        </div>

        {mobileOpen && headerConfig?.mobile_nav_enabled !== false && (
          <div className="border-t border-slate-200 bg-white px-4 py-4 lg:hidden dark:border-slate-800 dark:bg-slate-950">
            <nav aria-label="Mobile public navigation" className="space-y-1">
              {headerNav.map((item) => {
                const active =
                  item.href === "/"
                    ? pathname === "/"
                    : pathname.startsWith(item.href);
                return (
                  <Link
                    key={item.href}
                    href={item.href}
                    onClick={() => setMobileOpen(false)}
                    className={cn(
                      "block rounded-lg px-3 py-2 text-sm font-medium",
                      active
                        ? "bg-teal-50 text-teal-700 dark:bg-teal-950/60 dark:text-teal-300"
                        : "text-slate-700 hover:bg-slate-100 dark:text-slate-200 dark:hover:bg-slate-800"
                    )}
                  >
                    {item.label[locale]}
                  </Link>
                );
              })}
            </nav>
            <div className="mt-4 flex flex-wrap items-center gap-2 border-t border-slate-200 pt-4 dark:border-slate-800">
              {headerConfig?.show_locale_switcher !== false && <LocaleSwitcher />}
              {headerConfig?.show_theme_toggle !== false && <ThemeToggle />}
              {headerConfig?.show_sign_in !== false && (
                <Link href="/login" onClick={() => setMobileOpen(false)}>
                  <Button variant="outline" size="sm">
                    {status === "authenticated" ? actions.account : actions.signIn}
                  </Button>
                </Link>
              )}
              {headerConfig?.show_get_started !== false && (
                <Link href={theme?.get_started_href || "/register"} onClick={() => setMobileOpen(false)}>
                  <Button size="sm">{actions.getStarted}</Button>
                </Link>
              )}
            </div>
          </div>
        )}
      </header>

      <main className="flex-1">{children}</main>

      <footer className="border-t border-slate-200 bg-white dark:border-slate-800 dark:bg-slate-950">
        <div className="mx-auto max-w-7xl px-4 py-10 sm:px-6 lg:px-8">
          <div className={cn("grid grid-cols-1 gap-8", footerConfig?.layout === "3col" ? "md:grid-cols-3" : "md:grid-cols-4")}>
            <div className="space-y-2">
              <div className="flex items-center gap-2">
                <div className="flex h-7 w-7 items-center justify-center rounded-md bg-slate-900 text-xs font-bold text-teal-400 dark:bg-teal-500 dark:text-slate-950">
                  E
                </div>
                <span className="text-sm font-semibold text-slate-900 dark:text-white">
                  {theme?.site_name || "Erasyntech ERP"}
                </span>
              </div>
              <p className="text-xs leading-relaxed text-slate-500 dark:text-slate-400">
                {f.tagline}
              </p>
              {theme?.footer_text ? (
                <p className="text-xs leading-relaxed text-slate-500 dark:text-slate-400">{theme.footer_text}</p>
              ) : null}
              {footerConfig?.contact?.email ? <p className="text-xs text-slate-500 dark:text-slate-400">{footerConfig.contact.email}</p> : null}
              {footerConfig?.contact?.phone ? <p className="text-xs text-slate-500 dark:text-slate-400">{footerConfig.contact.phone}</p> : null}
              {(locale === "bn-BD" ? footerConfig?.contact?.address_bn : footerConfig?.contact?.address_en) ? (
                <p className="text-xs text-slate-500 dark:text-slate-400">{locale === "bn-BD" ? footerConfig?.contact?.address_bn : footerConfig?.contact?.address_en}</p>
              ) : null}
              {footerConfig?.social_links?.length ? (
                <div className="flex flex-wrap gap-3 pt-1 text-xs text-slate-600 dark:text-slate-400">
                  {footerConfig.social_links.filter((l) => l.visible !== false && l.url).map((l) => (
                    <a key={`${l.url}-${l.label_en}`} href={l.url} className="hover:text-teal-600" target="_blank" rel="noreferrer">
                      {(locale === "bn-BD" && l.label_bn) ? l.label_bn : l.label_en || l.url}
                    </a>
                  ))}
                </div>
              ) : null}
            </div>

            {footerConfig?.columns?.length ? (
              footerConfig.columns.map((col, idx) => (
                <div key={`${col.heading_en}-${idx}`}>
                  <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-900 dark:text-slate-200">
                    {(locale === "bn-BD" && col.heading_bn) ? col.heading_bn : col.heading_en}
                  </h3>
                  <ul className="mt-3 space-y-2 text-xs text-slate-600 dark:text-slate-400">
                    {(col.links || []).filter((l) => l.visible !== false && l.url).map((l, li) => (
                      <li key={`${l.url}-${li}`}>
                        <Link href={l.url} className="hover:text-teal-600">
                          {(locale === "bn-BD" && l.label_bn) ? l.label_bn : l.label_en || l.url}
                        </Link>
                      </li>
                    ))}
                  </ul>
                </div>
              ))
            ) : (
              <>
                <div>
                  <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-900 dark:text-slate-200">
                    {f.platformHeading}
                  </h3>
                  <ul className="mt-3 space-y-2 text-xs text-slate-600 dark:text-slate-400">
                    <li><Link href="/marketplace" className="hover:text-teal-600">{f.marketplace}</Link></li>
                    <li><Link href="/pricing" className="hover:text-teal-600">{f.pricing}</Link></li>
                    <li><Link href="/onboarding" className="hover:text-teal-600">{f.onboarding}</Link></li>
                    {cmsFooterNav.map((item) => (
                      <li key={item.href}><Link href={item.href} className="hover:text-teal-600">{item.label[locale]}</Link></li>
                    ))}
                  </ul>
                </div>

                <div>
                  <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-900 dark:text-slate-200">
                    {f.workspacesHeading}
                  </h3>
                  <ul className="mt-3 space-y-2 text-xs text-slate-600 dark:text-slate-400">
                    <li><Link href="/erp" className="hover:text-teal-600">{f.erpWorkspace}</Link></li>
                    <li><Link href="/portal" className="hover:text-teal-600">{f.portal}</Link></li>
                    <li><Link href="/contact" className="hover:text-teal-600">{f.contact}</Link></li>
                  </ul>
                </div>

                <div>
                  <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-900 dark:text-slate-200">
                    {f.accountHeading}
                  </h3>
                  <ul className="mt-3 space-y-2 text-xs text-slate-600 dark:text-slate-400">
                    <li><Link href="/login" className="hover:text-teal-600">{f.signIn}</Link></li>
                    <li><Link href="/register" className="hover:text-teal-600">{f.createAccount}</Link></li>
                    <li><Link href="/forgot-password" className="hover:text-teal-600">{f.resetPassword}</Link></li>
                  </ul>
                </div>
              </>
            )}
          </div>

          <div className="mt-8 flex flex-col items-start justify-between gap-3 border-t border-slate-100 pt-6 text-xs text-slate-500 sm:flex-row sm:items-center dark:border-slate-800 dark:text-slate-400">
            <div className="flex flex-wrap items-center gap-x-4 gap-y-1">
              <p>{f.copyright}</p>
              <Link href="/privacy" className="hover:text-teal-600">
                {f.privacy}
              </Link>
              <Link href="/terms" className="hover:text-teal-600">
                {f.terms}
              </Link>
            </div>
            <p>{f.disclaimer}</p>
          </div>
        </div>
      </footer>
    </div>
  );
}
