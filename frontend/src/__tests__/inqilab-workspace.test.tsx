import React from "react";
import { render, screen } from "@testing-library/react";
import { describe, expect, it, vi, beforeEach } from "vitest";
import InqilabDashboardPage from "@/app/(app)/workspace/inqilab/page";
import InqilabReportsPage from "@/app/(app)/workspace/inqilab/reports/page";
import { LocaleProvider } from "@/components/i18n/LocaleProvider";

vi.mock("next/navigation", () => ({
  usePathname: () => "/workspace/inqilab",
  useRouter: () => ({ push: vi.fn(), replace: vi.fn() }),
}));

const mockAuth = {
  status: "authenticated" as const,
  session: {
    authenticated: true,
    user: {
      subject: "manager@inqilab.test",
      display_name: "Inqilab Manager",
      role: "tenant_admin",
      permissions: [
        "asset:read",
        "asset:write",
        "asset:report:export",
        "inventory:read",
        "product:read",
      ],
    },
    context: {
      tenant_id: "11111111-1111-1111-1111-111111111111",
      company_id: 1,
      allowed_company_ids: [1],
    },
    entitled_modules: ["MOD-04"],
    csrf_token: "csrf-test",
  },
  refresh: vi.fn(),
  login: vi.fn(),
  logout: vi.fn(),
  switchCompany: vi.fn(),
  switchTenant: vi.fn(),
  hasPermission: (p: string) => mockAuth.session.user.permissions.includes(p),
  isModuleEntitled: (m: string) => m === "MOD-04",
};

vi.mock("@/components/auth/AuthContext", () => ({
  useAuth: () => mockAuth,
}));

vi.mock("@/lib/bff-client", () => ({
  bffApi: {
    inqilab: {
      runReport: vi.fn(async (key: string) => {
        if (key === "availability") {
          return {
            total: 1,
            summary: { total_assets: 5, available_count: 3, assigned_count: 1, in_maintenance_count: 1, unavailable_count: 0 },
            columns: ["asset_code", "asset_name", "availability_status"],
            items: [{ asset_id: 1, asset_code: "AST-000001", asset_name: "Grand Piano", assigned_employee_name: null, availability_status: "available" }],
          };
        }
        return {
          total: 1,
          summary: { total_categories: 1, total_assets: 5 },
          columns: ["category_code", "category_name", "total_assets"],
          items: [{ category_id: 1, category_code: "MUS-01", category_name: "Musical Instruments", total_assets: 5, active_count: 4 }],
        };
      }),
      listProducts: vi.fn(async () => ({ total: 12, items: [], offset: 0, limit: 1 })),
      exportReportUrl: (key: string, fmt: string) => `/api/v1/assets/reports/${key}/export?format=${fmt}`,
    },
  },
}));

describe("M2-2.0 Inqilab Inventory Workspace (Red & White Theme)", () => {
  beforeEach(() => {
    mockAuth.session.user.permissions = [
      "asset:read",
      "asset:write",
      "asset:report:export",
      "inventory:read",
      "product:read",
    ];
  });

  it("renders dashboard KPIs and red/white workspace shell", async () => {
    render(
      <LocaleProvider>
        <InqilabDashboardPage />
      </LocaleProvider>
    );

    expect(await screen.findByText("Grand Piano")).toBeInTheDocument();
    expect(screen.getByText("Inqilab Inventory")).toBeInTheDocument();
    expect(screen.getByText("Musical Instruments")).toBeInTheDocument();
    expect(document.querySelector(".theme-inqilab")).not.toBeNull();
  });

  it("hides export buttons when user lacks asset:report:export permission", async () => {
    mockAuth.session.user.permissions = ["asset:read"];
    render(
      <LocaleProvider>
        <InqilabReportsPage />
      </LocaleProvider>
    );

    expect(await screen.findByText("Asset Reports & Exports")).toBeInTheDocument();
    expect(screen.queryByText("Export CSV")).toBeNull();
    expect(screen.queryByText("Export XLSX")).toBeNull();
  });
});
