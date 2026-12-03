import { AdminBoundaryView } from "@/features/platform-admin/components/AdminBoundaryView";

export default function AdminLabVerificationPage() {
  return (
    <AdminBoundaryView
      title="Laboratory Verification"
      subtitle="Review diagnostic laboratory registrations, NABL/ISO 15189 documents, and accreditation evidence."
      currentPage="Laboratory Verification"
      policyNote="Accreditation Policy: NABL or ISO 15189 status is never claimed without verified supporting documentation."
      bannerTitle="Laboratory Verification Queue API Pending"
      detail="Document review, accreditation checks, and approval/rejection workflows await /api/v1/admin/laboratory-verification."
      requirement="GET / POST /api/v1/admin/laboratory-verification"
      searchPlaceholder="Search laboratory name or registration number..."
      filterOptions={["Pending", "Under Review", "Verified", "Rejected", "Resubmission Required"]}
    />
  );
}
