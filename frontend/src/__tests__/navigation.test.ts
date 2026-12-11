import { describe, expect, it } from "vitest";
import { ERP_NAVIGATION_ITEMS, getNavItemByHref } from "@/lib/navigation";
import { PHASE1_UI_BOUNDARY } from "@/lib/erp-boundary";

describe("ERP Navigation Structure", () => {
  it("contains all 13 required Phase 1 navigation groups", () => {
    const labels = ERP_NAVIGATION_ITEMS.map((item) => item.label);
    expect(labels).toEqual([
      "Dashboard",
      "Organization",
      "Accounting",
      "Sales",
      "Purchase",
      "Inventory",
      "Manufacturing",
      "Shipment",
      "Projects",
      "Timesheets",
      "Reports",
      "Administration",
      "Settings",
    ]);
  });

  it("resolves navigation items by pathname", () => {
    expect(getNavItemByHref("/erp")?.id).toBe("dashboard");
    expect(getNavItemByHref("/accounting")?.id).toBe("accounting");
    expect(getNavItemByHref("/unknown-route")).toBeUndefined();
  });

  it("marks all Phase 1 boundary slots as placeholders without fake ERP data", () => {
    const kpis = PHASE1_UI_BOUNDARY.getDashboardKpiSlots();
    expect(kpis.length).toBeGreaterThanOrEqual(4);
    for (const kpi of kpis) {
      expect(kpi.isPlaceholder).toBe(true);
      expect(kpi.valueLabel).toBe("—");
    }
  });
});
