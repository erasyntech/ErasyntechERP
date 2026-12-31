import React from "react";
import { CmsModuleRoute } from "@/components/cms/CmsModuleRoute";

export const dynamic = "force-dynamic";

export default function CmsProductsServicesPage() {
  return <CmsModuleRoute tab="products" nextPath="/admin/cms/products-services" />;
}
