import React from "react";
import { CmsModuleRoute } from "@/components/cms/CmsModuleRoute";

export const dynamic = "force-dynamic";

export default function CmsBlogNewsPage() {
  return <CmsModuleRoute tab="blog" nextPath="/admin/cms/blog-news" />;
}
