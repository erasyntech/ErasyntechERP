"use client";
import { PublicCmsContent, PublicCmsSection } from "@/components/cms/PublicCmsContent";

import React from "react";
import Link from "next/link";
import { Building2, Globe2, Layers, ShieldCheck } from "lucide-react";
import { useLocale } from "@/components/i18n/LocaleProvider";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/Card";

const COPY = {
  "en-US": {
    badge: "About Erasyntech ERP",
    title: "Modular enterprise software built for growing organizations",
    subtitle:
      "Erasyntech ERP helps businesses, educational institutions, manufacturers, and service organizations run finance, inventory, assets, and operations from one unified cloud platform.",
    pillars: [
      {
        icon: Layers,
        title: "Modular by Design",
        body: "Start with the core modules your organization needs today and enable additional capabilities as your operations expand.",
      },
      {
        icon: Building2,
        title: "Multi-Industry Ready",
        body: "Tailored packages for manufacturing, retail, education, healthcare, non-profits, and professional services.",
      },
      {
        icon: Globe2,
        title: "Bilingual & Regional",
        body: "Built-in English and Bangla support with multi-currency and configurable regional compliance workflows.",
      },
      {
        icon: ShieldCheck,
        title: "Isolated Tenant Workspaces",
        body: "Every organization operates in its own isolated workspace with role-based access control and auditability.",
      },
    ],
    ctaPrimary: "Explore Products",
    ctaSecondary: "Start Onboarding",
  },
  "bn-BD": {
    badge: "ইরাসিনটেক ইআরপি সম্পর্কে",
    title: "ক্রমবর্ধমান প্রতিষ্ঠানের জন্য মডিউলার এন্টারপ্রাইজ সফটওয়্যার",
    subtitle:
      "ইরাসিনটেক ইআরপি ব্যবসা, শিক্ষা প্রতিষ্ঠান, উৎপাদনকারী এবং সেবা প্রদানকারী সংস্থাগুলোকে একটি একক ক্লাউড প্ল্যাটফর্ম থেকে অর্থ, ইনভেন্টরি, সম্পদ এবং কার্যক্রম পরিচালনায় সহায়তা করে।",
    pillars: [
      {
        icon: Layers,
        title: "মডিউলার আর্কিটেকচার",
        body: "আজ আপনার প্রতিষ্ঠানের প্রয়োজনীয় মূল মডিউল দিয়ে শুরু করুন এবং কার্যক্রম বাড়ার সাথে সাথে নতুন সুবিধা যুক্ত করুন।",
      },
      {
        icon: Building2,
        title: "বহু-শিল্প উপযোগী",
        body: "উৎপাদন, খুচরা ব্যবসা, শিক্ষা, স্বাস্থ্যসেবা, এনজিও এবং পেশাদার সেবার জন্য উপযোগী প্যাকেজ।",
      },
      {
        icon: Globe2,
        title: "দ্বিভাষিক ও আঞ্চলিক",
        body: "ইংরেজি ও বাংলা ভাষার পূর্ণ সমর্থন এবং বহু-মুদ্রা ও আঞ্চলিক কমপ্লায়েন্স সুবিধা।",
      },
      {
        icon: ShieldCheck,
        title: "পৃথক টেন্যান্ট ওয়ার্কস্পেস",
        body: "প্রতিটি প্রতিষ্ঠান ভূমিকা-ভিত্তিক অ্যাক্সেস কন্ট্রোল ও অডিট সুবিধাসহ নিজস্ব নিরাপদ ওয়ার্কস্পেসে কাজ করে।",
      },
    ],
    ctaPrimary: "পণ্যসমূহ দেখুন",
    ctaSecondary: "অনবোর্ডিং শুরু করুন",
  },
} as const;

export function AboutPageFallback() {
  const { locale } = useLocale();
  const c = COPY[locale];

  return (
    <div className="mx-auto max-w-7xl space-y-10 px-4 py-10 sm:px-6 lg:px-8">
      <PublicCmsSection
        slug="about"
        sectionKey="hero"
        fallback={
          <div className="max-w-3xl space-y-4">
            <Badge tone="info">{c.badge}</Badge>
            <h1 className="text-3xl font-bold tracking-tight text-slate-900 sm:text-4xl dark:text-white">
              {c.title}
            </h1>
            <p className="text-base text-slate-600 dark:text-slate-400">{c.subtitle}</p>
            <div className="flex flex-wrap gap-3 pt-2">
              <Link href="/products">
                <Button>{c.ctaPrimary}</Button>
              </Link>
              <Link href="/onboarding">
                <Button variant="outline">{c.ctaSecondary}</Button>
              </Link>
            </div>
          </div>
        }
      />

      <PublicCmsSection
        slug="about"
        sectionKey="pillars"
        fallback={
          <div className="grid gap-6 sm:grid-cols-2">
            {c.pillars.map((pillar) => {
              const Icon = pillar.icon;
              return (
                <Card key={pillar.title}>
                  <CardHeader>
                    <div className="mb-2 flex h-10 w-10 items-center justify-center rounded-lg bg-[#EEF2FF] text-[#001A99] dark:bg-[#080D24] dark:text-[#00D4FF]">
                      <Icon className="h-5 w-5" aria-hidden="true" />
                    </div>
                    <CardTitle>{pillar.title}</CardTitle>
                  </CardHeader>
                  <CardContent>
                    <p className="text-sm text-slate-600 dark:text-slate-400">
                      {pillar.body}
                    </p>
                  </CardContent>
                </Card>
              );
            })}
          </div>
        }
      />
    </div>
  );
}

