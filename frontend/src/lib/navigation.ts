import type { NavItem } from "@/types/erp";

export const ERP_NAVIGATION_ITEMS: readonly NavItem[] = [
  {
    id: "dashboard",
    label: "Dashboard",
    href: "/erp",
    description: "Executive overview, KPI slots, and module readiness.",
    section: "core",
    integrationStatus: "ui_foundation_only",
    plannedTrytonDomains: ["Control Plane", "Cross-Module Summary"],
  },
  {
    id: "organization",
    label: "Organization",
    href: "/organization",
    description: "Companies, legal entities, employees, and parties.",
    section: "core",
    integrationStatus: "pending_tryton_phase_2_5",
    plannedTrytonDomains: ["company", "party", "country", "currency"],
  },
  {
    id: "accounting",
    label: "Accounting",
    href: "/accounting",
    description: "Chart of accounts, journals, invoices, and payments.",
    section: "core",
    integrationStatus: "pending_tryton_phase_2_5",
    plannedTrytonDomains: ["account", "account_invoice", "account_payment", "bank"],
  },
  {
    id: "sales",
    label: "Sales",
    href: "/sales",
    description: "Quotations, sales orders, customers, and returns.",
    section: "operations",
    integrationStatus: "pending_tryton_phase_2_5",
    plannedTrytonDomains: ["sale", "party"],
  },
  {
    id: "purchase",
    label: "Purchase",
    href: "/purchase",
    description: "Suppliers, purchase requests, and purchase orders.",
    section: "operations",
    integrationStatus: "pending_tryton_phase_2_5",
    plannedTrytonDomains: ["purchase", "party"],
  },
  {
    id: "inventory",
    label: "Inventory",
    href: "/inventory",
    description: "Products, warehouses, locations, stock moves, and lots.",
    section: "operations",
    integrationStatus: "pending_tryton_phase_2_5",
    plannedTrytonDomains: ["product", "stock", "stock_lot"],
  },
  {
    id: "manufacturing",
    label: "Manufacturing",
    href: "/manufacturing",
    description: "Bills of material, production orders, and operations.",
    section: "operations",
    integrationStatus: "pending_tryton_phase_2_5",
    plannedTrytonDomains: ["production"],
  },
  {
    id: "shipment",
    label: "Shipment",
    href: "/shipment",
    description: "Incoming receipts, outgoing deliveries, and internal transfers.",
    section: "operations",
    integrationStatus: "pending_tryton_phase_2_5",
    plannedTrytonDomains: ["stock.shipment.in", "stock.shipment.out", "stock.shipment.internal"],
  },
  {
    id: "projects",
    label: "Projects",
    href: "/projects",
    description: "Projects, tasks, effort tracking, and project profitability.",
    section: "operations",
    integrationStatus: "pending_tryton_phase_2_5",
    plannedTrytonDomains: ["project"],
  },
  {
    id: "timesheets",
    label: "Timesheets",
    href: "/timesheets",
    description: "Employee time tracking and work-line entries.",
    section: "operations",
    integrationStatus: "pending_tryton_phase_2_5",
    plannedTrytonDomains: ["timesheet"],
  },
  {
    id: "reports",
    label: "Reports",
    href: "/reports",
    description: "Financial statements, operational reports, and exports.",
    section: "system",
    integrationStatus: "pending_tryton_phase_2_5",
    plannedTrytonDomains: ["ir.action.report"],
  },
  {
    id: "administration",
    label: "Administration",
    href: "/administration",
    description: "Users, roles, company access, and data exchange.",
    section: "system",
    integrationStatus: "pending_tryton_phase_2_5",
    plannedTrytonDomains: ["res.user", "res.group", "user_role"],
  },
  {
    id: "settings",
    label: "Settings",
    href: "/settings",
    description: "Appearance, preferences, and platform integration status.",
    section: "system",
    integrationStatus: "ui_foundation_only",
    plannedTrytonDomains: ["Preferences", "UI Configuration"],
  },
] as const;

export function getNavItemByHref(pathname: string): NavItem | undefined {
  if (pathname === "/erp") {
    return ERP_NAVIGATION_ITEMS[0];
  }
  return ERP_NAVIGATION_ITEMS.find(
    (item) => item.href !== "/erp" && pathname.startsWith(item.href)
  );
}
