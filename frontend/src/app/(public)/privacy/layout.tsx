import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "Privacy Policy (Draft) — Erasyntech ERP",
  description:
    "Draft privacy policy outline for the Erasyntech ERP public website. Pending final legal and owner review prior to commercial launch.",
  openGraph: {
    title: "Privacy Policy (Draft) — Erasyntech ERP",
    description:
      "Draft privacy policy outline for the Erasyntech ERP public website. Pending final legal and owner review prior to commercial launch.",
    type: "website",
    siteName: "Erasyntech ERP",
  },
  twitter: {
    card: "summary_large_image",
    title: "Privacy Policy (Draft) — Erasyntech ERP",
    description:
      "Draft privacy policy outline for the Erasyntech ERP public website. Pending final legal and owner review prior to commercial launch.",
  },
};

export default function PrivacyLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return children;
}
