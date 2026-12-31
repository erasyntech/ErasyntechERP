import React from "react";
import { CmsModuleRoute } from "@/components/cms/CmsModuleRoute";

export const dynamic = "force-dynamic";

export default function CmsDashboardPage() {
  return <CmsModuleRoute tab="dashboard" nextPath="/admin/cms/dashboard" />;
}
