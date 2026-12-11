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

function makeLabUser(role: string, isActive = true): User {
  return {
    id: `user-${role.toLowerCase()}`,
    email: `${role.toLowerCase()}@aarogen.test`,
    full_name: `Staff ${role}`,
    account_type: "STAFF",
    is_active: true,
    is_platform_admin: false,
    memberships: [
      {
        laboratory_id: "lab-1",
        laboratory_name: "Aarogen Central Lab",
        laboratory_code: "ACL-01",
        branch_id: "branch-1",
        branch_name: "Bengaluru Main",
        role,
        is_active: isActive,
      },
    ],
  };
}

function renderAt(path: string) {
  return render(
    <MemoryRouter initialEntries={[path]}>
      <AppRoutes />
    </MemoryRouter>
  );
}

describe("WEB-004 Laboratory Portal (All 5 Roles & Security)", () => {
  beforeEach(() => {
    document.cookie = "csrf_token=lab-csrf; path=/";
    vi.restoreAllMocks();
  });

  it("renders LAB_ADMIN dashboard with small-cell suppression (<5 patients)", async () => {
    currentMockUser = makeLabUser("LAB_ADMIN");
    vi.spyOn(globalThis, "fetch").mockImplementation((input) => {
      const url = String(input);
      if (url.endsWith("/dashboard-summary")) {
        return Promise.resolve(
          new Response(
            JSON.stringify({ catalog: 18, patients: 3, active_members: 6, qc_lots: 2, reagents: 9 }),
            { status: 200, headers: { "Content-Type": "application/json" } }
          )
        );
      }
      if (url.includes("/operations")) {
        return Promise.resolve(
          new Response(
            JSON.stringify({
              name: "Aarogen Central Lab",
              code: "ACL-01",
              audit: [],
              tests: [],
              totals: { invoices: 4, billed: 3200, discounts: 0, tax: 0 },
            }),
            { status: 200, headers: { "Content-Type": "application/json" } }
          )
        );
      }
      return Promise.resolve(
        new Response("[]", { status: 200, headers: { "Content-Type": "application/json" } })
      );
    });

    renderAt("/lab");
    expect(await screen.findByTestId("owner-patient-count")).toHaveTextContent("<5 (Suppressed)");
    expect(screen.getAllByText("Lab Owner / Admin").length).toBeGreaterThanOrEqual(1);
  });

  it("enforces BRANCH_ADMIN unpaid-only invoice void with mandatory reason and protects paid invoices", async () => {
    const user = userEvent.setup();
    currentMockUser = makeLabUser("BRANCH_ADMIN");
    const fetchSpy = vi.spyOn(globalThis, "fetch").mockImplementation((input, init) => {
      const url = String(input);
      if (url.endsWith("/billing")) {
        return Promise.resolve(
          new Response(
            JSON.stringify({
              invoices: [
                {
                  id: "inv-unpaid",
                  invoice_number: "INV-U1",
                  order_id: "ord-1",
                  total_amount: 900,
                  paid_amount: 0,
                  status: "UNPAID",
                },
                {
                  id: "inv-paid",
                  invoice_number: "INV-P1",
                  order_id: "ord-2",
                  total_amount: 1200,
                  paid_amount: 1200,
                  status: "PAID",
                },
              ],
            }),
            { status: 200, headers: { "Content-Type": "application/json" } }
          )
        );
      }
      if (url.endsWith("/billing/invoices/inv-unpaid/cancel") && init?.method === "POST") {
        return Promise.resolve(
          new Response(JSON.stringify({ cancelled: true }), {
            status: 200,
            headers: { "Content-Type": "application/json" },
          })
        );
      }
      return Promise.resolve(
        new Response(JSON.stringify({ items: [] }), {
          status: 200,
          headers: { "Content-Type": "application/json" },
        })
      );
    });

    renderAt("/lab");
    expect(await screen.findByText("INV-U1")).toBeInTheDocument();
    expect(screen.getByText("Protected (Paid/Settled)")).toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: /Void Unpaid/i }));
    await user.type(screen.getByLabelText(/Mandatory Void Reason/i), "Duplicate billing entry");
    await user.click(screen.getByRole("button", { name: /Confirm Unpaid Void/i }));

    expect(await screen.findByText(/voided with audit/i)).toBeInTheDocument();
    expect(fetchSpy).toHaveBeenCalledWith(
      "/api/v1/laboratories/lab-1/billing/invoices/inv-unpaid/cancel",
      expect.objectContaining({ method: "POST" })
    );
  });

  it("supports RECEPTIONIST lookup, QR resolve, and diagnostic order creation", async () => {
    const user = userEvent.setup();
    currentMockUser = makeLabUser("RECEPTIONIST");

    vi.spyOn(globalThis, "fetch").mockImplementation((input, init) => {
      const url = String(input);
      if (url.endsWith("/patients/lookup") && init?.method === "POST") {
        return Promise.resolve(
          new Response(JSON.stringify({ found: true, global_patient_id: "gp-uuid-1" }), {
            status: 200,
            headers: { "Content-Type": "application/json" },
          })
        );
      }
      if (url.endsWith("/patients/qr/resolve") && init?.method === "POST") {
        return Promise.resolve(
          new Response(
            JSON.stringify({
              valid: true,
              permanent_patient_id: "12345678901234",
              patient_name: "Asha Rao",
              card_status: "ACTIVE",
            }),
            { status: 200, headers: { "Content-Type": "application/json" } }
          )
        );
      }
      if (url.endsWith("/patients/lab-1/patients") && (!init || init.method === "GET")) {
        return Promise.resolve(
          new Response(
            JSON.stringify([{ id: "lpr-1", full_name: "Asha Rao", permanent_patient_id: "12345678901234" }]),
            { status: 200, headers: { "Content-Type": "application/json" } }
          )
        );
      }
      if (url.endsWith("/catalog")) {
        return Promise.resolve(
          new Response(
            JSON.stringify([{ id: "cat-1", code: "CBC", name: "Complete Blood Count", price_inr: 450 }]),
            { status: 200, headers: { "Content-Type": "application/json" } }
          )
        );
      }
      if (url.endsWith("/orders") && init?.method === "POST") {
        return Promise.resolve(
          new Response(JSON.stringify({ id: "ord-1", order_number: "ORD-500" }), {
            status: 201,
            headers: { "Content-Type": "application/json" },
          })
        );
      }
      return Promise.resolve(
        new Response(JSON.stringify({ items: [], invoices: [] }), {
          status: 200,
          headers: { "Content-Type": "application/json" },
        })
      );
    });

    renderAt("/lab");
    await user.type(await screen.findByLabelText(/Mobile Number Lookup/i), "9876543210");
    await user.click(screen.getByRole("button", { name: /^Lookup$/i }));
    expect(await screen.findByText(/gp-uuid-1/i)).toBeInTheDocument();

    await user.type(screen.getByLabelText(/Resolve 14-digit Health ID/i), "12345678901234");
    await user.click(screen.getByRole("button", { name: /^Resolve$/i }));
    expect(await screen.findByText(/Verified Card: Asha Rao/i)).toBeInTheDocument();

    await user.click(screen.getByLabelText(/Complete Blood Count/i));
    await user.click(screen.getByRole("button", { name: /Create Test Order/i }));
    expect(await screen.findByText(/ORD-500/i)).toBeInTheDocument();
  });

  it("supports TECHNICIAN sample collection, bench review, and QC without signing privileges", async () => {
    const user = userEvent.setup();
    currentMockUser = makeLabUser("TECHNICIAN");

    vi.spyOn(globalThis, "fetch").mockImplementation((input, init) => {
      const url = String(input);
      if (url.includes("/samples?") || url.endsWith("/samples")) {
        return Promise.resolve(
          new Response(
            JSON.stringify({
              items: [
                { id: "s-1", barcode: "BC-101", specimen_type: "EDTA", status: "PENDING", order_number: "ORD-1" },
              ],
            }),
            { status: 200, headers: { "Content-Type": "application/json" } }
          )
        );
      }
      if (url.includes("/worklist")) {
        return Promise.resolve(
          new Response(
            JSON.stringify({
              items: [
                {
                  order_id: "ord-1",
                  order_number: "ORD-1",
                  barcode: "BC-101",
                  result_id: "res-1",
                  parameter_name: "Hemoglobin",
                  clinical_value: "13.5",
                  unit: "g/dL",
                  status: "INGESTED",
                },
              ],
            }),
            { status: 200, headers: { "Content-Type": "application/json" } }
          )
        );
      }
      if (url.endsWith("/samples/BC-101/collect") && init?.method === "POST") {
        return Promise.resolve(
          new Response(JSON.stringify({ status: "COLLECTED" }), {
            status: 200,
            headers: { "Content-Type": "application/json" },
          })
        );
      }
      return Promise.resolve(
        new Response("[]", { status: 200, headers: { "Content-Type": "application/json" } })
      );
    });

    renderAt("/lab");
    expect(await screen.findByText(/Final Report Signing Restricted to Pathologists/i)).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: /Sign & Release/i })).toBeNull();

    await user.click(screen.getByRole("button", { name: /^Collect$/i }));
    expect(await screen.findByText(/Sample BC-101 updated/i)).toBeInTheDocument();
  });

  it("supports PATHOLOGIST verification & personal Ed25519 key enrollment without exposing private key", async () => {
    const user = userEvent.setup();
    currentMockUser = makeLabUser("PATHOLOGIST");

    const fetchSpy = vi.spyOn(globalThis, "fetch").mockImplementation((input, init) => {
      const url = String(input);
      if (url.includes("/worklist")) {
        return Promise.resolve(
          new Response(
            JSON.stringify({
              items: [
                {
                  order_id: "ord-9",
                  order_number: "ORD-9",
                  barcode: "BC-9",
                  result_id: "res-9",
                  parameter_name: "WBC",
                  clinical_value: "7200",
                  unit: "/uL",
                  status: "TECH_REVIEWED",
                },
              ],
            }),
            { status: 200, headers: { "Content-Type": "application/json" } }
          )
        );
      }
      if (url.endsWith("/signing-keys/enroll") && init?.method === "POST") {
        return Promise.resolve(
          new Response(JSON.stringify({ status: "ACTIVE" }), {
            status: 201,
            headers: { "Content-Type": "application/json" },
          })
        );
      }
      if (url.endsWith("/results/verify") && init?.method === "POST") {
        return Promise.resolve(
          new Response(JSON.stringify({ status: "PATHOLOGIST_VERIFIED" }), {
            status: 200,
            headers: { "Content-Type": "application/json" },
          })
        );
      }
      return Promise.resolve(
        new Response("[]", { status: 200, headers: { "Content-Type": "application/json" } })
      );
    });

    renderAt("/lab");
    await user.click(await screen.findByRole("button", { name: /Enroll Personal Signing Key/i }));
    expect(await screen.findByText(/Active Ed25519 signing key enrolled/i)).toBeInTheDocument();

    // Private key must NEVER be sent in /signing-keys/enroll payload
    const enrollCall = fetchSpy.mock.calls.find(([u]) => String(u).endsWith("/signing-keys/enroll"));
    const enrollBody = JSON.parse(String(enrollCall?.[1]?.body)) as Record<string, unknown>;
    expect(enrollBody.public_key_hex).toBeTruthy();
    expect(enrollBody.private_key).toBeUndefined();

    await user.click(screen.getByRole("button", { name: /Verify Result/i }));
    expect(await screen.findByText(/Result verified by Pathologist/i)).toBeInTheDocument();
  });

  it("blocks inactive memberships, cross-role route access, and revoked sessions (401)", async () => {
    // 1. Inactive membership
    currentMockUser = makeLabUser("TECHNICIAN", false);
    const r1 = renderAt("/lab");
    expect(await screen.findByText(/active laboratory membership is required/i)).toBeInTheDocument();
    r1.unmount();

    // 2. Cross-role rejection (RECEPTIONIST visiting /lab/verification)
    currentMockUser = makeLabUser("RECEPTIONIST", true);
    const r2 = renderAt("/lab/verification");
    expect(await screen.findByText(/not authorized for this module/i)).toBeInTheDocument();
    r2.unmount();

    // 3. Revoked session (401)
    currentMockUser = makeLabUser("LAB_ADMIN", true);
    vi.spyOn(globalThis, "fetch").mockResolvedValue(
      new Response(JSON.stringify({ detail: "Session revoked" }), {
        status: 401,
        headers: { "Content-Type": "application/json" },
      })
    );
    renderAt("/lab");
    expect(await screen.findByText(/Session revoked/i)).toBeInTheDocument();
  });
});
