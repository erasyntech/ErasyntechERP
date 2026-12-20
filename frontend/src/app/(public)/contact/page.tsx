"use client";

import React from "react";
import Link from "next/link";
import { MessageSquare } from "lucide-react";
import { useLocale } from "@/components/i18n/LocaleProvider";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/Card";

const COPY = {
  "en-US": {
    badge: "Contact Erasyntech",
    title: "Request a demo or implementation consultation",
    subtitle:
      "Tell us about your organization and the modules you are interested in. You can also start self-service onboarding anytime.",
    contactComingSoon:
      "Contact form coming soon. Message submission is not available in this preview.",
    contactComingSoonBN:
      "Contact form coming soon. Message submission is not available in this preview.",
  },
  "bn-BD": {
    badge: "যোগাযোগ করুন",
    title: "ডেমো বা বাস্তবায়ন পরামর্শের জন্য অনুরোধ করুন",
    subtitle:
      "আপনার প্রতিষ্ঠান এবং পছন্দের মডিউল সম্পর্কে জানান। আপনি যেকোনো সময় সেলফ-সার্ভিস অনবোর্ডিংও শুরু করতে পারেন।",
    contactComingSoon:
      "Contact form coming soon. Message submission is not available in this preview.",
    contactComingSoonBN:
      "যোগাযোগ ফর্ম শিগগিরই চালু হবে। এই প্রিভিউতে বার্তা পাঠানোর সুবিধা এখনো চালু নেই।",
  },
} as const;

export default function ContactPage() {
  const { locale } = useLocale();
  const c = COPY[locale];

  return (
    <div className="mx-auto max-w-3xl space-y-8 px-4 py-10 sm:px-6 lg:px-8">
      <div className="space-y-3">
        <Badge tone="info">{c.badge}</Badge>
        <h1 className="text-3xl font-bold tracking-tight text-slate-900 dark:text-white">
          {c.title}
        </h1>
        <p className="text-sm text-slate-600 dark:text-slate-400">
          {c.subtitle}
        </p>

      </div>

      <Card>
        <CardHeader>
          <div className="flex items-center gap-2">
            <MessageSquare className="h-5 w-5 text-teal-600" aria-hidden="true" />
            <CardTitle>{c.badge}</CardTitle>
          </div>
        </CardHeader>
        <CardContent>
          <p className="text-sm text-slate-600 dark:text-slate-400">
            {locale === "bn-BD" ? c.contactComingSoonBN : c.contactComingSoon}
          </p>
        </CardContent>
      </Card>
    </div>
  );
}
