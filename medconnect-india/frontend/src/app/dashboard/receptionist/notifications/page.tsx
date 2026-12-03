import { LabRoleUnavailableView } from "@/features/laboratory/shared/LabRoleUnavailableView";

export default function ReceptionistNotificationsPage() {
  return (
    <LabRoleUnavailableView
      roleTitle="Receptionist"
      baseHref="/dashboard/receptionist"
      title="Receptionist Notifications"
      subtitle="New order alerts, pending sample collection queues, and payment updates."
      currentPage="Notifications"
      bannerTitle="Receptionist Queue Notifications Pending Backend API"
      detail="Real-time front-desk operational alerts await a dedicated laboratory notifications endpoint."
      requirement="GET /api/v1/laboratories/{id}/notifications"
    />
  );
}
