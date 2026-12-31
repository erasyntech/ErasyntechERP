import React from "react";
import { CmsModuleRoute } from "@/components/cms/CmsModuleRoute";

export const dynamic = "force-dynamic";

export default function CmsMediaPage() {
  return <CmsModuleRoute tab="media" nextPath="/admin/cms/media" />;
}
