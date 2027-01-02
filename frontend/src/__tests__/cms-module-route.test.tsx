import React from "react";
import { render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { CmsModuleRoute } from "@/components/cms/CmsModuleRoute";
import { BffApiError, bffFetch } from "@/lib/bff-client";

const hoisted = vi.hoisted(() => ({ replace: vi.fn() }));

vi.mock("next/navigation", () => ({
  useRouter: () => ({ replace: hoisted.replace, push: vi.fn() }),
}));

vi.mock("@/lib/bff-client", () => {
  class MockBffApiError extends Error {
    status: number;
    code: string;
    constructor(message: string, status: number, code = "api_error") {
      super(message);
      this.status = status;
      this.code = code;
    }
  }
  return {
    BffApiError: MockBffApiError,
    bffFetch: vi.fn(),
    bffApi: { cms: {} },
  };
});

vi.mock("@/components/cms/CmsAdminClient", () => ({
  CmsAdminClient: (props: { platformPermissions: string[]; roleName: string; subject: string; initialTab: string }) => (
    <div>
      stub-cms:{props.initialTab}:{props.roleName}:{props.subject}:{props.platformPermissions.join(",")}
    </div>
  ),
  CMS_TABS: [],
}));

const mockFetch = vi.mocked(bffFetch);

describe("CmsModuleRoute client guard (static-export compatible)", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("redirects to login with safe next on 401 and renders no CMS content", async () => {
    mockFetch.mockRejectedValue(new BffApiError("Authentication required", 401));
    render(<CmsModuleRoute tab="seo" nextPath="/admin/cms/seo" />);
    await waitFor(() => expect(hoisted.replace).toHaveBeenCalledWith("/login?next=%2Fadmin%2Fcms%2Fseo"));
    expect(screen.queryByText(/stub-cms/)).not.toBeInTheDocument();
  });

  it("shows an explicit denied state on 403 and renders no CMS content", async () => {
    mockFetch.mockRejectedValue(new BffApiError("CMS administrator access required", 403));
    render(<CmsModuleRoute tab="dashboard" nextPath="/admin/cms/dashboard" />);
    await waitFor(() => expect(screen.getByText(/403 Forbidden/)).toBeInTheDocument());
    expect(screen.queryByText(/stub-cms/)).not.toBeInTheDocument();
    expect(hoisted.replace).not.toHaveBeenCalled();
  });

  it("renders the CMS client with session context on 200", async () => {
    mockFetch.mockResolvedValue({
      authorized: true,
      role: "super_admin",
      subject: "super@erasyntech.test",
      platform_permissions: ["cms:page:read", "cms:page:publish"],
    });
    render(<CmsModuleRoute tab="media" nextPath="/admin/cms/media" />);
    await waitFor(() =>
      expect(
        screen.getByText("stub-cms:media:super_admin:super@erasyntech.test:cms:page:read,cms:page:publish")
      ).toBeInTheDocument()
    );
    expect(hoisted.replace).not.toHaveBeenCalled();
  });
});
