"use client";

import React from "react";
import { Languages } from "lucide-react";
import { useLocale } from "./LocaleProvider";
import type { SupportedLocale } from "@/i18n/messages";

export function LocaleSwitcher() {
  const { locale, setLocale, t } = useLocale();

  return (
    <label className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-2 py-1 text-xs text-slate-700 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-200">
      <Languages className="h-3.5 w-3.5 text-teal-600 dark:text-teal-400" aria-hidden="true" />
      <span className="sr-only">{t("app.language")}</span>
      <select
        aria-label={t("app.language")}
        value={locale}
        onChange={(e) => setLocale(e.target.value as SupportedLocale)}
        className="bg-transparent text-xs font-medium outline-none"
      >
        <option value="en-US">English (en-US)</option>
        <option value="bn-BD">বাংলা (bn-BD)</option>
      </select>
    </label>
  );
}
