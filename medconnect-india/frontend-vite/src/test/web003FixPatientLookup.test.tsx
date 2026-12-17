import { beforeEach, describe, expect, it, vi } from "vitest";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { AppRoutes } from "@/App";
import type { User } from "@/lib/api/types";

let currentMockUser: User | null = null;

vi.mock("@/lib/auth/AuthContext", () => ({
  useAuth: () => ({
    user: currentMockUser,
    isAuthenticated: Boolean(currentMockUser),
    isLoading: false,
    authError: null,
    clearAuthError: vi.fn(),
    retrySession: vi.fn(),
    login: vi.fn(),
    register: vi.fn(),
    logout: vi.fn(async () => {}),
    hasRole: () => false,
  }),
}));

const DOCTOR_USER: User = {
  id: "doc-fix-1",
  email: "doc.fix@aarogen.test",
  full_name: "Dr. Ananya Sen",
  account_type: "DOCTOR",
  is_active: true,
  is_platform_admin: false,
  is_doctor: true,
  is_doctor_verified: true,
  memberships: [],
};

function renderAt(path: string) {
  return render(
    <MemoryRouter initialEntries={[path]}>
      <AppRoutes />
    </MemoryRouter>
  );
}

describe("WEB-003-FIX Doctor Patient Lookup & Consent Hardening", () => {
  beforeEach(() => {
    currentMockUser = DOCTOR_USER;
    document.cookie = "csrf_token=fix-csrf; path=/";
    vi.restoreAllMocks();
  });

  it("rejects missing and invalid Health IDs locally without calling /patients/lookup or /doctors/consent-requests", async () => {
    const user = userEvent.setup();
    const fetchSpy = vi.spyOn(globalThis, "fetch").mockImplementation((input) => {
      const url = String(input);
      if (url.endsWith("/auth/mfa/status")) return Promise.resolve(Response.json({
        enabled: true, verified: true, expires_at: new Date(Date.now() + 900000).toISOString(),
      }));
      if (url.endsWith("/doctors/laboratories")) {
        return Promise.resolve(
          new Response(
            JSON.stringify([{ id: "lab-1", name: "Central Lab", code: "CL-01" }]),
            { status: 200, headers: { "Content-Type": "application/json" } }
          )
        );
      }
      return Promise.resolve(
        new Response("[]", { status: 200, headers: { "Content-Type": "application/json" } })
      );
    });

    renderAt("/doctor/patients");
    await screen.findByLabelText(/Disclosing Laboratory/i);

    // 1. Missing Health ID
    await user.click(screen.getByRole("button", { name: /Request Patient Consent/i }));
    expect(await screen.findByText(/Enter the patient's 14-digit Permanent Health ID/i)).toBeInTheDocument();

    // 2. Invalid Health ID format
    await user.type(screen.getByLabelText(/14-Digit Permanent Health ID/i), "12345");
    await user.click(screen.getByRole("button", { name: /Request Patient Consent/i }));
    expect(await screen.findByText(/must be a 14-digit numeric ID/i)).toBeInTheDocument();

    expect(fetchSpy).not.toHaveBeenCalledWith(
      expect.stringContaining("/patients/lookup"),
      expect.anything()
    );
    expect(fetchSpy).not.toHaveBeenCalledWith(
      "/api/v1/doctors/consent-requests",
      expect.objectContaining({ method: "POST" })
    );
  });

  it("handles 404 patient-not-found and 409 duplicate request without leaking patient information", async () => {
    const user = userEvent.setup();
    let mode: "notfound" | "duplicate" = "notfound";

    vi.spyOn(globalThis, "fetch").mockImplementation((input, init) => {
      const url = String(input);
      if (url.endsWith("/auth/mfa/status")) return Promise.resolve(Response.json({
        enabled: true, verified: true, expires_at: new Date(Date.now() + 900000).toISOString(),
      }));
      if (url.endsWith("/doctors/laboratories")) {
        return Promise.resolve(
          new Response(
            JSON.stringify([{ id: "lab-1", name: "Central Lab", code: "CL-01" }]),
            { status: 200, headers: { "Content-Type": "application/json" } }
          )
        );
      }
      if (url.endsWith("/doctors/consent-requests") && init?.method === "POST") {
        if (mode === "notfound") {
          return Promise.resolve(
            new Response(
              JSON.stringify({
                detail: "Unable to submit consent request for the specified patient and laboratory.",
              }),
              { status: 404, headers: { "Content-Type": "application/json" } }
            )
          );
        }
        return Promise.resolve(
          new Response(
            JSON.stringify({ detail: "A pending consent request already exists." }),
            { status: 409, headers: { "Content-Type": "application/json" } }
          )
        );
      }
      return Promise.resolve(
        new Response("[]", { status: 200, headers: { "Content-Type": "application/json" } })
      );
    });

    renderAt("/doctor/patients");
    await screen.findByLabelText(/Disclosing Laboratory/i);
    await user.type(screen.getByLabelText(/14-Digit Permanent Health ID/i), "98765432109876");
    await user.selectOptions(screen.getByLabelText(/Disclosing Laboratory/i), "lab-1");
    await user.type(screen.getByLabelText(/Clinical Purpose/i), "Consult review");
    await user.click(screen.getByRole("button", { name: /Request Patient Consent/i }));

    expect(
      await screen.findByText(/Unable to submit consent request for the specified patient and laboratory/i)
    ).toBeInTheDocument();

    mode = "duplicate";
    await user.click(screen.getByRole("button", { name: /Request Patient Consent/i }));
    expect(await screen.findByText(/pending consent request already exists/i)).toBeInTheDocument();
  });

  it("handles unauthorized/inactive doctor (403), revoked/expired session (401), and blocks record access before approval", async () => {
    let scenario: "forbidden" | "expired_session" | "unapproved" = "forbidden";

    vi.spyOn(globalThis, "fetch").mockImplementation((input) => {
      const url = String(input);
      if (url.endsWith("/auth/mfa/status")) return Promise.resolve(Response.json({
        enabled: true, verified: true, expires_at: new Date(Date.now() + 900000).toISOString(),
      }));
      if (scenario === "forbidden" && url.endsWith("/doctors/patients")) {
        return Promise.resolve(
          new Response(
            JSON.stringify({ detail: "Doctor profile enrollment is required." }),
            { status: 403, headers: { "Content-Type": "application/json" } }
          )
        );
      }
      if (scenario === "expired_session" && url.endsWith("/doctors/patients")) {
        return Promise.resolve(
          new Response(JSON.stringify({ detail: "Session expired" }), {
            status: 401,
            headers: { "Content-Type": "application/json" },
          })
        );
      }
      return Promise.resolve(
        new Response("[]", { status: 200, headers: { "Content-Type": "application/json" } })
      );
    });

    // 1. Unauthorized / inactive doctor
    const v1 = renderAt("/doctor/patients");
    expect(await screen.findByText(/Doctor profile enrollment is required/i)).toBeInTheDocument();
    v1.unmount();

    // 2. Expired / revoked session
    scenario = "expired_session";
    const v2 = renderAt("/doctor/patients");
    expect(await screen.findByText(/Session expired/i)).toBeInTheDocument();
    v2.unmount();

    // 3. Attempted record access before patient approval (empty active consents)
    scenario = "unapproved";
    renderAt("/doctor/records");
    expect(await screen.findByText(/No authorized patients/i)).toBeInTheDocument();
  });
});
