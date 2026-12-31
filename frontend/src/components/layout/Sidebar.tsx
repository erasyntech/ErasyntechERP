"use client";

import React from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  BarChart3,
  BookOpen,
  Briefcase,
  Building2,
  FileText,
  Globe,
  HelpCircle,
  History,
  Image as ImageIcon,
  Layers,
  ListOrdered,
  Menu as MenuIcon,
  Newspaper,
  Palette,
  Search,
  Send,
  Calculator,
  Clock,
  Factory,
  FolderKanban,
  LayoutDashboard,
  Package,
  Settings,
  ShieldCheck,
  ShoppingBag,
  ShoppingCart,
  Truck,
  UserCheck,
  Wrench,
  X,
  type LucideIcon,
} from "lucide-react";
import { useAuth } from "@/components/auth/AuthContext";
import { cn } from "@/lib/utils";

interface SidebarLinkItem {
  readonly id: string;
  readonly label: string;
  readonly href: string;
  readonly icon: LucideIcon;
  readonly isAddOn?: boolean;
}

interface SidebarSection {
  readonly title: string;
  readonly items: readonly SidebarLinkItem[];
}

const CUSTOMER_SECTIONS: readonly SidebarSection[] = [
  {
    title: "Workspace",
    items: [
      { id: "overview", label: "Overview", href: "/erp", icon: LayoutDashboard },
      {
        id: "organization",
        label: "Organization",
        href: "/organization",
        icon: Building2,
      },
    ],
  },
  {
    title: "Business",
    items: [
      { id: "sales", label: "Sales", href: "/sales", icon: ShoppingBag },
      {
        id: "purchase",
        label: "Purchase",
        href: "/purchase",
        icon: ShoppingCart,
      },
      { id: "inventory", label: "Inventory", href: "/inventory", icon: Package },
      {
        id: "accounting",
        label: "Accounting",
        href: "/accounting",
        icon: Calculator,
      },
      {
        id: "manufacturing",
        label: "Manufacturing",
        href: "/manufacturing",
        icon: Factory,
        isAddOn: true,
      },
      {
        id: "shipment",
        label: "Shipment",
        href: "/shipment",
        icon: Truck,
        isAddOn: true,
      },
    ],
  },
  {
    title: "Management",
    items: [
      {
        id: "projects",
        label: "Projects",
        href: "/projects",
        icon: FolderKanban,
      },
      { id: "timesheets", label: "Timesheets", href: "/timesheets", icon: Clock },
      { id: "reports", label: "Reports", href: "/reports", icon: BarChart3 },
    ],
  },
  {
    title: "Account",
    items: [
      {
        id: "portal",
        label: "Customer Portal",
        href: "/portal",
        icon: UserCheck,
      },
      {
        id: "services",
        label: "Custom Solutions",
        href: "/services",
        icon: Wrench,
      },
      { id: "settings", label: "Settings", href: "/settings", icon: Settings },
    ],
  },
];

const CMS_SECTION: SidebarSection = {
  title: "CMS",
  items: [
    { id: "cms-dashboard", label: "Dashboard", href: "/admin/cms/dashboard", icon: LayoutDashboard },
    { id: "cms-pages", label: "Pages", href: "/admin/cms/pages", icon: FileText },
    { id: "cms-builder", label: "Visual Builder", href: "/admin/cms/visual-builder", icon: Layers },
    { id: "cms-theme", label: "Theme & Branding", href: "/admin/cms/theme", icon: Palette },
    { id: "cms-header-footer", label: "Header & Footer", href: "/admin/cms/header-footer", icon: MenuIcon },
    { id: "cms-navigation", label: "Navigation", href: "/admin/cms/navigation", icon: ListOrdered },
    { id: "cms-media", label: "Media Library", href: "/admin/cms/media", icon: ImageIcon },
    { id: "cms-languages", label: "Languages", href: "/admin/cms/languages", icon: Globe },
    { id: "cms-seo", label: "SEO Manager", href: "/admin/cms/seo", icon: Search },
    { id: "cms-products", label: "Products & Services", href: "/admin/cms/products-services", icon: Package },
    { id: "cms-blog", label: "Blog & News", href: "/admin/cms/blog-news", icon: Newspaper },
    { id: "cms-faq", label: "FAQ & Announcements", href: "/admin/cms/faq-announcements", icon: HelpCircle },
    { id: "cms-publishing", label: "Publishing Workflow", href: "/admin/cms/publishing", icon: Send },
    { id: "cms-versions", label: "Version History", href: "/admin/cms/versions", icon: History },
    { id: "cms-roles", label: "Admin & Roles", href: "/admin/cms/admin-roles", icon: ShieldCheck },
    { id: "cms-audit", label: "Audit Log", href: "/admin/cms/audit", icon: BookOpen },
    {
      id: "cms-admin",
      label: "CMS Administration",
      href: "/admin/cms",
      icon: FolderKanban,
    },
  ],
};

const ADMIN_SECTION: SidebarSection = {
  title: "Administration",
  items: [
    {
      id: "administration",
      label: "User & Access",
      href: "/administration",
      icon: ShieldCheck,
    },
    {
      id: "platform-admin",
      label: "Platform Admin",
      href: "/admin",
      icon: Briefcase,
    },
  ],
};

