import { LabRoleUnavailableView } from "@/features/laboratory/shared/LabRoleUnavailableView";

export default function PathologistPendingReviewsPage() {
  return (
    <LabRoleUnavailableView
      roleTitle="Pathologist"
      baseHref="/dashboard/pathologist"
      title="Pending Clinical Reviews"
      subtitle="Technician-submitted results awaiting Pathologist verification and sign-off."
      currentPage="Pending Reviews"
      bannerTitle="Pending Reviews Queue Endpoint Pending Backend API"
      detail="Clinical verification and Ed25519 report signing are live under Result Review and Digital Signature using Result/Order IDs. A queue-listing endpoint awaits backend support."
      requirement="GET /api/v1/laboratories/{id}/results/pending"
    />
  );
}
