import React from "react";
import { render, screen, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { PublicCmsContent } from "@/components/cms/PublicCmsContent";

vi.mock("@/components/i18n/LocaleProvider", () => ({
  useLocale: () => ({ locale: "en-US" }),
}));

describe("PublicCmsContent", () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("renders fallback when no published CMS page exists", async () => {
    vi.stubGlobal("fetch", vi.fn(async () => ({ ok: false, status: 404 })) as unknown as typeof fetch);
    render(<PublicCmsContent slug="home" fallback={<div>fallback-home</div>} />);
    expect(screen.getByText("fallback-home")).toBeInTheDocument();
    await waitFor(() => expect(fetch).toHaveBeenCalled());
  });

  it("renders published CMS content when available", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(async () => ({
        ok: true,
        json: async () => ({
          id: "p1",
          slug: "about",
          title: "About CMS",
          excerpt: "From CMS",
          status: "PUBLISHED",
          locale: "en-US",
          fallback_locale_used: false,
          blocks: [{ type: "heading", level: 2, text: "CMS Heading" }],
        }),
      })) as unknown as typeof fetch
    );
    render(<PublicCmsContent slug="about" fallback={<div>fallback-about</div>} />);
    expect(await screen.findByText("About CMS")).toBeInTheDocument();
    expect(screen.getByText("CMS Heading")).toBeInTheDocument();
    expect(screen.queryByText("fallback-about")).not.toBeInTheDocument();
  });
});
