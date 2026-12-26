import React from "react";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { LoginForm, resolveSafeNextPath } from "@/components/auth/LoginForm";
import { LocaleProvider } from "@/components/i18n/LocaleProvider";

const pushMock = vi.fn();
const loginMock = vi.fn();
const refreshMock = vi.fn();

vi.mock("next/navigation", () => ({
  useRouter: () => ({ push: pushMock }),
}));

vi.mock("@/components/auth/AuthContext", () => ({
  useAuth: () => ({
    login: loginMock,
    refresh: refreshMock,
  }),
}));

function renderLoginForm() {
  return render(
    <LocaleProvider>
      <LoginForm />
    </LocaleProvider>
  );
}

describe("INQILAB-LAUNCH-06 safe login redirect", () => {
  beforeEach(() => {
    pushMock.mockReset();
    loginMock.mockReset();
    refreshMock.mockReset();
    window.history.replaceState({}, "", "/login");
  });

  describe("resolveSafeNextPath", () => {
    it("allows valid /workspace/inqilab path", () => {
      expect(resolveSafeNextPath("/workspace/inqilab")).toBe("/workspace/inqilab");
    });

    it("allows valid nested Inqilab route with query parameters", () => {
      expect(
        resolveSafeNextPath("/workspace/inqilab/assets/detail?id=42&tab=history")
      ).toBe("/workspace/inqilab/assets/detail?id=42&tab=history");
    });

    it("defaults to /erp when next is missing or empty", () => {
      expect(resolveSafeNextPath(null)).toBe("/erp");
      expect(resolveSafeNextPath(undefined)).toBe("/erp");
      expect(resolveSafeNextPath("")).toBe("/erp");
      expect(resolveSafeNextPath("   ")).toBe("/erp");
    });

    it("rejects external URLs", () => {
      expect(resolveSafeNextPath("https://evil.example/workspace/inqilab")).toBe("/erp");
      expect(resolveSafeNextPath("http://evil.example")).toBe("/erp");
    });

    it("rejects protocol-relative //evil.example URLs", () => {
      expect(resolveSafeNextPath("//evil.example")).toBe("/erp");
      expect(resolveSafeNextPath("//evil.example/workspace/inqilab")).toBe("/erp");
    });

    it("rejects unsafe paths", () => {
      expect(resolveSafeNextPath("javascript:alert(1)")).toBe("/erp");
      expect(resolveSafeNextPath("/\\evil.example")).toBe("/erp");
      expect(resolveSafeNextPath("/workspace\r\n/evil")).toBe("/erp");
      expect(resolveSafeNextPath("/login")).toBe("/erp");
      expect(resolveSafeNextPath("/login?next=/erp")).toBe("/erp");
    });
  });

  it("redirects to safe next query parameter after successful login", async () => {
    window.history.replaceState(
      {},
      "",
      "/login?next=%2Fworkspace%2Finqilab%2Fassets%2Fdetail%3Fid%3D9"
    );
    loginMock.mockResolvedValueOnce({
      authenticated: true,
      mfa: { required: false, verified: true },
    });

    renderLoginForm();
    fireEvent.change(screen.getByLabelText(/email/i), {
      target: { value: "user@inqilab.test" },
    });
    fireEvent.change(screen.getByLabelText(/password/i), {
      target: { value: "secret-pass" },
    });
    fireEvent.click(screen.getByRole("button", { name: /sign in/i }));

    await waitFor(() => {
      expect(pushMock).toHaveBeenCalledWith(
        "/workspace/inqilab/assets/detail?id=9"
      );
    });
  });

  it("falls back to /erp when next query parameter is unsafe", async () => {
    window.history.replaceState({}, "", "/login?next=//evil.example/phish");
    loginMock.mockResolvedValueOnce({
      authenticated: true,
      mfa: { required: false, verified: true },
    });

    renderLoginForm();
    fireEvent.change(screen.getByLabelText(/email/i), {
      target: { value: "user@inqilab.test" },
    });
    fireEvent.change(screen.getByLabelText(/password/i), {
      target: { value: "secret-pass" },
    });
    fireEvent.click(screen.getByRole("button", { name: /sign in/i }));

    await waitFor(() => {
      expect(pushMock).toHaveBeenCalledWith("/erp");
    });
  });
});
