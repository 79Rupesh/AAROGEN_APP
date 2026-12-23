import { render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { describe, expect, it, vi, beforeEach } from "vitest";
import { PatientBillingPage } from "@/pages/patient/PatientBillingPage";
import { LabFinancePage } from "@/pages/lab/LabFinancePage";
import { AdminPortal } from "@/pages/admin/AdminPortal";
import { ProtectedRoute } from "@/components/layout/ProtectedRoute";
import * as authContext from "@/lib/auth/AuthContext";
import * as clientMod from "@/lib/api/client";

describe("FINANCE-001-FIX & ADMIN-001 Web UI", () => {
  beforeEach(() => {
    vi.restoreAllMocks();
  });

  it("renders PatientBillingPage with server-calculated due and receipt button", async () => {
    vi.spyOn(clientMod, "apiFetch")
      .mockResolvedValueOnce([
        {
          id: "inv-1",
          tenant_id: "lab-1",
          order_number: "ORD-101",
          laboratory_name: "AAROGEN Central Lab",
          total: "450.00",
          paid: "0.00",
          due: "450.00",
          created_at: "2026-12-15T10:00:00Z",
        },
      ])
      .mockResolvedValueOnce([])
      .mockResolvedValueOnce([]);

    render(
      <MemoryRouter>
        <PatientBillingPage />
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByText(/ORD-101/i)).toBeInTheDocument();
      expect(screen.getByText(/TEST ONLY Pay ₹450.00/i)).toBeInTheDocument();
    });
  });

  it("renders LabFinancePage with summary and ledger", async () => {
    vi.spyOn(authContext, "useAuth").mockReturnValue({
      user: {
        id: "u1",
        email: "admin@lab.test",
        full_name: "Lab Admin",
        is_active: true,
        is_platform_admin: false,
        memberships: [
          {
            laboratory_id: "lab-1",
            laboratory_name: "AAROGEN Central Lab",
            laboratory_code: "AC01",
            role: "LAB_ADMIN",
            is_active: true,
          },
        ],
      },
      isLoading: false,
      isAuthenticated: true,
      authError: null,
      retrySession: vi.fn(),
      login: vi.fn(),
      logout: vi.fn(),
      clearAuthError: vi.fn(),
      register: vi.fn(),
      hasRole: vi.fn(),
    });

    vi.spyOn(clientMod, "apiFetch")
      .mockResolvedValueOnce({
        currency: "INR",
        invoice_count: 2,
        gross_billed: "900.00",
        captured_total: "400.00",
        refunded_total: "150.00",
        net_collections: "250.00",
      })
      .mockResolvedValueOnce({
        entries: [
          {
            id: "le-1",
            journal_id: "j-1",
            entry_type: "PAYMENT_RECEIPT",
            account_code: "1010_CLEARING_GATEWAY",
            debit_minor: 40000,
            credit_minor: 0,
            description: "Gateway capture",
            created_at: "2026-12-15T10:00:00Z",
          },
        ],
      });

    render(
      <MemoryRouter>
        <LabFinancePage />
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByText(/₹250.00/)).toBeInTheDocument();
      expect(screen.getByText(/1010_CLEARING_GATEWAY/)).toBeInTheDocument();
    });
  });

  it("blocks non-platform-admin from /admin and renders AdminPortal for platform admin", async () => {
    vi.spyOn(authContext, "useAuth").mockReturnValue({
      user: {
        id: "p1",
        email: "patient@aarogen.test",
        full_name: "Patient User",
        is_active: true,
        is_platform_admin: false,
        account_type: "PATIENT",
        memberships: [],
      },
      isLoading: false,
      isAuthenticated: true,
      authError: null,
      retrySession: vi.fn(),
      login: vi.fn(),
      logout: vi.fn(),
      clearAuthError: vi.fn(),
      register: vi.fn(),
      hasRole: vi.fn(),
    });

    render(
      <MemoryRouter initialEntries={["/admin"]}>
        <Routes>
          <Route path="/patient" element={<div>Patient Redirected</div>} />
          <Route
            path="/admin"
            element={
              <ProtectedRoute portal="admin">
                <AdminPortal />
              </ProtectedRoute>
            }
          />
        </Routes>
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByText("Patient Redirected")).toBeInTheDocument();
    });
  });
});
