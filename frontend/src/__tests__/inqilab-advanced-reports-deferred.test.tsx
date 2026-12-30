import React from "react";
import { render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { InqilabAdvancedReportsPanel } from "@/components/inqilab/InqilabAdvancedReportsPanel";

const getAdvancedReportMock = vi.fn();
const listReportSchedulesMock = vi.fn();

vi.mock("@/lib/bff-client", () => ({
  bffApi: {
    inqilabExpansion: {
      getAdvancedReport: (...args: unknown[]) => getAdvancedReportMock(...args),
      listReportSchedules: (...args: unknown[]) => listReportSchedulesMock(...args),
    },
  },
}));

describe("InqilabAdvancedReportsPanel (deferred)", () => {
  it("renders unavailable state and triggers no advanced report API requests", () => {
    render(<InqilabAdvancedReportsPanel />);
    expect(
      screen.getByText("Advanced Inventory Reports — Not available yet."),
    ).toBeTruthy();
    expect(getAdvancedReportMock).not.toHaveBeenCalled();
    expect(listReportSchedulesMock).not.toHaveBeenCalled();
  });
});
