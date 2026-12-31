"use client";

import React, { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { AlertTriangle, CheckCircle2, Eye, FileText, Globe, Plus, ShieldAlert } from "lucide-react";
import { PageHeader } from "@/components/layout/PageHeader";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/Card";
import {
  bffApi,
  bffFetch,
  type AdminCmsPageDto,
  type CmsAuditEventDto,
  type CmsLocalizationItemDto,
} from "@/lib/bff-client";
import { CmsBlockRenderer } from "@/components/cms/CmsBlockRenderer";

interface CmsMediaItemDto {
  id: string;
  filename: string;
  mime_type: string;
  byte_size: number;
  alt_text_en: string | null;
  alt_text_bn: string | null;
  visibility: string;
  scan_status: string;
  created_at: string;
}

interface CmsRevisionItemDto {
  id: string;
  page_id: string;
  revision_number: number;
  change_summary: string;
  created_by: string;
  created_at: string;
}

function formatDhakaTime(utcIso: string | null): string {
  if (!utcIso) return "Immediate";
  try {
    return new Intl.DateTimeFormat("en-GB", {
      timeZone: "Asia/Dhaka",
      dateStyle: "medium",
      timeStyle: "short",
    }).format(new Date(utcIso)) + " (Asia/Dhaka)";
  } catch {
    return utcIso;
  }
}

function statusTone(status: AdminCmsPageDto["status"]): "neutral" | "warning" | "info" | "success" | "danger" {
  if (status === "PUBLISHED") return "success";
  if (status === "APPROVED") return "info";
  if (status === "IN_REVIEW") return "warning";
  if (status === "ARCHIVED") return "danger";
  return "neutral";
}

export type CmsTabId =
  | "dashboard"
  | "pages"
  | "builder"
  | "theme"
  | "headerfooter"
  | "navigation"
  | "media"
  | "localization"
  | "seo"
  | "products"
  | "blog"
  | "faq"
  | "queue"
  | "revisions"
  | "roles"
  | "audit";

const CMS_TAB_DEFS: Array<[CmsTabId, string, string]> = [
  ["dashboard", "Dashboard", "/admin/cms/dashboard"],
  ["pages", "Website Pages", "/admin/cms/pages"],
  ["builder", "Visual Builder", "/admin/cms/visual-builder"],
  ["theme", "Theme & Branding", "/admin/cms/theme"],
  ["headerfooter", "Header & Footer", "/admin/cms/header-footer"],
  ["navigation", "Navigation", "/admin/cms/navigation"],
  ["media", "Media Library", "/admin/cms/media"],
  ["localization", "Languages", "/admin/cms/languages"],
  ["seo", "SEO Manager", "/admin/cms/seo"],
  ["products", "Products & Services", "/admin/cms/products-services"],
  ["blog", "Blog & News", "/admin/cms/blog-news"],
  ["faq", "FAQ & Announcements", "/admin/cms/faq-announcements"],
  ["queue", "Publishing Workflow", "/admin/cms/publishing"],
  ["revisions", "Version History", "/admin/cms/versions"],
  ["roles", "Admin & Roles", "/admin/cms/admin-roles"],
  ["audit", "Audit Log", "/admin/cms/audit"],
];

export const CMS_TABS: Array<{ id: CmsTabId; label: string; route: string }> = CMS_TAB_DEFS.map(
  ([id, label, route]) => ({ id, label, route })
);

export function CmsAdminClient({
  platformPermissions = [],
  roleName = "",
  subject = "",
  initialTab = "pages",
}: {
  platformPermissions?: string[];
  roleName?: string;
  subject?: string;
  initialTab?: CmsTabId;
} = {}) {
  const permSet = new Set(platformPermissions);
  const canPreview = permSet.has("cms:preview:create");
  const canWriteDraft = permSet.has("cms:page:write");
  const canSubmitReview = permSet.has("cms:page:submit_review");
  const canReview = permSet.has("cms:page:review");
  const canPublish = permSet.has("cms:page:publish");
  const canEmergencyUnpublish = permSet.has("cms:page:emergency_unpublish");
  const canNavWrite = permSet.has("cms:nav:write");
  const canNavPublish = permSet.has("cms:nav:publish");
  const canMediaUpload = permSet.has("cms:media:upload");
  const canMediaManage = permSet.has("cms:media:manage");
  const canLocalizationWrite = permSet.has("cms:localization:write");
  const canLocalizationReview = permSet.has("cms:localization:review");

  const router = useRouter();
  const [pages, setPages] = useState<AdminCmsPageDto[]>([]);
  const [locItems, setLocItems] = useState<CmsLocalizationItemDto[]>([]);
  const [auditItems, setAuditItems] = useState<CmsAuditEventDto[]>([]);
  const [activeTab, setActiveTab] = useState<CmsTabId>(() =>
    CMS_TABS.some((t) => t.id === initialTab) ? initialTab : "pages"
  );
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [previewingPageId, setPreviewingPageId] = useState<string | null>(null);
  const [confirmDeletePage, setConfirmDeletePage] = useState<AdminCmsPageDto | null>(null);
  const [deletingPageId, setDeletingPageId] = useState<string | null>(null);
  const [rejectingPage, setRejectingPage] = useState<AdminCmsPageDto | null>(null);
  const [rejectReason, setRejectReason] = useState("");
  const [submittingReject, setSubmittingReject] = useState(false);

  const [newSlug, setNewSlug] = useState("");
  const [newTitle, setNewTitle] = useState("");
  const [newBody, setNewBody] = useState("");
  const [auditEventFilter, setAuditEventFilter] = useState("");
  const [auditActorFilter, setAuditActorFilter] = useState("");
  const [auditDateFilter, setAuditDateFilter] = useState("");
  const [auditOffset, setAuditOffset] = useState(0);
  const [auditTotal, setAuditTotal] = useState(0);
  const [newPageType, setNewPageType] = useState("standard");
  // Dashboard (module 1)
  const [dashboardStats, setDashboardStats] = useState<Record<string, unknown> | null>(null);
  // Visual Builder (module 3)
  const [builderPageId, setBuilderPageId] = useState("");
  const [builderBlocks, setBuilderBlocks] = useState<Array<Record<string, unknown>>>([]);
  const [builderVersion, setBuilderVersion] = useState(0);
  const [builderSummary, setBuilderSummary] = useState("Visual builder update");
  // Theme & Branding (module 4) — persisted as a dedicated system page (no migration approved)
  const THEME_SLUG = "__site_theme__";
  const [themeSettings, setThemeSettings] = useState<Record<string, string>>({
    site_name: "",
    tagline: "",
    primary_color: "#5A00D6",
    accent_color: "#00D4FF",
    logo_asset_id: "",
    favicon_asset_id: "",
    font_family: "",
    footer_text: "",
    sign_in_label: "",
    get_started_label: "",
    get_started_href: "/register",
    footer_platform_heading: "",
    footer_workspaces_heading: "",
    footer_account_heading: "",
    copyright_text: "",
    header_config_json: "",
    footer_config_json: "",
  });
  // Navigation / Header & Footer (modules 5-6)
  const [navLocation, setNavLocation] = useState("public_header");
  const [navItems, setNavItems] = useState<Array<Record<string, unknown>>>([]);
  const [navStatus, setNavStatus] = useState("");
  // Languages (module 8) + SEO (module 9) editors share a page picker
  const [locPageId, setLocPageId] = useState("");
  const [locForm, setLocForm] = useState<Record<string, string>>({
    title: "",
    localized_slug: "",
    excerpt: "",
    seo_title: "",
    seo_description: "",
    body: "",
  });
  const [seoPageId, setSeoPageId] = useState("");
  const [seoLocale, setSeoLocale] = useState<"en-US" | "bn-BD">("en-US");
  const [seoForm, setSeoForm] = useState<Record<string, string>>({
    seo_title: "",
    seo_description: "",
    excerpt: "",
    localized_slug: "",
    og_image_asset_id: "",
  });
  // Media upload/edit (module 7)
  const [uploadName, setUploadName] = useState("");
  const [uploadB64, setUploadB64] = useState("");
  const [uploadMime, setUploadMime] = useState("image/png");
  const [uploadAltEn, setUploadAltEn] = useState("");
  const [uploadAltBn, setUploadAltBn] = useState("");
  const [uploadVisibility, setUploadVisibility] = useState("PUBLIC");
  const [mediaEdits, setMediaEdits] = useState<Record<string, { altEn: string; altBn: string; visibility: string }>>({});
  // Version History compare (module 14)
  const [revDetail, setRevDetail] = useState<Record<string, unknown> | null>(null);
  const [compareRevId, setCompareRevId] = useState("");
  const [compareDetail, setCompareDetail] = useState<Record<string, unknown> | null>(null);
  // Admin & Roles (module 15)
  const [roleMatrix, setRoleMatrix] = useState<Array<{ role: string; permissions: string[] }>>([]);
  // Publishing queue extras (module 13)
  const [queueLocales, setQueueLocales] = useState<Record<string, string[]>>({});
  const [queueSchedule, setQueueSchedule] = useState<Record<string, string>>({});

  // Media Library state (GET /api/v1/admin/cms/media)
  const [mediaItems, setMediaItems] = useState<CmsMediaItemDto[]>([]);
  const [mediaTotal, setMediaTotal] = useState(0);
  const [mediaOffset, setMediaOffset] = useState(0);
  const [mediaQuery, setMediaQuery] = useState("");
  const [mediaVisibility, setMediaVisibility] = useState("");
  const [mediaLoading, setMediaLoading] = useState(false);
  const [mediaError, setMediaError] = useState<string | null>(null);

  // Version History state (GET /api/v1/admin/cms/pages/{page_id}/revisions)
  const [revPageId, setRevPageId] = useState("");
  const [revItems, setRevItems] = useState<CmsRevisionItemDto[]>([]);
  const [revTotal, setRevTotal] = useState(0);
  const [revOffset, setRevOffset] = useState(0);
  const [revLoading, setRevLoading] = useState(false);
  const [revError, setRevError] = useState<string | null>(null);
  const [confirmRestoreRev, setConfirmRestoreRev] = useState<CmsRevisionItemDto | null>(null);
  const [restoringRevId, setRestoringRevId] = useState<string | null>(null);

  const loadMedia = useCallback(async (offset = 0, q = "", vis = "") => {
    setMediaLoading(true);
    setMediaError(null);
    try {
      const qs = new URLSearchParams({ offset: String(offset), limit: "25" });
      if (q.trim()) qs.set("q", q.trim());
      if (vis) qs.set("visibility", vis);
      const res = await bffFetch<{ items: CmsMediaItemDto[]; total: number }>(
        `/api/v1/admin/cms/media?${qs.toString()}`
      );
      setMediaItems(res.items ?? []);
      setMediaTotal(res.total ?? 0);
      setMediaOffset(offset);
    } catch (err) {
      setMediaError(err instanceof Error ? err.message : "Failed to load media library");
    } finally {
      setMediaLoading(false);
    }
  }, []);

  const loadRevisions = useCallback(async (pageId: string, offset = 0) => {
    if (!pageId) return;
    setRevLoading(true);
    setRevError(null);
    try {
      const qs = new URLSearchParams({ offset: String(offset), limit: "25" });
      const res = await bffFetch<{ items: CmsRevisionItemDto[]; total: number }>(
        `/api/v1/admin/cms/pages/${encodeURIComponent(pageId)}/revisions?${qs.toString()}`
      );
      setRevItems(res.items ?? []);
      setRevTotal(res.total ?? 0);
      setRevOffset(offset);
    } catch (err) {
      setRevError(err instanceof Error ? err.message : "Failed to load revision history");
    } finally {
      setRevLoading(false);
    }
  }, []);

  const handleConfirmRestore = async () => {
    if (!confirmRestoreRev) return;
    setRestoringRevId(confirmRestoreRev.id);
    setRevError(null);
    setNotice(null);
    try {
      await bffFetch(`/api/v1/admin/cms/pages/${encodeURIComponent(confirmRestoreRev.page_id)}/restore-revision`, {
        method: "POST",
        body: JSON.stringify({ target_revision_id: confirmRestoreRev.id }),
      });
      setNotice(`Restored revision #${confirmRestoreRev.revision_number}.`);
      setConfirmRestoreRev(null);
      await loadRevisions(confirmRestoreRev.page_id, revOffset);
      await loadAll();
    } catch (err) {
      setRevError(err instanceof Error ? err.message : "Failed to restore revision");
    } finally {
      setRestoringRevId(null);
    }
  };

  const loadAll = useCallback(async () => {
    try {
      setError(null);
      const [pRes, lRes] = await Promise.all([
        bffApi.cms.listPages(0, 100),
        bffApi.cms.localizationCompleteness(),
      ]);
      setPages(pRes.items);
      setLocItems(lRes.items);
      try {
        const aRes = await bffApi.cms.listAudit();
        setAuditItems(aRes.items);
      } catch {
        setAuditItems([]);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load CMS data");
    }
  }, []);

  useEffect(() => {
    let cancelled = false;
    Promise.all([bffApi.cms.listPages(0, 100), bffApi.cms.localizationCompleteness()])
      .then(async ([pRes, lRes]) => {
        if (cancelled) return;
        setPages(pRes.items);
        setLocItems(lRes.items);
        try {
          const aRes = await bffApi.cms.listAudit();
          if (!cancelled) setAuditItems(aRes.items);
        } catch {
          if (!cancelled) setAuditItems([]);
        }
      })
      .catch((err) => {
        if (!cancelled) {
          setError(err instanceof Error ? err.message : "Failed to load CMS data");
        }
      });
    return () => {
      cancelled = true;
    };
  }, []);

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newSlug.trim() || !newTitle.trim()) return;
    try {
      await bffApi.cms.createPage({
        page_type: newPageType,
        slug: newSlug.trim(),
        title_en: newTitle.trim(),
        blocks: [{ type: "paragraph", text: newBody.trim() || newTitle.trim() }],
      });
      setNewSlug("");
      setNewTitle("");
      setNewBody("");
      setNotice("Draft page created.");
      await loadAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Create failed");
    }
  };

  const handlePreview = async (pageId: string) => {
    setError(null);
    setNotice(null);
    setPreviewingPageId(pageId);

    // Open synchronously in the click handler so popup blockers allow the new tab.
    let previewWindow: Window | null = null;
    if (typeof window !== "undefined" && typeof window.open === "function") {
      try {
        previewWindow = window.open("about:blank", "_blank");
        if (previewWindow) {
          previewWindow.opener = null;
        }
      } catch {
        previewWindow = null;
      }
    }

    try {
      const tok = await bffApi.cms.createPreviewToken(pageId);
      if (!tok?.token) {
        throw new Error("Preview token was not returned by the server");
      }
      const previewUrl = `/preview?token=${encodeURIComponent(tok.token)}&locale=en-US`;
      setNotice(`Single-use preview token issued (expires ${formatDhakaTime(tok.expires_at)}).`);

      if (previewWindow && !previewWindow.closed) {
        if (typeof previewWindow.location?.replace === "function") {
          previewWindow.location.replace(previewUrl);
        } else {
          previewWindow.location.href = previewUrl;
        }
      } else {
        // Fallback to same-tab navigation if a popup blocker prevented opening a new tab.
        router.push(previewUrl);
      }
    } catch (err) {
      if (previewWindow && !previewWindow.closed) {
        previewWindow.close();
      }
      setError(err instanceof Error ? err.message : "Preview token failed");
    } finally {
      setPreviewingPageId(null);
    }
  };

  const handleEmergencyUnpublish = async (pageId: string) => {
    try {
      await bffApi.cms.emergencyUnpublish(pageId, "Admin emergency unpublish");
      setNotice("Page emergency-unpublished and added to revocation blocklist.");
      await loadAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Emergency unpublish failed");
    }
  };

  const flattenNav = (items: Array<Record<string, unknown>>): Array<Record<string, unknown>> => {
    const out: Array<Record<string, unknown>> = [];
    for (const it of items) {
      out.push({ label: String(it.label ?? ""), url: String(it.url ?? ""), _level: 0 });
      const kids = Array.isArray(it.children) ? (it.children as Array<Record<string, unknown>>) : [];
      for (const k of kids) out.push({ label: String(k.label ?? ""), url: String(k.url ?? ""), _level: 1 });
    }
    return out;
  };

  const nestNav = (rows: Array<Record<string, unknown>>): Array<Record<string, unknown>> => {
    type Node = { label: string; url: string; children: Array<{ label: string; url: string }> };
    const out: Node[] = [];
    for (const r of rows) {
      const clean = { label: String(r.label ?? "").trim(), url: String(r.url ?? "").trim() };
      if (!clean.label && !clean.url) continue;
      const last = out[out.length - 1];
      if (Number(r._level) === 1 && last) {
        out[out.length - 1] = { ...last, children: [...last.children, clean] };
      } else {
        out.push({ ...clean, children: [] });
      }
    }
    return out.map(({ children, label, url }) =>
      children.length ? { label, url, children } : { label, url }
    ) as Array<Record<string, unknown>>;
  };

  const moveItem = <T,>(arr: T[], idx: number, dir: -1 | 1): T[] => {
    const next = [...arr];
    const other = idx + dir;
    if (other < 0 || other >= arr.length) return next;
    const a = next[idx] as T;
    next[idx] = next[other] as T;
    next[other] = a;
    return next;
  };

  const loadDashboard = useCallback(async () => {
    try {
      if (typeof bffApi.cms.dashboard === "function") {
        setDashboardStats((await bffApi.cms.dashboard()) as Record<string, unknown>);
      }
    } catch {
      setDashboardStats(null);
    }
  }, []);

  const fetchAuditServer = useCallback(
    async (offset: number) => {
      try {
        const res = await bffApi.cms.listAudit({
          offset,
          limit: 25,
          event_type: auditEventFilter || undefined,
          actor: auditActorFilter || undefined,
          date: auditDateFilter || undefined,
        });
        setAuditItems(res.items);
        setAuditTotal(res.total ?? res.items.length);
        setAuditOffset(offset);
      } catch (err) {
        setError(err instanceof Error ? err.message : "Failed to load audit log");
      }
    },
    [auditEventFilter, auditActorFilter, auditDateFilter]
  );

  const loadRoles = useCallback(async () => {
    try {
      if (typeof bffApi.cms.roles === "function") {
        const res = await bffApi.cms.roles();
        setRoleMatrix(res.roles ?? []);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load roles");
    }
  }, []);

  const loadBuilderPage = useCallback(async (pageId: string) => {
    if (!pageId) return;
    try {
      const page = await bffApi.cms.getPage(pageId);
      setBuilderPageId(pageId);
      setBuilderBlocks(Array.isArray(page.blocks) ? (page.blocks as Array<Record<string, unknown>>) : []);
      setBuilderVersion(page.version);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load page for builder");
    }
  }, []);

  const saveBuilder = async () => {
    try {
      const page = await bffApi.cms.updatePage(builderPageId, builderVersion, builderBlocks, builderSummary || "Visual builder update");
      setBuilderVersion(page.version);
      setNotice("Visual builder changes saved as a new draft revision.");
      await loadAll();
      await loadBuilderPage(builderPageId);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Visual builder save failed");
    }
  };

  const bootstrapDefaultContent = async () => {
    if (!window.confirm("Create missing default CMS draft pages/navigation from built-in templates? Existing pages will not be overwritten.")) return;
    try {
      setError("");
      setNavStatus("Bootstrapping default CMS content (drafts)...");
      const { DEFAULT_PUBLIC_PAGES, DEFAULT_HEADER_NAV, DEFAULT_FOOTER_NAV } = await import("@/lib/cms-default-content");
      const existingSlugs = new Set(pages.map((p) => p.slug));
      let created = 0;
      for (const def of DEFAULT_PUBLIC_PAGES) {
        if (existingSlugs.has(def.slug)) continue;
        const createdPage = await bffApi.cms.createPage({
          page_type: def.page_type,
          slug: def.slug,
          title_en: def.title_en,
          seo_title_en: def.seo_title_en,
          seo_description_en: def.seo_description_en,
          blocks: def.blocks_en,
        });
        if (createdPage.current_revision_id) {
          try {
            await bffApi.cms.upsertTranslation(createdPage.current_revision_id, {
              locale: "bn-BD",
              title: def.title_bn,
              localized_slug: def.slug,
              excerpt: def.excerpt_bn ?? "",
              seo_title: def.seo_title_bn ?? "",
              seo_description: def.seo_description_bn ?? "",
              blocks: def.blocks_bn,
            });
          } catch {
            /* EN draft was created; BN translation can be completed in admin */
          }
        }
        created += 1;
      }
      // Bootstrap navigation draft (publish still requires normal workflow)
      try { await bffApi.cms.upsertNavigation("public_header", DEFAULT_HEADER_NAV as unknown as Array<Record<string, unknown>>, false); } catch { /* nav may already be managed */ }
      try { await bffApi.cms.upsertNavigation("public_footer", DEFAULT_FOOTER_NAV as unknown as Array<Record<string, unknown>>, false); } catch { /* nav may already be managed */ }
      await loadAll();
      setNavStatus(`Bootstrap complete. Created ${created} draft page(s). Review and publish through normal workflow.`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Bootstrap failed");
    }
  };

  const loadThemeSettings = useCallback(async () => {
    try {
      const themePage = pages.find((p) => p.slug === THEME_SLUG);
      if (!themePage) return;
      const full = await bffApi.cms.getPage(themePage.id);
      const blk = (full.blocks as Array<Record<string, unknown>>).find((b) => b.type === "site_settings");
      const s = (blk?.settings ?? {}) as Record<string, unknown>;
      setThemeSettings({
        site_name: String(s.site_name ?? ""),
        tagline: String(s.tagline ?? ""),
        primary_color: String(s.primary_color ?? "#5A00D6"),
        accent_color: String(s.accent_color ?? "#00D4FF"),
        logo_asset_id: String(s.logo_asset_id ?? ""),
        favicon_asset_id: String(s.favicon_asset_id ?? ""),
        font_family: String(s.font_family ?? ""),
        footer_text: String(s.footer_text ?? ""),
        sign_in_label: String(s.sign_in_label ?? ""),
        get_started_label: String(s.get_started_label ?? ""),
        get_started_href: String(s.get_started_href ?? "/register"),
        footer_platform_heading: String(s.footer_platform_heading ?? ""),
        footer_workspaces_heading: String(s.footer_workspaces_heading ?? ""),
        footer_account_heading: String(s.footer_account_heading ?? ""),
        copyright_text: String(s.copyright_text ?? ""),
        header_config_json: String(s.header_config_json ?? ""),
        footer_config_json: String(s.footer_config_json ?? ""),
      });
    } catch {
      /* theme settings are optional; defaults remain */
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [pages.length]);

  const saveTheme = async () => {
    try {
      const settingsBlock = { type: "site_settings", settings: { ...themeSettings } };
      const existing = pages.find((p) => p.slug === THEME_SLUG);
      if (!existing) {
        await bffApi.cms.createPage({
          page_type: "landing",
          slug: THEME_SLUG,
          title_en: "Site Theme Settings",
          blocks: [settingsBlock],
        });
        setNotice("Theme settings draft created. Submit → approve → publish it to apply site-wide.");
      } else {
        const full = await bffApi.cms.getPage(existing.id);
        await bffApi.cms.updatePage(existing.id, full.version, [settingsBlock], "Theme & branding update");
        setNotice("Theme settings saved as a new draft revision. Submit → approve → publish to apply site-wide.");
      }
      await loadAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Theme save failed");
    }
  };

  const loadNavigation = useCallback(async (location: string) => {
    try {
      if (typeof bffApi.cms.getNavigation === "function") {
        const nav = await bffApi.cms.getNavigation(location);
        setNavItems(flattenNav(Array.isArray(nav.items) ? (nav.items as Array<Record<string, unknown>>) : []));
        setNavStatus(nav.status ?? "");
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load navigation");
    }
  }, []);

  const saveNavigation = async (publish: boolean) => {
    try {
      await bffApi.cms.upsertNavigation(navLocation, nestNav(navItems), publish);
      setNotice(publish ? "Navigation published." : "Navigation draft saved.");
      await loadNavigation(navLocation);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Navigation save failed");
    }
  };

  const loadLocEditor = useCallback(
    async (pageId: string) => {
      setLocPageId(pageId);
      if (!pageId) return;
      try {
        const page = await bffApi.cms.getPage(pageId);
        const bn = page.translations["bn-BD"];
        const en = page.translations["en-US"];
        const bnBlocks = (bn?.blocks_localized ?? []) as Array<Record<string, unknown>>;
        setLocForm({
          title: bn?.title ?? "",
          localized_slug: bn?.localized_slug ?? "",
          excerpt: bn?.excerpt ?? "",
          seo_title: bn?.seo_title ?? "",
          seo_description: bn?.seo_description ?? "",
          body: bnBlocks.map((b) => String(b.text ?? b.content ?? "")).join("\n\n") || (en ? "" : ""),
        });
      } catch (err) {
        setError(err instanceof Error ? err.message : "Failed to load translation");
      }
    },
    []
  );

  const saveBnTranslation = async () => {
    try {
      const page = await bffApi.cms.getPage(locPageId);
      if (!page.current_revision_id) throw new Error("Page has no current revision");
      const blocks = (locForm.body ?? "").split(/\n\s*\n/).filter((t) => t.trim()).map((t) => ({ type: "paragraph", text: t.trim() }));
      await bffApi.cms.upsertTranslation(page.current_revision_id, {
        locale: "bn-BD",
        title: locForm.title,
        localized_slug: locForm.localized_slug,
        excerpt: locForm.excerpt,
        blocks_localized: blocks,
        seo_title: locForm.seo_title,
        seo_description: locForm.seo_description,
      });
      setNotice("Bangla translation saved on the current revision.");
      await loadAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Translation save failed");
    }
  };

  const approveBanglaCurrent = async () => {
    try {
      const page = pages.find((p) => p.id === locPageId);
      if (!page?.current_revision_id) throw new Error("Select a page first");
      await bffApi.cms.approveBangla(page.current_revision_id);
      setNotice("Bangla translation approved.");
      await loadAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Bangla approval failed");
    }
  };

  const loadSeoEditor = useCallback(async (pageId: string, locale: "en-US" | "bn-BD") => {
    setSeoPageId(pageId);
    setSeoLocale(locale);
    if (!pageId) return;
    try {
      const page = await bffApi.cms.getPage(pageId);
      const tr = page.translations[locale];
      setSeoForm({
        seo_title: tr?.seo_title ?? "",
        seo_description: tr?.seo_description ?? "",
        excerpt: tr?.excerpt ?? "",
        localized_slug: tr?.localized_slug ?? "",
        og_image_asset_id: String(tr?.og_image_asset_id ?? ""),
      });
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load SEO fields");
    }
  }, []);

  const saveSeo = async () => {
    try {
      const page = await bffApi.cms.getPage(seoPageId);
      if (!page.current_revision_id) throw new Error("Page has no current revision");
      const existing = page.translations[seoLocale];
      await bffApi.cms.upsertTranslation(page.current_revision_id, {
        locale: seoLocale,
        title: existing?.title ?? page.translations["en-US"]?.title ?? page.slug,
        localized_slug: seoForm.localized_slug,
        excerpt: seoForm.excerpt,
        blocks_localized: existing?.blocks_localized ?? page.blocks,
        seo_title: seoForm.seo_title,
        seo_description: seoForm.seo_description,
        og_image_asset_id: seoForm.og_image_asset_id || null,
      });
      setNotice("SEO fields saved for this locale.");
      await loadAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : "SEO save failed");
    }
  };

  const onMediaFile = (file: File | null) => {
    if (!file) return;
    const reader = new FileReader();
    reader.onload = () => {
      const result = String(reader.result ?? "");
      setUploadB64(result.includes(",") ? result.split(",").slice(1).join(",") : result);
      setUploadName(file.name);
      setUploadMime(file.type || "image/png");
    };
    reader.readAsDataURL(file);
  };

  const submitMediaUpload = async () => {
    try {
      const res = await bffApi.cms.uploadMedia({
        filename: uploadName,
        declared_mime: uploadMime,
        content_base64: uploadB64,
        alt_text_en: uploadAltEn,
        alt_text_bn: uploadAltBn,
        visibility: uploadVisibility,
      });
      setNotice(`Media uploaded (scan: ${String(res.scan_status ?? "unknown")}).`);
      setUploadB64("");
      setUploadName("");
      void loadMedia(0, mediaQuery, mediaVisibility);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Media upload failed");
    }
  };

  const saveMediaEdit = async (item: CmsMediaItemDto) => {
    const edit = mediaEdits[item.id] ?? { altEn: item.alt_text_en ?? "", altBn: item.alt_text_bn ?? "", visibility: item.visibility };
    try {
      await bffApi.cms.updateMedia(item.id, {
        alt_text_en: edit.altEn,
        alt_text_bn: edit.altBn,
        visibility: edit.visibility,
      });
      setNotice("Media asset updated.");
      void loadMedia(mediaOffset, mediaQuery, mediaVisibility);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Media update failed");
    }
  };

  const deleteMediaItem = async (item: CmsMediaItemDto) => {
    if (!window.confirm(`Quarantine/delete media "${item.filename}"? It will no longer be publicly available.`)) return;
    try {
      await bffApi.cms.deleteMedia(item.id);
      setNotice("Media asset quarantined/deleted.");
      void loadMedia(mediaOffset, mediaQuery, mediaVisibility);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Media delete failed");
    }
  };

  const loadRevDetail = async (pageId: string, revisionId: string, compare = false) => {
    try {
      const detail = await bffApi.cms.getRevision(pageId, revisionId);
      if (compare) setCompareDetail(detail as Record<string, unknown>);
      else setRevDetail(detail as Record<string, unknown>);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load revision detail");
    }
  };

  const runScheduled = async () => {
    try {
      const res = await bffApi.cms.runScheduled();
      setNotice(`Scheduled jobs executed: ${res.executed}.`);
      await loadAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to run scheduled jobs");
    }
  };

  useEffect(() => {
    const run = () => {
      if (activeTab === "dashboard") void loadDashboard();
      if (activeTab === "roles") void loadRoles();
      if (activeTab === "navigation" || activeTab === "headerfooter") void loadNavigation(navLocation);
      if (activeTab === "theme") void loadThemeSettings();
      if (activeTab === "audit") void fetchAuditServer(0);
    };
    void Promise.resolve().then(run);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [activeTab, navLocation]);

  const renderNavEditor = (kind: "header" | "footer" | "menu") => (
    <Card>
      <CardContent className="space-y-4 py-6">
        <h2 className="text-base font-semibold">
          {kind === "header" ? "Header & Footer — Global Chrome" : "Navigation Manager"}
        </h2>
        <div className="flex flex-wrap items-center gap-2">
          {(["public_header", "public_footer", "portal_help"] as const).map((loc) => (
            <Button
              key={loc}
              size="sm"
              variant={navLocation === loc ? "primary" : "outline"}
              onClick={() => setNavLocation(loc)}
            >
              {loc === "public_header" ? "Public Header" : loc === "public_footer" ? "Public Footer" : "Portal Help"}
            </Button>
          ))}
          <span className="text-xs text-slate-500">Current status: {navStatus || "— (not saved yet)"}</span>
        </div>
        <div className="space-y-2">
          {navItems.map((row, idx) => (
            <div key={idx} className="flex flex-wrap items-center gap-2">
              <select
                aria-label={`Item ${idx + 1} level`}
                className="rounded border border-slate-300 px-2 py-1.5 text-xs dark:border-slate-700 dark:bg-slate-900"
                value={String(Number(row._level ?? 0))}
                onChange={(e) => setNavItems((prev) => prev.map((r, i) => (i === idx ? { ...r, _level: Number(e.target.value) } : r)))}
              >
                <option value="0">Top level</option>
                <option value="1">Child of above</option>
              </select>
              <input aria-label={`Item ${idx + 1} label`} placeholder="Label" className="rounded border border-slate-300 px-2 py-1.5 text-sm dark:border-slate-700 dark:bg-slate-900" value={String(row.label ?? "")} onChange={(e) => setNavItems((prev) => prev.map((r, i) => (i === idx ? { ...r, label: e.target.value } : r)))} />
              <input aria-label={`Item ${idx + 1} URL`} placeholder="/path or https://…" className="rounded border border-slate-300 px-2 py-1.5 text-sm dark:border-slate-700 dark:bg-slate-900" value={String(row.url ?? "")} onChange={(e) => setNavItems((prev) => prev.map((r, i) => (i === idx ? { ...r, url: e.target.value } : r)))} />
              <Button size="sm" variant="outline" disabled={idx === 0} onClick={() => setNavItems((prev) => moveItem(prev, idx, -1))}>↑</Button>
              <Button size="sm" variant="outline" disabled={idx === navItems.length - 1} onClick={() => setNavItems((prev) => moveItem(prev, idx, 1))}>↓</Button>
              <Button size="sm" variant="outline" onClick={() => setNavItems((prev) => prev.filter((_, i) => i !== idx))}>Remove</Button>
            </div>
          ))}
        </div>
        <div className="flex flex-wrap gap-2">
          <Button size="sm" variant="outline" disabled={!canNavWrite} onClick={() => setNavItems((p) => [...p, { label: "", url: "", _level: 0 }])}>+ Add item</Button>
          <Button size="sm" disabled={!canNavWrite} onClick={() => void saveNavigation(false)}>Save draft</Button>
          <Button size="sm" disabled={!canNavPublish} onClick={() => void saveNavigation(true)}>Save &amp; publish</Button>
        </div>
        <div>
          <h3 className="mb-2 text-sm font-semibold">Live preview ({navLocation})</h3>
          <div className="rounded-lg border border-slate-200 p-3 dark:border-slate-700">
            {kind === "footer" || navLocation === "public_footer" ? (
              <footer className="flex flex-wrap gap-4 text-sm">
                {nestNav(navItems).map((it, i) => (
                  <span key={i}><a href={String(it.url || "#")} className="underline">{String(it.label)}</a></span>
                ))}
                {navItems.length === 0 ? <span className="text-slate-500">No footer items yet.</span> : null}
              </footer>
            ) : (
              <nav className="flex flex-wrap gap-4 text-sm">
                {nestNav(navItems).map((it, i) => (
                  <span key={i} className="inline-flex gap-2">
                    <a href={String(it.url || "#")} className="font-medium underline">{String(it.label)}</a>
                    {Array.isArray(it.children) ? (it.children as Array<Record<string, unknown>>).map((c, j) => (
                      <a key={j} href={String(c.url || "#")} className="text-slate-500 underline">{String(c.label)}</a>
                    )) : null}
                  </span>
                ))}
                {navItems.length === 0 ? <span className="text-slate-500">No header items yet (site falls back to built-in navigation).</span> : null}
              </nav>
            )}
          </div>
        </div>
      </CardContent>
    </Card>
  );

  return (
    <div className="mx-auto max-w-6xl space-y-6 p-6">
      <PageHeader
        title="CMS Administration"
        description="Manage website pages, bilingual localization (en-US / bn-BD), publishing queue, and audit trail."
        breadcrumbs={[
          { label: "Admin", href: "/admin" },
          { label: "CMS" },
        ]}
      />

      {error && (
        <div className="flex items-center gap-2 rounded-lg border border-red-300 bg-red-50 px-4 py-3 text-sm text-red-800 dark:border-red-800 dark:bg-red-950/40 dark:text-red-200">
          <AlertTriangle className="h-4 w-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}
      {notice && (
        <div className="flex items-center gap-2 rounded-lg border border-teal-300 bg-teal-50 px-4 py-3 text-sm text-teal-900 dark:border-teal-800 dark:bg-teal-950/40 dark:text-teal-200">
          <CheckCircle2 className="h-4 w-4 shrink-0" />
          <span>{notice}</span>
        </div>
      )}

      <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-5" aria-label="CMS Summary KPIs">
        <Card>
          <CardContent className="py-3">
            <p className="text-[11px] font-medium uppercase text-slate-500">Total Pages</p>
            <p className="mt-1 text-xl font-bold text-slate-900 dark:text-white">{pages.length}</p>
          </CardContent>
        </Card>
        <Card>
          <CardContent className="py-3">
            <p className="text-[11px] font-medium uppercase text-slate-500">Draft</p>
            <p className="mt-1 text-xl font-bold text-slate-700 dark:text-slate-200">
              {pages.filter((p) => p.status === "DRAFT").length}
            </p>
          </CardContent>
        </Card>
        <Card>
          <CardContent className="py-3">
            <p className="text-[11px] font-medium uppercase text-slate-500">In Review</p>
            <p className="mt-1 text-xl font-bold text-amber-700 dark:text-amber-400">
              {pages.filter((p) => p.status === "IN_REVIEW").length}
            </p>
          </CardContent>
        </Card>
        <Card>
          <CardContent className="py-3">
            <p className="text-[11px] font-medium uppercase text-slate-500">Published</p>
            <p className="mt-1 text-xl font-bold text-emerald-700 dark:text-emerald-400">
              {pages.filter((p) => p.status === "PUBLISHED").length}
            </p>
          </CardContent>
        </Card>
        <Card>
          <CardContent className="py-3">
            <p className="text-[11px] font-medium uppercase text-slate-500">Avg bn-BD</p>
            <p className="mt-1 text-xl font-bold text-[#5A00D6] dark:text-[#00D4FF]">
              {locItems.length === 0
                ? "—"
                : `${Math.round(
                    locItems.reduce((acc, item) => acc + item.bn_completeness_pct, 0) / locItems.length
                  )}%`}
            </p>
          </CardContent>
        </Card>
      </div>

      <div className="flex flex-wrap gap-2 border-b border-slate-200 pb-3 dark:border-slate-800">
        {CMS_TABS.map(({ id, label }) => (
          <Button
            key={id}
            size="sm"
            variant={activeTab === id ? "primary" : "outline"}
            onClick={() => {
              setActiveTab(id);
              if (id === "media") void loadMedia(0, mediaQuery, mediaVisibility);
              if (id === "revisions" && revPageId) void loadRevisions(revPageId, 0);
            }}
          >
            {label}
          </Button>
        ))}
      </div>

      {activeTab === "pages" && (
        <div className="space-y-6">
          <Card>
            <CardHeader>
              <CardTitle className="text-base">Bootstrap Default Public Content (Admin-assisted)</CardTitle>
            </CardHeader>
            <CardContent className="space-y-2 text-sm text-slate-600 dark:text-slate-300">
              <p>Creates missing default draft pages/locales/navigation from built-in templates using existing CMS APIs. No DB migration/auto-seed; review and publish through normal workflow.</p>
              <Button size="sm" variant="outline" onClick={() => void bootstrapDefaultContent()} disabled={!canWriteDraft}>
                Bootstrap missing default content
              </Button>
            </CardContent>
          </Card>
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2 text-base">
                <Plus className="h-4 w-4" /> Create Draft Page
              </CardTitle>
            </CardHeader>
            <CardContent>
              <form onSubmit={handleCreate} className="grid grid-cols-1 gap-3 sm:grid-cols-4">
                <input
                  className="rounded-lg border border-slate-300 px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-900"
                  placeholder="Slug (e.g. about-us)"
                  value={newSlug}
                  onChange={(e) => setNewSlug(e.target.value)}
                />
                <input
                  className="rounded-lg border border-slate-300 px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-900"
                  placeholder="English Title"
                  value={newTitle}
                  onChange={(e) => setNewTitle(e.target.value)}
                />
                <input
                  className="rounded-lg border border-slate-300 px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-900"
                  placeholder="Initial content block"
                  value={newBody}
                  onChange={(e) => setNewBody(e.target.value)}
                />
                <select
                  aria-label="Page type"
                  className="rounded-lg border border-slate-300 px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-900"
                  value={newPageType}
                  onChange={(e) => setNewPageType(e.target.value)}
                >
                  <option value="standard">Standard page</option>
                  <option value="landing">Landing page</option>
                  <option value="article">Article (Blog)</option>
                  <option value="faq_collection">FAQ collection</option>
                </select>
                <Button type="submit" size="sm">Save Draft</Button>
              </form>
            </CardContent>
          </Card>

          {pages.length === 0 ? (
            <Card>
              <CardContent className="py-10 text-center text-sm text-slate-500">
                <FileText className="mx-auto mb-2 h-8 w-8 text-slate-400" />
                No website pages created yet. Create your first draft page above.
              </CardContent>
            </Card>
          ) : (
            <div className="space-y-3">
              {pages.map((p) => (
                <Card key={p.id}>
                  <CardContent className="flex flex-wrap items-center justify-between gap-4 py-4">
                    <div>
                      <div className="flex items-center gap-2">
                        <span className="font-medium text-slate-900 dark:text-white">
                          {p.translations["en-US"]?.title ?? p.slug}
                        </span>
                        <Badge tone={statusTone(p.status)}>{p.status}</Badge>
                        <span className="text-xs text-slate-500">v{p.version}</span>
                      </div>
                      <p className="text-xs text-slate-500">
                        /en/{p.slug} · Scheduled: {formatDhakaTime(p.scheduled_publish_at)}
                      </p>
                    </div>
                    <div className="flex flex-wrap gap-2">
                      {canPreview && (
                        <Button
                          size="sm"
                          variant="outline"
                          disabled={previewingPageId === p.id}
                          onClick={() => handlePreview(p.id)}
                        >
                          <Eye className="mr-1 h-3.5 w-3.5" />{" "}
                          {previewingPageId === p.id ? "Opening..." : "Preview"}
                        </Button>
                      )}
                      {canWriteDraft && (
                        <Button
                          size="sm"
                          variant="outline"
                          onClick={() => {
                            setActiveTab("builder");
                            void loadBuilderPage(p.id);
                          }}
                        >
                          Edit in Builder
                        </Button>
                      )}
                      {p.status === "DRAFT" && (canSubmitReview || canWriteDraft) && (
                        <>
                          {canSubmitReview && (
                            <Button size="sm" onClick={() => bffApi.cms.submitReview(p.id).then(loadAll)}>
                              Submit Review
                            </Button>
                          )}
                          {canWriteDraft && (
                            <Button
                              size="sm"
                              variant="outline"
                              disabled={deletingPageId === p.id}
                              onClick={() => setConfirmDeletePage(p)}
                              className="border-red-300 text-red-700 hover:bg-red-50 dark:border-red-800 dark:text-red-300"
                            >
                              {deletingPageId === p.id ? "Deleting..." : "Delete Draft"}
                            </Button>
                          )}
                        </>
                      )}
                      {p.status === "IN_REVIEW" && canReview && (
                        <>
                          <Button size="sm" onClick={() => bffApi.cms.approvePage(p.id).then(loadAll)}>
                            Approve
                          </Button>
                          <Button
                            size="sm"
                            variant="outline"
                            onClick={() => {
                              setRejectingPage(p);
                              setRejectReason("");
                            }}
                            className="border-red-300 text-red-700 hover:bg-red-50 dark:border-red-800 dark:text-red-300"
                          >
                            Reject
                          </Button>
                        </>
                      )}
                      {p.status === "APPROVED" && canPublish && (
                        <Button size="sm" onClick={() => bffApi.cms.publishPage(p.id).then(loadAll)}>
                          Publish
                        </Button>
                      )}
                      {p.status === "PUBLISHED" && canEmergencyUnpublish && (
                        <Button size="sm" variant="outline" onClick={() => handleEmergencyUnpublish(p.id)}>
                          <ShieldAlert className="mr-1 h-3.5 w-3.5 text-red-600" /> Emergency Unpublish
                        </Button>
                      )}
                    </div>
                  </CardContent>
                </Card>
              ))}
            </div>
          )}
        </div>
      )}

      {confirmDeletePage && (
        <div
          role="dialog"
          aria-modal="true"
          aria-labelledby="delete-draft-dialog-title"
          className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4"
        >
          <Card className="w-full max-w-md">
            <CardHeader>
              <CardTitle id="delete-draft-dialog-title" className="text-base">
                Delete Draft?
              </CardTitle>
            </CardHeader>
            <CardContent className="space-y-4">
              <p className="text-sm text-slate-600 dark:text-slate-300">
                The draft{" "}
                <strong className="text-slate-900 dark:text-white">
                  {confirmDeletePage.translations["en-US"]?.title ?? confirmDeletePage.slug}
                </strong>{" "}
                will be safely archived (soft-deleted). Revision history and audit logs will be preserved.
              </p>
              <div className="flex justify-end gap-2">
                <Button
                  size="sm"
                  variant="outline"
                  disabled={deletingPageId !== null}
                  onClick={() => setConfirmDeletePage(null)}
                >
                  Cancel
                </Button>
                <Button
                  size="sm"
                  disabled={deletingPageId !== null}
                  className="bg-red-600 text-white hover:bg-red-700"
                  onClick={async () => {
                    const target = confirmDeletePage;
                    setDeletingPageId(target.id);
                    setError(null);
                    setNotice(null);
                    try {
                      await bffApi.cms.deleteDraft(target.id);
                      setConfirmDeletePage(null);
                      setNotice(
                        `Draft "${target.translations["en-US"]?.title ?? target.slug}" deleted.`
                      );
                      await loadAll();
                    } catch (err) {
                      setError(
                        err instanceof Error ? err.message : "Failed to delete draft"
                      );
                    } finally {
                      setDeletingPageId(null);
                    }
                  }}
                >
                  {deletingPageId === confirmDeletePage.id ? "Deleting..." : "Delete Draft"}
                </Button>
              </div>
            </CardContent>
          </Card>
        </div>
      )}

      {rejectingPage && (
        <div
          role="dialog"
          aria-modal="true"
          aria-labelledby="reject-page-dialog-title"
          className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4"
        >
          <Card className="w-full max-w-md">
            <CardHeader>
              <CardTitle id="reject-page-dialog-title" className="text-base">
                Reject Page & Return to Draft
              </CardTitle>
            </CardHeader>
            <CardContent className="space-y-4">
              <p className="text-sm text-slate-600 dark:text-slate-300">
                Provide a reason for returning{" "}
                <strong className="text-slate-900 dark:text-white">
                  {rejectingPage.translations["en-US"]?.title ?? rejectingPage.slug}
                </strong>{" "}
                to DRAFT.
              </p>
              <textarea
                rows={3}
                value={rejectReason}
                onChange={(e) => setRejectReason(e.target.value)}
                placeholder="Required rejection reason..."
                aria-label="Rejection reason"
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-900"
              />
              <div className="flex justify-end gap-2">
                <Button
                  size="sm"
                  variant="outline"
                  disabled={submittingReject}
                  onClick={() => {
                    setRejectingPage(null);
                    setRejectReason("");
                  }}
                >
                  Cancel
                </Button>
                <Button
                  size="sm"
                  disabled={submittingReject || !rejectReason.trim()}
                  className="bg-red-600 text-white hover:bg-red-700"
                  onClick={async () => {
                    if (!rejectReason.trim()) return;
                    const target = rejectingPage;
                    setSubmittingReject(true);
                    setError(null);
                    setNotice(null);
                    try {
                      await bffApi.cms.rejectPage(target.id, rejectReason.trim());
                      setRejectingPage(null);
                      setRejectReason("");
                      setNotice(
                        `Page "${target.translations["en-US"]?.title ?? target.slug}" rejected and returned to DRAFT.`
                      );
                      await loadAll();
                    } catch (err) {
                      setError(
                        err instanceof Error ? err.message : "Failed to reject page"
                      );
                    } finally {
                      setSubmittingReject(false);
                    }
                  }}
                >
                  {submittingReject ? "Rejecting..." : "Confirm Reject"}
                </Button>
              </div>
            </CardContent>
          </Card>
        </div>
      )}

      {activeTab === "queue" && (
        <Card>
          <CardContent className="space-y-4 py-6">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h2 className="text-base font-semibold">Publishing Workflow (four-eyes enforced by the BFF)</h2>
              <Button size="sm" variant="outline" onClick={() => void runScheduled()} disabled={!canPublish}>
                Run due scheduled jobs
              </Button>
            </div>
            {pages.filter((p) => p.status === "IN_REVIEW" || p.status === "APPROVED").length === 0 ? (
              <p className="text-center text-sm text-slate-500">
                All caught up — no content revisions awaiting review or publication.
              </p>
            ) : (
              <ul className="space-y-3 text-sm">
                {pages
                  .filter((p) => p.status === "IN_REVIEW" || p.status === "APPROVED")
                  .map((p) => (
                    <li key={p.id} className="flex flex-wrap items-center justify-between gap-2 border-b pb-2 dark:border-slate-800">
                      <span>
                        {p.slug} <Badge tone={statusTone(p.status)}>{p.status}</Badge>
                        <span className="ml-2 text-xs text-slate-500">by {p.created_by}</span>
                      </span>
                      <span className="flex flex-wrap items-center gap-2">
                        {p.status === "IN_REVIEW" && canReview && (
                          <>
                            <Button size="sm" onClick={() => { if (window.confirm(`Approve "${p.slug}"?`)) void bffApi.cms.approvePage(p.id).then(loadAll); }}>Approve</Button>
                            <Button size="sm" variant="outline" onClick={() => { setRejectingPage(p); setRejectReason(""); }}>Reject</Button>
                          </>
                        )}
                        {p.status === "APPROVED" && canPublish && (
                          <>
                            <label className="text-xs"><input type="checkbox" checked={(queueLocales[p.id] ?? ["en-US"]).includes("en-US")} onChange={(e) => setQueueLocales((s) => ({ ...s, [p.id]: [...new Set([...(s[p.id] ?? ["en-US"]), ...(e.target.checked ? ["en-US"] : [])])].filter((l) => e.target.checked || l !== "en-US") }))} /> EN</label>
                            <label className="text-xs"><input type="checkbox" checked={(queueLocales[p.id] ?? []).includes("bn-BD")} onChange={(e) => setQueueLocales((s) => ({ ...s, [p.id]: e.target.checked ? [...(s[p.id] ?? ["en-US"]), "bn-BD"] : (s[p.id] ?? []).filter((l) => l !== "bn-BD") }))} /> BN</label>
                            <input aria-label={`Schedule ${p.slug}`} type="datetime-local" className="rounded border border-slate-300 px-2 py-1 text-xs dark:border-slate-700 dark:bg-slate-900" value={queueSchedule[p.id] ?? ""} onChange={(e) => setQueueSchedule((s) => ({ ...s, [p.id]: e.target.value }))} />
                            <Button size="sm" onClick={() => { if (window.confirm(`Publish "${p.slug}"?`)) void bffApi.cms.publishPage(p.id, (queueLocales[p.id] ?? ["en-US"]).length ? queueLocales[p.id] ?? ["en-US"] : ["en-US"], queueSchedule[p.id] ? new Date(queueSchedule[p.id] as string).toISOString() : undefined).then(loadAll); }}>Publish</Button>
                          </>
                        )}
                      </span>
                    </li>
                  ))}
              </ul>
            )}
          </CardContent>
        </Card>
      )}

      {activeTab === "localization" && (
        <Card>
          <CardContent className="py-6">
            {locItems.length === 0 ? (
              <p className="text-center text-sm text-slate-500">
                <Globe className="mx-auto mb-2 h-6 w-6 text-slate-400" />
                No localization entries tracked yet.
              </p>
            ) : (
              <div className="space-y-2 text-sm">
                {locItems.map((item) => (
                  <div key={item.page_id} className="flex items-center justify-between border-b pb-2 dark:border-slate-800">
                    <span>{item.slug}</span>
                    <span>
                      bn-BD: {item.bn_completeness_pct}% ({item.bn_status}) ·{" "}
                      {item.bangla_approved ? "Bangla Approved" : "Awaiting Bangla Review"}
                    </span>
                  </div>
                ))}
              </div>
            )}
          </CardContent>
        </Card>
      )}

      {activeTab === "localization" && (
        <Card>
          <CardContent className="space-y-4 py-6">
            <h2 className="text-base font-semibold">Bangla (bn-BD) Translation Editor</h2>
            <div className="flex flex-wrap items-center gap-2">
              <select
                aria-label="Select page for translation editor"
                className="rounded-lg border border-slate-300 px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-900"
                value={locPageId}
                onChange={(e) => void loadLocEditor(e.target.value)}
              >
                <option value="">Select a website page…</option>
                {pages.map((p) => (<option key={p.id} value={p.id}>{p.slug} ({p.status})</option>))}
              </select>
              <Button size="sm" onClick={() => void saveBnTranslation()} disabled={!canLocalizationWrite || !locPageId}>Save bn-BD translation</Button>
              <Button size="sm" variant="outline" onClick={() => void approveBanglaCurrent()} disabled={!canLocalizationReview || !locPageId}>Approve Bangla</Button>
            </div>
            {locPageId && (
              <div className="grid gap-3 sm:grid-cols-2">
                <label className="space-y-1 text-xs font-medium">Bangla title
                  <input aria-label="Bangla title" className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-900" value={locForm.title} onChange={(e) => setLocForm((s) => ({ ...s, title: e.target.value }))} />
                </label>
                <label className="space-y-1 text-xs font-medium">Bangla slug
                  <input aria-label="Bangla slug" className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-900" value={locForm.localized_slug} onChange={(e) => setLocForm((s) => ({ ...s, localized_slug: e.target.value }))} />
                </label>
                <label className="space-y-1 text-xs font-medium">Excerpt
                  <input aria-label="Bangla excerpt" className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-900" value={locForm.excerpt} onChange={(e) => setLocForm((s) => ({ ...s, excerpt: e.target.value }))} />
                </label>
                <label className="space-y-1 text-xs font-medium">SEO title
                  <input aria-label="Bangla SEO title" className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-900" value={locForm.seo_title} onChange={(e) => setLocForm((s) => ({ ...s, seo_title: e.target.value }))} />
                </label>
                <label className="space-y-1 text-xs font-medium sm:col-span-2">SEO description
                  <input aria-label="Bangla SEO description" className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-900" value={locForm.seo_description} onChange={(e) => setLocForm((s) => ({ ...s, seo_description: e.target.value }))} />
                </label>
                <label className="space-y-1 text-xs font-medium sm:col-span-2">Body paragraphs (blank line between paragraphs)
                  <textarea aria-label="Bangla body paragraphs" rows={5} className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-900" value={locForm.body} onChange={(e) => setLocForm((s) => ({ ...s, body: e.target.value }))} />
                </label>
              </div>
            )}
            <p className="text-xs text-slate-500">Publishing bn-BD requires 100% completeness and separate Bangla editorial approval (four-eyes).</p>
          </CardContent>
        </Card>
      )}

      {activeTab === "media" && (
        <Card>
          <CardContent className="space-y-4 py-6">
            {canMediaUpload && (
              <div className="space-y-2 rounded-lg border border-slate-200 p-3 dark:border-slate-700">
                <p className="text-xs font-semibold">Upload media (scanned before use; SVG rejected)</p>
                <div className="flex flex-wrap items-center gap-2">
                  <input aria-label="Media file" type="file" accept="image/png,image/jpeg,image/webp,image/avif,application/pdf" onChange={(e) => onMediaFile(e.target.files?.[0] ?? null)} />
                  <input aria-label="Upload alt text English" placeholder="Alt text (EN)" className="rounded border border-slate-300 px-2 py-1.5 text-xs dark:border-slate-700 dark:bg-slate-900" value={uploadAltEn} onChange={(e) => setUploadAltEn(e.target.value)} />
                  <input aria-label="Upload alt text Bangla" placeholder="Alt text (BN)" className="rounded border border-slate-300 px-2 py-1.5 text-xs dark:border-slate-700 dark:bg-slate-900" value={uploadAltBn} onChange={(e) => setUploadAltBn(e.target.value)} />
                  <select aria-label="Upload visibility" className="rounded border border-slate-300 px-2 py-1.5 text-xs dark:border-slate-700 dark:bg-slate-900" value={uploadVisibility} onChange={(e) => setUploadVisibility(e.target.value)}>
                    <option value="PUBLIC">PUBLIC</option>
                    <option value="ADMIN_ONLY">ADMIN_ONLY</option>
                  </select>
                  <Button size="sm" variant="primary" disabled={!uploadB64 || !uploadName} onClick={() => void submitMediaUpload()}>Upload{uploadName ? ` ${uploadName}` : ""}</Button>
                </div>
              </div>
            )}
            <div className="grid grid-cols-1 gap-2 sm:grid-cols-4">
              <input
                type="text"
                aria-label="Search media assets"
                placeholder="Search filename or alt text..."
                value={mediaQuery}
                onChange={(e) => setMediaQuery(e.target.value)}
                className="rounded border border-slate-300 bg-white px-2.5 py-1.5 text-xs dark:border-slate-700 dark:bg-slate-900"
              />
              <select
                aria-label="Filter media visibility"
                value={mediaVisibility}
                onChange={(e) => setMediaVisibility(e.target.value)}
                className="rounded border border-slate-300 bg-white px-2.5 py-1.5 text-xs dark:border-slate-700 dark:bg-slate-900"
              >
                <option value="">All visibility</option>
                <option value="PUBLIC">PUBLIC</option>
                <option value="PRIVATE">PRIVATE</option>
              </select>
              <Button size="sm" variant="primary" onClick={() => void loadMedia(0, mediaQuery, mediaVisibility)}>
                Apply Filters
              </Button>
              <Button
                size="sm"
                variant="outline"
                onClick={() => {
                  setMediaQuery("");
                  setMediaVisibility("");
                  void loadMedia(0, "", "");
                }}
              >
                Reset
              </Button>
            </div>
            {mediaError && <p className="text-xs text-red-600">{mediaError}</p>}
            {mediaLoading ? (
              <p className="text-center text-sm text-slate-500">Loading media library…</p>
            ) : mediaItems.length === 0 ? (
              <p className="text-center text-sm text-slate-500">No media assets found.</p>
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs">
                  <thead>
                    <tr className="border-b text-slate-500 dark:border-slate-800">
                      <th className="py-2 pr-3">Filename</th>
                      <th className="py-2 pr-3">MIME</th>
                      <th className="py-2 pr-3">Size</th>
                      <th className="py-2 pr-3">Visibility</th>
                      <th className="py-2 pr-3">Scan</th>
                      <th className="py-2 pr-3">Alt (EN)</th>
                      <th className="py-2">Manage</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y dark:divide-slate-800">
                    {mediaItems.map((m) => (
                      <tr key={m.id}>
                        <td className="py-2 pr-3 font-medium">{m.filename}</td>
                        <td className="py-2 pr-3">{m.mime_type}</td>
                        <td className="py-2 pr-3">{m.byte_size} B</td>
                        <td className="py-2 pr-3">
                          <Badge tone={m.visibility === "PUBLIC" ? "success" : "warning"}>{m.visibility}</Badge>
                        </td>
                        <td className="py-2 pr-3">{m.scan_status}</td>
                        <td className="py-2 pr-3 text-slate-500">{m.alt_text_en || "—"}</td>
                        <td className="py-2">
                          {canMediaManage ? (
                            <span className="flex flex-wrap items-center gap-1">
                              <input aria-label={`Alt text EN for ${m.filename}`} placeholder="Alt EN" className="w-24 rounded border border-slate-300 px-1.5 py-1 dark:border-slate-700 dark:bg-slate-900" value={mediaEdits[m.id]?.altEn ?? m.alt_text_en ?? ""} onChange={(e) => setMediaEdits((prev) => ({ ...prev, [m.id]: { altEn: e.target.value, altBn: prev[m.id]?.altBn ?? m.alt_text_bn ?? "", visibility: prev[m.id]?.visibility ?? m.visibility } }))} />
                              <input aria-label={`Alt text BN for ${m.filename}`} placeholder="Alt BN" className="w-24 rounded border border-slate-300 px-1.5 py-1 dark:border-slate-700 dark:bg-slate-900" value={mediaEdits[m.id]?.altBn ?? m.alt_text_bn ?? ""} onChange={(e) => setMediaEdits((prev) => ({ ...prev, [m.id]: { altEn: prev[m.id]?.altEn ?? m.alt_text_en ?? "", altBn: e.target.value, visibility: prev[m.id]?.visibility ?? m.visibility } }))} />
                              <select aria-label={`Visibility for ${m.filename}`} className="rounded border border-slate-300 px-1.5 py-1 dark:border-slate-700 dark:bg-slate-900" value={mediaEdits[m.id]?.visibility ?? m.visibility} onChange={(e) => setMediaEdits((prev) => ({ ...prev, [m.id]: { altEn: prev[m.id]?.altEn ?? m.alt_text_en ?? "", altBn: prev[m.id]?.altBn ?? m.alt_text_bn ?? "", visibility: e.target.value } }))}>
                                <option value="PUBLIC">PUBLIC</option>
                                <option value="ADMIN_ONLY">ADMIN_ONLY</option>
                              </select>
                              <Button size="sm" variant="outline" onClick={() => void saveMediaEdit(m)}>Save</Button>
                              <Button size="sm" variant="outline" onClick={() => void deleteMediaItem(m)}>Delete</Button>
                            </span>
                          ) : (
                            <span className="text-slate-400">requires cms:media:manage</span>
                          )}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
            <div className="flex items-center justify-between text-xs text-slate-500">
              <span>Total: {mediaTotal}</span>
              <div className="flex gap-2">
                <Button size="sm" variant="outline" disabled={mediaOffset === 0} onClick={() => void loadMedia(Math.max(0, mediaOffset - 25), mediaQuery, mediaVisibility)}>
                  Prev
                </Button>
                <Button size="sm" variant="outline" disabled={mediaOffset + 25 >= mediaTotal} onClick={() => void loadMedia(mediaOffset + 25, mediaQuery, mediaVisibility)}>
                  Next
                </Button>
              </div>
            </div>
          </CardContent>
        </Card>
      )}

      {activeTab === "revisions" && (
        <Card>
          <CardContent className="space-y-4 py-6">
            <div className="flex flex-wrap items-center gap-2">
              <select
                aria-label="Select page for revision history"
                value={revPageId}
                onChange={(e) => {
                  const id = e.target.value;
                  setRevPageId(id);
                  if (id) void loadRevisions(id, 0);
                  else {
                    setRevItems([]);
                    setRevTotal(0);
                  }
                }}
                className="rounded border border-slate-300 bg-white px-2.5 py-1.5 text-xs dark:border-slate-700 dark:bg-slate-900"
              >
                <option value="">Select a website page…</option>
                {pages.map((p) => (
                  <option key={p.id} value={p.id}>
                    {p.slug} ({p.status})
                  </option>
                ))}
              </select>
            </div>
            {revError && <p className="text-xs text-red-600">{revError}</p>}
            {confirmRestoreRev && (
              <div className="flex flex-wrap items-center justify-between gap-2 rounded border border-amber-300 bg-amber-50 p-3 text-xs text-amber-900">
                <span>Confirm restore of revision #{confirmRestoreRev.revision_number}?</span>
                <div className="flex gap-2">
                  <Button size="sm" variant="outline" onClick={() => setConfirmRestoreRev(null)}>
                    Cancel
                  </Button>
                  <Button size="sm" variant="primary" disabled={restoringRevId === confirmRestoreRev.id} onClick={() => void handleConfirmRestore()}>
                    {restoringRevId === confirmRestoreRev.id ? "Restoring…" : "Confirm Restore"}
                  </Button>
                </div>
              </div>
            )}
            {revLoading ? (
              <p className="text-center text-sm text-slate-500">Loading revisions…</p>
            ) : !revPageId ? (
              <p className="text-center text-sm text-slate-500">Select a page to view revision history.</p>
            ) : revItems.length === 0 ? (
              <p className="text-center text-sm text-slate-500">No revisions found for this page.</p>
            ) : (
              <div className="space-y-2 text-xs">
                {revItems.map((rev) => (
                  <div key={rev.id} className="flex flex-wrap items-center justify-between gap-2 border-b pb-2 dark:border-slate-800">
                    <span>
                      <strong>Rev #{rev.revision_number}</strong> · {rev.change_summary} · {rev.created_by}
                    </span>
                    <div className="flex items-center gap-2">
                      <span className="text-slate-500">{formatDhakaTime(rev.created_at)}</span>
                      <Button size="sm" variant="outline" onClick={() => void loadRevDetail(revPageId, rev.id)}>View</Button>
                      <Button size="sm" variant="outline" onClick={() => { setCompareRevId(rev.id); void loadRevDetail(revPageId, rev.id, true); if (!revDetail) setRevDetail(null); }}>Compare</Button>
                      {canWriteDraft && (
                        <Button size="sm" variant="outline" onClick={() => setConfirmRestoreRev(rev)}>
                          Restore
                        </Button>
                      )}
                    </div>
                  </div>
                ))}
              </div>
            )}
            {(revDetail || compareDetail) && (
              <div className="space-y-3">
                {revDetail && (
                  <div className="rounded-lg border border-slate-200 p-3 dark:border-slate-700">
                    <p className="mb-1 text-xs font-semibold">Revision #{String(revDetail.revision_number)} — {String(revDetail.change_summary ?? "")} ({String(revDetail.created_by ?? "")})</p>
                    <CmsBlockRenderer blocks={Array.isArray(revDetail.blocks) ? (revDetail.blocks as Array<Record<string, unknown>>) : []} />
                    <pre className="mt-2 max-h-48 overflow-auto rounded bg-slate-50 p-2 text-[10px] dark:bg-slate-800">{JSON.stringify(revDetail.blocks ?? [], null, 2)}</pre>
                  </div>
                )}
                {compareDetail && revDetail && String(compareDetail.id) !== String(revDetail.id) && (
                  <div className="rounded-lg border border-slate-200 p-3 dark:border-slate-700">
                    <p className="mb-1 text-xs font-semibold">Compare: Rev #{String(revDetail.revision_number)} vs Rev #{String(compareDetail.revision_number)} (selected: {compareRevId})</p>
                    <div className="grid gap-3 sm:grid-cols-2">
                      {[revDetail, compareDetail].map((d, di) => (
                        <div key={di}>
                          <p className="text-xs font-medium">Rev #{String(d.revision_number)}</p>
                          <CmsBlockRenderer blocks={Array.isArray(d.blocks) ? (d.blocks as Array<Record<string, unknown>>) : []} />
                        </div>
                      ))}
                    </div>
                  </div>
                )}
                {compareDetail && !revDetail && <p className="text-xs text-slate-500">Click View on another revision to compare against Rev #{String(compareDetail.revision_number)}.</p>}
              </div>
            )}
            {revPageId && (
              <div className="flex items-center justify-between text-xs text-slate-500">
                <span>Total: {revTotal}</span>
                <div className="flex gap-2">
                  <Button size="sm" variant="outline" disabled={revOffset === 0} onClick={() => void loadRevisions(revPageId, Math.max(0, revOffset - 25))}>
                    Prev
                  </Button>
                  <Button size="sm" variant="outline" disabled={revOffset + 25 >= revTotal} onClick={() => void loadRevisions(revPageId, revOffset + 25)}>
                    Next
                  </Button>
                </div>
              </div>
            )}
          </CardContent>
        </Card>
      )}

      {activeTab === "dashboard" && (
        <Card>
          <CardContent className="space-y-4 py-6">
            <h2 className="text-base font-semibold">CMS Dashboard — Real Metrics</h2>
            {dashboardStats ? (
              <>
                <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
                  {([
                    ["Total pages", dashboardStats.pages_total],
                    ["Drafts", dashboardStats.drafts],
                    ["Pending review", dashboardStats.pending_review],
                    ["Published", dashboardStats.published],
                    ["Media assets", dashboardStats.media_total],
                    ["Media clean", dashboardStats.media_clean],
                    ["Scheduled pending", dashboardStats.scheduled_pending],
                    ["Avg bn-BD completeness %", dashboardStats.avg_bn_completeness_pct],
                  ] as Array<[string, unknown]>).map(([label, value]) => (
                    <div key={String(label)} className="rounded-lg border border-slate-200 px-3 py-2 dark:border-slate-700">
                      <p className="text-[11px] font-medium uppercase text-slate-500">{label}</p>
                      <p className="mt-1 text-xl font-bold">{String(value ?? "—")}</p>
                    </div>
                  ))}
                </div>
                <div>
                  <h3 className="mb-2 text-sm font-semibold">Recent CMS activity</h3>
                  <div className="space-y-1 text-xs">
                    {Array.isArray(dashboardStats.recent_audit) && dashboardStats.recent_audit.length > 0 ? (
                      (dashboardStats.recent_audit as Array<Record<string, unknown>>).map((ev, i) => (
                        <div key={i} className="flex items-center justify-between border-b pb-1">
                          <span>{String(ev.event_type)} · {String(ev.actor_id)} → {String(ev.outcome)}</span>
                          <span className="text-slate-500">{formatDhakaTime(String(ev.created_at ?? "") || null)}</span>
                        </div>
                      ))
                    ) : (
                      <p className="text-slate-500">No recent activity recorded.</p>
                    )}
                  </div>
                </div>
              </>
            ) : (
              <p className="text-sm text-slate-500">Loading dashboard metrics…</p>
            )}
            <div className="flex flex-wrap gap-2">
              <Button size="sm" variant="outline" onClick={() => void runScheduled()} disabled={!canPublish}>
                Run due scheduled jobs
              </Button>
              <Button size="sm" variant="outline" onClick={() => setActiveTab("queue")}>Open Publishing Workflow</Button>
              <Button size="sm" variant="outline" onClick={() => setActiveTab("audit")}>Open Audit Log</Button>
            </div>
          </CardContent>
        </Card>
      )}

      {activeTab === "builder" && (
        <Card>
          <CardContent className="space-y-4 py-6">
            <h2 className="text-base font-semibold">Visual Builder — Page Composition</h2>
            <div className="flex flex-wrap items-center gap-2">
              <select
                aria-label="Select page for visual builder"
                className="rounded-lg border border-slate-300 px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-900"
                value={builderPageId}
                onChange={(e) => void loadBuilderPage(e.target.value)}
              >
                <option value="">Select a website page…</option>
                {pages.map((p) => (
                  <option key={p.id} value={p.id}>{p.slug} ({p.status})</option>
                ))}
              </select>
              <input
                aria-label="Change summary"
                className="rounded-lg border border-slate-300 px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-900"
                value={builderSummary}
                onChange={(e) => setBuilderSummary(e.target.value)}
                placeholder="Change summary"
              />
              <Button size="sm" onClick={() => void saveBuilder()} disabled={!canWriteDraft || !builderPageId}>
                Save as new revision
              </Button>
            </div>
            {builderPageId ? (
              <div className="grid gap-6 lg:grid-cols-2">
                <div className="space-y-3">
                  {builderBlocks.map((blk, idx) => (
                    <div key={idx} className="space-y-2 rounded-lg border border-slate-200 p-3 dark:border-slate-700">
                      <div className="flex items-center gap-2">
                        <select
                          aria-label={`Block ${idx + 1} type`}
                          className="rounded border border-slate-300 px-2 py-1 text-xs dark:border-slate-700 dark:bg-slate-900"
                          value={String(blk.type ?? "paragraph")}
                          onChange={(e) => setBuilderBlocks((prev) => prev.map((b, i) => (i === idx ? { ...b, type: e.target.value } : b)))}
                        >
                          <option value="heading">Heading</option>
                          <option value="paragraph">Paragraph</option>
                          <option value="richtext">Rich text</option>
                          <option value="quote">Quote</option>
                          <option value="button">Button</option>
                          <option value="image">Image</option>
                          <option value="list">List</option>
                          <option value="hero">Hero</option>
                          <option value="features">Features / Cards</option>
                          <option value="statistics">Statistics</option>
                          <option value="testimonials">Testimonials</option>
                          <option value="faq">FAQ items</option>
                          <option value="announcement">Announcement</option>
                          <option value="pricing">Pricing tiers</option>
                        </select>
                        <Button size="sm" variant="outline" disabled={idx === 0} onClick={() => setBuilderBlocks((prev) => moveItem(prev, idx, -1))}>↑</Button>
                        <Button size="sm" variant="outline" disabled={idx === builderBlocks.length - 1} onClick={() => setBuilderBlocks((prev) => moveItem(prev, idx, 1))}>↓</Button>
                        <Button size="sm" variant="outline" onClick={() => setBuilderBlocks((prev) => prev.filter((_, i) => i !== idx))}>Remove</Button>
                      </div>
                      {(blk.type === "button") ? (
                        <div className="flex gap-2">
                          <input aria-label="Button label" className="w-full rounded border border-slate-300 px-2 py-1 text-sm dark:border-slate-700 dark:bg-slate-900" placeholder="Button label" value={String(blk.label ?? blk.text ?? "")} onChange={(e) => setBuilderBlocks((prev) => prev.map((b, i) => (i === idx ? { ...b, label: e.target.value } : b)))} />
                          <input aria-label="Button URL" className="w-full rounded border border-slate-300 px-2 py-1 text-sm dark:border-slate-700 dark:bg-slate-900" placeholder="/contact or https://…" value={String(blk.url ?? "")} onChange={(e) => setBuilderBlocks((prev) => prev.map((b, i) => (i === idx ? { ...b, url: e.target.value } : b)))} />
                        </div>
                      ) : blk.type === "image" ? (
                        <div className="flex gap-2">
                          <select aria-label="Image asset" className="w-full rounded border border-slate-300 px-2 py-1 text-sm dark:border-slate-700 dark:bg-slate-900" value={String(blk.asset_id ?? "")} onChange={(e) => setBuilderBlocks((prev) => prev.map((b, i) => (i === idx ? { ...b, asset_id: e.target.value, url: (mediaItems.find((m) => m.id === e.target.value) as unknown as Record<string, unknown> | undefined)?.cdn_url ?? b.url ?? "" } : b)))}>
                            <option value="">Select media asset…</option>
                            {mediaItems.map((m) => (<option key={m.id} value={m.id}>{m.filename}</option>))}
                          </select>
                          <input aria-label="Image alt text" className="w-full rounded border border-slate-300 px-2 py-1 text-sm dark:border-slate-700 dark:bg-slate-900" placeholder="Alt text" value={String(blk.alt ?? "")} onChange={(e) => setBuilderBlocks((prev) => prev.map((b, i) => (i === idx ? { ...b, alt: e.target.value } : b)))} />
                        </div>
                      ) : blk.type === "hero" ? (
                        <div className="space-y-2">
                          <input aria-label="Hero title" className="w-full rounded border border-slate-300 px-2 py-1 text-sm dark:border-slate-700 dark:bg-slate-900" placeholder="Hero title" value={String(blk.title ?? "")} onChange={(e) => setBuilderBlocks((prev) => prev.map((b, i) => (i === idx ? { ...b, title: e.target.value } : b)))} />
                          <input aria-label="Hero subtitle" className="w-full rounded border border-slate-300 px-2 py-1 text-sm dark:border-slate-700 dark:bg-slate-900" placeholder="Subtitle" value={String(blk.subtitle ?? "")} onChange={(e) => setBuilderBlocks((prev) => prev.map((b, i) => (i === idx ? { ...b, subtitle: e.target.value } : b)))} />
                          <div className="flex gap-2">
                            <input aria-label="Hero CTA label" className="w-full rounded border border-slate-300 px-2 py-1 text-sm dark:border-slate-700 dark:bg-slate-900" placeholder="CTA label" value={String(blk.cta_label ?? "")} onChange={(e) => setBuilderBlocks((prev) => prev.map((b, i) => (i === idx ? { ...b, cta_label: e.target.value } : b)))} />
                            <input aria-label="Hero CTA URL" className="w-full rounded border border-slate-300 px-2 py-1 text-sm dark:border-slate-700 dark:bg-slate-900" placeholder="CTA URL" value={String(blk.cta_url ?? "")} onChange={(e) => setBuilderBlocks((prev) => prev.map((b, i) => (i === idx ? { ...b, cta_url: e.target.value } : b)))} />
                          </div>
                        </div>
                      ) : blk.type === "announcement" ? (
                        <div className="space-y-2">
                          <input aria-label="Announcement text" className="w-full rounded border border-slate-300 px-2 py-1 text-sm dark:border-slate-700 dark:bg-slate-900" placeholder="Announcement text" value={String(blk.text ?? "")} onChange={(e) => setBuilderBlocks((prev) => prev.map((b, i) => (i === idx ? { ...b, text: e.target.value } : b)))} />
                          <div className="flex gap-2">
                            <input aria-label="Announcement link label" className="w-full rounded border border-slate-300 px-2 py-1 text-sm dark:border-slate-700 dark:bg-slate-900" placeholder="Link label" value={String(blk.link_label ?? "")} onChange={(e) => setBuilderBlocks((prev) => prev.map((b, i) => (i === idx ? { ...b, link_label: e.target.value } : b)))} />
                            <input aria-label="Announcement link URL" className="w-full rounded border border-slate-300 px-2 py-1 text-sm dark:border-slate-700 dark:bg-slate-900" placeholder="Link URL" value={String(blk.link_url ?? "")} onChange={(e) => setBuilderBlocks((prev) => prev.map((b, i) => (i === idx ? { ...b, link_url: e.target.value } : b)))} />
                          </div>
                        </div>
                      ) : blk.type === "features" || blk.type === "cards" || blk.type === "statistics" || blk.type === "testimonials" || blk.type === "faq" || blk.type === "pricing" ? (
                        <div className="space-y-1">
                          <textarea
                            aria-label={`${String(blk.type)} items JSON`}
                            key={`${idx}-${String(blk.type)}`}
                            rows={5}
                            className="w-full rounded border border-slate-300 px-2 py-1 font-mono text-xs dark:border-slate-700 dark:bg-slate-900"
                            defaultValue={JSON.stringify(blk.type === "pricing" ? blk.tiers ?? [] : blk.items ?? [], null, 2)}
                            onBlur={(e) => {
                              try {
                                const parsed = JSON.parse(e.target.value) as unknown;
                                if (!Array.isArray(parsed)) throw new Error("not array");
                                setBuilderBlocks((prev) => prev.map((b, i) => (i === idx ? { ...b, [String(blk.type) === "pricing" ? "tiers" : "items"]: parsed } : b)));
                              } catch {
                                setError("Invalid JSON for block items — fix the JSON and blur again.");
                              }
                            }}
                          />
                          <p className="text-[11px] text-slate-500">Edit as JSON, then click away to apply. {String(blk.type) === "pricing" ? "Field: tiers[] {name, price, features[], cta_label, cta_url, featured}" : String(blk.type) === "faq" ? "Field: items[] {question, answer}" : String(blk.type) === "statistics" ? "Field: items[] {value, label}" : String(blk.type) === "testimonials" ? "Field: items[] {quote, author}" : "Field: items[] {title, text, icon?}"}</p>
                        </div>
                      ) : blk.type === "list" ? (
                        <textarea aria-label="List items, one per line" rows={3} className="w-full rounded border border-slate-300 px-2 py-1 text-sm dark:border-slate-700 dark:bg-slate-900" placeholder={"One item per line"} value={(Array.isArray(blk.items) ? (blk.items as string[]).join("\n") : "")} onChange={(e) => setBuilderBlocks((prev) => prev.map((b, i) => (i === idx ? { ...b, items: e.target.value.split("\n").filter(Boolean) } : b)))} />
                      ) : (
                        <textarea aria-label="Block text" rows={2} className="w-full rounded border border-slate-300 px-2 py-1 text-sm dark:border-slate-700 dark:bg-slate-900" placeholder={blk.type === "heading" ? "Heading text" : "Block text"} value={String(blk.text ?? blk.heading ?? blk.content ?? "")} onChange={(e) => setBuilderBlocks((prev) => prev.map((b, i) => (i === idx ? { ...b, ...(String(b.type) === "heading" ? { heading: e.target.value } : { text: e.target.value }) } : b)))} />
                      )}
                    </div>
                  ))}
                  <div className="flex gap-2">
                    <Button size="sm" variant="outline" onClick={() => setBuilderBlocks((p) => [...p, { type: "paragraph", text: "" }])}>+ Paragraph</Button>
                    <Button size="sm" variant="outline" onClick={() => setBuilderBlocks((p) => [...p, { type: "heading", heading: "" }])}>+ Heading</Button>
                    <Button size="sm" variant="outline" onClick={() => setBuilderBlocks((p) => [...p, { type: "image", asset_id: "", alt: "" }])}>+ Image</Button>
                    <Button size="sm" variant="outline" onClick={() => setBuilderBlocks((p) => [...p, { type: "button", label: "", url: "" }])}>+ Button</Button>
                    <Button size="sm" variant="outline" onClick={() => setBuilderBlocks((p) => [...p, { type: "list", items: [] }])}>+ List</Button>
                    <Button size="sm" variant="outline" onClick={() => setBuilderBlocks((p) => [...p, { type: "quote", text: "" }])}>+ Quote</Button>
                    <Button size="sm" variant="outline" onClick={() => setBuilderBlocks((p) => [...p, { type: "hero", title: "", subtitle: "", cta_label: "", cta_url: "" }])}>+ Hero</Button>
                    <Button size="sm" variant="outline" onClick={() => setBuilderBlocks((p) => [...p, { type: "features", items: [{ title: "", text: "" }] }])}>+ Features</Button>
                    <Button size="sm" variant="outline" onClick={() => setBuilderBlocks((p) => [...p, { type: "faq", items: [{ question: "", answer: "" }] }])}>+ FAQ</Button>
                    <Button size="sm" variant="outline" onClick={() => setBuilderBlocks((p) => [...p, { type: "announcement", text: "" }])}>+ Announcement</Button>
                    <Button size="sm" variant="outline" onClick={() => setBuilderBlocks((p) => [...p, { type: "pricing", tiers: [{ name: "", price: "", features: [] }] }])}>+ Pricing</Button>
                  </div>
                </div>
                <div>
                  <h3 className="mb-2 text-sm font-semibold">Live preview</h3>
                  <div className="rounded-lg border border-slate-200 p-4 dark:border-slate-700">
                    <CmsBlockRenderer blocks={builderBlocks} />
                  </div>
                </div>
              </div>
            ) : (
              <p className="text-sm text-slate-500">Select a page to compose its content blocks.</p>
            )}
          </CardContent>
        </Card>
      )}

      {activeTab === "theme" && (
        <Card>
          <CardContent className="space-y-4 py-6">
            <h2 className="text-base font-semibold">Theme &amp; Branding</h2>
            <p className="text-xs text-slate-500">
              Global brand settings persist as a dedicated system page (`__site_theme__`) through the normal
              four-eyes workflow — submit, approve and publish it to apply site-wide. No schema migration is used.
            </p>
            <div className="grid gap-3 sm:grid-cols-2">
              {([
                ["site_name", "Site name"],
                ["tagline", "Tagline"],
                ["primary_color", "Primary color (hex)"],
                ["accent_color", "Accent color (hex)"],
                ["footer_text", "Footer text"],
              ] as const).map(([key, label]) => (
                <label key={key} className="space-y-1 text-xs font-medium">
                  {label}
                  <input
                    aria-label={label}
                    className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-900"
                    value={themeSettings[key]}
                    onChange={(e) => setThemeSettings((s) => ({ ...s, [key]: e.target.value }))}
                  />
                </label>
              ))}
              <label className="space-y-1 text-xs font-medium">
                Logo media asset
                <select
                  aria-label="Logo media asset"
                  className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-900"
                  value={themeSettings.logo_asset_id}
                  onChange={(e) => setThemeSettings((s) => ({ ...s, logo_asset_id: e.target.value }))}
                >
                  <option value="">No logo</option>
                  {mediaItems.map((m) => (<option key={m.id} value={m.id}>{m.filename}</option>))}
                </select>
              </label>
              <label className="space-y-1 text-xs font-medium">
                Favicon media asset
                <select
                  aria-label="Favicon media asset"
                  className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-900"
                  value={themeSettings.favicon_asset_id}
                  onChange={(e) => setThemeSettings((s) => ({ ...s, favicon_asset_id: e.target.value }))}
                >
                  <option value="">No favicon</option>
                  {mediaItems.map((m) => (<option key={m.id} value={m.id}>{m.filename}</option>))}
                </select>
              </label>
              <label className="space-y-1 text-xs font-medium">
                Typography (font family)
                <select
                  aria-label="Typography font family"
                  className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-900"
                  value={themeSettings.font_family}
                  onChange={(e) => setThemeSettings((s) => ({ ...s, font_family: e.target.value }))}
                >
                  <option value="">Default sans</option>
                  <option value="Georgia, 'Times New Roman', serif">Serif</option>
                  <option value="Verdana, Geneva, sans-serif">Verdana sans</option>
                  <option value="ui-monospace, monospace">Monospace</option>
                </select>
              </label>
              <label className="space-y-1 text-xs font-medium">
                Sign in label
                <input className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-900" value={themeSettings.sign_in_label ?? ""} onChange={(e) => setThemeSettings((s) => ({ ...s, sign_in_label: e.target.value }))} placeholder="Sign In" />
              </label>
              <label className="space-y-1 text-xs font-medium">
                Get started label
                <input className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-900" value={themeSettings.get_started_label ?? ""} onChange={(e) => setThemeSettings((s) => ({ ...s, get_started_label: e.target.value }))} placeholder="Get Started" />
              </label>
              <label className="space-y-1 text-xs font-medium">
                Get started link
                <input className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-900" value={themeSettings.get_started_href ?? "/register"} onChange={(e) => setThemeSettings((s) => ({ ...s, get_started_href: e.target.value }))} placeholder="/register" />
              </label>
              <label className="space-y-1 text-xs font-medium">
                Footer platform heading
                <input className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-900" value={themeSettings.footer_platform_heading ?? ""} onChange={(e) => setThemeSettings((s) => ({ ...s, footer_platform_heading: e.target.value }))} placeholder="Platform" />
              </label>
              <label className="space-y-1 text-xs font-medium">
                Footer workspaces heading
                <input className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-900" value={themeSettings.footer_workspaces_heading ?? ""} onChange={(e) => setThemeSettings((s) => ({ ...s, footer_workspaces_heading: e.target.value }))} placeholder="Workspaces" />
              </label>
              <label className="space-y-1 text-xs font-medium">
                Footer account heading
                <input className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-900" value={themeSettings.footer_account_heading ?? ""} onChange={(e) => setThemeSettings((s) => ({ ...s, footer_account_heading: e.target.value }))} placeholder="Account" />
              </label>
              <label className="space-y-1 text-xs font-medium md:col-span-2">
                Copyright text
                <input className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-900" value={themeSettings.copyright_text ?? ""} onChange={(e) => setThemeSettings((s) => ({ ...s, copyright_text: e.target.value }))} placeholder="© 2026 Erasyntech. All rights reserved." />
              </label>
            </div>

            <div className="grid gap-4 md:grid-cols-2">
              <label className="space-y-1 text-xs font-medium">
                Header config (JSON)
                <textarea
                  aria-label="Header config JSON"
                  className="min-h-40 w-full rounded-lg border border-slate-300 px-3 py-2 font-mono text-xs dark:border-slate-700 dark:bg-slate-900"
                  value={themeSettings.header_config_json ?? ""}
                  onChange={(e) => setThemeSettings((s) => ({ ...s, header_config_json: e.target.value }))}
                  placeholder='{"layout":"default","logo_position":"left","logo_size":"md","sticky":true,"show_sign_in":true,"show_get_started":true,"show_locale_switcher":true,"show_theme_toggle":true,"mobile_nav_enabled":true}'
                />
                <span className="block text-[11px] text-slate-500">Keys: layout(default/centered), logo_position(left/center), logo_size(sm/md/lg), sticky, show_sign_in, show_get_started, show_locale_switcher, show_theme_toggle, mobile_nav_enabled.</span>
              </label>
              <label className="space-y-1 text-xs font-medium">
                Footer config (JSON)
                <textarea
                  aria-label="Footer config JSON"
                  className="min-h-40 w-full rounded-lg border border-slate-300 px-3 py-2 font-mono text-xs dark:border-slate-700 dark:bg-slate-900"
                  value={themeSettings.footer_config_json ?? ""}
                  onChange={(e) => setThemeSettings((s) => ({ ...s, footer_config_json: e.target.value }))}
                  placeholder='{"layout":"4col","columns":[{"heading_en":"Platform","heading_bn":"প্ল্যাটফর্ম","links":[{"label_en":"Marketplace","label_bn":"মার্কেটপ্লেস","url":"/marketplace","visible":true}]}],"social_links":[{"label_en":"LinkedIn","label_bn":"লিংকডইন","url":"https://example.com","visible":true}],"contact":{"email":"","phone":"","address_en":"","address_bn":""}}'
                />
                <span className="block text-[11px] text-slate-500">Structured footer: columns[].heading_en/bn + links[].label_en/bn/url/visible; social_links[]; contact.email/phone/address_en/bn; layout (4col/3col).</span>
              </label>
            </div>
            <div className="flex flex-wrap items-center gap-3">
              <Button size="sm" onClick={() => void saveTheme()} disabled={!canWriteDraft}>Save theme settings</Button>
              <span className="inline-flex items-center gap-2 text-xs">
                <span aria-hidden className="inline-block h-5 w-5 rounded" style={{ background: themeSettings.primary_color || "transparent" }} />
                <span aria-hidden className="inline-block h-5 w-5 rounded" style={{ background: themeSettings.accent_color || "transparent" }} />
                Preview: <strong>{themeSettings.site_name || "Site name"}</strong> {themeSettings.tagline ? `— ${themeSettings.tagline}` : ""}
              </span>
            </div>
            {(() => {
              const tp = pages.find((p) => p.slug === THEME_SLUG);
              if (!tp) return <p className="text-xs text-slate-500">No theme settings page yet — saving will create it as a draft.</p>;
              return (
                <div className="flex flex-wrap items-center gap-2 text-xs">
                  <span>System page: <strong>{tp.slug}</strong> — {tp.status}</span>
                  {tp.status === "DRAFT" && canSubmitReview && <Button size="sm" variant="outline" onClick={() => bffApi.cms.submitReview(tp.id).then(loadAll)}>Submit theme for review</Button>}
                  {tp.status === "IN_REVIEW" && canReview && <Button size="sm" variant="outline" onClick={() => bffApi.cms.approvePage(tp.id).then(loadAll)}>Approve theme</Button>}
                  {tp.status === "APPROVED" && canPublish && <Button size="sm" variant="outline" onClick={() => bffApi.cms.publishPage(tp.id).then(loadAll)}>Publish theme</Button>}
                </div>
              );
            })()}
          </CardContent>
        </Card>
      )}

      {activeTab === "headerfooter" && renderNavEditor("header")}

      {activeTab === "navigation" && renderNavEditor("menu")}

      {activeTab === "seo" && (
        <Card>
          <CardContent className="space-y-4 py-6">
            <h2 className="text-base font-semibold">SEO Manager</h2>
            <div className="flex flex-wrap items-center gap-2">
              <select
                aria-label="Select page for SEO"
                className="rounded-lg border border-slate-300 px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-900"
                value={seoPageId}
                onChange={(e) => void loadSeoEditor(e.target.value, seoLocale)}
              >
                <option value="">Select a website page…</option>
                {pages.map((p) => (<option key={p.id} value={p.id}>{p.slug} ({p.status})</option>))}
              </select>
              <select
                aria-label="SEO locale"
                className="rounded-lg border border-slate-300 px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-900"
                value={seoLocale}
                onChange={(e) => void loadSeoEditor(seoPageId, e.target.value as "en-US" | "bn-BD")}
              >
                <option value="en-US">English (en-US)</option>
                <option value="bn-BD">বাংলা (bn-BD)</option>
              </select>
              <Button size="sm" onClick={() => void saveSeo()} disabled={!canLocalizationWrite || !seoPageId}>Save SEO fields</Button>
            </div>
            {seoPageId && (
              <>
                <div className="grid gap-3 sm:grid-cols-2">
                  {([
                    ["seo_title", "SEO title"],
                    ["seo_description", "SEO description"],
                    ["excerpt", "Excerpt"],
                    ["localized_slug", "Localized slug"],
                  ] as const).map(([key, label]) => (
                    <label key={key} className="space-y-1 text-xs font-medium">
                      {label} ({seoLocale})
                      <input aria-label={`${label} ${seoLocale}`} className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-900" value={seoForm[key]} onChange={(e) => setSeoForm((s) => ({ ...s, [key]: e.target.value }))} />
                    </label>
                  ))}
                  <label className="space-y-1 text-xs font-medium">
                    OG image media asset
                    <select aria-label="OG image media asset" className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-900" value={seoForm.og_image_asset_id} onChange={(e) => setSeoForm((s) => ({ ...s, og_image_asset_id: e.target.value }))}>
                      <option value="">No OG image</option>
                      {mediaItems.map((m) => (<option key={m.id} value={m.id}>{m.filename} ({m.scan_status})</option>))}
                    </select>
                  </label>
                </div>
                <p className="text-xs text-slate-500">
                  Canonical: /en/{seoForm.localized_slug || "…"} · /bn/{seoForm.localized_slug || "…"} (per-locale slug; hreflang alternates are emitted automatically). Changes save onto the current revision and apply on publish.
                </p>
              </>
            )}
          </CardContent>
        </Card>
      )}

      {activeTab === "products" && (
        <Card>
          <CardContent className="space-y-4 py-6">
            <h2 className="text-base font-semibold">Products &amp; Services (Website Content)</h2>
            <p className="text-xs text-slate-500">Website product/service pages are CMS pages (standard/landing types). Use the Visual Builder to compose their sections.</p>
            <form
              className="grid grid-cols-1 gap-3 sm:grid-cols-4"
              onSubmit={async (e) => {
                e.preventDefault();
                if (!newSlug.trim() || !newTitle.trim()) return;
                try {
                  await bffApi.cms.createPage({ page_type: newPageType === "article" || newPageType === "faq_collection" ? "standard" : newPageType, slug: newSlug.trim(), title_en: newTitle.trim(), blocks: [{ type: "paragraph", text: newBody.trim() || newTitle.trim() }] });
                  setNotice("Product/service draft created.");
                  setNewSlug(""); setNewTitle(""); setNewBody("");
                  await loadAll();
                } catch (err) { setError(err instanceof Error ? err.message : "Create failed"); }
              }}
            >
              <input aria-label="Product or service slug" placeholder="Slug (e.g. products/erp-suite)" className="rounded-lg border border-slate-300 px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-900" value={newSlug} onChange={(e) => setNewSlug(e.target.value)} />
              <input aria-label="Product or service title" placeholder="Title" className="rounded-lg border border-slate-300 px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-900" value={newTitle} onChange={(e) => setNewTitle(e.target.value)} />
              <input aria-label="Product or service body" placeholder="Initial content" className="rounded-lg border border-slate-300 px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-900" value={newBody} onChange={(e) => setNewBody(e.target.value)} />
              <Button type="submit" size="sm">Create Draft</Button>
            </form>
            <div className="space-y-2">
              {pages.filter((p) => (p.page_type === "standard" || p.page_type === "landing") && p.slug !== THEME_SLUG).map((p) => (
                <div key={p.id} className="flex flex-wrap items-center justify-between gap-2 border-b pb-2 text-sm">
                  <span>{p.translations["en-US"]?.title ?? p.slug} <Badge tone={statusTone(p.status)}>{p.status}</Badge> <span className="text-xs text-slate-500">/{p.slug} · {p.page_type}</span></span>
                  <span className="flex gap-2">
                    {canWriteDraft && <Button size="sm" variant="outline" onClick={() => { setActiveTab("builder"); void loadBuilderPage(p.id); }}>Edit in Builder</Button>}
                    {canPreview && <Button size="sm" variant="outline" onClick={() => void handlePreview(p.id)}>Preview</Button>}
                  </span>
                </div>
              ))}
              {pages.filter((p) => p.page_type === "standard" || p.page_type === "landing").length === 0 && <p className="text-sm text-slate-500">No product/service pages yet.</p>}
            </div>
          </CardContent>
        </Card>
      )}

      {activeTab === "blog" && (
        <Card>
          <CardContent className="space-y-4 py-6">
            <h2 className="text-base font-semibold">Blog &amp; News (Articles)</h2>
            <form
              className="grid grid-cols-1 gap-3 sm:grid-cols-4"
              onSubmit={async (e) => {
                e.preventDefault();
                if (!newSlug.trim() || !newTitle.trim()) return;
                try {
                  await bffApi.cms.createPage({ page_type: "article", slug: newSlug.trim(), title_en: newTitle.trim(), blocks: [{ type: "heading", heading: newTitle.trim() }, { type: "paragraph", text: newBody.trim() }] });
                  setNotice("Article draft created.");
                  setNewSlug(""); setNewTitle(""); setNewBody("");
                  await loadAll();
                } catch (err) { setError(err instanceof Error ? err.message : "Create failed"); }
              }}
            >
              <input aria-label="Article slug" placeholder="Slug (e.g. blog/product-launch)" className="rounded-lg border border-slate-300 px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-900" value={newSlug} onChange={(e) => setNewSlug(e.target.value)} />
              <input aria-label="Article title" placeholder="Article title" className="rounded-lg border border-slate-300 px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-900" value={newTitle} onChange={(e) => setNewTitle(e.target.value)} />
              <input aria-label="Article body" placeholder="Initial paragraph" className="rounded-lg border border-slate-300 px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-900" value={newBody} onChange={(e) => setNewBody(e.target.value)} />
              <Button type="submit" size="sm">Create Article Draft</Button>
            </form>
            <div className="space-y-2">
              {pages.filter((p) => p.page_type === "article").map((p) => (
                <div key={p.id} className="flex flex-wrap items-center justify-between gap-2 border-b pb-2 text-sm">
                  <span>{p.translations["en-US"]?.title ?? p.slug} <Badge tone={statusTone(p.status)}>{p.status}</Badge> <span className="text-xs text-slate-500">/en/{p.slug}</span></span>
                  <span className="flex gap-2">
                    {canWriteDraft && <Button size="sm" variant="outline" onClick={() => { setActiveTab("builder"); void loadBuilderPage(p.id); }}>Edit in Builder</Button>}
                    {canPreview && <Button size="sm" variant="outline" onClick={() => void handlePreview(p.id)}>Preview</Button>}
                  </span>
                </div>
              ))}
              {pages.filter((p) => p.page_type === "article").length === 0 && <p className="text-sm text-slate-500">No articles yet.</p>}
            </div>
          </CardContent>
        </Card>
      )}

      {activeTab === "faq" && (
        <Card>
          <CardContent className="space-y-4 py-6">
            <h2 className="text-base font-semibold">FAQ &amp; Announcements</h2>
            <form
              className="grid grid-cols-1 gap-3 sm:grid-cols-4"
              onSubmit={async (e) => {
                e.preventDefault();
                if (!newSlug.trim() || !newTitle.trim()) return;
                try {
                  await bffApi.cms.createPage({ page_type: "faq_collection", slug: newSlug.trim(), title_en: newTitle.trim(), blocks: [{ type: "heading", heading: newTitle.trim() }, { type: "paragraph", text: newBody.trim() }] });
                  setNotice("FAQ draft created.");
                  setNewSlug(""); setNewTitle(""); setNewBody("");
                  await loadAll();
                } catch (err) { setError(err instanceof Error ? err.message : "Create failed"); }
              }}
            >
              <input aria-label="FAQ slug" placeholder="Slug (e.g. faq/pricing)" className="rounded-lg border border-slate-300 px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-900" value={newSlug} onChange={(e) => setNewSlug(e.target.value)} />
              <input aria-label="FAQ question" placeholder="Question (title)" className="rounded-lg border border-slate-300 px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-900" value={newTitle} onChange={(e) => setNewTitle(e.target.value)} />
              <input aria-label="FAQ answer" placeholder="Answer (initial paragraph)" className="rounded-lg border border-slate-300 px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-900" value={newBody} onChange={(e) => setNewBody(e.target.value)} />
              <Button type="submit" size="sm">Create FAQ Draft</Button>
            </form>
            <div className="space-y-2">
              {pages.filter((p) => p.page_type === "faq_collection").map((p) => (
                <div key={p.id} className="flex flex-wrap items-center justify-between gap-2 border-b pb-2 text-sm">
                  <span>{p.translations["en-US"]?.title ?? p.slug} <Badge tone={statusTone(p.status)}>{p.status}</Badge> <span className="text-xs text-slate-500">/en/{p.slug}</span></span>
                  <span className="flex gap-2">
                    {canWriteDraft && <Button size="sm" variant="outline" onClick={() => { setActiveTab("builder"); void loadBuilderPage(p.id); }}>Edit in Builder</Button>}
                    {canPreview && <Button size="sm" variant="outline" onClick={() => void handlePreview(p.id)}>Preview</Button>}
                  </span>
                </div>
              ))}
              {pages.filter((p) => p.page_type === "faq_collection").length === 0 && <p className="text-sm text-slate-500">No FAQ entries yet.</p>}
            </div>
            <div>
              <h3 className="mb-2 text-sm font-semibold">Announcements (standard pages under announcements/)</h3>
              <div className="space-y-2">
                {pages.filter((p) => p.slug.startsWith("announcements/")).map((p) => (
                  <div key={p.id} className="flex flex-wrap items-center justify-between gap-2 border-b pb-2 text-sm">
                    <span>{p.translations["en-US"]?.title ?? p.slug} <Badge tone={statusTone(p.status)}>{p.status}</Badge></span>
                    {canWriteDraft && <Button size="sm" variant="outline" onClick={() => { setActiveTab("builder"); void loadBuilderPage(p.id); }}>Edit in Builder</Button>}
                  </div>
                ))}
                {pages.filter((p) => p.slug.startsWith("announcements/")).length === 0 && <p className="text-xs text-slate-500">No announcements yet — create a standard page with a slug starting with `announcements/` from Website Pages (e.g. announcements/office-hours).</p>}
              </div>
            </div>
          </CardContent>
        </Card>
      )}

      {activeTab === "roles" && (
        <Card>
          <CardContent className="space-y-4 py-6">
            <h2 className="text-base font-semibold">Admin &amp; Roles</h2>
            <div className="rounded-lg border border-slate-200 p-3 text-sm dark:border-slate-700">
              <p><strong>Current session:</strong> {subject || "—"} · Role: <strong>{roleName || "—"}</strong></p>
              <p className="mt-1 text-xs text-slate-500">Your CMS permissions: {platformPermissions.length ? platformPermissions.join(", ") : "none"}</p>
              <p className="mt-2 text-xs text-slate-500">
                Authorization is enforced by the BFF on every endpoint (hiding controls here is only a convenience).
                Account provisioning is managed by platform administrators through the BFF account directory;
                Super Admin tenant/user overview lives at <Link className="underline" href="/admin">/admin</Link>.
              </p>
            </div>
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead>
                  <tr className="border-b text-slate-500">
                    <th className="py-2 pr-3">Role</th>
                    <th className="py-2">CMS Permissions</th>
                  </tr>
                </thead>
                <tbody>
                  {roleMatrix.map((r) => (
                    <tr key={r.role} className="border-b align-top">
                      <td className="py-2 pr-3 font-medium">{r.role}{r.role === roleName ? " (you)" : ""}</td>
                      <td className="py-2">{r.permissions.length ? r.permissions.map((perm) => (
                        <span key={perm} className="mr-1 inline-block rounded bg-slate-100 px-1.5 py-0.5 dark:bg-slate-800">{perm}</span>
                      )) : <span className="text-slate-400">none — no CMS access</span>}</td>
                    </tr>
                  ))}
                  {roleMatrix.length === 0 && <tr><td className="py-2 text-slate-500" colSpan={2}>Loading role matrix…</td></tr>}
                </tbody>
              </table>
            </div>
          </CardContent>
        </Card>
      )}

      {activeTab === "audit" && (() => {
        // Filtering/pagination are server-side (see fetchAuditServer); items are already filtered.
        const filteredAudit = auditItems;
        return (
          <Card>
            <CardContent className="space-y-4 py-6">
              <div className="grid grid-cols-1 gap-2 sm:grid-cols-4">
                <input
                  type="text"
                  aria-label="Filter audit by event type"
                  placeholder="Filter event type..."
                  value={auditEventFilter}
                  onChange={(e) => setAuditEventFilter(e.target.value)}
                  className="rounded border border-slate-300 bg-white px-2.5 py-1.5 text-xs dark:border-slate-700 dark:bg-slate-900"
                />
                <input
                  type="text"
                  aria-label="Filter audit by actor"
                  placeholder="Filter actor..."
                  value={auditActorFilter}
                  onChange={(e) => setAuditActorFilter(e.target.value)}
                  className="rounded border border-slate-300 bg-white px-2.5 py-1.5 text-xs dark:border-slate-700 dark:bg-slate-900"
                />
                <input
                  type="date"
                  aria-label="Filter audit by date"
                  value={auditDateFilter}
                  onChange={(e) => setAuditDateFilter(e.target.value)}
                  className="rounded border border-slate-300 bg-white px-2.5 py-1.5 text-xs dark:border-slate-700 dark:bg-slate-900"
                />
                <span className="flex gap-2">
                  <Button size="sm" variant="primary" onClick={() => void fetchAuditServer(0)}>Apply Filters</Button>
                  <Button
                    size="sm"
                    variant="outline"
                    onClick={() => {
                      setAuditEventFilter("");
                      setAuditActorFilter("");
                      setAuditDateFilter("");
                      void bffApi.cms.listAudit({ offset: 0, limit: 25 }).then((res) => {
                        setAuditItems(res.items);
                        setAuditTotal(res.total ?? res.items.length);
                        setAuditOffset(0);
                      }).catch(() => undefined);
                    }}
                  >
                    Clear Filters
                  </Button>
                </span>
              </div>
              {auditItems.length === 0 ? (
                <p className="text-center text-sm text-slate-500">No CMS audit events recorded or insufficient audit permission.</p>
              ) : filteredAudit.length === 0 ? (
                <p className="text-center text-sm text-slate-500">No matching audit events.</p>
              ) : (
                <div className="space-y-2 text-xs">
                  {filteredAudit.map((ev) => (
                    <div key={ev.id} className="flex items-center justify-between border-b pb-2 dark:border-slate-800">
                      <span>
                        {ev.event_type} · {ev.actor_id} ({ev.actor_role}) → {ev.outcome}
                      </span>
                      <span className="text-slate-500">{formatDhakaTime(ev.created_at)}</span>
                    </div>
                  ))}
                </div>
              )}
              <div className="flex items-center justify-between text-xs text-slate-500">
                <span>Total: {auditTotal}</span>
                <span className="flex gap-2">
                  <Button size="sm" variant="outline" disabled={auditOffset === 0} onClick={() => void fetchAuditServer(Math.max(0, auditOffset - 25))}>Prev</Button>
                  <Button size="sm" variant="outline" disabled={auditOffset + 25 >= auditTotal} onClick={() => void fetchAuditServer(auditOffset + 25)}>Next</Button>
                </span>
              </div>
            </CardContent>
          </Card>
        );
      })()}
    </div>
  );
}
