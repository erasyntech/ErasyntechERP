"use client";

import React, { useCallback, useEffect, useState } from "react";
import { RefreshCw } from "lucide-react";

interface AuthenticatedSvgImageProps {
  url: string;
  alt: string;
  className?: string;
}

export function AuthenticatedSvgImage({
  url,
  alt,
  className = "h-36 w-36",
}: AuthenticatedSvgImageProps) {
  const [blobUrl, setBlobUrl] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [attempt, setAttempt] = useState(0);

  const retry = useCallback(() => {
    setAttempt((n) => n + 1);
  }, []);

  useEffect(() => {
    let active = true;
    let currentObjectUrl: string | null = null;
    const controller = new AbortController();

    async function loadSvg() {
      setLoading(true);
      setError(null);
      setBlobUrl(null);
      try {
        const res = await fetch(url, {
          method: "GET",
          credentials: "include",
          signal: controller.signal,
        });
        if (!res.ok) {
          if (res.status === 401 || res.status === 403) {
            throw new Error(`Authentication required (${res.status}).`);
          }
          throw new Error(`Failed to load image (${res.status}).`);
        }
        const contentType = (res.headers.get("content-type") ?? "").toLowerCase();
        if (!contentType.includes("image/svg+xml")) {
          throw new Error("Unexpected response type (expected SVG).");
        }
        const blob = await res.blob();
        if (!active) return;
        currentObjectUrl = URL.createObjectURL(blob);
        setBlobUrl(currentObjectUrl);
      } catch (err) {
        if (!active) return;
        if (err instanceof DOMException && err.name === "AbortError") return;
        setError(err instanceof Error ? err.message : "Failed to load SVG.");
      } finally {
        if (active) setLoading(false);
      }
    }

    void loadSvg();

    return () => {
      active = false;
      controller.abort();
      if (currentObjectUrl) {
        URL.revokeObjectURL(currentObjectUrl);
      }
    };
  }, [url, attempt]);

  if (loading) {
    return (
      <div
        className={`flex items-center justify-center rounded border border-dashed border-[#D1D5DB] bg-[#F9FAFB] text-xs text-[#6B7280] ${className}`}
        role="status"
      >
        Loading...
      </div>
    );
  }

  if (error || !blobUrl) {
    return (
      <div
        className={`flex flex-col items-center justify-center gap-2 rounded border border-red-200 bg-red-50 p-3 text-center text-xs text-red-700 ${className}`}
        role="alert"
      >
        <span>{error ?? "Unable to display SVG."}</span>
        <button
          type="button"
          onClick={retry}
          className="inline-flex items-center gap-1 rounded border border-red-300 bg-white px-2 py-1 text-[11px] font-medium text-red-700 hover:bg-red-100"
        >
          <RefreshCw className="h-3 w-3" aria-hidden="true" />
          Retry
        </button>
      </div>
    );
  }

  return (
    // eslint-disable-next-line @next/next/no-img-element
    <img src={blobUrl} alt={alt} className={className} />
  );
}
