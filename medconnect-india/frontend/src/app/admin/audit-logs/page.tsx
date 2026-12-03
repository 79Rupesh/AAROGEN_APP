import { AdminBoundaryView } from "@/features/platform-admin/components/AdminBoundaryView";

export default function AdminAuditLogsPage() {
  return (
    <AdminBoundaryView
      title="Audit Logs"
      subtitle="Immutable, append-only administrative and platform governance audit trail."
      currentPage="Audit Logs"
      policyNote="Immutability Policy: Audit records cannot be edited or deleted. Credentials, tokens, and clinical PHI are never logged."
      bannerTitle="Global Audit Log Query API Pending"
      detail="Searching and exporting platform-wide immutable audit events await /api/v1/admin/audit-logs."
      requirement="GET /api/v1/admin/audit-logs"
      searchPlaceholder="Search actor ID, action, or resource..."
      filterOptions={["ORGANIZATION", "USER", "VERIFICATION", "ROLE", "SECURITY", "CONFIG"]}
    />
  );
}
