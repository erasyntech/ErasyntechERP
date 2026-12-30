import type { MetadataRoute } from "next";

export const dynamic = "force-static";

const BASE_URL = (
  process.env.NEXT_PUBLIC_SITE_URL || "https://erasyntech.com"
).replace(/\/+$/, "");

const PUBLIC_ROUTES = [
  "",
  "/about",
  "/products",
  "/marketplace",
  "/pricing",
  "/contact",
  "/onboarding",
  "/privacy",
  "/terms",
] as const;

export default function sitemap(): MetadataRoute.Sitemap {
  return PUBLIC_ROUTES.map((route) => ({
    url: `${BASE_URL}${route || "/"}`,
    changeFrequency: route === "" ? "weekly" : "monthly",
    priority: route === "" ? 1.0 : route === "/contact" || route === "/pricing" ? 0.8 : 0.7,
  }));
}
