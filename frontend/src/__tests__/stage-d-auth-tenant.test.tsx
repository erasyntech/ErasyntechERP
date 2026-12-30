import React from "react";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { AuthProvider } from "@/components/auth/AuthContext";
import { LoginForm } from "@/components/auth/LoginForm";
import { LocaleProvider } from "@/components/i18n/LocaleProvider";
import { Topbar } from "@/components/layout/Topbar";
import { ThemeProvider } from "@/components/theme/ThemeProvider";

vi.mock("next/navigation", () => ({
  useRouter: () => ({ push: vi.fn() }),
  usePathname: () => "/erp",
}));

vi.mock("@/lib/preview-warmup", () => ({
  warmUpPreviewBff: vi.fn().mockResolvedValue(undefined),
}));

describe("Stage D: MFA Flow, Tenant Switching & Entitlements", () => {
  it("transitions LoginForm to MFA verification when BFF requires MFA", async () => {
    const fetchMock = vi
      .spyOn(globalThis, "fetch")
      .mockResolvedValueOnce(
        new Response(JSON.stringify({ detail: "Not authenticated" }), {
          status: 401,
          headers: { "Content-Type": "application/json" },
        })
      )
      .mockResolvedValueOnce(
        new Response(
          JSON.stringify({
            authenticated: true,
            csrf_token: "csrf-1",
            user: {
              subject: "admin@erasyntech.local",
              display_name: "Admin",
              role: "tenant_admin",
              permissions: ["dashboard:read"],
            },
            context: {
              tenant_id: "t-1",
              allowed_tenant_ids: ["t-1"],
              company_id: 1,
              allowed_company_ids: [1],
            },
            mfa: { required: true, verified: false, enrolled: true },
          }),
          { status: 200, headers: { "Content-Type": "application/json" } }
        )
      )
      .mockResolvedValueOnce(
        new Response(JSON.stringify({ mfa_verified: true }), {
          status: 200,
          headers: { "Content-Type": "application/json" },
        })
      )
      .mockResolvedValueOnce(
        new Response(
          JSON.stringify({
            authenticated: true,
            csrf_token: "csrf-1",
            user: {
              subject: "admin@erasyntech.local",
              display_name: "Admin",
              role: "tenant_admin",
              permissions: ["dashboard:read"],
            },
            context: {
              tenant_id: "t-1",
              allowed_tenant_ids: ["t-1"],
              company_id: 1,
              allowed_company_ids: [1],
            },
            mfa: { required: true, verified: true, enrolled: true },
          }),
          { status: 200, headers: { "Content-Type": "application/json" } }
        )
      );

    render(
      <AuthProvider>
        <LoginForm />
      </AuthProvider>
    );

    fireEvent.change(screen.getByLabelText(/work email/i), {
      target: { value: "admin@erasyntech.local" },
    });
    fireEvent.change(screen.getByLabelText(/password/i), {
      target: { value: "secret" },
    });
    fireEvent.click(screen.getByRole("button", { name: /sign in/i }));

    expect(
      await screen.findByText("Two-factor verification")
    ).toBeInTheDocument();

    fireEvent.change(screen.getByLabelText(/authenticator code/i), {
      target: { value: "123456" },
    });
    fireEvent.click(screen.getByRole("button", { name: /verify code/i }));

    await waitFor(() => {
      expect(fetchMock).toHaveBeenCalledWith(
        "/api/v1/auth/mfa/verify",
        expect.objectContaining({ method: "POST" })
      );
    });
    fetchMock.mockRestore();
  });

  it("renders Tenant Switcher in Topbar for multi-tenant users and calls /api/v1/context/tenant", async () => {
    const fetchMock = vi
      .spyOn(globalThis, "fetch")
      .mockResolvedValueOnce(
        new Response(
          JSON.stringify({
            authenticated: true,
            csrf_token: "csrf-1",
            user: {
              subject: "op@erasyntech.local",
              display_name: "Operator",
              role: "erp_operator",
              permissions: ["dashboard:read", "company:read"],
            },
            context: {
              tenant_id: "11111111-1111-1111-1111-111111111111",
              allowed_tenant_ids: [
                "11111111-1111-1111-1111-111111111111",
                "22222222-2222-2222-2222-222222222222",
              ],
              company_id: 1,
              allowed_company_ids: [1],
            },
          }),
          { status: 200, headers: { "Content-Type": "application/json" } }
        )
      )
      .mockResolvedValueOnce(
        new Response(
          JSON.stringify({
            tenant_id: "22222222-2222-2222-2222-222222222222",
            company_id: 1,
          }),
          { status: 200, headers: { "Content-Type": "application/json" } }
        )
      )
      .mockResolvedValueOnce(
        new Response(
          JSON.stringify({
            authenticated: true,
            csrf_token: "csrf-1",
            user: {
              subject: "op@erasyntech.local",
              display_name: "Operator",
              role: "erp_operator",
              permissions: ["dashboard:read", "company:read"],
            },
            context: {
              tenant_id: "22222222-2222-2222-2222-222222222222",
              allowed_tenant_ids: [
                "11111111-1111-1111-1111-111111111111",
                "22222222-2222-2222-2222-222222222222",
              ],
              company_id: 1,
              allowed_company_ids: [1],
            },
          }),
          { status: 200, headers: { "Content-Type": "application/json" } }
        )
      );

    render(
      <ThemeProvider>
        <LocaleProvider>
          <AuthProvider>
            <Topbar onOpenMobileMenu={vi.fn()} />
          </AuthProvider>
        </LocaleProvider>
      </ThemeProvider>
    );

    const switchBtn = await screen.findByRole("button", {
      name: /switch tenant/i,
    });
    fireEvent.click(switchBtn);
    fireEvent.click(
      screen.getByText("22222222-2222-2222-2222-222222222222")
    );

    await waitFor(() => {
      expect(fetchMock).toHaveBeenCalledWith(
        "/api/v1/context/tenant",
        expect.objectContaining({ method: "POST" })
      );
    });
    fetchMock.mockRestore();
  });
});
