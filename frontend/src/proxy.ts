import { NextResponse } from "next/server";
import type { NextRequest } from "next/server";

const BFF_ORIGIN = process.env.BFF_INTERNAL_URL || "http://127.0.0.1:8000";
const SESSION_COOKIE_NAME = "erasyntech_session";

/**
 * Next.js 16 server-side Proxy boundary for `/admin`.
 *
 * Verifies authentication and server-authoritative admin permission with the BFF
 * before `/admin` is rendered. Never trusts client-side roles or headers.
 */
export async function proxy(request: NextRequest) {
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
    loginUrl.searchParams.set("next", request.nextUrl.pathname);
    const res = NextResponse.redirect(loginUrl);
    res.headers.set("Cache-Control", "no-store, private");
    return res;
  }

  try {
    const verifyRes = await fetch(`${BFF_ORIGIN}/api/v1/admin/overview?limit=1`, {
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
      loginUrl.searchParams.set("next", request.nextUrl.pathname);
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
  matcher: ["/admin/:path*"],
};
