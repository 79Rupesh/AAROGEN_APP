"use client";

import { LabRoleDashboardView, LabQuickLink } from "@/features/laboratory/shared/LabRoleDashboardView";

const LINKS: LabQuickLink[] = [
  { label: "Patient Search", desc: "Blind-index mobile lookup", href: "/dashboard/receptionist/patients", iconName: "search" },
  { label: "Register Patient", desc: "MRN & Health ID link", href: "/dashboard/receptionist/patient-registration", iconName: "userPlus" },
  { label: "Test Selection", desc: "Browse lab test catalog", href: "/dashboard/receptionist/test-selection", iconName: "testTube" },
  { label: "Create Order", desc: "New diagnostic order", href: "/dashboard/receptionist/orders/create", iconName: "clipboardPlus" },
  { label: "Sample & Barcode", desc: "Record specimen collection", href: "/dashboard/receptionist/sample-collection", iconName: "barcode" },
  { label: "Billing & Tracking", desc: "Invoices & order status", href: "/dashboard/receptionist/billing", iconName: "receipt" },
];

export default function ReceptionistDashboardPage() {
  return (
    <LabRoleDashboardView
      roleTitle="Receptionist Portal"
      subtitle="Front-desk patient search, duplicate-safe registration, test selection, and sample collection"
      quickLinks={LINKS}
    />
  );
}
