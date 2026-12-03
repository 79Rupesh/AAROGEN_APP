import { AdminBoundaryView } from "@/features/platform-admin/components/AdminBoundaryView";

export default function AdminNotificationsPage() {
  return (
    <AdminBoundaryView
      title="Platform Notifications"
      subtitle="Organization registrations, verification requests, security alerts, and operational notices."
      currentPage="Notifications"
      bannerTitle="Platform Admin Notifications API Pending"
      detail="Real-time administrative notification feeds and read/unread tracking await /api/v1/admin/notifications."
      requirement="GET / PATCH /api/v1/admin/notifications"
      filterOptions={["ORGANIZATION", "VERIFICATION", "SECURITY", "SUPPORT", "SYSTEM"]}
    />
  );
}
