import React, { useEffect } from "react";
import { render, screen } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { InqilabWorkspaceShell } from "@/components/inqilab/InqilabWorkspaceShell";
import { LocaleProvider } from "@/components/i18n/LocaleProvider";

const authState = {
  status: "authenticated" as "loading" | "authenticated" | "unauthenticated",
  role: "cms_author",
  permissions: new Set<string>(),
  entitled: true,
};

vi.mock("next/navigation", () => ({
  usePathname: () => "/workspace/inqilab",
}));

vi.mock("@/components/auth/AuthContext", () => ({
  useAuth: () => ({
    status: authState.status,
    session:
      authState.status === "authenticated"
        ? {
            authenticated: true,
            user: {
              subject: "user@preview.erasyntech.invalid",
              display_name: "Test User",
              role: authState.role,
              permissions: Array.from(authState.permissions),
            },
            context: { tenant_id: "t1", company_id: 1, allowed_company_ids: [1] },
            entitled_modules: authState.entitled ? ["inventory", "MOD-04"] : [],
            csrf_token: "tok",
          }
        : null,
    logout: vi.fn(),
    hasPermission: (p: string) => authState.permissions.has(p),
    isModuleEntitled: () => authState.entitled,
  }),
}));

function ChildProbe({ onMount }: { onMount: () => void }) {
  useEffect(() => {
    onMount();
  }, [onMount]);
  return <div>Protected Workspace Content</div>;
}

function renderShell(onMount: () => void) {
  return render(
    <LocaleProvider>
      <InqilabWorkspaceShell title="Inqilab Dashboard">
        <ChildProbe onMount={onMount} />
      </InqilabWorkspaceShell>
    </LocaleProvider>
  );
}

describe("InqilabWorkspaceShell role-level route guard", () => {
  beforeEach(() => {
    authState.status = "authenticated";
    authState.role = "cms_author";
    authState.permissions = new Set<string>();
    authState.entitled = true;
  });

  it("blocks cms_author and does not mount child components", () => {
    const onMount = vi.fn();
    renderShell(onMount);
    expect(screen.getByRole("heading", { name: "Access Denied" })).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /Return to CMS/i })).toHaveAttribute(
      "href",
      "/admin/cms"
    );
    expect(screen.queryByText("Protected Workspace Content")).not.toBeInTheDocument();
    expect(onMount).not.toHaveBeenCalled();
  });

  it("blocks cms_editor without Inqilab permissions", () => {
    authState.role = "cms_editor";
    const onMount = vi.fn();
    renderShell(onMount);
    expect(screen.getByRole("heading", { name: "Access Denied" })).toBeInTheDocument();
    expect(screen.queryByText("Protected Workspace Content")).not.toBeInTheDocument();
    expect(onMount).not.toHaveBeenCalled();
  });

  it("allows inqilab_read_only", () => {
    authState.role = "inqilab_read_only";
    authState.permissions = new Set(["asset:read", "inventory:read", "product:read"]);
    const onMount = vi.fn();
    renderShell(onMount);
    expect(screen.getByText("Protected Workspace Content")).toBeInTheDocument();
    expect(onMount).toHaveBeenCalledTimes(1);
  });

  it("allows inqilab_manager", () => {
    authState.role = "inqilab_manager";
    authState.permissions = new Set([
      "asset:read",
      "inventory:read",
      "supplier:read",
      "procurement:read",
    ]);
    const onMount = vi.fn();
    renderShell(onMount);
    expect(screen.getByText("Protected Workspace Content")).toBeInTheDocument();
    expect(onMount).toHaveBeenCalledTimes(1);
  });

  it("keeps unauthenticated and module-entitlement guards intact", () => {
    authState.status = "unauthenticated";
    const onMount = vi.fn();
    const { unmount } = renderShell(onMount);
    expect(screen.getByRole("heading", { name: "Authentication Required" })).toBeInTheDocument();
    expect(onMount).not.toHaveBeenCalled();
    unmount();

    authState.status = "authenticated";
    authState.entitled = false;
    authState.permissions = new Set(["asset:read"]);
    renderShell(onMount);
    expect(screen.getByRole("heading", { name: "Module Not Entitled" })).toBeInTheDocument();
    expect(onMount).not.toHaveBeenCalled();
  });
});
