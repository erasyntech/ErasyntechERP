import React from "react";
import { CmsModuleRoute } from "@/components/cms/CmsModuleRoute";

export const dynamic = "force-dynamic";

export default function CmsHeaderFooterPage() {
  return <CmsModuleRoute tab="headerfooter" nextPath="/admin/cms/header-footer" />;
}
