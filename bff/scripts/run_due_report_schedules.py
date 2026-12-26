"""Externally-triggered scheduled report runner for Erasyntech BFF.

Compatible with Render Cron Jobs, GitHub Actions scheduled workflows, or
operator cron. No autonomous in-process cron thread runs on free-tier web workers.

Required environment variables (never hardcode secrets):
  ERASYNTECH_BFF_URL         e.g. https://erasyntech-bff.onrender.com
  ERASYNTECH_SESSION_COOKIE  Value of the authenticated session cookie
  ERASYNTECH_CSRF_TOKEN      Matching X-CSRF-Token value
"""

from __future__ import annotations

import os
import sys

import httpx


def main() -> int:
    base_url = os.environ.get("ERASYNTECH_BFF_URL", "").rstrip("/")
    session_cookie = os.environ.get("ERASYNTECH_SESSION_COOKIE", "")
    csrf_token = os.environ.get("ERASYNTECH_CSRF_TOKEN", "")
    if not base_url or not session_cookie or not csrf_token:
        print(
            "ERROR: ERASYNTECH_BFF_URL, ERASYNTECH_SESSION_COOKIE, and ERASYNTECH_CSRF_TOKEN are required.",
            file=sys.stderr,
        )
        return 2

    url = f"{base_url}/api/v1/reports/schedules/run-due"
    headers = {
        "X-CSRF-Token": csrf_token,
        "Cookie": f"erasyntech_session={session_cookie}; erasyntech_csrf={csrf_token}",
    }
    with httpx.Client(timeout=60.0) as client:
        resp = client.post(url, headers=headers)
    print(f"STATUS={resp.status_code}")
    print(resp.text)
    return 0 if resp.is_success else 1


if __name__ == "__main__":
    raise SystemExit(main())
