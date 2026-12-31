import React from "react";
import { CmsModuleRoute } from "@/components/cms/CmsModuleRoute";

export const dynamic = "force-dynamic";

export default function CmsNavigationPage() {
  return <CmsModuleRoute tab="navigation" nextPath="/admin/cms/navigation" />;
}
