"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { bffFetch } from "@/lib/bff-client";

export default function AcceptInvitationPage() {
  const [token, setToken] = useState<string>("");
  const [tokenChecked, setTokenChecked] = useState(false);
  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [accepted, setAccepted] = useState(false);

  useEffect(() => {
    if (typeof window === "undefined") return;
    const hash = window.location.hash || "";
    const params = new URLSearchParams(hash.startsWith("#") ? hash.slice(1) : hash);
    const extracted = params.get("token")?.trim() ?? "";
    // Remove token fragment from address bar/history immediately after reading.
    if (hash) {
      window.history.replaceState(null, "", window.location.pathname + window.location.search);
    }
    setToken(extracted);
    setTokenChecked(true);
  }, []);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    if (!token) {
      setError("Invalid or missing invitation link.");
      return;
    }
    if (password.length < 12) {
      setError("Password must be at least 12 characters long.");
      return;
    }
    if (password !== confirmPassword) {
      setError("Passwords do not match.");
      return;
    }
    setSubmitting(true);
    try {
      await bffFetch("/api/v1/inqilab/access/invitations/accept", {
        method: "POST",
        body: JSON.stringify({ token, password }),
      });
      setToken("");
      setPassword("");
      setConfirmPassword("");
      setAccepted(true);
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Unable to accept invitation. The link may be invalid or expired."
      );
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <main className="mx-auto flex min-h-[70vh] max-w-md flex-col justify-center px-4 py-12">
      <div className="rounded-xl border border-[#E5E7EB] bg-white p-6 shadow-sm">
        <h1 className="text-lg font-semibold text-[#111827]">Accept Erasyntech Invitation</h1>
        <p className="mt-1 text-sm text-[#6B7280]">
          Set your password to activate your account and sign in.
        </p>

        {accepted ? (
          <div className="mt-5 space-y-4">
            <div className="rounded-lg border border-emerald-200 bg-emerald-50 p-3 text-sm text-emerald-900">
              Your account has been activated. You can now sign in with your credentials.
            </div>
            <Link
              href="/login"
              className="block w-full rounded-lg bg-[#B91C1C] px-4 py-2 text-center text-sm font-medium text-white hover:bg-[#991B1B]"
            >
              Go to Sign In
            </Link>
          </div>
        ) : !tokenChecked ? (
          <p className="mt-5 text-sm text-[#6B7280]">Validating invitation link…</p>
        ) : !token ? (
          <div className="mt-5 rounded-lg border border-red-200 bg-red-50 p-3 text-sm text-red-900">
            This invitation link is missing a valid token or has already been opened.
          </div>
        ) : (
          <form onSubmit={(e) => void handleSubmit(e)} className="mt-5 space-y-4">
            {error && (
              <div className="rounded-lg border border-red-200 bg-red-50 p-3 text-sm text-red-900">
                {error}
              </div>
            )}
            <div className="space-y-1">
              <label htmlFor="invite-password" className="block text-xs font-medium text-[#374151]">
                New Password (minimum 12 characters)
              </label>
              <input
                id="invite-password"
                type="password"
                required
                minLength={12}
                autoComplete="new-password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                className="w-full rounded-lg border border-[#E5E7EB] px-3 py-2 text-sm"
              />
            </div>
            <div className="space-y-1">
              <label
                htmlFor="invite-password-confirm"
                className="block text-xs font-medium text-[#374151]"
              >
                Confirm Password
              </label>
              <input
                id="invite-password-confirm"
                type="password"
                required
                minLength={12}
                autoComplete="new-password"
                value={confirmPassword}
                onChange={(e) => setConfirmPassword(e.target.value)}
                className="w-full rounded-lg border border-[#E5E7EB] px-3 py-2 text-sm"
              />
            </div>
            <button
              type="submit"
              disabled={submitting}
              className="w-full rounded-lg bg-[#B91C1C] px-4 py-2 text-sm font-medium text-white hover:bg-[#991B1B] disabled:opacity-60"
            >
              {submitting ? "Activating Account…" : "Activate Account"}
            </button>
          </form>
        )}
      </div>
    </main>
  );
}
