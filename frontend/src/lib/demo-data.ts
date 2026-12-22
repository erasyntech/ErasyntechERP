/**
 * Isolated Frontend Demo & Illustrative Data
 *
 * IMPORTANT:
 * - Kept strictly separate from production BFF API clients (`src/lib/bff-client.ts`).
 * - All pricing, usage metrics, quotations, invoices, and admin records here are
 *   illustrative frontend demo data only.
 * - Real ERP records and authentication continue to flow through the Python BFF
 *   and Tryton engine.
 */

export type MarketplaceCategory =
  | "Core Finance"
  | "Supply Chain"
  | "Commercial"
  | "Operations"
  | "People";

export interface MarketplaceModule {
  slug: string;
  name: string;
  category: MarketplaceCategory;
  trytonDomains: readonly string[];
  workspaceHref?: string;
  shortDescription: string;
  overview: string;
  keyCapabilities: readonly string[];
  benefits: readonly string[];
  features: readonly string[];
  illustrativeMonthlyUsd: number;
  includedInTiers: readonly ("Starter" | "Business" | "Professional" | "Enterprise")[];
  demoPreview: {
    headline: string;
    metrics: readonly { label: string; value: string; note: string }[];
    sampleColumns: readonly string[];
    sampleRows: readonly (readonly string[])[];
  };
}

