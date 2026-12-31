import React from "react";
import { CmsModuleRoute } from "@/components/cms/CmsModuleRoute";

export const dynamic = "force-dynamic";

export default function CmsFaqAnnouncementsPage() {
  return <CmsModuleRoute tab="faq" nextPath="/admin/cms/faq-announcements" />;
}
