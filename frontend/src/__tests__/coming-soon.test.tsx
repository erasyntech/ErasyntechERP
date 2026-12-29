import React from "react";
import { describe, expect, it, beforeEach } from "vitest";
import { fireEvent, render, screen } from "@testing-library/react";
import { LocaleProvider, useLocale } from "@/components/i18n/LocaleProvider";
import { ComingSoonPage, type ComingSoonVariant } from "@/components/public/ComingSoonPage";
import { MARKETPLACE_MODULES, TARGET_INDUSTRIES } from "@/lib/demo-data";

// Reset locale to English before each test so heading assertions are deterministic
beforeEach(() => {
  if (typeof window !== "undefined" && window.localStorage) {
    try {
      window.localStorage.setItem("erasyntech_locale", "en-US");
    } catch {
      // Ignore storage errors in restricted test environments
    }
  }
});

function LocaleTestHarness({ variant }: { variant: ComingSoonVariant }) {
  const { setLocale } = useLocale();
  return (
    <div>
      <button type="button" onClick={() => setLocale("en-US")}>
        Switch to English
      </button>
      <button type="button" onClick={() => setLocale("bn-BD")}>
        Switch to Bangla
      </button>
      <ComingSoonPage variant={variant} />
    </div>
  );
}

describe("Public Coming Soon Pages", () => {
  const cases: Array<{ variant: ComingSoonVariant; enTitle: string; bnTitle: string }> = [
    {
      variant: "portal",
      enTitle: "Customer Portal — Coming Soon",
      bnTitle: "গ্রাহক পোর্টাল — শীঘ্রই আসছে",
    },
    {
      variant: "erp",
      enTitle: "ERP Workspace — Coming Soon",
      bnTitle: "ইআরপি ওয়ার্কস্পেস — শীঘ্রই আসছে",
    },
    {
      variant: "login",
      enTitle: "Sign In — Coming Soon",
      bnTitle: "সাইন ইন — শীঘ্রই আসছে",
    },
    {
      variant: "register",
      enTitle: "Get Started — Coming Soon",
      bnTitle: "শুরু করুন — শীঘ্রই আসছে",
    },
  ];

  it.each(cases)(
    "renders $variant in English and switches to Bangla",
    ({ variant, enTitle, bnTitle }) => {
      render(
        <LocaleProvider>
          <LocaleTestHarness variant={variant} />
        </LocaleProvider>
      );

      fireEvent.click(screen.getByRole("button", { name: "Switch to English" }));

      expect(screen.getByRole("heading", { name: enTitle })).toBeInTheDocument();
      expect(screen.getByRole("link", { name: /Back to Home/i })).toHaveAttribute("href", "/");

      fireEvent.click(screen.getByRole("button", { name: "Switch to Bangla" }));

      expect(screen.getByRole("heading", { name: bnTitle })).toBeInTheDocument();
      expect(screen.getByRole("link", { name: /হোমপেজে ফিরে যান/i })).toHaveAttribute(
        "href",
        "/"
      );
    }
  );

  it("excludes blocked Payroll and Healthcare from public catalogs", () => {
    expect(
      MARKETPLACE_MODULES.some((m) => /payroll|mod-09/i.test(`${m.slug} ${m.name}`))
    ).toBe(false);
    expect(
      TARGET_INDUSTRIES.some((i) => /healthcare/i.test(`${i.id} ${i.name}`))
    ).toBe(false);
  });
});