export const MARKETPLACE_MODULES: readonly MarketplaceModule[] = [
  {
    slug: "inventory",
    name: "Inventory Management",
    category: "Supply Chain",
    trytonDomains: ["product", "stock", "stock_lot"],
    workspaceHref: "/inventory",
    shortDescription:
      "Multi-warehouse stock tracking, lot traceability, and automated reorder rules.",
    overview:
      "Manage products, storage locations, stock moves, and lot/serial traceability across multiple warehouses using Tryton's double-entry stock ledger.",
    keyCapabilities: [
      "Multi-warehouse & hierarchical bin locations",
      "Lot, batch, and serial number traceability",
      "Internal transfers, incoming receipts, and outgoing shipments",
      "Automated minimum stock & reorder point rules",
    ],
    benefits: [
      "Eliminates stockouts and manual spreadsheet reconciliation",
      "Full audit trail on every physical inventory movement",
      "Real-time valuation aligned with Accounting",
    ],
    features: [
      "Double-entry stock moves",
      "Barcode-ready SKU catalog",
      "Cycle counting & inventory adjustments",
      "FIFO / Average cost valuation",
    ],
    illustrativeMonthlyUsd: 29,
    includedInTiers: ["Starter", "Business", "Professional", "Enterprise"],
    demoPreview: {
      headline: "Warehouse & Stock Ledger Preview (Demo)",
      metrics: [
        { label: "Active SKUs", value: "1,240", note: "Demo preview" },
        { label: "Warehouses", value: "4", note: "Demo preview" },
        { label: "Pending Moves", value: "18", note: "Demo preview" },
      ],
      sampleColumns: ["SKU", "Product", "Location", "On Hand", "Status"],
      sampleRows: [
        ["SKU-1042", "Industrial Valve 2\"", "Dhaka Main WH", "340 pcs", "Optimal"],
        ["SKU-2088", "Packaging Carton L", "Chittagong Hub", "42 pcs", "Low Stock"],
        ["SKU-3110", "Copper Coil 10m", "Dhaka Main WH", "128 rolls", "Optimal"],
      ],
    },
  },
  {
    slug: "crm",
    name: "CRM",
    category: "Commercial",
    trytonDomains: ["party", "sale_opportunity"],
    workspaceHref: "/organization",
    shortDescription:
      "Lead capture, opportunity pipelines, and unified customer relationship history.",
    overview:
      "Centralize leads, accounts, contacts, and opportunity stages directly on top of Tryton's unified Party model so sales and finance share one source of truth.",
    keyCapabilities: [
      "Lead & opportunity pipeline management",
      "Unified customer & contact directory (Party)",
      "Activity logs, follow-up reminders, and conversion tracking",
      "Seamless handoff from won opportunity to Sales Quotation",
    ],
    benefits: [
      "Zero duplicate customer records between CRM and Accounting",
      "Clear visibility into win rates and pipeline velocity",
      "Faster quote turnaround for commercial teams",
    ],
    features: [
      "Kanban & list pipeline views",
      "Lead source attribution",
      "Customer interaction timeline",
      "Role-based territory visibility",
    ],
    illustrativeMonthlyUsd: 24,
    includedInTiers: ["Business", "Professional", "Enterprise"],
    demoPreview: {
      headline: "Commercial Pipeline Preview (Demo)",
      metrics: [
        { label: "Open Opportunities", value: "36", note: "Demo preview" },
        { label: "Win Rate", value: "34%", note: "Demo preview" },
        { label: "Follow-ups Today", value: "9", note: "Demo preview" },
      ],
      sampleColumns: ["Opportunity", "Account", "Stage", "Est. Value", "Owner"],
      sampleRows: [
        ["Annual Supply Contract", "Bengal Textiles Ltd", "Proposal", "$18,500", "A. Rahman"],
        ["Campus ERP Rollout", "Northview Academy", "Qualified", "$12,000", "S. Karim"],
        ["POS Terminal Refresh", "Metro Mart", "Negotiation", "$7,400", "N. Islam"],
      ],
    },
  },
  {
    slug: "sales",
    name: "Sales",
    category: "Commercial",
    trytonDomains: ["sale", "party"],
    workspaceHref: "/sales",
    shortDescription:
      "Quotations, sales orders, price lists, and automated invoicing workflows.",
    overview:
      "Streamline the complete quote-to-cash lifecycle with configurable price lists, multi-currency quotations, order confirmations, and linked deliveries.",
    keyCapabilities: [
      "Versioned quotations & one-click order confirmation",
      "Customer-specific price lists & discount rules",
      "Automated shipment and invoice generation",
      "Returns & credit note handling",
    ],
    benefits: [
      "Accelerates order-to-cash cycle times",
      "Prevents pricing errors with centralized rules",
      "Real-time visibility into unfulfilled orders",
    ],
    features: [
      "Multi-currency sales orders",
      "Tax & VAT rule integration",
      "Partial shipment & backorder tracking",
      "Customer statement linkage",
    ],
    illustrativeMonthlyUsd: 29,
    includedInTiers: ["Starter", "Business", "Professional", "Enterprise"],
    demoPreview: {
      headline: "Sales Order Queue Preview (Demo)",
      metrics: [
        { label: "Open Quotations", value: "24", note: "Demo preview" },
        { label: "Confirmed Orders", value: "58", note: "Demo preview" },
        { label: "Pending Shipment", value: "11", note: "Demo preview" },
      ],
      sampleColumns: ["Order #", "Customer", "Date", "Total", "State"],
      sampleRows: [
        ["SO-2026-0412", "Apex Distributors", "2026-12-03", "$4,820.00", "Processing"],
        ["SO-2026-0411", "Delta Retail Co.", "2026-12-02", "$1,950.00", "Confirmed"],
        ["SO-2026-0410", "Greenfield Agro", "2026-12-01", "$8,300.00", "Quotation"],
      ],
    },
  },
  {
    slug: "purchase",
    name: "Purchase",
    category: "Supply Chain",
    trytonDomains: ["purchase", "party"],
    workspaceHref: "/purchase",
    shortDescription:
      "Supplier management, purchase requisitions, RFQs, and 3-way invoice matching.",
    overview:
      "Control procurement spend with structured supplier catalogs, request-for-quotation comparisons, approval workflows, and automated goods-receipt matching.",
    keyCapabilities: [
      "Purchase requests & RFQ management",
      "Supplier price lists & lead-time tracking",
      "Purchase order approvals & receipt matching",
      "Vendor bill verification with Accounting",
    ],
    benefits: [
      "Reduces maverick spending and duplicate orders",
      "Improves supplier on-time delivery tracking",
      "Simplifies 3-way matching for finance teams",
    ],
    features: [
      "Automated PO from stock rules",
      "Multi-currency vendor bills",
      "Supplier performance overview",
      "Return-to-vendor workflows",
    ],
    illustrativeMonthlyUsd: 29,
    includedInTiers: ["Business", "Professional", "Enterprise"],
    demoPreview: {
      headline: "Procurement Queue Preview (Demo)",
      metrics: [
        { label: "Pending RFQs", value: "14", note: "Demo preview" },
        { label: "Active POs", value: "31", note: "Demo preview" },
        { label: "Awaiting Receipt", value: "7", note: "Demo preview" },
      ],
      sampleColumns: ["PO #", "Supplier", "Expected", "Amount", "State"],
      sampleRows: [
        ["PO-2026-0198", "Pacific Polymers", "2026-12-08", "$6,400.00", "Confirmed"],
        ["PO-2026-0197", "Sino Hardware Ltd", "2026-12-06", "$2,150.00", "In Transit"],
        ["PO-2026-0196", "Bengal Logistics", "2026-12-10", "$980.00", "Draft"],
      ],
    },
  },
  {
    slug: "accounting",
    name: "Accounting",
    category: "Core Finance",
    trytonDomains: ["account", "account_invoice", "account_payment", "bank"],
    workspaceHref: "/accounting",
    shortDescription:
      "General ledger, chart of accounts, AP/AR, bank reconciliation, and tax reporting.",
    overview:
      "Run compliant multi-company financial accounting with configurable charts of accounts, fiscal periods, automated journal entries, and regional tax support.",
    keyCapabilities: [
      "Configurable Chart of Accounts & Fiscal Years",
      "Accounts Receivable, Accounts Payable & Invoicing",
      "Bank statement import & payment reconciliation",
      "Configurable VAT/Tax rules (Bangladesh & International)",
    ],
    benefits: [
      "Audit-ready general ledger backed by Tryton",
      "Real-time trial balance, P&L, and balance sheet",
      "Eliminates manual journal re-entry from Sales & Purchase",
    ],
    features: [
      "Multi-currency revaluation",
      "Analytic / cost-center accounting",
      "Payment terms & dunning",
      "Period closing locks",
    ],
    illustrativeMonthlyUsd: 39,
    includedInTiers: ["Starter", "Business", "Professional", "Enterprise"],
    demoPreview: {
      headline: "Financial Ledger Preview (Demo)",
      metrics: [
        { label: "Open Invoices", value: "42", note: "Demo preview" },
        { label: "Unreconciled Lines", value: "6", note: "Demo preview" },
        { label: "Fiscal Period", value: "Dec 2026", note: "Demo preview" },
      ],
      sampleColumns: ["Invoice #", "Party", "Due Date", "Amount", "Status"],
      sampleRows: [
        ["INV-2026-0881", "Apex Distributors", "2026-12-15", "$4,820.00", "Posted"],
        ["BILL-2026-0304", "Pacific Polymers", "2026-12-12", "$6,400.00", "Validated"],
        ["INV-2026-0880", "Metro Mart", "2026-11-30", "$1,290.00", "Paid"],
      ],
    },
  },
  {
    slug: "manufacturing",
    name: "Manufacturing",
    category: "Operations",
    trytonDomains: ["production", "production_routing"],
    workspaceHref: "/manufacturing",
    shortDescription:
      "Bills of material, production orders, work centers, and material consumption.",
    overview:
      "Plan and execute production runs with multi-level Bills of Material, routings, work-center capacity tracking, and automatic raw-material stock consumption.",
    keyCapabilities: [
      "Multi-level Bills of Material (BOM)",
      "Production orders & work-center routing",
      "Raw material reservation & scrap tracking",
      "Finished goods cost roll-up",
    ],
    benefits: [
      "Accurate unit production costing",
      "Prevents shop-floor material shortages",
      "Full traceability from raw lot to finished batch",
    ],
    features: [
      "BOM versioning",
      "Work-order scheduling",
      "By-product & waste tracking",
      "Stock & Accounting integration",
    ],
    illustrativeMonthlyUsd: 49,
    includedInTiers: ["Professional", "Enterprise"],
    demoPreview: {
      headline: "Production Floor Preview (Demo)",
      metrics: [
        { label: "Active Work Orders", value: "12", note: "Demo preview" },
        { label: "BOM Templates", value: "48", note: "Demo preview" },
        { label: "On-Schedule", value: "91%", note: "Demo preview" },
      ],
      sampleColumns: ["MO #", "Product", "Qty", "Work Center", "State"],
      sampleRows: [
        ["MO-2026-0091", "Assembly Unit A1", "250 pcs", "Line 2", "Running"],
        ["MO-2026-0090", "Steel Frame Kit", "100 pcs", "Welding Bay", "Assigned"],
        ["MO-2026-0089", "Control Panel V3", "50 pcs", "QA Bench", "Done"],
      ],
    },
  },
  {
    slug: "hr",
    name: "HR",
    category: "People",
    trytonDomains: ["company", "party", "staff"],
    workspaceHref: "/organization",
    shortDescription:
      "Employee records, departments, leave tracking, and organizational hierarchy.",
    overview:
      "Maintain structured employee profiles, reporting lines, contracts, leave balances, and attendance policies in a single tenant-isolated directory.",
    keyCapabilities: [
      "Employee directory & org-chart hierarchy",
      "Department, designation & contract tracking",
      "Leave requests & approval workflows",
      "Document & onboarding checklists",
    ],
    benefits: [
      "Centralizes workforce data across branches",
      "Streamlines leave & attendance approvals",
      "Connects directly with Timesheets",
    ],
    features: [
      "Role-based HR privacy controls",
      "Configurable leave policies",
      "Holiday calendars",
      "Employee self-service foundation",
    ],
    illustrativeMonthlyUsd: 24,
    includedInTiers: ["Business", "Professional", "Enterprise"],
    demoPreview: {
      headline: "Workforce Directory Preview (Demo)",
      metrics: [
        { label: "Active Employees", value: "84", note: "Demo preview" },
        { label: "Pending Leaves", value: "5", note: "Demo preview" },
        { label: "Departments", value: "7", note: "Demo preview" },
      ],
      sampleColumns: ["Employee", "Department", "Role", "Location", "Status"],
      sampleRows: [
        ["Farhana Yasmin", "Finance", "Senior Accountant", "Dhaka HQ", "Active"],
        ["Tariqul Islam", "Operations", "Plant Supervisor", "Gazipur", "Active"],
        ["Nadia Chowdhury", "Sales", "Account Executive", "Dhaka HQ", "On Leave"],
      ],
    },
  },
  {
    slug: "pos",
    name: "POS",
    category: "Commercial",
    trytonDomains: ["sale", "stock", "account_payment"],
    workspaceHref: "/sales",
    shortDescription:
      "Fast retail checkout, cash register sessions, receipts, and real-time stock sync.",
    overview:
      "Equip retail counters and outlets with a responsive point-of-sale interface that syncs every sale, return, and cash-drawer shift directly with Inventory and Accounting.",
    keyCapabilities: [
      "Barcode & quick-tile checkout interface",
      "Cash, card, and mobile-wallet tender splits",
      "Shift open/close & cash-drawer reconciliation",
      "Automatic stock deduction & end-of-day posting",
    ],
    benefits: [
      "Instant inventory accuracy across store & warehouse",
      "Faster checkout with minimal cashier training",
      "Eliminates manual end-of-day sales entry",
    ],
    features: [
      "Multi-outlet register management",
      "Thermal & PDF receipt templates",
      "Customer loyalty lookup",
      "Discount & manager override controls",
    ],
    illustrativeMonthlyUsd: 29,
    includedInTiers: ["Business", "Professional", "Enterprise"],
    demoPreview: {
      headline: "Retail Counter Preview (Demo)",
      metrics: [
        { label: "Active Registers", value: "6", note: "Demo preview" },
        { label: "Open Shifts", value: "4", note: "Demo preview" },
        { label: "Avg Basket Items", value: "4.2", note: "Demo preview" },
      ],
      sampleColumns: ["Register", "Outlet", "Cashier", "Shift State", "Sync"],
      sampleRows: [
        ["POS-01", "Dhanmondi Flagship", "R. Hasan", "Open", "Synced"],
        ["POS-02", "Banani Express", "M. Akter", "Open", "Synced"],
        ["POS-03", "Uttara Store", "T. Ahmed", "Closed", "Reconciled"],
      ],
    },
  },
  {
    slug: "projects",
    name: "Projects",
    category: "Operations",
    trytonDomains: ["project", "project_revenue"],
    workspaceHref: "/projects",
    shortDescription:
      "Work breakdown structures, milestones, task budgets, and project profitability.",
    overview:
      "Plan client engagements and internal initiatives with hierarchical tasks, milestone billing, effort budgets, and real-time cost-vs-revenue tracking.",
    keyCapabilities: [
      "Hierarchical projects, phases & tasks",
      "Planned vs actual effort & budget tracking",
      "Milestone-based & time-and-materials invoicing",
      "Project profitability & margin analysis",
    ],
    benefits: [
      "Keeps delivery teams aligned on scope and deadlines",
      "Prevents unbilled hours and budget overruns",
      "Connects project execution directly to finance",
    ],
    features: [
      "Task status & assignee tracking",
      "Timesheet cost allocation",
      "Client portal visibility",
      "Cross-project resource load view",
    ],
    illustrativeMonthlyUsd: 24,
    includedInTiers: ["Business", "Professional", "Enterprise"],
    demoPreview: {
      headline: "Project Portfolio Preview (Demo)",
      metrics: [
        { label: "Active Projects", value: "11", note: "Demo preview" },
        { label: "On Budget", value: "9", note: "Demo preview" },
        { label: "Milestones Due", value: "4", note: "Demo preview" },
      ],
      sampleColumns: ["Project", "Client", "Progress", "Budget Used", "Status"],
      sampleRows: [
        ["ERP Migration Ph.1", "Northview Academy", "72%", "68%", "On Track"],
        ["Warehouse Automation", "Apex Distributors", "45%", "52%", "At Risk"],
        ["Annual Audit Prep", "Internal Finance", "90%", "84%", "On Track"],
      ],
    },
  },
  {
    slug: "timesheets",
    name: "Timesheets",
    category: "Operations",
    trytonDomains: ["timesheet", "project"],
    workspaceHref: "/timesheets",
    shortDescription:
      "Weekly time entry, billable vs non-billable tracking, and manager approvals.",
    overview:
      "Capture accurate employee work lines against projects, tasks, and cost centers with weekly grids, approval workflows, and direct feed into billing.",
    keyCapabilities: [
      "Daily & weekly timesheet entry grids",
      "Billable vs non-billable hour classification",
      "Manager review & approval workflows",
      "Automatic cost & revenue attribution on Projects",
    ],
    benefits: [
      "Accurate client billing for service organizations",
      "Clear utilization metrics across teams",
      "Zero duplicate entry between HR and Projects",
    ],
    features: [
      "Project & task quick-pick",
      "Overtime & holiday rules",
      "Locked approved periods",
      "CSV & accounting export",
    ],
    illustrativeMonthlyUsd: 19,
    includedInTiers: ["Starter", "Business", "Professional", "Enterprise"],
    demoPreview: {
      headline: "Weekly Timesheet Summary Preview (Demo)",
      metrics: [
        { label: "Logged This Week", value: "1,420 hrs", note: "Demo preview" },
        { label: "Pending Approval", value: "9 sheets", note: "Demo preview" },
        { label: "Billable Ratio", value: "78%", note: "Demo preview" },
      ],
      sampleColumns: ["Employee", "Week", "Hours", "Billable", "Status"],
      sampleRows: [
        ["S. Karim", "2026-W49", "40.0 h", "34.0 h", "Approved"],
        ["A. Rahman", "2026-W49", "42.5 h", "38.0 h", "Submitted"],
        ["M. Hossain", "2026-W49", "36.0 h", "28.0 h", "Draft"],
      ],
    },
  },
];

