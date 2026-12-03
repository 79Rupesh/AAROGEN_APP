import { LabOrderCreateView } from "@/features/laboratory/receptionist/LabOrderCreateView";

export default function LabAdminOrdersPage() {
  return <LabOrderCreateView roleTitle="Lab Admin" baseHref="/dashboard/lab-admin" />;
}
