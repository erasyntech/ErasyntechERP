"use client";

import React, { useState } from "react";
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

export function PublicShell({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const { status } = useAuth();
  const { locale } = useLocale();
  const actions = HEADER_ACTIONS[locale];
  const f = FOOTER_COPY[locale];
  const [mobileOpen, setMobileOpen] = useState(false);

  return (
    <div className="flex min-h-screen flex-col bg-white text-slate-900 dark:bg-[#080D24] dark:text-slate-100">
      <header className="sticky top-0 z-40 border-b border-slate-200/90 bg-white/95 backdrop-blur-xs dark:border-slate-800 dark:bg-[#080D24]/95">
        <div className="mx-auto flex h-16 max-w-7xl items-center justify-between gap-4 px-4 sm:px-6 lg:px-8">
          <div className="flex items-center gap-8">
            <Link
              href="/"
              className="flex items-center gap-2.5 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#0033CC]"
            >
              <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-gradient-to-r from-[#5A00D6] via-[#0033CC] to-[#00D4FF] text-sm font-bold text-white shadow-sm">
                E
              </div>
              <div className="leading-tight">
                <span className="block text-sm font-semibold tracking-tight text-[#001A99] dark:text-white">
                  Erasyntech ERP
                </span>
                <span className="block text-[10px] font-medium uppercase tracking-wider text-black dark:text-[#00D4FF]">
                  Enterprise SaaS
                </span>
              </div>
            </Link>

            <nav
              aria-label="Public navigation"
              className="hidden items-center gap-1 lg:flex"
            >
              {PUBLIC_NAV.map((item) => {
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
              <LocaleSwitcher />
              <ThemeToggle />
            </div>

            <div className="hidden items-center gap-2 sm:flex">
              <Link href="/login">
                <Button variant="outline" size="sm">
                  {status === "authenticated" ? actions.account : actions.signIn}
                </Button>
              </Link>
              <Link href="/register">
                <Button size="sm">{actions.getStarted}</Button>
              </Link>
            </div>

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
          </div>
        </div>

        {mobileOpen && (
          <div className="border-t border-slate-200 bg-white px-4 py-4 lg:hidden dark:border-slate-800 dark:bg-slate-950">
            <nav aria-label="Mobile public navigation" className="space-y-1">
              {PUBLIC_NAV.map((item) => {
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
              <LocaleSwitcher />
              <ThemeToggle />
              <Link href="/login" onClick={() => setMobileOpen(false)}>
                <Button variant="outline" size="sm">
                  {status === "authenticated" ? actions.account : actions.signIn}
                </Button>
              </Link>
              <Link href="/register" onClick={() => setMobileOpen(false)}>
                <Button size="sm">{actions.getStarted}</Button>
              </Link>
            </div>
          </div>
        )}
      </header>

      <main className="flex-1">{children}</main>

      <footer className="border-t border-slate-200 bg-white dark:border-slate-800 dark:bg-slate-950">
        <div className="mx-auto max-w-7xl px-4 py-10 sm:px-6 lg:px-8">
          <div className="grid grid-cols-1 gap-8 md:grid-cols-4">
            <div className="space-y-2">
              <div className="flex items-center gap-2">
                <div className="flex h-7 w-7 items-center justify-center rounded-md bg-slate-900 text-xs font-bold text-teal-400 dark:bg-teal-500 dark:text-slate-950">
                  E
                </div>
                <span className="text-sm font-semibold text-slate-900 dark:text-white">
                  Erasyntech ERP
                </span>
              </div>
              <p className="text-xs leading-relaxed text-slate-500 dark:text-slate-400">
                {f.tagline}
              </p>
            </div>

            <div>
              <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-900 dark:text-slate-200">
                {f.platformHeading}
              </h3>
              <ul className="mt-3 space-y-2 text-xs text-slate-600 dark:text-slate-400">
                <li>
                  <Link href="/marketplace" className="hover:text-teal-600">
                    {f.marketplace}
                  </Link>
                </li>
                <li>
                  <Link href="/pricing" className="hover:text-teal-600">
                    {f.pricing}
                  </Link>
                </li>
                <li>
                  <Link href="/onboarding" className="hover:text-teal-600">
                    {f.onboarding}
                  </Link>
                </li>
              </ul>
            </div>

            <div>
              <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-900 dark:text-slate-200">
                {f.workspacesHeading}
              </h3>
              <ul className="mt-3 space-y-2 text-xs text-slate-600 dark:text-slate-400">
                <li>
                  <Link href="/erp" className="hover:text-teal-600">
                    {f.erpWorkspace}
                  </Link>
                </li>
                <li>
                  <Link href="/portal" className="hover:text-teal-600">
                    {f.portal}
                  </Link>
                </li>
                <li>
                  <Link href="/contact" className="hover:text-teal-600">
                    {f.contact}
                  </Link>
                </li>
              </ul>
            </div>

            <div>
              <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-900 dark:text-slate-200">
                {f.accountHeading}
              </h3>
              <ul className="mt-3 space-y-2 text-xs text-slate-600 dark:text-slate-400">
                <li>
                  <Link href="/login" className="hover:text-teal-600">
                    {f.signIn}
                  </Link>
                </li>
                <li>
                  <Link href="/register" className="hover:text-teal-600">
                    {f.createAccount}
                  </Link>
                </li>
                <li>
                  <Link href="/forgot-password" className="hover:text-teal-600">
                    {f.resetPassword}
                  </Link>
                </li>
              </ul>
            </div>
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
