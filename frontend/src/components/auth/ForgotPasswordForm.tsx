"use client";

import React, { useState } from "react";
import Link from "next/link";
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

export function ForgotPasswordForm() {
  const [email, setEmail] = useState("");
  const [error, setError] = useState<string | undefined>();
  const [submitted, setSubmitted] = useState(false);

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!email.trim() || !email.includes("@")) {
      setError("Enter a valid email address.");
      return;
    }
    setError(undefined);
    setSubmitted(true);
  };

  return (
    <Card className="w-full max-w-md">
      <CardHeader className="space-y-2">
        <div className="flex items-center gap-2">
          <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-teal-600 text-sm font-bold text-white">
            E
          </div>
          <span className="text-base font-semibold text-slate-900 dark:text-slate-100">
            Erasyntech ERP
          </span>
        </div>
        <CardTitle className="pt-2 text-xl">Reset your password</CardTitle>
        <CardDescription>
          Enter your work email address to request a password reset link.
        </CardDescription>
      </CardHeader>

      <form onSubmit={handleSubmit} noValidate>
        <CardContent className="space-y-4">
          {submitted && (
            <div
              role="status"
              className="rounded-lg border border-amber-200 bg-amber-50 p-3 text-xs text-amber-900 dark:border-amber-900/60 dark:bg-amber-950/40 dark:text-amber-200"
            >
              <strong>Demo Notice:</strong> Your email format is valid. Automated
              password-reset emails are not active in this preview environment.
            </div>
          )}

          <FormField
            id="reset-email"
            label="Account Email"
            required
            error={error}
          >
            <Input
              id="reset-email"
              type="email"
              autoComplete="email"
              placeholder="name@company.com"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              hasError={Boolean(error)}
            />
          </FormField>
        </CardContent>

        <CardFooter className="flex flex-col gap-3">
          <Button type="submit" className="w-full">
            Request Reset Link
          </Button>
          <Link
            href="/login"
            className="text-center text-xs font-medium text-teal-700 hover:underline dark:text-teal-400"
          >
            Back to Sign In
          </Link>
        </CardFooter>
      </form>
    </Card>
  );
}
