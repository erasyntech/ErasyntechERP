import type { NextConfig } from "next";

const BFF_ORIGIN = process.env.BFF_INTERNAL_URL || "http://127.0.0.1:8000";
const isStaticExport = process.env.NEXT_STATIC_EXPORT === "true";

const nextConfig: NextConfig = {
  allowedDevOrigins: ["127.0.0.1"],
  reactStrictMode: true,
  poweredByHeader: false,
  ...(isStaticExport
    ? {
        output: "export" as const,
        images: { unoptimized: true },
      }
    : {
        async rewrites() {
          return [
            {
              source: "/api/v1/:path*",
              destination: `${BFF_ORIGIN}/api/v1/:path*`,
            },
          ];
        },
      }),
};

export default nextConfig;
