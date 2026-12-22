"use client";

import React, { useMemo, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import {
  Bell,
  Building,
  Check,
  ChevronDown,
  LogOut,
  Menu,
  Search,
  User,
} from "lucide-react";
import { useAuth } from "@/components/auth/AuthContext";
import { useLocale } from "@/components/i18n/LocaleProvider";
import { LocaleSwitcher } from "@/components/i18n/LocaleSwitcher";
import { ThemeToggle } from "@/components/theme/ThemeToggle";
import { Badge } from "@/components/ui/Badge";
import { ConfirmDialog, Dialog } from "@/components/ui/Dialog";
import { Input } from "@/components/ui/Input";
import { PHASE1_UI_BOUNDARY } from "@/lib/erp-boundary";
import { ERP_NAVIGATION_ITEMS } from "@/lib/navigation";

const DEMO_WORKSPACES = [
  { id: 1, label: "Dhaka HQ (Preview)" },
  { id: 2, label: "Chittagong Branch (Preview)" },
] as const;

export function Topbar({ onOpenMobileMenu }: { onOpenMobileMenu: () => void }) {
  const router = useRouter();
  const { status, session, logout, switchCompany, switchTenant } = useAuth();
  const { t } = useLocale();
  const notifications = PHASE1_UI_BOUNDARY.getPlaceholderNotifications();

  const [searchOpen, setSearchOpen] = useState(false);
  const [searchQuery, setSearchQuery] = useState("");
  const [notifOpen, setNotifOpen] = useState(false);
  const [profileOpen, setProfileOpen] = useState(false);
  const [workspaceOpen, setWorkspaceOpen] = useState(false);
  const [tenantSwitchOpen, setTenantSwitchOpen] = useState(false);
  const [demoWorkspaceId, setDemoWorkspaceId] = useState<number>(1);
  const [logoutConfirmOpen, setLogoutConfirmOpen] = useState(false);

  const displayName =
    status === "authenticated" && session
      ? session.user.display_name
      : "Guest Preview";
  const roleLabel =
    status === "authenticated" && session
      ? session.user.role
      : "Demo Workspace";
  const tenantLabel =
    status === "authenticated" && session
      ? `Organization: ${session.context.tenant_id.slice(0, 8)}...`
      : "Sign in to connect your workspace";
  const companyLabel =
    status === "authenticated" && session
      ? `Company #${session.context.company_id}`
      : DEMO_WORKSPACES.find((w) => w.id === demoWorkspaceId)?.label ??
        "Dhaka HQ (Preview)";

  const filteredNav = useMemo(() => {
    const q = searchQuery.trim().toLowerCase();
    if (!q) return ERP_NAVIGATION_ITEMS;
    return ERP_NAVIGATION_ITEMS.filter(
      (item) =>
        item.label.toLowerCase().includes(q) ||
        item.description.toLowerCase().includes(q)
    );
  }, [searchQuery]);

  const unreadCount = notifications.filter((n) => !n.read).length;

  return (
    <>
      <header className="sticky top-0 z-30 flex min-h-16 flex-wrap items-center justify-between gap-2 border-b border-slate-200 bg-white/95 px-4 py-2 backdrop-blur-xs sm:gap-3 sm:px-6 dark:border-slate-800 dark:bg-slate-950/95">
        <div className="flex min-w-0 items-center gap-2 sm:gap-3">
          <button
            type="button"
            onClick={onOpenMobileMenu}
            aria-label={t("nav.openMenu")}
            className="inline-flex h-9 w-9 items-center justify-center rounded-lg border border-slate-200 text-slate-700 hover:bg-slate-100 lg:hidden dark:border-slate-700 dark:text-slate-200 dark:hover:bg-slate-800"
          >
            <Menu className="h-5 w-5" aria-hidden="true" />
          </button>

          <button
            type="button"
            onClick={() => setSearchOpen(true)}
            className="flex h-9 w-32 items-center justify-between gap-2 rounded-lg border border-slate-200 bg-slate-50 px-3 text-xs text-slate-500 transition-colors hover:border-slate-300 hover:bg-slate-100 sm:w-44 lg:w-64 dark:border-slate-800 dark:bg-slate-900 dark:text-slate-400 dark:hover:border-slate-700"
          >
            <span className="flex items-center gap-2 truncate">
              <Search className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />
              <span className="truncate">{t("nav.searchPlaceholder")}</span>
            </span>
            <kbd className="hidden rounded border border-slate-200 bg-white px-1.5 py-0.5 text-[10px] font-medium text-slate-400 sm:inline dark:border-slate-700 dark:bg-slate-800">
              Ctrl K
            </kbd>
          </button>
        </div>

        <div className="flex items-center gap-2 sm:gap-3">
          {/* Tenant Switcher (Authenticated Multi-Tenant Users) */}
          {status === "authenticated" &&
            session &&
            (session.context.allowed_tenant_ids?.length ?? 0) > 1 && (
              <div className="relative hidden md:block">
                <button
                  type="button"
                  onClick={() => {
                    setTenantSwitchOpen((prev) => !prev);
                    setWorkspaceOpen(false);
                    setNotifOpen(false);
                    setProfileOpen(false);
                  }}
                  aria-expanded={tenantSwitchOpen}
                  aria-label="Switch tenant"
                  className="flex items-center gap-1.5 rounded-lg border border-slate-200 bg-slate-50 px-2.5 py-1.5 text-xs text-slate-700 hover:bg-slate-100 dark:border-slate-800 dark:bg-slate-900 dark:text-slate-200 dark:hover:bg-slate-800"
                >
                  <span className="font-mono">
                    Tenant: {session.context.tenant_id.slice(0, 8)}...
                  </span>
                  <ChevronDown
                    className="h-3 w-3 text-slate-400"
                    aria-hidden="true"
                  />
                </button>

                {tenantSwitchOpen && (
                  <div className="absolute right-0 mt-2 w-64 rounded-xl border border-slate-200 bg-white p-2 shadow-lg dark:border-slate-800 dark:bg-slate-900">
                    <div className="border-b border-slate-100 px-2.5 py-1.5 text-[11px] font-semibold uppercase tracking-wider text-slate-400 dark:border-slate-800">
                      Authorized Tenants
                    </div>
                    <ul className="mt-1 space-y-0.5">
                      {session.context.allowed_tenant_ids?.map((tid) => {
                        const active = tid === session.context.tenant_id;
                        return (
                          <li key={tid}>
                            <button
                              type="button"
                              onClick={() => {
                                setTenantSwitchOpen(false);
                                void switchTenant(tid);
                              }}
                              className="flex w-full items-center justify-between rounded-lg px-2.5 py-1.5 text-left font-mono text-xs text-slate-700 hover:bg-slate-100 dark:text-slate-200 dark:hover:bg-slate-800"
                            >
                              <span className="truncate">{tid}</span>
                              {active && (
                                <Check className="h-3.5 w-3.5 shrink-0 text-teal-600" />
                              )}
                            </button>
                          </li>
                        );
                      })}
                    </ul>
                  </div>
                )}
              </div>
            )}

          {/* Workspace / Company Switcher */}
          <div className="relative hidden md:block">
            <button
              type="button"
              onClick={() => {
                setWorkspaceOpen((prev) => !prev);
                setNotifOpen(false);
                setProfileOpen(false);
              }}
              aria-expanded={workspaceOpen}
              aria-label="Switch workspace or company"
              className="flex items-center gap-1.5 rounded-lg border border-slate-200 bg-slate-50 px-2.5 py-1.5 text-xs text-slate-700 hover:bg-slate-100 dark:border-slate-800 dark:bg-slate-900 dark:text-slate-200 dark:hover:bg-slate-800"
            >
              <Building
                className="h-3.5 w-3.5 text-teal-600 dark:text-teal-400"
                aria-hidden="true"
              />
              <span className="max-w-[120px] truncate">{companyLabel}</span>
              <ChevronDown
                className="h-3 w-3 text-slate-400"
                aria-hidden="true"
              />
            </button>

            {workspaceOpen && (
              <div className="absolute right-0 mt-2 w-60 rounded-xl border border-slate-200 bg-white p-2 shadow-lg dark:border-slate-800 dark:bg-slate-900">
                <div className="border-b border-slate-100 px-2.5 py-1.5 text-[11px] font-semibold uppercase tracking-wider text-slate-400 dark:border-slate-800">
                  {status === "authenticated"
                    ? "Authorized Companies"
                    : "Preview Workspaces (Demo)"}
                </div>
                <ul className="mt-1 space-y-0.5">
                  {status === "authenticated" && session
                    ? session.context.allowed_company_ids.map((cid) => {
                        const active = cid === session.context.company_id;
                        return (
                          <li key={cid}>
                            <button
                              type="button"
                              onClick={() => {
                                setWorkspaceOpen(false);
                                void switchCompany(cid);
                              }}
                              className="flex w-full items-center justify-between rounded-lg px-2.5 py-1.5 text-left text-xs text-slate-700 hover:bg-slate-100 dark:text-slate-200 dark:hover:bg-slate-800"
                            >
                              <span>Company #{cid}</span>
                              {active && (
                                <Check className="h-3.5 w-3.5 text-teal-600" />
                              )}
                            </button>
                          </li>
                        );
                      })
                    : DEMO_WORKSPACES.map((ws) => {
                        const active = ws.id === demoWorkspaceId;
                        return (
                          <li key={ws.id}>
                            <button
                              type="button"
                              onClick={() => {
                                setDemoWorkspaceId(ws.id);
                                setWorkspaceOpen(false);
                              }}
                              className="flex w-full items-center justify-between rounded-lg px-2.5 py-1.5 text-left text-xs text-slate-700 hover:bg-slate-100 dark:text-slate-200 dark:hover:bg-slate-800"
                            >
                              <span>{ws.label}</span>
                              {active && (
                                <Check className="h-3.5 w-3.5 text-teal-600" />
                              )}
                            </button>
                          </li>
                        );
                      })}
                </ul>
              </div>
            )}
          </div>

          <LocaleSwitcher />
          <ThemeToggle />

          <div className="relative">
            <button
              type="button"
              onClick={() => {
                setNotifOpen((prev) => !prev);
                setProfileOpen(false);
                setWorkspaceOpen(false);
              }}
              aria-label="Toggle notifications"
              aria-expanded={notifOpen}
              className="relative inline-flex h-9 w-9 items-center justify-center rounded-lg border border-slate-200 bg-white text-slate-700 hover:bg-slate-100 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-200 dark:hover:bg-slate-800"
            >
              <Bell className="h-4 w-4" aria-hidden="true" />
              {unreadCount > 0 && (
                <span className="absolute right-1.5 top-1.5 h-2 w-2 rounded-full bg-teal-500" />
              )}
            </button>

            {notifOpen && (
              <div className="absolute right-0 mt-2 w-80 rounded-xl border border-slate-200 bg-white p-3 shadow-lg dark:border-slate-800 dark:bg-slate-900">
                <div className="mb-2 flex items-center justify-between border-b border-slate-100 pb-2 dark:border-slate-800">
                  <span className="text-xs font-semibold text-slate-900 dark:text-slate-100">
                    Notifications
                  </span>
                  <Badge tone="neutral">
                    {status === "authenticated" ? "Connected" : "Preview"}
                  </Badge>
                </div>
                <ul className="space-y-2">
                  {notifications.map((item) => (
                    <li
                      key={item.id}
                      className="rounded-lg bg-slate-50 p-2.5 text-xs dark:bg-slate-800/60"
                    >
                      <div className="flex items-center justify-between gap-2">
                        <span className="font-medium text-slate-800 dark:text-slate-200">
                          {item.title}
                        </span>
                        <span className="text-[10px] text-slate-400">
                          {item.timestampLabel}
                        </span>
                      </div>
                      <p className="mt-1 text-slate-500 dark:text-slate-400">
                        {item.message}
                      </p>
                    </li>
                  ))}
                </ul>
              </div>
            )}
          </div>

          <div className="relative">
            <button
              type="button"
              onClick={() => {
                setProfileOpen((prev) => !prev);
                setNotifOpen(false);
                setWorkspaceOpen(false);
              }}
              aria-expanded={profileOpen}
              className="flex items-center gap-2 rounded-lg border border-slate-200 bg-white px-2.5 py-1.5 text-left text-xs hover:bg-slate-50 dark:border-slate-700 dark:bg-slate-900 dark:hover:bg-slate-800"
            >
              <div className="flex h-6 w-6 items-center justify-center rounded-full bg-teal-600 text-white">
                <User className="h-3.5 w-3.5" aria-hidden="true" />
              </div>
              <div className="hidden sm:block">
                <span className="block font-medium text-slate-800 dark:text-slate-100">
                  {displayName}
                </span>
                <span className="block text-[10px] text-slate-500 dark:text-slate-400">
                  {roleLabel}
                </span>
              </div>
              <ChevronDown
                className="h-3.5 w-3.5 text-slate-400"
                aria-hidden="true"
              />
            </button>

            {profileOpen && (
              <div className="absolute right-0 mt-2 w-60 rounded-xl border border-slate-200 bg-white p-2 shadow-lg dark:border-slate-800 dark:bg-slate-900">
                <div className="border-b border-slate-100 px-2.5 py-2 text-xs dark:border-slate-800">
                  <p className="font-semibold text-slate-900 dark:text-slate-100">
                    {displayName}
                  </p>
                  <p className="text-slate-500 dark:text-slate-400">
                    {tenantLabel}
                  </p>
                </div>
                <div className="mt-1 space-y-0.5">
                  <Link
                    href="/portal"
                    onClick={() => setProfileOpen(false)}
                    className="block rounded-lg px-2.5 py-1.5 text-xs text-slate-700 hover:bg-slate-100 dark:text-slate-200 dark:hover:bg-slate-800"
                  >
                    Customer Portal
                  </Link>
                  <Link
                    href="/settings"
                    onClick={() => setProfileOpen(false)}
                    className="block rounded-lg px-2.5 py-1.5 text-xs text-slate-700 hover:bg-slate-100 dark:text-slate-200 dark:hover:bg-slate-800"
                  >
                    Preferences & Settings
                  </Link>
                  <Link
                    href="/login"
                    onClick={() => setProfileOpen(false)}
                    className="block rounded-lg px-2.5 py-1.5 text-xs text-slate-700 hover:bg-slate-100 dark:text-slate-200 dark:hover:bg-slate-800"
                  >
                    {status === "authenticated" ? "Switch Account" : "Sign In"}
                  </Link>
                  {status === "authenticated" && (
                    <button
                      type="button"
                      onClick={() => {
                        setProfileOpen(false);
                        setLogoutConfirmOpen(true);
                      }}
                      className="flex w-full items-center gap-2 rounded-lg px-2.5 py-1.5 text-left text-xs text-red-600 hover:bg-red-50 dark:text-red-400 dark:hover:bg-red-950/40"
                    >
                      <LogOut className="h-3.5 w-3.5" aria-hidden="true" />
                      Sign out
                    </button>
                  )}
                </div>
              </div>
            )}
          </div>
        </div>
      </header>

      <Dialog
        open={searchOpen}
        onClose={() => setSearchOpen(false)}
        title="Quick Module Navigation"
        description="Jump to any Erasyntech ERP module."
      >
        <div className="space-y-3">
          <Input
            type="search"
            placeholder="Type a module name or domain..."
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            autoFocus
          />
          <ul className="max-h-64 space-y-1 overflow-y-auto">
            {filteredNav.map((item) => (
              <li key={item.id}>
                <button
                  type="button"
                  onClick={() => {
                    setSearchOpen(false);
                    router.push(item.href);
                  }}
                  className="flex w-full items-center justify-between rounded-lg px-3 py-2 text-left text-sm hover:bg-slate-100 dark:hover:bg-slate-800"
                >
                  <div>
                    <span className="font-medium text-slate-900 dark:text-slate-100">
                      {item.label}
                    </span>
                    <span className="block text-xs text-slate-500 dark:text-slate-400">
                      {item.description}
                    </span>
                  </div>
                  <Badge tone="info">Open</Badge>
                </button>
              </li>
            ))}
          </ul>
        </div>
      </Dialog>

      <ConfirmDialog
        open={logoutConfirmOpen}
        onClose={() => setLogoutConfirmOpen(false)}
        onConfirm={async () => {
          await logout();
          router.push("/login");
        }}
        title="Sign out"
        description="Sign out of your current Erasyntech ERP session?"
        confirmLabel="Sign out"
        destructive
      />
    </>
  );
}
