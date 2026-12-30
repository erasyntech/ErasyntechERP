interface Env {
  BFF_ENVIRONMENT?: string;
  PREVIEW_BFF_ORIGIN?: string;
  PREVIEW_BFF_ALLOWED_HOST?: string;
  PROD_BFF_ORIGIN?: string;
  PROD_BFF_ALLOWED_HOST?: string;
}

const APPROVED_PRODUCTION_BFF_HOST = "erasyntech-bff.onrender.com";

interface PagesContext {
  request: Request;
  env: Env;
  params: { path?: string | string[] };
}

const HOP_BY_HOP_HEADERS = new Set([
  "host",
  "connection",
  "keep-alive",
  "proxy-authenticate",
  "proxy-authorization",
  "te",
  "trailer",
  "transfer-encoding",
  "upgrade",
]);

const ALLOWED_REQUEST_HEADERS = [
  "cookie",
  "origin",
  "referer",
  "content-type",
  "accept",
  "x-csrf-token",
  "x-request-id",
];

function json503(detail: string): Response {
  return new Response(JSON.stringify({ detail }), {
    status: 503,
    headers: { "content-type": "application/json; charset=utf-8" },
  });
}

export function resolveApprovedPreviewOrigin(env: Env): string | null {
  const rawOrigin = (env.PREVIEW_BFF_ORIGIN ?? "").trim();
  const allowedHost = (env.PREVIEW_BFF_ALLOWED_HOST ?? "").trim().toLowerCase();
  if (!rawOrigin || !allowedHost) {
    return null;
  }
  if (
    !allowedHost.endsWith(".onrender.com") ||
    allowedHost.includes("prod") ||
    allowedHost.includes("production")
  ) {
    return null;
  }

  let parsed: URL;
  try {
    parsed = new URL(rawOrigin);
  } catch {
    return null;
  }

  if (parsed.protocol !== "https:") return null;
  if (parsed.username || parsed.password) return null;
  if (parsed.pathname !== "/" || parsed.search || parsed.hash) return null;
  if (parsed.port !== "") return null;
  if (parsed.hostname.toLowerCase() !== allowedHost) return null;

  return parsed.origin;
}

export function resolveApprovedProductionOrigin(env: Env): string | null {
  const rawOrigin = (env.PROD_BFF_ORIGIN ?? "").trim();
  const allowedHost = (env.PROD_BFF_ALLOWED_HOST ?? "").trim().toLowerCase();
  if (!rawOrigin || !allowedHost) {
    return null;
  }
  if (allowedHost !== APPROVED_PRODUCTION_BFF_HOST) {
    return null;
  }
  if (allowedHost.includes("preview")) {
    return null;
  }

  let parsed: URL;
  try {
    parsed = new URL(rawOrigin);
  } catch {
    return null;
  }

  if (parsed.protocol !== "https:") return null;
  if (parsed.username || parsed.password) return null;
  if (parsed.pathname !== "/" || parsed.search || parsed.hash) return null;
  if (parsed.port !== "") return null;
  if (parsed.hostname.toLowerCase() !== allowedHost) return null;

  return parsed.origin;
}

export function resolveApprovedBffOrigin(env: Env): {
  mode: "production" | "preview";
  origin: string | null;
} {
  const mode = (env.BFF_ENVIRONMENT ?? "").trim().toLowerCase();
  if (mode === "production") {
    return { mode: "production", origin: resolveApprovedProductionOrigin(env) };
  }
  return { mode: "preview", origin: resolveApprovedPreviewOrigin(env) };
}

export async function onRequest(context: PagesContext): Promise<Response> {
  const { request, env } = context;
  const { mode, origin } = resolveApprovedBffOrigin(env);
  if (!origin) {
    return json503(
      mode === "production"
        ? "Production API proxy is not configured with an approved Production BFF origin."
        : "Preview API proxy is not configured with an approved Preview BFF origin."
    );
  }

  const incomingUrl = new URL(request.url);
  if (!incomingUrl.pathname.startsWith("/api/v1/")) {
    return new Response(JSON.stringify({ detail: "Not Found" }), {
      status: 404,
      headers: { "content-type": "application/json; charset=utf-8" },
    });
  }

  const targetUrl = new URL(`${incomingUrl.pathname}${incomingUrl.search}`, origin);
  if (targetUrl.origin !== origin) {
    return json503("Rejected unexpected upstream origin.");
  }

  const fwdHeaders = new Headers();
  for (const name of ALLOWED_REQUEST_HEADERS) {
    const val = request.headers.get(name);
    if (val !== null) {
      fwdHeaders.set(name, val);
    }
  }
  for (const h of HOP_BY_HOP_HEADERS) {
    fwdHeaders.delete(h);
  }

  const method = request.method.toUpperCase();
  const hasBody = method !== "GET" && method !== "HEAD";

  const upstreamResp = await fetch(targetUrl.toString(), {
    method,
    headers: fwdHeaders,
    body: hasBody ? request.body : undefined,
    redirect: "manual",
  });

  const outHeaders = new Headers();
  upstreamResp.headers.forEach((value, key) => {
    const lower = key.toLowerCase();
    if (lower === "set-cookie" || HOP_BY_HOP_HEADERS.has(lower)) {
      return;
    }
    if (lower === "access-control-allow-origin" && value.trim() === "*") {
      return;
    }
    outHeaders.append(key, value);
  });

  const setCookies =
    typeof upstreamResp.headers.getSetCookie === "function"
      ? upstreamResp.headers.getSetCookie()
      : [];
  for (const cookie of setCookies) {
    outHeaders.append("Set-Cookie", cookie);
  }

  return new Response(upstreamResp.body, {
    status: upstreamResp.status,
    statusText: upstreamResp.statusText,
    headers: outHeaders,
  });
}
