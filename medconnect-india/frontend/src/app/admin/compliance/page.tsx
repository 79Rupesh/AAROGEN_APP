import { AdminBoundaryView } from "@/features/platform-admin/components/AdminBoundaryView";

export default function AdminCompliancePage() {
  return (
    <AdminBoundaryView
      title="Verification & Compliance"
      subtitle="Review verification histories, document expiry tracking, and compliance reminders."
      currentPage="Compliance"
      policyNote="Compliance Integrity: Regulatory compliance and accreditation are never claimed without verified supporting records."
      bannerTitle="Compliance & Document Expiry API Pending"
      detail="Document expiry tracking and verification audit summaries await /api/v1/admin/compliance."
      requirement="GET /api/v1/admin/compliance"
      filterOptions={["Doctor Verification", "Laboratory Verification", "Expiring Documents"]}
    />
  );
}
