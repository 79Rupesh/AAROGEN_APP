import { AdminBoundaryView } from "@/features/platform-admin/components/AdminBoundaryView";

export default function AdminDoctorVerificationPage() {
  return (
    <AdminBoundaryView
      title="Doctor Verification"
      subtitle="Review NMC / HPR medical registration credentials and record authoritative verification decisions."
      currentPage="Doctor Verification"
      policyNote="Verification Policy: Doctors cannot self-verify. Approval, rejection, and resubmission requests require Verification Admin authorization."
      bannerTitle="Doctor Verification Queue API Pending"
      detail="Reviewing submitted medical council documents and updating authoritative is_doctor_verified flags await /api/v1/admin/doctor-verification."
      requirement="GET / POST /api/v1/admin/doctor-verification"
      searchPlaceholder="Search doctor name or NMC registration..."
      filterOptions={["Pending", "Under Review", "Verified", "Rejected", "Resubmission Required"]}
    />
  );
}
