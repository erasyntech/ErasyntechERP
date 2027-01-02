"use client";

import React, { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { CmsAdminClient, type CmsTabId } from "@/components/cms/CmsAdminClient";
import { BffApiError, bffFetch } from "@/lib/bff-client";

interface CmsSessionContext {
  platformPermissions: string[];
  roleName: string;
  subject: string;
}

/**
 * Static-export-compatible CMS route guard.
 *
 * The CMS admin must run inside the Cloudflare Pages static export, where
 * server cookies()/redirect() and force-dynamic are unavailable. This client
 * guard verifies the session via the existing BFF endpoint
 * `GET /api/v1/admin/session?scope=cms` (401 without a session, 403 when
 * MFA is unverified or CMS_PAGE_READ is missing) and renders nothing but a
 * loading state until authorization succeeds. Every BFF API call remains
 * independently authorized server-side (session + MFA + permission + CSRF),
 * so hiding content here is never the security boundary.
 */
export function CmsModuleRoute({ tab, nextPath }: { tab: CmsTabId; nextPath: string }) {
  const router = useRouter();
  const [ctx, setCtx] = useState<CmsSessionContext | null>(null);
  const [deniedMessage, setDeniedMessage] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    bffFetch<{ platform_permissions?: string[]; role?: string; subject?: string }>(
      "/api/v1/admin/session?scope=cms"
    )
      .then((data) => {
        if (cancelled) return;
        setCtx({
          platformPermissions: Array.isArray(data.platform_permissions) ? data.platform_permissions : [],
          roleName: typeof data.role === "string" ? data.role : "",
          subject: typeof data.subject === "string" ? data.subject : "",
        });
      })
      .catch((err: unknown) => {
        if (cancelled) return;
        if (err instanceof BffApiError && err.status === 401) {
          router.replace(`/login?next=${encodeURIComponent(nextPath)}`);
          return;
        }
        if (err instanceof BffApiError && err.status === 403) {
          setDeniedMessage("403 Forbidden: CMS Administrator permissions required.");
          return;
        }
        setDeniedMessage("503 Service Unavailable: Unable to verify CMS administrator session.");
      });
    return () => {
      cancelled = true;
    };
  }, [nextPath, router]);

  if (deniedMessage) {
    return <div className="p-8 text-center text-sm text-red-600">{deniedMessage}</div>;
  }
  if (!ctx) {
    return <div className="p-8 text-center text-sm text-slate-500">Verifying CMS access…</div>;
  }
  return (
    <CmsAdminClient
      platformPermissions={ctx.platformPermissions}
      roleName={ctx.roleName}
      subject={ctx.subject}
      initialTab={tab}
    />
  );
}
