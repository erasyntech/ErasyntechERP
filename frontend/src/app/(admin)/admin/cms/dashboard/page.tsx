import React from "react";
import { CmsModuleRoute } from "@/components/cms/CmsModuleRoute";

export default function CmsDashboardPage() {
  return <CmsModuleRoute tab="dashboard" nextPath="/admin/cms/dashboard" />;
}
