import React from "react";
import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { AppShell } from "@/components/layout/AppShell";
import { AuthProvider } from "@/components/auth/AuthContext";
import { LocaleProvider } from "@/components/i18n/LocaleProvider";
import { ThemeProvider } from "@/components/theme/ThemeProvider";
import { Dialog } from "@/components/ui/Dialog";
import { DataTable } from "@/components/ui/DataTable";

vi.mock("next/navigation", () => ({
  useRouter: () => ({ push: vi.fn() }),
  usePathname: () => "/erp",
}));

describe("WCAG 2.1 AA Semantics & Keyboard Accessibility", () => {
  it("renders skip-to-content link targeting #main-content landmark in AppShell", () => {
    render(
      <AuthProvider>
        <ThemeProvider>
          <LocaleProvider>
            <AppShell>
              <h1>Workspace Heading</h1>
            </AppShell>
          </LocaleProvider>
        </ThemeProvider>
      </AuthProvider>
    );

    const skipLink = screen.getByRole("link", { name: /skip to main content/i });
    expect(skipLink).toHaveAttribute("href", "#main-content");
    const main = screen.getByRole("main");
    expect(main).toHaveAttribute("id", "main-content");
  });

  it("exposes dialog ARIA attributes and closes on Escape key", () => {
    const onClose = vi.fn();
    render(
      <Dialog
        open={true}
        onClose={onClose}
        title="Confirm Action"
        description="This action requires confirmation."
      >
        <p>Dialog body</p>
      </Dialog>
    );

    const dialog = screen.getByRole("dialog");
    expect(dialog).toHaveAttribute("aria-modal", "true");
    expect(dialog).toHaveAttribute("aria-labelledby", "dialog-title");
    expect(dialog).toHaveAttribute("aria-describedby", "dialog-description");

    fireEvent.keyDown(window, { key: "Escape" });
    expect(onClose).toHaveBeenCalledTimes(1);
  });

  it("renders semantic table headers with scope='col' in DataTable", () => {
    render(
      <DataTable
        columns={[
          { key: "code", header: "Code", render: (r: { id: string; code: string }) => r.code },
          { key: "name", header: "Name", render: (r: { id: string; name: string }) => r.name },
        ]}
        rows={[{ id: "1", code: "MOD-01", name: "Accounting" }]}
        getRowKey={(r) => r.id}
      />
    );

    const headers = screen.getAllByRole("columnheader");
    expect(headers).toHaveLength(2);
    for (const th of headers) {
      expect(th).toHaveAttribute("scope", "col");
    }
  });
});
