import React from "react";
import { render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import ErpDashboardPage from "@/app/(app)/erp/page";
import PortalBillingPage from "@/app/(app)/portal/billing/page";
import PortalCustomServicesPage from "@/app/(app)/portal/custom-services/page";
import PortalExplorePage from "@/app/(app)/portal/explore/page";
import PortalModulesPage from "@/app/(app)/portal/modules/page";
import CustomerPortalPage from "@/app/(app)/portal/page";
import PortalSubscriptionPage from "@/app/(app)/portal/subscription/page";
import PortalTeamPage from "@/app/(app)/portal/team/page";
import PortalUsagePage from "@/app/(app)/portal/usage/page";
import PortalWorkspaceSettingsPage from "@/app/(app)/portal/workspace/page";
import { AuthProvider } from "@/components/auth/AuthContext";
import { ModuleFoundationView } from "@/components/erp/ModuleFoundationView";
import { LocaleProvider } from "@/components/i18n/LocaleProvider";
import { ThemeProvider } from "@/components/theme/ThemeProvider";

vi.mock("next/navigation", () => ({
  useRouter: () => ({ push: vi.fn() }),
  usePathname: () => "/portal",
}));

describe("Interactive Square Tile Launchers & Dedicated Dashboards", () => {
  it("verifies all 8 Customer Portal tile href destinations", () => {
    const { container } = render(
      <AuthProvider>
        <CustomerPortalPage />
      </AuthProvider>
    );
    const expectedTiles: [string, string][] = [
      ["my-subscription", "/portal/subscription"],
      ["my-modules", "/portal/modules"],
      ["explore-services", "/portal/explore"],
      ["usage-resources", "/portal/usage"],
      ["billing-payments", "/portal/billing"],
      ["team-management", "/portal/team"],
      ["custom-services", "/portal/custom-services"],
      ["workspace-settings", "/portal/workspace"],
    ];

    for (const [id, href] of expectedTiles) {
      const tile = container.querySelector(`[data-tile-id="${id}"]`);
      expect(tile).not.toBeNull();
      expect(tile).toHaveAttribute("href", href);
    }
  });

  it("verifies all 11 ERP Workspace tile href destinations", () => {
    const { container } = render(
      <AuthProvider>
        <ErpDashboardPage />
      </AuthProvider>
    );
    const expectedModules: [string, string][] = [
      ["organization", "/organization"],
      ["accounting", "/accounting"],
      ["sales", "/sales"],
      ["purchase", "/purchase"],
      ["inventory", "/inventory"],
      ["manufacturing", "/manufacturing"],
      ["shipment", "/shipment"],
      ["projects", "/projects"],
      ["timesheets", "/timesheets"],
      ["reports", "/reports"],
      ["administration", "/administration"],
    ];

    for (const [id, href] of expectedModules) {
      const tile = container.querySelector(`[data-tile-id="${id}"]`);
      expect(tile).not.toBeNull();
      expect(tile).toHaveAttribute("href", href);
    }
  });

  it("renders dedicated Customer Portal dashboards with breadcrumbs and no cross-domain leakage", () => {
    const { unmount } = render(
      <AuthProvider>
        <PortalSubscriptionPage />
      </AuthProvider>
    );
    expect(
      screen.getByRole("heading", { name: "Subscription Management" })
    ).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Customer Portal" })).toHaveAttribute(
      "href",
      "/portal"
    );
    expect(screen.queryByText("Recent Billing History")).not.toBeInTheDocument();
    unmount();

    const billing = render(
      <AuthProvider>
        <PortalBillingPage />
      </AuthProvider>
    );
    expect(
      screen.getByRole("heading", { name: "Billing & Invoices" })
    ).toBeInTheDocument();
    expect(screen.queryByText("Team Management")).not.toBeInTheDocument();
    billing.unmount();

    const usage = render(
      <AuthProvider>
        <PortalUsagePage />
      </AuthProvider>
    );
    expect(
      screen.getByRole("heading", { name: "Usage & Quotas" })
    ).toBeInTheDocument();
    usage.unmount();

    const modules = render(
      <AuthProvider>
        <PortalModulesPage />
      </AuthProvider>
    );
    expect(
      screen.getByRole("heading", { name: "My Modules" })
    ).toBeInTheDocument();
    modules.unmount();

    const explore = render(
      <AuthProvider>
        <PortalExplorePage />
      </AuthProvider>
    );
    expect(
      screen.getByRole("heading", { name: "Explore Modules" })
    ).toBeInTheDocument();
    explore.unmount();

    const team = render(
      <AuthProvider>
        <PortalTeamPage />
      </AuthProvider>
    );
    expect(
      screen.getByRole("heading", { name: "Team & Access" })
    ).toBeInTheDocument();
    team.unmount();

    const custom = render(<PortalCustomServicesPage />);
    expect(
      screen.getByRole("heading", { name: "Custom Solutions" })
    ).toBeInTheDocument();
    custom.unmount();

    render(
      <ThemeProvider>
        <LocaleProvider>
          <AuthProvider>
            <PortalWorkspaceSettingsPage />
          </AuthProvider>
        </LocaleProvider>
      </ThemeProvider>
    );
    expect(
      screen.getByRole("heading", { name: "Workspace Settings" })
    ).toBeInTheDocument();
  });

  it("renders dedicated ERP module dashboard with context-specific metrics and ERP Workspace breadcrumb", () => {
    render(
      <AuthProvider>
        <ModuleFoundationView moduleId="inventory" />
      </AuthProvider>
    );
    expect(
      screen.getByRole("heading", { name: "Inventory" })
    ).toBeInTheDocument();
    expect(screen.getByText("Catalog Products")).toBeInTheDocument();
    expect(screen.getByText("Warehouses")).toBeInTheDocument();
    expect(
      screen.getByRole("link", { name: "ERP Workspace" })
    ).toHaveAttribute("href", "/erp");
    expect(screen.queryByText("Open Invoices")).not.toBeInTheDocument();
  });
});
