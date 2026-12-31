export interface BffUser {
  subject: string;
  display_name: string;
  role: string;
  permissions: string[];
  platform_permissions?: string[];
}

export interface BffContext {
  tenant_id: string;
  allowed_tenant_ids?: string[];
  company_id: number;
  allowed_company_ids: number[];
}

export interface BffMfaState {
  required: boolean;
  verified: boolean;
  enrolled?: boolean;
}

export interface BffSessionResponse {
  authenticated: boolean;
  user: BffUser;
  context: BffContext;
  entitled_modules?: string[];
  csrf_token: string;
  mfa?: BffMfaState;
}

export interface DashboardSummaryResponse {
  tenant_id: string;
  company_id: number;
  counts: {
    parties: number | null;
    products: number | null;
    invoices: number | null;
    sales: number | null;
    purchases: number | null;
    warehouses: number | null;
    productions: number | null;
    projects: number | null;
  };
}

export interface PaginatedResponse<T = Record<string, unknown>> {
  items: T[];
  total: number;
  offset: number;
  limit: number;
}

export interface PublicCmsPageDto {
  slug: string;
  locale: "en-US" | "bn-BD";
  localized_slug: string;
  title: string;
  excerpt: string;
  blocks: Array<Record<string, unknown>>;
  seo_title: string;
  seo_description: string;
  og_image_url: string | null;
  published_at: string;
  fallback_locale_used: boolean;
}

export interface AdminCmsPageDto {
  id: string;
  page_type: string;
  slug: string;
  status: "DRAFT" | "IN_REVIEW" | "APPROVED" | "PUBLISHED" | "ARCHIVED";
  version: number;
  current_revision_id: string | null;
  published_revision_id: string | null;
  scheduled_publish_at: string | null;
  created_by: string;
  translations: Record<
    string,
    {
      title: string;
      localized_slug: string;
      excerpt?: string;
      blocks_localized?: Array<Record<string, unknown>>;
      seo_title: string;
      seo_description: string;
      completeness_pct: number;
      translation_status: string;
      bangla_approved_by: string | null;
      og_image_asset_id?: string | null;
    }
  >;
  blocks: Array<Record<string, unknown>>;
}

export interface CmsLocalizationItemDto {
  page_id: string;
  slug: string;
  status: string;
  bn_completeness_pct: number;
  bn_status: string;
  bangla_approved: boolean;
}

export interface CmsAuditEventDto {
  id: string;
  event_type: string;
  actor_id: string;
  actor_role: string;
  entity_type: string;
  entity_id: string;
  outcome: string;
  detail: Record<string, unknown>;
  created_at: string;
}

export class BffApiError extends Error {
  readonly status: number;
  readonly code: string;
  readonly correlationId?: string;

  constructor(
    message: string,
    status: number,
    code = "api_error",
    correlationId?: string
  ) {
    super(message);
    this.name = "BffApiError";
    this.status = status;
    this.code = code;
    this.correlationId = correlationId;
  }
}

// In-memory CSRF token cache for cross-origin frontends (e.g. Cloudflare Pages
// calling a hosted Render BFF), where document.cookie cannot read cookies set
// on the BFF origin. Never persisted to localStorage or sessionStorage.
let cachedCsrfToken: string | null = null;

export function clearCachedCsrfToken(): void {
  cachedCsrfToken = null;
}

function captureCsrfToken(path: string, payload: unknown): void {
  const normalizedPath = path.split("?")[0] ?? "";
  if (
    normalizedPath !== "/api/v1/auth/login" &&
    normalizedPath !== "/api/v1/auth/me" &&
    normalizedPath !== "/api/v1/auth/mfa/enroll/confirm" &&
    normalizedPath !== "/api/v1/auth/mfa/verify" &&
    normalizedPath !== "/api/v1/auth/mfa/recover"
  ) {
    return;
  }
  if (
    payload &&
    typeof payload === "object" &&
    "csrf_token" in payload &&
    typeof (payload as { csrf_token: unknown }).csrf_token === "string"
  ) {
    const token = (payload as { csrf_token: string }).csrf_token.trim();
    if (token) {
      cachedCsrfToken = token;
    }
  }
}

function readCsrfCookie(): string | null {
  if (typeof document === "undefined") return null;
  const match = document.cookie
    .split("; ")
    .find((row) => row.startsWith("erasyntech_csrf="));
  return match ? decodeURIComponent(match.split("=")[1] ?? "") : null;
}

// Browser-side BFF base URL. Unset by default (relative paths: local dev
// via Next rewrites, or same-origin proxies). Set NEXT_PUBLIC_BFF_URL at
// Pages build time to call a hosted BFF (e.g. Render) cross-origin; the
// Pages preview behavior is unchanged when it is not set.
export function buildBffUrl(path: string): string {
  if (path.startsWith("http://") || path.startsWith("https://")) {
    return path;
  }
  const base = (process.env.NEXT_PUBLIC_BFF_URL ?? "").replace(/\/+$/, "");
  const normalizedPath = path.startsWith("/") ? path : `/${path}`;
  return `${base}${normalizedPath}`;
}

