import React from "react";
import { CmsModuleRoute } from "@/components/cms/CmsModuleRoute";

export const dynamic = "force-dynamic";

export default function CmsAuditPage() {
  return <CmsModuleRoute tab="audit" nextPath="/admin/cms/audit" />;
}
