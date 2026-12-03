import { LabRoleUnavailableView } from "@/features/laboratory/shared/LabRoleUnavailableView";

export default function LabAdminProfilePage() {
  return (
    <LabRoleUnavailableView
      roleTitle="Lab Admin"
      baseHref="/dashboard/lab-admin"
      title="Laboratory Profile, Branches & Settings"
      subtitle="Tenant profile, accreditation details, multi-branch setup, and workflow preferences."
      currentPage="Profile & Ops"
      bannerTitle="Laboratory Profile & Branch Management Endpoints Pending Backend API"
      detail="Multi-branch configuration, laboratory profile editing, and tenant workflow preferences await dedicated backend configuration APIs."
      requirement="PUT /api/v1/laboratories/{id}/profile & GET /api/v1/laboratories/{id}/branches"
    />
  );
}
