import type { NavGroupId } from "@/types/erp";

export interface ModuleMetricPreview {
  readonly label: string;
  readonly demoValue: string;
  readonly bffCountKey?:
    | "parties"
    | "products"
    | "invoices"
    | "sales"
    | "purchases"
    | "warehouses"
    | "productions"
    | "projects";
}

export interface ModuleDashboardConfig {
  readonly id: Exclude<NavGroupId, "dashboard" | "settings">;
  readonly subtitle: string;
  readonly isPurchasedDemo: boolean;
  readonly metrics: readonly ModuleMetricPreview[];
  readonly focusAreas: readonly {
    readonly title: string;
    readonly detail: string;
  }[];
  readonly quickActionLabel?: string;
}

export const ERP_MODULE_DASHBOARDS: Record<
  Exclude<NavGroupId, "dashboard" | "settings">,
  ModuleDashboardConfig
> = {
  organization: {
    id: "organization",
    subtitle:
      "Company structure, legal entities, partners, and unified party directory.",
    isPurchasedDemo: true,
    metrics: [
      { label: "Total Parties", demoValue: "148 (Demo)", bffCountKey: "parties" },
      { label: "Legal Entities", demoValue: "1 Active (Demo)" },
      { label: "Countries & Currencies", demoValue: "BDT / USD" },
    ],
    focusAreas: [
      {
        title: "Company Structure",
        detail: "Multi-company hierarchy with isolated tenant boundaries.",
      },
      {
        title: "Unified Party Directory",
        detail: "Shared customer, supplier, and employee party records.",
      },
    ],
  },
  accounting: {
    id: "accounting",
    subtitle:
      "General ledger, chart of accounts, journal activity, invoices, and bank reconciliation.",
    isPurchasedDemo: true,
    metrics: [
      {
        label: "Open Invoices",
        demoValue: "42 (Demo)",
        bffCountKey: "invoices",
      },
      { label: "Fiscal Period", demoValue: "Dec 2026 (Demo)" },
      { label: "Unreconciled Lines", demoValue: "6 Lines (Demo)" },
    ],
    focusAreas: [
      {
        title: "Accounts & Ledger",
        detail: "Double-entry chart of accounts and period closing locks.",
      },
      {
        title: "Journal & Tax Activity",
        detail: "Automated invoice posting and configurable VAT/tax rules.",
      },
    ],
  },
  sales: {
    id: "sales",
    subtitle:
      "Customer quotations, confirmed sales orders, pricing rules, and commercial performance.",
    isPurchasedDemo: true,
    metrics: [
      { label: "Sales Orders", demoValue: "58 (Demo)", bffCountKey: "sales" },
      { label: "Open Quotations", demoValue: "24 (Demo)" },
      { label: "Pending Fulfillment", demoValue: "11 Orders (Demo)" },
    ],
    focusAreas: [
      {
        title: "Customers & Price Lists",
        detail: "Customer-specific commercial terms and discount policies.",
      },
      {
        title: "Order-to-Cash Flow",
        detail: "Quotation versioning, order confirmation, and invoice linkage.",
      },
    ],
  },
  purchase: {
    id: "purchase",
    subtitle:
      "Supplier catalogs, purchase requisitions, purchase orders, and procurement activity.",
    isPurchasedDemo: true,
    metrics: [
      {
        label: "Purchase Orders",
        demoValue: "31 (Demo)",
        bffCountKey: "purchases",
      },
      { label: "Pending RFQs", demoValue: "14 (Demo)" },
      { label: "Awaiting Approval", demoValue: "3 POs (Demo)" },
    ],
    focusAreas: [
      {
        title: "Suppliers & RFQs",
        detail: "Vendor lead-time tracking and quotation comparisons.",
      },
      {
        title: "Procurement Approvals",
        detail: "Purchase order authorization and goods-receipt matching.",
      },
    ],
  },
  inventory: {
    id: "inventory",
    subtitle:
      "Multi-warehouse stock overview, storage locations, stock movements, and reorder rules.",
    isPurchasedDemo: true,
    metrics: [
      {
        label: "Catalog Products",
        demoValue: "1,240 SKUs (Demo)",
        bffCountKey: "products",
      },
      {
        label: "Warehouses",
        demoValue: "4 Sites (Demo)",
        bffCountKey: "warehouses",
      },
      { label: "Reorder Alerts", demoValue: "1 Low Stock (Demo)" },
    ],
    focusAreas: [
      {
        title: "Warehouses & Locations",
        detail: "Hierarchical bins, lot/serial numbers, and stock valuation.",
      },
      {
        title: "Stock Movements & Reorder",
        detail: "Double-entry stock moves and minimum stock rules.",
      },
    ],
  },
  manufacturing: {
    id: "manufacturing",
    subtitle:
      "Production overview, bills of material, active work orders, and shop-floor status.",
    isPurchasedDemo: false,
    metrics: [
      {
        label: "Production Orders",
        demoValue: "12 Active (Demo)",
        bffCountKey: "productions",
      },
      { label: "BOM Templates", demoValue: "48 (Demo)" },
      { label: "On-Schedule Rate", demoValue: "91% (Demo)" },
    ],
    focusAreas: [
      {
        title: "Production & Routings",
        detail: "Multi-level BOMs, work centers, and raw material reservation.",
      },
      {
        title: "Work Order Status",
        detail: "Track running, assigned, and completed manufacturing batches.",
      },
    ],
  },
  shipment: {
    id: "shipment",
    subtitle:
      "Incoming supplier receipts, outgoing customer deliveries, and internal warehouse transfers.",
    isPurchasedDemo: false,
    metrics: [
      { label: "Outgoing Deliveries", demoValue: "16 Pending (Demo)" },
      { label: "Incoming Receipts", demoValue: "7 Scheduled (Demo)" },
      { label: "Internal Transfers", demoValue: "4 In Transit (Demo)" },
    ],
    focusAreas: [
      {
        title: "Delivery & Dispatch",
        detail: "Packing lists, carrier tracking, and partial delivery splits.",
      },
      {
        title: "Receiving & Transfers",
        detail: "Dock-to-stock intake and inter-branch warehouse transfers.",
      },
    ],
  },
  projects: {
    id: "projects",
    subtitle:
      "Project portfolio, milestone tracking, task progress, and project profitability.",
    isPurchasedDemo: true,
    metrics: [
      {
        label: "Active Projects",
        demoValue: "11 (Demo)",
        bffCountKey: "projects",
      },
      { label: "On Budget", demoValue: "9 Projects (Demo)" },
      { label: "Milestones Due", demoValue: "4 This Week (Demo)" },
    ],
    focusAreas: [
      {
        title: "Project List & Milestones",
        detail: "Work breakdown structures, phases, and deliverable deadlines.",
      },
      {
        title: "Tasks & Progress",
        detail: "Planned vs actual effort and milestone billing readiness.",
      },
    ],
  },
  timesheets: {
    id: "timesheets",
    subtitle:
      "Employee time entries, billable vs non-billable hours, and weekly approval status.",
    isPurchasedDemo: true,
    metrics: [
      { label: "Logged This Week", demoValue: "1,420 hrs (Demo)" },
      { label: "Pending Approval", demoValue: "9 Sheets (Demo)" },
      { label: "Billable Ratio", demoValue: "78% (Demo)" },
    ],
    focusAreas: [
      {
        title: "Time Entries",
        detail: "Daily and weekly work-line capture linked to project tasks.",
      },
      {
        title: "Approvals & Utilization",
        detail: "Manager review locks and employee hour summaries.",
      },
    ],
  },
  reports: {
    id: "reports",
    subtitle:
      "Available financial statements, operational reports, and exportable Tryton report templates.",
    isPurchasedDemo: true,
    metrics: [
      { label: "Report Templates", demoValue: "18 Available (Demo)" },
      { label: "Report Categories", demoValue: "4 Domains (Demo)" },
      { label: "Export Formats", demoValue: "PDF / CSV" },
    ],
    focusAreas: [
      {
        title: "Financial & Tax Reports",
        detail: "Trial balance, P&L, balance sheet, and VAT summaries.",
      },
      {
        title: "Operational Summaries",
        detail: "Stock valuation, order backlog, and project margin exports.",
      },
    ],
  },
  administration: {
    id: "administration",
    subtitle:
      "Tenant users, role-based access groups, permissions, and security audit controls.",
    isPurchasedDemo: true,
    metrics: [
      { label: "Workspace Users", demoValue: "3 Active (Demo)" },
      { label: "Access Roles", demoValue: "4 Roles (Demo)" },
      { label: "Auth Boundary", demoValue: "BFF + RBAC" },
    ],
    focusAreas: [
      {
        title: "Users & Roles",
        detail: "Manage Tryton user accounts (`res.user`) and role groups.",
      },
      {
        title: "Permissions & Access",
        detail: "Server-side company isolation and model-level access rules.",
      },
    ],
  },
};
