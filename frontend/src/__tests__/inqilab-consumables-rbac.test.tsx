import React from "react";
import { render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import InqilabConsumablesPage from "@/app/(app)/workspace/inqilab/consumables/page";
import { LocaleProvider } from "@/components/i18n/LocaleProvider";

const permissionsRef = { current: new Set<string>() };

vi.mock("next/navigation", () => ({
  usePathname: () => "/workspace/inqilab/consumables",
}));

vi.mock("@/components/auth/AuthContext", () => ({
  useAuth: () => ({
    status: "authenticated",
    session: {
      authenticated: true,
      user: {
        subject: "mgr@inqilab.test",
        display_name: "Manager",
        role: "inqilab_manager",
        permissions: Array.from(permissionsRef.current),
      },
      context: { tenant_id: "t1", company_id: 1, allowed_company_ids: [1] },
      entitled_modules: ["inventory", "products", "inqilab_asset"],
      csrf_token: "tok",
    },
    logout: vi.fn(),
    hasPermission: (p: string) => permissionsRef.current.has(p),
    isModuleEntitled: () => true,
  }),
}));

const mockListProducts = vi.fn().mockResolvedValue({ items: [], total: 0, offset: 0, limit: 50 });

vi.mock("@/lib/bff-client", () => ({
  bffApi: {
    inqilab: {
      listProducts: (...args: unknown[]) => mockListProducts(...args),
      listUoms: vi.fn().mockResolvedValue({ items: [{ id: 1, name: "Unit" }], total: 1, offset: 0, limit: 50 }),
      listLocations: vi.fn().mockResolvedValue({ items: [], total: 0, offset: 0, limit: 50 }),
      listMoves: vi.fn().mockResolvedValue({ items: [], total: 0, offset: 0, limit: 25 }),
      createProduct: vi.fn(),
      createShipment: vi.fn(),
    },
  },
}));

function renderPage() {
  return render(
    <LocaleProvider>
      <InqilabConsumablesPage />
    </LocaleProvider>
  );
}

describe("INQILAB-RBAC-FIX-01 consumables form permission gating", () => {
  beforeEach(() => {
    permissionsRef.current = new Set<string>();
    mockListProducts.mockResolvedValue({ items: [], total: 0, offset: 0, limit: 50 });
  });

  it("shows Add Consumable Product only with product:consumable:create and Stock Shipment only with inventory:write", async () => {
    permissionsRef.current = new Set(["product:read", "inventory:read", "product:consumable:create"]);
    const { unmount } = renderPage();
    await waitFor(() => expect(screen.getByText("Add Consumable Product")).toBeInTheDocument());
    expect(screen.queryByText("Record Stock Shipment")).not.toBeInTheDocument();
    unmount();

    permissionsRef.current = new Set(["product:read", "inventory:read", "inventory:write"]);
    const { unmount: unmount2 } = renderPage();
    await waitFor(() => expect(screen.getByText("Record Stock Shipment")).toBeInTheDocument());
    expect(screen.queryByText("Add Consumable Product")).not.toBeInTheDocument();
    unmount2();

    permissionsRef.current = new Set([
      "product:read",
      "inventory:read",
      "product:consumable:create",
      "inventory:write",
    ]);
    renderPage();
    await waitFor(() => {
      expect(screen.getByText("Add Consumable Product")).toBeInTheDocument();
      expect(screen.getByText("Record Stock Shipment")).toBeInTheDocument();
    });
  });

  it("hides both mutation forms for read-only users", async () => {
    permissionsRef.current = new Set(["product:read", "inventory:read", "asset:read"]);
    renderPage();
    await waitFor(() => expect(screen.getByText(/Consumable Products/)).toBeInTheDocument());
    expect(screen.queryByText("Add Consumable Product")).not.toBeInTheDocument();
    expect(screen.queryByText("Record Stock Shipment")).not.toBeInTheDocument();
  });

  it("renders rec_name fallback in both table and shipment dropdown when name is missing", async () => {
    permissionsRef.current = new Set([
      "product:read",
      "inventory:read",
      "product:consumable:create",
      "inventory:write",
    ]);
    mockListProducts.mockResolvedValueOnce({
      items: [{ id: 1, code: "TON-01", rec_name: "Laser Toner Cartridge", type: "goods" }],
      total: 1,
      offset: 0,
      limit: 50,
    });

    renderPage();
    await waitFor(() => {
      const matches = screen.getAllByText("Laser Toner Cartridge");
      expect(matches.length).toBeGreaterThanOrEqual(2);
    });
    expect(screen.queryByText("undefined")).not.toBeInTheDocument();
    const productSelect = screen.getByLabelText("Product");
    expect(productSelect).toHaveTextContent("Laser Toner Cartridge");
    expect(productSelect).not.toHaveTextContent("undefined");
  });
});