export interface PricingTier {
  id: "starter" | "business" | "professional" | "enterprise";
  name: "Starter" | "Business" | "Professional" | "Enterprise";
  tagline: string;
  highlighted?: boolean;
  illustrativeMonthlyUsd: number | null;
  illustrativeYearlyUsd: number | null;
  userLimitLabel: string;
  storageLimitLabel: string;
  companyLimitLabel: string;
  includedModules: readonly string[];
  highlights: readonly string[];
  ctaLabel: string;
}

export const PRICING_TIERS: readonly PricingTier[] = [
  {
    id: "starter",
    name: "Starter",
    tagline: "Essential finance, sales, and inventory for growing teams.",
    illustrativeMonthlyUsd: 79,
    illustrativeYearlyUsd: 65,
    userLimitLabel: "Up to 10 users",
    storageLimitLabel: "25 GB database & attachments",
    companyLimitLabel: "1 legal entity",
    includedModules: ["Accounting", "Sales", "Inventory Management", "Timesheets"],
    highlights: [
      "Dedicated isolated tenant database",
      "Standard email support",
      "English (en-US) & Bangla (bn-BD) UI",
      "Optional module add-ons available",
    ],
    ctaLabel: "Start Demo Onboarding",
  },
  {
    id: "business",
    name: "Business",
    tagline: "Full commercial & operational suite for multi-department companies.",
    highlighted: true,
    illustrativeMonthlyUsd: 199,
    illustrativeYearlyUsd: 165,
    userLimitLabel: "Up to 35 users",
    storageLimitLabel: "100 GB database & attachments",
    companyLimitLabel: "Up to 3 legal entities",
    includedModules: [
      "Accounting",
      "Sales",
      "Purchase",
      "Inventory Management",
      "CRM",
      "HR",
      "POS",
      "Projects",
      "Timesheets",
    ],
    highlights: [
      "Dedicated isolated tenant database",
      "Multi-warehouse & multi-currency",
      "Priority support & onboarding",
      "Role-based access control",
    ],
    ctaLabel: "Choose Business (Demo)",
  },
  {
    id: "professional",
    name: "Professional",
    tagline: "Complete ERP with Manufacturing, Projects, and advanced controls.",
    illustrativeMonthlyUsd: 399,
    illustrativeYearlyUsd: 335,
    userLimitLabel: "Up to 100 users",
    storageLimitLabel: "500 GB database & attachments",
    companyLimitLabel: "Up to 10 legal entities",
    includedModules: [
      "All 10 Marketplace Modules Included",
      "Manufacturing (BOM & Work Orders)",
      "Projects & Timesheets",
    ],
    highlights: [
      "Dedicated isolated tenant database",
      "Custom report templates",
      "API & BFF webhook readiness",
      "Dedicated solution specialist",
    ],
    ctaLabel: "Choose Professional (Demo)",
  },
  {
    id: "enterprise",
    name: "Enterprise",
    tagline: "Custom-tailored modules, SLAs, and dedicated infrastructure options.",
    illustrativeMonthlyUsd: null,
    illustrativeYearlyUsd: null,
    userLimitLabel: "Unlimited users",
    storageLimitLabel: "Custom storage & retention",
    companyLimitLabel: "Unlimited legal entities",
    includedModules: [
      "All 10 Marketplace Modules",
      "Custom Module Development",
      "Dedicated Account Engineering",
    ],
    highlights: [
      "Custom SLA & compliance review",
      "Dedicated database & deployment topology",
      "Custom ERP integrations",
      "24/7 enterprise support",
    ],
    ctaLabel: "Request Custom Quote",
  },
];

