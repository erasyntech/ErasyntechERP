"use client";
import { PublicCmsContent, PublicCmsSection } from "@/components/cms/PublicCmsContent";

import React from "react";
import { FileText } from "lucide-react";
import { useLocale } from "@/components/i18n/LocaleProvider";
import { Badge } from "@/components/ui/Badge";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/Card";

const COPY = {
  "en-US": {
    badge: "Draft — Pending Owner / Legal Review",
    title: "Terms of Service",
    subtitle:
      "This draft outlines general terms for viewing the Erasyntech ERP public preview website. Final commercial terms, warranties, and governing jurisdiction require owner and legal approval prior to production launch.",
    sections: [
      {
        heading: "1. Service Description",
        body: "This website provides an informational preview of the Erasyntech ERP modular cloud platform. Marketplace entries and pricing shown in this preview are illustrative.",
      },
      {
        heading: "2. Account Responsibilities",
        body: "Public browsing does not require an account. Authorized organization workspaces are governed by separate customer agreements when provisioned.",
      },
      {
        heading: "3. Acceptable Use",
        body: "Visitors agree not to disrupt, probe, scrape aggressively, or attempt unauthorized access to any Erasyntech website or service.",
      },
      {
        heading: "4. Subscriptions and Billing",
        body: "No online payment or binding subscription commitment is created on this preview website. Final commercial pricing and billing terms must be confirmed in writing prior to onboarding.",
      },
      {
        heading: "5. Intellectual Property",
        body: "Erasyntech ERP branding, website copy, and interface designs are owned by Erasyntech unless otherwise noted.",
      },
      {
        heading: "6. Service Availability & Liability",
        body: "This preview is provided for informational purposes only. Formal SLA, availability guarantees, and liability limitations are pending owner and legal approval.",
      },
      {
        heading: "7. Contact",
        body: "For questions about these draft terms, contact info.erasyntech@gmail.com.",
      },
    ],
  },
  "bn-BD": {
    badge: "খসড়া — মালিক/আইনি পর্যালোচনাধীন",
    title: "সেবার শর্তাবলি",
    subtitle:
      "এই খসড়ায় ইরাসিনটেক ইআরপি পাবলিক প্রিভিউ ওয়েবসাইট ব্যবহারের সাধারণ শর্তাবলি তুলে ধরা হয়েছে। চূড়ান্ত বাণিজ্যিক শর্তাবলি, ওয়ারেন্টি ও প্রযোজ্য আইন মালিক ও আইনি অনুমোদন সাপেক্ষ।",
    sections: [
      {
        heading: "১. সেবার বিবরণ",
        body: "এই ওয়েবসাইটটি ইরাসিনটেক ইআরপি মডুলার ক্লাউড প্ল্যাটফর্মের একটি তথ্যমূলক প্রিভিউ প্রদান করে। প্রিভিউতে দেখানো মার্কেটপ্লেস ও মূল্যতালিকা দর্শনীয় (illustrative)।",
      },
      {
        heading: "২. অ্যাকাউন্টের দায়িত্ব",
        body: "পাবলিক ওয়েবসাইট দেখার জন্য কোনো অ্যাকাউন্টের প্রয়োজন নেই। অনুমোদিত প্রতিষ্ঠানের ওয়ার্কস্পেসসমূহ পৃথক চুক্তির অধীনে পরিচালিত হবে।",
      },
      {
        heading: "৩. গ্রহণযোগ্য ব্যবহার",
        body: "ভিজিটররা ওয়েবসাইট বা সেবার স্বাভাবিক কার্যক্রমে বিঘ্ন ঘটানো বা অননুমোদিত প্রবেশের চেষ্টা থেকে বিরত থাকবেন।",
      },
      {
        heading: "৪. সাবস্ক্রিপশন ও বিলিং",
        body: "এই প্রিভিউ ওয়েবসাইটের মাধ্যমে কোনো অনলাইন পেমেন্ট বা বাধ্যতামূলক সাবস্ক্রিপশন তৈরি হয় না। চূড়ান্ত মূল্য ও বিলিং শর্ত অনবোর্ডিংয়ের আগে লিখিতভাবে নিশ্চিত করা হবে।",
      },
      {
        heading: "৫. মেধাস্বত্ব",
        body: "অন্যথায় উল্লেখ না থাকলে ইরাসিনটেক ইআরপি ব্র্যান্ডিং, কনটেন্ট ও ইন্টারফেস ডিজাইনের স্বত্ব ইরাসিনটেকের।",
      },
      {
        heading: "৬. সেবার প্রাপ্যতা ও দায়বদ্ধতা",
        body: "এই প্রিভিউ কেবল তথ্যমূলক উদ্দেশ্যে প্রদত্ত। চূড়ান্ত SLA ও দায়বদ্ধতার সীমা মালিক এবং আইনি পর্যালোচনার অপেক্ষায় রয়েছে।",
      },
      {
        heading: "৭. যোগাযোগ",
        body: "এই খসড়া শর্তাবলি সম্পর্কে যেকোনো প্রশ্নের জন্য info.erasyntech@gmail.com ঠিকানায় যোগাযোগ করুন।",
      },
    ],
  },
} as const;

function TermsPageFallback() {
  const { locale } = useLocale();
  const c = COPY[locale];

  return (
    <div className="mx-auto max-w-4xl space-y-8 px-4 py-10 sm:px-6 lg:px-8">
      <PublicCmsSection
        slug="terms"
        sectionKey="hero"
        fallback={
          <div className="space-y-3">
            <Badge tone="warning">{c.badge}</Badge>
            <h1 className="text-3xl font-bold tracking-tight text-slate-900 dark:text-white">
              {c.title}
            </h1>
            <p className="text-sm leading-relaxed text-slate-600 dark:text-slate-400">
              {c.subtitle}
            </p>
          </div>
        }
      />

      <PublicCmsSection
        slug="terms"
        sectionKey="sections"
        fallback={
          <div className="space-y-4">
            {c.sections.map((section) => (
              <Card key={section.heading}>
                <CardHeader>
                  <div className="flex items-center gap-2">
                    <FileText className="h-4 w-4 text-teal-600" aria-hidden="true" />
                    <CardTitle className="text-base">{section.heading}</CardTitle>
                  </div>
                </CardHeader>
                <CardContent>
                  <p className="text-sm leading-relaxed text-slate-600 dark:text-slate-400">
                    {section.body}
                  </p>
                </CardContent>
              </Card>
            ))}
          </div>
        }
      />
    </div>
  );
}

export default function TermsPage() {
  return <PublicCmsContent slug="terms" preferSectionedLayout fallback={<TermsPageFallback />} />;
}
