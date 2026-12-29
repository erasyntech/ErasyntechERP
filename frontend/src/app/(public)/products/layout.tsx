import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "Products — Erasyntech ERP Platform & Workspaces",
  description:
    "Explore the Erasyntech ERP modular cloud platform, industry-ready packages, and authenticated organization workspaces including Inqilab Inventory.",
  openGraph: {
    title: "Products — Erasyntech ERP Platform & Workspaces",
    description:
      "Explore the Erasyntech ERP modular cloud platform, industry-ready packages, and authenticated organization workspaces including Inqilab Inventory.",
    type: "website",
    siteName: "Erasyntech ERP",
  },
  twitter: {
    card: "summary_large_image",
    title: "Products — Erasyntech ERP Platform & Workspaces",
    description:
      "Explore the Erasyntech ERP modular cloud platform, industry-ready packages, and authenticated organization workspaces including Inqilab Inventory.",
  },
};

export default function ProductsLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return children;
}
