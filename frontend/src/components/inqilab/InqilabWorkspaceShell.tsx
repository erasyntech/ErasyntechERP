"use client";

import React, { useState } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  ArrowLeftRight,
  BarChart3,
  Boxes,
  Building2,
  ClipboardCheck,
  LayoutDashboard,
  LogOut,
  Menu,
  Package,
  ShieldAlert,
  ShoppingCart,
  Users,
  Warehouse,
  Wrench,
  X,
} from "lucide-react";
import { useAuth } from "@/components/auth/AuthContext";
import { useLocale } from "@/components/i18n/LocaleProvider";
import { LocaleSwitcher } from "@/components/i18n/LocaleSwitcher";
import { LoadingState } from "@/components/ui/States";
import { cn } from "@/lib/utils";
import { InqilabButton, InqilabCard } from "./InqilabPrimitives";

interface NavLink {
  href: string;
  labelKey?:
    | "inqilab.nav.dashboard"
    | "inqilab.nav.consumables"
    | "inqilab.nav.assets"
    | "inqilab.nav.assignments"
    | "inqilab.nav.maintenance"
    | "inqilab.nav.reports";
  label?: string;
  icon: React.ComponentType<{ className?: string }>;
  permission: string;
  exact?: boolean;
}

const INQILAB_NAV: readonly NavLink[] = [
  {
    href: "/workspace/inqilab",
    labelKey: "inqilab.nav.dashboard",
    icon: LayoutDashboard,
    permission: "asset:read",
    exact: true,
  },
  {
    href: "/workspace/inqilab/consumables",
    labelKey: "inqilab.nav.consumables",
    icon: Boxes,
    permission: "inventory:read",
  },
  {
    href: "/workspace/inqilab/suppliers",
    label: "Suppliers & Vendors",
    icon: Building2,
    permission: "supplier:read",
  },
  {
    href: "/workspace/inqilab/procurement",
    label: "Procurement",
    icon: ShoppingCart,
    permission: "procurement:read",
  },
  {
    href: "/workspace/inqilab/warehouse",
    label: "Warehouse",
    icon: Warehouse,
    permission: "inventory:read",
  },
  {
    href: "/workspace/inqilab/assets",
    labelKey: "inqilab.nav.assets",
    icon: Package,
    permission: "asset:read",
  },
  {
    href: "/workspace/inqilab/assignments",
    labelKey: "inqilab.nav.assignments",
    icon: ArrowLeftRight,
    permission: "asset:read",
  },
  {
    href: "/workspace/inqilab/maintenance",
    labelKey: "inqilab.nav.maintenance",
    icon: Wrench,
    permission: "asset:read",
  },
  {
    href: "/workspace/inqilab/reports",
    labelKey: "inqilab.nav.reports",
    icon: BarChart3,
    permission: "asset:read",
  },
  {
    href: "/workspace/inqilab/control",
    label: "Inventory Control",
    icon: ClipboardCheck,
    permission: "inventory:read",
  },
  {
    href: "/workspace/inqilab/access",
    label: "Users & Access",
    icon: Users,
    permission: "inqilab:access:manage",
  },
];

