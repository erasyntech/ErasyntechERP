"use client";

import React, { useState } from "react";
import { CheckCircle2, Clock, FileText, Plus } from "lucide-react";
import { PageHeader } from "@/components/layout/PageHeader";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/Card";
import { DemoBanner } from "@/components/ui/DemoBanner";
import { Dialog } from "@/components/ui/Dialog";
import { FormField, Input } from "@/components/ui/Input";
import { Select, Textarea } from "@/components/ui/Select";
import { StatCard } from "@/components/ui/StatCard";
import {
  INITIAL_CUSTOM_SERVICE_REQUESTS,
  MARKETPLACE_MODULES,
  TARGET_INDUSTRIES,
  type CustomServiceRequest,
} from "@/lib/demo-data";
import type { BreadcrumbItem } from "@/types/erp";

function statusTone(
  status: CustomServiceRequest["status"]
): "info" | "warning" | "success" | "neutral" {
  if (status === "Completed" || status === "Ready for review") return "success";
  if (status === "Quotation available") return "warning";
  if (status === "Development in progress") return "info";
  return "neutral";
}

export function CustomServicesView({
  breadcrumbs,
}: {
  breadcrumbs: readonly BreadcrumbItem[];
}) {
  const [requests, setRequests] = useState<CustomServiceRequest[]>([
    ...INITIAL_CUSTOM_SERVICE_REQUESTS,
  ]);
  const [selectedId, setSelectedId] = useState<string>(
    INITIAL_CUSTOM_SERVICE_REQUESTS[0]?.id ?? ""
  );
  const [modalOpen, setModalOpen] = useState(false);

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
  const [formError, setFormError] = useState<string | null>(null);

  const selectedRequest =
    requests.find((r) => r.id === selectedId) ?? requests[0];

  const awaitingQuoteCount = requests.filter(
    (r) =>
      r.status === "Requirements reviewed" || r.status === "Quotation available"
  ).length;
  const inProgressCount = requests.filter(
    (r) => r.status === "Development in progress" || r.status === "Ready for review"
  ).length;
  const completedCount = requests.filter((r) => r.status === "Completed").length;

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!title.trim() || !requirements.trim()) {
      setFormError("Please enter both a service name and business requirements.");
      return;
    }
    setFormError(null);
    const today = new Date().toISOString().slice(0, 10);
    const created: CustomServiceRequest = {
      id: `req-${Date.now()}`,
      title: title.trim(),
      shortDescription:
        requirements.trim().slice(0, 90) +
        (requirements.trim().length > 90 ? "..." : ""),
      industry,
      targetModule,
      requirements: requirements.trim(),
      priority,
      status: "Requirements reviewed",
      submittedAt: today,
      updatedAt: today,
      milestones: [
        { label: "Requirements reviewed", status: "In Progress" },
        { label: "Quotation available", status: "Pending" },
        { label: "Development in progress", status: "Pending" },
        { label: "Ready for review", status: "Pending" },
      ],
    };
    setRequests((prev) => [created, ...prev]);
    setSelectedId(created.id);
    setTitle("");
    setRequirements("");
    setModalOpen(false);
  };

  const handleApproveDemoQuotation = (reqId: string) => {
    setRequests((prev) =>
      prev.map((r) => {
        if (r.id !== reqId || !r.quotation) return r;
        return {
          ...r,
          status: "Development in progress",
          updatedAt: new Date().toISOString().slice(0, 10),
          quotation: {
            ...r.quotation,
            approvedDemo: true,
          },
          milestones: r.milestones?.map((m) =>
            m.label === "Development in progress"
              ? { ...m, status: "In Progress" }
              : m
          ),
        };
      })
    );
  };

  return (
    <div className="space-y-6">
      <PageHeader
        title="Custom Solutions"
        description="Request additional ERP features tailored to your business."
        breadcrumbs={breadcrumbs}
        actions={
          <Button size="sm" onClick={() => setModalOpen(true)}>
            <Plus className="h-3.5 w-3.5" aria-hidden="true" />
            Request a Service
          </Button>
        }
      />

      <DemoBanner
        title="Simulated Service & Quotation Preview"
        description="Requests, quotations, and delivery milestones shown here are demonstration data. No real quotation is issued and no payment is taken."
      />

      {/* Request Overview */}
      <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
        <StatCard
          label="Total Requests"
          value={requests.length}
          sublabel="Demo preview"
        />
        <StatCard
          label="Awaiting Quotation"
          value={awaitingQuoteCount}
          sublabel="Demo preview"
        />
        <StatCard
          label="In Progress"
          value={inProgressCount}
          sublabel="Demo preview"
        />
        <StatCard
          label="Completed"
          value={completedCount}
          sublabel="Demo preview"
        />
      </div>

      {/* Request List & Details */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
        <div className="space-y-3 lg:col-span-5">
          <h2 className="text-sm font-semibold text-slate-900 dark:text-slate-100">
            Your Requests
          </h2>
          {requests.map((req) => {
            const active = req.id === selectedRequest?.id;
            return (
              <button
                key={req.id}
                type="button"
                onClick={() => setSelectedId(req.id)}
                className={`w-full rounded-xl border p-4 text-left transition-colors cursor-pointer ${
                  active
                    ? "border-teal-600 bg-teal-50/50 dark:border-teal-500 dark:bg-teal-950/30"
                    : "border-slate-200 bg-white hover:border-slate-300 dark:border-slate-800 dark:bg-slate-900"
                }`}
              >
                <div className="flex items-start justify-between gap-2">
                  <p className="text-sm font-semibold text-slate-900 dark:text-white">
                    {req.title}
                  </p>
                  <Badge tone={statusTone(req.status)}>{req.status}</Badge>
                </div>
                <p className="mt-1 line-clamp-2 text-xs text-slate-600 dark:text-slate-400">
                  {req.shortDescription}
                </p>
                <div className="mt-3 flex items-center justify-between text-[11px] text-slate-500 dark:text-slate-400">
                  <span>Updated {req.updatedAt}</span>
                  <span className="font-medium text-teal-700 dark:text-teal-400">
                    View details →
                  </span>
                </div>
              </button>
            );
          })}
        </div>

        {selectedRequest && (
          <div className="lg:col-span-7">
            <Card>
              <CardHeader className="border-b border-slate-100 pb-4 dark:border-slate-800">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div>
                    <CardTitle className="text-base">
                      {selectedRequest.title}
                    </CardTitle>
                    <p className="mt-0.5 text-xs text-slate-500 dark:text-slate-400">
                      {selectedRequest.targetModule} · {selectedRequest.industry}
                    </p>
                  </div>
                  <Badge tone={statusTone(selectedRequest.status)}>
                    {selectedRequest.status}
                  </Badge>
                </div>
              </CardHeader>

              <CardContent className="space-y-6 pt-5 text-xs">
                <div>
                  <h3 className="font-semibold text-slate-800 dark:text-slate-200">
                    Business Requirements
                  </h3>
                  <p className="mt-1 leading-relaxed text-slate-600 dark:text-slate-400">
                    {selectedRequest.requirements}
                  </p>
                </div>

                {/* Quotation Summary */}
                {selectedRequest.quotation ? (
                  <div className="space-y-3 rounded-xl border border-slate-200 bg-slate-50 p-4 dark:border-slate-800 dark:bg-slate-950/60">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <span className="flex items-center gap-1.5 font-semibold text-slate-900 dark:text-white">
                        <FileText className="h-4 w-4 text-teal-600" />
                        Quotation Summary
                      </span>
                      <Badge tone="warning">
                        {selectedRequest.quotation.paymentStatus}
                      </Badge>
                    </div>

                    <p className="text-slate-600 dark:text-slate-400">
                      {selectedRequest.quotation.scopeSummary}
                    </p>

                    <div className="grid grid-cols-2 gap-4 border-y border-slate-200 py-3 dark:border-slate-800">
                      <div>
                        <span className="text-slate-500">Quoted Amount</span>
                        <p className="mt-0.5 text-sm font-bold text-slate-900 dark:text-white">
                          {selectedRequest.quotation.estimatedCostUsd}
                        </p>
                      </div>
                      <div>
                        <span className="text-slate-500">
                          Estimated Delivery
                        </span>
                        <p className="mt-0.5 text-sm font-bold text-slate-900 dark:text-white">
                          {selectedRequest.quotation.estimatedWeeks} weeks
                        </p>
                      </div>
                    </div>

                    <div>
                      <p className="font-medium text-slate-700 dark:text-slate-300">
                        Included Services
                      </p>
                      <ul className="mt-1.5 space-y-1 text-slate-600 dark:text-slate-400">
                        {selectedRequest.quotation.includedServices.map((s) => (
                          <li key={s} className="flex items-center gap-1.5">
                            <CheckCircle2 className="h-3.5 w-3.5 text-teal-600" />
                            <span>{s}</span>
                          </li>
                        ))}
                      </ul>
                    </div>

                    <div className="pt-1">
                      {selectedRequest.quotation.approvedDemo ? (
                        <Badge tone="success">
                          Quotation Approved (Demo — No Payment Taken)
                        </Badge>
                      ) : (
                        <Button
                          size="sm"
                          onClick={() =>
                            handleApproveDemoQuotation(selectedRequest.id)
                          }
                        >
                          Approve Quotation (Demo)
                        </Button>
                      )}
                    </div>
                  </div>
                ) : (
                  <div className="rounded-xl border border-dashed border-slate-200 p-4 text-slate-500 dark:border-slate-800">
                    Your requirements are being reviewed. A quotation will
                    appear here once prepared.
                  </div>
                )}

                {/* Visual Development Progress Timeline */}
                {selectedRequest.milestones && (
                  <div className="space-y-3">
                    <h3 className="font-semibold text-slate-800 dark:text-slate-200">
                      Development Progress
                    </h3>
                    <ol className="space-y-2">
                      {selectedRequest.milestones.map((m) => (
                        <li
                          key={m.label}
                          className="flex items-center justify-between rounded-lg border border-slate-200 px-3.5 py-2.5 dark:border-slate-800"
                        >
                          <span className="flex items-center gap-2 font-medium text-slate-800 dark:text-slate-200">
                            {m.status === "Completed" ? (
                              <CheckCircle2 className="h-4 w-4 text-emerald-600" />
                            ) : (
                              <Clock className="h-4 w-4 text-amber-500" />
                            )}
                            {m.label}
                          </span>
                          <Badge
                            tone={
                              m.status === "Completed"
                                ? "success"
                                : m.status === "In Progress"
                                  ? "info"
                                  : "neutral"
                            }
                          >
                            {m.status}
                          </Badge>
                        </li>
                      ))}
                    </ol>
                  </div>
                )}
              </CardContent>
            </Card>
          </div>
        )}
      </div>

      {/* Request a Service Modal */}
      <Dialog
        open={modalOpen}
        onClose={() => setModalOpen(false)}
        title="Request a Service (Demo)"
        description="Describe the custom ERP feature or workflow your business needs."
      >
        <form onSubmit={handleSubmit} className="space-y-4">
          {formError && (
            <p
              role="alert"
              className="rounded-lg border border-red-200 bg-red-50 p-2.5 text-xs text-red-700 dark:border-red-900 dark:bg-red-950/40 dark:text-red-300"
            >
              {formError}
            </p>
          )}
          <FormField id="csr-title" label="Service Name" required>
            <Input
              id="csr-title"
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              placeholder="e.g. Custom Sales Commission Report"
            />
          </FormField>
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
            <FormField id="csr-industry" label="Industry">
              <Select
                id="csr-industry"
                value={industry}
                onChange={(e) => setIndustry(e.target.value)}
              >
                {TARGET_INDUSTRIES.map((i) => (
                  <option key={i.id} value={i.name}>
                    {i.name}
                  </option>
                ))}
              </Select>
            </FormField>
            <FormField id="csr-module" label="Related Area">
              <Select
                id="csr-module"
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
          <FormField id="csr-priority" label="Priority">
            <Select
              id="csr-priority"
              value={priority}
              onChange={(e) =>
                setPriority(e.target.value as CustomServiceRequest["priority"])
              }
            >
              <option value="Standard">Standard</option>
              <option value="High">High</option>
              <option value="Critical">Critical</option>
            </Select>
          </FormField>
          <FormField
            id="csr-req"
            label="Business Requirements"
            required
          >
            <Textarea
              id="csr-req"
              value={requirements}
              onChange={(e) => setRequirements(e.target.value)}
              placeholder="Describe what your team needs and how it will be used..."
            />
          </FormField>
          <div className="flex justify-end gap-2">
            <Button
              variant="outline"
              size="sm"
              onClick={() => setModalOpen(false)}
            >
              Cancel
            </Button>
            <Button type="submit" size="sm">
              Submit Demo Request
            </Button>
          </div>
        </form>
      </Dialog>
    </div>
  );
}
