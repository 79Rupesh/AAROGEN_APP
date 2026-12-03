import { AdminBoundaryView } from "@/features/platform-admin/components/AdminBoundaryView";

export default function AdminAnalyticsPage() {
  return (
    <AdminBoundaryView
      title="Platform Analytics"
      subtitle="Aggregated, non-PHI operational trends across organizations, verifications, and usage."
      currentPage="Platform Analytics"
      policyNote="Privacy Policy: Analytics use strictly aggregated, non-clinical metrics. Patient medical data is never included."
      bannerTitle="Platform Analytics API Pending"
      detail="User growth, verification turnaround, and organization activity metrics await /api/v1/admin/analytics."
      requirement="GET /api/v1/admin/analytics"
      filterOptions={["Diagnostic Laboratories", "Doctors", "Suppliers", "Printing Partners"]}
    />
  );
}
