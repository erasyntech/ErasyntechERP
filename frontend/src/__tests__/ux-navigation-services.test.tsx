import React from "react";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { AuthProvider } from "@/components/auth/AuthContext";
import { Sidebar } from "@/components/layout/Sidebar";
import { CustomServicesView } from "@/components/services/CustomServicesView";
import CompletedSolutionsPage from "@/app/(app)/services/completed/page";
import InProgressSolutionsPage from "@/app/(app)/services/progress/page";
import QuotationsPage from "@/app/(app)/services/quotations/page";
import RequestSolutionPage from "@/app/(app)/services/request/page";
import MyRequestsPage from "@/app/(app)/services/requests/page";

vi.mock("next/navigation", () => ({
  useRouter: () => ({ push: vi.fn() }),
  usePathname: () => "/erp",
}));

describe("UX Simplification: Role-Based Navigation & Custom Services", () => {
  it("shows customer navigation groups and hides admin menus for non-admin users", () => {
    render(
      <AuthProvider>
        <Sidebar mobileOpen={false} onCloseMobile={vi.fn()} />
      </AuthProvider>
    );

    expect(screen.getByText("Workspace")).toBeInTheDocument();
    expect(screen.getByText("Business")).toBeInTheDocument();
    expect(screen.getByText("Management")).toBeInTheDocument();
    expect(screen.getByText("Account")).toBeInTheDocument();

    expect(screen.getByText("Overview")).toBeInTheDocument();
    expect(screen.getByText("Customer Portal")).toBeInTheDocument();
    expect(screen.getByText("Custom Solutions")).toBeInTheDocument();

    expect(screen.queryByText("Platform Admin")).not.toBeInTheDocument();
  });

  it("shows Administration section in Sidebar when authenticated as admin", async () => {
    const fetchMock = vi.spyOn(globalThis, "fetch").mockResolvedValueOnce(
      new Response(
        JSON.stringify({
          authenticated: true,
          csrf_token: "csrf-1",
          user: {
            subject: "admin-1",
            display_name: "Admin User",
            role: "admin",
            permissions: ["admin:read"],
          },
          context: {
            tenant_id: "tenant-1",
            company_id: 1,
            allowed_company_ids: [1],
          },
        }),
        { status: 200, headers: { "Content-Type": "application/json" } }
      )
    );

    render(
      <AuthProvider>
        <Sidebar mobileOpen={false} onCloseMobile={vi.fn()} />
      </AuthProvider>
    );

    await waitFor(() => {
      expect(screen.getByText("Platform Admin")).toBeInTheDocument();
    });
    expect(screen.getByText("User & Access")).toBeInTheDocument();
    fetchMock.mockRestore();
  });

  it("renders simplified CustomServicesView with overview, quotation approval demo, and timeline", () => {
    render(
      <CustomServicesView
        breadcrumbs={[
          { label: "ERP Workspace", href: "/erp" },
          { label: "Custom Services" },
        ]}
      />
    );

    expect(
      screen.getByRole("heading", { name: "Custom Solutions" })
    ).toBeInTheDocument();
    expect(screen.getByText("Total Requests")).toBeInTheDocument();
    expect(screen.getByText("Awaiting Quotation")).toBeInTheDocument();
    expect(screen.getByText("Quotation Summary")).toBeInTheDocument();
    expect(
      screen.getByText("Demonstration only — no real payment is taken")
    ).toBeInTheDocument();

    fireEvent.click(
      screen.getByRole("button", { name: /approve quotation \(demo\)/i })
    );
    expect(
      screen.getByText("Quotation Approved (Demo — No Payment Taken)")
    ).toBeInTheDocument();
  });

  it("renders all 5 dedicated Custom Solutions subpages with back navigation", () => {
    const req = render(<RequestSolutionPage />);
    expect(
      screen.getByRole("heading", { name: "Request a Solution" })
    ).toBeInTheDocument();
    expect(
      screen.getByRole("link", { name: /^back$/i })
    ).toHaveAttribute("href", "/portal/custom-services");
    req.unmount();

    const list = render(<MyRequestsPage />);
    expect(
      screen.getByRole("heading", { name: "My Requests" })
    ).toBeInTheDocument();
    list.unmount();

    const quotes = render(<QuotationsPage />);
    expect(
      screen.getByRole("heading", { name: "Quotations" })
    ).toBeInTheDocument();
    quotes.unmount();

    const prog = render(<InProgressSolutionsPage />);
    expect(
      screen.getByRole("heading", { name: "Service Progress" })
    ).toBeInTheDocument();
    prog.unmount();

    render(<CompletedSolutionsPage />);
    expect(
      screen.getByRole("heading", { name: "Completed Services" })
    ).toBeInTheDocument();
  });
});
