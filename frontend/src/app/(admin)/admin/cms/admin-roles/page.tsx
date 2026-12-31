import React from "react";
import { CmsModuleRoute } from "@/components/cms/CmsModuleRoute";

export const dynamic = "force-dynamic";

export default function CmsAdminRolesPage() {
  return <CmsModuleRoute tab="roles" nextPath="/admin/cms/admin-roles" />;
}
