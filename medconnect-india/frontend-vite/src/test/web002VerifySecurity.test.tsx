import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { AuthProvider } from "@/lib/auth/AuthContext";
import { AppRoutes } from "@/App";
import { clearCsrfCookie } from "@/lib/api/client";
import { SecureDocumentViewerModal } from "@/components/phr/SecureDocumentViewerModal";
import { ConsentControls } from "@/components/phr/ConsentControls";

const PATIENT_USER = {
  id: "patient-uuid-1",
  email: "asha@aarogen.test",
  full_name: "Asha Rao",
  account_type: "PATIENT",
  is_active: true,
  is_platform_admin: false,
  global_patient_id: "12345678901234",
  memberships: [],
};

function renderAt(path: string) {
  return render(
    <AuthProvider>
      <MemoryRouter initialEntries={[path]}>
        <AppRoutes />
      </MemoryRouter>
    </AuthProvider>
  );
}

describe("WEB-002-VERIFY security & contract parity", () => {
  beforeEach(() => {
    clearCsrfCookie();
    vi.restoreAllMocks();
    document.cookie = "csrf_token=verify-csrf; path=/";
  });

  it("redirects non-patient staff away from /patient (cross-portal isolation)", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(async (url: string) => {
        if (url.endsWith("/auth/me")) {
          return new Response(
            JSON.stringify({
              id: "staff-1",
              email: "tech@aarogen.test",
              full_name: "Tech User",
              account_type: "STAFF",
              is_active: true,
              is_platform_admin: false,
              memberships: [
                {
                  laboratory_id: "lab-1",
                  laboratory_name: "AAROGEN Lab",
                  laboratory_code: "AL1",
                  role: "TECHNICIAN",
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

    renderAt("/patient");

    await waitFor(() => {
      expect(screen.getByText("AAROGEN Lab")).toBeInTheDocument();
    });
  });

  it("enforces session revocation on 401 /auth/me and redirects to /login", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(async () => new Response(JSON.stringify({ detail: "Revoked" }), { status: 401 }))
    );

    renderAt("/patient/reports");

    await waitFor(() => {
      expect(screen.getByText(/Your session has expired\. Please sign in again\./i)).toBeInTheDocument();
    });
  });

  it("handles live FastAPI PatientCardResponse (permanent_patient_id) and PatientReportListItem (report_id + has_patient_capsule)", async () => {
    const user = userEvent.setup();
    vi.stubGlobal(
      "fetch",
      vi.fn(async (url: string) => {
        if (url.endsWith("/auth/me")) {
          return new Response(JSON.stringify(PATIENT_USER), {
            status: 200,
            headers: { "content-type": "application/json" },
          });
        }
        if (url.endsWith("/patients/card")) {
          return new Response(
            JSON.stringify({
              permanent_patient_id: "99887766554433",
              full_name: "Asha Rao",
              card_status: "ACTIVE",
            }),
            { status: 200, headers: { "content-type": "application/json" } }
          );
        }
        if (url.endsWith("/patients/me/reports")) {
          return new Response(
            JSON.stringify([
              {
                report_id: "rep-uuid-1234",
                order_id: "ord-1",
                tenant_id: "lab-1",
                report_number: "REP-12345678",
                test_title: "Order ORD-001",
                laboratory_name: "AAROGEN Diagnostics",
                reported_at: "2026-12-08T10:00:00Z",
                status: "SIGNED",
                has_patient_capsule: true,
              },
            ]),
            { status: 200, headers: { "content-type": "application/json" } }
          );
        }
        return new Response(JSON.stringify([]), {
          status: 200,
          headers: { "content-type": "application/json" },
        });
      })
    );

    renderAt("/patient/reports");

    await waitFor(() => {
      expect(screen.getByText("Order ORD-001")).toBeInTheDocument();
    });

    await user.click(screen.getByRole("button", { name: /Inspect \/ Download/i }));
    await waitFor(() => {
      expect(
        screen.getByText(/X25519 \+ Ed25519 \+ SHA-256 Client-Side Zero-Knowledge Decryption/i)
      ).toBeInTheDocument();
    });
  });

  it("treats expired ACTIVE consent as EXPIRED without Revoke Access button and handles ACTIVE status", () => {
    render(
      <ConsentControls
        consents={[
          {
            id: "c-active",
            requesting_doctor_name: "Dr. Kapoor",
            disclosing_lab_name: "AAROGEN Lab",
            scope: "LAB_REPORTS",
            status: "ACTIVE",
            created_at: "2026-12-01T10:00:00Z",
            expires_at: "2099-12-31T00:00:00Z",
          },
          {
            id: "c-expired",
            requesting_doctor_name: "Dr. Past",
            disclosing_lab_name: "AAROGEN Lab",
            scope: "LAB_REPORTS",
            status: "ACTIVE",
            created_at: "2020-01-01T10:00:00Z",
            expires_at: "2020-02-01T00:00:00Z",
          },
        ]}
        onRevoke={() => {}}
      />
    );

    expect(screen.getByText("ACTIVE")).toBeInTheDocument();
    expect(screen.getByText("EXPIRED")).toBeInTheDocument();
    expect(screen.getAllByRole("button", { name: "Revoke Access" })).toHaveLength(1);
  });

  it("displays explicit error when SecureDocumentViewerModal hits expired grant (401) or integrity failure (422)", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(async (url: string) => {
        if (url.includes("/download-authorization")) {
          return new Response(JSON.stringify({ token: "short-tok", expires_in: 60 }), {
            status: 200,
            headers: { "content-type": "application/json" },
          });
        }
        return new Response(JSON.stringify({ detail: "SHA-256 checksum mismatch" }), {
          status: 422,
          headers: { "content-type": "application/json" },
        });
      })
    );

    render(
      <SecureDocumentViewerModal
        patientId="p1"
        documentId="doc-corrupt"
        title="Corrupted PDF"
        onClose={() => {}}
      />
    );

    await waitFor(() => {
      expect(screen.getByText(/Document integrity or verification check failed/i)).toBeInTheDocument();
    });
  });

  it("displays missing appointment slot notice and handles booking catalog API errors", async () => {
    const user = userEvent.setup();
    vi.stubGlobal(
      "fetch",
      vi.fn(async (url: string) => {
        if (url.endsWith("/auth/me")) {
          return new Response(JSON.stringify(PATIENT_USER), {
            status: 200,
            headers: { "content-type": "application/json" },
          });
        }
        if (url.endsWith("/laboratories")) {
          return new Response(
            JSON.stringify([{ id: "lab-1", name: "AAROGEN Central", code: "AC1" }]),
            { status: 200, headers: { "content-type": "application/json" } }
          );
        }
        if (url.includes("/patients/me/booking/lab-1")) {
          return new Response(JSON.stringify({ detail: "Catalog unavailable" }), {
            status: 500,
            headers: { "content-type": "application/json" },
          });
        }
        return new Response(JSON.stringify([]), {
          status: 200,
          headers: { "content-type": "application/json" },
        });
      })
    );

    renderAt("/patient/booking");

    await waitFor(() => {
      expect(screen.getByText(/Appointment time-slot selection/i)).toBeInTheDocument();
    });

    await user.selectOptions(screen.getByLabelText("Select Laboratory"), "lab-1");

    await waitFor(() => {
      expect(screen.getByText(/Catalog unavailable/i)).toBeInTheDocument();
    });
  });
});
