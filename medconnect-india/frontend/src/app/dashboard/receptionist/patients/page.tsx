import { LabPatientsView } from "@/features/laboratory/shared/LabPatientsView";

export default function ReceptionistPatientsPage() {
  return <LabPatientsView roleTitle="Receptionist" baseHref="/dashboard/receptionist" showLookup />;
}