export async function bffFetch<T>(
  path: string,
  init: RequestInit = {}
): Promise<T> {
  const method = (init.method || "GET").toUpperCase();
  const headers = new Headers(init.headers);
  if (!headers.has("Content-Type") && init.body && !(init.body instanceof FormData)) {
    headers.set("Content-Type", "application/json");
  }
  if (method !== "GET" && method !== "HEAD" && method !== "OPTIONS") {
    const csrf = cachedCsrfToken || readCsrfCookie();
    if (csrf && !headers.has("X-CSRF-Token")) {
      headers.set("X-CSRF-Token", csrf);
    }
  }

  const url = buildBffUrl(path);
  const res = await fetch(url, {
    ...init,
    headers,
    credentials: "include",
  });

  if (!res.ok) {
    let message = `Request failed (${res.status})`;
    let code = "api_error";
    let correlationId: string | undefined;
    try {
      const payload = (await res.json()) as {
        detail?: string;
        message?: string;
        error?: string;
        correlation_id?: string;
      };
      message = payload.message || payload.detail || message;
      code = payload.error || code;
      correlationId = payload.correlation_id;
    } catch {
      // ignore non-JSON error body
    }
    throw new BffApiError(message, res.status, code, correlationId);
  }

  if (res.status === 204) {
    return undefined as T;
  }

  const contentType = res.headers?.get?.("content-type") ?? "";
  if (contentType && !contentType.toLowerCase().includes("json")) {
    return (
      typeof res.text === "function" ? await res.text() : undefined
    ) as unknown as T;
  }

  let data: unknown;
  try {
    data = await res.json();
  } catch {
    return undefined as T;
  }

  captureCsrfToken(path, data);
  return data as T;
}

