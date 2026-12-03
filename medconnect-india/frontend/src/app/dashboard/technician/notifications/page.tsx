import { LabRoleUnavailableView } from "@/features/laboratory/shared/LabRoleUnavailableView";

export default function TechnicianNotificationsPage() {
  return (
    <LabRoleUnavailableView
      roleTitle="Technician"
      baseHref="/dashboard/technician"
      title="Technician Notifications"
      subtitle="New sample assignments, rejected specimen alerts, and equipment notices."
      currentPage="Notifications"
      bannerTitle="Technician Alerts Endpoint Pending Backend API"
      detail="Real-time bench and sample alerts await a dedicated laboratory notifications endpoint."
      requirement="GET /api/v1/laboratories/{id}/notifications"
    />
  );
}
