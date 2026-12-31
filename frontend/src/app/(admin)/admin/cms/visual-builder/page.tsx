import React from "react";
import { CmsModuleRoute } from "@/components/cms/CmsModuleRoute";

export const dynamic = "force-dynamic";

export default function CmsVisualBuilderPage() {
  return <CmsModuleRoute tab="builder" nextPath="/admin/cms/visual-builder" />;
}
