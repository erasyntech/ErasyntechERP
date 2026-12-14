import { NextResponse } from "next/server";
import type { NextRequest } from "next/server";
import {
  exchangePreviewToken,
  PREVIEW_SECURITY_HEADERS,
} from "@/lib/cms-preview";

export async function GET(request: NextRequest) {
  const token = request.nextUrl.searchParams.get("token") || "";
  const locale = request.nextUrl.searchParams.get("locale") || "en-US";

  const result = await exchangePreviewToken(token, locale);

  if (!result.ok) {
    if (result.status === 400) {
      return NextResponse.json(
        { detail: result.detail },
        { status: 400, headers: PREVIEW_SECURITY_HEADERS }
      );
    }
    if (result.status === 503 && !result.rawBody) {
      return new NextResponse("503 Preview Unavailable", {
        status: 503,
        headers: {
          "Content-Type": "text/plain; charset=utf-8",
          ...PREVIEW_SECURITY_HEADERS,
        },
      });
    }
    return new NextResponse(result.rawBody || result.detail, {
      status: result.status,
      headers: {
        "Content-Type": "application/json",
        ...PREVIEW_SECURITY_HEADERS,
      },
    });
  }

  const response = NextResponse.json(result.data, {
    status: 200,
    headers: PREVIEW_SECURITY_HEADERS,
  });
  response.cookies.set("erasyntech_cms_preview", "1", {
    httpOnly: true,
    sameSite: "lax",
    secure: process.env.NODE_ENV === "production",
    path: "/",
    maxAge: 900,
  });
  return response;
}
