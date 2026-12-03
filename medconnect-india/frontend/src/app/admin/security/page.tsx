import { AdminBoundaryView } from "@/features/platform-admin/components/AdminBoundaryView";

export default function AdminSecurityPage() {
  return (
    <AdminBoundaryView
      title="Security Monitoring"
      subtitle="Monitor failed logins, account lockouts, unauthorized access attempts, and security alerts."
      currentPage="Security Monitoring"
      policyNote="Security Policy: Passwords, tokens, and cryptographic keys are never displayed. No fake security alerts are generated."
      bannerTitle="Security Monitoring Feed API Pending"
      detail="Platform-wide security event aggregation and investigation status tracking await /api/v1/admin/security-events."
      requirement="GET / POST /api/v1/admin/security-events"
      searchPlaceholder="Search account reference or event type..."
      filterOptions={["CRITICAL", "HIGH", "MEDIUM", "LOW"]}
    />
  );
}
