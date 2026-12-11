import { describe, it, expect, vi, beforeEach } from "vitest";
import { NextRequest } from "next/server";
import { proxy } from "@/proxy";

describe("Next.js 16 Server-Side /admin Proxy Authorization Boundary", () => {
  beforeEach(() => {
    vi.restoreAllMocks();
  });

  it("redirects unauthenticated /admin requests to /login with no-store cache headers", async () => {
    const req = new NextRequest("http://localhost:3000/admin");
    const res = await proxy(req);

    expect(res.status).toBe(307);
    expect(res.headers.get("location")).toContain("/login?next=%2Fadmin");
    expect(res.headers.get("cache-control")).toContain("no-store");
  });

  it("returns 401 JSON for unauthenticated JSON /admin requests", async () => {
    const req = new NextRequest("http://localhost:3000/admin", {
      headers: { Accept: "application/json" },
    });
    const res = await proxy(req);

    expect(res.status).toBe(401);
    expect(res.headers.get("cache-control")).toContain("no-store");
  });

  it("returns 403 Forbidden when BFF denies admin permission for authenticated non-admin", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(new Response(null, { status: 403 }))
    );

    const req = new NextRequest("http://localhost:3000/admin", {
      headers: { Cookie: "erasyntech_session=viewer-session-token" },
    });
    const res = await proxy(req);

    expect(res.status).toBe(403);
    expect(res.headers.get("cache-control")).toContain("no-store");
  });

  it("fails closed with 503 when BFF verification is unreachable", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockRejectedValue(new Error("ECONNREFUSED"))
    );

    const req = new NextRequest("http://localhost:3000/admin", {
      headers: { Cookie: "erasyntech_session=some-token" },
    });
    const res = await proxy(req);

    expect(res.status).toBe(503);
    expect(res.headers.get("cache-control")).toContain("no-store");
  });

  it("allows verified administrator sessions and sets private no-store cache headers", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(
        new Response(JSON.stringify({ authorized: true }), { status: 200 })
      )
    );

    const req = new NextRequest("http://localhost:3000/admin", {
      headers: { Cookie: "erasyntech_session=admin-session-token" },
    });
    const res = await proxy(req);

    expect(res.status).toBe(200);
    expect(res.headers.get("cache-control")).toBe("no-store, private");
    expect(res.headers.get("vary")).toBe("Cookie");
  });
});
