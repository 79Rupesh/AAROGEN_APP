import { LabRoleUnavailableView } from "@/features/laboratory/shared/LabRoleUnavailableView";

export default function ReceptionistBillingPage() {
  return (
    <LabRoleUnavailableView
      roleTitle="Receptionist"
      baseHref="/dashboard/receptionist"
      title="Billing, Receipts & Order Tracking"
      subtitle="Front-desk invoicing, payment confirmation, receipt printing, and order tracking."
      currentPage="Billing & Tracking"
      bannerTitle="Front-Desk Billing & Order Tracking Endpoints Pending Backend API"
      detail="AAROGEN never simulates payment confirmations or receipts. Order creation and barcode collection are live under Create Order and Sample & Barcode."
      requirement="GET /api/v1/laboratories/{id}/orders & POST /api/v1/laboratories/{id}/billing"
    />
  );
}
