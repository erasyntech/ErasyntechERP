import React from "react";
import { render, screen, waitFor } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import InqilabUserAccessPage from "@/app/(app)/workspace/inqilab/access/page";

vi.mock("next/navigation", () => ({
  usePathname: () => "/workspace/inqilab/access",
  useRouter: () => ({ push: vi.fn(), replace: vi.fn() }),
}));

vi.mock("@/components/auth/AuthContext", () => ({
  useAuth: () => ({
    status: "authenticated",
    session: {
      user: {
        subject: "mgr@inqilab.test",
        display_name: "Manager",
        role: "inqilab_manager",
        permissions: ["asset:read", "inventory:read", "inqilab:access:manage"],
      },
      context: { tenant_id: "t1", company_id: 1, allowed_company_ids: [1] },
      csrf_token: "csrf",
    },
    logout: vi.fn(),
    hasPermission: (p: string) => ["asset:read", "inventory:read", "inqilab:access:manage"].includes(p),
    isModuleEntitled: () => true,
  }),
}));

vi.mock("@/components/i18n/LocaleProvider", () => ({
  useLocale: () => ({ locale: "en-US", setLocale: vi.fn(), t: (k: string) => k }),
}));

vi.mock("@/lib/bff-client", async (importOriginal) => {
  const actual = await importOriginal<typeof import("@/lib/bff-client")>();
  return {
    ...actual,
    bffFetch: vi.fn(async (url: string) => {
      if (url.endsWith("/meta")) {
        return {
          role_templates: [
            { id: "inqilab_read_only", label: "Inqilab Staff Viewer", tryton_group: "Inqilab Read-Only", requires_mfa_step_up: false },
            { id: "inqilab_manager", label: "Inqilab Manager", tryton_group: "Inqilab Asset Manager", requires_mfa_step_up: true },
          ],
          module_permissions: { assets: ["asset:read"] },
        };
      }
      if (url.endsWith("/users")) {
        return {
          items: [
            {
              id: "u1",
              email: "staff@inqilab.test",
              display_name: "Staff One",
              tryton_login: "inqilab.staff1",
              role_template: "inqilab_read_only",
              tryton_group: "Inqilab Read-Only",
              granted_permissions: ["asset:read"],
              status: "active",
              created_by: "mgr@inqilab.test",
              created_at: "2026-12-31T00:00:00Z",
            },
          ],
          total: 1,
        };
      }
      return { items: [], total: 0 };
    }),
  };
});

describe("InqilabUserAccessPage", () => {
  it("renders user directory, role templates, and module permissions", async () => {
    render(<InqilabUserAccessPage />);
    await waitFor(() => {
      expect(screen.getByText("Staff One")).toBeInTheDocument();
    });
    expect(screen.getByText("Add User / Manager")).toBeInTheDocument();
    expect(screen.getByText("asset:read")).toBeInTheDocument();
  });
});
