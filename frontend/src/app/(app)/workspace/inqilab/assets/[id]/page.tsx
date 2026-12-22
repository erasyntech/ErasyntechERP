"use client";

import React from "react";
import { useParams } from "next/navigation";
import { InqilabAssetDetailClient } from "@/components/inqilab/InqilabAssetDetailClient";

export default function InqilabAssetDetailPage() {
  const params = useParams<{ id: string }>();
  const assetId = Number(params.id);
  return <InqilabAssetDetailClient assetId={assetId} />;
}
