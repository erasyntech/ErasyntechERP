import React from "react";
import { CmsModuleRoute } from "@/components/cms/CmsModuleRoute";

export default function CmsAdminPage() {
  return <CmsModuleRoute tab="pages" nextPath="/admin/cms" />;
}
