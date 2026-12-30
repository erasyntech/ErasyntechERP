import type { MetadataRoute } from "next";

export const dynamic = "force-static";

const BASE_URL = (
  process.env.NEXT_PUBLIC_SITE_URL || "https://erasyntech.com"
).replace(/\/+$/, "");

export default function robots(): MetadataRoute.Robots {
  return {
    rules: [
      {
        userAgent: "*",
        allow: "/",
        disallow: ["/admin", "/api/", "/erp", "/portal", "/workspace/", "/preview"],
      },
    ],
    sitemap: `${BASE_URL}/sitemap.xml`,
  };
}
