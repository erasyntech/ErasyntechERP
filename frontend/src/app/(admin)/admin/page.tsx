import React from "react";
import Link from "next/link";
import { cookies } from "next/headers";
import { redirect } from "next/navigation";
import { Shield } from "lucide-react";
import {
  AdminDashboardClient,
  type AdminOverviewData,
} from "@/components/admin/AdminDashboardClient";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/Card";

export const dynamic = "force-dynamic";

const BFF_ORIGIN = process.env.BFF_INTERNAL_URL || "http://127.0.0.1:8000";
const SESSION_COOKIE_NAME = "erasyntech_session";

function UnauthorizedAdminCard({ message }: { message: string }) {
  return (
    <div className="flex min-h-screen items-center justify-center bg-slate-50 p-6 dark:bg-slate-950">
      <Card className="w-full max-w-md">
        <CardHeader>
          <div className="flex items-center justify-between">
            <CardTitle className="flex items-center gap-2 text-lg">
              <Shield className="h-5 w-5 text-red-600" aria-hidden="true" />
              Access Restricted
            </CardTitle>
            <Badge tone="danger">403 Unauthorized</Badge>
          </div>
        </CardHeader>
        <CardContent className="space-y-4 text-sm text-slate-600 dark:text-slate-300">
          <p>{message}</p>
          <div className="flex flex-wrap gap-2">
            <Link href="/login?next=/admin">
              <Button size="sm">Sign In</Button>
            </Link>
            <Link href="/erp">
              <Button variant="outline" size="sm">
                Return to ERP Workspace
              </Button>
            </Link>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}

export default async function SuperAdminPortalPage() {
  const cookieStore = await cookies();
  const sessionCookie = cookieStore.get(SESSION_COOKIE_NAME)?.value;

  if (!sessionCookie) {
    redirect("/login?next=/admin");
  }

  let overview: AdminOverviewData | null = null;
  let deniedMessage: string | null = null;
  let shouldRedirectLogin = false;

  try {
    const res = await fetch(`${BFF_ORIGIN}/api/v1/admin/overview`, {
      method: "GET",
      headers: {
        Cookie: `${SESSION_COOKIE_NAME}=${sessionCookie}`,
      },
      cache: "no-store",
    });

    if (res.status === 401) {
      shouldRedirectLogin = true;
    } else if (!res.ok) {
      deniedMessage =
        "Your account does not have server-verified administrator permissions to access the Super Admin portal.";
    } else {
      overview = (await res.json()) as AdminOverviewData;
    }
  } catch {
    deniedMessage =
      "Unable to verify administrator authorization with the backend service.";
  }

  if (shouldRedirectLogin) {
    redirect("/login?next=/admin");
  }

  if (deniedMessage) {
    return <UnauthorizedAdminCard message={deniedMessage} />;
  }

  if (!overview?.authorized) {
    return (
      <UnauthorizedAdminCard message="Administrator authorization could not be confirmed." />
    );
  }

  return <AdminDashboardClient initialOverview={overview} />;
}
