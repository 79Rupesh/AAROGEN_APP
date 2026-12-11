import type { User } from "@/lib/auth-context";
import type { AppIconName } from "@/lib/icons";

export interface NavItem {
  label: string;
  href: string;
  badge?: string;
  iconName: AppIconName;
}

export interface NavGroup {
  title: string;
  items: NavItem[];
}

export function getRoleLabel(user: User | null): string {
  if (!user) return "Guest";
  if (user.is_platform_admin) return "Platform Admin";
  const activeRole = user.memberships?.find((m) => m.is_active)?.role;
  switch (activeRole) {
    case "LAB_ADMIN":
      return "Lab Owner / Admin";
    case "PATHOLOGIST":
      return "Pathologist";
    case "TECHNICIAN":
      return "Lab Technician";
    case "PHLEBOTOMIST": return "Sample Collection";
    case "RECEPTIONIST":
      return "Receptionist";
    default:
      return user.is_doctor || user.account_type === "DOCTOR" ? "Doctor" : user.account_type === "STAFF" ? "Laboratory staff" : "Patient";
  }
}

export function getPortalLabel(pathname: string, user: User | null): string {
  if (pathname.startsWith("/patient")) return "Patient Portal";
  if (pathname.startsWith("/dashboard/doctor")) return "Doctor Portal";
  if (pathname.startsWith("/dashboard/lab-admin")) return "Lab Admin Portal";
  if (pathname.startsWith("/dashboard/receptionist")) return "Receptionist Portal";
  if (pathname.startsWith("/dashboard/technician")) return "Technician Portal";
  if (pathname.startsWith("/dashboard/pathologist")) return "Pathologist Portal";
  if (pathname.startsWith("/dashboard/supplier")) return "Supplier Portal";
  if (pathname.startsWith("/dashboard/printing-partner")) return "Printing Partner Portal";
  if (pathname.startsWith("/admin") || pathname.startsWith("/platform")) return "Platform Admin";
  return getRoleLabel(user);
}

export function getDefaultRouteForUser(user: User | null): string {
  if (!user) return "/login";
  if (user.is_platform_admin) return "/admin/dashboard";
  const activeRole = user.memberships?.find((m) => m.is_active)?.role;
  switch (activeRole) {
    case "LAB_ADMIN":
      return "/dashboard/lab-admin";
    case "PATHOLOGIST":
      return "/dashboard/pathologist";
    case "TECHNICIAN":
      return "/dashboard/technician";
    case "PHLEBOTOMIST": return "/dashboard/collection";
    case "RECEPTIONIST":
      return "/dashboard/receptionist";
    default:
      if (user.is_doctor) return "/dashboard/doctor";
      if (user.account_type === "DOCTOR") return "/dashboard/doctor/profile";
      if (user.account_type === "STAFF") return "/lab";
      return "/patient";
  }
}

const PATIENT_GROUPS: NavGroup[] = [
  {
    title: "Overview & Identity",
    items: [
      { label: "Dashboard", href: "/patient", iconName: "dashboard" },
      { label: "My Profile", href: "/patient/profile", iconName: "userRound" },
      { label: "Health ID", href: "/patient/health-id", iconName: "idCard" },
      { label: "Digital Health Card", href: "/patient/digital-card", iconName: "creditCard" },
    ],
  },
  {
    title: "Medical Records",
    items: [
      { label: "Medical Reports", href: "/patient/reports", iconName: "fileText" },
      { label: "Book Tests", href: "/patient/booking", iconName: "testTube" },
      { label: "Bills & Payments", href: "/patient/bills", iconName: "receipt" },
      { label: "Test History", href: "/patient/test-history", iconName: "testTube" },
      { label: "Medical History", href: "/patient/medical-history", iconName: "history" },
    ],
  },
  {
    title: "Doctors, Consent & Security",
    items: [
      { label: "My Doctors", href: "/patient/doctors", iconName: "stethoscope" },
      { label: "Share Records", href: "/patient/share-records", iconName: "fileSignature" },
      { label: "Consent Management", href: "/patient/consent", iconName: "shieldCheck" },
      { label: "Notifications", href: "/patient/notifications", iconName: "bell" },
      { label: "Security", href: "/patient/security", iconName: "shieldAlert" },
      { label: "Health ID Recovery", href: "/patient/recover", iconName: "key" },
    ],
  },
];

