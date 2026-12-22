import React from "react";
import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { AuthProvider } from "@/components/auth/AuthContext";
import { LoginForm } from "@/components/auth/LoginForm";
import { LocaleProvider } from "@/components/i18n/LocaleProvider";
import { LocaleSwitcher } from "@/components/i18n/LocaleSwitcher";
import { formatCurrency, formatDateTime, formatNumber } from "@/i18n/formatters";
import { MESSAGES } from "@/i18n/messages";

vi.mock("next/navigation", () => ({
  useRouter: () => ({ push: vi.fn() }),
  usePathname: () => "/login",
}));

describe("OQ-018 English (en-US) & Bangla (bn-BD) Localization", () => {
  it("has complete translation key parity between en-US and bn-BD", () => {
    const enKeys = Object.keys(MESSAGES["en-US"]).sort();
    const bnKeys = Object.keys(MESSAGES["bn-BD"]).sort();
    expect(bnKeys).toEqual(enKeys);
  });

  it("switches UI text from en-US to bn-BD and persists preference", () => {
    const store: Record<string, string> = {};
    Object.defineProperty(window, "localStorage", {
      configurable: true,
      value: {
        getItem: (k: string) => (k in store ? store[k] : null),
        setItem: (k: string, v: string) => {
          store[k] = String(v);
        },
        removeItem: (k: string) => {
          delete store[k];
        },
      },
    });
    render(
      <LocaleProvider>
        <AuthProvider>
          <LocaleSwitcher />
          <LoginForm />
        </AuthProvider>
      </LocaleProvider>
    );

    expect(screen.getByText(MESSAGES["en-US"]["auth.signInTitle"])).toBeInTheDocument();

    const select = screen.getByLabelText(MESSAGES["en-US"]["app.language"]);
    fireEvent.change(select, { target: { value: "bn-BD" } });

    expect(screen.getByText(MESSAGES["bn-BD"]["auth.signInTitle"])).toBeInTheDocument();
    expect(document.documentElement.lang).toBe("bn-BD");
    expect(window.localStorage.getItem("erasyntech_locale")).toBe("bn-BD");
  });

  it("formats BDT, USD, numbers, and dates for en-US and bn-BD", () => {
    const bdtEn = formatCurrency("1250.50", "BDT", "en-US");
    const bdtBn = formatCurrency("1250.50", "BDT", "bn-BD");
    const usdEn = formatCurrency("99.00", "USD", "en-US");
    expect(bdtEn).toContain("1,250.50");
    expect(bdtBn).toMatch(/১,২৫০\.৫০|৳|BDT/);
    expect(usdEn).toContain("$99.00");

    expect(formatNumber(12345, "bn-BD")).not.toBe("");
    expect(formatDateTime("2026-12-04T08:00:00Z", "en-US")).toContain("2026");
    expect(formatDateTime("2026-12-04T08:00:00Z", "bn-BD")).not.toBe("");
  });
});
