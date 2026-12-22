import { describe, it, expect, vi, beforeEach } from "vitest";
import { NextRequest } from "next/server";
import { proxy } from "@/proxy";
import { GET as previewGet } from "@/app/api/preview/route";
import { POST as revalidatePost } from "@/app/api/revalidate/route";

vi.mock("next/cache", () => ({
  revalidateTag: vi.fn(),
}));

describe("CMS M1 Proxy, Preview & Revalidation Security Tests", () => {
  beforeEach(() => {
    vi.restoreAllMocks();
  });

  it("verifies /admin/cms via /api/v1/admin/session?scope=cms and allows CMS staff", async () => {
    const fetchMock = vi
      .fn()
      .mockResolvedValue(new Response(JSON.stringify({ authorized: true }), { status: 200 }));
    vi.stubGlobal("fetch", fetchMock);

    const req = new NextRequest("http://localhost:3000/admin/cms", {
      headers: { Cookie: "erasyntech_session=cms-editor-tok" },
    });
    const res = await proxy(req);
    expect(res.status).toBe(200);
    expect(fetchMock).toHaveBeenCalledWith(
      expect.stringContaining("/api/v1/admin/session?scope=cms"),
      expect.any(Object)
    );
  });

  it("blocks emergency-unpublished /en/* slug with 404 and fails closed with 503 if status check fails", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(
        new Response(JSON.stringify({ slug: "legal-notice", published: false, revoked: true }), {
          status: 200,
        })
      )
    );

    const req = new NextRequest("http://localhost:3000/en/legal-notice");
    const res = await proxy(req);
    expect(res.status).toBe(404);
    expect(res.headers.get("cache-control")).toContain("no-store");

    vi.stubGlobal("fetch", vi.fn().mockRejectedValue(new Error("ECONNREFUSED")));
    const failRes = await proxy(new NextRequest("http://localhost:3000/bn/legal-notice"));
    expect(failRes.status).toBe(503);
    expect(failRes.headers.get("cache-control")).toContain("no-store");
  });

  it("exchanges preview token with no-store and noindex headers and propagates 410 replay", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(
        new Response(JSON.stringify({ preview: true, title: "Draft" }), { status: 200 })
      )
    );
    const okRes = await previewGet(
      new NextRequest("http://localhost:3000/api/preview?token=tok123456&locale=en-US")
    );
    expect(okRes.status).toBe(200);
    expect(okRes.headers.get("cache-control")).toBe("no-store, private");
    expect(okRes.headers.get("x-robots-tag")).toBe("noindex, nofollow");

    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(
        new Response(JSON.stringify({ detail: "Preview token already consumed" }), { status: 410 })
      )
    );
    const replayRes = await previewGet(
      new NextRequest("http://localhost:3000/api/preview?token=tok123456&locale=en-US")
    );
    expect(replayRes.status).toBe(410);
    expect(replayRes.headers.get("cache-control")).toBe("no-store, private");
    expect(replayRes.headers.get("x-robots-tag")).toBe("noindex, nofollow");
  });

  it("sets no-store and noindex headers on /preview in proxy and rejects missing or expired tokens", async () => {
    const proxyRes = await proxy(new NextRequest("http://localhost:3000/preview?token=abc"));
    expect(proxyRes.status).toBe(200);
    expect(proxyRes.headers.get("cache-control")).toBe("no-store, private");
    expect(proxyRes.headers.get("x-robots-tag")).toBe("noindex, nofollow");

    const missingRes = await previewGet(new NextRequest("http://localhost:3000/api/preview"));
    expect(missingRes.status).toBe(400);
    expect(missingRes.headers.get("cache-control")).toBe("no-store, private");
    expect(missingRes.headers.get("x-robots-tag")).toBe("noindex, nofollow");

    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(
        new Response(JSON.stringify({ detail: "Preview token expired" }), { status: 401 })
      )
    );
    const expiredRes = await previewGet(
      new NextRequest("http://localhost:3000/api/preview?token=expired-tok&locale=en-US")
    );
    expect(expiredRes.status).toBe(401);
    expect(expiredRes.headers.get("cache-control")).toBe("no-store, private");
    expect(expiredRes.headers.get("x-robots-tag")).toBe("noindex, nofollow");
  });

  it("enforces secret authentication on POST /api/revalidate", async () => {
    process.env.CMS_REVALIDATE_SECRET = "test-secret-123";
    const bad = await revalidatePost(
      new NextRequest("http://localhost:3000/api/revalidate", {
        method: "POST",
        headers: { "x-revalidate-secret": "wrong", "content-type": "application/json" },
        body: JSON.stringify({ tags: ["cms-page:home"] }),
      })
    );
    expect(bad.status).toBe(401);

    const ok = await revalidatePost(
      new NextRequest("http://localhost:3000/api/revalidate", {
        method: "POST",
        headers: { "x-revalidate-secret": "test-secret-123", "content-type": "application/json" },
        body: JSON.stringify({ tags: ["cms-page:home"] }),
      })
    );
    expect(ok.status).toBe(200);
  });
});
