"use client";

import React, { useState } from "react";
import { PublicCmsContent } from "@/components/cms/PublicCmsContent";
import Link from "next/link";
import { CheckCircle2, ShieldCheck } from "lucide-react";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import {
  Card,
  CardContent,
  CardDescription,
  CardFooter,
  CardHeader,
  CardTitle,
} from "@/components/ui/Card";
import { DemoBanner } from "@/components/ui/DemoBanner";
import { FormField, Input } from "@/components/ui/Input";
import { Select } from "@/components/ui/Select";
import { TARGET_INDUSTRIES } from "@/lib/demo-data";

function RegisterPageInner() {
  const [companyName, setCompanyName] = useState("");
  const [industry, setIndustry] = useState(
    TARGET_INDUSTRIES[0]?.id ?? "manufacturing"
  );
  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [submitted, setSubmitted] = useState(false);

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    const next: Record<string, string> = {};
    if (!companyName.trim()) next.companyName = "Organization name is required.";
    if (!fullName.trim()) next.fullName = "Administrator name is required.";
    if (!email.trim() || !email.includes("@")) {
      next.email = "Enter a valid work email address.";
    }
    if (password.length < 8) {
      next.password = "Password must be at least 8 characters.";
    }
    setErrors(next);
    if (Object.keys(next).length === 0) {
      setSubmitted(true);
    }
  };

  return (
    <div className="mx-auto max-w-4xl space-y-6 px-4 py-10 sm:px-6 lg:px-8">
      <DemoBanner
        title="Registration Preview"
        description="Self-service registration is currently a preview. Contact Erasyntech to activate a live organization workspace."
      />

      <div className="grid grid-cols-1 gap-8 lg:grid-cols-12">
        <div className="space-y-4 lg:col-span-5">
          <Badge tone="info">Hybrid Onboarding</Badge>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900 dark:text-white">
            Create your Erasyntech ERP organization
          </h1>
          <p className="text-sm text-slate-600 dark:text-slate-400">
            Start with an industry-aligned ERP package and dedicated tenant
            isolation.
          </p>
          <ul className="space-y-2.5 pt-2 text-xs text-slate-700 dark:text-slate-300">
            <li className="flex items-start gap-2">
              <ShieldCheck
                className="mt-0.5 h-4 w-4 shrink-0 text-[#0033CC] dark:text-[#00D4FF]"
                aria-hidden="true"
              />
              <span>Dedicated, isolated workspace for your organization</span>
            </li>
            <li className="flex items-start gap-2">
              <CheckCircle2
                className="mt-0.5 h-4 w-4 shrink-0 text-[#0033CC] dark:text-[#00D4FF]"
                aria-hidden="true"
              />
              <span>Pre-configured industry module recommendations</span>
            </li>
            <li className="flex items-start gap-2">
              <CheckCircle2
                className="mt-0.5 h-4 w-4 shrink-0 text-[#0033CC] dark:text-[#00D4FF]"
                aria-hidden="true"
              />
              <span>Modular add-ons from the ERP Marketplace</span>
            </li>
          </ul>
        </div>

        <div className="lg:col-span-7">
          <Card>
            <CardHeader>
              <CardTitle>Organization Registration</CardTitle>
              <CardDescription>
                Enter your organization and administrator details to preview
                onboarding.
              </CardDescription>
            </CardHeader>
            <form onSubmit={handleSubmit} noValidate>
              <CardContent className="space-y-4">
                {submitted && (
                  <div
                    role="status"
                    className="rounded-lg border border-[#0033CC]/30 bg-[#EEF2FF] p-3.5 text-xs text-slate-900 dark:border-[#0033CC]/60 dark:bg-[#080D24] dark:text-slate-100"
                  >
                    <p className="font-semibold">
                      Organization Details Validated
                    </p>
                    <p className="mt-1">
                      Your organization details are valid. Continue to{" "}
                      <Link href="/onboarding" className="font-semibold underline">
                        Hybrid Onboarding
                      </Link>{" "}
                      to configure your modules.
                    </p>
                  </div>
                )}

                <FormField
                  id="reg-company"
                  label="Organization / Company Name"
                  required
                  error={errors.companyName}
                >
                  <Input
                    id="reg-company"
                    value={companyName}
                    onChange={(e) => setCompanyName(e.target.value)}
                    placeholder="Acme Manufacturing Ltd"
                    hasError={Boolean(errors.companyName)}
                  />
                </FormField>

                <FormField id="reg-industry" label="Primary Industry" required>
                  <Select
                    id="reg-industry"
                    value={industry}
                    onChange={(e) => setIndustry(e.target.value)}
                  >
                    {TARGET_INDUSTRIES.map((ind) => (
                      <option key={ind.id} value={ind.id}>
                        {ind.name}
                      </option>
                    ))}
                  </Select>
                </FormField>

                <FormField
                  id="reg-name"
                  label="Administrator Full Name"
                  required
                  error={errors.fullName}
                >
                  <Input
                    id="reg-name"
                    value={fullName}
                    onChange={(e) => setFullName(e.target.value)}
                    placeholder="Full name"
                    hasError={Boolean(errors.fullName)}
                  />
                </FormField>

                <FormField
                  id="reg-email"
                  label="Work Email"
                  required
                  error={errors.email}
                >
                  <Input
                    id="reg-email"
                    type="email"
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    placeholder="admin@company.com"
                    hasError={Boolean(errors.email)}
                  />
                </FormField>

                <FormField
                  id="reg-password"
                  label="Password"
                  required
                  error={errors.password}
                  helperText="Minimum 8 characters."
                >
                  <Input
                    id="reg-password"
                    type="password"
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    placeholder="••••••••"
                    hasError={Boolean(errors.password)}
                  />
                </FormField>
              </CardContent>

              <CardFooter className="flex flex-col gap-3">
                <Button type="submit" className="w-full">
                  Preview Registration
                </Button>
                <p className="text-center text-xs text-slate-500 dark:text-slate-400">
                  Already have a BFF workspace account?{" "}
                  <Link
                    href="/login"
                    className="font-medium text-[#001A99] hover:underline dark:text-[#00D4FF]"
                  >
                    Sign in
                  </Link>
                </p>
              </CardFooter>
            </form>
          </Card>
        </div>
      </div>
    </div>
  );
}

export default function RegisterPage() {
  return (
    <>
      <PublicCmsContent slug="register" fallback={null} />
      <RegisterPageInner />
    </>
  );
}
