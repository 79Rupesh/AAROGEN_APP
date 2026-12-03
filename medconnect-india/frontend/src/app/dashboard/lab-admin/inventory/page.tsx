import { LabInventoryView } from "@/features/laboratory/shared/LabInventoryResourcesQcView";

export default function LabAdminInventoryPage() {
  return <LabInventoryView roleTitle="Lab Admin" baseHref="/dashboard/lab-admin" />;
}
