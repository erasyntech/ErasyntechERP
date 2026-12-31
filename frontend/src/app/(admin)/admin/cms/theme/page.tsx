import React from "react";
import { CmsModuleRoute } from "@/components/cms/CmsModuleRoute";

export const dynamic = "force-dynamic";

export default function CmsThemePage() {
  return <CmsModuleRoute tab="theme" nextPath="/admin/cms/theme" />;
}
