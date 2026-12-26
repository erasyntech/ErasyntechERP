import React from "react";
import { render, screen } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import ErpDashboardPage from "@/app/(app)/erp/page";

const authState = {
  status: "authenticated" as "authenticated" | "unauthenticated",
  role: "inqilab_manager",
  entitledModules: ["inventory", "products", "inqilab_asset"],
};

vi.mock("@/components/auth/AuthContext", () => ({
  useAuth: () => ({
    status: authState.status,
    session:
      authState.status === "authenticated"
        ? {
            authenticated: true,
            user: {
              subject: "mgr@inqilab.test",
              display_name: "Manager",
              role: authState.role,
              permissions: ["dashboard:read", "inventory:read", "asset:read"],
            },
            context: { tenant_id: "t1", company_id: 1, allowed_company_ids: [1] },
            entitled_modules: authState.entitledModules,
            csrf_token: "tok",
          }
        : null,
    switchCompany: vi.fn(),
    isModuleEntitled: (id: string) =>
      authState.status === "authenticated" ? authState.entitledModules.includes(id) : null,
  }),
}));

vi.mock("@/lib/bff-client", () => ({
  bffApi: {
    getDashboardSummary: vi.fn().mockResolvedValue({
      tenant_id: "t1",
      company_id: 1,
      counts: {
        parties: 1,
        products: 1,
        invoices: 0,
        sales: 0,
        purchases: 0,
        warehouses: 1,
        productions: 0,
        projects: 0,
      },
    }),
  },
}));

describe("INQILAB-INVENTORY-ROUTING-FIX Inventory tile navigation", () => {
  beforeEach(() => {
    authState.status = "authenticated";
    authState.role = "inqilab_manager";
    authState.entitledModules = ["inventory", "products", "inqilab_asset"];
  });

  it("routes Inventory Open Module to /workspace/inqilab for Inqilab sessions", () => {
    render(<ErpDashboardPage />);
    const inventoryLink = screen.getByRole("link", { name: /Inventory/i });
    expect(inventoryLink).toHaveAttribute("href", "/workspace/inqilab");
  });

  it("keeps /inventory target for non-Inqilab tenants", () => {
    authState.role = "erp_operator";
    authState.entitledModules = ["inventory", "sales"];
    render(<ErpDashboardPage />);
    const inventoryLink = screen.getByRole("link", { name: /Inventory/i });
    expect(inventoryLink).toHaveAttribute("href", "/inventory");
  });
});
