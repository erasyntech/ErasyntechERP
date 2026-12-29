import { afterEach, describe, expect, it, vi } from "vitest";
import { onRequest, resolveApprovedPreviewOrigin } from "../../functions/api/v1/[[path]]";

const ALLOWED_HOST = "erasyntech-bff-preview.onrender.com";
const VALID_ENV = {
  PREVIEW_BFF_ORIGIN: `https://${ALLOWED_HOST}`,
  PREVIEW_BFF_ALLOWED_HOST: ALLOWED_HOST,
};

afterEach(() => {
  vi.restoreAllMocks();
});

describe("preview api proxy [[path]].ts", () => {
  it("fails closed (503) when PREVIEW_BFF_ORIGIN is missing or invalid", async () => {
    for (const env of [
      {},
      { PREVIEW_BFF_ALLOWED_HOST: ALLOWED_HOST },
      { PREVIEW_BFF_ORIGIN: `http://${ALLOWED_HOST}`, PREVIEW_BFF_ALLOWED_HOST: ALLOWED_HOST },
      { PREVIEW_BFF_ORIGIN: `https://user:pass@${ALLOWED_HOST}`, PREVIEW_BFF_ALLOWED_HOST: ALLOWED_HOST },
      { PREVIEW_BFF_ORIGIN: `https://${ALLOWED_HOST}/extra`, PREVIEW_BFF_ALLOWED_HOST: ALLOWED_HOST },
      { PREVIEW_BFF_ORIGIN: `https://${ALLOWED_HOST}?a=1`, PREVIEW_BFF_ALLOWED_HOST: ALLOWED_HOST },
      { PREVIEW_BFF_ORIGIN: `https://${ALLOWED_HOST}#frag`, PREVIEW_BFF_ALLOWED_HOST: ALLOWED_HOST },
      { PREVIEW_BFF_ORIGIN: "https://other.onrender.com", PREVIEW_BFF_ALLOWED_HOST: ALLOWED_HOST },
      {
        PREVIEW_BFF_ORIGIN: "https://erasyntech-bff-prod.onrender.com",
        PREVIEW_BFF_ALLOWED_HOST: "erasyntech-bff-prod.onrender.com",
      },
    ]) {
      expect(resolveApprovedPreviewOrigin(env)).toBeNull();
      const resp = await onRequest({
        request: new Request("https://preview.erasyntech-public-preview.pages.dev/api/v1/health"),
        env,
        params: { path: ["health"] },
      });
      expect(resp.status).toBe(503);
    }
  });

  it("forwards method, query string, body, allowed headers, strips hop-by-hop, preserves multiple Set-Cookie, and drops wildcard CORS", async () => {
    let capturedUrl = "";
    let capturedInit: RequestInit | undefined;

    vi.spyOn(globalThis, "fetch").mockImplementation(async (input, init) => {
      capturedUrl = String(input);
      capturedInit = init;
      const h = new Headers({
        "content-type": "application/json",
        "access-control-allow-origin": "*",
        connection: "keep-alive",
      });
      h.append("Set-Cookie", "erasyntech_session=abc; HttpOnly; Secure; SameSite=Lax; Path=/");
      h.append("Set-Cookie", "erasyntech_csrf=xyz; Secure; SameSite=Lax; Path=/");
      return new Response(JSON.stringify({ ok: true }), { status: 200, headers: h });
    });

    const req = new Request(
      "https://preview.erasyntech-public-preview.pages.dev/api/v1/auth/login?next=%2Fworkspace",
      {
        method: "POST",
        headers: {
          "content-type": "application/json",
          cookie: "pre=1",
          origin: "https://preview.erasyntech-public-preview.pages.dev",
          referer: "https://preview.erasyntech-public-preview.pages.dev/login",
          "x-csrf-token": "tok123",
          "x-request-id": "req-1",
          connection: "close",
        },
        body: JSON.stringify({ email: "user@example.invalid" }),
      }
    );

    const resp = await onRequest({ request: req, env: VALID_ENV, params: { path: ["auth", "login"] } });
    expect(resp.status).toBe(200);
    expect(capturedUrl).toBe(`https://${ALLOWED_HOST}/api/v1/auth/login?next=%2Fworkspace`);
    expect(capturedInit?.method).toBe("POST");
    expect(capturedInit?.redirect).toBe("manual");

    const fwd = new Headers(capturedInit?.headers);
    expect(fwd.get("cookie")).toBe("pre=1");
    expect(fwd.get("x-csrf-token")).toBe("tok123");
    expect(fwd.get("x-request-id")).toBe("req-1");
    expect(fwd.get("connection")).toBeNull();
    expect(fwd.get("host")).toBeNull();

    expect(resp.headers.get("access-control-allow-origin")).toBeNull();
    expect(resp.headers.get("connection")).toBeNull();
    expect(resp.headers.getSetCookie()).toHaveLength(2);
    expect(resp.headers.getSetCookie()[0]).toContain("erasyntech_session=abc");
    expect(resp.headers.getSetCookie()[1]).toContain("erasyntech_csrf=xyz");
  });

  it("preserves upstream error status codes verbatim", async () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValue(
      new Response(JSON.stringify({ detail: "Forbidden" }), {
        status: 403,
        headers: { "content-type": "application/json" },
      })
    );
    const resp = await onRequest({
      request: new Request("https://preview.erasyntech-public-preview.pages.dev/api/v1/assets"),
      env: VALID_ENV,
      params: { path: ["assets"] },
    });
    expect(resp.status).toBe(403);
    expect(await resp.json()).toEqual({ detail: "Forbidden" });
  });
});