export interface IndustryProfile {
  id: string;
  name: string;
  summary: string;
  recommendedTier: "Starter" | "Business" | "Professional";
  recommendedModules: readonly string[];
}

export const TARGET_INDUSTRIES: readonly IndustryProfile[] = [
  {
    id: "manufacturing",
    name: "Manufacturing",
    summary: "Production orders, multi-level BOMs, procurement, and lot-tracked stock.",
    recommendedTier: "Professional",
    recommendedModules: ["Manufacturing", "Inventory Management", "Purchase", "Accounting", "Sales"],
  },
  {
    id: "education",
    name: "Education",
    summary: "Fee billing, institutional accounting, HR, and asset tracking.",
    recommendedTier: "Business",
    recommendedModules: ["Accounting", "HR", "Projects", "Inventory Management"],
  },
  {
    id: "retail",
    name: "Retail and Trading",
    summary: "Multi-outlet POS, fast stock replenishment, supplier orders, and VAT billing.",
    recommendedTier: "Business",
    recommendedModules: ["POS", "Inventory Management", "Sales", "Purchase", "Accounting"],
  },
  {
    id: "ngo",
    name: "NGO and Non-profit",
    summary: "Grant-aligned project budgets, fund accounting, timesheets, and HR.",
    recommendedTier: "Business",
    recommendedModules: ["Projects", "Accounting", "Timesheets", "HR", "Purchase"],
  },
  {
    id: "services",
    name: "Services",
    summary: "CRM pipeline, project delivery, billable timesheets, and client invoicing.",
    recommendedTier: "Business",
    recommendedModules: ["CRM", "Projects", "Timesheets", "Sales", "Accounting"],
  },
  {
    id: "general",
    name: "General Business",
    summary: "Core financial ledger, sales invoicing, and inventory control.",
    recommendedTier: "Starter",
    recommendedModules: ["Accounting", "Sales", "Inventory Management", "Timesheets"],
  },
];

