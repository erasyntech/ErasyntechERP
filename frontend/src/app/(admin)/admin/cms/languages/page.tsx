import React from "react";
import { CmsModuleRoute } from "@/components/cms/CmsModuleRoute";

export const dynamic = "force-dynamic";

export default function CmsLanguagesPage() {
  return <CmsModuleRoute tab="localization" nextPath="/admin/cms/languages" />;
}
