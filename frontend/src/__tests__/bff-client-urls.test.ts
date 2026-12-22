import { afterEach, describe, expect, it, vi } from "vitest";
import { bffApi, buildBffUrl } from "@/lib/bff-client";

describe("INQILAB-LAUNCH-01 cross-origin BFF URLs", () => {
  afterEach(() => {
    vi.unstubAllEnvs();
  });

  it("keeps relative paths when NEXT_PUBLIC_BFF_URL is unset (local dev)", () => {
    vi.stubEnv("NEXT_PUBLIC_BFF_URL", "");
    expect(buildBffUrl("/api/v1/health")).toBe("/api/v1/health");
    expect(bffApi.inqilab.downloadAttachmentUrl(42)).toBe(
      "/api/v1/assets/attachments/42/download"
    );
    expect(
      bffApi.inqilab.exportReportUrl("availability", "csv", {
        status: "available",
        category_id: 3,
      })
    ).toBe(
      "/api/v1/assets/reports/availability/export?format=csv&status=available&category_id=3"
    );
  });

  it("prepends NEXT_PUBLIC_BFF_URL without duplicate slashes", () => {
    vi.stubEnv("NEXT_PUBLIC_BFF_URL", "https://erasyntech-bff.onrender.com///");
    expect(buildBffUrl("/api/v1/health")).toBe(
      "https://erasyntech-bff.onrender.com/api/v1/health"
    );
    expect(buildBffUrl("api/v1/health")).toBe(
      "https://erasyntech-bff.onrender.com/api/v1/health"
    );
    expect(bffApi.inqilab.downloadAttachmentUrl(7)).toBe(
      "https://erasyntech-bff.onrender.com/api/v1/assets/attachments/7/download"
    );
    expect(
      bffApi.inqilab.exportReportUrl("category_summary", "xlsx", {
        location_id: 5,
      })
    ).toBe(
      "https://erasyntech-bff.onrender.com/api/v1/assets/reports/category_summary/export?format=xlsx&location_id=5"
    );
  });

  it("preserves already-absolute URLs unchanged", () => {
    vi.stubEnv("NEXT_PUBLIC_BFF_URL", "https://erasyntech-bff.onrender.com");
    expect(buildBffUrl("https://other.example/file.pdf")).toBe(
      "https://other.example/file.pdf"
    );
  });
});
