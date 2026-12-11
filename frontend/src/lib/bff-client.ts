export interface BffUser {
  subject: string;
  display_name: string;
  role: string;
  permissions: string[];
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

function readCsrfCookie(): string | null {
  if (typeof document === "undefined") return null;
  const match = document.cookie
    .split("; ")
    .find((row) => row.startsWith("erasyntech_csrf="));
  return match ? decodeURIComponent(match.split("=")[1] ?? "") : null;
}

export async function bffFetch<T>(
  path: string,
  init: RequestInit = {}
): Promise<T> {
  const method = (init.method || "GET").toUpperCase();
  const headers = new Headers(init.headers);
  if (!headers.has("Content-Type") && init.body) {
    headers.set("Content-Type", "application/json");
  }
  if (method !== "GET" && method !== "HEAD" && method !== "OPTIONS") {
    const csrf = readCsrfCookie();
    if (csrf && !headers.has("X-CSRF-Token")) {
      headers.set("X-CSRF-Token", csrf);
    }
  }

  const res = await fetch(path, {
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

  return (await res.json()) as T;
}

export const bffApi = {
  login: (email: string, password: string) =>
    bffFetch<BffSessionResponse>("/api/v1/auth/login", {
      method: "POST",
      body: JSON.stringify({ email, password }),
    }),
  logout: () =>
    bffFetch<{ logged_out: boolean }>("/api/v1/auth/logout", {
      method: "POST",
    }),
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
    bffFetch<{ mfa_verified: boolean; recovery_codes: string[] }>(
      "/api/v1/auth/mfa/enroll/confirm",
      {
        method: "POST",
        body: JSON.stringify({ code }),
      }
    ),
  mfaVerify: (code: string) =>
    bffFetch<{ mfa_verified: boolean }>("/api/v1/auth/mfa/verify", {
      method: "POST",
      body: JSON.stringify({ code }),
    }),
  mfaRecover: (recovery_code: string) =>
    bffFetch<{ mfa_verified: boolean; remaining_recovery_codes: number }>(
      "/api/v1/auth/mfa/recover",
      {
        method: "POST",
        body: JSON.stringify({ recovery_code }),
      }
    ),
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
};
