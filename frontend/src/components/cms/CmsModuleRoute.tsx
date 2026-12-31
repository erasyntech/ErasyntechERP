import React from "react";
import { cookies } from "next/headers";
import { redirect } from "next/navigation";
import { CmsAdminClient, type CmsTabId } from "@/components/cms/CmsAdminClient";

const BFF_ORIGIN = process.env.BFF_INTERNAL_URL || "http://127.0.0.1:8000";
const SESSION_COOKIE_NAME = "erasyntech_session";

/**
 * Shared SSR guard for every CMS 2.0 module route. Mirrors the original
 * /admin/cms guard: no cookie -> login, BFF 401 -> login, other non-ok ->
 * 403 message, verification failure -> 503 message (fail-closed).
 * The BFF proxy (src/proxy.ts) enforces the same check at the edge.
 */
export async function CmsModuleRoute({ tab, nextPath }: { tab: CmsTabId; nextPath: string }) {
  const cookieStore = await cookies();
  const sessionCookie = cookieStore.get(SESSION_COOKIE_NAME)?.value;
  if (!sessionCookie) {
    redirect(`/login?next=${encodeURIComponent(nextPath)}`);
  }

  let shouldRedirectLogin = false;
  let deniedMessage: string | null = null;
  let platformPermissions: string[] = [];
  let roleName = "";
  let subject = "";

  try {
    const res = await fetch(`${BFF_ORIGIN}/api/v1/admin/session?scope=cms`, {
      method: "GET",
      headers: { Cookie: `${SESSION_COOKIE_NAME}=${sessionCookie}` },
      cache: "no-store",
    });
    if (res.status === 401) {
      shouldRedirectLogin = true;
    } else if (!res.ok) {
      deniedMessage = "403 Forbidden: CMS Administrator permissions required.";
    } else {
      const data = (await res.json()) as {
        platform_permissions?: string[];
        role?: string;
        subject?: string;
      };
      platformPermissions = Array.isArray(data.platform_permissions) ? data.platform_permissions : [];
      roleName = typeof data.role === "string" ? data.role : "";
      subject = typeof data.subject === "string" ? data.subject : "";
    }
  } catch {
    deniedMessage = "503 Service Unavailable: Unable to verify CMS administrator session.";
  }

  if (shouldRedirectLogin) {
    redirect(`/login?next=${encodeURIComponent(nextPath)}`);
  }
  if (deniedMessage) {
    return <div className="p-8 text-center text-sm text-red-600">{deniedMessage}</div>;
  }

  return (
    <CmsAdminClient
      platformPermissions={platformPermissions}
      roleName={roleName}
      subject={subject}
      initialTab={tab}
    />
  );
}
