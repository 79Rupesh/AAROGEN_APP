import { LabCatalogView } from "@/features/laboratory/shared/LabCatalogView";

export default function ReceptionistTestSelectionPage() {
  return <LabCatalogView roleTitle="Receptionist" baseHref="/dashboard/receptionist" canEdit={false} />;
}
