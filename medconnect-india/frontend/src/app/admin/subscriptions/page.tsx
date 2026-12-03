import { AdminBoundaryView } from "@/features/platform-admin/components/AdminBoundaryView";

export default function AdminSubscriptionsPage() {
  return (
    <AdminBoundaryView
      title="Subscription & Plan Management"
      subtitle="Manage organization subscription plans, billing status, and renewal cycles."
      currentPage="Subscriptions"
      policyNote="Billing Policy: Pricing, transactions, and payment confirmations are never fabricated."
      bannerTitle="Subscription & Billing Infrastructure Not Implemented in Backend"
      detail="Organization subscription plans, invoicing, and payment status tracking await Phase 6 billing endpoints."
      requirement="GET / POST /api/v1/admin/subscriptions"
      filterOptions={["Active", "Pending", "Expired", "Cancelled", "Suspended"]}
    />
  );
}