const DOCTOR_GROUPS: NavGroup[] = [
  {
    title: "Practice & Verification",
    items: [
      { label: "Dashboard", href: "/dashboard/doctor", iconName: "dashboard" },
      { label: "My Profile", href: "/dashboard/doctor/profile", iconName: "userRound" },
      { label: "Verification", href: "/dashboard/doctor/verification", iconName: "badgeCheck" },
    ],
  },
  {
    title: "Patients & Consent",
    items: [
      { label: "My Patients", href: "/dashboard/doctor/patients", iconName: "users" },
      { label: "Find Patient", href: "/dashboard/doctor/find-patient", iconName: "search" },
      { label: "Access Requests", href: "/dashboard/doctor/patient-requests", iconName: "clipboardCheck" },
    ],
  },
  {
    title: "Clinical Care",
    items: [
      { label: "Consultations", href: "/dashboard/doctor/consultations", iconName: "stethoscope" },
      { label: "Clinical Notes", href: "/dashboard/doctor/clinical-notes", iconName: "clipboardList" },
      { label: "Diagnosis", href: "/dashboard/doctor/diagnosis", iconName: "fileCheck" },
      { label: "Prescriptions", href: "/dashboard/doctor/prescriptions", iconName: "fileSignature" },
      { label: "Lab Test Orders", href: "/dashboard/doctor/test-orders", iconName: "testTube" },
    ],
  },
  {
    title: "Reports & Settings",
    items: [
      { label: "Medical Reports", href: "/dashboard/doctor/reports", iconName: "fileText" },
      { label: "Notifications", href: "/dashboard/doctor/notifications", iconName: "bell" },
      { label: "Access History", href: "/dashboard/doctor/access-history", iconName: "history" },
      { label: "Settings", href: "/dashboard/doctor/settings", iconName: "settings" },
    ],
  },
];

const LAB_ADMIN_GROUPS: NavGroup[] = [
  {
    title: "Overview & Operations",
    items: [
      { label: "Dashboard", href: "/dashboard/lab-admin", iconName: "dashboard" },
      { label: "Patients", href: "/dashboard/lab-admin/patients", iconName: "users" },
      { label: "Test Catalog", href: "/dashboard/lab-admin/tests", iconName: "testTube" },
      { label: "Orders", href: "/dashboard/lab-admin/orders", iconName: "clipboardList" },
      { label: "Samples", href: "/dashboard/lab-admin/samples", iconName: "flask" },
    ],
  },
  {
    title: "Resources, Staff & QC",
    items: [
      { label: "Staff", href: "/dashboard/lab-admin/staff", iconName: "userCog" },
      { label: "Equipment", href: "/dashboard/lab-admin/equipment", iconName: "microscope" },
      { label: "Inventory", href: "/dashboard/lab-admin/inventory", iconName: "package" },
      { label: "Quality Control", href: "/dashboard/lab-admin/quality-control", iconName: "shieldCheck" },
    ],
  },
  {
    title: "Governance & Workbench",
    items: [
      { label: "Lab Profile & Ops", href: "/dashboard/lab-admin/profile", iconName: "building" },
      { label: "Billing & Analytics", href: "/dashboard/lab-admin/billing", iconName: "receipt" },
      { label: "Lab Workbench", href: "/lab", iconName: "scanLine" },
    ],
  },
];

const RECEPTIONIST_GROUPS: NavGroup[] = [
  {
    title: "Front Desk Intake",
    items: [
      { label: "Dashboard", href: "/dashboard/receptionist", iconName: "dashboard" },
      { label: "Patient Search", href: "/dashboard/receptionist/patients", iconName: "search" },
      { label: "Register Patient", href: "/dashboard/receptionist/patient-registration", iconName: "userPlus" },
    ],
  },
  {
    title: "Orders & Collection",
    items: [
      { label: "Test Selection", href: "/dashboard/receptionist/test-selection", iconName: "testTube" },
      { label: "Create Order", href: "/dashboard/receptionist/orders/create", iconName: "clipboardPlus" },
      { label: "Sample & Barcode", href: "/dashboard/receptionist/sample-collection", iconName: "barcode" },
      { label: "Billing & Tracking", href: "/dashboard/receptionist/billing", iconName: "receipt" },
      { label: "Notifications", href: "/dashboard/receptionist/notifications", iconName: "bell" },
    ],
  },
];

const TECHNICIAN_GROUPS: NavGroup[] = [
  {
    title: "Bench Operations",
    items: [
      { label: "Dashboard", href: "/dashboard/technician", iconName: "dashboard" },
      { label: "Worklist", href: "/dashboard/technician/worklist", iconName: "clipboardList" },
      { label: "Sample Receiving", href: "/dashboard/technician/sample-receiving", iconName: "packageCheck" },
      { label: "Test Processing", href: "/dashboard/technician/test-processing", iconName: "flask" },
      { label: "Result Entry", href: "/dashboard/technician/result-entry", iconName: "fileInput" },
    ],
  },
  {
    title: "Equipment & Alerts",
    items: [
      { label: "Equipment & QC", href: "/dashboard/technician/equipment", iconName: "monitor" },
      { label: "Notifications", href: "/dashboard/technician/notifications", iconName: "bell" },
      { label: "Lab Workbench", href: "/lab", iconName: "testTube" },
    ],
  },
];

