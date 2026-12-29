import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "Terms of Service (Draft) — Erasyntech ERP",
  description:
    "Draft terms of service outline for the Erasyntech ERP public website preview. Pending final legal and owner review prior to commercial launch.",
  openGraph: {
    title: "Terms of Service (Draft) — Erasyntech ERP",
    description:
      "Draft terms of service outline for the Erasyntech ERP public website preview. Pending final legal and owner review prior to commercial launch.",
    type: "website",
    siteName: "Erasyntech ERP",
  },
  twitter: {
    card: "summary_large_image",
    title: "Terms of Service (Draft) — Erasyntech ERP",
    description:
      "Draft terms of service outline for the Erasyntech ERP public website preview. Pending final legal and owner review prior to commercial launch.",
  },
};

export default function TermsLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return children;
}
