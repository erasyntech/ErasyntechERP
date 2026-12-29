import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "Pricing — Erasyntech ERP Plans & Packages",
  description:
    "Review Erasyntech ERP SaaS plans and modular packaging options for businesses, institutions, and multi-branch organizations.",
  openGraph: {
    title: "Pricing — Erasyntech ERP Plans & Packages",
    description:
      "Review Erasyntech ERP SaaS plans and modular packaging options for businesses, institutions, and multi-branch organizations.",
    type: "website",
    siteName: "Erasyntech ERP",
  },
  twitter: {
    card: "summary_large_image",
    title: "Pricing — Erasyntech ERP Plans & Packages",
    description:
      "Review Erasyntech ERP SaaS plans and modular packaging options for businesses, institutions, and multi-branch organizations.",
  },
};

export default function PricingLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return children;
}