export interface DemoBillingInvoice {
  id: string;
  period: string;
  plan: string;
  amountUsd: string;
  status: "Illustrative Paid" | "Illustrative Pending";
  issuedDate: string;
}

export const DEMO_BILLING_HISTORY: readonly DemoBillingInvoice[] = [
  {
    id: "SUB-DEMO-2026-12",
    period: "Dec 2026",
    plan: "Business Plan (Illustrative)",
    amountUsd: "$199.00",
    status: "Illustrative Pending",
    issuedDate: "2026-12-01",
  },
  {
    id: "SUB-DEMO-2026-11",
    period: "Nov 2026",
    plan: "Business Plan (Illustrative)",
    amountUsd: "$199.00",
    status: "Illustrative Paid",
    issuedDate: "2026-11-01",
  },
  {
    id: "SUB-DEMO-2026-10",
    period: "Oct 2026",
    plan: "Business Plan + Manufacturing Add-on (Illustrative)",
    amountUsd: "$248.00",
    status: "Illustrative Paid",
    issuedDate: "2026-10-01",
  },
];

export interface DemoTeamMember {
  id: string;
  name: string;
  email: string;
  role: "Tenant Admin" | "Finance Manager" | "Operations User" | "Viewer";
  status: "Active" | "Invited (Demo)";
}

