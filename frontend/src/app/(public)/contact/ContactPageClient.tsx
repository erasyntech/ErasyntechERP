"use client";
import React from "react";
import Link from "next/link";
import { Mail, Send, CheckCircle2 } from "lucide-react";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/Card";
import { PublicCmsSection } from "@/components/cms/PublicCmsContent";

const OFFICIAL_EMAIL = "info.erasyntech@gmail.com";

const COPY = {
  "en-US": {
    badge: "Contact Erasyntech",
    title: "Contact Sales or request an implementation consultation",
    subtitle:
      "Tell us about your organization and the modules you are interested in. Submit an enquiry below or reach our team directly by email.",
    formTitle: "Send an Enquiry",
    nameLabel: "Full Name",
    namePlaceholder: "Your full name",
    emailLabelField: "Email Address",
    emailPlaceholder: "you@company.com",
    companyLabel: "Company / Organization (optional)",
    companyPlaceholder: "Organization name",
    subjectLabel: "Subject",
    subjectPlaceholder: "Sales inquiry, pricing, implementation...",
    messageLabel: "Message",
    messagePlaceholder: "Share a brief overview of your requirements...",
    submitCta: "Submit Enquiry",
    submitting: "Submitting...",
    successMessage: "Thank you. Your enquiry has been received and our team will respond soon.",
    errorRequired: "Please fill in all required fields.",
    errorEmail: "Please enter a valid email address.",
    errorGeneric: "Unable to submit your enquiry right now. Please try again or email us directly.",
    emailCardTitle: "Email Our Team",
    emailCardDescription:
      "For demos, onboarding questions, module inquiries, or implementation discussions, send us an email directly.",
    emailLabel: "Official email",
    emailCta: "Email Us",
  },
  "bn-BD": {
    badge: "যোগাযোগ করুন",
    title: "বিক্রয় ও বাস্তবায়ন পরামর্শের জন্য যোগাযোগ করুন",
    subtitle:
      "আপনার প্রতিষ্ঠান এবং পছন্দের মডিউল সম্পর্কে আমাদের জানান। নিচের ফর্মটি পূরণ করুন অথবা সরাসরি ইমেইলে যোগাযোগ করুন।",
    formTitle: "বার্তা পাঠান",
    nameLabel: "পূর্ণ নাম",
    namePlaceholder: "আপনার পূর্ণ নাম",
    emailLabelField: "ইমেইল ঠিকানা",
    emailPlaceholder: "you@company.com",
    companyLabel: "প্রতিষ্ঠান (ঐচ্ছিক)",
    companyPlaceholder: "প্রতিষ্ঠানের নাম",
    subjectLabel: "বিষয়",
    subjectPlaceholder: "বিক্রয় অনুসন্ধান, মূল্য, বাস্তবায়ন...",
    messageLabel: "বার্তা",
    messagePlaceholder: "আপনার প্রয়োজন সংক্ষেপে লিখুন...",
    submitCta: "পাঠান",
    submitting: "পাঠানো হচ্ছে...",
    successMessage: "ধন্যবাদ। আপনার বার্তা গ্রহণ করা হয়েছে; আমাদের দল শীঘ্রই যোগাযোগ করবে।",
    errorRequired: "অনুগ্রহ করে সকল আবশ্যক ঘর পূরণ করুন।",
    errorEmail: "অনুগ্রহ করে একটি সঠিক ইমেইল ঠিকানা দিন।",
    errorGeneric: "এই মুহূর্তে বার্তা পাঠানো সম্ভব হয়না। অনুগ্রহ করে আবার চেষ্টা করুন বা সরাসরি ইমেইল করুন।",
    emailCardTitle: "আমাদের দলকে ইমেইল করুন",
    emailCardDescription:
      "বিক্রয় অনুসন্ধার, অনব'Orléans প্রশ্ন, মডিউল সংক্রান্ত তথ্য বা বাস্তবায়ন আলোচনার জন্য সরাসরি আমাদের ইমেইল পাঠান।",
    emailLabel: "অফিসিয়াল ইমেইল",
    emailCta: "ইমেইল করুন",
  },
} as const;

