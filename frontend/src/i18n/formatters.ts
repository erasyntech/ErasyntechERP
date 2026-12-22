import type { SupportedCurrency, SupportedLocale } from "./messages";

/**
 * Display-only locale-aware currency formatting.
 * Accepts decimal strings from BFF/Tryton without performing float arithmetic.
 */
export function formatCurrency(
  amount: string | number,
  currency: SupportedCurrency,
  locale: SupportedLocale
): string {
  const numeric = typeof amount === "string" ? Number(amount) : amount;
  if (!Number.isFinite(numeric)) {
    return `${currency} ${String(amount)}`;
  }
  return new Intl.NumberFormat(locale, {
    style: "currency",
    currency,
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  }).format(numeric);
}

export function formatNumber(
  value: string | number,
  locale: SupportedLocale
): string {
  const numeric = typeof value === "string" ? Number(value) : value;
  if (!Number.isFinite(numeric)) {
    return String(value);
  }
  return new Intl.NumberFormat(locale).format(numeric);
}

export function formatDateTime(
  value: string | Date,
  locale: SupportedLocale,
  timeZone = "UTC"
): string {
  const date = value instanceof Date ? value : new Date(value);
  if (Number.isNaN(date.getTime())) {
    return String(value);
  }
  return new Intl.DateTimeFormat(locale, {
    dateStyle: "medium",
    timeStyle: "short",
    timeZone,
  }).format(date);
}