export interface SidebarProps {
  mobileOpen: boolean;
  onCloseMobile: () => void;
}

export function Sidebar({ mobileOpen, onCloseMobile }: SidebarProps) {
  const pathname = usePathname();
  const { status, session, hasPermission, isModuleEntitled } = useAuth();

  const platformPerms: string[] =
    session && Array.isArray((session.user as { platform_permissions?: string[] }).platform_permissions)
      ? (session.user as { platform_permissions?: string[] }).platform_permissions ?? []
      : [];

  const hasCmsAccess =
    status === "authenticated" &&
    (platformPerms.some((p) => p.startsWith("cms:")) ||
      hasPermission("cms:page:read"));

  const isAdmin =
    status === "authenticated" &&
    (hasPermission("admin:read") ||
      session?.user.role === "admin" ||
      session?.user.role === "super_admin");

  const sections = [
    ...CUSTOMER_SECTIONS,
    ...(hasCmsAccess ? [CMS_SECTION] : []),
    ...(isAdmin ? [ADMIN_SECTION] : []),
  ];

  const navContent = (
    <div className="flex h-full flex-col bg-slate-950 text-slate-200">
      <div className="flex h-16 items-center justify-between border-b border-slate-800/80 px-5">
        <Link
          href="/"
          onClick={onCloseMobile}
          className="flex items-center gap-2.5 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#00D4FF]"
        >
          <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-[#0033CC] text-sm font-bold text-slate-950">
            E
          </div>
          <div className="leading-tight">
            <span className="block text-sm font-semibold tracking-tight text-white">
              Erasyntech ERP
            </span>
            <span className="block text-[11px] font-medium text-[#00D4FF]">
              Business Suite
            </span>
          </div>
        </Link>
        <button
          type="button"
          onClick={onCloseMobile}
          aria-label="Close navigation menu"
          className="rounded-lg p-1.5 text-slate-400 hover:bg-slate-800 hover:text-white lg:hidden"
        >
          <X className="h-5 w-5" aria-hidden="true" />
        </button>
      </div>

      <nav
        aria-label="Primary ERP Navigation"
        className="flex-1 space-y-5 overflow-y-auto px-3 py-4"
      >
        {sections.map((section) => (
          <div key={section.title}>
            <p className="mb-1.5 px-3 text-[11px] font-semibold uppercase tracking-wider text-slate-500">
              {section.title}
            </p>
            <ul className="space-y-0.5">
              {section.items.map((item) => {
                const Icon = item.icon;
                const active =
                  item.href === "/erp" || item.href === "/portal"
                    ? pathname === item.href
                    : pathname.startsWith(item.href);
                return (
                  <li key={item.id}>
                    <Link
                      href={item.href}
                      onClick={onCloseMobile}
                      aria-current={active ? "page" : undefined}
                      className={cn(
                        "group flex items-center justify-between gap-2 rounded-lg px-3 py-2 text-sm font-medium transition-colors focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#00D4FF]",
                        active
                          ? "bg-[#0033CC]/20 text-[#00D4FF]"
                          : "text-slate-300 hover:bg-slate-900 hover:text-white"
                      )}
                    >
                      <span className="flex min-w-0 items-center gap-3">
                        <Icon
                          className={cn(
                            "h-4 w-4 shrink-0",
                            active
                              ? "text-[#00D4FF]"
                              : "text-slate-400 group-hover:text-slate-200"
                          )}
                          aria-hidden="true"
                        />
                        <span className="truncate">{item.label}</span>
                      </span>
                      {(() => {
                        // CMS platform links are not ERP entitlement modules; never badge them as add-ons.
                        if (section.title === "CMS") return null;
                        const entitled = isModuleEntitled(item.id);
                        return entitled === false ? (
                          <span className="shrink-0 rounded border border-amber-500/30 bg-amber-500/10 px-1.5 py-0.5 text-[10px] font-medium text-amber-300">
                            Add-on
                          </span>
                        ) : null;
                      })()}
                    </Link>
                  </li>
                );
              })}
            </ul>
          </div>
        ))}
      </nav>

      <div className="border-t border-slate-800/80 p-4">
        <Link
          href="/marketplace"
          onClick={onCloseMobile}
          className="block rounded-lg bg-slate-900/90 p-3 text-xs transition-colors hover:bg-slate-900"
        >
          <p className="font-medium text-slate-200">Need more modules?</p>
          <p className="mt-0.5 text-[11px] text-[#00D4FF]">
            Browse ERP Marketplace →
          </p>
        </Link>
      </div>
    </div>
  );

  return (
    <>
      <aside className="hidden w-64 shrink-0 border-r border-slate-800 lg:block">
        {navContent}
      </aside>

      {mobileOpen && (
        <div className="fixed inset-0 z-40 flex lg:hidden">
          <div
            className="fixed inset-0 bg-slate-950/60 backdrop-blur-xs"
            onClick={onCloseMobile}
            aria-hidden="true"
          />
          <aside className="relative z-10 w-64 max-w-[80vw] shrink-0">
            {navContent}
          </aside>
        </div>
      )}
    </>
  );
}