export function ContactPageFallback({ locale = "en-US" }: { locale?: string }) {
  const c = COPY[(locale as keyof typeof COPY) || "en-US"];

  // Contact form state (client-side only; hydrates after static render).
  const [name, setName] = React.useState("");
  const [email, setEmail] = React.useState("");
  const [company, setCompany] = React.useState("");
  const [subject, setSubject] = React.useState("");
  const [message, setMessage] = React.useState("");
  const [website, setWebsite] = React.useState(""); // honeypot field
  const [submitting, setSubmitting] = React.useState(false);
  const [submitted, setSubmitted] = React.useState(false);
  const [error, setError] = React.useState<string | null>(null);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setSubmitted(false);

    if (!name.trim() || !email.trim() || !subject.trim() || !message.trim()) {
      setError(c.errorRequired);
      return;
    }
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email.trim())) {
      setError(c.errorEmail);
      return;
    }

    setSubmitting(true);
    try {
      const res = await fetch("/api/v1/public/contact", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          name: name.trim(),
          email: email.trim(),
          company: company.trim() || null,
          subject: subject.trim(),
          message: message.trim(),
          website,
        }),
      });
      if (!res.ok) {
        setError(c.errorGeneric);
        return;
      }
      setSubmitted(true);
      setName("");
      setEmail("");
      setCompany("");
      setSubject("");
      setMessage("");
      setWebsite("");
    } catch {
      setError(c.errorGeneric);
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="mx-auto max-w-3xl space-y-8 px-4 py-10 sm:px-6 lg:px-8">
      {/* Hero CMS section (overridable via CMS); fallback to hardcoded hero. */}
      <PublicCmsSection
        slug="contact"
        sectionKey="hero"
        fallback={<div className="space-y-3">
          <Badge tone="info">{c.badge}</Badge>
          <h1 className="text-3xl font-bold tracking-tight text-slate-900 dark:text-white">
            {c.title}
          </h1>
          <p className="text-sm text-slate-600 dark:text-slate-400">
            {c.subtitle}
          </p>
        </div>} />

      {/* Contact Form */}
      <Card className="mt-8">
        <CardHeader>
          <CardTitle>{c.formTitle}</CardTitle>
        </CardHeader>
        <CardContent>
          {submitted && (
            <div
              role="status"
              className="mb-4 flex items-center gap-2 rounded-lg border border-emerald-200 bg-emerald-50 p-3 text-sm text-emerald-800 dark.border-emerald-800 dark:bg-emerald-950/40 dark:text-emerald-300"
            >
              <CheckCircle2 className="h-4 w-4 shrink-0" aria-hidden="true" />
              <span>{c.successMessage}</span>
            </div>
          )}
          {error && (
            <div
              role="alert"
              className="mb-4 rounded-lg border border-red-200 bg-red-50 p-3 text-sm text-red-700 dark.border-red-800 dark:bg-red-950/40 dark:text-red-300"
            >
              {error}
            </div>
          )}
          <form onSubmit={handleSubmit} className="space-y-4" noValidate>
            {/* Hidden honeypot for automated spam bots */}
            <div className="hidden" aria-hidden="true">
              <label htmlFor="contact-website">Website</label>
              <input
                id="contact-website"
                name="website"
                type="text"
                tabIndex={-1}
                autoComplete="off"
                value={website}
                onChange={(e) => setWebsite(e.target.value)}
              />
            </div>

            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
              <div className="space-y-1.5">
                <label htmlFor="contact-name" className="block text-sm font-medium text-slate-700 dark:text-slate-300">
                  {c.nameLabel} *
                </label>
                <input
                  id="contact-name"
                  type="text"
                  required
                  maxLength={120}
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                  placeholder={c.namePlaceholder}
                  className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-900"
                />
              </div>
              <div className="space-y-1.5">
                <label htmlFor="contact-email" className="block text-sm font-medium text-slate-700 dark:text-slate-300">
                  {c.emailLabelField} *
                </label>
                <input
                  id="contact-email"
                  type="email"
                  required
                  maxLength={254}
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder={c.emailPlaceholder}
                  className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-900"
                />
              </div>
            </div>

            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
              <div className="space-y-1.5">
                <label htmlFor="contact-company" className="block text-sm font-medium text-slate-700 dark:text-slate-300">
                  {c.companyLabel}
                </label>
                <input
                  id="contact-company"
                  type="text"
                  maxLength={160}
                  value={company}
                  onChange={(e) => setCompany(e.target.value)}
                  placeholder={c.companyPlaceholder}
                  className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-900"
                />
              </div>
              <div className="space-y-1.5">
                <label htmlFor="contact-subject" className="block text-sm font-medium text-slate-700 dark:text-slate-300">
                  {c.subjectLabel} *
                </label>
                <input
                  id="contact-subject"
                  type="text"
                  required
                  maxLength={200}
                  value={subject}
                  onChange={(e) => setSubject(e.target.value)}
                  placeholder={c.subjectPlaceholder}
                  className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-900"
                />
              </div>
            </div>

            <div className="space-y-1.5">
              <label htmlFor="contact-message" className="block text-sm font-medium text-slate-700 dark:text-slate-300">
                {c.messageLabel} *
              </label>
              <textarea
                id="contact-message"
                rows={4}
                required
                maxLength={4000}
                value={message}
                onChange={(e) => setMessage(e.target.value)}
                placeholder={c.messagePlaceholder}
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-900"
              />
            </div>

            <Button type="submit" disabled={submitting} className="w-full sm:w-auto">
              <Send className="mr-2 h-4 w-4" aria-hidden="true" />
              {submitting ? c.submitting : c.submitCta}
            </Button>
          </form>
        </CardContent>
      </Card>

      {/* Email Card */}
      <Card className="mt-8">
        <CardHeader>
          <div className="flex items-center gap-2">
            <Mail className="h-5 w-5 text-teal-600" aria-hidden="true" />
            <CardTitle>{c.emailCardTitle}</CardTitle>
          </div>
        </CardHeader>
        <CardContent className="space-y-5">
          <p className="text-sm text-slate-600 dark:text-slate-400">
            {c.emailCardDescription}
          </p>

          <div className="flex flex-col gap-4 rounded-lg border border-slate-200 bg-slate-50 p-4 sm:flex-row sm:items-center sm:justify-between dark.border-slate-800 dark:bg-slate-900/50">
            <div className="min-w-0 space-y-1">
              <p className="text-xs font-medium uppercase tracking-wide text-slate-500 dark:text-slate-400">
                {c.emailLabel}
              </p>
              <a
                href={`mailto:${OFFICIAL_EMAIL}`}
                className="block break-all text-base font-semibold text-teal-700 hover:underline dark:text-teal-400"
              >
                {OFFICIAL_EMAIL}
              </a>
            </div>
            <a href={`mailto:${OFFICIAL_EMAIL}`} className="shrink-0">
              <Button className="w-full sm:w-auto">
                <Mail className="mr-2 h-4 w-4" aria-hidden="true" />
                {c.emailCta}
              </Button>
            </a>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