export const bffApi = {
  login: (email: string, password: string) =>
    bffFetch<BffSessionResponse>("/api/v1/auth/login", {
      method: "POST",
      body: JSON.stringify({ email, password }),
    }),
  logout: async () => {
    try {
      return await bffFetch<{ logged_out: boolean }>("/api/v1/auth/logout", {
        method: "POST",
      });
    } finally {
      clearCachedCsrfToken();
    }
  },
  me: () => bffFetch<BffSessionResponse>("/api/v1/auth/me"),
  switchCompany: (company_id: number) =>
    bffFetch<{ company_id: number }>("/api/v1/context/company", {
      method: "POST",
      body: JSON.stringify({ company_id }),
    }),
  switchTenant: (tenant_id: string) =>
    bffFetch<{ tenant_id: string; company_id: number }>(
      "/api/v1/context/tenant",
      {
        method: "POST",
        body: JSON.stringify({ tenant_id }),
      }
    ),
  mfaEnroll: () =>
    bffFetch<{ otpauth_uri: string; secret: string; issuer: string }>(
      "/api/v1/auth/mfa/enroll",
      { method: "POST" }
    ),
  mfaEnrollConfirm: (code: string) =>
    bffFetch<{
      mfa_verified: boolean;
      recovery_codes: string[];
      csrf_token?: string;
    }>("/api/v1/auth/mfa/enroll/confirm", {
      method: "POST",
      body: JSON.stringify({ code }),
    }),
  mfaVerify: (code: string) =>
    bffFetch<{ mfa_verified: boolean; csrf_token?: string }>(
      "/api/v1/auth/mfa/verify",
      {
        method: "POST",
        body: JSON.stringify({ code }),
      }
    ),
  mfaRecover: (recovery_code: string) =>
    bffFetch<{
      mfa_verified: boolean;
      remaining_recovery_codes: number;
      csrf_token?: string;
    }>("/api/v1/auth/mfa/recover", {
      method: "POST",
      body: JSON.stringify({ recovery_code }),
    }),
  getDashboardSummary: () =>
    bffFetch<DashboardSummaryResponse>("/api/v1/dashboard/summary"),
  listEndpoint: (endpoint: string, offset = 0, limit = 25) =>
    bffFetch<PaginatedResponse>(
      `${endpoint}?offset=${encodeURIComponent(offset)}&limit=${encodeURIComponent(limit)}`
    ),
  createParty: (name: string, city?: string) =>
    bffFetch<{ id: number; name: string }>("/api/v1/organization/parties", {
      method: "POST",
      body: JSON.stringify({ name, city: city || null }),
    }),
  cms: {
    listPages: (offset = 0, limit = 25, pageType?: string) =>
      bffFetch<PaginatedResponse<AdminCmsPageDto>>(
        `/api/v1/admin/cms/pages?offset=${offset}&limit=${limit}${pageType ? `&page_type=${encodeURIComponent(pageType)}` : ""}`
      ),
    getPage: (pageId: string) =>
      bffFetch<AdminCmsPageDto>(`/api/v1/admin/cms/pages/${encodeURIComponent(pageId)}`),
    updatePage: (pageId: string, expectedVersion: number, blocks: Array<Record<string, unknown>>, changeSummary: string) =>
      bffFetch<AdminCmsPageDto>(`/api/v1/admin/cms/pages/${encodeURIComponent(pageId)}`, {
        method: "PUT",
        body: JSON.stringify({ expected_version: expectedVersion, blocks, change_summary: changeSummary }),
      }),
    dashboard: () => bffFetch<Record<string, unknown>>("/api/v1/admin/cms/dashboard"),
    roles: () => bffFetch<{ roles: Array<{ role: string; permissions: string[] }> }>("/api/v1/admin/cms/roles"),
    runScheduled: () =>
      bffFetch<{ jobs: Array<Record<string, unknown>>; executed: number }>("/api/v1/admin/cms/scheduled/run-due", {
        method: "POST",
      }),
    getRevision: (pageId: string, revisionId: string) =>
      bffFetch<Record<string, unknown>>(
        `/api/v1/admin/cms/pages/${encodeURIComponent(pageId)}/revisions/${encodeURIComponent(revisionId)}`
      ),
    getNavigation: (location: string) =>
      bffFetch<{ location: string; items: Array<Record<string, unknown>>; status: string; version: number }>(
        `/api/v1/admin/cms/navigation?location=${encodeURIComponent(location)}`
      ),
    upsertNavigation: (location: string, items: Array<Record<string, unknown>>, publish: boolean) =>
      bffFetch<Record<string, unknown>>("/api/v1/admin/cms/navigation", {
        method: "PUT",
        body: JSON.stringify({ location, items, publish }),
      }),
    uploadMedia: (payload: {
      filename: string;
      declared_mime: string;
      content_base64: string;
      alt_text_en?: string;
      alt_text_bn?: string;
      visibility?: string;
    }) =>
      bffFetch<Record<string, unknown>>("/api/v1/admin/cms/media", {
        method: "POST",
        body: JSON.stringify(payload),
      }),
    updateMedia: (
      assetId: string,
      payload: { alt_text_en?: string; alt_text_bn?: string; visibility?: string }
    ) =>
      bffFetch<Record<string, unknown>>(`/api/v1/admin/cms/media/${encodeURIComponent(assetId)}`, {
        method: "PUT",
        body: JSON.stringify(payload),
      }),
    deleteMedia: (assetId: string) =>
      bffFetch<Record<string, unknown>>(`/api/v1/admin/cms/media/${encodeURIComponent(assetId)}`, {
        method: "DELETE",
      }),
    upsertTranslation: (revisionId: string, payload: Record<string, unknown>) =>
      bffFetch<Record<string, unknown>>(
        `/api/v1/admin/cms/revisions/${encodeURIComponent(revisionId)}/translations`,
        { method: "PUT", body: JSON.stringify(payload) }
      ),
    approveBangla: (revisionId: string) =>
      bffFetch<Record<string, unknown>>(
        `/api/v1/admin/cms/revisions/${encodeURIComponent(revisionId)}/approve-bangla`,
        { method: "POST" }
      ),
    createPage: (payload: {
      page_type: string;
      slug: string;
      title_en: string;
      blocks: Array<Record<string, unknown>>;
      seo_title_en?: string;
      seo_description_en?: string;
    }) =>
      bffFetch<AdminCmsPageDto>("/api/v1/admin/cms/pages", {
        method: "POST",
        body: JSON.stringify(payload),
      }),
    submitReview: (pageId: string) =>
      bffFetch<AdminCmsPageDto>(`/api/v1/admin/cms/pages/${pageId}/submit-review`, {
        method: "POST",
      }),
    deleteDraft: (pageId: string) =>
      bffFetch<AdminCmsPageDto>(`/api/v1/admin/cms/pages/${encodeURIComponent(pageId)}`, {
        method: "DELETE",
      }),
    approvePage: (pageId: string, note = "") =>
      bffFetch<AdminCmsPageDto>(`/api/v1/admin/cms/pages/${pageId}/approve`, {
        method: "POST",
        body: JSON.stringify({ note }),
      }),
    rejectPage: (pageId: string, note: string) =>
      bffFetch<AdminCmsPageDto>(`/api/v1/admin/cms/pages/${encodeURIComponent(pageId)}/reject`, {
        method: "POST",
        body: JSON.stringify({ note }),
      }),
    publishPage: (pageId: string, publish_locales: string[] = ["en-US"], scheduled_publish_at?: string) =>
      bffFetch<AdminCmsPageDto>(`/api/v1/admin/cms/pages/${pageId}/publish`, {
        method: "POST",
        body: JSON.stringify({ publish_locales, scheduled_publish_at: scheduled_publish_at || null }),
      }),
    emergencyUnpublish: (pageId: string, reason: string) =>
      bffFetch<AdminCmsPageDto>(`/api/v1/admin/cms/pages/${pageId}/emergency-unpublish`, {
        method: "POST",
        body: JSON.stringify({ reason }),
      }),
    createPreviewToken: (pageId: string) =>
      bffFetch<{ token: string; expires_at: string }>(
        `/api/v1/admin/cms/pages/${pageId}/preview-token`,
        { method: "POST" }
      ),
    localizationCompleteness: () =>
      bffFetch<PaginatedResponse<CmsLocalizationItemDto>>(
        "/api/v1/admin/cms/localization/completeness"
      ),
    listAudit: (params?: { offset?: number; limit?: number; event_type?: string; actor?: string; date?: string }) => {
      const qs = new URLSearchParams();
      if (params?.offset !== undefined) qs.set("offset", String(params.offset));
      if (params?.limit !== undefined) qs.set("limit", String(params.limit));
      if (params?.event_type) qs.set("event_type", params.event_type);
      if (params?.actor) qs.set("actor", params.actor);
      if (params?.date) qs.set("date", params.date);
      const suffix = qs.toString() ? `?${qs.toString()}` : "";
      return bffFetch<PaginatedResponse<CmsAuditEventDto>>(`/api/v1/admin/cms/audit${suffix}`);
    },
    listRedirects: (offset = 0, limit = 25) =>
      bffFetch<PaginatedResponse<Record<string, unknown>>>(
        `/api/v1/admin/cms/redirects?offset=${offset}&limit=${limit}`
      ),
  },
  inqilab: {
    listProducts: (offset = 0, limit = 50) =>
      bffFetch<PaginatedResponse<Record<string, unknown>>>(
        `/api/v1/products?offset=${offset}&limit=${limit}`
      ),
    listUoms: (offset = 0, limit = 50) =>
      bffFetch<PaginatedResponse<Record<string, unknown>>>(
        `/api/v1/uoms?offset=${offset}&limit=${limit}`
      ),
    createProduct: (payload: {
      name: string;
      code?: string | null;
      list_price?: string;
      default_uom_id: number;
    }) =>
      bffFetch<Record<string, unknown>>("/api/v1/products", {
        method: "POST",
        body: JSON.stringify(payload),
      }),
    listLocations: (offset = 0, limit = 50) =>
      bffFetch<PaginatedResponse<Record<string, unknown>>>(
        `/api/v1/inventory/locations?offset=${offset}&limit=${limit}`
      ),
    createLocation: (payload: {
      name: string;
      type: "warehouse" | "storage" | "view";
      code?: string | null;
      parent_id?: number | null;
    }) =>
      bffFetch<Record<string, unknown>>("/api/v1/inventory/locations", {
        method: "POST",
        body: JSON.stringify(payload),
      }),
    updateLocation: (
      locationId: number,
      payload: { name?: string | null; code?: string | null; active?: boolean | null }
    ) =>
      bffFetch<Record<string, unknown>>(`/api/v1/inventory/locations/${locationId}`, {
        method: "PATCH",
        body: JSON.stringify(payload),
      }),
    getOnHand: (params: { product_id?: number; location_id?: number; offset?: number; limit?: number } = {}) => {
      const qs = new URLSearchParams();
      if (params.product_id) qs.set("product_id", String(params.product_id));
      if (params.location_id) qs.set("location_id", String(params.location_id));
      qs.set("offset", String(params.offset ?? 0));
      qs.set("limit", String(params.limit ?? 50));
      return bffFetch<PaginatedResponse<Record<string, unknown>>>(
        `/api/v1/inventory/on-hand?${qs.toString()}`
      );
    },
    listMoves: (offset = 0, limit = 50) =>
      bffFetch<PaginatedResponse<Record<string, unknown>>>(
        `/api/v1/inventory/moves?offset=${offset}&limit=${limit}`
      ),
    listCounts: (params: { state?: string; location_id?: number; offset?: number; limit?: number } = {}) => {
      const qs = new URLSearchParams();
      if (params.state) qs.set("state", params.state);
      if (params.location_id) qs.set("location_id", String(params.location_id));
      qs.set("offset", String(params.offset ?? 0));
      qs.set("limit", String(params.limit ?? 50));
      return bffFetch<PaginatedResponse<Record<string, unknown>>>(
        `/api/v1/inventory/counts?${qs.toString()}`
      );
    },
    getCount: (inventoryId: number) =>
      bffFetch<Record<string, unknown>>(`/api/v1/inventory/counts/${inventoryId}`),
    createInventoryCount: (payload: { location_id: number; lines: Array<{ product_id: number; quantity: number }>; inventory_date?: string | null }) =>
      bffFetch<Record<string, unknown>>("/api/v1/inventory/counts", {
        method: "POST",
        body: JSON.stringify(payload),
      }),
    confirmInventoryCount: (inventoryId: number) =>
      bffFetch<Record<string, unknown>>(`/api/v1/inventory/counts/${inventoryId}/confirm`, {
        method: "POST",
      }),
    listShipments: (params: { kind?: "in" | "out" | "internal"; state?: string; offset?: number; limit?: number } = {}) => {
      const qs = new URLSearchParams();
      if (params.kind) qs.set("kind", params.kind);
      if (params.state) qs.set("state", params.state);
      qs.set("offset", String(params.offset ?? 0));
      qs.set("limit", String(params.limit ?? 50));
      return bffFetch<PaginatedResponse<Record<string, unknown>>>(
        `/api/v1/inventory/shipments?${qs.toString()}`
      );
    },
    getShipment: (kind: "in" | "out" | "internal", shipmentId: number) =>
      bffFetch<Record<string, unknown>>(`/api/v1/inventory/shipments/${kind}/${shipmentId}`),
    createShipment: (payload: {
      kind: "in" | "out" | "internal";
      lines: Array<{ product_id: number; quantity: number; unit_price?: string }>;
      supplier_id?: number | null;
      customer_id?: number | null;
      warehouse_id?: number | null;
      from_location_id?: number | null;
      to_location_id?: number | null;
      planned_date?: string | null;
    }) =>
      bffFetch<Record<string, unknown>>("/api/v1/inventory/shipments", {
        method: "POST",
        body: JSON.stringify(payload),
      }),
    listReorderRules: (params: { active_only?: boolean; location_id?: number; offset?: number; limit?: number } = {}) => {
      const qs = new URLSearchParams();
      if (params.active_only) qs.set("active_only", "true");
      if (params.location_id) qs.set("location_id", String(params.location_id));
      qs.set("offset", String(params.offset ?? 0));
      qs.set("limit", String(params.limit ?? 50));
      return bffFetch<PaginatedResponse<Record<string, unknown>>>(
        `/api/v1/inventory/reorder-rules?${qs.toString()}`
      );
    },
    createReorderRule: (payload: {
      product_id: number;
      location_id: number;
      min_qty: number;
      reorder_qty: number;
      target_qty: number;
    }) =>
      bffFetch<Record<string, unknown>>("/api/v1/inventory/reorder-rules", {
        method: "POST",
        body: JSON.stringify(payload),
      }),
    updateReorderRule: (
      ruleId: number,
      payload: { min_qty?: number; reorder_qty?: number; target_qty?: number; active?: boolean }
    ) =>
      bffFetch<Record<string, unknown>>(`/api/v1/inventory/reorder-rules/${ruleId}`, {
        method: "PATCH",
        body: JSON.stringify(payload),
      }),
    getLowStockAlerts: (locationId?: number) => {
      const qs = locationId ? `?location_id=${locationId}` : "";
      return bffFetch<{
        items: Array<Record<string, unknown>>;
        total: number;
        low_stock_count: number;
        reorder_required_count: number;
      }>(`/api/v1/inventory/alerts/low-stock${qs}`);
    },
    listAdjustmentRequests: (params: { state?: string; offset?: number; limit?: number } = {}) => {
      const qs = new URLSearchParams();
      if (params.state) qs.set("state", params.state);
      qs.set("offset", String(params.offset ?? 0));
      qs.set("limit", String(params.limit ?? 50));
      return bffFetch<PaginatedResponse<Record<string, unknown>>>(
        `/api/v1/inventory/adjustments?${qs.toString()}`
      );
    },
    createAdjustmentRequest: (payload: {
      location_id: number;
      product_id: number;
      adjustment_qty: number;
      reason_code: "count_variance" | "damage" | "loss" | "expiry" | "correction" | "found" | "other";
      notes?: string | null;
    }) =>
      bffFetch<Record<string, unknown>>("/api/v1/inventory/adjustments", {
        method: "POST",
        body: JSON.stringify(payload),
      }),
    approveAdjustmentRequest: (requestId: number) =>
      bffFetch<Record<string, unknown>>(`/api/v1/inventory/adjustments/${requestId}/approve`, {
        method: "POST",
      }),
    rejectAdjustmentRequest: (requestId: number, reason?: string) =>
      bffFetch<Record<string, unknown>>(`/api/v1/inventory/adjustments/${requestId}/reject`, {
        method: "POST",
        body: JSON.stringify({ reason: reason || null }),
      }),
    cancelAdjustmentRequest: (requestId: number, reason?: string) =>
      bffFetch<Record<string, unknown>>(`/api/v1/inventory/adjustments/${requestId}/cancel`, {
        method: "POST",
        body: JSON.stringify({ reason: reason || null }),
      }),
    listInventoryAudit: (params: { entity_type?: string; event_type?: string; offset?: number; limit?: number } = {}) => {
      const qs = new URLSearchParams();
      if (params.entity_type) qs.set("entity_type", params.entity_type);
      if (params.event_type) qs.set("event_type", params.event_type);
      qs.set("offset", String(params.offset ?? 0));
      qs.set("limit", String(params.limit ?? 50));
      return bffFetch<PaginatedResponse<Record<string, unknown>>>(
        `/api/v1/inventory/audit?${qs.toString()}`
      );
    },
    listSuppliers: (params: { search?: string; active?: boolean; offset?: number; limit?: number } = {}) => {
      const qs = new URLSearchParams();
      if (params.search) qs.set("search", params.search);
      if (params.active !== undefined) qs.set("active", String(params.active));
      qs.set("offset", String(params.offset ?? 0));
      qs.set("limit", String(params.limit ?? 50));
      return bffFetch<PaginatedResponse<Record<string, unknown>>>(
        `/api/v1/inventory/suppliers?${qs.toString()}`
      );
    },
    getSupplier: (supplierId: number) =>
      bffFetch<Record<string, unknown>>(`/api/v1/inventory/suppliers/${supplierId}`),
    createSupplier: (payload: {
      supplier_code: string;
      name: string;
      party_id?: number | null;
      contact_person?: string | null;
      phone?: string | null;
      email?: string | null;
      address?: string | null;
      notes?: string | null;
    }) =>
      bffFetch<Record<string, unknown>>("/api/v1/inventory/suppliers", {
        method: "POST",
        body: JSON.stringify(payload),
      }),
    updateSupplier: (
      supplierId: number,
      payload: {
        name?: string | null;
        contact_person?: string | null;
        phone?: string | null;
        email?: string | null;
        address?: string | null;
        notes?: string | null;
        active?: boolean | null;
      }
    ) =>
      bffFetch<Record<string, unknown>>(`/api/v1/inventory/suppliers/${supplierId}`, {
        method: "PATCH",
        body: JSON.stringify(payload),
      }),
    listCategories: (offset = 0, limit = 100) =>
      bffFetch<PaginatedResponse<Record<string, unknown>>>(
        `/api/v1/assets/categories?offset=${offset}&limit=${limit}`
      ),
    createCategory: (payload: { name: string; code: string; description?: string | null }) =>
      bffFetch<Record<string, unknown>>("/api/v1/assets/categories", {
        method: "POST",
        body: JSON.stringify(payload),
      }),
    listAssets: (params: Record<string, string | number | undefined> = {}) => {
      const qs = new URLSearchParams();
      Object.entries(params).forEach(([k, v]) => {
        if (v !== undefined && v !== "") qs.set(k, String(v));
      });
      return bffFetch<PaginatedResponse<Record<string, unknown>>>(`/api/v1/assets?${qs.toString()}`);
    },
    getAsset: (assetId: number) =>
      bffFetch<Record<string, unknown>>(`/api/v1/assets/${assetId}`),
    createAsset: (payload: {
      name: string;
      category_id: number;
      location_id: number;
      serial_number?: string | null;
      brand?: string | null;
      model_name?: string | null;
      purchase_reference?: string | null;
      purchase_date?: string | null;
      description?: string | null;
    }) =>
      bffFetch<Record<string, unknown>>("/api/v1/assets", {
        method: "POST",
        body: JSON.stringify(payload),
      }),
    transitionAsset: (assetId: number, action: "activate" | "retire" | "dispose") =>
      bffFetch<Record<string, unknown>>(`/api/v1/assets/${assetId}/transitions/${action}`, {
        method: "POST",
      }),
    updateAssetWarranty: (
      assetId: number,
      payload: {
        warranty_start_date?: string | null;
        warranty_end_date?: string | null;
        warranty_provider?: string | null;
        warranty_reference?: string | null;
        warranty_notes?: string | null;
      }
    ) =>
      bffFetch<Record<string, unknown>>(`/api/v1/assets/${assetId}/warranty`, {
        method: "PATCH",
        body: JSON.stringify(payload),
      }),
    disposeAsset: (
      assetId: number,
      payload: {
        disposal_reason: string;
        disposal_method: "scrap" | "donation" | "sale" | "lost" | "write_off" | "other";
        disposal_notes?: string | null;
        disposal_date?: string | null;
      }
    ) =>
      bffFetch<Record<string, unknown>>(`/api/v1/assets/${assetId}/dispose`, {
        method: "POST",
        body: JSON.stringify(payload),
      }),
    assetQrUrl: (assetId: number, format: "svg" | "json" = "svg") =>
      buildBffUrl(`/api/v1/assets/${assetId}/qr?format=${format}`),
    exportQrLabelsPdf: async (assetIds: number[]): Promise<Blob> => {
      const headers = new Headers({ "Content-Type": "application/json" });
      if (cachedCsrfToken) headers.set("X-CSRF-Token", cachedCsrfToken);
      const res = await fetch(buildBffUrl("/api/v1/assets/qr-labels/pdf"), {
        method: "POST",
        credentials: "include",
        headers,
        body: JSON.stringify({ asset_ids: assetIds }),
      });
      if (!res.ok) {
        const text = await res.text();
        throw new Error(text || `QR label PDF export failed (${res.status})`);
      }
      return res.blob();
    },
    listEmployees: (offset = 0, limit = 100) =>
      bffFetch<PaginatedResponse<Record<string, unknown>>>(
        `/api/v1/assets/employees?offset=${offset}&limit=${limit}`
      ),
    getAssetHistory: (assetId: number) =>
      bffFetch<Record<string, unknown>>(`/api/v1/assets/${assetId}/history`),
    listAssignments: (assetId: number) =>
      bffFetch<PaginatedResponse<Record<string, unknown>>>(`/api/v1/assets/${assetId}/assignments`),
    createAssignment: (
      assetId: number,
      payload: { employee_id: number; effective_date: string; location_id?: number; notes?: string; auto_approve?: boolean }
    ) =>
      bffFetch<Record<string, unknown>>(`/api/v1/assets/${assetId}/assignments`, {
        method: "POST",
        body: JSON.stringify(payload),
      }),
    approveAssignment: (assignmentId: number) =>
      bffFetch<Record<string, unknown>>(`/api/v1/assets/assignments/${assignmentId}/approve`, { method: "POST" }),
    rejectAssignment: (assignmentId: number, reason?: string) =>
      bffFetch<Record<string, unknown>>(`/api/v1/assets/assignments/${assignmentId}/reject`, {
        method: "POST",
        body: JSON.stringify({ reason: reason || null }),
      }),
    returnAssignment: (assignmentId: number, payload: { return_date: string; location_id?: number; notes?: string }) =>
      bffFetch<Record<string, unknown>>(`/api/v1/assets/assignments/${assignmentId}/return`, {
        method: "POST",
        body: JSON.stringify(payload),
      }),
    listTransfers: (assetId: number) =>
      bffFetch<PaginatedResponse<Record<string, unknown>>>(`/api/v1/assets/${assetId}/transfers`),
    createTransfer: (
      assetId: number,
      payload: {
        to_employee_id?: number | null;
        to_location_id?: number | null;
        effective_date: string;
        reason?: string | null;
        auto_approve?: boolean;
      }
    ) =>
      bffFetch<Record<string, unknown>>(`/api/v1/assets/${assetId}/transfers`, {
        method: "POST",
        body: JSON.stringify(payload),
      }),
    approveTransfer: (transferId: number) =>
      bffFetch<Record<string, unknown>>(`/api/v1/assets/transfers/${transferId}/approve`, { method: "POST" }),
    rejectTransfer: (transferId: number, reason?: string) =>
      bffFetch<Record<string, unknown>>(`/api/v1/assets/transfers/${transferId}/reject`, {
        method: "POST",
        body: JSON.stringify({ reason: reason || null }),
      }),
    listMaintenance: (assetId: number) =>
      bffFetch<PaginatedResponse<Record<string, unknown>>>(`/api/v1/assets/${assetId}/maintenance`),
    createMaintenance: (
      assetId: number,
      payload: {
        maintenance_type: string;
        title: string;
        start_date: string;
        expected_completion_date?: string | null;
        technician_name?: string | null;
        operational_cost?: string | null;
        description?: string | null;
      }
    ) =>
      bffFetch<Record<string, unknown>>(`/api/v1/assets/${assetId}/maintenance`, {
        method: "POST",
        body: JSON.stringify(payload),
      }),
    approveMaintenance: (maintenanceId: number) =>
      bffFetch<Record<string, unknown>>(`/api/v1/assets/maintenance/${maintenanceId}/approve`, { method: "POST" }),
    rejectMaintenance: (maintenanceId: number, reason?: string) =>
      bffFetch<Record<string, unknown>>(`/api/v1/assets/maintenance/${maintenanceId}/reject`, {
        method: "POST",
        body: JSON.stringify({ reason: reason || null }),
      }),
    startMaintenance: (maintenanceId: number) =>
      bffFetch<Record<string, unknown>>(`/api/v1/assets/maintenance/${maintenanceId}/start`, { method: "POST" }),
    completeMaintenance: (
      maintenanceId: number,
      payload: { actual_completion_date: string; operational_cost?: string | null; notes?: string | null }
    ) =>
      bffFetch<Record<string, unknown>>(`/api/v1/assets/maintenance/${maintenanceId}/complete`, {
        method: "POST",
        body: JSON.stringify(payload),
      }),
    cancelMaintenance: (maintenanceId: number, reason?: string) =>
      bffFetch<Record<string, unknown>>(`/api/v1/assets/maintenance/${maintenanceId}/cancel`, {
        method: "POST",
        body: JSON.stringify({ reason: reason || null }),
      }),
    runReport: (reportKey: string, params: Record<string, string | number | undefined> = {}) => {
      const qs = new URLSearchParams();
      Object.entries(params).forEach(([k, v]) => {
        if (v !== undefined && v !== "") qs.set(k, String(v));
      });
      return bffFetch<Record<string, unknown>>(`/api/v1/assets/reports/${reportKey}?${qs.toString()}`);
    },
    exportReportUrl: (reportKey: string, format: "csv" | "xlsx" | "pdf", params: Record<string, string | number | undefined> = {}) => {
      const qs = new URLSearchParams({ format });
      Object.entries(params).forEach(([k, v]) => {
        if (v !== undefined && v !== "") qs.set(k, String(v));
      });
      return buildBffUrl(`/api/v1/assets/reports/${reportKey}/export?${qs.toString()}`);
    },
    listAttachments: (assetId: number, includeArchived = false) =>
      bffFetch<PaginatedResponse<Record<string, unknown>>>(
        `/api/v1/assets/${assetId}/attachments?include_archived=${includeArchived}`
      ),
    listMaintenanceAttachments: (maintenanceId: number) =>
      bffFetch<PaginatedResponse<Record<string, unknown>>>(
        `/api/v1/assets/maintenance/${maintenanceId}/attachments`
      ),
    uploadAttachment: (assetId: number, formData: FormData) =>
      bffFetch<Record<string, unknown>>(`/api/v1/assets/${assetId}/attachments`, {
        method: "POST",
        body: formData,
      }),
    downloadAttachmentUrl: (attachmentId: number) =>
      buildBffUrl(`/api/v1/assets/attachments/${attachmentId}/download`),
    createSignedAttachmentUrl: (attachmentId: number, expiresIn = 60) =>
      bffFetch<{ attachment_id: number; signed_url: string; expires_in: number }>(
        `/api/v1/assets/attachments/${attachmentId}/signed-url?expires_in=${expiresIn}`,
        { method: "POST" }
      ),
    deleteAttachment: (attachmentId: number, archiveOnly = false, reason?: string) => {
      const qs = new URLSearchParams({ archive_only: String(archiveOnly) });
      if (reason) qs.set("reason", reason);
      return bffFetch<Record<string, unknown>>(
        `/api/v1/assets/attachments/${attachmentId}?${qs.toString()}`,
        { method: "DELETE" }
      );
    },
  },
  inqilabExpansion: {
    // Procurement
    listSuppliers: () => bffFetch<{ items: Array<Record<string, unknown>>; total: number }>("/api/v1/procurement/suppliers"),
    createSupplier: (payload: Record<string, unknown>) =>
      bffFetch<Record<string, unknown>>("/api/v1/procurement/suppliers", { method: "POST", body: JSON.stringify(payload) }),
    listRequisitions: () => bffFetch<{ items: Array<Record<string, unknown>>; total: number }>("/api/v1/procurement/requisitions"),
    createRequisition: (payload: Record<string, unknown>) =>
      bffFetch<Record<string, unknown>>("/api/v1/procurement/requisitions", { method: "POST", body: JSON.stringify(payload) }),
    transitionRequisition: (id: number, action: "submit" | "approve" | "reject", reason?: string) =>
      bffFetch<Record<string, unknown>>(`/api/v1/procurement/requisitions/${id}/${action}`, { method: "POST", body: JSON.stringify({ reason: reason || null }) }),
    listPOs: () => bffFetch<{ items: Array<Record<string, unknown>>; total: number }>("/api/v1/procurement/orders"),
    createPO: (payload: Record<string, unknown>) =>
      bffFetch<Record<string, unknown>>("/api/v1/procurement/orders", { method: "POST", body: JSON.stringify(payload) }),
    transitionPO: (id: number, action: "submit" | "approve" | "reject" | "cancel", reason?: string) =>
      bffFetch<Record<string, unknown>>(`/api/v1/procurement/orders/${id}/${action}`, { method: "POST", body: JSON.stringify({ reason: reason || null }) }),
    listGRNs: () => bffFetch<{ items: Array<Record<string, unknown>>; total: number }>("/api/v1/procurement/grns"),
    createGRN: (payload: Record<string, unknown>) =>
      bffFetch<Record<string, unknown>>("/api/v1/procurement/grns", { method: "POST", body: JSON.stringify(payload) }),
    receiveGRN: (id: number) =>
      bffFetch<Record<string, unknown>>(`/api/v1/procurement/grns/${id}/receive`, { method: "POST" }),
    listReturns: () => bffFetch<{ items: Array<Record<string, unknown>>; total: number }>("/api/v1/procurement/returns"),
    createReturn: (payload: Record<string, unknown>) =>
      bffFetch<Record<string, unknown>>("/api/v1/procurement/returns", { method: "POST", body: JSON.stringify(payload) }),
    transitionReturn: (id: number, action: "submit" | "approve" | "reject" | "complete", reason?: string) =>
      bffFetch<Record<string, unknown>>(`/api/v1/procurement/returns/${id}/${action}`, { method: "POST", body: JSON.stringify({ reason: reason || null }) }),
    // Stock Operations
    listLocations: () => bffFetch<{ items: Array<Record<string, unknown>>; total: number }>("/api/v1/stock/locations"),
    createLocation: (payload: Record<string, unknown>) =>
      bffFetch<Record<string, unknown>>("/api/v1/stock/locations", { method: "POST", body: JSON.stringify(payload) }),
    transferStock: (payload: Record<string, unknown>) =>
      bffFetch<Record<string, unknown>>("/api/v1/stock/transfers", { method: "POST", body: JSON.stringify(payload) }),
    listReorderRules: () => bffFetch<{ items: Array<Record<string, unknown>>; total: number }>("/api/v1/stock/reorder-rules"),
    createReorderRule: (payload: Record<string, unknown>) =>
      bffFetch<Record<string, unknown>>("/api/v1/stock/reorder-rules", { method: "POST", body: JSON.stringify(payload) }),
    listReorderAlerts: () => bffFetch<{ items: Array<Record<string, unknown>>; total: number }>("/api/v1/stock/reorder-alerts"),
    listLots: () => bffFetch<{ items: Array<Record<string, unknown>>; total: number }>("/api/v1/stock/lots"),
    createLot: (payload: Record<string, unknown>) =>
      bffFetch<Record<string, unknown>>("/api/v1/stock/lots", { method: "POST", body: JSON.stringify(payload) }),
    listExpiryAlerts: (days = 30) => bffFetch<{ items: Array<Record<string, unknown>>; total: number }>(`/api/v1/stock/expiry-alerts?days=${days}`),
    listAdjustments: () => bffFetch<{ items: Array<Record<string, unknown>>; total: number }>("/api/v1/stock/adjustments"),
    createAdjustment: (payload: Record<string, unknown>) =>
      bffFetch<Record<string, unknown>>("/api/v1/stock/adjustments", { method: "POST", body: JSON.stringify(payload) }),
    transitionAdjustment: (id: number, action: "submit" | "approve" | "reject" | "apply", reason?: string) =>
      bffFetch<Record<string, unknown>>(`/api/v1/stock/adjustments/${id}/${action}`, { method: "POST", body: JSON.stringify({ reason: reason || null }) }),
    listBarcodes: () => bffFetch<{ items: Array<Record<string, unknown>>; total: number }>("/api/v1/stock/barcodes"),
    createBarcode: (payload: Record<string, unknown>) =>
      bffFetch<Record<string, unknown>>("/api/v1/stock/barcodes", { method: "POST", body: JSON.stringify(payload) }),
    scanCode: (code: string) => bffFetch<Record<string, unknown>>(`/api/v1/stock/barcodes/scan/${encodeURIComponent(code)}`),
    // Asset Extensions
    listWarranties: () => bffFetch<{ items: Array<Record<string, unknown>>; total: number }>("/api/v1/assets/warranties"),
    getAssetQr: (assetId: number) => bffFetch<{ asset_id: number; asset_code: string; name: string; qr_token: string; qr_svg: string; qr_data_uri: string; barcode_svg: string; barcode_data_uri: string }>(`/api/v1/assets/${assetId}/qr`),
    updateAssetWarranty: (assetId: number, payload: { warranty_provider?: string | null; warranty_start_date?: string | null; warranty_end_date?: string | null; warranty_terms?: string | null }) =>
      bffFetch<Record<string, unknown>>(`/api/v1/assets/${assetId}/warranty`, { method: "PATCH", body: JSON.stringify(payload) }),
    listInspections: (assetId: number) => bffFetch<{ items: Array<Record<string, unknown>>; total: number }>(`/api/v1/assets/${assetId}/inspections`),
    createInspection: (assetId: number, payload: Record<string, unknown>) =>
      bffFetch<Record<string, unknown>>(`/api/v1/assets/${assetId}/inspections`, { method: "POST", body: JSON.stringify(payload) }),
    listDisposals: () => bffFetch<{ items: Array<Record<string, unknown>>; total: number }>("/api/v1/assets/disposals"),
    createDisposal: (payload: Record<string, unknown>) =>
      bffFetch<Record<string, unknown>>("/api/v1/assets/disposals", { method: "POST", body: JSON.stringify(payload) }),
    transitionDisposal: (id: number, action: "approve" | "reject" | "complete", reason?: string) =>
      bffFetch<Record<string, unknown>>(`/api/v1/assets/disposals/${id}/${action}`, { method: "POST", body: JSON.stringify({ reason: reason || null }) }),
    // Admin, Valuation, Advanced Reports, Schedules
    getStockValuation: () => bffFetch<Record<string, unknown>>("/api/v1/reports/stock-valuation"),
    getAdvancedReport: (key: string) => bffFetch<Record<string, unknown>>(`/api/v1/reports/advanced/${key}`),
    exportAdvancedReportUrl: (key: string, format: "csv" | "xlsx" | "pdf") =>
      buildBffUrl(`/api/v1/reports/advanced/${key}/export?format=${format}`),
    listActivityLogs: (limit = 100) => bffFetch<{ items: Array<Record<string, unknown>>; total: number }>(`/api/v1/admin/activity-logs?limit=${limit}`),
    listReportSchedules: () => bffFetch<{ items: Array<Record<string, unknown>>; total: number }>("/api/v1/reports/schedules"),
    createReportSchedule: (payload: Record<string, unknown>) =>
      bffFetch<Record<string, unknown>>("/api/v1/reports/schedules", { method: "POST", body: JSON.stringify(payload) }),
    runReportSchedule: (id: number) =>
      bffFetch<Record<string, unknown>>(`/api/v1/reports/schedules/${id}/run`, { method: "POST" }),
    runDueReportSchedules: () =>
      bffFetch<Record<string, unknown>>("/api/v1/reports/schedules/run-due", { method: "POST" }),
  },
};
