import React from "react";
import { CmsModuleRoute } from "@/components/cms/CmsModuleRoute";

export default function CmsVersionsPage() {
  return <CmsModuleRoute tab="revisions" nextPath="/admin/cms/versions" />;
}