const PATHOLOGIST_GROUPS: NavGroup[] = [
  {
    title: "Clinical Verification",
    items: [
      { label: "Dashboard", href: "/dashboard/pathologist", iconName: "dashboard" },
      { label: "Pending Reviews", href: "/dashboard/pathologist/pending-reviews", iconName: "clipboardCheck" },
      { label: "Result Review", href: "/dashboard/pathologist/result-review", iconName: "fileCheck" },
      { label: "Approve / Verify", href: "/dashboard/pathologist/report-verification", iconName: "shieldCheck" },
      { label: "Released reports", href: "/dashboard/pathologist/released-reports", iconName: "fileText" },
      { label: "Digital Signature", href: "/dashboard/pathologist/digital-signature", iconName: "fileSignature" },
    ],
  },
  {
    title: "QC & Alerts",
    items: [
      { label: "Quality Control", href: "/dashboard/pathologist/quality-control", iconName: "microscope" },
      { label: "Notifications", href: "/dashboard/pathologist/notifications", iconName: "bell" },
      { label: "Lab Workbench", href: "/lab", iconName: "testTube" },
    ],
  },
];

const SUPPLIER_GROUPS: NavGroup[] = [
  {
    title: "Vendor & Catalog",
    items: [
      { label: "Dashboard", href: "/dashboard/supplier", iconName: "dashboard" },
      { label: "Profile", href: "/dashboard/supplier/profile", iconName: "userRound" },
      { label: "Products", href: "/dashboard/supplier/products", iconName: "package" },
      { label: "Categories", href: "/dashboard/supplier/categories", iconName: "clipboardList" },
      { label: "Inventory", href: "/dashboard/supplier/inventory", iconName: "packageCheck" },
    ],
  },
  {
    title: "Requests, Orders & Billing",
    items: [
      { label: "Lab Requests", href: "/dashboard/supplier/requests", iconName: "flask" },
      { label: "Quotations", href: "/dashboard/supplier/quotations", iconName: "fileSignature" },
      { label: "Orders", href: "/dashboard/supplier/orders", iconName: "shoppingCart" },
      { label: "Deliveries", href: "/dashboard/supplier/deliveries", iconName: "truck" },
      { label: "Invoices", href: "/dashboard/supplier/invoices", iconName: "receipt" },
    ],
  },
  {
    title: "Comms & Insights",
    items: [
      { label: "Messages", href: "/dashboard/supplier/messages", iconName: "mail" },
      { label: "Notifications", href: "/dashboard/supplier/notifications", iconName: "bell" },
      { label: "Analytics", href: "/dashboard/supplier/analytics", iconName: "analytics" },
      { label: "Settings", href: "/dashboard/supplier/settings", iconName: "settings" },
    ],
  },
];

const PRINTING_PARTNER_GROUPS: NavGroup[] = [
  {
    title: "Partner & Services",
    items: [
      { label: "Dashboard", href: "/dashboard/printing-partner", iconName: "dashboard" },
      { label: "Business Profile", href: "/dashboard/printing-partner/profile", iconName: "userRound" },
      { label: "Service Catalog", href: "/dashboard/printing-partner/services", iconName: "printer" },
    ],
  },
  {
    title: "Print Jobs & Security",
    items: [
      { label: "Print Requests", href: "/dashboard/printing-partner/requests", iconName: "clipboardList" },
      { label: "Job Management", href: "/dashboard/printing-partner/jobs", iconName: "clipboardCheck" },
      { label: "Documents", href: "/dashboard/printing-partner/documents", iconName: "fileText" },
      { label: "Print Queue", href: "/dashboard/printing-partner/queue", iconName: "scanLine" },
      { label: "Quality Control", href: "/dashboard/printing-partner/quality-control", iconName: "shieldCheck" },
    ],
  },
  {
    title: "Fulfillment & Insights",
    items: [
      { label: "Deliveries", href: "/dashboard/printing-partner/deliveries", iconName: "truck" },
      { label: "Invoices", href: "/dashboard/printing-partner/invoices", iconName: "receipt" },
      { label: "Messages", href: "/dashboard/printing-partner/messages", iconName: "mail" },
      { label: "Notifications", href: "/dashboard/printing-partner/notifications", iconName: "bell" },
      { label: "Analytics", href: "/dashboard/printing-partner/analytics", iconName: "analytics" },
      { label: "Settings", href: "/dashboard/printing-partner/settings", iconName: "settings" },
    ],
  },
];

