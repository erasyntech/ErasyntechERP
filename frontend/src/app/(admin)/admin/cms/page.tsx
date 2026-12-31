import React from "react";
import { CmsModuleRoute } from "@/components/cms/CmsModuleRoute";

export const dynamic = "force-dynamic";

export default function CmsAdminPage() {
  return <CmsModuleRoute tab="pages" nextPath="/admin/cms" />;
}
