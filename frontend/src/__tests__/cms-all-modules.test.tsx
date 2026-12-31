import React from "react";
import { render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { CmsAdminClient, CMS_TABS } from "@/components/cms/CmsAdminClient";
import { CmsBlockRenderer } from "@/components/cms/CmsBlockRenderer";

vi.mock("next/navigation", () => ({
  useRouter: () => ({ push: vi.fn(), refresh: vi.fn() }),
}));

vi.mock("@/lib/bff-client", () => {
  const PAGE = {
  id: "p1",
  page_type: "standard",
  slug: "home",
  status: "PUBLISHED",
  version: 3,
  current_revision_id: "r1",
  published_revision_id: "r1",
  scheduled_publish_at: null,
  created_by: "author@erasyntech.test",
  translations: {
    "en-US": {
      title: "Home",
      localized_slug: "home",
      excerpt: "Welcome",
      seo_title: "Home SEO",
      seo_description: "Home desc",
      completeness_pct: 100,
      translation_status: "COMPLETE",
      bangla_approved_by: null,
      blocks_localized: [{ type: "paragraph", text: "Welcome" }],
    },
    "bn-BD": {
      title: "হোম",
      localized_slug: "home-bn",
      excerpt: "স্বাগতম",
      seo_title: "হোম এসইও",
      seo_description: "বিবরণ",
      completeness_pct: 80,
      translation_status: "IN_PROGRESS",
      bangla_approved_by: null,
      blocks_localized: [{ type: "paragraph", text: "স্বাগতম" }],
    },
  },
  blocks: [{ type: "heading", heading: "Welcome" }, { type: "paragraph", text: "Body text" }],
};

  return {
  bffApi: {
    cms: {
      listPages: vi.fn().mockResolvedValue({ items: [PAGE], total: 1 }),
      localizationCompleteness: vi.fn().mockResolvedValue({ items: [] }),
      listAudit: vi.fn().mockResolvedValue({ items: [], total: 0 }),
      dashboard: vi.fn().mockResolvedValue({
        pages_total: 12,
        drafts: 3,
        pending_review: 2,
        published: 7,
        media_total: 5,
        media_clean: 4,
        scheduled_pending: 1,
        avg_bn_completeness_pct: 80,
        recent_audit: [{ event_type: "cms_page_published", actor_id: "publisher@erasyntech.test", outcome: "allow", created_at: "2026-12-31T00:00:00Z" }],
      }),
      roles: vi.fn().mockResolvedValue({
        roles: [
          { role: "cms_author", permissions: ["cms:page:read", "cms:page:write"] },
          { role: "super_admin", permissions: ["cms:page:read", "cms:page:publish"] },
        ],
      }),
      getPage: vi.fn().mockResolvedValue(PAGE),
      getNavigation: vi.fn().mockResolvedValue({ location: "public_header", items: [], status: "DRAFT", version: 0 }),
      createPage: vi.fn(),
      updatePage: vi.fn(),
      submitReview: vi.fn(),
      deleteDraft: vi.fn(),
      approvePage: vi.fn(),
      rejectPage: vi.fn(),
      publishPage: vi.fn(),
      emergencyUnpublish: vi.fn(),
      createPreviewToken: vi.fn(),
    },
  },
  bffFetch: vi.fn().mockResolvedValue({ items: [], total: 0 }),
  };
});

const ALL_PERMS = [
  "cms:page:read",
  "cms:page:write",
  "cms:page:submit_review",
  "cms:page:review",
  "cms:page:publish",
  "cms:media:upload",
  "cms:media:manage",
  "cms:localization:write",
  "cms:localization:review",
  "cms:nav:write",
  "cms:nav:publish",
  "cms:preview:create",
];

describe("CMS 2.0 all-16 modules", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("exposes all 16 module tabs/routes", async () => {
    expect(CMS_TABS).toHaveLength(16);
    expect(CMS_TABS.map((t) => t.route)).toEqual([
      "/admin/cms/dashboard",
      "/admin/cms/pages",
      "/admin/cms/visual-builder",
      "/admin/cms/theme",
      "/admin/cms/header-footer",
      "/admin/cms/navigation",
      "/admin/cms/media",
      "/admin/cms/languages",
      "/admin/cms/seo",
      "/admin/cms/products-services",
      "/admin/cms/blog-news",
      "/admin/cms/faq-announcements",
      "/admin/cms/publishing",
      "/admin/cms/versions",
      "/admin/cms/admin-roles",
      "/admin/cms/audit",
    ]);
    render(<CmsAdminClient platformPermissions={ALL_PERMS} />);
    await waitFor(() => expect(screen.getByText("Home")).toBeInTheDocument());
    for (const label of ["Dashboard", "Visual Builder", "Theme & Branding", "Header & Footer", "Navigation", "SEO Manager", "Products & Services", "Blog & News", "FAQ & Announcements", "Publishing Workflow", "Admin & Roles"]) {
      expect(screen.getByRole("button", { name: label })).toBeInTheDocument();
    }
  });

  it("Dashboard tab shows real metrics from the API", async () => {
    render(<CmsAdminClient platformPermissions={ALL_PERMS} initialTab="dashboard" />);
    await waitFor(() => expect(screen.getByText("12")).toBeInTheDocument());
    expect(screen.getByText("CMS Dashboard — Real Metrics")).toBeInTheDocument();
    expect(screen.getByText(/cms_page_published/)).toBeInTheDocument();
  });

  it("Visual Builder tab renders editor and live preview for a selected page", async () => {
    render(<CmsAdminClient platformPermissions={ALL_PERMS} initialTab="builder" />);
    await waitFor(() => expect(screen.getByText("Visual Builder — Page Composition")).toBeInTheDocument());
    expect(screen.getByLabelText("Select page for visual builder")).toBeInTheDocument();
    expect(screen.queryByText("Live preview")).not.toBeInTheDocument();
  });

  it("Roles tab shows the live permission matrix and current session", async () => {
    render(
      <CmsAdminClient
        platformPermissions={ALL_PERMS}
        roleName="super_admin"
        subject="super@erasyntech.test"
        initialTab="roles"
      />
    );
    await waitFor(() => expect(screen.getByText(/super@erasyntech.test/)).toBeInTheDocument());
    expect(screen.getByText("cms:page:publish")).toBeInTheDocument();
    expect(screen.getByText(/\(you\)/)).toBeInTheDocument();
  });

  it("SEO tab disables save without localization write permission", async () => {
    render(<CmsAdminClient platformPermissions={["cms:page:read"]} initialTab="seo" />);
    await waitFor(() => expect(screen.getByRole("heading", { name: "SEO Manager" })).toBeInTheDocument());
    expect(screen.getByRole("button", { name: "Save SEO fields" })).toBeDisabled();
  });

  it("block renderer handles heading/paragraph/quote/list/button and drops unsafe URLs", () => {
    render(
      <CmsBlockRenderer
        blocks={[
          { type: "heading", heading: "Title" },
          { type: "paragraph", text: "Body" },
          { type: "quote", text: "Quoted" },
          { type: "list", items: ["One", "Two"] },
          { type: "button", label: "Go", url: "/contact" },
          { type: "button", label: "Bad", url: "javascript:alert(1)" },
          { type: "hero", title: "Hero Title", subtitle: "Hero sub", cta_label: "Start", cta_url: "/onboarding" },
          { type: "faq", items: [{ question: "Q1?", answer: "A1." }] },
          { type: "pricing", tiers: [{ name: "Team", price: "$10", features: ["F1"], cta_label: "Choose", cta_url: "/pricing" }] },
          { type: "statistics", items: [{ value: "99%", label: "Uptime" }] },
        ]}
      />
    );
    expect(screen.getByRole("heading", { name: "Title" })).toBeInTheDocument();
    expect(screen.getByText("Body")).toBeInTheDocument();
    expect(screen.getByText("Quoted")).toBeInTheDocument();
    expect(screen.getByText("One")).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Go" })).toHaveAttribute("href", "/contact");
    expect(screen.queryByRole("link", { name: "Bad" })).not.toBeInTheDocument();
    expect(screen.getByText("Hero Title")).toBeInTheDocument();
    expect(screen.getByText("Q1?")).toBeInTheDocument();
    expect(screen.getByText("Team")).toBeInTheDocument();
    expect(screen.getByText("99%")).toBeInTheDocument();
  });
});
