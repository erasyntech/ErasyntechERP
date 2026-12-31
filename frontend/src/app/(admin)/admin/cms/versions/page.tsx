import React from "react";
import { CmsModuleRoute } from "@/components/cms/CmsModuleRoute";

export const dynamic = "force-dynamic";

export default function CmsVersionsPage() {
  return <CmsModuleRoute tab="revisions" nextPath="/admin/cms/versions" />;
}
