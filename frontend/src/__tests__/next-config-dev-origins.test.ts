import { describe, expect, it } from "vitest";
import nextConfig from "../../next.config";

describe("Next.js dev origin configuration", () => {
  it("allows 127.0.0.1 in allowedDevOrigins so client chunks hydrate", () => {
    expect(nextConfig.allowedDevOrigins).toContain("127.0.0.1");
  });
});
