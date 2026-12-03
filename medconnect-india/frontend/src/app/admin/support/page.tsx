import { AdminBoundaryView } from "@/features/platform-admin/components/AdminBoundaryView";

export default function AdminSupportPage() {
  return (
    <AdminBoundaryView
      title="Support & Complaint Management"
      subtitle="Track and resolve account, verification, organization onboarding, and technical support tickets."
      currentPage="Support"
      policyNote="Support Privacy: Support Admins view only non-clinical metadata required to resolve a ticket."
      bannerTitle="Support Ticket API Pending"
      detail="Ticket listing, assignment, internal notes, and escalation workflows await /api/v1/admin/support-tickets."
      requirement="GET / POST / PATCH /api/v1/admin/support-tickets"
      searchPlaceholder="Search ticket ID, requester, or category..."
      filterOptions={["Account Problems", "Verification Issues", "Organization Registration", "Technical Problems", "Billing Issues", "Security Concerns"]}
    />
  );
}
