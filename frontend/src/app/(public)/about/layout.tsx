import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "About Erasyntech ERP — Modular Multi-Tenant Cloud ERP",
  description:
    "Learn how Erasyntech ERP delivers isolated, bilingual, database-per-customer enterprise software for growing organizations across multiple industries.",
  openGraph: {
    title: "About Erasyntech ERP — Modular Multi-Tenant Cloud ERP",
    description:
      "Learn how Erasyntech ERP delivers isolated, bilingual, database-per-customer enterprise software for growing organizations across multiple industries.",
    type: "website",
    siteName: "Erasyntech ERP",
  },
  twitter: {
    card: "summary_large_image",
    title: "About Erasyntech ERP — Modular Multi-Tenant Cloud ERP",
    description:
      "Learn how Erasyntech ERP delivers isolated, bilingual, database-per-customer enterprise software for growing organizations across multiple industries.",
  },
};

export default function AboutLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return children;
}
