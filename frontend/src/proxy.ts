import { NextResponse } from "next/server";
import type { NextRequest } from "next/server";

const BFF_ORIGIN = process.env.BFF_INTERNAL_URL || "http://127.0.0.1:8000";
const SESSION_COOKIE_NAME = "erasyntech_session";

/**
 * Next.js 16 server-side Proxy boundary:
 * 1. `/admin/cms/*`: verifies CMS staff session & MFA via `/api/v1/admin/session?scope=cms`.
 * 2. `/admin/*`: verifies Super Admin via `/api/v1/admin/overview?limit=1`.
 * 3. `/en/*` & `/bn/*`: fails closed on emergency-unpublished CMS slugs (SEC-06).
 */
export async function proxy(request: NextRequest) {
  const pathname = request.nextUrl.pathname;

  if (pathname === "/preview" || pathname.startsWith("/preview/")) {
    const response = NextResponse.next();
    response.headers.set("Cache-Control", "no-store, private");
    response.headers.set("X-Robots-Tag", "noindex, nofollow");
    return response;
  }

  // SEC-06: Authoritative revocation check for locale-prefixed public CMS routes
  if (pathname.startsWith("/en/") || pathname.startsWith("/bn/")) {
    const parts = pathname.split("/").filter(Boolean);
    const slug = parts[parts.length - 1] ?? "";
    if (slug) {
      try {
        const statusRes = await fetch(
          `${BFF_ORIGIN}/api/v1/public/cms/status/${encodeURIComponent(slug)}`,
          { method: "GET", cache: "no-store" }
        );
        if (!statusRes.ok) {
          return new NextResponse("503 Service Unavailable: Content status check failed", {
            status: 503,
            headers: {
              "Content-Type": "text/plain; charset=utf-8",
              "Cache-Control": "no-store, private",
            },
          });
        }
        const statusData = (await statusRes.json()) as { revoked?: boolean };
        if (statusData.revoked) {
          return new NextResponse("404 Not Found", {
            status: 404,
            headers: {
              "Content-Type": "text/plain; charset=utf-8",
              "Cache-Control": "no-store, private",
            },
          });
        }
      } catch {
        return new NextResponse("503 Service Unavailable: Content status check failed", {
          status: 503,
          headers: {
            "Content-Type": "text/plain; charset=utf-8",
            "Cache-Control": "no-store, private",
          },
        });
      }
    }
    return NextResponse.next();
  }

  const sessionCookie = request.cookies.get(SESSION_COOKIE_NAME)?.value;
  const wantsJson = request.headers
    .get("accept")
    ?.includes("application/json");

  if (!sessionCookie) {
    if (wantsJson) {
      return NextResponse.json(
        { detail: "Authentication required" },
        { status: 401, headers: { "Cache-Control": "no-store, private" } }
      );
    }
    const loginUrl = new URL("/login", request.url);
    loginUrl.searchParams.set("next", pathname);
    const res = NextResponse.redirect(loginUrl);
    res.headers.set("Cache-Control", "no-store, private");
    return res;
  }

  const verifyPath = pathname.startsWith("/admin/cms")
    ? "/api/v1/admin/session?scope=cms"
    : "/api/v1/admin/overview?limit=1";

  try {
    const verifyRes = await fetch(`${BFF_ORIGIN}${verifyPath}`, {
      method: "GET",
      headers: {
        Cookie: `${SESSION_COOKIE_NAME}=${sessionCookie}`,
      },
      cache: "no-store",
    });

    if (verifyRes.status === 401) {
      if (wantsJson) {
        return NextResponse.json(
          { detail: "Authentication required" },
          { status: 401, headers: { "Cache-Control": "no-store, private" } }
        );
      }
      const loginUrl = new URL("/login", request.url);
      loginUrl.searchParams.set("next", pathname);
      const res = NextResponse.redirect(loginUrl);
      res.headers.set("Cache-Control", "no-store, private");
      return res;
    }

    if (!verifyRes.ok) {
      return new NextResponse("403 Forbidden: Administrator access required", {
        status: 403,
        headers: {
          "Content-Type": "text/plain; charset=utf-8",
          "Cache-Control": "no-store, private",
        },
      });
    }
  } catch {
    return new NextResponse(
      "503 Service Unavailable: Authorization verification failed",
      {
        status: 503,
        headers: {
          "Content-Type": "text/plain; charset=utf-8",
          "Cache-Control": "no-store, private",
        },
      }
    );
  }

  const response = NextResponse.next();
  response.headers.set("Cache-Control", "no-store, private");
  response.headers.set("Vary", "Cookie");
  return response;
}

export const config = {
  matcher: ["/admin/:path*", "/en/:path*", "/bn/:path*", "/preview", "/preview/:path*"],
};
