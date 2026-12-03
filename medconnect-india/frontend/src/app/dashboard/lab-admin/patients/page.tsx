import { LabPatientsView } from "@/features/laboratory/shared/LabPatientsView";

export default function LabAdminPatientsPage() {
  return <LabPatientsView roleTitle="Lab Admin" baseHref="/dashboard/lab-admin" showLookup showRegistration />;
}
