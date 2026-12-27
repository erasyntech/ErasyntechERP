import React from "react";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { InqilabAssetLifecycleExtras } from "@/components/inqilab/InqilabAssetLifecycleExtras";

const getAssetMock = vi.fn().mockResolvedValue({
  id: 7,
  warranty_provider: "Epson Care BD",
  warranty_start_date: "2026-01-15",
  warranty_end_date: "2027-01-15",
  warranty_terms: "On-site lamp coverage",
  warranty_status: "active",
});

const updateAssetWarrantyMock = vi.fn().mockResolvedValue({
  warranty_status: "active",
});

vi.mock("@/components/auth/AuthContext", () => ({
  useAuth: () => ({
    hasPermission: () => true,
  }),
}));

vi.mock("@/lib/bff-client", () => ({
  bffApi: {
    inqilab: {
      getAsset: (...args: unknown[]) => getAssetMock(...args),
    },
    inqilabExpansion: {
      getAssetQr: vi.fn().mockResolvedValue({
        asset_id: 7,
        asset_code: "AST-007",
        name: "Projector",
        qr_token: "QR-TEST007",
        qr_svg: "<svg></svg>",
        qr_data_uri: "data:image/svg+xml;base64,PHN2Zz48L3N2Zz4=",
        barcode_svg: "<svg></svg>",
        barcode_data_uri: "data:image/svg+xml;base64,PHN2Zz48L3N2Zz4=",
      }),
      listInspections: vi.fn().mockResolvedValue({ items: [], total: 0 }),
      updateAssetWarranty: (...args: unknown[]) => updateAssetWarrantyMock(...args),
    },
  },
}));

describe("InqilabAssetLifecycleExtras warranty pre-population", () => {
  it("loads existing warranty fields and preserves unchanged values on save", async () => {
    render(<InqilabAssetLifecycleExtras assetId={7} />);

    await waitFor(() => {
      expect(screen.getByDisplayValue("Epson Care BD")).toBeInTheDocument();
      expect(screen.getByDisplayValue("2026-01-15")).toBeInTheDocument();
      expect(screen.getByDisplayValue("2027-01-15")).toBeInTheDocument();
      expect(screen.getByDisplayValue("On-site lamp coverage")).toBeInTheDocument();
    });

    fireEvent.change(screen.getByPlaceholderText("Warranty provider"), {
      target: { value: "Epson Care Pro" },
    });
    fireEvent.click(screen.getByRole("button", { name: "Save Warranty" }));

    await waitFor(() => {
      expect(updateAssetWarrantyMock).toHaveBeenCalledWith(7, {
        warranty_provider: "Epson Care Pro",
        warranty_start_date: "2026-01-15",
        warranty_end_date: "2027-01-15",
        warranty_terms: "On-site lamp coverage",
      });
    });
  });
});
