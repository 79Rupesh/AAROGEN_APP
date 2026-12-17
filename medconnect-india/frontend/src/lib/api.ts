"use client";

// Keep API calls same-origin in every browser environment. The Next.js rewrite
// forwards them server-side to API_INTERNAL_URL, which is intentionally not a
// NEXT_PUBLIC variable. This prevents LAN users from accidentally calling an
// API on their own 127.0.0.1.
export const API_BASE = "/api/v1";
export { endpoints } from "@/lib/api/endpoints";

const REQUEST_TIMEOUT_MS = 20_000;

export class ApiError extends Error {
  constructor(public readonly status: number, message: string) {
    super(message);
    this.name = "ApiError";
  }
}

export async function getApiErrorMessage(response: Response, fallback = "The request could not be completed.") {
  try {
    const payload: unknown = await response.json();
    if (payload && typeof payload === "object" && "detail" in payload) {
      const detail = (payload as { detail?: unknown }).detail;
      if (typeof detail === "string") return detail;
      if (Array.isArray(detail) && detail[0]?.msg) {
        const issue = detail[0];
        const field = Array.isArray(issue.loc) ? issue.loc.at(-1) : "";
        return [field, issue.msg].filter(Boolean).join(" – ");
      }
      if (detail && typeof detail === "object" && "message" in detail && typeof detail.message === "string") return detail.message;
    }
  } catch {
    // Some reverse-proxy failures are intentionally non-JSON.
  }
  if (response.status === 401) return "Your session has expired. Please log in again.";
  if (response.status >= 500) return "The server is temporarily unavailable. Please try again.";
  return fallback;
}

/**
 * Reads the non-HttpOnly CSRF double-submit cookie set by the backend.
 */
export function getCsrfToken(): string | null {
  if (typeof document === "undefined") return null;
  const match = document.cookie.match(/(?:^|;\s*)csrf_token=([^;]*)/);
  return match ? decodeURIComponent(match[1]) : null;
}

/**
 * Returns true when the browser currently holds a session CSRF indicator cookie.
 */
export function hasSessionCookie(): boolean {
  return Boolean(getCsrfToken());
}

/**
 * Clears the client-readable CSRF cookie when a session is ended or invalidated.
 */
export function clearCsrfCookie(): void {
  if (typeof document === "undefined") return;
  document.cookie = "csrf_token=; path=/; max-age=0; SameSite=Lax";
}

type RefreshResult = "refreshed" | "unauthorized" | "network_error";

let refreshPromise: Promise<RefreshResult> | null = null;
let isLoggingOut = false;
let onSessionExpiredCallback: (() => void) | null = null;

export function setLoggingOutState(value: boolean): void {
  isLoggingOut = value;
  if (value) {
    refreshPromise = null;
  }
}

export function setAuthSessionCallbacks(callbacks: { onSessionExpired?: () => void }): void {
  onSessionExpiredCallback = callbacks.onSessionExpired ?? null;
}

function isAuthLifecycleEndpoint(url: string): boolean {
  return (
    url.split("?")[0].endsWith("/auth/login") ||
    url.includes("/auth/register") ||
    url.includes("/auth/refresh") ||
    url.includes("/auth/logout")
  );
}

/**
 * Single-flight refresh lock: ensures concurrent 401 responses share one
 * POST /api/v1/auth/refresh request and never trigger token-rotation races.
 */
async function refreshAccessToken(): Promise<RefreshResult> {
  if (isLoggingOut || !hasSessionCookie()) {
    return "unauthorized";
  }
  if (refreshPromise) {
    return refreshPromise;
  }

  refreshPromise = (async (): Promise<RefreshResult> => {
    const refreshHeaders = new Headers();
    const csrf = getCsrfToken();
    if (csrf) {
      refreshHeaders.set("X-CSRF-Token", csrf);
    }

    const controller = new AbortController();
    const timeout = setTimeout(() => controller.abort(), REQUEST_TIMEOUT_MS);
    try {
      const refreshRes = await fetch(`${API_BASE}/auth/refresh`, {
        method: "POST",
        headers: refreshHeaders,
        credentials: "include",
        cache: "no-store",
        signal: controller.signal,
      });

      if (refreshRes.ok) {
        return "refreshed";
      }
      if (refreshRes.status === 401 || refreshRes.status === 403) {
        clearCsrfCookie();
        onSessionExpiredCallback?.();
        return "unauthorized";
      }
      return "network_error";
    } catch {
      return "network_error";
    } finally {
      clearTimeout(timeout);
      refreshPromise = null;
    }
  })();

  return refreshPromise;
}

/**
 * Authenticated fetch wrapper using HttpOnly cookies + X-CSRF-Token header.
 * Automatically attempts at most one single-flight cookie-based token refresh on HTTP 401.
 */
export async function apiFetch(
  pathOrUrl: string,
  options: RequestInit = {},
  _retried = false
): Promise<Response> {
  const url = new URL(pathOrUrl.startsWith("http") ? pathOrUrl : `${API_BASE}${pathOrUrl}`, window.location.origin);
  if (url.origin !== window.location.origin || !url.pathname.startsWith(API_BASE + "/")) {
    throw new ApiError(400, "Invalid API destination.");
  }
  const method = (options.method || "GET").toUpperCase();
  const headers = new Headers(options.headers || {});

  if (["POST", "PUT", "PATCH", "DELETE"].includes(method)) {
    const csrf = getCsrfToken();
    if (csrf && !headers.has("X-CSRF-Token")) {
      headers.set("X-CSRF-Token", csrf);
    }
  }

  const controller = new AbortController();
  const timeout = setTimeout(() => controller.abort(), REQUEST_TIMEOUT_MS);
  let res: Response;
  try {
    res = await fetch(url, {
      ...options,
      headers,
      credentials: "include",
      cache: "no-store",
      signal: options.signal ?? controller.signal,
    });
  } catch (error) {
    if (error instanceof DOMException && error.name === "AbortError") {
      throw new ApiError(0, "The request timed out. Please check your connection and try again.");
    }
    throw new ApiError(0, "Unable to connect to the server. Please check your connection and try again.");
  } finally {
    clearTimeout(timeout);
  }

  if (res.status === 403 && res.headers.get("X-Aarogen-Step-Up") === "required" && typeof window !== "undefined") {
    window.dispatchEvent(new Event("aarogen-step-up"));
  }

  if (
    res.status === 401 &&
    !_retried &&
    !isLoggingOut &&
    hasSessionCookie() &&
    !isAuthLifecycleEndpoint(url.pathname)
  ) {
    const refreshStatus = await refreshAccessToken();
    if (refreshStatus === "refreshed") {
      return apiFetch(pathOrUrl, options, true);
    }
    if (refreshStatus === "network_error") {
      throw new ApiError(503, "Unable to verify your session because the server is temporarily unreachable.");
    }
  }

  return res;
}
