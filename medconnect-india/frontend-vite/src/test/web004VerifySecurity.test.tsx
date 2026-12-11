import { beforeEach, describe, expect, it, vi } from "vitest";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { AppRoutes } from "@/App";
import type { User } from "@/lib/api/types";
import { generateX25519KeyPair, uint8ArrayToBase64 } from "@/lib/crypto/reportCrypto";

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

function makeLabUser(role: string): User {
  return {
    id: `verify-${role.toLowerCase()}`,
    email: `${role.toLowerCase()}@aarogen.test`,
    full_name: `Verify ${role}`,
    account_type: "STAFF",
    is_active: true,
    is_platform_admin: false,
    memberships: [
      {
        laboratory_id: "lab-verify-1",
        laboratory_name: "Aarogen Reference Lab",
        laboratory_code: "ARL-01",
        branch_id: "branch-a",
        branch_name: "Branch Alpha",
        role,
        is_active: true,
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

describe("WEB-004-VERIFY Security & Backend Contract Verification", () => {
  beforeEach(() => {
    document.cookie = "csrf_token=verify-lab-csrf; path=/";
    vi.restoreAllMocks();
  });

  it("sends exact backend contracts for Technician results/review (result_ids) and qc/runs (observed_value)", async () => {
    const user = userEvent.setup();
    currentMockUser = makeLabUser("TECHNICIAN");
    const calls: Array<{ url: string; body: Record<string, unknown> }> = [];

    vi.spyOn(globalThis, "fetch").mockImplementation((input, init) => {
      const url = String(input);
      if (init?.method === "POST" && typeof init.body === "string") {
        calls.push({ url, body: JSON.parse(init.body) as Record<string, unknown> });
        return Promise.resolve(
          new Response(JSON.stringify({ ok: true }), {
            status: 200,
            headers: { "Content-Type": "application/json" },
          })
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
                  barcode: "BC-1",
                  result_id: "res-111",
                  parameter_name: "Glucose",
                  clinical_value: "95",
                  unit: "mg/dL",
                  status: "INGESTED",
                },
              ],
            }),
            { status: 200, headers: { "Content-Type": "application/json" } }
          )
        );
      }
      if (url.endsWith("/qc/lots")) {
        return Promise.resolve(
          new Response(
            JSON.stringify([{ id: "lot-1", lot_number: "LOT-2026", parameter_name: "Glucose" }]),
            { status: 200, headers: { "Content-Type": "application/json" } }
          )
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
    await user.click(await screen.findByRole("button", { name: /Submit to Pathologist/i }));
    await user.type(screen.getByLabelText(/Measured QC Value/i), "98.4");
    await user.click(screen.getByRole("button", { name: /Record QC Run/i }));

    const reviewCall = calls.find((c) => c.url.endsWith("/results/review"));
    expect(reviewCall?.body).toEqual({ result_ids: ["res-111"] });

    const qcCall = calls.find((c) => c.url.endsWith("/qc/runs"));
    expect(qcCall?.body).toEqual({ qc_lot_id: "lot-1", observed_value: 98.4 });
  });

  it("sends exact ReceivePayment payload (request_id, amount, mode) and protects partially paid invoices from void", async () => {
    const user = userEvent.setup();
    currentMockUser = makeLabUser("BRANCH_ADMIN");

    vi.spyOn(globalThis, "fetch").mockImplementation((input) => {
      const url = String(input);
      if (url.endsWith("/billing")) {
        return Promise.resolve(
          new Response(
            JSON.stringify({
              invoices: [
                { id: "inv-partial", order_id: "o1", order_number: "ORD-P", total: 1000, paid: 400, due: 600 },
              ],
            }),
            { status: 200, headers: { "Content-Type": "application/json" } }
          )
        );
      }
      return Promise.resolve(
        new Response(JSON.stringify({ items: [] }), {
          status: 200,
          headers: { "Content-Type": "application/json" },
        })
      );
    });

    const bView = renderAt("/lab");
    expect(await screen.findByText("ORD-P")).toBeInTheDocument();
    expect(screen.getByText("Protected (Paid/Settled)")).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: /Void Unpaid/i })).toBeNull();
    bView.unmount();

    // Receptionist payment payload verification
    currentMockUser = makeLabUser("RECEPTIONIST");
    const payCalls: Array<Record<string, unknown>> = [];
    vi.spyOn(globalThis, "fetch").mockImplementation((input, init) => {
      const url = String(input);
      if (url.endsWith("/billing")) {
        return Promise.resolve(
          new Response(
            JSON.stringify({
              invoices: [
                { id: "inv-open", order_id: "o2", order_number: "ORD-OPEN", total: 500, paid: 0, due: 500 },
              ],
            }),
            { status: 200, headers: { "Content-Type": "application/json" } }
          )
        );
      }
      if (url.endsWith("/payments") && init?.method === "POST" && typeof init.body === "string") {
        payCalls.push(JSON.parse(init.body) as Record<string, unknown>);
        return Promise.resolve(
          new Response(JSON.stringify({ id: "pay-1" }), {
            status: 200,
            headers: { "Content-Type": "application/json" },
          })
        );
      }
      return Promise.resolve(
        new Response(JSON.stringify([]), { status: 200, headers: { "Content-Type": "application/json" } })
      );
    });

    renderAt("/lab");
    await user.type(await screen.findByLabelText(/Payment Amount INR/i), "500");
    await user.selectOptions(screen.getByLabelText(/Payment Mode/i), "UPI");
    await user.click(screen.getByRole("button", { name: /^Pay$/i }));

    expect(payCalls).toHaveLength(1);
    expect(payCalls[0].amount).toBe(500);
    expect(payCalls[0].mode).toBe("UPI");
    expect(typeof payCalls[0].request_id).toBe("string");
  });

  it("executes full Pathologist Ed25519 sign & release against exact /recipient (public_key) & raw PDF binary /verified-pdf", async () => {
    const user = userEvent.setup();
    currentMockUser = makeLabUser("PATHOLOGIST");
    const patientPair = generateX25519KeyPair();
    const patientPubB64 = uint8ArrayToBase64(patientPair.publicKey);
    const signPayloads: Array<Record<string, unknown>> = [];

    vi.spyOn(globalThis, "fetch").mockImplementation((input, init) => {
      const url = String(input);
      if (url.includes("/worklist")) {
        return Promise.resolve(
          new Response(
            JSON.stringify({
              items: [
                {
                  order_id: "ord-sign-1",
                  order_number: "ORD-SIGN-1",
                  barcode: "BC-S1",
                  result_id: "res-s1",
                  parameter_name: "CBC",
                  clinical_value: "14.1",
                  unit: "g/dL",
                  status: "PATHOLOGIST_VERIFIED",
                },
              ],
            }),
            { status: 200, headers: { "Content-Type": "application/json" } }
          )
        );
      }
      if (url.endsWith("/signing-keys/enroll")) {
        return Promise.resolve(
          new Response(JSON.stringify({ status: "ACTIVE" }), {
            status: 201,
            headers: { "Content-Type": "application/json" },
          })
        );
      }
      if (url.endsWith("/recipient")) {
        return Promise.resolve(
          new Response(JSON.stringify({ public_key: patientPubB64 }), {
            status: 200,
            headers: { "Content-Type": "application/json" },
          })
        );
      }
      if (url.endsWith("/verified-pdf")) {
        const pdfBytes = new TextEncoder().encode("%PDF-1.4\nVerified Lab PDF\n%%EOF");
        return Promise.resolve(
          new Response(pdfBytes, {
            status: 200,
            headers: { "Content-Type": "application/pdf" },
          })
        );
      }
      if (url.endsWith("/reports/sign") && init?.method === "POST" && typeof init.body === "string") {
        signPayloads.push(JSON.parse(init.body) as Record<string, unknown>);
        return Promise.resolve(
          new Response(JSON.stringify({ id: "rep-1", status: "FINAL" }), {
            status: 201,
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
    await user.click(await screen.findByRole("button", { name: /Sign & Release Report/i }));

    expect(await screen.findByText(/signed with Ed25519 and released/i)).toBeInTheDocument();
    expect(signPayloads).toHaveLength(1);
    expect(signPayloads[0].recipient_public_key).toBe(patientPubB64);
    expect(typeof signPayloads[0].signature_ed25519).toBe("string");
    expect(typeof signPayloads[0].report_pdf_hash).toBe("string");
  });
});
