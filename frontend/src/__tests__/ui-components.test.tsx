import React from "react";
import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { AuthProvider } from "@/components/auth/AuthContext";
import { LoginForm } from "@/components/auth/LoginForm";
import { ModuleFoundationView } from "@/components/erp/ModuleFoundationView";
import { ThemeProvider } from "@/components/theme/ThemeProvider";
import { ThemeToggle } from "@/components/theme/ThemeToggle";
import { DataTable, type ColumnDef } from "@/components/ui/DataTable";
import { ConfirmDialog } from "@/components/ui/Dialog";
import { BffApiError, bffFetch } from "@/lib/bff-client";

vi.mock("next/navigation", () => ({
  useRouter: () => ({ push: vi.fn() }),
  usePathname: () => "/",
}));

describe("Reusable UI & BFF Integration Components", () => {
  it("toggles theme mode via ThemeProvider and ThemeToggle", () => {
    render(
      <ThemeProvider>
        <ThemeToggle />
      </ThemeProvider>
    );
    const btn = screen.getByRole("button", { name: /switch theme/i });
    expect(document.documentElement.classList.contains("dark")).toBe(false);
    fireEvent.click(btn);
    expect(document.documentElement.classList.contains("dark")).toBe(true);
  });

  it("renders DataTable empty state and rows", () => {
    interface Row {
      id: string;
      name: string;
    }
    const cols: ColumnDef<Row>[] = [
      { key: "name", header: "Name", render: (r) => r.name },
    ];

    const { rerender } = render(
      <DataTable
        columns={cols}
        rows={[]}
        getRowKey={(r) => r.id}
        emptyTitle="Nothing yet"
      />
    );
    expect(screen.getByText("Nothing yet")).toBeInTheDocument();

    rerender(
      <DataTable
        columns={cols}
        rows={[{ id: "1", name: "Sample Row" }]}
        getRowKey={(r) => r.id}
      />
    );
    expect(screen.getByText("Sample Row")).toBeInTheDocument();
  });

  it("validates LoginForm email before calling BFF", () => {
    render(
      <AuthProvider>
        <LoginForm />
      </AuthProvider>
    );
    fireEvent.click(screen.getByRole("button", { name: /sign in/i }));
    expect(
      screen.getByText(/enter a valid work email address/i)
    ).toBeInTheDocument();
  });

  it("invokes ConfirmDialog callback on confirmation", () => {
    const onConfirm = vi.fn();
    const onClose = vi.fn();
    render(
      <ConfirmDialog
        open={true}
        onClose={onClose}
        onConfirm={onConfirm}
        title="Confirm Action"
        description="Proceed?"
      />
    );
    fireEvent.click(screen.getByRole("button", { name: "Confirm" }));
    expect(onConfirm).toHaveBeenCalledTimes(1);
    expect(onClose).toHaveBeenCalledTimes(1);
  });

  it("renders ModuleFoundationView with BFF auth-required badge when signed out", () => {
    render(
      <AuthProvider>
        <ModuleFoundationView moduleId="accounting" />
      </AuthProvider>
    );
    expect(
      screen.getByRole("heading", { name: "Accounting" })
    ).toBeInTheDocument();
    expect(screen.getByText("Auth Required / Preview")).toBeInTheDocument();
  });

  it("maps BFF error responses into BffApiError", async () => {
    const fetchMock = vi.spyOn(globalThis, "fetch").mockResolvedValueOnce(
      new Response(
        JSON.stringify({
          error: "forbidden",
          message: "Insufficient permissions",
          correlation_id: "corr-123",
        }),
        { status: 403, headers: { "Content-Type": "application/json" } }
      )
    );

    await expect(bffFetch("/api/v1/organization/parties")).rejects.toMatchObject({
      name: "BffApiError",
      status: 403,
      code: "forbidden",
      correlationId: "corr-123",
    });
    expect(new BffApiError("test", 403)).toBeInstanceOf(Error);
    fetchMock.mockRestore();
  });

  it("enforces semantic HTML and keyboard/ARIA accessibility on core controls", () => {
    const onClose = vi.fn();
    render(
      <>
        <AuthProvider>
          <LoginForm />
        </AuthProvider>
        <ConfirmDialog
          open={true}
          onClose={onClose}
          onConfirm={vi.fn()}
          title="Accessible Modal"
          description="Keyboard Escape closes dialog"
        />
        <DataTable
          columns={[{ key: "name", header: "Party Name", render: (r: { id: string; name: string }) => r.name }]}
          rows={[{ id: "1", name: "Acme" }]}
          getRowKey={(r) => r.id}
        />
      </>
    );

    expect(screen.getByLabelText(/email/i)).toBeInTheDocument();
    expect(screen.getByLabelText(/password/i)).toBeInTheDocument();
    const dialog = screen.getByRole("dialog");
    expect(dialog).toHaveAttribute("aria-modal", "true");
    fireEvent.keyDown(window, { key: "Escape" });
    expect(onClose).toHaveBeenCalledTimes(1);
    expect(screen.getByRole("table")).toBeInTheDocument();
    expect(screen.getByRole("columnheader", { name: "Party Name" })).toBeInTheDocument();
  });
});
