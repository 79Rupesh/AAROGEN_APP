import { AdminBoundaryView } from "@/features/platform-admin/components/AdminBoundaryView";

export default function AdminUsersPage() {
  return (
    <AdminBoundaryView
      title="User Management"
      subtitle="Manage platform user accounts, verification status, and account suspensions without exposing credentials or PHI."
      currentPage="Users"
      policyNote="Security Policy: Passwords, tokens, and cryptographic keys are never exposed. Role escalation and direct credential edits are prohibited."
      bannerTitle="Global User Directory API Pending"
      detail="Listing platform users and executing account suspension/reactivation require backend /api/v1/admin/users endpoints."
      requirement="GET / PATCH /api/v1/admin/users"
      searchPlaceholder="Search user name, email, or role..."
      filterOptions={["Patient", "Doctor", "Lab Admin", "Receptionist", "Technician", "Pathologist", "Supplier", "Printing Partner", "Platform Admin"]}
    />
  );
}
