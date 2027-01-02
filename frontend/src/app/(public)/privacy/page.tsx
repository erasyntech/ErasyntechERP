"use client";
import { PublicCmsContent, PublicCmsSection } from "@/components/cms/PublicCmsContent";

import React from "react";
import { Shield } from "lucide-react";
import { useLocale } from "@/components/i18n/LocaleProvider";
import { Badge } from "@/components/ui/Badge";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/Card";

const COPY = {
  "en-US": {
    badge: "Draft — Pending Owner / Legal Review",
    title: "Privacy Policy",
    subtitle:
      "This page summarizes how the Erasyntech ERP public preview website currently handles browser preferences and contact inquiries. Formal legal registration details, retention periods, and regulatory terms require owner and legal confirmation before commercial launch.",
    sections: [
      {
        heading: "1. Information Collected",
        body: "The public preview website does not include an active contact form or public account registration backend. If you choose to email us directly at info.erasyntech@gmail.com, we receive the information you include in your message.",
      },
      {
        heading: "2. How Information Is Used",
        body: "Direct email inquiries are used solely to respond to preview requests, onboarding questions, and implementation discussions.",
      },
      {
        heading: "3. Cookies and Local Storage",
        body: "The website stores your selected language preference (erasyntech_locale) and theme preference locally in your browser. No advertising or third-party tracking cookies are configured in this preview.",
      },
      {
        heading: "4. Authentication and Account Information",
        body: "Organization workspaces use separate authentication when enabled. Public preview routes do not require sign-in or store passwords in browser storage.",
      },
      {
        heading: "5. Third-Party Service Providers",
        body: "This public preview is hosted as a static site on Cloudflare Pages. Final lists of subprocessors and backend hosting providers must be confirmed by the owner before commercial launch.",
      },
      {
        heading: "6. Data Retention and Security",
        body: "Specific retention schedules and contractual security commitments are pending final owner and legal approval prior to production launch.",
      },
      {
        heading: "7. Your Rights and Contact",
        body: "For privacy questions or requests regarding email correspondence you have sent us, contact info.erasyntech@gmail.com.",
      },
    ],
  },
  "bn-BD": {
    badge: "খসড়া — মালিক/আইনি পর্যালোচনাধীন",
    title: "গোপনীয়তা নীতি",
    subtitle:
      "এই পৃষ্ঠায় ইরাসিনটেক ইআরপি পাবলিক প্রিভিউ ওয়েবসাইটে ব্রাউজার পছন্দসমূহ এবং ইমেইল যোগাযোগ কীভাবে পরিচালিত হয় তার সংক্ষিপ্ত বিবরণ দেওয়া হয়েছে। বাণিজ্যিক লঞ্চের আগে নিবন্ধন তথ্য, সংরক্ষণ মেয়াদ ও আইনি শর্তাবলি মালিক এবং আইনি পরামর্শকের অনুমোদন সাপেক্ষ।",
    sections: [
      {
        heading: "১. সংগৃহীত তথ্য",
        body: "পাবলিক প্রিভিউ ওয়েবসাইটে কোনো সক্রিয় কন্টাক্ট ফর্ম বা পাবলিক অ্যাকাউন্ট নিবন্ধন ব্যাকএন্ড নেই। আপনি সরাসরি info.erasyntech@gmail.com ঠিকানায় ইমেইল পাঠালে আপনার বার্তায় প্রদত্ত তথ্য আমরা গ্রহণ করি।",
      },
      {
        heading: "২. তথ্যের ব্যবহার",
        body: "সরাসরি পাঠানো ইমেইল অনুসন্ধান কেবল ডেমো অনুরোধ, অনবোর্ডিং প্রশ্ন এবং বাস্তবায়ন আলোচনার উত্তর দেওয়ার জন্য ব্যবহৃত হয়।",
      },
      {
        heading: "৩. কুকিজ ও লোকাল স্টোরেজ",
        body: "ওয়েবসাইটটি আপনার নির্বাচিত ভাষা (erasyntech_locale) এবং থিম পছন্দ ব্রাউজারের লোকাল স্টোরেজে সংরক্ষণ করে। এই প্রিভিউতে কোনো বিজ্ঞাপন বা তৃতীয় পক্ষের ট্র্যাকিং কুকি ব্যবহৃত হয়নি।",
      },
      {
        heading: "৪. প্রমাণীকরণ ও অ্যাকাউন্ট তথ্য",
        body: "সক্রিয় হলে প্রতিষ্ঠানের ওয়ার্কস্পেসগুলো পৃথক প্রমাণীকরণ ব্যবহার করে। পাবলিক প্রিভিউ পেজগুলোতে সাইন-ইন প্রয়োজন নেই এবং ব্রাউজারে পাসওয়ার্ড সংরক্ষণ করা হয় না।",
      },
      {
        heading: "৫. তৃতীয় পক্ষের সেবা প্রদানকারী",
        body: "এই পাবলিক প্রিভিউ Cloudflare Pages-এ স্ট্যাটিক সাইট হিসেবে হোস্ট করা হয়েছে। চূড়ান্ত সাবপ্রসেসর ও ব্যাকএন্ড হোস্টিং তালিকা বাণিজ্যিক লঞ্চের আগে নিশ্চিত করা হবে।",
      },
      {
        heading: "৬. তথ্য সংরক্ষণ ও নিরাপত্তা",
        body: "নির্দিষ্ট তথ্য সংরক্ষণের মেয়াদ এবং চুক্তিভিত্তিক নিরাপত্তা প্রতিশ্রুতি বাণিজ্যিক লঞ্চের আগে মালিক ও আইনি অনুমোদনের অপেক্ষায় রয়েছে।",
      },
      {
        heading: "৭. আপনার অধিকার ও যোগাযোগ",
        body: "গোপনীয়তা সংক্রান্ত যেকোনো প্রশ্ন বা ইমেইল যোগাযোগ সম্পর্কিত অনুরোধের জন্য info.erasyntech@gmail.com ঠিকানায় যোগাযোগ করুন।",
      },
    ],
  },
} as const;

function PrivacyPageFallback() {
  const { locale } = useLocale();
  const c = COPY[locale];

  return (
    <div className="mx-auto max-w-4xl space-y-8 px-4 py-10 sm:px-6 lg:px-8">
      <PublicCmsSection
        slug="privacy"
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
        slug="privacy"
        sectionKey="sections"
        fallback={
          <div className="space-y-4">
            {c.sections.map((section) => (
              <Card key={section.heading}>
                <CardHeader>
                  <div className="flex items-center gap-2">
                    <Shield className="h-4 w-4 text-teal-600" aria-hidden="true" />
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

export default function PrivacyPage() {
  return <PublicCmsContent slug="privacy" preferSectionedLayout fallback={<PrivacyPageFallback />} />;
}
