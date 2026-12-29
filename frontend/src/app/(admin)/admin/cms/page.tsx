import React from "react";
import { cookies } from "next/headers";
import { redirect } from "next/navigation";
import { CmsAdminClient } from "@/components/cms/CmsAdminClient";

export const dynamic = "force-dynamic";

const BFF_ORIGIN = process.env.BFF_INTERNAL_URL || "http://127.0.0.1:8000";
const SESSION_COOKIE_NAME = "erasyntech_session";

export default async function CmsAdminPage() {
  const cookieStore = await cookies();
  const sessionCookie = cookieStore.get(SESSION_COOKIE_NAME)?.value;
  if (!sessionCookie) {
    redirect("/login?next=/admin/cms");
  }

  let shouldRedirectLogin = false;
  let deniedMessage: string | null = null;
  let platformPermissions: string[] = [];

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
      const data = (await res.json()) as { platform_permissions?: string[] };
      platformPermissions = Array.isArray(data.platform_permissions)
        ? data.platform_permissions
        : [];
    }
  } catch {
    deniedMessage = "503 Service Unavailable: Unable to verify CMS administrator session.";
  }

  if (shouldRedirectLogin) {
    redirect("/login?next=/admin/cms");
  }
  if (deniedMessage) {
    return (
      <div className="p-8 text-center text-sm text-red-600">{deniedMessage}</div>
    );
  }

  return <CmsAdminClient platformPermissions={platformPermissions} />;
}