export const DEMO_TEAM_MEMBERS: readonly DemoTeamMember[] = [
  {
    id: "usr-1",
    name: "Admin Operator",
    email: "admin@erasyntech.local",
    role: "Tenant Admin",
    status: "Active",
  },
  {
    id: "usr-2",
    name: "Farhana Yasmin",
    email: "finance@demo-tenant.local",
    role: "Finance Manager",
    status: "Active",
  },
  {
    id: "usr-3",
    name: "Tariqul Islam",
    email: "ops@demo-tenant.local",
    role: "Operations User",
    status: "Invited (Demo)",
  },
];

export interface CustomServiceRequest {
  id: string;
  title: string;
  shortDescription: string;
  industry: string;
  targetModule: string;
  requirements: string;
  priority: "Standard" | "High" | "Critical";
  status:
    | "Requirements reviewed"
    | "Quotation available"
    | "Development in progress"
    | "Ready for review"
    | "Completed";
  submittedAt: string;
  updatedAt: string;
  quotation?: {
    estimatedCostUsd: string;
    estimatedWeeks: number;
    scopeSummary: string;
    includedServices: readonly string[];
    approvedDemo?: boolean;
    paymentStatus: "Demonstration only — no real payment is taken";
  };
  milestones?: readonly {
    label: string;
    status: "Completed" | "In Progress" | "Pending";
  }[];
}

