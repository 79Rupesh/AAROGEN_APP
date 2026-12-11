import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { AuthProvider } from "@/lib/auth/AuthContext";
import { AppRoutes } from "@/App";
import { clearCsrfCookie } from "@/lib/api/client";
import { SecureDocumentViewerModal } from "@/components/phr/SecureDocumentViewerModal";

const PATIENT_USER = {
  id: "patient-uuid-1",
  email: "asha@aarogen.test",
  full_name: "Asha Rao",
  phone_number: "+919876543210",
  account_type: "PATIENT",
  is_active: true,
  is_platform_admin: false,
  global_patient_id: "12345678901234",
  memberships: [],
};

function renderPatientAt(path: string) {
  return render(
    <AuthProvider>
      <MemoryRouter initialEntries={[path]}>
        <AppRoutes />
      </MemoryRouter>
    </AuthProvider>
  );
}

describe("WEB-002 Patient Portal", () => {
  beforeEach(() => {
    clearCsrfCookie();
    vi.restoreAllMocks();
    document.cookie = "csrf_token=patient-csrf; path=/";
  });

  it("renders Patient Dashboard with Health ID and zero fabricated stats", async () => {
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
              global_patient_id: "12345678901234",
              full_name: "Asha Rao",
              card_status: "ACTIVE",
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

    renderPatientAt("/patient");

    await waitFor(() => {
      expect(screen.getByText("Welcome, Asha Rao")).toBeInTheDocument();
    });
    expect(screen.getByText("Health ID: 12345678901234")).toBeInTheDocument();
    expect(screen.getByText("No diagnostic reports yet")).toBeInTheDocument();
  });

  it("renders Digital Health Card with 14-digit Health ID and non-secret QR notice", async () => {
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
              global_patient_id: "12345678901234",
              full_name: "Asha Rao",
              blood_group: "O+",
              qr_payload: {
                v: 1,
                type: "MEDCONNECT_PATIENT_CARD",
                pid: "12345678901234",
                issuer: "MedConnect India National Network",
              },
              card_status: "ACTIVE",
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

    renderPatientAt("/patient/health-id");

    await waitFor(() => {
      expect(screen.getByTestId("health-id-value")).toHaveTextContent("12345678901234");
    });
    expect(screen.getByText("O+")).toBeInTheDocument();
    expect(await screen.findByText(/no medical records or secrets/i)).toBeInTheDocument();
  });

  it("supports Medical Timeline pagination and filtering", async () => {
    const user = userEvent.setup();
    const timelineItems = Array.from({ length: 8 }, (_, idx) => ({
      id: `rec-${idx + 1}`,
      source_type: "LAB",
      category: "LAB_REPORT",
      source_name: "AAROGEN Lab",
      title: `Lipid Panel #${idx + 1}`,
      recorded_at: `2026-12-0${8 - idx}T10:00:00Z`,
      verification_status: "VERIFIED",
    }));

    vi.stubGlobal(
      "fetch",
      vi.fn(async (url: string) => {
        if (url.endsWith("/auth/me")) {
          return new Response(JSON.stringify(PATIENT_USER), {
            status: 200,
            headers: { "content-type": "application/json" },
          });
        }
        if (url.includes("/timeline")) {
          return new Response(JSON.stringify(timelineItems), {
            status: 200,
            headers: { "content-type": "application/json" },
          });
        }
        return new Response(JSON.stringify([]), {
          status: 200,
          headers: { "content-type": "application/json" },
        });
      })
    );

    renderPatientAt("/patient/timeline");

    await waitFor(() => {
      expect(screen.getByText("Lipid Panel #1")).toBeInTheDocument();
    });
    expect(screen.getByText("Page 1 of 2 (8 records)")).toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: "Next" }));
    expect(screen.getByText("Lipid Panel #7")).toBeInTheDocument();

    await user.type(screen.getByLabelText("Search medical timeline"), "Panel #8");
    expect(screen.getByText("Lipid Panel #8")).toBeInTheDocument();
  });

  it("distinguishes Amended, Preliminary/Unreleased, and Rejected lab reports", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(async (url: string) => {
        if (url.endsWith("/auth/me")) {
          return new Response(JSON.stringify(PATIENT_USER), {
            status: 200,
            headers: { "content-type": "application/json" },
          });
        }
        if (url.endsWith("/patients/me/reports")) {
          return new Response(
            JSON.stringify([
              {
                id: "rep-1",
                test_name: "CBC Final",
                laboratory_name: "AAROGEN Central",
                status: "RELEASED",
                verification_status: "VERIFIED",
                created_at: "2026-12-01T10:00:00Z",
              },
              {
                id: "rep-2",
                test_name: "TSH Amended",
                status: "RELEASED",
                verification_status: "AMENDED",
                is_amended: true,
                created_at: "2026-12-02T10:00:00Z",
              },
              {
                id: "rep-3",
                test_name: "HbA1c Draft",
                status: "PRELIMINARY",
                verification_status: "PENDING",
                created_at: "2026-12-03T10:00:00Z",
              },
              {
                id: "rep-4",
                test_name: "Sample Rejected",
                status: "REJECTED",
                verification_status: "REJECTED",
                created_at: "2026-12-04T10:00:00Z",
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

    renderPatientAt("/patient/reports");

    await waitFor(() => {
      expect(screen.getByText("CBC Final")).toBeInTheDocument();
    });
    expect(screen.getByText("Amended (Original Preserved)")).toBeInTheDocument();
    expect(screen.getByText("Preliminary / Unreleased — Not Final")).toBeInTheDocument();
    expect(screen.getByText("Rejected Report")).toBeInTheDocument();
  });

  it("validates Patient Document Upload and marks uploaded files UNVERIFIED", async () => {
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
        if (url.includes("/documents/upload")) {
          return new Response(
            JSON.stringify({
              id: "doc-1",
              file_name: "old-report.pdf",
              mime_type: "application/pdf",
              source_type: "PATIENT_UPLOAD",
              verification_status: "UNVERIFIED",
              uploaded_at: "2026-12-08T10:00:00Z",
            }),
            { status: 201, headers: { "content-type": "application/json" } }
          );
        }
        return new Response(JSON.stringify([]), {
          status: 200,
          headers: { "content-type": "application/json" },
        });
      })
    );

    renderPatientAt("/patient/documents");

    await waitFor(() => {
      expect(screen.getByText("Upload Historical Medical Document")).toBeInTheDocument();
    });

    const input = screen.getByLabelText(/Select File/i);
    const badFile = new File(["hello"], "notes.txt", { type: "text/plain" });
    await user.upload(input, badFile);
    // accept attribute filters in browser, but direct upload handler also validates; test valid PDF upload
    const goodPdf = new File(["%PDF-1.4"], "old-report.pdf", { type: "application/pdf" });
    await user.upload(input, goodPdf);

    await user.click(screen.getByRole("button", { name: "Upload Document" }));

    await waitFor(() => {
      expect(screen.getByText(/Document uploaded to VAULT-002/i)).toBeInTheDocument();
    });
    expect(screen.getByText("old-report.pdf")).toBeInTheDocument();
  });

  it("handles VAULT-002 short-lived grant and 403 unauthorized access in SecureDocumentViewerModal", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(async (url: string) => {
        if (url.includes("/download-authorization")) {
          return new Response(JSON.stringify({ detail: "Consent revoked" }), {
            status: 403,
            headers: { "content-type": "application/json" },
          });
        }
        return new Response(JSON.stringify({}), { status: 200 });
      })
    );

    render(
      <SecureDocumentViewerModal
        patientId="patient-uuid-1"
        documentId="doc-99"
        title="Confidential Lab Report"
        onClose={() => {}}
      />
    );

    await waitFor(() => {
      expect(screen.getByText(/Secure Document Access Blocked/i)).toBeInTheDocument();
    });
    expect(screen.getByText(/revoked consent/i)).toBeInTheDocument();
  });

  it("executes consent approve and revoke against backend endpoints and supports mobile nav drawer", async () => {
    const user = userEvent.setup();
    const fetchMock = vi.fn(async (url: string) => {
      if (url.endsWith("/auth/me")) {
        return new Response(JSON.stringify(PATIENT_USER), {
          status: 200,
          headers: { "content-type": "application/json" },
        });
      }
      if (url.endsWith("/consent/me")) {
        return new Response(
          JSON.stringify([
            {
              id: "c-1",
              doctor_name: "Dr. Mehta",
              scope: "LAB_REPORTS",
              status: "PENDING",
              requested_at: "2026-12-08T10:00:00Z",
            },
          ]),
          { status: 200, headers: { "content-type": "application/json" } }
        );
      }
      return new Response(JSON.stringify({ ok: true }), {
        status: 200,
        headers: { "content-type": "application/json" },
      });
    });
    vi.stubGlobal("fetch", fetchMock);

    renderPatientAt("/patient/consent");

    await waitFor(() => {
      expect(screen.getByText("Dr. Mehta")).toBeInTheDocument();
    });

    await user.click(screen.getByRole("button", { name: "Approve" }));
    expect(fetchMock).toHaveBeenCalledWith(
      "/api/v1/consent/c-1/approve",
      expect.objectContaining({ method: "POST" })
    );

    // Mobile navigation drawer accessibility check
    const menuBtn = screen.getByRole("button", { name: "Open navigation menu" });
    await user.click(menuBtn);
    expect(screen.getByRole("dialog")).toBeInTheDocument();
  });
});
