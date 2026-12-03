import { LabCatalogView } from "@/features/laboratory/shared/LabCatalogView";

export default function LabAdminTestsPage() {
  return <LabCatalogView roleTitle="Lab Admin" baseHref="/dashboard/lab-admin" canEdit />;
}
