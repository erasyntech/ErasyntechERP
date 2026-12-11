import type { NextConfig } from "next";

const BFF_ORIGIN = process.env.BFF_INTERNAL_URL || "http://127.0.0.1:8000";

const nextConfig: NextConfig = {
  reactStrictMode: true,
  poweredByHeader: false,
  async rewrites() {
    return [
      {
        source: "/api/v1/:path*",
        destination: `${BFF_ORIGIN}/api/v1/:path*`,
      },
    ];
  },
};

export default nextConfig;
