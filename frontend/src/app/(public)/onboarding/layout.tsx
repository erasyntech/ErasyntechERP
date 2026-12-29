import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "Onboarding — Set Up Your Erasyntech ERP Workspace",
  description:
    "Start self-service onboarding to select your industry package, preview ERP modules, and prepare an isolated Erasyntech tenant workspace.",
  openGraph: {
    title: "Onboarding — Set Up Your Erasyntech ERP Workspace",
    description:
      "Start self-service onboarding to select your industry package, preview ERP modules, and prepare an isolated Erasyntech tenant workspace.",
    type: "website",
    siteName: "Erasyntech ERP",
  },
  twitter: {
    card: "summary_large_image",
    title: "Onboarding — Set Up Your Erasyntech ERP Workspace",
    description:
      "Start self-service onboarding to select your industry package, preview ERP modules, and prepare an isolated Erasyntech tenant workspace.",
  },
};

export default function OnboardingLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return children;
}
