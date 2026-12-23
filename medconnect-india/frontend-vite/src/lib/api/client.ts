import { endpoints } from "./endpoints";

const API_BASE = "/api/v1";
export const phrSandboxEnabled = ["test", "lab002", "qa-final001"].includes(import.meta.env.MODE);

export class ApiError extends Error {
  public readonly status: number;
  public readonly detail: unknown;
  public readonly isAuthError: boolean;
  public readonly isPermissionError: boolean;
  public readonly isServerError: boolean;

  constructor(message: string, status: number, detail?: unknown) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.detail = detail;
    this.isAuthError = status === 401;
    this.isPermissionError = status === 403;
    this.isServerError = status >= 500;
  }
}

export function getCookie(name: string): string | null {
  if (typeof document === "undefined") return null;
  const escaped = name.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
  const match = document.cookie.match(new RegExp(`(?:^|; )${escaped}=([^;]*)`));
  return match ? decodeURIComponent(match[1]) : null;
}

export function hasSessionCookie(): boolean {
  return Boolean(getCookie("csrf_token"));
}

export function clearCsrfCookie(): void {
  if (typeof document === "undefined") return;
  document.cookie = "csrf_token=; path=/; max-age=0; SameSite=Lax";
}

let isLoggingOut = false;
let refreshPromise: Promise<boolean> | null = null;
let onSessionExpiredCallback: (() => void) | null = null;

export function setLoggingOutState(value: boolean): void {
  isLoggingOut = value;
  if (value) {
    refreshPromise = null;
  }
}

export function setSessionExpiredHandler(cb: (() => void) | null): void {
  onSessionExpiredCallback = cb;
}

async function performRefresh(): Promise<boolean> {
  if (isLoggingOut) return false;
  if (!refreshPromise) {
    refreshPromise = (async () => {
      try {
        const csrfToken = getCookie("csrf_token");
        const headers = new Headers();
        if (csrfToken) {
          headers.set("X-CSRF-Token", csrfToken);
        }
        const res = await fetch(`${API_BASE}${endpoints.auth.refresh}`, {
          method: "POST",
          headers,
          credentials: "include",
        });
        return res.ok;
      } catch {
        return false;
      } finally {
        refreshPromise = null;
      }
    })();
  }
  return refreshPromise;
}

export interface ApiFetchOptions extends RequestInit {
  skipRefresh?: boolean;
}

const AUTH_NO_REFRESH_PATHS = new Set<string>([
  endpoints.auth.login,
  endpoints.auth.register,
  endpoints.auth.refresh,
  endpoints.auth.logout,
]);

export function extractErrorMessage(detail: unknown, fallback: string): string {
  if (!detail) return fallback;
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail)) {
    const msgs = detail
      .map((d) =>
        typeof d === "object" && d !== null && "msg" in d ? String((d as { msg: unknown }).msg) : String(d)
      )
      .filter(Boolean);
    return msgs.length ? msgs.join("; ") : fallback;
  }
  if (typeof detail === "object") {
    const obj = detail as Record<string, unknown>;
    if (typeof obj.detail === "string") return obj.detail;
    if (typeof obj.message === "string") return obj.message;
  }
  return fallback;
}

export async function apiFetch<T>(path: string, options: ApiFetchOptions = {}): Promise<T> {
  const { skipRefresh = false, headers: customHeaders, body, ...rest } = options;
  const method = (rest.method || "GET").toUpperCase();

  const headers = new Headers(customHeaders);
  if (body && !(body instanceof FormData) && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }

  if (["POST", "PUT", "PATCH", "DELETE"].includes(method)) {
    const csrf = getCookie("csrf_token");
    if (csrf) {
      headers.set("X-CSRF-Token", csrf);
    }
  }

  const phr = path.startsWith("/phr/patients/");
  if (phr && !phrSandboxEnabled) throw new ApiError("PHR service unavailable in this build.", 501);
  const doRequest = () =>
    fetch(phr ? path : API_BASE + path, {
      ...rest,
      method,
      headers,
      body,
      credentials: "include",
    });

  let response = await doRequest();

  if (
    response.status === 401 &&
    !skipRefresh &&
    !isLoggingOut &&
    !AUTH_NO_REFRESH_PATHS.has(path)
  ) {
    const refreshed = await performRefresh();
    if (refreshed) {
      const updatedCsrf = getCookie("csrf_token");
      if (updatedCsrf && ["POST", "PUT", "PATCH", "DELETE"].includes(method)) {
        headers.set("X-CSRF-Token", updatedCsrf);
      }
      response = await doRequest();
    } else {
      onSessionExpiredCallback?.();
    }
  }

  if (response.status === 403 && response.headers.get("X-Aarogen-Step-Up") === "required") {
    window.dispatchEvent(new Event("aarogen-step-up"));
  }
  if (!response.ok) {
    let payload: unknown = null;
    try {
      payload = await response.json();
    } catch {
      payload = await response.text().catch(() => null);
    }
    const fallback =
      response.status === 401
        ? "Session expired or authentication required."
        : response.status === 403
          ? "You do not have permission to perform this action."
          : response.status === 404
            ? "Requested resource or endpoint was not found."
            : `Request failed with status ${response.status}`;

    throw new ApiError(extractErrorMessage(payload, fallback), response.status, payload);
  }

  if (response.status === 204) {
    return undefined as T;
  }

  const contentType = response.headers.get("content-type") || "";
  if (contentType.includes("application/json")) {
    return (await response.json()) as T;
  }
  return (await response.text()) as unknown as T;
}
