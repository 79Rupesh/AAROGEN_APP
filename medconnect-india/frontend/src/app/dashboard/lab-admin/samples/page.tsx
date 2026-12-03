import { LabRoleUnavailableView } from "@/features/laboratory/shared/LabRoleUnavailableView";

export default function LabAdminSamplesPage() {
  return (
    <LabRoleUnavailableView
      roleTitle="Lab Admin"
      baseHref="/dashboard/lab-admin"
      title="Sample Tracking & Worklists"
      subtitle="Laboratory-wide sample traceability, rejection history, and department worklists."
      currentPage="Samples"
      bannerTitle="Sample List & Worklist Endpoints Pending Backend API"
      detail="Individual barcode collection is active under Orders & Collection. A tenant-wide sample listing and worklist assignment endpoint is not yet exposed by the backend."
      requirement="GET /api/v1/laboratories/{id}/samples & GET /api/v1/laboratories/{id}/worklists"
    />
  );
}