export function InqilabWorkspaceShell({
  title,
  subtitle,
  actions,
  children,
}: {
  title: string;
  subtitle?: string;
  actions?: React.ReactNode;
  children: React.ReactNode;
}) {
  const pathname = usePathname();
  const { status, session, logout, hasPermission, isModuleEntitled } = useAuth();
  const { t } = useLocale();
  const [mobileOpen, setMobileOpen] = useState(false);

  const visibleNav = INQILAB_NAV.filter((item) => hasPermission(item.permission));

  const sidebarContent = (
    <div className="flex h-full flex-col border-r border-[#E5E7EB] bg-[#FFFFFF]">
      <div className="flex h-16 items-center justify-between border-b border-[#E5E7EB] px-5">
        <Link
          href="/workspace/inqilab"
          onClick={() => setMobileOpen(false)}
          className="flex items-center gap-2.5"
        >
          <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-[#B91C1C] text-sm font-bold text-[#FFFFFF]">
            I
          </div>
          <div className="leading-tight">
            <span className="block text-sm font-semibold text-[#111827]">
              {t("inqilab.brand")}
            </span>
            <span className="block text-[11px] font-medium text-[#B91C1C]">
              {t("inqilab.subtitle")}
            </span>
          </div>
        </Link>
        <button
          type="button"
          onClick={() => setMobileOpen(false)}
          aria-label="Close navigation menu"
          className="rounded-lg p-1.5 text-[#6B7280] hover:bg-[#F9FAFB] lg:hidden"
        >
          <X className="h-5 w-5" aria-hidden="true" />
        </button>
      </div>

      <nav aria-label="Inqilab Inventory Navigation" className="flex-1 overflow-y-auto space-y-1 p-3">
        {visibleNav.map((item) => {
          const Icon = item.icon;
          const active = item.exact
            ? pathname === item.href
            : pathname.startsWith(item.href);
          return (
            <Link
              key={item.href}
              href={item.href}
              onClick={() => setMobileOpen(false)}
              aria-current={active ? "page" : undefined}
              className={cn(
                "flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm font-medium transition-colors",
                active
                  ? "bg-[#B91C1C] text-[#FFFFFF]"
                  : "text-[#111827] hover:bg-[#FEF2F2] hover:text-[#B91C1C]"
              )}
            >
              <Icon className="h-4 w-4 shrink-0" aria-hidden="true" />
              <span className="truncate">{item.labelKey ? t(item.labelKey) : item.label}</span>
            </Link>
          );
        })}
      </nav>

      <div className="border-t border-[#E5E7EB] p-4 text-xs text-[#6B7280]">
        {session ? (
          <div className="space-y-2">
            <div>
              <p className="font-semibold text-[#111827]">{session.user.display_name}</p>
              <p className="truncate">{session.user.role}</p>
            </div>
            <button
              type="button"
              onClick={() => void logout()}
              className="inline-flex items-center gap-1.5 font-medium text-[#B91C1C] hover:text-[#7F1D1D] cursor-pointer"
            >
              <LogOut className="h-3.5 w-3.5" aria-hidden="true" />
              Sign out
            </button>
          </div>
        ) : null}
      </div>
    </div>
  );

  if (status === "loading") {
    return (
      <div className="theme-inqilab min-h-screen bg-[#F9FAFB] p-8">
        <LoadingState label={t("state.loading")} />
      </div>
    );
  }

  if (status === "unauthenticated" || !session) {
    return (
      <div className="theme-inqilab flex min-h-screen items-center justify-center bg-[#F9FAFB] p-6">
        <InqilabCard className="max-w-md text-center">
          <div className="mx-auto flex h-11 w-11 items-center justify-center rounded-full bg-[#FEE2E2] text-[#B91C1C]">
            <ShieldAlert className="h-5 w-5" aria-hidden="true" />
          </div>
          <h1 className="mt-4 text-lg font-semibold text-[#111827]">
            Authentication Required
          </h1>
          <p className="mt-1 text-sm text-[#6B7280]">
            Sign in with your Erasyntech ERP account to access the Inqilab Inventory Workspace.
          </p>
          <div className="mt-5">
            <Link href={`/login?next=${encodeURIComponent(pathname || "/workspace/inqilab")}`}>
              <InqilabButton>Sign in to Workspace</InqilabButton>
            </Link>
          </div>
        </InqilabCard>
      </div>
    );
  }

  const inventoryEntitled =
    isModuleEntitled("inventory") === true || isModuleEntitled("MOD-04") === true
      ? true
      : isModuleEntitled("inventory");

  if (inventoryEntitled === false) {
    return (
      <div className="theme-inqilab flex min-h-screen items-center justify-center bg-[#F9FAFB] p-6">
        <InqilabCard className="max-w-md text-center">
          <div className="mx-auto flex h-11 w-11 items-center justify-center rounded-full bg-[#FEE2E2] text-[#B91C1C]">
            <ShieldAlert className="h-5 w-5" aria-hidden="true" />
          </div>
          <h1 className="mt-4 text-lg font-semibold text-[#111827]">
            Module Not Entitled
          </h1>
          <p className="mt-1 text-sm text-[#6B7280]">
            Inventory & Asset Management (MOD-04) is not enabled for the active tenant.
          </p>
        </InqilabCard>
      </div>
    );
  }

  const hasAnyInqilabAccess =
    hasPermission("asset:read") ||
    hasPermission("inventory:read") ||
    hasPermission("supplier:read") ||
    hasPermission("procurement:read");

  if (!hasAnyInqilabAccess) {
    return (
      <div className="theme-inqilab flex min-h-screen items-center justify-center bg-[#F9FAFB] p-6">
        <InqilabCard className="max-w-md text-center">
          <div className="mx-auto flex h-11 w-11 items-center justify-center rounded-full bg-[#FEE2E2] text-[#B91C1C]">
            <ShieldAlert className="h-5 w-5" aria-hidden="true" />
          </div>
          <h1 className="mt-4 text-lg font-semibold text-[#111827]">
            Access Denied
          </h1>
          <p className="mt-1 text-sm text-[#6B7280]">
            You do not have permission to access the Inqilab Inventory Workspace.
          </p>
          <div className="mt-5">
            <Link href="/admin/cms">
              <InqilabButton>Return to CMS</InqilabButton>
            </Link>
          </div>
        </InqilabCard>
      </div>
    );
  }

  return (
    <div className="theme-inqilab flex min-h-screen bg-[#F9FAFB] text-[#111827]">
      <a
        href="#inqilab-main"
        className="sr-only focus:not-sr-only focus:fixed focus:top-3 focus:left-3 focus:z-50 focus:rounded-lg focus:bg-[#B91C1C] focus:px-4 focus:py-2 focus:text-sm focus:font-medium focus:text-[#FFFFFF]"
      >
        Skip to main content
      </a>

      <aside className="hidden w-64 shrink-0 lg:block">{sidebarContent}</aside>

      {mobileOpen && (
        <div className="fixed inset-0 z-40 flex lg:hidden">
          <div
            className="fixed inset-0 bg-black/40"
            onClick={() => setMobileOpen(false)}
            aria-hidden="true"
          />
          <aside className="relative z-10 w-64 max-w-[80vw] shrink-0">
            {sidebarContent}
          </aside>
        </div>
      )}

      <div className="flex min-w-0 flex-1 flex-col">
        <header className="sticky top-0 z-20 flex min-h-16 flex-wrap items-center justify-between gap-2 border-b border-[#E5E7EB] bg-[#FFFFFF] px-4 py-2 sm:px-6">
          <div className="flex min-w-0 items-center gap-3">
            <button
              type="button"
              onClick={() => setMobileOpen(true)}
              aria-label={t("nav.openMenu")}
              className="rounded-lg p-2 text-[#111827] hover:bg-[#F9FAFB] lg:hidden"
            >
              <Menu className="h-5 w-5" aria-hidden="true" />
            </button>
            <div>
              <h1 className="text-base font-semibold text-[#111827] sm:text-lg">
                {title}
              </h1>
              {subtitle && (
                <p className="hidden text-xs text-[#6B7280] sm:block">{subtitle}</p>
              )}
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-2 sm:gap-3">
            <span className="hidden rounded-full border border-[#FECACA] bg-[#FEF2F2] px-2.5 py-1 text-xs font-medium text-[#B91C1C] sm:inline-flex">
              Company #{session.context.company_id}
            </span>
            <LocaleSwitcher />
            {actions}
          </div>
        </header>

        <main
          id="inqilab-main"
          tabIndex={-1}
          className="min-w-0 flex-1 space-y-6 p-4 sm:p-6 lg:p-8 focus:outline-none"
        >
          {children}
        </main>
      </div>
    </div>
  );
}
