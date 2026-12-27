import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { bffApi, bffFetch, clearCachedCsrfToken } from "@/lib/bff-client";

function jsonResponse(body: unknown, status = 200): Response {
  return new Response(JSON.stringify(body), {
    status,
    headers: { "Content-Type": "application/json" },
  });
}

function getHeader(init: RequestInit | undefined, name: string): string | null {
  if (!init?.headers) return null;
  return new Headers(init.headers).get(name);
}

describe("INQILAB-LAUNCH-04 cross-origin CSRF token handling", () => {
  const fetchMock = vi.fn<typeof fetch>();

  beforeEach(() => {
    clearCachedCsrfToken();
    document.cookie = "erasyntech_csrf=; max-age=0; path=/";
    fetchMock.mockReset();
    vi.stubGlobal("fetch", fetchMock);
    vi.stubEnv("NEXT_PUBLIC_BFF_URL", "https://bff.example.onrender.com");
  });

  afterEach(() => {
    clearCachedCsrfToken();
    vi.unstubAllEnvs();
    vi.unstubAllGlobals();
  });

  it("caches csrf_token from login response without breaking response body", async () => {
    const loginPayload = {
      authenticated: true,
      user: { subject: "u@example.com", display_name: "U", role: "inqilab_manager", permissions: [] },
      context: { tenant_id: "t1", company_id: 1, allowed_company_ids: [1] },
      csrf_token: "csrf-from-login-123",
    };
    fetchMock.mockResolvedValueOnce(jsonResponse(loginPayload));

    const result = await bffApi.login("u@example.com", "pw");
    expect(result).toEqual(loginPayload);

    // Subsequent cross-origin POST sends cached token even with empty document.cookie
    fetchMock.mockResolvedValueOnce(jsonResponse({ ok: true }));
    await bffFetch("/api/v1/assets", { method: "POST", body: JSON.stringify({ name: "Cam" }) });

    const [, postInit] = fetchMock.mock.calls[1]!;
    expect(getHeader(postInit, "X-CSRF-Token")).toBe("csrf-from-login-123");
    expect(postInit?.credentials).toBe("include");
  });

  it("refreshes cached csrf_token from /api/v1/auth/me", async () => {
    fetchMock.mockResolvedValueOnce(jsonResponse({ authenticated: true, csrf_token: "csrf-initial" }));
    await bffApi.login("u@example.com", "pw");

    fetchMock.mockResolvedValueOnce(jsonResponse({ authenticated: true, csrf_token: "csrf-refreshed-456" }));
    await bffApi.me();

    fetchMock.mockResolvedValueOnce(jsonResponse({ ok: true }));
    await bffFetch("/api/v1/assets/1", { method: "PATCH", body: JSON.stringify({ name: "Updated" }) });

    const [, patchInit] = fetchMock.mock.calls[2]!;
    expect(getHeader(patchInit, "X-CSRF-Token")).toBe("csrf-refreshed-456");
  });

  it("sends X-CSRF-Token on cross-origin POST, PATCH, and DELETE requests", async () => {
    fetchMock.mockResolvedValueOnce(jsonResponse({ authenticated: true, csrf_token: "csrf-mut-789" }));
    await bffApi.login("u@example.com", "pw");

    for (const method of ["POST", "PATCH", "DELETE"] as const) {
      fetchMock.mockResolvedValueOnce(jsonResponse({ ok: true }));
      await bffFetch("/api/v1/assets/9", { method });
      const lastCall = fetchMock.mock.calls[fetchMock.mock.calls.length - 1]!;
      expect(lastCall[0]).toBe("https://bff.example.onrender.com/api/v1/assets/9");
      expect(getHeader(lastCall[1], "X-CSRF-Token")).toBe("csrf-mut-789");
    }
  });

  it("falls back to same-origin document.cookie when cache is empty", async () => {
    document.cookie = "erasyntech_csrf=cookie-fallback-token; path=/";
    fetchMock.mockResolvedValueOnce(jsonResponse({ ok: true }));

    await bffFetch("/api/v1/context/company", {
      method: "POST",
      body: JSON.stringify({ company_id: 1 }),
    });

    const [, init] = fetchMock.mock.calls[0]!;
    expect(getHeader(init, "X-CSRF-Token")).toBe("cookie-fallback-token");
  });

  it("clears cached csrf_token after logout", async () => {
    fetchMock.mockResolvedValueOnce(jsonResponse({ authenticated: true, csrf_token: "csrf-logout-test" }));
    await bffApi.login("u@example.com", "pw");

    fetchMock.mockResolvedValueOnce(jsonResponse({ logged_out: true }));
    await bffApi.logout();
    const [, logoutInit] = fetchMock.mock.calls[1]!;
    expect(getHeader(logoutInit, "X-CSRF-Token")).toBe("csrf-logout-test");

    fetchMock.mockResolvedValueOnce(jsonResponse({ ok: true }));
    await bffFetch("/api/v1/assets", { method: "POST" });
    const [, afterLogoutInit] = fetchMock.mock.calls[2]!;
    expect(getHeader(afterLogoutInit, "X-CSRF-Token")).toBeNull();
  });

  it("handles non-JSON and 204 responses safely without breaking bffFetch", async () => {
    fetchMock.mockResolvedValueOnce(
      new Response("plain ok", { status: 200, headers: { "Content-Type": "text/plain" } })
    );
    const textRes = await bffFetch<string>("/api/v1/ping");
    expect(textRes).toBe("plain ok");

    fetchMock.mockResolvedValueOnce(new Response(null, { status: 204 }));
    const emptyRes = await bffFetch<undefined>("/api/v1/noop", { method: "DELETE" });
    expect(emptyRes).toBeUndefined();

    fetchMock.mockResolvedValueOnce(
      new Response("not-json", { status: 200, headers: { "Content-Type": "application/json" } })
    );
    const badJsonRes = await bffFetch<undefined>("/api/v1/bad");
    expect(badJsonRes).toBeUndefined();
  });

  it("refreshes cached csrf_token after MFA enroll/confirm, verify, and recover", async () => {
    fetchMock.mockResolvedValueOnce(jsonResponse({ authenticated: true, csrf_token: "csrf-pre-mfa" }));
    await bffApi.login("u@example.com", "pw");

    fetchMock.mockResolvedValueOnce(
      jsonResponse({ mfa_verified: true, recovery_codes: ["AAAA-BBBB"], csrf_token: "csrf-after-confirm" })
    );
    await bffApi.mfaEnrollConfirm("123456");

    fetchMock.mockResolvedValueOnce(jsonResponse({ ok: true }));
    await bffFetch("/api/v1/admin/cms/pages", { method: "POST" });
    expect(getHeader(fetchMock.mock.calls[2]![1], "X-CSRF-Token")).toBe("csrf-after-confirm");

    fetchMock.mockResolvedValueOnce(jsonResponse({ mfa_verified: true, csrf_token: "csrf-after-verify" }));
    await bffApi.mfaVerify("654321");

    fetchMock.mockResolvedValueOnce(jsonResponse({ ok: true }));
    await bffFetch("/api/v1/admin/cms/pages", { method: "POST" });
    expect(getHeader(fetchMock.mock.calls[4]![1], "X-CSRF-Token")).toBe("csrf-after-verify");

    fetchMock.mockResolvedValueOnce(
      jsonResponse({ mfa_verified: true, remaining_recovery_codes: 7, csrf_token: "csrf-after-recover" })
    );
    await bffApi.mfaRecover("AAAA-BBBB");

    fetchMock.mockResolvedValueOnce(jsonResponse({ ok: true }));
    await bffFetch("/api/v1/admin/cms/pages", { method: "POST" });
    expect(getHeader(fetchMock.mock.calls[6]![1], "X-CSRF-Token")).toBe("csrf-after-recover");
  });
});
