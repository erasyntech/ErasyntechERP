import React from "react";
import { describe, it, expect, vi, beforeEach, afterEach } from "vitest";
import { render, screen, fireEvent, waitFor, cleanup } from "@testing-library/react";

const pushMock = vi.fn();

vi.mock("next/navigation", () => ({
  useRouter: () => ({ push: pushMock }),
}));

vi.mock("next/link", () => ({
  default: ({
    href,
    children,
    ...rest
  }: {
    href: string;
    children: React.ReactNode;
    className?: string;
  }) => (
    <a href={href} {...rest}>
      {children}
    </a>
  ),
}));

import { CmsAdminClient } from "@/components/cms/CmsAdminClient";
import CmsPreviewPage from "@/app/(public)/preview/page";
import { bffApi } from "@/lib/bff-client";

const samplePage = {
  id: "page-1",
  page_type: "standard" as const,
  slug: "about-us",
  status: "IN_REVIEW" as const,
  version: 2,
  current_revision_id: "rev-2",
  published_revision_id: null,
  scheduled_publish_at: null,
  created_by: "cms-author",
  blocks: [{ type: "paragraph", text: "Draft preview body." }],
  translations: {
    "en-US": {
      title: "About Erasyntech",
      localized_slug: "about-us",
      seo_title: "About Erasyntech",
      seo_description: "Company overview",
      completeness_pct: 100,
      translation_status: "IN_REVIEW",
      bangla_approved_by: null,
    },
  },
};

describe("CMS Preview Button Navigation & Rendering", () => {
  beforeEach(() => {
    vi.restoreAllMocks();
    pushMock.mockReset();
    vi.spyOn(bffApi.cms, "listPages").mockResolvedValue({
      items: [samplePage],
      total: 1,
      offset: 0,
      limit: 50,
    });
    vi.spyOn(bffApi.cms, "localizationCompleteness").mockResolvedValue({
      items: [],
      total: 0,
      offset: 0,
      limit: 50,
    });
    vi.spyOn(bffApi.cms, "listAudit").mockResolvedValue({
      items: [],
      total: 0,
      offset: 0,
      limit: 50,
    });
  });

  afterEach(() => {
    cleanup();
  });

  it("issues a fresh preview token and navigates new tab when popup is allowed", async () => {
    const createPreviewSpy = vi
      .spyOn(bffApi.cms, "createPreviewToken")
      .mockResolvedValue({
        token: "single-use-tok-1",
        expires_at: "2026-12-12T08:49:00Z",
      });

    const replaceMock = vi.fn();
    const fakePopup = {
      closed: false,
      opener: window,
      location: { href: "", replace: replaceMock },
      close: vi.fn(),
    } as unknown as Window;
    const openSpy = vi.spyOn(window, "open").mockReturnValue(fakePopup);

    render(<CmsAdminClient platformPermissions={["cms:preview:create"]} />);
    const previewBtn = await screen.findByRole("button", { name: /preview/i });
    fireEvent.click(previewBtn);

    await waitFor(() => {
      expect(createPreviewSpy).toHaveBeenCalledWith("page-1");
      expect(openSpy).toHaveBeenCalledWith("about:blank", "_blank");
      expect(fakePopup.opener).toBeNull();
      expect(replaceMock).toHaveBeenCalledWith(
        "/preview?token=single-use-tok-1&locale=en-US"
      );
    });
    expect(pushMock).not.toHaveBeenCalled();
  });

  it("falls back to same-tab navigation when browser popup blocker blocks window.open", async () => {
    vi.spyOn(bffApi.cms, "createPreviewToken").mockResolvedValue({
      token: "single-use-tok-2",
      expires_at: "2026-12-12T08:49:00Z",
    });
    vi.spyOn(window, "open").mockReturnValue(null);

    render(<CmsAdminClient platformPermissions={["cms:preview:create"]} />);
    const previewBtn = await screen.findByRole("button", { name: /preview/i });
    fireEvent.click(previewBtn);

    await waitFor(() => {
      expect(pushMock).toHaveBeenCalledWith(
        "/preview?token=single-use-tok-2&locale=en-US"
      );
    });
  });

  it("closes blank popup and shows error if preview token issuance fails", async () => {
    vi.spyOn(bffApi.cms, "createPreviewToken").mockRejectedValue(
      new Error("403 Forbidden: CMS preview permission required")
    );
    const closeMock = vi.fn();
    const fakePopup = {
      closed: false,
      opener: window,
      location: { href: "", replace: vi.fn() },
      close: closeMock,
    } as unknown as Window;
    vi.spyOn(window, "open").mockReturnValue(fakePopup);

    render(<CmsAdminClient platformPermissions={["cms:preview:create"]} />);
    const previewBtn = await screen.findByRole("button", { name: /preview/i });
    fireEvent.click(previewBtn);

    expect(
      await screen.findByText(/403 Forbidden: CMS preview permission required/i)
    ).toBeTruthy();
    expect(closeMock).toHaveBeenCalledTimes(1);
    expect(pushMock).not.toHaveBeenCalled();
  });

  it("renders preview content using the token exactly once", async () => {
    const fetchMock = vi.fn().mockResolvedValue(
      new Response(
        JSON.stringify({
          preview: true,
          page_id: "page-1",
          revision_id: "rev-2",
          locale: "en-US",
          title: "About Erasyntech (In Review)",
          blocks: [{ type: "paragraph", text: "Draft preview body." }],
        }),
        { status: 200 }
      )
    );
    vi.stubGlobal("fetch", fetchMock);

    const element = await CmsPreviewPage({
      searchParams: Promise.resolve({ token: "once-tok", locale: "en-US" }),
    });
    render(element);

    expect(fetchMock).toHaveBeenCalledTimes(1);
    expect(fetchMock).toHaveBeenCalledWith(
      expect.stringContaining("/api/v1/admin/cms/preview/exchange"),
      expect.objectContaining({
        method: "POST",
        cache: "no-store",
        body: JSON.stringify({ token: "once-tok", locale: "en-US" }),
      })
    );
    expect(screen.getByText("Single-Use CMS Preview")).toBeTruthy();
    expect(screen.getByText("About Erasyntech (In Review)")).toBeTruthy();
    expect(screen.getByText("Draft preview body.")).toBeTruthy();
  });

  it("rejects missing, replayed, and expired tokens safely with useful errors", async () => {
    const fetchSpy = vi.fn();
    vi.stubGlobal("fetch", fetchSpy);

    // Missing token does not even call BFF
    const missingEl = await CmsPreviewPage({
      searchParams: Promise.resolve({}),
    });
    render(missingEl);
    expect(fetchSpy).not.toHaveBeenCalled();
    expect(screen.getByText("Missing Preview Token")).toBeTruthy();

    cleanup();

    // Replayed token (410)
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(
        new Response(JSON.stringify({ detail: "Preview token already consumed" }), {
          status: 410,
        })
      )
    );
    const replayEl = await CmsPreviewPage({
      searchParams: Promise.resolve({ token: "used-tok" }),
    });
    render(replayEl);
    expect(screen.getByText("Preview Link Already Used")).toBeTruthy();

    cleanup();

    // Expired token (401)
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(
        new Response(JSON.stringify({ detail: "Preview token expired" }), {
          status: 401,
        })
      )
    );
    const expiredEl = await CmsPreviewPage({
      searchParams: Promise.resolve({ token: "expired-tok" }),
    });
    render(expiredEl);
    expect(screen.getByText("Preview Link Expired or Invalid")).toBeTruthy();
    expect(screen.getByText(/Preview token expired/i)).toBeTruthy();
  });
});
