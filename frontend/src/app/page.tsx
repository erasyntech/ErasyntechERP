import React from "react";
import Link from "next/link";
import { ArrowRight, Globe2, Layers, ShieldCheck, Database, Lock, CheckCircle2, Wrench } from "lucide-react";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/Card";
import { CmsBlockRenderer } from "@/components/cms/CmsBlockRenderer";
import { PublicCmsContent, PublicCmsSection } from "@/components/cms/PublicCmsContent";
import type { PublicCmsPageDto } from "@/lib/bff-client";
import { MARKETPLACE_MODULES, PRICING_TIERS, TARGET_INDUSTRIES } from "@/lib/demo-data";

const HOME_COPY = {
  "en-US": {
    heroBadge: "Modular Enterprise Cloud ERP",
    heroTitleLead: "Enterprise operations,",
    heroTitleAccent: "modular by design.",
    heroSubtitle:
      "Erasyntech ERP delivers an isolated, database-per-customer SaaS platform for companies, institutions, and multi-branch enterprises. Start with an industry-tailored core and activate only the modules your teams need.",
    ctaOnboarding: "Start Hybrid Onboarding",
    ctaProducts: "Explore Products",
    ctaMarketplace: "Explore 11 Modules",
  },
  "bn-BD": {
    heroBadge: "মডুলার এন্টারপ্রাইজ ক্লাউড ইআরপি",
    heroTitleLead: "এন্টারপ্রাইজ পরিচালনা,",
    heroTitleAccent: "নকশায় সম্পূর্ণ মডুলার।",
    heroSubtitle:
      "ইরাসিনটেক ইআরপি কোম্পানি, প্রতিষ্ঠান এবং বহু-শাখা ব্যবসার জন্য সম্পূর্ণ আলাদা ডেটাবেস-ভিত্তিক SaaS প্ল্যাটফর্ম প্রদান করে। শিল্প-উপযোগী কোর দিয়ে শুরু করুন এবং কেবল প্রয়োজনীয় মডিউলগুলো সক্রিয় করুন।",
    ctaOnboarding: "হাইব্রিড অনবোর্ডিং শুরু করুন",
    ctaProducts: "পণ্যসমূহ দেখুন",
    ctaMarketplace: "১১টি মডুল দেখুন",
  },
} as const;

// Build-time static params: declare the locale combinations Next.js should pre-render.
export const generateStaticParams = () => [
  { locale: "en-US" },
  { locale: "bn-BD" },
];

