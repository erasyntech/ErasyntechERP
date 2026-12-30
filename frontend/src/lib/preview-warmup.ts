/**
 * Non-blocking, single-flight Preview BFF warm-up helper.
 *
 * Calls GET /api/v1/health with bounded retries and timeout when the login
 * page loads so Render free-tier containers wake before the user submits
 * POST /api/v1/auth/login. Never retries POST /api/v1/auth/login.
 */

const WARMUP_URL = "/api/v1/health";
const MAX_ATTEMPTS = 2;
const ATTEMPT_TIMEOUT_MS = 10_000;

let inFlight: Promise<void> | null = null;
let warmed = false;

export function _resetPreviewWarmupForTests(): void {
  inFlight = null;
  warmed = false;
}

export function warmUpPreviewBff(
  fetchImpl: typeof fetch = fetch,
  {
    maxAttempts = MAX_ATTEMPTS,
    timeoutMs = ATTEMPT_TIMEOUT_MS,
  }: { maxAttempts?: number; timeoutMs?: number } = {},
): Promise<void> {
  if (warmed) return Promise.resolve();
  if (inFlight) return inFlight;

  inFlight = (async () => {
    for (let attempt = 1; attempt <= maxAttempts; attempt++) {
      const controller = new AbortController();
      const timer = setTimeout(() => controller.abort(), timeoutMs);
      try {
        const res = await fetchImpl(WARMUP_URL, {
          method: "GET",
          credentials: "omit",
          cache: "no-store",
          signal: controller.signal,
        });
        if (res.ok) {
          warmed = true;
          return;
        }
      } catch {
        // Silently ignore cold-start errors; login UI must never be blocked.
      } finally {
        clearTimeout(timer);
      }
    }
  })().finally(() => {
    inFlight = null;
  });

  return inFlight;
}
