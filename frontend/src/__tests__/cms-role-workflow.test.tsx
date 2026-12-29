import React from "react";
import { render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { CmsAdminClient } from "@/components/cms/CmsAdminClient";

vi.mock("next/navigation", () => ({
  useRouter: () => ({ push: vi.fn(), refresh: vi.fn() }),
}));

vi.mock("@/lib/bff-client", () => ({
  bffApi: {
    cms: {
      listPages: vi.fn().mockResolvedValue({
        items: [
          {
            id: "p-review",
            page_type: "standard",
            slug: "erasyntech",
            status: "IN_REVIEW",
            version: 2,
            current_revision_id: "r-1",
            published_revision_id: null,
            scheduled_publish_at: null,
            translations: { "en-US": { title: "erasyn_software" } },
          },
          {
            id: "p-approved",
            page_type: "standard",
            slug: "ready-to-pub",
            status: "APPROVED",
            version: 3,
            current_revision_id: "r-2",
            published_revision_id: null,
            scheduled_publish_at: null,
            translations: { "en-US": { title: "Approved Page" } },
          },
        ],
        total: 2,
      }),
      localizationCompleteness: vi.fn().mockResolvedValue({ items: [] }),
      listAudit: vi.fn().mockResolvedValue({ items: [] }),
      createPage: vi.fn(),
      submitReview: vi.fn(),
      deleteDraft: vi.fn(),
      approvePage: vi.fn(),
      rejectPage: vi.fn(),
      publishPage: vi.fn(),
      emergencyUnpublish: vi.fn(),
      createPreviewToken: vi.fn(),
    },
  },
}));

describe("CMS Role-Based Action Matrix", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("Author sees Preview only (no Approve, Reject, or Publish)", async () => {
    render(
      <CmsAdminClient
        platformPermissions={[
          "cms:page:read",
          "cms:page:write",
          "cms:page:submit_review",
          "cms:preview:create",
        ]}
      />
    );
    await waitFor(() => expect(screen.getByText("erasyn_software")).toBeInTheDocument());
    expect(screen.getAllByRole("button", { name: /Preview/i }).length).toBeGreaterThanOrEqual(1);
    expect(screen.queryByRole("button", { name: /^Approve$/i })).not.toBeInTheDocument();
    expect(screen.queryByRole("button", { name: /^Reject$/i })).not.toBeInTheDocument();
    expect(screen.queryByRole("button", { name: /^Publish$/i })).not.toBeInTheDocument();
  });

  it("Reviewer sees Preview, Approve and Reject on IN_REVIEW (no Publish)", async () => {
    render(
      <CmsAdminClient
        platformPermissions={[
          "cms:page:read",
          "cms:page:review",
          "cms:preview:create",
        ]}
      />
    );
    await waitFor(() => expect(screen.getByText("erasyn_software")).toBeInTheDocument());
    expect(screen.getAllByRole("button", { name: /Preview/i }).length).toBeGreaterThanOrEqual(1);
    expect(screen.getByRole("button", { name: /^Approve$/i })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /^Reject$/i })).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: /^Publish$/i })).not.toBeInTheDocument();
  });

  it("Publisher sees Preview and Publish on APPROVED (no Approve or Reject)", async () => {
    render(
      <CmsAdminClient
        platformPermissions={[
          "cms:page:read",
          "cms:page:publish",
          "cms:preview:create",
        ]}
      />
    );
    await waitFor(() => expect(screen.getByText("Approved Page")).toBeInTheDocument());
    expect(screen.getAllByRole("button", { name: /Preview/i }).length).toBeGreaterThanOrEqual(1);
    expect(screen.getByRole("button", { name: /^Publish$/i })).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: /^Approve$/i })).not.toBeInTheDocument();
    expect(screen.queryByRole("button", { name: /^Reject$/i })).not.toBeInTheDocument();
  });

  it("fails closed when platformPermissions is omitted", async () => {
    render(<CmsAdminClient />);
    await waitFor(() => expect(screen.getByText("erasyn_software")).toBeInTheDocument());
    expect(screen.queryByRole("button", { name: /Preview/i })).not.toBeInTheDocument();
    expect(screen.queryByRole("button", { name: /^Approve$/i })).not.toBeInTheDocument();
    expect(screen.queryByRole("button", { name: /^Reject$/i })).not.toBeInTheDocument();
    expect(screen.queryByRole("button", { name: /^Publish$/i })).not.toBeInTheDocument();
  });
});
