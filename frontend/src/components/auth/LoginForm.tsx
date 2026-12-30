"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { KeyRound, ShieldCheck } from "lucide-react";
import { useAuth } from "@/components/auth/AuthContext";
import { useLocale } from "@/components/i18n/LocaleProvider";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import {
  Card,
  CardContent,
  CardDescription,
  CardFooter,
  CardHeader,
  CardTitle,
} from "@/components/ui/Card";
import { FormField, Input } from "@/components/ui/Input";
import { bffApi, BffApiError } from "@/lib/bff-client";
import { warmUpPreviewBff } from "@/lib/preview-warmup";

type AuthStep =
  | "credentials"
  | "mfa_verify"
  | "mfa_recover"
  | "mfa_enroll"
  | "mfa_recovery_codes";

const DEFAULT_POST_LOGIN_PATH = "/erp";

/**
 * Validate a post-login `next` redirect parameter to prevent open redirects.
 * Accepts only safe internal relative paths within this application.
 */
export function resolveSafeNextPath(rawNext: string | null | undefined): string {
  if (typeof rawNext !== "string") {
    return DEFAULT_POST_LOGIN_PATH;
  }
  const candidate = rawNext.trim();
  if (!candidate || !candidate.startsWith("/") || candidate.startsWith("//")) {
    return DEFAULT_POST_LOGIN_PATH;
  }
  if (candidate.includes("\\") || /[\u0000-\u001f\u007f]/.test(candidate)) {
    return DEFAULT_POST_LOGIN_PATH;
  }
  try {
    const sentinelOrigin = "https://app.invalid";
    const parsed = new URL(candidate, sentinelOrigin);
    if (parsed.origin !== sentinelOrigin) {
      return DEFAULT_POST_LOGIN_PATH;
    }
    if (
      !parsed.pathname.startsWith("/") ||
      parsed.pathname.startsWith("//") ||
      parsed.pathname.includes("\\") ||
      parsed.pathname === "/login" ||
      parsed.pathname.startsWith("/login/")
    ) {
      return DEFAULT_POST_LOGIN_PATH;
    }
    return `${parsed.pathname}${parsed.search}${parsed.hash}`;
  } catch {
    return DEFAULT_POST_LOGIN_PATH;
  }
}

function getPostLoginRedirectTarget(): string {
  if (typeof window === "undefined") {
    return DEFAULT_POST_LOGIN_PATH;
  }
  const params = new URLSearchParams(window.location.search);
  return resolveSafeNextPath(params.get("next"));
}

