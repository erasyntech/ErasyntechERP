import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "Contact Erasyntech — Sales & Implementation Inquiries",
  description:
    "Contact the Erasyntech team directly at info.erasyntech@gmail.com for ERP sales inquiries, onboarding questions, and implementation consultations.",
  openGraph: {
    title: "Contact Erasyntech — Sales & Implementation Inquiries",
    description:
      "Contact the Erasyntech team directly at info.erasyntech@gmail.com for ERP sales inquiries, onboarding questions, and implementation consultations.",
    type: "website",
    siteName: "Erasyntech ERP",
  },
  twitter: {
    card: "summary_large_image",
    title: "Contact Erasyntech — Sales & Implementation Inquiries",
    description:
      "Contact the Erasyntech team directly at info.erasyntech@gmail.com for ERP sales inquiries, onboarding questions, and implementation consultations.",
  },
};

export default function ContactLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return children;
}
