import { LabPatientsView } from "@/features/laboratory/shared/LabPatientsView";

export default function ReceptionistRegisterPage() {
  return <LabPatientsView roleTitle="Receptionist" baseHref="/dashboard/receptionist" showLookup showRegistration />;
}
