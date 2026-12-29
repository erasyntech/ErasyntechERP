import type { Metadata } from "next";
import { AuthProvider } from "@/components/auth/AuthContext";
import { LocaleProvider } from "@/components/i18n/LocaleProvider";
import { ThemeProvider } from "@/components/theme/ThemeProvider";
import "./globals.css";

export const metadata: Metadata = {
  title: "Erasyntech ERP — Modular Enterprise Cloud ERP",
  description:
    "Erasyntech ERP delivers an isolated, database-per-customer SaaS platform for companies, institutions, and multi-branch enterprises.",
  openGraph: {
    title: "Erasyntech ERP — Modular Enterprise Cloud ERP",
    description:
      "Erasyntech ERP delivers an isolated, database-per-customer SaaS platform for companies, institutions, and multi-branch enterprises.",
    type: "website",
    siteName: "Erasyntech ERP",
  },
  twitter: {
    card: "summary_large_image",
    title: "Erasyntech ERP — Modular Enterprise Cloud ERP",
    description:
      "Erasyntech ERP delivers an isolated, database-per-customer SaaS platform for companies, institutions, and multi-branch enterprises.",
  },
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en-US" suppressHydrationWarning>
      <body className="min-h-screen antialiased" suppressHydrationWarning>
        <ThemeProvider>
          <LocaleProvider>
            <AuthProvider>{children}</AuthProvider>
          </LocaleProvider>
        </ThemeProvider>
      </body>
    </html>
  );
}
