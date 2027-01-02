import React from "react";
import { render, screen, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { CmsBlockRenderer } from "@/components/cms/CmsBlockRenderer";
import { PublicCmsContent } from "@/components/cms/PublicCmsContent";
import LandingPage from "@/app/page";

vi.mock("@/components/i18n/LocaleProvider", () => ({
  useLocale: () => ({ locale: "en-US" }),
}));

const HOME_CMS_PAGE = {
  id: "p1",
  slug: "home",
  title: "Erasyntech ERP — Modular Multi-Tenant Cloud ERP",
  excerpt: "Enterprise operations, modular by design.",
  status: "PUBLISHED",
  locale: "en-US",
  fallback_locale_used: false,
  blocks: [
    {
      type: "hero",
      title: "Enterprise operations, modular by design.",
      subtitle:
        "Erasyntech ERP delivers an isolated, database-per-customer SaaS platform for companies, businesses, organizations, and educational institutions. Start with an industry-tailored core and activate only the modules your teams need.",
      cta_label: "Explore Products",
      cta_url: "/products",
    },
    { type: "heading", heading: "Why Organizations Choose a Modular Architecture" },
    {
      type: "features",
      items: [
        {
          title: "Database-per-Customer Isolation",
          text: "Each customer operates in a dedicated tenant database managed through a central SaaS control registry to keep organizational records separated.",
        },
        {
          title: "Hybrid Onboarding Model",
          text: "Select your industry to receive a recommended ERP package, then enable additional core or custom modules as operations expand.",
        },
        {
          title: "Bilingual & Regional Readiness",
          text: "Built with English (en-US) and Bangla (bn-BD) support, multi-currency planning (BDT/USD), and configurable regional tax rules.",
        },
      ],
    },
    { type: "heading", heading: "Initial Target Industries" },
    {
      type: "list",
      items: ["Manufacturing", "Education", "Retail and Trading", "NGO and Non-profit", "Healthcare", "Services", "General Business"],
    },
    { type: "button", label: "Start Hybrid Onboarding", url: "/onboarding" },
  ],
};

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

  it("renders hero + heading + features as a two-column split hero with the right dark panel", () => {
    const { container } = render(
      <CmsBlockRenderer
        blocks={HOME_CMS_PAGE.blocks.slice(0, 3) as Array<Record<string, unknown>>}
      />,
    );

    const grid = container.querySelector("section");
    expect(grid).not.toBeNull();
    expect(grid?.className).toContain("lg:grid-cols-12");

    const title = screen.getByRole("heading", {
      level: 2,
      name: /Enterprise operations,\s*modular by design\./,
    });
    expect(title.parentElement?.className).toContain("lg:col-span-7");

    const panelTitle = screen.getByRole("heading", {
      level: 3,
      name: "Why Organizations Choose a Modular Architecture",
    });
    const panel = panelTitle.closest(".bg-slate-900");
    expect(panel).not.toBeNull();
    expect(panel?.parentElement?.className).toContain("lg:col-span-5");
    expect(panel?.textContent).toContain("Database-per-Customer Isolation");
    expect(panel?.textContent).toContain("Hybrid Onboarding Model");
    expect(panel?.textContent).toContain("Bilingual & Regional Readiness");

    expect(
      screen.queryByRole("heading", {
        level: 2,
        name: "Why Organizations Choose a Modular Architecture",
      }),
    ).not.toBeInTheDocument();
  });

  it("keeps standalone heroes full-width without inventing a right panel", () => {
    const { container } = render(
      <CmsBlockRenderer
        blocks={[{ type: "hero", title: "Pricing hero", cta_label: "Go", cta_url: "/pricing" }]}
      />,
    );

    const title = screen.getByRole("heading", { level: 2, name: "Pricing hero" });
    expect(title.parentElement?.className).toContain("lg:col-span-12");
    expect(container.querySelector(".bg-slate-900")).toBeNull();
  });

  it("keeps the landing split hero right panel visible before and after CMS hydration", async () => {
    let resolveFetch: (value: unknown) => void = () => {};
    const fetchPromise = new Promise((resolve) => {
      resolveFetch = resolve;
    });
    const fetchMock = vi.fn(() => fetchPromise as Promise<unknown>);
    vi.stubGlobal("fetch", fetchMock as unknown as typeof fetch);

    const element = await LandingPage({ params: Promise.resolve({}) });
    const { container } = render(element);

    // Initial SSR/static fallback: right panel is already rendered.
    const fallbackPanel = screen
      .getByText("Database-per-Customer Isolation")
      .closest(".bg-slate-900");
    expect(fallbackPanel).not.toBeNull();
    expect(fallbackPanel?.textContent).toContain("Why Organizations Choose a Modular Architecture");
    expect(fallbackPanel?.textContent).toContain("Hybrid Onboarding Model");
    expect(fallbackPanel?.textContent).toContain("Bilingual & Regional Readiness");
    expect(
      screen.getByRole("heading", { level: 3, name: "Why Organizations Choose a Modular Architecture" }),
    ).toBeInTheDocument();

    resolveFetch({
      ok: true,
      status: 200,
      json: async () => HOME_CMS_PAGE,
    });

    await waitFor(() => {
      expect(fetchMock).toHaveBeenCalled();
      expect(
        screen.getByRole("heading", {
          level: 2,
          name: /Enterprise operations,\s*modular by design\./,
        }),
      ).toBeInTheDocument();
    });

    const hydratedPanel = screen
      .getByText("Database-per-Customer Isolation")
      .closest(".bg-slate-900");
    expect(hydratedPanel).not.toBeNull();
    expect(hydratedPanel?.textContent).toContain("Why Organizations Choose a Modular Architecture");
    expect(hydratedPanel?.textContent).toContain("Hybrid Onboarding Model");
    expect(hydratedPanel?.textContent).toContain("Bilingual & Regional Readiness");
    expect(container.querySelector(".bg-slate-900")).not.toBeNull();

    // Non-hero fallback sections remain in place after CMS loads.
    expect(screen.getByText("Built for 6 core industries")).toBeInTheDocument();
  });

  it("keeps the landing split hero right panel when CMS is unavailable", async () => {
    const fetchMock = vi.fn(async () => ({ ok: false, status: 404 }));
    vi.stubGlobal("fetch", fetchMock as unknown as typeof fetch);

    const element = await LandingPage({ params: Promise.resolve({}) });
    render(element);

    const panel = screen
      .getByText("Database-per-Customer Isolation")
      .closest(".bg-slate-900");
    expect(panel).not.toBeNull();

    await waitFor(() => expect(fetchMock).toHaveBeenCalled());

    expect(
      screen.getByRole("heading", { level: 3, name: "Why Organizations Choose a Modular Architecture" }),
    ).toBeInTheDocument();
    expect(panel?.textContent).toContain("Database-per-Customer Isolation");
    expect(panel?.textContent).toContain("Hybrid Onboarding Model");
    expect(panel?.textContent).toContain("Bilingual & Regional Readiness");
  });
});
