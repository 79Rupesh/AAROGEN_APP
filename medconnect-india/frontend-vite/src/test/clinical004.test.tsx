import { describe, expect, it, vi } from "vitest";
import { render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { endpoints } from "@/lib/api/endpoints";
import { DoctorAppointmentsPage } from "@/pages/doctor/DoctorAppointmentsPage";

vi.mock("@/lib/api/client", () => ({
  apiFetch: vi.fn(async (path: string) => {
    if (path === "/doctors/availability") {
      return [
        {
          id: "slot-1",
          organization_name: "AAROGEN Clinic",
          slot_start: "2026-12-15T10:00:00Z",
          slot_end: "2026-12-15T10:30:00Z",
          timezone_name: "Asia/Kolkata",
          status: "AVAILABLE",
        },
      ];
    }
    if (path === "/doctors/appointments") {
      return [
        {
          id: "appt-1",
          slot_id: "slot-1",
          patient_name: "Patient Alpha",
          organization_name: "AAROGEN Clinic",
          slot_start: "2026-12-15T10:00:00Z",
          slot_end: "2026-12-15T10:30:00Z",
          timezone_name: "Asia/Kolkata",
          status: "CONFIRMED",
          reason: "Follow-up",
        },
      ];
    }
    return [];
  }),
}));

describe("CLINICAL-004 Doctor & Patient Contracts", () => {
  it("exposes typed CLINICAL-004 consultation, prescription, signing, and appointment endpoints", () => {
    expect(endpoints.doctors.consultations).toBe("/doctors/consultations");
    expect(endpoints.doctors.prescriptions).toBe("/doctors/prescriptions");
    expect(endpoints.doctors.signingKeyEnroll).toBe("/doctors/signing-keys/enroll");
    expect(endpoints.doctors.availability).toBe("/doctors/availability");
    expect(endpoints.patientClinical.consultations).toBe("/patients/me/consultations");
    expect(endpoints.patientClinical.prescriptions).toBe("/patients/me/prescriptions");
    expect(endpoints.patientClinical.bookAppointment).toBe("/appointments/doctors");
  });

  it("renders DoctorAppointmentsPage with published slots and confirmed appointments", async () => {
    render(
      <MemoryRouter>
        <DoctorAppointmentsPage />
      </MemoryRouter>
    );
    expect(await screen.findByText("Publish Availability Slot")).toBeInTheDocument();
    expect(await screen.findByText("Patient Alpha")).toBeInTheDocument();
    expect(await screen.findByText(/Published Slots \(1\)/)).toBeInTheDocument();
  });
});
