"use client";

import React, { useState } from "react";
import Link from "next/link";
import { ArrowLeft } from "lucide-react";
import { PageHeader } from "@/components/layout/PageHeader";
import { Button } from "@/components/ui/Button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/Card";
import { DemoBanner } from "@/components/ui/DemoBanner";
import { FormField, Input } from "@/components/ui/Input";
import { Select, Textarea } from "@/components/ui/Select";
import {
  MARKETPLACE_MODULES,
  TARGET_INDUSTRIES,
  type CustomServiceRequest,
} from "@/lib/demo-data";

export default function RequestSolutionPage() {
  const [title, setTitle] = useState("");
  const [industry, setIndustry] = useState(
    TARGET_INDUSTRIES[0]?.name ?? "Manufacturing"
  );
  const [targetModule, setTargetModule] = useState(
    MARKETPLACE_MODULES[0]?.name ?? "Inventory Management"
  );
  const [priority, setPriority] =
    useState<CustomServiceRequest["priority"]>("Standard");
  const [requirements, setRequirements] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [validatedPreview, setValidatedPreview] = useState(false);

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!title.trim() || !requirements.trim()) {
      setError("Please provide both a solution name and business requirements.");
      setValidatedPreview(false);
      return;
    }
    setError(null);
    setValidatedPreview(true);
  };

  return (
    <div className="space-y-6">
      <PageHeader
        title="Request a Solution"
        description="Describe the custom ERP feature or workflow your organization needs."
        breadcrumbs={[
          { label: "ERP Workspace", href: "/erp" },
          { label: "Custom Solutions", href: "/services" },
          { label: "Request a Solution" },
        ]}
        actions={
          <Link href="/services">
            <Button variant="outline" size="sm">
              <ArrowLeft className="h-3.5 w-3.5" aria-hidden="true" />
              Back to Custom Solutions
            </Button>
          </Link>
        }
      />

      <DemoBanner
        title="Demo Intake Form"
        description="This form validates your input in the browser. Custom solution submission is not yet connected to a live backend service."
      />

      <Card className="max-w-3xl">
        <CardHeader>
          <CardTitle className="text-base">Solution Details</CardTitle>
        </CardHeader>
        <CardContent>
          <form onSubmit={handleSubmit} className="space-y-4" noValidate>
            {error && (
              <p
                role="alert"
                className="rounded-lg border border-red-200 bg-red-50 p-3 text-xs text-red-700 dark:border-red-900 dark:bg-red-950/40 dark:text-red-300"
              >
                {error}
              </p>
            )}

            {validatedPreview && (
              <div
                role="status"
                className="rounded-lg border border-amber-200 bg-amber-50 p-3 text-xs text-amber-900 dark:border-amber-900/60 dark:bg-amber-950/40 dark:text-amber-200"
              >
                <strong>Preview Notice:</strong> Your inputs passed client-side
                validation, but no real request was submitted because the
                Custom Solutions backend endpoint is not yet connected.
              </div>
            )}

            <FormField id="sol-title" label="Solution Name" required>
              <Input
                id="sol-title"
                value={title}
                onChange={(e) => setTitle(e.target.value)}
                placeholder="e.g. Custom Sales Commission Report"
              />
            </FormField>

            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
              <FormField id="sol-industry" label="Industry">
                <Select
                  id="sol-industry"
                  value={industry}
                  onChange={(e) => setIndustry(e.target.value)}
                >
                  {TARGET_INDUSTRIES.map((ind) => (
                    <option key={ind.id} value={ind.name}>
                      {ind.name}
                    </option>
                  ))}
                </Select>
              </FormField>

              <FormField id="sol-module" label="Related Area">
                <Select
                  id="sol-module"
                  value={targetModule}
                  onChange={(e) => setTargetModule(e.target.value)}
                >
                  {MARKETPLACE_MODULES.map((m) => (
                    <option key={m.slug} value={m.name}>
                      {m.name}
                    </option>
                  ))}
                </Select>
              </FormField>
            </div>

            <FormField id="sol-priority" label="Priority">
              <Select
                id="sol-priority"
                value={priority}
                onChange={(e) =>
                  setPriority(
                    e.target.value as CustomServiceRequest["priority"]
                  )
                }
              >
                <option value="Standard">Standard</option>
                <option value="High">High</option>
                <option value="Critical">Critical</option>
              </Select>
            </FormField>

            <FormField
              id="sol-req"
              label="Business Requirements"
              required
            >
              <Textarea
                id="sol-req"
                value={requirements}
                onChange={(e) => setRequirements(e.target.value)}
                placeholder="Explain what your team needs and the expected business outcome..."
              />
            </FormField>

            <div className="flex justify-end gap-2 pt-2">
              <Link href="/services">
                <Button variant="outline" size="sm">
                  Cancel
                </Button>
              </Link>
              <Button type="submit" size="sm">
                Validate Request (Demo)
              </Button>
            </div>
          </form>
        </CardContent>
      </Card>
    </div>
  );
}
