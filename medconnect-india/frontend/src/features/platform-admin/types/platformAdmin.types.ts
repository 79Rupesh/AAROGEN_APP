export interface AdminLaboratory {
  id: string;
  name: string;
  code: string;
  license_number: string;
  city?: string | null;
  state?: string | null;
  is_active: boolean;
}

export interface SystemHealthStatus {
  status: string;
  project: string;
  version: string;
  environment: string;
  database_connected: boolean;
  timestamp: string;
}

export const ADMIN_ROLES_MATRIX = [
  {
    role: "Super Admin",
    scope: "Full platform governance & emergency overrides",
    permissions: ["Dashboard", "Organizations", "Users", "Roles", "Modules", "Configuration", "Audit Logs"],
  },
  {
    role: "Organization Admin",
    scope: "Tenant onboarding, suspension & reactivation",
    permissions: ["Dashboard", "Organizations", "Compliance"],
  },
  {
    role: "Verification Admin",
    scope: "Doctor NMC/HPR & Laboratory accreditation reviews",
    permissions: ["Dashboard", "Doctor Verification", "Laboratory Verification", "Compliance"],
  },
  {
    role: "Support Admin",
    scope: "Support tickets & non-clinical user assistance",
    permissions: ["Dashboard", "Support", "Notifications"],
  },
  {
    role: "Security Admin",
    scope: "Security monitoring, audit logs & system health",
    permissions: ["Dashboard", "Security Monitoring", "Audit Logs", "System Health"],
  },
] as const;

export const PLATFORM_MODULES = [
  { name: "Patient Portal", route: "/patient", status: "Active" },
  { name: "Doctor Portal", route: "/dashboard/doctor", status: "Active" },
  { name: "Laboratory Portal", route: "/dashboard/lab-admin", status: "Active" },
  { name: "Supplier Portal", route: "/dashboard/supplier", status: "Phase 6 Boundary" },
  { name: "Printing Partner Portal", route: "/dashboard/printing-partner", status: "Phase 6 Boundary" },
  { name: "Platform Admin Console", route: "/admin/dashboard", status: "Active" },
] as const;
