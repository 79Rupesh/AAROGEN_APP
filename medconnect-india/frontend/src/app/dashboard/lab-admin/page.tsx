"use client";

import { LabRoleDashboardView, LabQuickLink } from "@/features/laboratory/shared/LabRoleDashboardView";

const LINKS: LabQuickLink[] = [
  { label: "Patients", desc: "Tenant MRNs & lookup", href: "/dashboard/lab-admin/patients", iconName: "users" },
  { label: "Test Catalog", desc: "Manage diagnostic tests", href: "/dashboard/lab-admin/tests", iconName: "testTube" },
  { label: "Orders", desc: "Create & track orders", href: "/dashboard/lab-admin/orders", iconName: "clipboardList" },
  { label: "Staff Management", desc: "Lab roles & members", href: "/dashboard/lab-admin/staff", iconName: "userCog" },
  { label: "Equipment", desc: "Analyzers & resources", href: "/dashboard/lab-admin/equipment", iconName: "microscope" },
  { label: "Inventory & QC", desc: "Reagents & Westgard QC", href: "/dashboard/lab-admin/inventory", iconName: "package" },
];

export default function LabAdminDashboardPage() {
  return (
    <LabRoleDashboardView
      roleTitle="Lab Owner / Admin Portal"
      subtitle="Tenant-isolated laboratory operations, catalog, staff, equipment, inventory, and QC oversight"
      quickLinks={LINKS}
    />
  );
}
