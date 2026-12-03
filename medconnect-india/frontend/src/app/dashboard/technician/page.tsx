"use client";

import { LabRoleDashboardView, LabQuickLink } from "@/features/laboratory/shared/LabRoleDashboardView";

const LINKS: LabQuickLink[] = [
  { label: "Worklist", desc: "Assigned sample queue", href: "/dashboard/technician/worklist", iconName: "clipboardList" },
  { label: "Sample Receiving", desc: "Barcode verification", href: "/dashboard/technician/sample-receiving", iconName: "packageCheck" },
  { label: "Test Processing", desc: "Active bench runs", href: "/dashboard/technician/test-processing", iconName: "flask" },
  { label: "Result Entry", desc: "Submit values for review", href: "/dashboard/technician/result-entry", iconName: "fileInput" },
  { label: "Equipment & QC", desc: "Analyzers & Westgard QC", href: "/dashboard/technician/equipment", iconName: "monitor" },
  { label: "Notifications", desc: "Bench & sample alerts", href: "/dashboard/technician/notifications", iconName: "bell" },
];

export default function TechnicianDashboardPage() {
  return (
    <LabRoleDashboardView
      roleTitle="Laboratory Technician Portal"
      subtitle="Sample receiving, barcode verification, analytical result entry, and Westgard QC"
      quickLinks={LINKS}
    />
  );
}
