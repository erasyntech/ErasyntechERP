"use client";

import { PublicCmsContent, PublicCmsSection } from "@/components/cms/PublicCmsContent";

import React, { useMemo, useState } from "react";
import Link from "next/link";
import { ArrowLeft, ArrowRight, Check, CheckCircle2 } from "lucide-react";
import { useLocale } from "@/components/i18n/LocaleProvider";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/Card";
import { DemoBanner } from "@/components/ui/DemoBanner";
import { FormField, Input } from "@/components/ui/Input";
import { Select } from "@/components/ui/Select";
import { MARKETPLACE_MODULES, TARGET_INDUSTRIES } from "@/lib/demo-data";
import { cn } from "@/lib/utils";

const ONBOARDING_COPY = {
  "en-US": {
    badge: "Hybrid Onboarding Model",
    title: "Configure Your ERP Workspace",
    subtitle:
      "Select your industry to load a recommended package, customize your module selection, and preview workspace localization.",
  },
  "bn-BD": {
    badge: "হাইব্রিড অনবোর্ডিং মডেল",
    title: "আপনার ইআরপি ওয়ার্কস্পেস কনফিগার করুন",
    subtitle:
      "প্রস্তাবিত প্যাকেজ লোড করতে আপনার শিল্প নির্বাচন করুন, মডিউল কাস্টমাইজ করুন এবং ওয়ার্কস্পেস লোকালাইজেশন প্রিভিউ দেখুন।",
  },
} as const;

