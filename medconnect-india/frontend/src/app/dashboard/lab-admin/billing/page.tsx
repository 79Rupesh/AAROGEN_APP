import { LabRoleUnavailableView } from "@/features/laboratory/shared/LabRoleUnavailableView";

export default function LabAdminBillingPage() {
  return (
    <LabRoleUnavailableView
      roleTitle="Lab Admin"
      baseHref="/dashboard/lab-admin"
      title="Billing & Analytics"
      subtitle="Invoice management, payment status, daily/monthly workload, and revenue analytics."
      currentPage="Billing & Analytics"
      bannerTitle="Billing & Analytics Endpoints Pending Backend API"
      detail="AAROGEN never fabricates invoices, payment confirmations, or revenue analytics. These modules await Phase 6 billing and reporting APIs."
      requirement="GET /api/v1/laboratories/{id}/billing & GET /api/v1/laboratories/{id}/analytics"
    />
  );
}
