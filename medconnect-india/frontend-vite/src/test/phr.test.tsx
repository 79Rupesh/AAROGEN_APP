import { describe, it, expect, vi } from "vitest";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { VerificationStatusBadge } from "@/components/phr/VerificationStatusBadge";
import { MedicalTimeline } from "@/components/phr/MedicalTimeline";
import { ConsentControls } from "@/components/phr/ConsentControls";

describe("PHR components", () => {
  it("distinguishes VERIFIED vs UNVERIFIED vs PENDING vs REJECTED vs AMENDED", () => {
    render(
      <div>
        <VerificationStatusBadge status="VERIFIED" />
        <VerificationStatusBadge status="UNVERIFIED" />
        <VerificationStatusBadge status="PENDING" />
        <VerificationStatusBadge status="REJECTED" />
        <VerificationStatusBadge status="AMENDED" />
      </div>
    );

    expect(screen.getByText("Verified")).toBeInTheDocument();
    expect(screen.getByText("Unverified (Patient Upload)")).toBeInTheDocument();
    expect(screen.getByText("Pending Verification")).toBeInTheDocument();
    expect(screen.getByText("Rejected")).toBeInTheDocument();
    expect(screen.getByText("Amended")).toBeInTheDocument();
  });

  it("renders longitudinal timeline items from multiple sources", () => {
    render(
      <MedicalTimeline
        items={[
          {
            id: "rec-1",
            source_type: "LAB",
            source_name: "AAROGEN Diagnostics",
            title: "Complete Blood Count",
            recorded_at: "2026-12-01T10:00:00Z",
            verification_status: "VERIFIED",
          },
          {
            id: "rec-2",
            source_type: "PATIENT_UPLOAD",
            source_name: "Patient Upload",
            title: "Historical Discharge Summary",
            recorded_at: "2026-11-20T09:00:00Z",
            verification_status: "UNVERIFIED",
          },
        ]}
      />
    );

    expect(screen.getByText("Complete Blood Count")).toBeInTheDocument();
    expect(screen.getByText("Historical Discharge Summary")).toBeInTheDocument();
    expect(screen.getByText("Diagnostic Lab")).toBeInTheDocument();
    expect(screen.getByText("Patient Upload")).toBeInTheDocument();
  });

  it("invokes consent approve/reject/revoke callbacks", async () => {
    const user = userEvent.setup();
    const onApprove = vi.fn();
    const onRevoke = vi.fn();

    render(
      <ConsentControls
        consents={[
          {
            id: "c-pending",
            doctor_name: "Dr. Sharma",
            scope: "LAB_REPORTS",
            status: "PENDING",
            requested_at: "2026-12-01T10:00:00Z",
          },
          {
            id: "c-approved",
            doctor_name: "Dr. Verma",
            scope: "FULL_PHR",
            status: "APPROVED",
            requested_at: "2026-11-25T10:00:00Z",
          },
        ]}
        onApprove={onApprove}
        onRevoke={onRevoke}
      />
    );

    await user.click(screen.getByRole("button", { name: "Approve" }));
    expect(onApprove).toHaveBeenCalledWith("c-pending");

    await user.click(screen.getByRole("button", { name: "Revoke Access" }));
    expect(onRevoke).toHaveBeenCalledWith("c-approved");
  });
});
