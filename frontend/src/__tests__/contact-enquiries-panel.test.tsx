import React from "react";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { ContactEnquiriesPanel } from "@/components/admin/ContactEnquiriesPanel";
import { BffApiError } from "@/lib/bff-client";

const mockBffFetch = vi.fn();

vi.mock("@/lib/bff-client", async () => {
  const actual = await vi.importActual<typeof import("@/lib/bff-client")>("@/lib/bff-client");
  return {
    ...actual,
    bffFetch: (...args: unknown[]) => mockBffFetch(...args),
  };
});

describe("ContactEnquiriesPanel", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("renders enquiries, opens detail dialog, and updates status", async () => {
    const enquiry = {
      id: "enq-1",
      name: "Alice",
      email: "alice@example.com",
      company: "Acme",
      subject: "Demo Request",
      message: "Please schedule a demo.",
      status: "new",
      reviewed_by: null,
      created_at: "2026-12-29T00:00:00Z",
      updated_at: "2026-12-29T00:00:00Z",
    };
    mockBffFetch.mockResolvedValueOnce({ items: [enquiry], total: 1 });
    render(<ContactEnquiriesPanel />);

    await waitFor(() => expect(screen.getByText("Demo Request")).toBeInTheDocument());
    fireEvent.click(screen.getByRole("button", { name: "View" }));
    expect(screen.getByText("Please schedule a demo.")).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "Close" }));

    mockBffFetch.mockResolvedValueOnce({ ...enquiry, status: "in_review" });
    fireEvent.change(screen.getByLabelText("Update status for Demo Request"), {
      target: { value: "in_review" },
    });
    await waitFor(() =>
      expect(screen.getByText(/Enquiry status updated to in review/i)).toBeInTheDocument()
    );
  });

  it("shows empty state when no enquiries match", async () => {
    mockBffFetch.mockResolvedValueOnce({ items: [], total: 0 });
    render(<ContactEnquiriesPanel />);
    await waitFor(() =>
      expect(screen.getByText("No contact enquiries found.")).toBeInTheDocument()
    );
  });

  it("handles 403 Forbidden cleanly", async () => {
    mockBffFetch.mockRejectedValueOnce(new BffApiError("Forbidden", 403, "forbidden"));
    render(<ContactEnquiriesPanel />);
    await waitFor(() =>
      expect(screen.getByText(/403 Forbidden/i)).toBeInTheDocument()
    );
  });
});