function OnboardingPageFallback() {
  const { locale: activeLocale } = useLocale();
  const c = ONBOARDING_COPY[activeLocale];
  const defaultIndustry = TARGET_INDUSTRIES[0]!;
  const [step, setStep] = useState<1 | 2 | 3>(1);
  const [industryId, setIndustryId] = useState(defaultIndustry.id);
  const selectedIndustry = useMemo(
    () => TARGET_INDUSTRIES.find((i) => i.id === industryId) ?? defaultIndustry,
    [industryId, defaultIndustry]
  );

  const [selectedModules, setSelectedModules] = useState<string[]>(() => [
    ...defaultIndustry.recommendedModules,
  ]);
  const [workspaceName, setWorkspaceName] = useState("Acme Operations");
  const [currency, setCurrency] = useState("BDT");
  const [locale, setLocale] = useState("en-US");
  const [timezone, setTimezone] = useState("Asia/Dhaka");
  const [completed, setCompleted] = useState(false);

  const handleSelectIndustry = (id: string) => {
    setIndustryId(id);
    const ind = TARGET_INDUSTRIES.find((i) => i.id === id);
    if (ind) {
      setSelectedModules([...ind.recommendedModules]);
    }
  };

  const toggleModule = (name: string) => {
    setSelectedModules((prev) =>
      prev.includes(name) ? prev.filter((m) => m !== name) : [...prev, name]
    );
  };

  return (
    <div className="mx-auto max-w-5xl space-y-6 px-4 py-10 sm:px-6 lg:px-8">
      <PublicCmsSection
        slug="onboarding"
        sectionKey="hero"
        fallback={
          <div className="space-y-2">
            <Badge tone="info">{c.badge}</Badge>
            <h1 className="text-3xl font-bold tracking-tight text-slate-900 dark:text-white">
              {c.title}
            </h1>
            <p className="text-sm text-slate-600 dark:text-slate-400">
              {c.subtitle}
            </p>
          </div>
        }
      />

      <DemoBanner
        title="Onboarding Simulation Notice"
        description="This wizard demonstrates the approved Hybrid Onboarding flow. Completing it does not provision a live PostgreSQL database or charge a payment method."
      />

      {/* Stepper */}
      <div className="grid grid-cols-3 gap-3">
        {[
          { num: 1, label: "1. Select Industry" },
          { num: 2, label: "2. Package & Modules" },
          { num: 3, label: "3. Workspace & Summary" },
        ].map((item) => (
          <button
            key={item.num}
            type="button"
            onClick={() => {
              setCompleted(false);
              setStep(item.num as 1 | 2 | 3);
            }}
            className={cn(
              "rounded-lg border px-3 py-2.5 text-left text-xs font-semibold transition-colors cursor-pointer",
              step === item.num
                ? "border-[#0033CC] bg-[#EEF2FF] text-[#001A99] dark:border-[#0033CC] dark:bg-[#080D24] dark:text-[#00D4FF]"
                : "border-slate-200 bg-white text-slate-600 hover:bg-slate-50 dark:border-slate-800 dark:bg-slate-900 dark:text-slate-400"
            )}
          >
            {item.label}
          </button>
        ))}
      </div>

      {step === 1 && (
        <Card>
          <CardHeader>
            <CardTitle>Step 1: Choose Your Industry</CardTitle>
          </CardHeader>
          <CardContent className="space-y-6">
            <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-3">
              {TARGET_INDUSTRIES.map((ind) => {
                const active = ind.id === industryId;
                return (
                  <button
                    key={ind.id}
                    type="button"
                    onClick={() => handleSelectIndustry(ind.id)}
                    className={cn(
                      "rounded-xl border p-4 text-left transition-colors cursor-pointer",
                      active
                        ? "border-[#0033CC] bg-[#EEF2FF]/70 dark:border-[#0033CC] dark:bg-[#080D24]"
                        : "border-slate-200 bg-white hover:border-slate-300 dark:border-slate-800 dark:bg-slate-900"
                    )}
                  >
                    <div className="flex items-center justify-between gap-2">
                      <span className="text-sm font-semibold text-slate-900 dark:text-white">
                        {ind.name}
                      </span>
                      <Badge tone={active ? "success" : "neutral"}>
                        {ind.recommendedTier}
                      </Badge>
                    </div>
                    <p className="mt-1.5 text-xs text-slate-600 dark:text-slate-400">
                      {ind.summary}
                    </p>
                  </button>
                );
              })}
            </div>
            <div className="flex justify-end">
              <Button onClick={() => setStep(2)}>
                Continue to Modules
                <ArrowRight className="h-4 w-4" aria-hidden="true" />
              </Button>
            </div>
          </CardContent>
        </Card>
      )}

      {step === 2 && (
        <Card>
          <CardHeader>
            <div className="flex flex-wrap items-center justify-between gap-2">
              <CardTitle>
                Step 2: Customize Modules ({selectedIndustry.name})
              </CardTitle>
              <Badge tone="info">
                Recommended Tier: {selectedIndustry.recommendedTier}
              </Badge>
            </div>
          </CardHeader>
          <CardContent className="space-y-6">
            <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-3">
              {MARKETPLACE_MODULES.map((mod) => {
                const checked = selectedModules.includes(mod.name);
                const recommended =
                  selectedIndustry.recommendedModules.includes(mod.name);
                return (
                  <button
                    key={mod.slug}
                    type="button"
                    onClick={() => toggleModule(mod.name)}
                    aria-pressed={checked}
                    className={cn(
                      "flex items-start justify-between gap-2 rounded-xl border p-3.5 text-left transition-colors cursor-pointer",
                      checked
                        ? "border-[#0033CC] bg-[#EEF2FF]/60 dark:border-[#0033CC] dark:bg-[#080D24]"
                        : "border-slate-200 bg-white hover:border-slate-300 dark:border-slate-800 dark:bg-slate-900"
                    )}
                  >
                    <div>
                      <div className="flex items-center gap-1.5">
                        <span className="text-xs font-semibold text-slate-900 dark:text-white">
                          {mod.name}
                        </span>
                        {recommended && (
                          <Badge tone="neutral">Recommended</Badge>
                        )}
                      </div>
                      <p className="mt-1 text-[11px] text-slate-500 dark:text-slate-400">
                        {mod.category} · ${mod.illustrativeMonthlyUsd}/mo (illustrative)
                      </p>
                    </div>
                    <div
                      className={cn(
                        "flex h-5 w-5 shrink-0 items-center justify-center rounded border",
                        checked
                          ? "border-[#0033CC] bg-[#0033CC] text-white"
                          : "border-slate-300 dark:border-slate-700"
                      )}
                    >
                      {checked && <Check className="h-3.5 w-3.5" />}
                    </div>
                  </button>
                );
              })}
            </div>

            <div className="flex items-center justify-between">
              <Button variant="outline" onClick={() => setStep(1)}>
                <ArrowLeft className="h-4 w-4" aria-hidden="true" />
                Back
              </Button>
              <Button onClick={() => setStep(3)}>
                Workspace Setup
                <ArrowRight className="h-4 w-4" aria-hidden="true" />
              </Button>
            </div>
          </CardContent>
        </Card>
      )}

      {step === 3 && (
        <Card>
          <CardHeader>
            <CardTitle>Step 3: Workspace Localization & Summary</CardTitle>
          </CardHeader>
          <CardContent className="space-y-6">
            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
              <FormField id="ws-name" label="Workspace Display Name" required>
                <Input
                  id="ws-name"
                  value={workspaceName}
                  onChange={(e) => setWorkspaceName(e.target.value)}
                />
              </FormField>
              <FormField id="ws-currency" label="Primary Currency">
                <Select
                  id="ws-currency"
                  value={currency}
                  onChange={(e) => setCurrency(e.target.value)}
                >
                  <option value="BDT">BDT (Bangladeshi Taka)</option>
                  <option value="USD">USD (US Dollar)</option>
                </Select>
              </FormField>
              <FormField id="ws-locale" label="Default Language">
                <Select
                  id="ws-locale"
                  value={locale}
                  onChange={(e) => setLocale(e.target.value)}
                >
                  <option value="en-US">English (en-US)</option>
                  <option value="bn-BD">Bangla (bn-BD)</option>
                </Select>
              </FormField>
              <FormField id="ws-tz" label="Time Zone">
                <Select
                  id="ws-tz"
                  value={timezone}
                  onChange={(e) => setTimezone(e.target.value)}
                >
                  <option value="Asia/Dhaka">Asia/Dhaka (UTC+06:00)</option>
                  <option value="UTC">UTC</option>
                </Select>
              </FormField>
            </div>

            <div className="rounded-xl border border-slate-200 bg-slate-50 p-4 text-xs dark:border-slate-800 dark:bg-slate-950/60">
              <p className="font-semibold text-slate-900 dark:text-white">
                Configuration Summary
              </p>
              <p className="mt-1 text-slate-600 dark:text-slate-400">
                Industry: <strong>{selectedIndustry.name}</strong> · Suggested
                Tier: <strong>{selectedIndustry.recommendedTier}</strong> ·
                Localization: <strong>{locale}</strong> /{" "}{" "}
                <strong>{currency}</strong>
              </p>
              <div className="mt-2 flex flex-wrap gap-1.5">
                {selectedModules.map((m) => (
                  <Badge key={m} tone="info">
                    {m}
                  </Badge>
                ))}
              </div>
            </div>

            {completed && (
              <div
                role="status"
                className="flex items-start gap-3 rounded-xl border border-[#0033CC]/30 bg-[#EEF2FF] p-4 text-xs text-slate-900 dark:border-[#0033CC]/60 dark:bg-[#080D24] dark:text-slate-100"
              >
                <CheckCircle2
                  className="mt-0.5 h-4 w-4 shrink-0 text-[#0033CC] dark:text-[#00D4FF]"
                  aria-hidden="true"
                />
                <div>
                  <p className="font-semibold">
                    Onboarding Blueprint Saved in Frontend Preview
                  </p>
                  <p className="mt-1">
                    No live tenant database was provisioned. You can now explore
                    the{" "}
                    <Link href="/portal" className="font-semibold underline">
                      Customer Portal
                    </Link>{" "}
                    or{" "}
                    <Link href="/erp" className="font-semibold underline">
                      Unified ERP Workspace
                    </Link>
                    .
                  </p>
                </div>
              </div>
            )}

            <div className="flex items-center justify-between">
              <Button variant="outline" onClick={() => setStep(2)}>
                <ArrowLeft className="h-4 w-4" aria-hidden="true" />
                Back
              </Button>
              <Button onClick={() => setCompleted(true)}>
                Complete Onboarding Setup
              </Button>
            </div>
          </CardContent>
        </Card>
      )}
    </div>
  );
}

export default function OnboardingPage() {
  // Single CMS-controlled render (same pattern as every other public
  // page): published CMS content replaces the built-in fallback wizard;
  // the wizard shows only when CMS content is unavailable. Rendering
  // the fallback unconditionally as well duplicated the hero/wizard.
  return <PublicCmsContent slug="onboarding" preferSectionedLayout fallback={<OnboardingPageFallback />} />;
}