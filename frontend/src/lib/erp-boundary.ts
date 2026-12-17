import type {
  DashboardKpiSlot,
  NotificationItem,
  SessionUiState,
} from "@/types/erp";

/**
 * Clean Phase 1 boundary interface for future Phase 5 Backend-for-Frontend (BFF)
 * integration. No real Tryton API contracts or business data are fabricated here.
 */
export interface ErpIntegrationBoundary {
  readonly mode: "phase1_ui_foundation";
  getSessionUiState(): SessionUiState;
  getDashboardKpiSlots(): readonly DashboardKpiSlot[];
  getPlaceholderNotifications(): readonly NotificationItem[];
}

export const PHASE1_UI_BOUNDARY: ErpIntegrationBoundary = {
  mode: "phase1_ui_foundation",
  getSessionUiState: () => ({
    status: "unauthenticated_preview",
    displayName: "Preview Operator",
    roleLabel: "UI Foundation Mode",
    tenantContextLabel: "Tenant context pending (Phase 5/6)",
    companyContextLabel: "Company context pending (Phase 2/3)",
    isPlaceholder: true,
  }),
  getDashboardKpiSlots: () => [
    {
      id: "kpi-revenue",
      label: "Accounting Summary",
      valueLabel: "—",
      statusNote: "Placeholder · Awaiting Tryton Accounting (Phase 3)",
      moduleId: "accounting",
      isPlaceholder: true,
    },
    {
      id: "kpi-sales",
      label: "Sales Pipeline",
      valueLabel: "—",
      statusNote: "Placeholder · Awaiting Tryton Sales (Phase 4)",
      moduleId: "sales",
      isPlaceholder: true,
    },
    {
      id: "kpi-purchase",
      label: "Procurement Queue",
      valueLabel: "—",
      statusNote: "Placeholder · Awaiting Tryton Purchase (Phase 4)",
      moduleId: "purchase",
      isPlaceholder: true,
    },
    {
      id: "kpi-inventory",
      label: "Inventory Valuation",
      valueLabel: "—",
      statusNote: "Placeholder · Awaiting Tryton Stock (Phase 3/4)",
      moduleId: "inventory",
      isPlaceholder: true,
    },
  ],
  getPlaceholderNotifications: () => [
    {
      id: "notif-phase1-1",
      title: "Phase 1 UI Foundation Active",
      message:
        "Custom Erasyntech web shell is running in UI foundation mode. Tryton ERP modules are not yet connected.",
      severity: "info",
      timestampLabel: "Phase 1",
      read: false,
      isPlaceholder: true,
    },
    {
      id: "notif-phase1-2",
      title: "Backend Integration Scheduled",
      message:
        "Real-time ERP alerts will connect through the Python BFF in Phase 5.",
      severity: "neutral",
      timestampLabel: "Roadmap",
      read: true,
      isPlaceholder: true,
    },
  ],
};