export const INITIAL_CUSTOM_SERVICE_REQUESTS: readonly CustomServiceRequest[] = [
  {
    id: "req-1",
    title: "Bangladesh VAT Invoice Template (Mushak-6.3)",
    shortDescription:
      "Bilingual tax invoice layout formatted for local VAT compliance.",
    industry: "Retail and Trading",
    targetModule: "Accounting",
    requirements:
      "Generate compliant Mushak-6.3 tax invoice PDF reports from customer invoices with English and Bangla headers.",
    priority: "High",
    status: "Quotation available",
    submittedAt: "2026-11-28",
    updatedAt: "2026-12-03",
    quotation: {
      estimatedCostUsd: "$1,450.00 (Demo)",
      estimatedWeeks: 3,
      scopeSummary:
        "Custom bilingual VAT invoice layout, tax field configuration, and PDF export setup.",
      includedServices: [
        "Requirements & compliance review",
        "Custom invoice template design",
        "User acceptance testing & rollout",
      ],
      approvedDemo: false,
      paymentStatus: "Demonstration only — no real payment is taken",
    },
    milestones: [
      { label: "Requirements reviewed", status: "Completed" },
      { label: "Quotation available", status: "Completed" },
      { label: "Development in progress", status: "Pending" },
      { label: "Ready for review", status: "Pending" },
    ],
  },
  {
    id: "req-2",
    title: "Dye-Batch Quality Checkpoints",
    shortDescription:
      "Add a quality approval step before finished goods enter stock.",
    industry: "Manufacturing",
    targetModule: "Manufacturing",
    requirements:
      "Require shade verification sign-off before moving finished garments from production to the main warehouse.",
    priority: "Standard",
    status: "Development in progress",
    submittedAt: "2026-11-15",
    updatedAt: "2026-12-02",
    quotation: {
      estimatedCostUsd: "$2,200.00 (Demo)",
      estimatedWeeks: 4,
      scopeSummary:
        "Production quality checkpoint workflow and batch lot status tracking.",
      includedServices: [
        "Workflow design & approval setup",
        "Batch quality status tracking",
        "Team training & verification",
      ],
      approvedDemo: true,
      paymentStatus: "Demonstration only — no real payment is taken",
    },
    milestones: [
      { label: "Requirements reviewed", status: "Completed" },
      { label: "Quotation available", status: "Completed" },
      { label: "Development in progress", status: "In Progress" },
      { label: "Ready for review", status: "Pending" },
    ],
  },
  {
    id: "req-3",
    title: "Monthly Branch Sales Summary Export",
    shortDescription:
      "Consolidated branch-by-branch sales summary for finance review.",
    industry: "General Business",
    targetModule: "Reports",
    requirements:
      "Provide a one-click monthly sales breakdown grouped by branch and product category.",
    priority: "Standard",
    status: "Completed",
    submittedAt: "2026-10-20",
    updatedAt: "2026-11-18",
    quotation: {
      estimatedCostUsd: "$850.00 (Demo)",
      estimatedWeeks: 2,
      scopeSummary: "Branch sales summary report and spreadsheet export.",
      includedServices: [
        "Report layout setup",
        "Branch grouping & filtering",
        "Final review & activation",
      ],
      approvedDemo: true,
      paymentStatus: "Demonstration only — no real payment is taken",
    },
    milestones: [
      { label: "Requirements reviewed", status: "Completed" },
      { label: "Quotation available", status: "Completed" },
      { label: "Development in progress", status: "Completed" },
      { label: "Ready for review", status: "Completed" },
    ],
  },
];

