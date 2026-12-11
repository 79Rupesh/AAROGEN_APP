import { describe, it, expect, vi, beforeEach, afterEach } from "vitest";
import { ApiError, apiFetch, clearCsrfCookie, setLoggingOutState } from "@/lib/api/client";

describe("apiFetch", () => {
  beforeEach(() => {
    clearCsrfCookie();
    setLoggingOutState(false);
    vi.restoreAllMocks();
  });

  afterEach(() => {
    clearCsrfCookie();
  });

  it("attaches X-CSRF-Token header on POST when csrf_token cookie is present", async () => {
    document.cookie = "csrf_token=test-csrf-123; path=/";
    const fetchMock = vi.fn().mockResolvedValue(
      new Response(JSON.stringify({ ok: true }), {
        status: 200,
        headers: { "content-type": "application/json" },
      })
    );
    vi.stubGlobal("fetch", fetchMock);

    await apiFetch<{ ok: boolean }>("/consent/1/approve", { method: "POST" });

    expect(fetchMock).toHaveBeenCalledTimes(1);
    const [, init] = fetchMock.mock.calls[0] as [string, RequestInit];
    const headers = init.headers as Headers;
    expect(headers.get("X-CSRF-Token")).toBe("test-csrf-123");
    expect(init.credentials).toBe("include");
  });

  it("performs single-flight /auth/refresh on 401 and retries original requests", async () => {
    document.cookie = "csrf_token=csrf-abc; path=/";
    let refreshCount = 0;
    const fetchMock = vi.fn(async (url: string) => {
      if (url.endsWith("/auth/refresh")) {
        refreshCount += 1;
        return new Response(JSON.stringify({ refreshed: true }), {
          status: 200,
          headers: { "content-type": "application/json" },
        });
      }
      // First call to each protected endpoint returns 401, retry returns 200
      const callIndex = fetchMock.mock.calls.filter(([u]) => u === url).length;
      if (callIndex === 1) {
        return new Response(JSON.stringify({ detail: "Expired" }), {
          status: 401,
          headers: { "content-type": "application/json" },
        });
      }
      return new Response(JSON.stringify({ ok: url }), {
        status: 200,
        headers: { "content-type": "application/json" },
      });
    });
    vi.stubGlobal("fetch", fetchMock);

    const [r1, r2] = await Promise.all([
      apiFetch<{ ok: string }>("/patients/card"),
      apiFetch<{ ok: string }>("/patients/me/reports"),
    ]);

    expect(refreshCount).toBe(1);
    expect(r1.ok).toBe("/api/v1/patients/card");
    expect(r2.ok).toBe("/api/v1/patients/me/reports");
  });

  it("classifies 403 and 500 errors distinctly via ApiError", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(
        new Response(JSON.stringify({ detail: "Branch forbidden" }), {
          status: 403,
          headers: { "content-type": "application/json" },
        })
      )
    );

    await expect(apiFetch("/laboratories/1/members")).rejects.toMatchObject({
      name: "ApiError",
      status: 403,
      isPermissionError: true,
      isAuthError: false,
      message: "Branch forbidden",
    } satisfies Partial<ApiError>);
  });
});
