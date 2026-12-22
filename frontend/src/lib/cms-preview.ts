const BFF_ORIGIN = process.env.BFF_INTERNAL_URL || "http://127.0.0.1:8000";

export interface CmsPreviewPayload {
  preview: boolean;
  page_id: string;
  revision_id: string;
  locale: string;
  title: string;
  blocks: Array<Record<string, unknown>>;
}

export type PreviewExchangeResult =
  | { ok: true; status: 200; data: CmsPreviewPayload }
  | { ok: false; status: number; detail: string; rawBody?: string };

export const PREVIEW_SECURITY_HEADERS = {
  "Cache-Control": "no-store, private",
  "X-Robots-Tag": "noindex, nofollow",
} as const;

async function postExchangeWithRetry(
  token: string,
  locale: string
): Promise<Response> {
  const url = `${BFF_ORIGIN}/api/v1/admin/cms/preview/exchange`;
  const init: RequestInit = {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ token, locale }),
    cache: "no-store",
  };
  try {
    return await fetch(url, init);
  } catch {
    await new Promise((r) => setTimeout(r, 1000));
    return fetch(url, init);
  }
}

function extractErrorDetail(rawBody: string, fallback: string): string {
  if (!rawBody) return fallback;
  try {
    const parsed = JSON.parse(rawBody) as { detail?: unknown; message?: unknown };
    if (typeof parsed.detail === "string" && parsed.detail.trim()) {
      return parsed.detail;
    }
    if (typeof parsed.message === "string" && parsed.message.trim()) {
      return parsed.message;
    }
  } catch {
    // Non-JSON error body; fall through to raw text if concise
  }
  return rawBody.trim() || fallback;
}

export async function exchangePreviewToken(
  token: string,
  locale = "en-US"
): Promise<PreviewExchangeResult> {
  const trimmedToken = token.trim();
  if (!trimmedToken) {
    return { ok: false, status: 400, detail: "Preview token required" };
  }

  try {
    const res = await postExchangeWithRetry(trimmedToken, locale || "en-US");
    if (!res.ok) {
      const rawBody = await res.text();
      return {
        ok: false,
        status: res.status,
        detail: extractErrorDetail(rawBody, "Preview token invalid or expired"),
        rawBody,
      };
    }

    const data = (await res.json()) as CmsPreviewPayload;
    return { ok: true, status: 200, data };
  } catch {
    return {
      ok: false,
      status: 503,
      detail: "Preview service unavailable",
    };
  }
}
