"use client";

import { LabRoleDashboardView, LabQuickLink } from "@/features/laboratory/shared/LabRoleDashboardView";

const LINKS: LabQuickLink[] = [
  { label: "Pending Reviews", desc: "Results awaiting sign-off", href: "/dashboard/pathologist/pending-reviews", iconName: "clipboardCheck" },
  { label: "Result Review", desc: "Verify analytical values", href: "/dashboard/pathologist/result-review", iconName: "fileCheck" },
  { label: "Report Verification", desc: "Clinical approval check", href: "/dashboard/pathologist/report-verification", iconName: "shieldCheck" },
  { label: "Digital Signature", desc: "Ed25519 report signing", href: "/dashboard/pathologist/digital-signature", iconName: "fileSignature" },
  { label: "Quality Control", desc: "Westgard QC oversight", href: "/dashboard/pathologist/quality-control", iconName: "microscope" },
  { label: "Notifications", desc: "Review & QC alerts", href: "/dashboard/pathologist/notifications", iconName: "bell" },
];

export default function PathologistDashboardPage() {
  return (
    <LabRoleDashboardView
      roleTitle="Pathologist Portal"
      subtitle="Clinical result verification, Westgard QC oversight, and Ed25519 digital report signing"
      quickLinks={LINKS}
    />
  );
}
