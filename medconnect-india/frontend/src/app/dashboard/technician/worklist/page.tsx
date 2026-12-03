import { LabRoleUnavailableView } from "@/features/laboratory/shared/LabRoleUnavailableView";

export default function TechnicianWorklistPage() {
  return (
    <LabRoleUnavailableView
      roleTitle="Technician"
      baseHref="/dashboard/technician"
      title="Technician Worklist & Work History"
      subtitle="Assigned sample tasks, department priorities, and completed bench history."
      currentPage="Worklist"
      bannerTitle="Technician Worklist Listing Endpoint Pending Backend API"
      detail="Barcode sample verification and result ingestion are live under Sample Receiving and Result Entry. A technician-assigned queue endpoint awaits backend support."
      requirement="GET /api/v1/laboratories/{id}/worklists/me"
    />
  );
}
