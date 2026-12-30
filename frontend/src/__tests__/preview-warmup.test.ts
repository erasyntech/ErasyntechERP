import { beforeEach, describe, expect, it, vi } from "vitest";
import { _resetPreviewWarmupForTests, warmUpPreviewBff } from "@/lib/preview-warmup";

describe("warmUpPreviewBff", () => {
  beforeEach(() => {
    _resetPreviewWarmupForTests();
  });

  it("calls GET /api/v1/health once and marks warmed on 200", async () => {
    const fetchMock = vi.fn().mockResolvedValue({ ok: true, status: 200 });
    await warmUpPreviewBff(fetchMock);
    await warmUpPreviewBff(fetchMock); // already warmed -> no duplicate request
    expect(fetchMock).toHaveBeenCalledTimes(1);
    expect(fetchMock).toHaveBeenCalledWith(
      "/api/v1/health",
      expect.objectContaining({ method: "GET", credentials: "omit", cache: "no-store" }),
    );
  });

  it("retries once on cold-start failure then succeeds", async () => {
    const fetchMock = vi
      .fn()
      .mockRejectedValueOnce(new Error("connection closed"))
      .mockResolvedValueOnce({ ok: true, status: 200 });
    await warmUpPreviewBff(fetchMock, { maxAttempts: 2, timeoutMs: 1000 });
    expect(fetchMock).toHaveBeenCalledTimes(2);
  });

  it("deduplicates concurrent warm-up calls (single-flight)", async () => {
    let resolveFetch!: (val: unknown) => void;
    const fetchMock = vi.fn().mockReturnValue(
      new Promise((res) => {
        resolveFetch = res;
      }),
    );
    const p1 = warmUpPreviewBff(fetchMock);
    const p2 = warmUpPreviewBff(fetchMock);
    resolveFetch({ ok: true, status: 200 });
    await Promise.all([p1, p2]);
    expect(fetchMock).toHaveBeenCalledTimes(1);
  });

  it("stops cleanly after bounded max attempts without throwing", async () => {
    const fetchMock = vi.fn().mockRejectedValue(new Error("down"));
    await expect(
      warmUpPreviewBff(fetchMock, { maxAttempts: 2, timeoutMs: 1000 }),
    ).resolves.toBeUndefined();
    expect(fetchMock).toHaveBeenCalledTimes(2);
  });
});