export function LoginForm() {
  const router = useRouter();
  useEffect(() => {
    void warmUpPreviewBff();
  }, []);
  const { login, refresh } = useAuth();
  const { t } = useLocale();
  const [step, setStep] = useState<AuthStep>("credentials");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [mfaCode, setMfaCode] = useState("");
  const [recoveryCode, setRecoveryCode] = useState("");
  const [enrollUri, setEnrollUri] = useState("");
  const [enrollSecret, setEnrollSecret] = useState("");
  const [issuedRecoveryCodes, setIssuedRecoveryCodes] = useState<string[]>([]);
  const [errors, setErrors] = useState<{
    email?: string;
    password?: string;
    mfa?: string;
    server?: string;
  }>({});
  const [submitting, setSubmitting] = useState(false);

  const handleCredentialsSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    const nextErrors: { email?: string; password?: string } = {};
    if (!email.trim() || !email.includes("@")) {
      nextErrors.email = t("auth.invalidEmail");
    }
    if (password.length < 1) {
      nextErrors.password = t("auth.passwordRequired");
    }
    setErrors(nextErrors);
    if (Object.keys(nextErrors).length > 0) {
      return;
    }

    setSubmitting(true);
    try {
      const session = await login(email.trim(), password);
      if (session.mfa?.required && !session.mfa.verified) {
        if (session.mfa.enrolled === false) {
          const enroll = await bffApi.mfaEnroll();
          setEnrollUri(enroll.otpauth_uri);
          setEnrollSecret(enroll.secret);
          setStep("mfa_enroll");
        } else {
          setStep("mfa_verify");
        }
        return;
      }
      router.push(getPostLoginRedirectTarget());
    } catch (err) {
      if (err instanceof BffApiError) {
        setErrors({ server: err.message });
      } else {
        setErrors({ server: "Unable to reach authentication service." });
      }
    } finally {
      setSubmitting(false);
    }
  };

  const handleMfaVerify = async (e: React.FormEvent) => {
    e.preventDefault();
    const code = mfaCode.trim();
    if (!/^\d{6}$/.test(code)) {
      setErrors({ mfa: "Enter a valid 6-digit authenticator code." });
      return;
    }
    setErrors({});
    setSubmitting(true);
    try {
      await bffApi.mfaVerify(code);
      await refresh();
      router.push(getPostLoginRedirectTarget());
    } catch (err) {
      setErrors({
        server:
          err instanceof BffApiError
            ? err.message
            : "MFA verification failed.",
      });
    } finally {
      setSubmitting(false);
    }
  };

  const handleMfaRecover = async (e: React.FormEvent) => {
    e.preventDefault();
    const code = recoveryCode.trim();
    if (!code) {
      setErrors({ mfa: "Enter a backup recovery code." });
      return;
    }
    setErrors({});
    setSubmitting(true);
    try {
      await bffApi.mfaRecover(code);
      await refresh();
      router.push(getPostLoginRedirectTarget());
    } catch (err) {
      setErrors({
        server:
          err instanceof BffApiError
            ? err.message
            : "Recovery code verification failed.",
      });
    } finally {
      setSubmitting(false);
    }
  };

  const handleMfaEnrollConfirm = async (e: React.FormEvent) => {
    e.preventDefault();
    const code = mfaCode.trim();
    if (!/^\d{6}$/.test(code)) {
      setErrors({ mfa: "Enter the 6-digit code from your authenticator app." });
      return;
    }
    setErrors({});
    setSubmitting(true);
    try {
      const res = await bffApi.mfaEnrollConfirm(code);
      setIssuedRecoveryCodes(res.recovery_codes);
      setEnrollSecret("");
      setMfaCode("");
      await refresh();
      setStep("mfa_recovery_codes");
    } catch (err) {
      setErrors({
        server:
          err instanceof BffApiError
            ? err.message
            : "MFA enrollment confirmation failed.",
      });
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <Card className="w-full max-w-md">
      <CardHeader className="space-y-2">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2">
            <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-teal-600 text-sm font-bold text-white">
              E
            </div>
            <span className="text-base font-semibold text-slate-900 dark:text-slate-100">
              Erasyntech ERP
            </span>
          </div>
          <Badge tone="info">{t("auth.bffBadge")}</Badge>
        </div>
        <CardTitle className="pt-2 text-xl">
          {step === "credentials"
            ? t("auth.signInTitle")
            : step === "mfa_enroll"
              ? "Set up two-factor authentication"
              : step === "mfa_recovery_codes"
                ? "Save your recovery codes"
                : "Two-factor verification"}
        </CardTitle>
        <CardDescription>
          {step === "credentials"
            ? t("auth.signInDesc")
            : step === "mfa_enroll"
              ? "Scan or enter the setup key in your authenticator app, then confirm with a 6-digit code."
              : step === "mfa_recovery_codes"
                ? "Store these one-time recovery codes in a safe place. They will not be shown again."
                : "Enter your authenticator code or a backup recovery code to continue."}
        </CardDescription>
      </CardHeader>

      {step === "credentials" && (
        <form onSubmit={handleCredentialsSubmit} noValidate>
          <CardContent className="space-y-4">
            {errors.server && (
              <div
                role="alert"
                className="rounded-lg border border-red-200 bg-red-50 p-3 text-xs text-red-800 dark:border-red-900/60 dark:bg-red-950/40 dark:text-red-200"
              >
                {errors.server}
              </div>
            )}

            <FormField
              id="login-email"
              label="Work Email"
              required
              error={errors.email}
            >
              <Input
                id="login-email"
                type="email"
                autoComplete="email"
                placeholder="admin@erasyntech.local"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                hasError={Boolean(errors.email)}
              />
            </FormField>

            <FormField
              id="login-password"
              label="Password"
              required
              error={errors.password}
            >
              <Input
                id="login-password"
                type="password"
                autoComplete="current-password"
                placeholder="••••••••"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                hasError={Boolean(errors.password)}
              />
            </FormField>

            <div className="flex items-center justify-between text-xs">
              <span className="flex items-center gap-1.5 text-slate-500 dark:text-slate-400">
                <ShieldCheck
                  className="h-3.5 w-3.5 text-teal-600"
                  aria-hidden="true"
                />
                Server-side tenant isolation
              </span>
              <Link
                href="/forgot-password"
                className="font-medium text-teal-700 hover:underline dark:text-teal-400"
              >
                Forgot password?
              </Link>
            </div>
          </CardContent>

          <CardFooter className="flex flex-col gap-3">
            <Button type="submit" className="w-full" isLoading={submitting}>
              Sign in
            </Button>
            <div className="flex w-full items-center justify-between text-xs text-slate-500 dark:text-slate-400">
              <Link
                href="/erp"
                className="hover:text-slate-800 dark:hover:text-slate-200"
              >
                Open ERP Workspace
              </Link>
              <Link
                href="/register"
                className="font-medium text-teal-700 hover:underline dark:text-teal-400"
              >
                Create organization
              </Link>
            </div>
          </CardFooter>
        </form>
      )}

      {step === "mfa_verify" && (
        <form onSubmit={handleMfaVerify} noValidate>
          <CardContent className="space-y-4">
            {errors.server && (
              <div
                role="alert"
                className="rounded-lg border border-red-200 bg-red-50 p-3 text-xs text-red-800 dark:border-red-900/60 dark:bg-red-950/40 dark:text-red-200"
              >
                {errors.server}
              </div>
            )}
            <FormField
              id="mfa-code"
              label="Authenticator Code"
              required
              error={errors.mfa}
            >
              <Input
                id="mfa-code"
                inputMode="numeric"
                autoComplete="one-time-code"
                placeholder="123456"
                value={mfaCode}
                onChange={(e) => setMfaCode(e.target.value)}
                hasError={Boolean(errors.mfa)}
              />
            </FormField>
          </CardContent>
          <CardFooter className="flex flex-col gap-3">
            <Button type="submit" className="w-full" isLoading={submitting}>
              Verify Code
            </Button>
            <button
              type="button"
              onClick={() => {
                setErrors({});
                setStep("mfa_recover");
              }}
              className="text-xs font-medium text-teal-700 hover:underline dark:text-teal-400 cursor-pointer"
            >
              Use a backup recovery code
            </button>
          </CardFooter>
        </form>
      )}

      {step === "mfa_recover" && (
        <form onSubmit={handleMfaRecover} noValidate>
          <CardContent className="space-y-4">
            {errors.server && (
              <div
                role="alert"
                className="rounded-lg border border-red-200 bg-red-50 p-3 text-xs text-red-800 dark:border-red-900/60 dark:bg-red-950/40 dark:text-red-200"
              >
                {errors.server}
              </div>
            )}
            <FormField
              id="mfa-recovery-code"
              label="Backup Recovery Code"
              required
              error={errors.mfa}
            >
              <Input
                id="mfa-recovery-code"
                autoComplete="off"
                placeholder="XXXX-XXXX"
                value={recoveryCode}
                onChange={(e) => setRecoveryCode(e.target.value)}
                hasError={Boolean(errors.mfa)}
              />
            </FormField>
          </CardContent>
          <CardFooter className="flex flex-col gap-3">
            <Button type="submit" className="w-full" isLoading={submitting}>
              Verify Recovery Code
            </Button>
            <button
              type="button"
              onClick={() => {
                setErrors({});
                setStep("mfa_verify");
              }}
              className="text-xs font-medium text-teal-700 hover:underline dark:text-teal-400 cursor-pointer"
            >
              Back to authenticator code
            </button>
          </CardFooter>
        </form>
      )}

      {step === "mfa_enroll" && (
        <form onSubmit={handleMfaEnrollConfirm} noValidate>
          <CardContent className="space-y-4 text-xs">
            {errors.server && (
              <div
                role="alert"
                className="rounded-lg border border-red-200 bg-red-50 p-3 text-red-800 dark:border-red-900/60 dark:bg-red-950/40 dark:text-red-200"
              >
                {errors.server}
              </div>
            )}
            <div className="rounded-lg border border-slate-200 bg-slate-50 p-3 dark:border-slate-800 dark:bg-slate-950/60">
              <p className="font-semibold text-slate-800 dark:text-slate-200">
                Authenticator Setup Key
              </p>
              <p className="mt-1 break-all font-mono text-[11px] text-slate-600 dark:text-slate-400">
                {enrollSecret}
              </p>
              {enrollUri && (
                <p className="mt-2 text-[11px] text-slate-500">
                  Account URI prepared for TOTP authenticator apps.
                </p>
              )}
            </div>
            <FormField
              id="mfa-enroll-code"
              label="Confirm 6-Digit Code"
              required
              error={errors.mfa}
            >
              <Input
                id="mfa-enroll-code"
                inputMode="numeric"
                autoComplete="one-time-code"
                placeholder="123456"
                value={mfaCode}
                onChange={(e) => setMfaCode(e.target.value)}
                hasError={Boolean(errors.mfa)}
              />
            </FormField>
          </CardContent>
          <CardFooter>
            <Button type="submit" className="w-full" isLoading={submitting}>
              Confirm & Enable MFA
            </Button>
          </CardFooter>
        </form>
      )}

      {step === "mfa_recovery_codes" && (
        <>
          <CardContent className="space-y-3 text-xs">
            <div className="flex items-center gap-2 font-semibold text-slate-800 dark:text-slate-200">
              <KeyRound className="h-4 w-4 text-teal-600" aria-hidden="true" />
              <span>One-time backup recovery codes</span>
            </div>
            <ul className="grid grid-cols-2 gap-2 rounded-lg border border-slate-200 bg-slate-50 p-3 font-mono text-xs dark:border-slate-800 dark:bg-slate-950/60">
              {issuedRecoveryCodes.map((code) => (
                <li key={code}>{code}</li>
              ))}
            </ul>
          </CardContent>
          <CardFooter>
            <Button
              type="button"
              className="w-full"
              onClick={() => router.push(getPostLoginRedirectTarget())}
            >
              Continue to ERP Workspace
            </Button>
          </CardFooter>
        </>
      )}
    </Card>
  );
}
