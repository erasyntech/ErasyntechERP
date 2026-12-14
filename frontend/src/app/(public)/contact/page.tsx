"use client";

import React, { useState } from "react";
import Link from "next/link";
import { CheckCircle2, MessageSquare } from "lucide-react";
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
    nameLabel: "Full name",
    orgLabel: "Organization",
    messageLabel: "How can we help?",
    submit: "Submit Inquiry",
    submittedTitle: "Inquiry recorded",
    submittedBody:
      "Thank you for your interest in Erasyntech ERP. You can proceed directly to interactive onboarding or explore the marketplace.",
    onboardingCta: "Start Onboarding",
    marketplaceCta: "Browse Marketplace",
  },
  "bn-BD": {
    badge: "যোগাযোগ করুন",
    title: "ডেমো বা বাস্তবায়ন পরামর্শের জন্য অনুরোধ করুন",
    subtitle:
      "আপনার প্রতিষ্ঠান এবং পছন্দের মডিউল সম্পর্কে জানান। আপনি যেকোনো সময় সেলফ-সার্ভিস অনবোর্ডিংও শুরু করতে পারেন।",
    nameLabel: "পূর্ণ নাম",
    orgLabel: "প্রতিষ্ঠানের নাম",
    messageLabel: "আমরা কীভাবে সাহায্য করতে পারি?",
    submit: "বার্তা পাঠান",
    submittedTitle: "অনুরোধ গৃহীত হয়েছে",
    submittedBody:
      "ইরাসিনটেক ইআরপি-তে আগ্রহের জন্য ধন্যবাদ। আপনি সরাসরি অনবোর্ডিং শুরু করতে পারেন অথবা মার্কেটপ্লেস দেখতে পারেন।",
    onboardingCta: "অনবোর্ডিং শুরু করুন",
    marketplaceCta: "মার্কেটপ্লেস দেখুন",
  },
} as const;

export default function ContactPage() {
  const { locale } = useLocale();
  const c = COPY[locale];
  const [name, setName] = useState("");
  const [org, setOrg] = useState("");
  const [message, setMessage] = useState("");
  const [submitted, setSubmitted] = useState(false);

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!name.trim() || !message.trim()) return;
    setSubmitted(true);
  };

  return (
    <div className="mx-auto max-w-3xl space-y-8 px-4 py-10 sm:px-6 lg:px-8">
      <div className="space-y-3">
        <Badge tone="info">{c.badge}</Badge>
        <h1 className="text-3xl font-bold tracking-tight text-slate-900 dark:text-white">
          {c.title}
        </h1>
        <p className="text-sm text-slate-600 dark:text-slate-400">{c.subtitle}</p>
      </div>

      <Card>
        <CardHeader>
          <div className="flex items-center gap-2">
            <MessageSquare className="h-5 w-5 text-teal-600" aria-hidden="true" />
            <CardTitle>{c.badge}</CardTitle>
          </div>
        </CardHeader>
        <CardContent>
          {submitted ? (
            <div className="space-y-4 py-4">
              <div className="flex items-center gap-2 text-teal-700 dark:text-teal-400">
                <CheckCircle2 className="h-5 w-5" aria-hidden="true" />
                <span className="font-semibold">{c.submittedTitle}</span>
              </div>
              <p className="text-sm text-slate-600 dark:text-slate-400">
                {c.submittedBody}
              </p>
              <div className="flex flex-wrap gap-3">
                <Link href="/onboarding">
                  <Button>{c.onboardingCta}</Button>
                </Link>
                <Link href="/marketplace">
                  <Button variant="outline">{c.marketplaceCta}</Button>
                </Link>
              </div>
            </div>
          ) : (
            <form onSubmit={handleSubmit} className="space-y-4">
              <div>
                <label
                  htmlFor="contact-name"
                  className="mb-1 block text-sm font-medium text-slate-700 dark:text-slate-300"
                >
                  {c.nameLabel}
                </label>
                <input
                  id="contact-name"
                  type="text"
                  required
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                  className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm text-slate-900 focus:border-teal-600 focus:outline-none dark:border-slate-700 dark:bg-slate-900 dark:text-white"
                />
              </div>
              <div>
                <label
                  htmlFor="contact-org"
                  className="mb-1 block text-sm font-medium text-slate-700 dark:text-slate-300"
                >
                  {c.orgLabel}
                </label>
                <input
                  id="contact-org"
                  type="text"
                  value={org}
                  onChange={(e) => setOrg(e.target.value)}
                  className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm text-slate-900 focus:border-teal-600 focus:outline-none dark:border-slate-700 dark:bg-slate-900 dark:text-white"
                />
              </div>
              <div>
                <label
                  htmlFor="contact-message"
                  className="mb-1 block text-sm font-medium text-slate-700 dark:text-slate-300"
                >
                  {c.messageLabel}
                </label>
                <textarea
                  id="contact-message"
                  rows={4}
                  required
                  value={message}
                  onChange={(e) => setMessage(e.target.value)}
                  className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm text-slate-900 focus:border-teal-600 focus:outline-none dark:border-slate-700 dark:bg-slate-900 dark:text-white"
                />
              </div>
              <Button type="submit">{c.submit}</Button>
            </form>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
