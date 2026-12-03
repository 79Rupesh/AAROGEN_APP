import { LabRoleUnavailableView } from "@/features/laboratory/shared/LabRoleUnavailableView";

export default function PathologistNotificationsPage() {
  return (
    <LabRoleUnavailableView
      roleTitle="Pathologist"
      baseHref="/dashboard/pathologist"
      title="Pathologist Notifications"
      subtitle="Pending review alerts, critical result flags, and signing updates."
      currentPage="Notifications"
      bannerTitle="Pathologist Alerts Endpoint Pending Backend API"
      detail="Real-time clinical review and critical-value notifications await a dedicated laboratory notifications endpoint."
      requirement="GET /api/v1/laboratories/{id}/notifications"
    />
  );
}
