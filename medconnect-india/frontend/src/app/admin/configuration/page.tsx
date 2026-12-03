import { AdminBoundaryView } from "@/features/platform-admin/components/AdminBoundaryView";

export default function AdminConfigurationPage() {
  return (
    <AdminBoundaryView
      title="System Configuration"
      subtitle="Manage platform branding, verification policies, session limits, and operational preferences."
      currentPage="System Config"
      policyNote="Configuration Security: Environment variables, database credentials, and server secrets are never exposed to frontend clients."
      bannerTitle="System Configuration API Pending"
      detail="Authoritative policy and session-limit configuration updates require /api/v1/admin/configuration."
      requirement="GET / PUT /api/v1/admin/configuration"
    />
  );
}
