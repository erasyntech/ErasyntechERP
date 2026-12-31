import React from "react";
import { CmsModuleRoute } from "@/components/cms/CmsModuleRoute";

export const dynamic = "force-dynamic";

export default function CmsPublishingPage() {
  return <CmsModuleRoute tab="queue" nextPath="/admin/cms/publishing" />;
}
