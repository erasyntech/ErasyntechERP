import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "Module Marketplace — Erasyntech ERP",
  description:
    "Browse preview ERP modules and industry capabilities designed for modular activation inside isolated Erasyntech tenant workspaces.",
  openGraph: {
    title: "Module Marketplace — Erasyntech ERP",
    description:
      "Browse preview ERP modules and industry capabilities designed for modular activation inside isolated Erasyntech tenant workspaces.",
    type: "website",
    siteName: "Erasyntech ERP",
  },
  twitter: {
    card: "summary_large_image",
    title: "Module Marketplace — Erasyntech ERP",
    description:
      "Browse preview ERP modules and industry capabilities designed for modular activation inside isolated Erasyntech tenant workspaces.",
  },
};

export default function MarketplaceLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return children;
}
