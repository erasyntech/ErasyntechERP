export type ThemeMode = "light" | "dark" | "system";

export type ModuleIntegrationStatus =
  | "ui_foundation_only"
  | "pending_tryton_phase_2_5";

export type NavGroupId =
  | "dashboard"
  | "organization"
  | "accounting"
  | "sales"
  | "purchase"
  | "inventory"
  | "manufacturing"
  | "shipment"
  | "projects"
  | "timesheets"
  | "reports"
  | "administration"
  | "settings";

export interface NavItem {
  id: NavGroupId;
  label: string;
  href: string;
  description: string;
  section: "core" | "operations" | "system";
  integrationStatus: ModuleIntegrationStatus;
  plannedTrytonDomains: readonly string[];
}

export interface BreadcrumbItem {
  label: string;
  href?: string;
}

export interface NotificationItem {
  id: string;
  title: string;
  message: string;
  severity: "info" | "warning" | "neutral";
  timestampLabel: string;
  read: boolean;
  isPlaceholder: true;
}

export interface SessionUiState {
  status: "unauthenticated_preview" | "session_expired_preview";
  displayName: string;
  roleLabel: string;
  tenantContextLabel: string;
  companyContextLabel: string;
  isPlaceholder: true;
}

export interface DashboardKpiSlot {
  id: string;
  label: string;
  valueLabel: string;
  statusNote: string;
  moduleId: NavGroupId;
  isPlaceholder: true;
}
