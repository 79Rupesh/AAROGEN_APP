import type { User } from "@/lib/api/types";

export interface NavItem {
  label: string;
  href: string;
  badge?: string;
}

export interface NavGroup {
  title: string;
  items: NavItem[];
}

export function getActiveLabMembership(user: User | null) {
  return user?.memberships?.find((m) => m.is_active) ?? null;
}

export function getRoleLabel(user: User | null): string {
  if (!user) return "Guest";
  if (user.is_platform_admin) return "Platform Admin";
  const active = getActiveLabMembership(user);
  switch (active?.role) {
    case "LAB_ADMIN":
      return "Lab Owner / Admin";
    case "BRANCH_ADMIN":
      return "Branch Admin";
    case "PATHOLOGIST":
      return "Pathologist";
    case "TECHNICIAN":
      return "Lab Technician";
    case "PHLEBOTOMIST":
      return "Phlebotomist";
    case "RECEPTIONIST":
      return "Receptionist";
    default:
      if (user.is_doctor || user.account_type === "DOCTOR") return "Doctor";
      if (user.account_type === "STAFF") return "Laboratory Staff";
      return "Patient";
  }
}

export function getDefaultRouteForUser(user: User | null): string {
  if (!user) return "/login";
  const active = getActiveLabMembership(user);
  if (active) {
    switch (active.role) {
      case "LAB_ADMIN":
      case "BRANCH_ADMIN":
      case "RECEPTIONIST":
      case "TECHNICIAN":
      case "PHLEBOTOMIST":
      case "PATHOLOGIST":
        return "/lab";
      default:
        return "/lab";
    }
  }
  if (user.is_doctor || user.account_type === "DOCTOR") return "/doctor";
  if (user.account_type === "STAFF") return "/lab";
  if (user.is_platform_admin && !user.global_patient_id) return "/admin";
  return "/patient";
}

export const PATIENT_NAV_GROUPS: NavGroup[] = [
  {
    title: "Overview & Identity",
    items: [
      { label: "Dashboard", href: "/patient" },
      { label: "Health ID & Card", href: "/patient/health-id" },
      { label: "Profile & Security", href: "/patient/profile" },
    ],
  },
  {
    title: "Longitudinal PHR",
    items: [
      { label: "Medical Timeline", href: "/patient/timeline" },
      { label: "Lab Reports", href: "/patient/reports" },
      { label: "Prescriptions", href: "/patient/prescriptions" },
      { label: "Documents & Upload", href: "/patient/documents" },
    ],
  },
  {
    title: "Care & Consent",
    items: [
      { label: "Test Booking & Orders", href: "/patient/booking" },
      { label: "Billing", href: "/patient/billing" },
      { label: "Consent Management", href: "/patient/consent" },
      { label: "Access History", href: "/patient/access-history" },
    ],
  },
];

export const DOCTOR_NAV_GROUPS: NavGroup[] = [
  {
    title: "Clinical Practice",
    items: [
      { label: "Dashboard", href: "/doctor" },
      { label: "Patient Search", href: "/doctor/patients" },
      { label: "Appointments", href: "/doctor/appointments" },
      { label: "Access & Consent", href: "/doctor/consent" },
    ],
  },
  {
    title: "Patient Care",
    items: [
      { label: "Patient Records", href: "/doctor/records" },
      { label: "Consultations", href: "/doctor/consultations" },
      { label: "Clinical Notes & Dx", href: "/doctor/notes" },
      { label: "E-Prescriptions", href: "/doctor/prescriptions" },
    ],
  },
  {
    title: "Diagnostics & Security",
    items: [
      { label: "Lab Orders", href: "/doctor/orders" },
      { label: "Lab Reports", href: "/doctor/reports" },
      { label: "Profile & Keys", href: "/doctor/settings" },
    ],
  },
];

export function getLabNavGroups(role?: string | null): NavGroup[] {
  const isOwnerOrBranchAdmin = role === "LAB_ADMIN" || role === "BRANCH_ADMIN";
  const isReception = role === "RECEPTIONIST" || isOwnerOrBranchAdmin;
  const isTech = role === "TECHNICIAN" || role === "PHLEBOTOMIST" || isOwnerOrBranchAdmin;
  const canOpenVerification = role === "PATHOLOGIST" || role === "LAB_ADMIN";

  const groups: NavGroup[] = [
    {
      title: "Laboratory Overview",
      items: [{ label: "Dashboard", href: "/lab" }],
    },
  ];

  if (isOwnerOrBranchAdmin) {
    groups.push({
      title: "Governance & Branches",
      items: [
        { label: "Branches & Staff", href: "/lab/governance" },
        { label: "Test Catalog", href: "/lab/catalog" },
        { label: "Inventory & Analyzers", href: "/lab/inventory" },
        { label: "Audit History", href: "/lab/audit" },
      ],
    });
  }

  if (isReception) {
    groups.push({
      title: "Front Desk & Billing",
      items: [
        { label: "Intake & Registration", href: "/lab/intake" },
        { label: "Orders & Billing", href: "/lab/orders" },
        { label: "Finance", href: "/lab/finance" },
      ],
    });
  }

  if (isTech) {
    groups.push({
      title: "Bench & Collection",
      items: [
        { label: "Sample Collection", href: "/lab/collection" },
        { label: "Worklist & Results", href: "/lab/worklist" },
        { label: "Quality Control", href: "/lab/qc" },
      ],
    });
  }

  if (canOpenVerification) {
    groups.push({
      title: "Pathologist Sign-Off",
      items: [{ label: "Verification & Release", href: "/lab/verification" }],
    });
  }

  return groups;
}
