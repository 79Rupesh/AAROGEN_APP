import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { AuthProvider } from "@/lib/auth/AuthContext";
import { AppRoutes } from "@/App";
import { clearCsrfCookie } from "@/lib/api/client";

function renderAt(path: string) {
  return render(
    <AuthProvider>
      <MemoryRouter initialEntries={[path]}>
        <AppRoutes />
      </MemoryRouter>
    </AuthProvider>
  );
}

describe("Portal routes and role isolation", () => {
  beforeEach(() => {
    clearCsrfCookie();
    vi.restoreAllMocks();
  });

  it("redirects unauthenticated users from /patient to /login", async () => {
    renderAt("/patient");
    await waitFor(() => {
      expect(screen.getByText("Sign in to AAROGEN")).toBeInTheDocument();
    });
  });

  it("renders Patient Portal without exposing lab internal operations", async () => {
    document.cookie = "csrf_token=patient-csrf; path=/";
    vi.stubGlobal(
      "fetch",
      vi.fn(async (url: string) => {
        if (url.endsWith("/auth/me")) {
          return new Response(
            JSON.stringify({
              id: "p1",
              email: "patient@aarogen.test",
              full_name: "Asha Rao",
              account_type: "PATIENT",
              is_active: true,
              is_platform_admin: false,
              global_patient_id: "12345678901234",
              memberships: [],
            }),
            { status: 200, headers: { "content-type": "application/json" } }
          );
        }
        if (url.endsWith("/patients/card")) {
          return new Response(
            JSON.stringify({ global_patient_id: "12345678901234", full_name: "Asha Rao" }),
            { status: 200, headers: { "content-type": "application/json" } }
          );
        }
        return new Response(JSON.stringify([]), {
          status: 200,
          headers: { "content-type": "application/json" },
        });
      })
    );

    renderAt("/patient");

    await waitFor(() => {
      expect(screen.getByText("Welcome, Asha Rao")).toBeInTheDocument();
    });
    expect(screen.getByText("Health ID: 12345678901234")).toBeInTheDocument();
    // Ensure internal lab operations are never exposed in Patient Portal navigation
    expect(screen.queryByText("Quality Control")).not.toBeInTheDocument();
    expect(screen.queryByText("Inventory & Analyzers")).not.toBeInTheDocument();
  });

  it("blocks RECEPTIONIST from accessing /lab/governance", async () => {
    document.cookie = "csrf_token=staff-csrf; path=/";
    vi.stubGlobal(
      "fetch",
      vi.fn(async (url: string) => {
        if (url.endsWith("/auth/me")) {
          return new Response(
            JSON.stringify({
              id: "s1",
              email: "rec@aarogen.test",
              full_name: "Riya Reception",
              account_type: "STAFF",
              is_active: true,
              is_platform_admin: false,
              memberships: [
                {
                  laboratory_id: "lab-1",
                  laboratory_name: "AAROGEN Lab",
                  laboratory_code: "AL1",
                  role: "RECEPTIONIST",
                  is_active: true,
                },
              ],
            }),
            { status: 200, headers: { "content-type": "application/json" } }
          );
        }
        return new Response(JSON.stringify([]), {
          status: 200,
          headers: { "content-type": "application/json" },
        });
      })
    );

    renderAt("/lab/governance");

    await waitFor(() => {
      expect(screen.getByText(/Insufficient Laboratory Role/)).toBeInTheDocument();
    });
  });
});
