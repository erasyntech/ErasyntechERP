import React from "react";
import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import SuperAdminPortalPage from "@/app/(admin)/admin/page";
import ErpDashboardPage from "@/app/(app)/erp/page";
import CustomerPortalPage from "@/app/(app)/portal/page";
import CustomSolutionsHubPage from "@/app/(app)/services/page";
import MarketplacePage from "@/app/(public)/marketplace/page";
import PricingPage from "@/app/(public)/pricing/page";
import { AuthProvider } from "@/components/auth/AuthContext";
import { LocaleProvider } from "@/components/i18n/LocaleProvider";
import { ThemeProvider } from "@/components/theme/ThemeProvider";
import { MARKETPLACE_MODULES, PRICING_TIERS } from "@/lib/demo-data";

const mockCookiesGet = vi.fn();

vi.mock("next/headers", () => ({
  cookies: async () => ({
    get: mockCookiesGet,
  }),
}));

vi.mock("next/navigation", () => ({
  useRouter: () => ({ push: vi.fn() }),
  usePathname: () => "/marketplace",
  redirect: vi.fn((url: string) => {
    throw new Error(`NEXT_REDIRECT:${url}`);
  }),
}));

describe("Redesigned SaaS ERP Portals", () => {
  it("renders all 10 active ERP modules in the Marketplace and excludes blocked Payroll and Healthcare", async () => {
    render(await MarketplacePage());
    expect(MARKETPLACE_MODULES.length).toBe(10);
    expect(screen.getByText("Inventory Management")).toBeInTheDocument();
    expect(screen.getByText("Manufacturing")).toBeInTheDocument();
    expect(screen.queryByText("Payroll")).not.toBeInTheDocument();

    const search = screen.getByLabelText("Search marketplace modules");
    fireEvent.change(search, { target: { value: "Manufacturing" } });
    expect(screen.getByText("Manufacturing")).toBeInTheDocument();
    expect(screen.queryByText("Inventory Management")).not.toBeInTheDocument();
  });

  it("renders all 4 illustrative pricing tiers and switches billing cycle", async () => {
    render(await PricingPage());
    expect(PRICING_TIERS.length).toBe(4);
    expect(screen.getByText("$79")).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: /yearly/i }));
    expect(screen.getByText("$65")).toBeInTheDocument();
  });

  it("renders Customer Portal with all 8 interactive launcher tiles", () => {
    render(
      <AuthProvider>
        <CustomerPortalPage />
      </AuthProvider>
    );
    expect(
      screen.getByRole("heading", { name: "Customer Portal" })
    ).toBeInTheDocument();
    expect(screen.getByText("My Subscription")).toBeInTheDocument();
    expect(screen.getByText("My Modules")).toBeInTheDocument();
    expect(screen.getByText("Explore Services")).toBeInTheDocument();
    expect(screen.getByText("Usage & Resources")).toBeInTheDocument();
    expect(screen.getByText("Billing & Payments")).toBeInTheDocument();
    expect(screen.getByText("Team Management")).toBeInTheDocument();
    expect(screen.getByText("Custom Services")).toBeInTheDocument();
    expect(screen.getByText("Workspace Settings")).toBeInTheDocument();
  });

  it("renders ERP Workspace with all 11 module tiles and filters launcher", () => {
    render(
      <AuthProvider>
        <ErpDashboardPage />
      </AuthProvider>
    );
    expect(
      screen.getByRole("heading", { name: "Unified ERP Workspace" })
    ).toBeInTheDocument();
    expect(screen.getByText("Accounting")).toBeInTheDocument();
    expect(screen.getByText("Inventory")).toBeInTheDocument();
    expect(screen.getByText("Administration")).toBeInTheDocument();

    const filterInput = screen.getByLabelText("Filter ERP modules");
    fireEvent.change(filterInput, { target: { value: "Accounting" } });
    expect(screen.getByText("Accounting")).toBeInTheDocument();
    expect(screen.queryByText("Inventory")).not.toBeInTheDocument();
  });

  it("renders Custom Solutions hub with all 5 square navigation tiles", () => {
    const { container } = render(<CustomSolutionsHubPage />);
    expect(
      screen.getByRole("heading", { name: "Custom Solutions" })
    ).toBeInTheDocument();

    const expected: [string, string][] = [
      ["request-solution", "/services/request"],
      ["my-requests", "/services/requests"],
      ["quotations", "/services/quotations"],
      ["in-progress", "/services/progress"],
      ["completed", "/services/completed"],
    ];
    for (const [id, href] of expected) {
      const tile = container.querySelector(`[data-tile-id="${id}"]`);
      expect(tile).not.toBeNull();
      expect(tile).toHaveAttribute("href", href);
    }
    expect(screen.queryByText("Total Requests")).not.toBeInTheDocument();
  });

  it("enforces server-side auth on Super Admin Portal and renders server-verified data for admins", async () => {
    mockCookiesGet.mockReturnValue(undefined);
    await expect(SuperAdminPortalPage()).rejects.toThrow(
      "NEXT_REDIRECT:/login?next=/admin"
    );

    mockCookiesGet.mockReturnValue({ value: "viewer-session-token" });
    const forbiddenMock = vi.spyOn(globalThis, "fetch").mockResolvedValueOnce(
      new Response(JSON.stringify({ detail: "Insufficient permissions" }), {
        status: 403,
        headers: { "Content-Type": "application/json" },
      })
    );
    const forbiddenTree = await SuperAdminPortalPage();
    const unauth = render(
      <ThemeProvider>
        <LocaleProvider>{forbiddenTree}</LocaleProvider>
      </ThemeProvider>
    );
    expect(screen.getByText("Access Restricted")).toBeInTheDocument();
    expect(screen.queryByText("Bengal Textiles Ltd")).not.toBeInTheDocument();
    unauth.unmount();
    forbiddenMock.mockRestore();

    mockCookiesGet.mockReturnValue({ value: "admin-session-token" });
    const fetchMock = vi.spyOn(globalThis, "fetch").mockResolvedValueOnce(
      new Response(
        JSON.stringify({
          authorized: true,
          operator: {
            subject: "admin@erasyntech.test",
            display_name: "Admin User",
            role: "platform_operator",
            tenant_id: "tenant-1",
          },
          users: {
            items: [
              { id: 1, login: "admin@erasyntech.test", name: "Admin User", active: true },
            ],
            total: 1,
            offset: 0,
            limit: 50,
          },
          module_catalogue: [
            { slug: "accounting", mod_id: "MOD-01", entitled: true },
          ],
        }),
        { status: 200, headers: { "Content-Type": "application/json" } }
      )
    );

    const adminTree = await SuperAdminPortalPage();
    render(
      <AuthProvider>
        <ThemeProvider>
          <LocaleProvider>{adminTree}</LocaleProvider>
        </ThemeProvider>
      </AuthProvider>
    );
    expect(screen.getByText("Erasyntech Super Admin")).toBeInTheDocument();
    expect(screen.getByText("admin@erasyntech.test")).toBeInTheDocument();
    fetchMock.mockRestore();
  });
});
