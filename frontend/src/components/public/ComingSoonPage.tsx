"use client";

import React from "react";
import Link from "next/link";
import { ArrowLeft, Clock, Mail } from "lucide-react";
import { useLocale } from "@/components/i18n/LocaleProvider";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
} from "@/components/ui/Card";

export type ComingSoonVariant = "portal" | "erp" | "login" | "register";

export function ComingSoonPage({ variant }: { variant: ComingSoonVariant }) {
  const { t } = useLocale();

  const titleKey = `comingSoon.${variant}.title` as const;
  const descriptionKey = `comingSoon.${variant}.description` as const;

  return (
    <section className="mx-auto flex max-w-3xl flex-col items-center justify-center px-4 py-16 sm:px-6 sm:py-24 lg:px-8">
      <Card className="w-full border-slate-200/90 shadow-sm dark:border-slate-800">
        <CardHeader className="space-y-4 text-center">
          <div className="mx-auto flex h-12 w-12 items-center justify-center rounded-full bg-teal-50 text-teal-700 dark:bg-teal-950/60 dark:text-teal-300">
            <Clock className="h-6 w-6" aria-hidden="true" />
          </div>
          <div className="flex justify-center">
            <Badge tone="info">{t("comingSoon.badge")}</Badge>
          </div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900 sm:text-3xl dark:text-white">
            {t(titleKey)}
          </h1>
          <CardDescription className="mx-auto max-w-xl text-base leading-relaxed text-slate-600 dark:text-slate-300">
            {t(descriptionKey)}
          </CardDescription>
        </CardHeader>
        <CardContent className="flex flex-col items-center justify-center gap-3 pt-2 sm:flex-row">
          <Link href="/" className="w-full sm:w-auto">
            <Button className="w-full gap-2 sm:w-auto">
              <ArrowLeft className="h-4 w-4" aria-hidden="true" />
              {t("comingSoon.backHome")}
            </Button>
          </Link>
          <Link href="/contact" className="w-full sm:w-auto">
            <Button variant="outline" className="w-full gap-2 sm:w-auto">
              <Mail className="h-4 w-4" aria-hidden="true" />
              {t("comingSoon.contactUs")}
            </Button>
          </Link>
        </CardContent>
      </Card>
    </section>
  );
}