// Server Component: CMS data is fetched during static generation/ISR so that
// published content is present in the initial HTML (Phase 18B SEO requirement).
export default async function LandingPage({
  params,
}: {
  params: Promise<{ locale?: string }>;
}) {
  const { locale: localeParam } = await params;
  const locale = localeParam ?? "en-US";
  const c = HOME_COPY[locale as keyof typeof HOME_COPY] || HOME_COPY["en-US"];
  const featuredModules = MARKETPLACE_MODULES.slice(0, 6);

  return (
    <>
      {/* Clean-landing brand lockup (no global header/footer on Overview) */}
      <div className="mx-auto w-full max-w-7xl px-4 pt-10 sm:px-6 lg:px-8">
        <div className="flex items-center gap-2.5" aria-label="Erasyntech ERP — Enterprise SaaS">
          <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-gradient-to-r from-[#5A00D6] via-[#0033CC] to-[#00D4FF] text-sm font-bold text-white shadow-sm">
            E
          </div>
          <div className="leading-tight">
            <span className="block text-sm font-semibold tracking-tight text-[#001A99] dark:text-white">
              Erasyntech ERP
            </span>
            <span className="block text-[10px] font-medium uppercase tracking-wider text-slate-500 dark:text-[#00D4FF]">
              Enterprise SaaS
            </span>
          </div>
        </div>
      </div>
    <PublicCmsContent slug="home" preferSectionedLayout fallback={
        <div>
          {/* Fallback hero section using HOME_COPY when CMS data unavailable */}
          <section className="border-b border-slate-200 bg-white dark:border-slate-800 dark:bg-slate-950">
            <PublicCmsSection
              slug="home"
              sectionKey="hero"
              fallback={
            <div className="mx-auto grid max-w-7xl grid-cols-1 gap-10 px-4 py-16 sm:px-6 lg:grid-cols-12 lg:items-center lg:px-8 lg:py-20">
              <div className="space-y-6 lg:col-span-7">
                <div className="inline-flex items-center gap-2 rounded-full border border-[#0033CC]/30 bg-[#EEF2FF] px-3 py-1 text-xs font-medium text-[#001A99] dark.border-[#0033CC]/60 dark:bg-[#080D24] dark.text-[#00D4FF]">
                  <ShieldCheck className="h-3.5 w-3.5" aria-hidden="true" />
                  <span>{c.heroBadge}</span>
                </div>

                <h1 className="text-3xl font-bold tracking-tight text-slate-900 sm:text-4xl lg:text-5xl dark:text-white">
                  {c.heroTitleLead}{" "}
                  <span className="text-[#0033CC] dark.text-[#00D4FF]">
                    {c.heroTitleAccent}
                  </span>
                </h1>

                <p className="max-w-2xl text-base leading-relaxed text-slate-600 dark:text-slate-300">
                  {c.heroSubtitle}
                </p>

                <div className="flex flex-wrap items-center gap-3">
                  <Link href="/onboarding">
                    <Button size="lg">
                      Start Hybrid Onboarding
                      <ArrowRight className="h-4 w-4" aria-hidden="true" />
                    </Button>
                  </Link>
                  <Link href="/products">
                    <Button variant="outline" size="lg">
                      Explore Products
                    </Button>
                  </Link>
                  <Link href="/marketplace">
                    <Button variant="ghost" size="lg">
                      Explore 11 Modules
                    </Button>
                  </Link>
                </div>

              </div>

              <div className="lg:col-span-5">
                <Card className="border-slate-200 bg-slate-900 text-slate-100 dark.border-slate-800">
                  <CardHeader className="border-b border-slate-800 pb-4">
                    <div className="flex items-center justify-between">
                      <CardTitle className="text-base text-white">Why Erasyntech ERP</CardTitle>
                      <Badge tone="info">Enterprise Ready</Badge>
                    </div>
                  </CardHeader>
                  <CardContent className="space-y-4 pt-5 text-xs">
                    <div className="flex items-start gap-3 rounded-lg border border-slate-800 bg-slate-950/60 p-3">
                      <Database className="mt-0.5 h-4 w-4 shrink-0 text-[#00D4FF]" aria-hidden="true" />
                      <div>
                        <p className="font-semibold text-white">1. Dedicated Customer Workspaces</p>
                        <p className="mt-0.5 text-slate-400">Every organization operates in an isolated environment so company records remain private and secure.</p>
                      </div>
                    </div>
                    <div className="flex items-start gap-3 rounded-lg border border-slate-800 bg-slate-950/60 p-3">
                      <Layers className="mt-0.5 h-4 w-4 shrink-0 text-[#00D4FF]" aria-hidden="true" />
                      <div>
                        <p className="font-semibold text-white">2. Start Lean, Scale Modularly</p>
                        <p className="mt-0.5 text-slate-400">Activate Accounting, Sales, Purchase, Inventory, Manufacturing, HR, POS, Projects, and Timesheets.</p>
                      </div>
                    </div>
                    <div className="flex items-start gap-3 rounded-lg border border-slate-800 bg-slate-950/60 p-3">
                      <Lock className="mt-0.5 h-4 w-4 shrink-0 text-[#00D4FF]" aria-hidden="true" />
                      <div>
                        <p className="font-semibold text-white">3. Role-Based Access Control</p>
                        <p className="mt-0.5 text-slate-400">Granular permissions ensure teams see only the modules and records they are authorized to manage.</p>
                      </div>
                    </div>
                  </CardContent>
                </Card>
              </div>
            </div>
              }
            />
            <div className="mx-auto max-w-7xl px-4 pb-14 sm:px-6 lg:px-8">
              <div className="grid grid-cols-2 gap-4 border-t border-slate-100 pt-6 sm:grid-cols-3 dark:border-slate-800">
                <div>
                  <p className="text-xs font-medium text-slate-500 dark:text-slate-400 border-b border-[#0033CC]/20 pb-1">Data Isolation</p>
                  <p className="mt-0.5 text-sm font-semibold text-slate-900 dark:text-slate-100">Dedicated per Customer</p>
                </div>
                <div>
                  <p className="text-xs font-medium text-slate-500 dark:text-slate-400 border-b border-[#0033CC]/20 pb-1">Modular Suite</p>
                  <p className="mt-0.5 text-sm font-semibold text-slate-900 dark:text-slate-100">10 Business Modules</p>
                </div>
                <div>
                  <p className="text-xs font-medium text-slate-500 dark:text-slate-400 border-b border-[#0033CC]/20 pb-1">Localization</p>
                  <p className="mt-0.5 text-sm font-semibold text-slate-900 dark:text-slate-100">en-US & bn-BD · BDT/USD</p>
                </div>
              </div>
            </div>
          </section>

          {/* Industry Coverage */}
          <section className="mx-auto max-w-7xl px-4 py-14 sm:px-6 lg:px-8">
            <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-end">
              <div>
                <p className="text-xs font-semibold uppercase tracking-wider text-[#001A99] dark.text-[#00D4FF]">
                  Hybrid Onboarding Model
                </p>
                <h2 className="mt-1 text-2xl font-bold tracking-tight text-slate-900 dark:text-white">
                  Built for 6 core industries
                </h2>
                <p className="mt-1 max-w-2xl text-sm text-slate-600 dark:text-slate-400">
                  Select your industry during onboarding to receive a recommended ERP bundle, then add or customize modules as you scale.
                </p>
              </div>
              <Link href="/onboarding">
                <Button variant="outline" size="sm">Try Onboarding Wizard</Button>
              </Link>
            </div>

            <div className="mt-8 grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
              {TARGET_INDUSTRIES.map((ind) => (
                <Card key={ind.id} className="flex flex-col justify-between">
                  <CardHeader className="pb-2">
                    <div className="flex items-center justify-between gap-2">
                      <Layers className="h-4 w-4 text-[#0033CC] dark:text-[#00D4FF]" aria-hidden="true" />
                      <Badge tone={ind.recommendedTier === "Starter" ? "neutral" : "success"}>
                        {ind.recommendedTier}
                      </Badge>
                    </div>
                    <CardTitle className="pt-2 text-sm">{ind.name}</CardTitle>
                  </CardHeader>
                  <CardContent className="space-y-3 text-xs text-slate-600 dark:text-slate-400">
                    <p>{ind.summary}</p>
                    <div className="flex flex-wrap gap-1">
                      {ind.recommendedModules.slice(0, 3).map((m) => (
                        <span key={m} className="rounded bg-slate-100 px-1.5 py-0.5 text-[11px] font-medium text-slate-700 dark:bg-slate-800 dark:text-slate-300">
                          {m}
                        </span>
                      ))}
                    </div>
                  </CardContent>
                </Card>
              ))}
            </div>
          </section>

          {/* ERP Service Marketplace Preview */}
          <section className="border-y border-slate-200 bg-white py-14 dark:border-slate-800 dark:bg-slate-900/40">
            <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
              <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-end">
                <div>
                  <p className="text-xs font-semibold uppercase tracking-wider text-[#001A99] dark:text-[#00D4FF]">
                    ERP Service Marketplace
                  </p>
                  <h2 className="mt-1 text-2xl font-bold tracking-tight text-slate-900 dark:text-white">
                    Modular capabilities, unified ledger
                  </h2>
                  <p className="mt-1 max-w-2xl text-sm text-slate-600 dark:text-slate-400">
                    Explore 10 core and industry modules with interactive previews and transparent capabilities.
                  </p>
                </div>
                <Link href="/marketplace">
                  <Button size="sm">
                    View All 10 Modules
                    <ArrowRight className="h-3.5 w-3.5" aria-hidden="true" />
                  </Button>
                </Link>
              </div>

              <div className="mt-8 grid grid-cols-1 gap-4 md:grid-cols-2 lg:grid-cols-3">
                {featuredModules.map((mod) => (
                  <Link key={mod.slug} href={`/marketplace/${mod.slug}`}>
                    <Card className="h-full transition-colors hover:border-[#0033CC]/70">
                      <CardHeader className="pb-2">
                        <div className="flex items-center justify-between gap-2">
                          <Badge tone="info">{mod.category}</Badge>
                          <span className="text-xs font-medium text-slate-500 dark:text-slate-400">
                            Contact Sales
                          </span>
                        </div>
                        <CardTitle className="pt-2 text-base">{mod.name}</CardTitle>
                      </CardHeader>
                      <CardContent className="space-y-3 text-xs text-slate-600 dark:text-slate-400">
                        <p>{mod.shortDescription}</p>
                        <p className="font-medium text-[#001A99] dark:text-[#00D4FF]">
                          Learn more →
                        </p>
                      </CardContent>
                    </Card>
                  </Link>
                ))}
              </div>
            </div>
          </section>

          {/* Illustrative Pricing & Custom Services */}
          <section className="mx-auto max-w-7xl px-4 py-14 sm:px-6 lg:grid-cols-12">
            <div className="grid grid-cols-1 gap-8 lg:grid-cols-12">
              <div className="space-y-4 lg:col-span-5">
                <p className="text-xs font-semibold uppercase tracking-wider text-[#001A99] dark:text-[#00D4FF]">
                  Commercial & Custom Delivery
                </p>
                <h2 className="text-2xl font-bold tracking-tight text-slate-900 dark:text-white">
                  Transparent tiers & custom ERP engineering
                </h2>
                <p className="text-sm text-slate-600 dark:text-slate-300">
                  Choose from Starter, Business, Professional, or Enterprise plans, or submit custom workflow and localization requests through the Custom Service Portal.
                </p>
                <ul className="space-y-2 text-xs text-slate-700 dark:text-slate-300">
                  <li className="flex items-center gap-2">
                    <CheckCircle2 className="h-4 w-4 text-[#0033CC] dark:text-[#00D4FF]" aria-hidden="true" />
                    Bangladesh & international tax/compliance readiness
                  </li>
                  <li className="flex items-center gap-2">
                    <Globe2 className="h-4 w-4 text-[#0033CC] dark:text-[#00D4FF]" aria-hidden="true" />
                    Bilingual English (en-US) and Bangla (bn-BD) interface
                  </li>
                  <li className="flex items-center gap-2">
                    <Wrench className="h-4 w-4 text-[#0033CC] dark:text-[#0033CC]" aria-hidden="true" />
                    Dedicated Custom Services for tailored business workflows
                  </li>
                </ul>
                <div className="flex flex-wrap gap-3 pt-2">
                  <Link href="/pricing">
                    <Button variant="outline" size="sm">Compare Plans</Button>
                  </Link>
                  <Link href="/contact">
                    <Button variant="ghost" size="sm">Contact Us</Button>
                  </Link>
                </div>
              </div>

              <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:col-span-7">
                {PRICING_TIERS.map((tier) => (
                  <Card key={tier.id} className={tier.highlighted ? "border-[#0033CC] ring-1 ring-[#0033CC]/20 dark:border-[#0033CC]" : undefined}>
                    <CardHeader>
                      <div className="flex items-center justify-between">
                        <CardTitle className="text-base">{tier.name}</CardTitle>
                        {tier.highlighted && <Badge tone="success">Popular</Badge>}
                      </div>
                    </CardHeader>
                    <CardContent className="space-y-2 text-xs">
                      <p className="text-xl font-bold text-slate-900 dark:text-white">
                        {tier.illustrativeMonthlyUsd !== null
                          ? `$${tier.illustrativeMonthlyUsd}/mo`
                          : "Custom"}
                        <span className="ml-1.5 text-[11px] font-normal text-slate-500">(Illustrative)</span>
                      </p>
                      <p className="text-slate-600 dark:text-slate-400">
                        {tier.userLimitLabel} · {tier.companyLimitLabel}
                      </p>
                    </CardContent>
                  </Card>
                ))}
              </div>
            </div>
          </section>
        </div>
      }
    />
    </>
  );
}
