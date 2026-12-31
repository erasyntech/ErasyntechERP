import React from "react";
import { CmsModuleRoute } from "@/components/cms/CmsModuleRoute";

export const dynamic = "force-dynamic";

export default function CmsSeoPage() {
  return <CmsModuleRoute tab="seo" nextPath="/admin/cms/seo" />;
}