const ADMIN_GROUPS: NavGroup[] = [
  {
    title: "Overview & Tenants",
    items: [
      { label: "Admin Dashboard", href: "/admin/dashboard", iconName: "dashboard" },
      { label: "Platform Console", href: "/platform", iconName: "building" },
      { label: "Organizations", href: "/admin/organizations", iconName: "building" },
      { label: "Users", href: "/admin/users", iconName: "users" },
    ],
  },
  {
    title: "Verification & Governance",
    items: [
      { label: "Doctor Verification", href: "/admin/doctor-verification", iconName: "stethoscope" },
      { label: "Lab Verification", href: "/admin/laboratory-verification", iconName: "badgeCheck" },
      { label: "Roles & Permissions", href: "/admin/roles-permissions", iconName: "userCog" },
      { label: "Subscriptions", href: "/admin/subscriptions", iconName: "creditCard" },
      { label: "Modules & Features", href: "/admin/modules", iconName: "package" },
      { label: "Compliance", href: "/admin/compliance", iconName: "shieldCheck" },
    ],
  },
  {
    title: "Security, Logs & Config",
    items: [
      { label: "Platform Analytics", href: "/admin/analytics", iconName: "analytics" },
      { label: "Security Monitoring", href: "/admin/security", iconName: "shieldAlert" },
      { label: "Audit Logs", href: "/admin/audit-logs", iconName: "scrollText" },
      { label: "Support Tickets", href: "/admin/support", iconName: "headset" },
      { label: "Notifications", href: "/admin/notifications", iconName: "bell" },
      { label: "System Config", href: "/admin/configuration", iconName: "settings" },
      { label: "System Health", href: "/admin/system-health", iconName: "monitor" },
      { label: "Admin Settings", href: "/admin/settings", iconName: "key" },
    ],
  },
];

/**
 * Returns ONLY the navigation groups for the currently open portal so portals never
 * mix together in the sidebar.
 */
export function getNavigationForUser(user: User | null, pathname = ""): NavGroup[] {
  const homeGroup: NavGroup = {
    title: "Navigation",
    items: [{ label: "AAROGEN Home", href: "/", iconName: "home" }],
  };

  if (!user) {
    return [
      homeGroup,
      {
        title: "Public & Recovery",
        items: [
          { label: "About", href: "/about", iconName: "info" },
          { label: "Services", href: "/services", iconName: "services" },
          { label: "FAQ", href: "/faq", iconName: "help" },
          { label: "Recover Health ID", href: "/patient/recover", iconName: "key" },
        ],
      },
    ];
  }

  if (pathname.startsWith("/patient")) return [homeGroup, ...PATIENT_GROUPS];
  if (pathname.startsWith("/dashboard/doctor")) return [homeGroup, ...DOCTOR_GROUPS];
  if (pathname.startsWith("/dashboard/lab-admin")) return [homeGroup, ...LAB_ADMIN_GROUPS];
  if (pathname.startsWith("/dashboard/receptionist")) return [homeGroup, ...RECEPTIONIST_GROUPS];
  if (pathname.startsWith("/dashboard/technician")) return [homeGroup, ...TECHNICIAN_GROUPS];
  if (pathname.startsWith("/dashboard/pathologist")) return [homeGroup, ...PATHOLOGIST_GROUPS];
  if (pathname.startsWith("/dashboard/supplier")) return [homeGroup, ...SUPPLIER_GROUPS];
  if (pathname.startsWith("/dashboard/printing-partner")) return [homeGroup, ...PRINTING_PARTNER_GROUPS];
  if (pathname.startsWith("/admin") || pathname.startsWith("/platform")) return [homeGroup, ...ADMIN_GROUPS];

  // Fallback for /lab or other shared authenticated routes: show user's primary role only
  if (user.is_platform_admin) return [homeGroup, ...ADMIN_GROUPS];
  const activeRole = user.memberships?.find((m) => m.is_active)?.role;
  switch (activeRole) {
    case "LAB_ADMIN":
      return [homeGroup, ...LAB_ADMIN_GROUPS];
    case "PATHOLOGIST":
      return [homeGroup, ...PATHOLOGIST_GROUPS];
    case "TECHNICIAN":
      return [homeGroup, ...TECHNICIAN_GROUPS];
    case "PHLEBOTOMIST": return [homeGroup,{title:"Laboratory",items:[{label:"Sample collection",href:"/dashboard/collection",iconName:"testTube"}]}];
    case "RECEPTIONIST":
      return [homeGroup, ...RECEPTIONIST_GROUPS];
    default:
      return user.is_doctor ? [homeGroup, ...DOCTOR_GROUPS] : [homeGroup, ...PATIENT_GROUPS];
  }
}