export const PORTAL_SUBSCRIPTION_DEMO = {
  planName: "Business Plan",
  status: "Active (Demo)" as const,
  billingCycle: "Monthly ($199/mo Illustrative)",
  nextRenewalDate: "2027-01-01 (Demo)",
  userLimit: 35,
  storageUsedGb: 14.2,
  storageLimitGb: 100,
  legalEntitiesUsed: 1,
  legalEntitiesLimit: 3,
} as const;

export const PORTAL_MODULE_METRICS_DEMO: Record<string, string> = {
  inventory: "1,240 SKUs · 4 Warehouses (Demo)",
  crm: "36 Open Opportunities (Demo)",
  sales: "58 Confirmed Orders (Demo)",
  purchase: "31 Active POs (Demo)",
  accounting: "42 Open Invoices (Demo)",
  hr: "84 Active Employees (Demo)",
  timesheets: "1,420 hrs Logged (Demo)",
};

export interface DemoOperationalTask {
  id: string;
  category: "Approval" | "Low Stock" | "Operations" | "System";
  title: string;
  detail: string;
  module: string;
  href: string;
  severity: "info" | "warning" | "neutral";
}

export const ERP_DEMO_TASKS: readonly DemoOperationalTask[] = [
  {
    id: "task-1",
    category: "Approval",
    title: "3 Purchase Orders awaiting manager approval (Demo)",
    detail: "Total illustrative value $9,530 across 2 suppliers.",
    module: "Purchase",
    href: "/purchase",
    severity: "warning",
  },
  {
    id: "task-2",
    category: "Low Stock",
    title: "Packaging Carton L below reorder point (Demo)",
    detail: "Chittagong Hub has 42 pcs remaining (min: 100 pcs).",
    module: "Inventory",
    href: "/inventory",
    severity: "warning",
  },
  {
    id: "task-3",
    category: "Operations",
    title: "6 bank statement lines ready for reconciliation (Demo)",
    detail: "December 2026 fiscal period open in Accounting.",
    module: "Accounting",
    href: "/accounting",
    severity: "info",
  },
];

export interface DemoBusinessTransaction {
  id: string;
  reference: string;
  module: "Sales" | "Purchase" | "Accounting" | "Inventory";
  party: string;
  amount: string;
  status: string;
  date: string;
}

export const ERP_DEMO_TRANSACTIONS: readonly DemoBusinessTransaction[] = [
  {
    id: "tx-1",
    reference: "SO-2026-0412",
    module: "Sales",
    party: "Apex Distributors",
    amount: "$4,820.00",
    status: "Processing (Demo)",
    date: "2026-12-03",
  },
  {
    id: "tx-2",
    reference: "PO-2026-0198",
    module: "Purchase",
    party: "Pacific Polymers",
    amount: "$6,400.00",
    status: "Confirmed (Demo)",
    date: "2026-12-03",
  },
  {
    id: "tx-3",
    reference: "INV-2026-0881",
    module: "Accounting",
    party: "Apex Distributors",
    amount: "$4,820.00",
    status: "Posted (Demo)",
    date: "2026-12-02",
  },
  {
    id: "tx-4",
    reference: "MOV-2026-1104",
    module: "Inventory",
    party: "Dhaka Main WH → Chittagong",
    amount: "120 units",
    status: "In Transit (Demo)",
    date: "2026-12-01",
  },
];

export interface DemoActivityEvent {
  id: string;
  description: string;
  module: string;
  timestamp: string;
  status: "Completed (Demo)" | "Pending (Demo)" | "Info";
}

export const ERP_DEMO_ACTIVITY: readonly DemoActivityEvent[] = [
  {
    id: "act-1",
    description: "Sales Order SO-2026-0412 confirmed for Apex Distributors",
    module: "Sales",
    timestamp: "Today, 14:20",
    status: "Completed (Demo)",
  },
  {
    id: "act-2",
    description: "Supplier PO-2026-0198 submitted for manager review",
    module: "Purchase",
    timestamp: "Today, 11:05",
    status: "Pending (Demo)",
  },
  {
    id: "act-3",
    description: "Invoice INV-2026-0881 posted to General Ledger",
    module: "Accounting",
    timestamp: "Yesterday, 17:40",
    status: "Completed (Demo)",
  },
  {
    id: "act-4",
    description: "Stock transfer MOV-2026-1104 dispatched from Dhaka Main WH",
    module: "Inventory",
    timestamp: "Yesterday, 09:15",
    status: "Info",
  },
];
