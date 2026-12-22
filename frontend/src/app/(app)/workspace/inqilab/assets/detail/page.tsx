"use client";

import React, { Suspense } from "react";
import { useSearchParams } from "next/navigation";
import { InqilabAssetDetailClient } from "@/components/inqilab/InqilabAssetDetailClient";
import { LoadingState } from "@/components/ui/States";

function AssetDetailQueryWrapper() {
  const searchParams = useSearchParams();
  const rawId = searchParams.get("id");
  const assetId = rawId ? Number(rawId) : NaN;
  return <InqilabAssetDetailClient assetId={assetId} />;
}

export default function InqilabAssetDetailStaticPage() {
  return (
    <Suspense fallback={<LoadingState label="Loading asset details..." />}>
      <AssetDetailQueryWrapper />
    </Suspense>
  );
}
