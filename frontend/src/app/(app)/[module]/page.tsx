import React from "react";
import { notFound } from "next/navigation";
import { ModuleFoundationView } from "@/components/erp/ModuleFoundationView";
import { ERP_NAVIGATION_ITEMS } from "@/lib/navigation";
import type { NavGroupId } from "@/types/erp";

const MODULE_SLUGS = ERP_NAVIGATION_ITEMS.filter(
  (item) => item.id !== "dashboard" && item.id !== "settings"
).map((item) => item.id);

export function generateStaticParams() {
  return MODULE_SLUGS.map((module) => ({ module }));
}

export default async function ErpModulePage({
  params,
}: {
  params: Promise<{ module: string }>;
}) {
  const { module } = await params;
  if (!MODULE_SLUGS.includes(module as NavGroupId)) {
    notFound();
  }

  return <ModuleFoundationView moduleId={module as NavGroupId} />;
}
